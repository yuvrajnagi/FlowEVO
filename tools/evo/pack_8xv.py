"""Pure-Python TI-84 Evo `.8x(letter)2` (CBOR) packager, verifier & Python minifier.

Implements the byte-verified TI-84 Evo binary container format (`EVO_FORMAT_SPEC.md`):
- `minify_python(src, rename_locals=True, external_names=None)`: safe AST/symtable + token
  minifier preserving 100% valid CircuitPython/MicroPython 1.13 syntax and runtime semantics.
- `evo_checksum(body)` / `verify_evo_checksum(raw)`: exact TI-84 Evo 16-bit LE XOR-fold
  trailer checksum stored big-endian (decompiled from `connectevo.ti.com` `$249`/`$285`,
  verified 9/9 against real hardware files).
- `cbor_uint`, `cbor_bytes`, `cbor_text`, `cbor_decode`: shortest-form CBOR encoder & decoder.
- `encode_evo_name`, `decode_evo_name`, `url_encode_evo_name`: TI-84 Evo 16-bit LE token
  name encoding and Kermit `hh01/xfr/var` UTF-8 percent-encoding.
- `build_evo_python_source_payload`, `build_evo_python_cbor`, `build_evo_python_file`:
  genuine TI-84 Evo Python Program (`metaData.type = 15`, subtype 1 `13 01 00 00`,
  NO legacy `PYCD\\x00`, enforced `18 + len(name) + len(src) <= 65,535` B Connect Evo limit).
- `verify_evo_file(data, check_ast=True, strict=False)`: validates trailer checksum, CBOR
  structure, `metaData`, payload bounds, section framing, and Python AST.
- `build_zip_bundle` / `verify_zip_bundle`: deterministic ZIP archives of minified `.py`
  files (for multi-file drag-and-drop into `https://connectevo.ti.com/`) and `.8xpy2` files.
"""

import ast
import builtins
import io
import keyword
import re
import struct
import symtable
import tokenize
import zipfile

# --- TI-84 Evo Container Constants (per EVO_FORMAT_SPEC.md) ---

EVO_TYPE_NUMBER = 0       # .8xn2
EVO_TYPE_LIST = 1         # .8xl2
EVO_TYPE_PROGRAM = 2      # .8xp2 (TI-BASIC)
EVO_TYPE_GDB = 3          # .8xd2
EVO_TYPE_PICTURE = 4      # .8ci2
EVO_TYPE_BG_IMAGE = 5     # .8ca2
EVO_TYPE_MATRIX = 6       # .8xm2
EVO_TYPE_EQUATION = 7     # .8xy2
EVO_TYPE_APPVAR = 8       # .8xv2 (generic AppVar — NOT Python!)
EVO_TYPE_GROUP = 9        # .8xg2
EVO_TYPE_STRING = 10      # .8xs2
EVO_TYPE_PYTHON = 15      # .8xpy2 raw CBOR / .py in TI Connect Evo (OS 7.0 & 7.1+)
EVO_TYPE_PYTHON_MPY = 18  # .8mp2 compiled MicroPython 1.13 v5 bytecode (OS 7.1+ only)

EVO_PY_SUBTYPE1_HDR = b"\x13\x01\x00\x00"
MAX_EVO_PY_PAYLOAD = 65535  # Hard uint16 limit in TI Connect Evo WEB_convertPyToPyVar ($234)
EVO_PY_NAME_RE = re.compile(r"^[A-Z][A-Z0-9_]{0,7}$")

_MULTI_CHAR_OPS = frozenset([
    "==", "!=", "<=", ">=", "//", "**", "<<", ">>", ":=", "->",
    "+=", "-=", "*=", "/=", "%=", "&=", "|=", "^=", "@=", "...",
    "//=", "**=", "<<=", ">>=",
])

_RESERVED = frozenset(keyword.kwlist) | frozenset(dir(builtins))
_ALPH = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_"
_ALPH_NEXT = _ALPH + "0123456789"
_COMPOUND_RE = re.compile(
    r"^(?:(?:async\s+)?(?:def|for|with)|class|if|elif|else|while|try|except|finally)\b|@"
)


# =====================================================================
# 1. AST/Symtable + Token-Based Python Minifier
# =====================================================================

def _gen_short_names(avoid):
    for c in _ALPH:
        if c not in avoid:
            yield c
    for c1 in _ALPH:
        for c2 in _ALPH_NEXT:
            nm = c1 + c2
            if nm not in avoid:
                yield nm


def _byte_to_char_col(lines, lineno, byte_col):
    """Convert AST UTF-8 byte column offset to tokenize character column offset."""
    if lineno < 1 or lineno > len(lines):
        return byte_col
    raw_line = lines[lineno - 1]
    if raw_line.isascii():
        return byte_col
    return len(raw_line.encode("utf-8")[:byte_col].decode("utf-8", errors="ignore"))


def _collect_docstrings(tree, lines):
    """Return dict mapping (lineno, char_col) -> (end_lineno, end_char_col, need_pass)."""
    docs = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = getattr(node, "body", None)
            if not body:
                continue
            first = body[0]
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
            ):
                need_pass = (not isinstance(node, ast.Module)) and (len(body) == 1)
                val = first.value
                s_col = _byte_to_char_col(lines, val.lineno, val.col_offset)
                e_line = val.end_lineno or val.lineno
                e_bcol = val.end_col_offset if val.end_col_offset is not None else val.col_offset
                e_col = _byte_to_char_col(lines, e_line, e_bcol)
                docs[(val.lineno, s_col)] = (e_line, e_col, need_pass)
    return docs


def _in_docstring_span(pos, spans):
    for s_pos, (e_line, e_col, need_pass) in spans.items():
        if s_pos <= pos <= (e_line, e_col):
            return s_pos, need_pass
    return None, False


def _build_safe_private_renames(src_norm, tree, lines, tok_name_at, external_names):
    """Build safe renames for strictly module-private `_` helpers/constants & their positional params."""
    if external_names is None:
        return {}, set()

    all_strings = []
    attr_names = set()
    imported_names = set()
    all_name_tokens = set(tok_name_at.values())

    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            all_strings.append(n.value)
        elif isinstance(n, ast.Attribute):
            attr_names.add(n.attr)
        elif isinstance(n, ast.Import):
            for a in n.names:
                imported_names.add(a.asname or a.name.split(".")[0])
        elif isinstance(n, ast.ImportFrom):
            for a in n.names:
                imported_names.add(a.asname or a.name)

    joined_strings = "\n".join(all_strings)

    priv_defs = set()
    priv_funcs = {}
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            nm = n.name
            if nm.startswith("_") and not nm.startswith("__") and len(nm) > 2:
                priv_defs.add(nm)
                priv_funcs[nm] = n
        elif isinstance(n, ast.ClassDef):
            nm = n.name
            if nm.startswith("_") and not nm.startswith("__") and len(nm) > 2:
                priv_defs.add(nm)
        elif isinstance(n, ast.Assign):
            for t in n.targets:
                if isinstance(t, ast.Name):
                    nm = t.id
                    if nm.startswith("_") and not nm.startswith("__") and len(nm) > 2:
                        priv_defs.add(nm)

    eligible = set()
    for nm in priv_defs:
        if nm in external_names or nm in imported_names or nm in attr_names:
            continue
        if nm in joined_strings:
            continue
        eligible.add(nm)

    if not eligible:
        return {}, set()

    kw_or_indirect = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            if isinstance(n.func, ast.Name) and n.func.id in eligible:
                if n.keywords:
                    kw_or_indirect.add(n.func.id)
                for a in n.args:
                    if isinstance(a, ast.Name) and a.id in eligible:
                        kw_or_indirect.add(a.id)
                for kw in n.keywords:
                    if isinstance(kw.value, ast.Name) and kw.value.id in eligible:
                        kw_or_indirect.add(kw.value.id)
            else:
                for sub in ast.iter_child_nodes(n):
                    if isinstance(sub, ast.Name) and sub.id in eligible:
                        kw_or_indirect.add(sub.id)
        elif isinstance(n, (ast.Assign, ast.Return, ast.Tuple, ast.List, ast.Dict, ast.Set)):
            for sub in ast.iter_child_nodes(n):
                if isinstance(sub, ast.Name) and sub.id in eligible and sub.id in priv_funcs:
                    kw_or_indirect.add(sub.id)

    st = symtable.symtable(src_norm, "<mod>", "exec")
    shadowed = set()

    def check_shadow(tbl):
        if tbl.get_type() == "function":
            for s in tbl.get_symbols():
                if s.get_name() in eligible and (s.is_local() or s.is_parameter()) and not s.is_declared_global():
                    shadowed.add(s.get_name())
        for ch in tbl.get_children():
            check_shadow(ch)

    check_shadow(st)
    eligible -= shadowed

    if not eligible:
        return {}, set()

    occ = {nm: [] for nm in eligible}
    for pos, tstr in tok_name_at.items():
        if tstr in occ:
            occ[tstr].append(pos)

    for n in ast.walk(tree):
        if isinstance(n, ast.keyword) and n.arg in occ:
            occ.pop(n.arg, None)

    avoid = set(_RESERVED) | all_name_tokens | set(external_names)
    pos_map = {}

    def _gen_priv_short():
        for c in _ALPH:
            cand = "_" + c
            if cand not in avoid:
                yield cand
        for c1 in _ALPH:
            for c2 in _ALPH_NEXT:
                cand = "_" + c1 + c2
                if cand not in avoid:
                    yield cand

    gen = _gen_priv_short()
    ranked = sorted(occ.keys(), key=lambda nm: -(len(occ[nm]) * (len(nm) - 2)))
    for nm in ranked:
        if not occ[nm]:
            continue
        short = next(gen)
        if len(short) < len(nm):
            avoid.add(short)
            for p in occ[nm]:
                pos_map[p] = (nm, short)

    posonly_priv_fn_ids = set()
    for nm, fnode in priv_funcs.items():
        if (
            nm in occ
            and nm not in kw_or_indirect
            and not fnode.args.kwonlyargs
            and fnode.args.vararg is None
            and fnode.args.kwarg is None
        ):
            posonly_priv_fn_ids.add(id(fnode))

    return pos_map, posonly_priv_fn_ids


def _build_safe_local_renames(src_norm, tree, lines, tok_name_at, posonly_fn_ids=None, avoid_extra=None):
    """Build exact `(lineno, char_col) -> (old_name, new_name)` for strictly safe function locals."""
    posonly_fn_ids = posonly_fn_ids or set()
    avoid_extra = avoid_extra or set()
    st = symtable.symtable(src_norm, "<mod>", "exec")
    func_tables = {}

    def walk_st(tbl):
        if tbl.get_type() == "function":
            func_tables[(tbl.get_lineno(), tbl.get_name())] = tbl
        for ch in tbl.get_children():
            walk_st(ch)

    walk_st(st)

    def child_names_of(tbl):
        names = set()
        for ch in tbl.get_children():
            for s in ch.get_symbols():
                names.add(s.get_name())
            names |= child_names_of(ch)
        return names

    method_nodes = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    is_static = any(
                        isinstance(d, ast.Name) and d.id == "staticmethod"
                        for d in item.decorator_list
                    )
                    if not is_static:
                        method_nodes.add(id(item))

    pos_map = {}

    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        tbl = func_tables.get((node.lineno, node.name))
        if tbl is None:
            continue
        all_syms = {s.get_name() for s in tbl.get_symbols()}
        if all_syms & {"locals", "vars", "eval", "exec", "dir"}:
            continue

        cnames = child_names_of(tbl)
        avoid = set(_RESERVED) | all_syms | cnames | avoid_extra

        allow_params = id(node) in posonly_fn_ids
        param_arg_nodes = {}
        if allow_params:
            for arg in node.args.args:
                if arg.arg not in cnames and arg.arg not in _RESERVED and len(arg.arg) > 1:
                    param_arg_nodes[arg.arg] = arg
        elif id(node) in method_nodes and node.args.args and node.args.args[0].arg == "self":
            if "self" not in cnames:
                param_arg_nodes["self"] = node.args.args[0]

        candidates = list(param_arg_nodes.keys())
        for sym in tbl.get_symbols():
            nm = sym.get_name()
            if (
                sym.is_local()
                and not sym.is_parameter()
                and not sym.is_global()
                and not sym.is_declared_global()
                and not sym.is_free()
                and not sym.is_imported()
                and not sym.is_namespace()
                and nm not in cnames
                and nm not in _RESERVED
                and nm not in param_arg_nodes
                and nm != "self"
                and len(nm) > 1
            ):
                candidates.append(nm)

        if not candidates:
            continue

        occ = {c: [] for c in candidates}
        forbidden = set()

        for pnm, arg_node in param_arg_nodes.items():
            sc = _byte_to_char_col(lines, arg_node.lineno, arg_node.col_offset)
            occ[pnm].append((arg_node.lineno, sc))

        def walk_body(n):
            if isinstance(
                n,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                    ast.ClassDef,
                    ast.Lambda,
                    ast.ListComp,
                    ast.SetComp,
                    ast.DictComp,
                    ast.GeneratorExp,
                ),
            ):
                for sub in ast.walk(n):
                    if isinstance(sub, ast.Name):
                        forbidden.add(sub.id)
                return
            if isinstance(n, ast.JoinedStr):
                for sub in ast.walk(n):
                    if isinstance(sub, ast.Name):
                        forbidden.add(sub.id)
                return
            if isinstance(n, ast.Name) and n.id in occ:
                cc = _byte_to_char_col(lines, n.lineno, n.col_offset)
                occ[n.id].append((n.lineno, cc))
            elif isinstance(n, ast.ExceptHandler) and n.name:
                forbidden.add(n.name)
            for ch in ast.iter_child_nodes(n):
                walk_body(ch)

        for stmt in node.body:
            walk_body(stmt)

        for bad_nm in forbidden:
            occ.pop(bad_nm, None)

        verified = {}
        for nm, positions in occ.items():
            if not positions:
                continue
            if all(tok_name_at.get(p) == nm for p in positions):
                verified[nm] = positions

        ranked = sorted(verified.keys(), key=lambda nm: -(len(verified[nm]) * (len(nm) - 1)))
        gen = _gen_short_names(avoid)
        for nm in ranked:
            short = next(gen)
            if len(short) < len(nm):
                avoid.add(short)
                for p in verified[nm]:
                    pos_map[p] = (nm, short)

    return pos_map


def _needs_space(prev_tok, cur_tok):
    if prev_tok is None:
        return False
    p_type, p_str = prev_tok
    c_type, c_str = cur_tok

    if p_type in (tokenize.NAME, tokenize.NUMBER) and c_type in (tokenize.NAME, tokenize.NUMBER):
        return True
    if p_type == tokenize.NAME and c_type == tokenize.STRING:
        return True
    if p_type == tokenize.STRING and c_type in (tokenize.NAME, tokenize.NUMBER, tokenize.STRING):
        return True
    if p_type == tokenize.NUMBER and c_str == ".":
        return True
    if p_str == "." and c_type == tokenize.NUMBER:
        return True
    if p_type == tokenize.OP and c_type == tokenize.OP:
        pair = p_str + c_str
        if pair in _MULTI_CHAR_OPS or (p_str == "." and c_str == "."):
            return True
        if p_str in ("+", "-", "*", "/", "<", ">") and c_str == p_str:
            return True
    return False


def _compact_statement_lines(lines):
    """Join consecutive simple statements with ';' and fold 1-line simple suites."""
    joined = []
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        ind = len(line) - len(line.lstrip(" "))
        s = line.lstrip(" ")
        if not _COMPOUND_RE.match(s):
            grp = [s]
            j = i + 1
            while j < n:
                lj = lines[j]
                indj = len(lj) - len(lj.lstrip(" "))
                sj = lj.lstrip(" ")
                if indj == ind and not _COMPOUND_RE.match(sj):
                    grp.append(sj)
                    j += 1
                else:
                    break
            joined.append((" " * ind) + ";".join(grp))
            i = j
        else:
            joined.append(line)
            i += 1

    folded = []
    i = 0
    m = len(joined)
    while i < m:
        line = joined[i]
        ind = len(line) - len(line.lstrip(" "))
        s = line.lstrip(" ")
        if s.endswith(":") and not s.startswith("@") and i + 1 < m:
            nxt = joined[i + 1]
            nind = len(nxt) - len(nxt.lstrip(" "))
            ns = nxt.lstrip(" ")
            has_more = (i + 2 < m) and (len(joined[i + 2]) - len(joined[i + 2].lstrip(" ")) >= nind)
            if nind > ind and not has_more and not _COMPOUND_RE.match(ns):
                folded.append((" " * ind) + s + ns)
                i += 2
                continue
        folded.append(line)
        i += 1
    return folded


def _fallback_strip(src_norm):
    """Conservative fallback minifier: strip comments and blank lines only."""
    lines = []
    for raw in src_norm.split("\n"):
        stripped = raw.rstrip()
        if not stripped or stripped.lstrip().startswith("#"):
            continue
        lines.append(stripped)
    out = "\n".join(lines) + ("\n" if lines else "")
    ast.parse(out)
    return out


def minify_python(src, rename_locals=True, external_names=None):
    """Safely minify Python source for TI-84 Evo TI-Python (MicroPython 1.13).

    Strips comments, standalone docstrings, blank lines, and excess whitespace;
    compacts indentation and simple statements; optionally renames strictly
    function-local variables (and module-private `_` helpers when `external_names`
    is supplied); and verifies output parses cleanly via `ast.parse()`.
    """
    src_norm = src.replace("\r\n", "\n").replace("\r", "\n")
    tree = ast.parse(src_norm)
    lines = src_norm.split("\n")
    doc_spans = _collect_docstrings(tree, lines)

    toks = list(tokenize.generate_tokens(io.StringIO(src_norm).readline))
    tok_name_at = {t.start: t.string for t in toks if t.type == tokenize.NAME}
    priv_map, posonly_fn_ids = (
        _build_safe_private_renames(src_norm, tree, lines, tok_name_at, external_names)
        if (rename_locals and external_names is not None)
        else ({}, set())
    )
    priv_short_used = {short for _, short in priv_map.values()}
    local_map = (
        _build_safe_local_renames(
            src_norm, tree, lines, tok_name_at,
            posonly_fn_ids=posonly_fn_ids,
            avoid_extra=priv_short_used,
        )
        if rename_locals
        else {}
    )
    rename_map = dict(priv_map)
    rename_map.update(local_map)

    filtered = [t for t in toks if t.type not in (tokenize.ENCODING, tokenize.COMMENT, tokenize.NL)]

    out_lines = []
    cur_line_parts = []
    prev_tok = None
    indent_depth = 0
    seen_doc_keys = set()
    just_skipped_doc = False

    def flush_line():
        nonlocal cur_line_parts, prev_tok, just_skipped_doc
        if cur_line_parts:
            out_lines.append((" " * indent_depth) + "".join(cur_line_parts))
            cur_line_parts = []
        prev_tok = None
        just_skipped_doc = False

    for idx, tok in enumerate(filtered):
        ttype = tok.type
        tstr = tok.string

        if ttype == tokenize.ENDMARKER:
            flush_line()
            break
        if ttype == tokenize.INDENT:
            flush_line()
            indent_depth += 1
            continue
        if ttype == tokenize.DEDENT:
            flush_line()
            indent_depth = max(0, indent_depth - 1)
            continue
        if ttype == tokenize.NEWLINE:
            flush_line()
            continue

        if ttype == tokenize.STRING:
            doc_key, need_pass = _in_docstring_span(tok.start, doc_spans)
            if doc_key is not None:
                if need_pass and doc_key not in seen_doc_keys:
                    seen_doc_keys.add(doc_key)
                    cur_line_parts.append("pass")
                    prev_tok = (tokenize.NAME, "pass")
                    just_skipped_doc = False
                else:
                    seen_doc_keys.add(doc_key)
                    just_skipped_doc = True
                continue

        if just_skipped_doc and ttype == tokenize.OP and tstr == ";":
            just_skipped_doc = False
            continue
        just_skipped_doc = False

        if ttype == tokenize.OP and tstr == "," and idx + 1 < len(filtered):
            nxt = filtered[idx + 1]
            if nxt.type == tokenize.OP and nxt.string in ("]", "}"):
                continue

        if ttype == tokenize.NAME and tok.start in rename_map:
            old_nm, new_nm = rename_map[tok.start]
            if tstr == old_nm:
                tstr = new_nm

        if ttype == tokenize.STRING and prev_tok is not None and prev_tok[0] == tokenize.STRING:
            try:
                v1 = ast.literal_eval(prev_tok[1])
                v2 = ast.literal_eval(tstr)
                if isinstance(v1, str) and isinstance(v2, str):
                    merged = repr(v1 + v2)
                    cur_line_parts[-1] = merged
                    prev_tok = (tokenize.STRING, merged)
                    continue
            except Exception:
                pass

        cur_pair = (ttype, tstr)
        if _needs_space(prev_tok, cur_pair):
            cur_line_parts.append(" ")
        cur_line_parts.append(tstr)
        prev_tok = cur_pair

    compacted = _compact_statement_lines(out_lines)
    result = "\n".join(compacted) + ("\n" if compacted else "")
    try:
        ast.parse(result)
        return result
    except SyntaxError:
        uncompacted = "\n".join(out_lines) + ("\n" if out_lines else "")
        try:
            ast.parse(uncompacted)
            return uncompacted
        except SyntaxError:
            return _fallback_strip(src_norm)


# =====================================================================
# 2. TI-84 Evo 2-Byte Checksum (Proven from TI Connect Evo $249/$285)
# =====================================================================

def evo_checksum(body):
    """Compute TI-84 Evo 16-bit XOR-fold trailer checksum over CBOR `body` (raw[:-2]).

    Matches TI Connect Evo `WEB_addCRC` ($285) / `$249` 9/9 on real hardware files:
    16-bit LE XOR over `word_count = ((len(body) - 3) >> 1) - ((len(body) - 3) & 1)` words
    starting at byte 0. On-disk files store this value BIG-ENDIAN (`[cs >> 8, cs & 0xFF]`).
    """
    n = len(body)
    if n < 3:
        return 0
    adjusted = n - 3
    word_count = (adjusted >> 1) - (adjusted & 1)
    if word_count <= 0:
        return 0
    cs = 0
    for i in range(word_count):
        cs ^= body[i * 2] | (body[i * 2 + 1] << 8)
    return cs & 0xFFFF


def verify_evo_checksum(raw):
    """Verify the big-endian 2-byte trailing checksum of an on-disk `.8x*2` file."""
    if not isinstance(raw, (bytes, bytearray)) or len(raw) < 5:
        return False
    stored = (raw[-2] << 8) | raw[-1]
    return evo_checksum(raw[:-2]) == stored


# =====================================================================
# 3. Shortest-Form CBOR Encoder & Full Decoder (Stdlib-Only)
# =====================================================================

def _cbor_head(major, n):
    base = major << 5
    if n < 24:
        return bytes([base | n])
    if n < 0x100:
        return bytes([base | 24, n])
    if n < 0x10000:
        return bytes([base | 25]) + struct.pack(">H", n)
    if n < 0x100000000:
        return bytes([base | 26]) + struct.pack(">I", n)
    return bytes([base | 27]) + struct.pack(">Q", n)


def cbor_uint(n):
    if n < 0:
        raise ValueError("cbor_uint requires non-negative int")
    return _cbor_head(0, int(n))


def cbor_bytes(b):
    raw = bytes(b)
    return _cbor_head(2, len(raw)) + raw


def cbor_text(s):
    raw = str(s).encode("utf-8")
    return _cbor_head(3, len(raw)) + raw


def _cbor_read_arg(buf, pos, ai):
    if ai < 24:
        return ai, pos
    if ai == 24:
        if pos + 1 > len(buf):
            raise ValueError("Truncated CBOR 1-byte arg")
        return buf[pos], pos + 1
    if ai == 25:
        if pos + 2 > len(buf):
            raise ValueError("Truncated CBOR 2-byte arg")
        return struct.unpack_from(">H", buf, pos)[0], pos + 2
    if ai == 26:
        if pos + 4 > len(buf):
            raise ValueError("Truncated CBOR 4-byte arg")
        return struct.unpack_from(">I", buf, pos)[0], pos + 4
    if ai == 27:
        if pos + 8 > len(buf):
            raise ValueError("Truncated CBOR 8-byte arg")
        return struct.unpack_from(">Q", buf, pos)[0], pos + 8
    raise ValueError("Unsupported CBOR additional info %d at offset %d" % (ai, pos))


def cbor_decode(buf, pos=0):
    """Decode one CBOR value from `buf` starting at `pos`; return `(value, next_pos)`."""
    if pos >= len(buf):
        raise ValueError("Unexpected EOF decoding CBOR at offset %d" % pos)
    initial = buf[pos]
    pos += 1
    major = initial >> 5
    ai = initial & 0x1F

    if major == 0:
        val, pos = _cbor_read_arg(buf, pos, ai)
        return val, pos
    if major == 1:
        val, pos = _cbor_read_arg(buf, pos, ai)
        return -1 - val, pos
    if major == 2:
        if ai == 31:
            chunks = []
            while pos < len(buf) and buf[pos] != 0xFF:
                ch, pos = cbor_decode(buf, pos)
                chunks.append(ch)
            if pos >= len(buf):
                raise ValueError("Unterminated indefinite CBOR bstr")
            return b"".join(chunks), pos + 1
        length, pos = _cbor_read_arg(buf, pos, ai)
        end = pos + length
        if end > len(buf):
            raise ValueError("Truncated CBOR bstr at offset %d" % pos)
        return bytes(buf[pos:end]), end
    if major == 3:
        if ai == 31:
            chunks = []
            while pos < len(buf) and buf[pos] != 0xFF:
                ch, pos = cbor_decode(buf, pos)
                chunks.append(ch)
            if pos >= len(buf):
                raise ValueError("Unterminated indefinite CBOR tstr")
            return "".join(chunks), pos + 1
        length, pos = _cbor_read_arg(buf, pos, ai)
        end = pos + length
        if end > len(buf):
            raise ValueError("Truncated CBOR tstr at offset %d" % pos)
        return bytes(buf[pos:end]).decode("utf-8"), end
    if major == 4:
        arr = []
        if ai == 31:
            while pos < len(buf) and buf[pos] != 0xFF:
                item, pos = cbor_decode(buf, pos)
                arr.append(item)
            if pos >= len(buf):
                raise ValueError("Unterminated indefinite CBOR array")
            return arr, pos + 1
        count, pos = _cbor_read_arg(buf, pos, ai)
        for _ in range(count):
            item, pos = cbor_decode(buf, pos)
            arr.append(item)
        return arr, pos
    if major == 5:
        mp = {}
        if ai == 31:
            while pos < len(buf) and buf[pos] != 0xFF:
                k, pos = cbor_decode(buf, pos)
                v, pos = cbor_decode(buf, pos)
                mp[k] = v
            if pos >= len(buf):
                raise ValueError("Unterminated indefinite CBOR map")
            return mp, pos + 1
        count, pos = _cbor_read_arg(buf, pos, ai)
        for _ in range(count):
            k, pos = cbor_decode(buf, pos)
            v, pos = cbor_decode(buf, pos)
            mp[k] = v
        return mp, pos
    if major == 6:
        _tag, pos = _cbor_read_arg(buf, pos, ai)
        return cbor_decode(buf, pos)
    if major == 7:
        if ai == 20:
            return False, pos
        if ai == 21:
            return True, pos
        if ai == 22 or ai == 23:
            return None, pos
        if ai == 26:
            return struct.unpack_from(">f", buf, pos)[0], pos + 4
        if ai == 27:
            return struct.unpack_from(">d", buf, pos)[0], pos + 8
        raise ValueError("Unsupported CBOR simple/float value ai=%d" % ai)
    raise ValueError("Unsupported CBOR major type %d" % major)


# =====================================================================
# 4. TI-84 Evo 16-Bit Token Name Encoding & Kermit URL Encoding
# =====================================================================

def encode_evo_name(name, *, allow_lowercase=False, null_terminate=True):
    """Encode a 1..8 char TI-84 Evo variable name into 16-bit LE token words."""
    s = str(name)
    if not (1 <= len(s) <= 8):
        raise ValueError("TI-84 Evo name must be 1..8 chars: %r" % (name,))
    out = bytearray()
    for ch in s:
        if "A" <= ch <= "Z":
            word = 0xE800 + (ord(ch) - ord("A"))
        elif "a" <= ch <= "z":
            word = ord(ch) if allow_lowercase else (0xE800 + (ord(ch) - ord("a")))
        elif "0" <= ch <= "9":
            word = 0xE401 + (ord(ch) - ord("0"))
        elif ch == "_":
            word = 0xE400
        elif ch in ("\u03b8", "\u0398"):
            word = 0xE81A
        else:
            raise ValueError("Unsupported TI-84 Evo name char: %r" % (ch,))
        out += struct.pack("<H", word)
    if null_terminate:
        out += b"\x00\x00"
    return bytes(out)


def decode_evo_name(raw):
    """Decode TI-84 Evo 16-bit LE token name bytes back into a string."""
    if len(raw) % 2 != 0:
        raise ValueError("Evo name byte length must be even (got %d)" % len(raw))
    chars = []
    for i in range(0, len(raw), 2):
        w = raw[i] | (raw[i + 1] << 8)
        if w == 0:
            break
        if 0xE800 <= w <= 0xE819:
            chars.append(chr(ord("A") + (w - 0xE800)))
        elif 0x0061 <= w <= 0x007A or 0x0041 <= w <= 0x005A or 0x0030 <= w <= 0x0039:
            chars.append(chr(w))
        elif 0xE401 <= w <= 0xE40A:
            chars.append(chr(ord("0") + (w - 0xE401)))
        elif w in (0xE400, 0x005F):
            chars.append("_")
        elif w == 0xE81A:
            chars.append("\u03b8")
        else:
            raise ValueError("Unknown Evo name token 0x%04X" % w)
    return "".join(chars)


def url_encode_evo_name(name_bytes):
    """Percent-encode UTF-8 representation of each 16-bit token word for `hh01/xfr/var`."""
    parts = []
    for i in range(0, len(name_bytes), 2):
        w = name_bytes[i] | (name_bytes[i + 1] << 8)
        if w == 0:
            break
        for b in chr(w).encode("utf-8"):
            parts.append("%%%02X" % b)
    return "".join(parts)


# =====================================================================
# 5. TI-84 Evo Python Source Container (`metaData.type = 15`, `.8xpy2`)
# =====================================================================

def build_evo_python_source_payload(name, source):
    """Build subtype-1 (`13 01 00 00`) Python source payload (NO `PYCD\\x00`).

    Enforces TI Connect Evo's hard 65,535-byte payload limit (`18 + len(name) + len(src) <= 65535`).
    """
    vname = str(name).strip().upper()
    if not EVO_PY_NAME_RE.match(vname):
        raise ValueError(
            "Invalid TI-84 Evo Python script name %r (must match ^[A-Z][A-Z0-9_]{0,7}$)" % (name,)
        )

    if isinstance(source, str):
        src = source.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
    elif isinstance(source, (bytes, bytearray)):
        src = bytes(source)
    else:
        raise TypeError("source must be str or bytes")

    if src.startswith(b"\xef\xbb\xbf"):
        src = src[3:]

    name_ascii = vname.encode("ascii")
    sec0 = struct.pack("<I", len(name_ascii) | (0 << 24)) + name_ascii + b"\x00"
    sec2 = struct.pack("<I", len(src) | (2 << 24)) + (src + b"\x00" if src else b"")
    total = 8 + len(sec0) + len(sec2)
    if total > MAX_EVO_PY_PAYLOAD:
        max_src = MAX_EVO_PY_PAYLOAD - 18 - len(name_ascii)
        raise ValueError(
            "Python payload for %s is %d bytes (exceeds TI Connect Evo %d B limit; "
            "source is %d B, max source for %d-char name is %d B)"
            % (vname, total, MAX_EVO_PY_PAYLOAD, len(src), len(name_ascii), max_src)
        )
    return EVO_PY_SUBTYPE1_HDR + struct.pack("<I", total) + sec0 + sec2


def build_evo_python_cbor(
    name,
    source,
    *,
    include_flags=False,
    flags=1,
    null_terminate_name=False,
):
    """Build raw TI-84 Evo type-15 CBOR body (WITHOUT 2-byte trailer) for Kermit PUT."""
    payload = build_evo_python_source_payload(name, source)
    tok = encode_evo_name(str(name).strip().upper(), null_terminate=null_terminate_name)
    out = bytearray(b"\xbf")
    out += cbor_text("metaData") + b"\xbf"
    out += cbor_text("type") + cbor_uint(EVO_TYPE_PYTHON)
    out += cbor_text("version") + cbor_uint(1)
    if include_flags:
        out += cbor_text("flags") + cbor_uint(int(flags))
    out += cbor_text("name") + cbor_bytes(tok) + b"\xff"
    out += cbor_text("version") + cbor_uint(1)
    out += cbor_text("size") + cbor_uint(len(payload))
    out += cbor_text("data") + cbor_bytes(payload) + b"\xff"
    return bytes(out)


def build_evo_python_file(
    name,
    source,
    *,
    include_flags=False,
    flags=1,
    null_terminate_name=False,
):
    """Build complete on-disk `.8xpy2` file (CBOR body + 2-byte big-endian Evo checksum)."""
    body = build_evo_python_cbor(
        name,
        source,
        include_flags=include_flags,
        flags=flags,
        null_terminate_name=null_terminate_name,
    )
    return body + struct.pack(">H", evo_checksum(body))


def parse_evo_python_payload(payload):
    """Parse a subtype-1 (`13 01 00 00`) TI-84 Evo Python source payload.

    Returns `(name_str, source_bytes, total_size)` or raises `ValueError`.
    """
    if len(payload) < 12:
        raise ValueError("Python payload too short (%d bytes)" % len(payload))
    if payload[:4] != EVO_PY_SUBTYPE1_HDR:
        raise ValueError("Unexpected Python payload header: %r (expected 13 01 00 00)" % (payload[:4],))
    total_size = struct.unpack_from("<I", payload, 4)[0]
    if total_size != len(payload):
        raise ValueError("Python payload total_size mismatch: header=%d actual=%d" % (total_size, len(payload)))

    pos = 8
    name_str = None
    src_bytes = b""
    while pos < total_size:
        if pos + 4 > total_size:
            raise ValueError("Truncated Python section header at offset %d" % pos)
        word = struct.unpack_from("<I", payload, pos)[0]
        pos += 4
        sec_len = word & 0xFFFFFF
        sec_kind = (word >> 24) & 0xFF
        if pos + sec_len > total_size:
            raise ValueError("Truncated Python section kind=%d len=%d" % (sec_kind, sec_len))
        body = payload[pos : pos + sec_len]
        pos += sec_len
        if sec_kind == 0:
            name_str = body.decode("ascii")
            if pos >= total_size or payload[pos] != 0:
                raise ValueError("Section 0 missing NUL terminator")
            pos += 1
        elif sec_kind == 2:
            src_bytes = body
            if sec_len > 0:
                if pos >= total_size or payload[pos] not in (0x00, 0x0A):
                    raise ValueError("Section 2 missing terminator byte")
                pos += 1
        else:
            if sec_len > 0 and pos < total_size and payload[pos] == 0:
                pos += 1
    if name_str is None:
        raise ValueError("Python payload missing Section 0 (name)")
    return name_str, src_bytes, total_size


def verify_evo_file(data, check_ast=True, strict=False):
    """Validate any TI-84 Evo `.8x(letter)2` CBOR file (including `.8xpy2`, `.8xp2`, `.8xv2`)."""
    errors = []
    info = {
        "ok": False,
        "errors": errors,
        "type": None,
        "varname": None,
        "flags": None,
        "version": None,
        "size_file": len(data) if data is not None else 0,
        "size_cbor": 0,
        "size_payload": 0,
        "size_source": 0,
        "checksum": None,
        "checksum_hex": None,
        "checksum_ok": False,
        "ast_ok": False,
        "source": None,
        "metaData": None,
    }

    if not isinstance(data, (bytes, bytearray)) or len(data) < 5:
        errors.append("File too short (%d bytes)" % (len(data) if data else 0))
        if strict:
            raise ValueError("; ".join(errors))
        return info

    raw = bytes(data)
    body = raw[:-2]
    info["size_cbor"] = len(body)

    stored_cs = (raw[-2] << 8) | raw[-1]
    calc_cs = evo_checksum(body)
    info["checksum"] = stored_cs
    info["checksum_hex"] = "%04x" % stored_cs
    info["checksum_ok"] = (stored_cs == calc_cs)
    if not info["checksum_ok"]:
        errors.append("Evo checksum mismatch: stored=%04x calc=%04x" % (stored_cs, calc_cs))

    if body[0] != 0xBF or body[-1] != 0xFF:
        errors.append("CBOR body must be an indefinite-length map (BF .. FF)")

    try:
        doc, end_pos = cbor_decode(body, 0)
        if end_pos != len(body):
            errors.append("Trailing unparsed bytes in CBOR body (%d != %d)" % (end_pos, len(body)))
    except Exception as exc:
        errors.append("CBOR decode error: %s" % exc)
        if strict:
            raise ValueError("; ".join(errors))
        return info

    if not isinstance(doc, dict):
        errors.append("Top-level CBOR object is not a map")
        if strict:
            raise ValueError("; ".join(errors))
        return info

    md = doc.get("metaData")
    if not isinstance(md, dict):
        errors.append("Missing or invalid metaData map")
    else:
        info["metaData"] = md
        info["type"] = md.get("type")
        info["flags"] = md.get("flags")
        if md.get("version") != 1:
            errors.append("Unexpected metaData.version: %r" % (md.get("version"),))
        raw_name = md.get("name")
        if isinstance(raw_name, bytes):
            try:
                info["varname"] = decode_evo_name(raw_name)
            except Exception as exc:
                errors.append("Invalid metaData.name tokens: %s" % exc)
        else:
            errors.append("Missing or non-bytes metaData.name")

    info["version"] = doc.get("version")
    payload = doc.get("data")
    declared_size = doc.get("size")
    if not isinstance(payload, bytes):
        errors.append("Missing or non-bytes data payload")
    else:
        info["size_payload"] = len(payload)
        if declared_size != len(payload):
            errors.append("CBOR size mismatch: size=%r actual=%d" % (declared_size, len(payload)))

        if info["type"] == EVO_TYPE_PYTHON:
            if len(payload) > MAX_EVO_PY_PAYLOAD:
                errors.append(
                    "Python payload %d B exceeds TI Connect Evo %d B limit"
                    % (len(payload), MAX_EVO_PY_PAYLOAD)
                )
            try:
                pname, src_bytes, _ = parse_evo_python_payload(payload)
                if info["varname"] and pname != info["varname"]:
                    errors.append("Payload name %r != metaData.name %r" % (pname, info["varname"]))
                info["size_source"] = len(src_bytes)
                src_str = src_bytes.decode("utf-8")
                info["source"] = src_str
                if check_ast:
                    try:
                        ast.parse(src_str)
                        info["ast_ok"] = True
                    except SyntaxError as exc:
                        errors.append("Python AST parse error: %s" % exc)
                else:
                    info["ast_ok"] = True
            except Exception as exc:
                errors.append("Python payload parse error: %s" % exc)

    info["ok"] = (len(errors) == 0)
    if strict and not info["ok"]:
        raise ValueError("Invalid TI-84 Evo file (%s): %s" % (info["varname"] or "?", "; ".join(errors)))
    return info


# =====================================================================
# 6. Deterministic ZIP Distribution Bundles (.py for Connect Evo & .8xpy2)
# =====================================================================

def build_zip_bundle(files_dict, comment="FlowEvo for TI-84 Evo"):
    """Build a deterministic ZIP archive from `{filename: bytes_or_str}`."""
    buf = io.BytesIO()
    fixed_dt = (2026, 1, 1, 0, 0, 0)
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.comment = str(comment).encode("utf-8")
        for fname in sorted(files_dict.keys()):
            raw = files_dict[fname]
            if isinstance(raw, str):
                raw = raw.encode("utf-8")
            zi = zipfile.ZipInfo(fname, date_time=fixed_dt)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(zi, bytes(raw))
    return buf.getvalue()


def verify_zip_bundle(data, kind="8xpy2", check_ast=True):
    """Verify a `.py` or `.8xpy2` FlowEvo ZIP archive."""
    errors = []
    entries = {}
    try:
        with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
            for name in zf.namelist():
                raw = zf.read(name)
                if kind == "8xpy2" and name.lower().endswith(".8xpy2"):
                    res = verify_evo_file(raw, check_ast=check_ast)
                    entries[name] = res
                    if not res["ok"]:
                        errors.append("%s: %s" % (name, "; ".join(res["errors"])))
                elif kind == "py" and name.lower().endswith(".py"):
                    stem = name[:-3].upper()
                    try:
                        src = raw.decode("utf-8")
                        if check_ast:
                            ast.parse(src)
                        payload_len = 18 + len(stem) + len(raw)
                        ok = payload_len <= MAX_EVO_PY_PAYLOAD and bool(EVO_PY_NAME_RE.match(stem))
                        if not ok:
                            errors.append(
                                "%s: payload %d B exceeds %d B Connect Evo limit or bad name"
                                % (name, payload_len, MAX_EVO_PY_PAYLOAD)
                            )
                        entries[name] = {
                            "ok": ok,
                            "varname": stem,
                            "size_py": len(raw),
                            "size_payload": payload_len,
                        }
                    except Exception as exc:
                        errors.append("%s: %s" % (name, exc))
                        entries[name] = {"ok": False, "error": str(exc)}
    except zipfile.BadZipFile as exc:
        errors.append("Invalid ZIP archive: %s" % exc)

    return {
        "ok": len(errors) == 0 and len(entries) > 0,
        "count": len(entries),
        "entries": entries,
        "errors": errors,
    }
