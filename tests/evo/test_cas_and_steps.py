#!/usr/bin/env python3
"""Comprehensive verification suite for FlowEvo:
  1. CircuitPython & TI-84 Evo packaging compliance audit (AST, filenames, imports)
  2. CAS core (fecore, fecas): parsing, exact arithmetic, factoring, algebra, Calc 1-2
  3. Step-by-step solver (festep) & modular packs (fepksr, fepkvc, fepkde, fepkst)
     + FlowCE factorcheck-style algebraic equivalence check on every factoring step
     + graceful degradation when optional fepk* packs are absent
  4. TI-84 Evo .8xv (PYCD) & .b84 packager binary audit & RAM/Archive budget checks

Run with:
    python -B tests/evo/test_cas_and_steps.py
"""
import ast
import base64
import cmath
import json
import math
import os
import re
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
EVO_DIR = os.path.join(REPO_ROOT, "evo")
TOOLS_EVO_DIR = os.path.join(REPO_ROOT, "tools", "evo")
DIST_EVO_DIR = os.path.join(REPO_ROOT, "dist", "evo")
FACTOR_CORPUS_DIR = os.path.join(REPO_ROOT, "tests", "host", "factor")

for p in (EVO_DIR, TOOLS_EVO_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

ALLOWED_STDLIB_IMPORTS = {
    "math",
    "random",
    "time",
    "sys",
    "gc",
    "ti_draw",
    "ti_system",
    "ti_plotlib",
}

FORBIDDEN_STDLIB_IMPORTS = {
    "re",
    "typing",
    "dataclasses",
    "collections",
    "itertools",
    "functools",
    "json",
    "os",
    "pathlib",
    "numpy",
    "sympy",
    "fractions",
    "decimal",
    "cmath",
    "operator",
    "copy",
    "string",
    "io",
    "struct",
    "__future__",
}

VALID_EVO_FILENAME_RE = re.compile(r"^[a-z][a-z0-9]{0,7}\.py$")
VALID_VARNAME_RE = re.compile(r"^[A-Z][A-Z0-9]{0,7}$")

SPEC2D_TAGS = {
    "sym",
    "num",
    "op",
    "row",
    "paren",
    "frac",
    "pow",
    "sub",
    "sqrt",
    "abs",
    "int",
    "sum",
    "lim",
    "deriv",
    "logb",
    "mat",
    "box",
    "caret",
}

RAM_BUDGET_BYTES = 512 * 1024        # 524,288 bytes
ARCHIVE_BUDGET_BYTES = 3 * 1024 * 1024  # 3,145,728 bytes
MAX_EVO_PY_PAYLOAD = 65535           # Hard TI Connect Evo ($234) limit: 18 + len(name) + len(src) <= 65535


# ---------------------------------------------------------------------------
# Helpers: spec2d validator, text normalizer, factor counter, numeric oracle
# ---------------------------------------------------------------------------

def validate_spec2d(spec, path="root"):
    """Recursively validate a FlowEvo spec2d tuple. Raises AssertionError on invalid structure."""
    if not isinstance(spec, (tuple, list)) or len(spec) < 1:
        raise AssertionError(f"{path}: spec2d must be non-empty tuple, got {type(spec).__name__}: {spec!r}")
    tag = spec[0]
    if tag not in SPEC2D_TAGS:
        raise AssertionError(f"{path}: unknown spec2d tag {tag!r} in {spec!r}")
    if tag in ("sym", "num", "op"):
        if len(spec) != 2 or not isinstance(spec[1], str):
            raise AssertionError(f"{path}: ({tag!r}, str) expected, got {spec!r}")
    elif tag == "caret":
        if len(spec) != 1:
            raise AssertionError(f"{path}: ('caret',) expected, got {spec!r}")
    elif tag == "row":
        if len(spec) != 2 or not isinstance(spec[1], (list, tuple)):
            raise AssertionError(f"{path}: ('row', [spec,...]) expected, got {spec!r}")
        for i, child in enumerate(spec[1]):
            validate_spec2d(child, f"{path}.row[{i}]")
    elif tag in ("paren", "abs"):
        if len(spec) != 2:
            raise AssertionError(f"{path}: ({tag!r}, inner) expected, got {spec!r}")
        validate_spec2d(spec[1], f"{path}.{tag}")
    elif tag in ("frac", "pow", "sub", "logb"):
        if len(spec) != 3:
            raise AssertionError(f"{path}: ({tag!r}, a, b) expected, got {spec!r}")
        validate_spec2d(spec[1], f"{path}.{tag}[0]")
        validate_spec2d(spec[2], f"{path}.{tag}[1]")
    elif tag == "sqrt":
        if len(spec) not in (2, 3):
            raise AssertionError(f"{path}: ('sqrt', rad, idx_or_None) expected, got {spec!r}")
        validate_spec2d(spec[1], f"{path}.sqrt.rad")
        if len(spec) == 3 and spec[2] is not None:
            validate_spec2d(spec[2], f"{path}.sqrt.idx")
    elif tag == "int":
        if len(spec) != 5:
            raise AssertionError(f"{path}: ('int', body, var, lo, hi) expected, got {spec!r}")
        validate_spec2d(spec[1], f"{path}.int.body")
        if not isinstance(spec[2], (str, tuple, list)):
            raise AssertionError(f"{path}.int.var invalid: {spec[2]!r}")
        if isinstance(spec[2], (tuple, list)):
            validate_spec2d(spec[2], f"{path}.int.var")
        if spec[3] is not None:
            validate_spec2d(spec[3], f"{path}.int.lo")
        if spec[4] is not None:
            validate_spec2d(spec[4], f"{path}.int.hi")
    elif tag == "sum":
        if len(spec) != 5:
            raise AssertionError(f"{path}: ('sum', body, var, lo, hi) expected, got {spec!r}")
        validate_spec2d(spec[1], f"{path}.sum.body")
        if isinstance(spec[2], (tuple, list)):
            validate_spec2d(spec[2], f"{path}.sum.var")
        if spec[3] is not None:
            validate_spec2d(spec[3], f"{path}.sum.lo")
        if spec[4] is not None:
            validate_spec2d(spec[4], f"{path}.sum.hi")
    elif tag == "lim":
        if len(spec) != 5:
            raise AssertionError(f"{path}: ('lim', body, var, target, dir) expected, got {spec!r}")
        validate_spec2d(spec[1], f"{path}.lim.body")
        if isinstance(spec[2], (tuple, list)):
            validate_spec2d(spec[2], f"{path}.lim.var")
        validate_spec2d(spec[3], f"{path}.lim.target")
    elif tag == "deriv":
        if len(spec) != 4:
            raise AssertionError(f"{path}: ('deriv', body, var, order) expected, got {spec!r}")
        validate_spec2d(spec[1], f"{path}.deriv.body")
    elif tag == "mat":
        if len(spec) != 2 or not isinstance(spec[1], (list, tuple)):
            raise AssertionError(f"{path}: ('mat', [[spec,...],...]) expected, got {spec!r}")
        for r_i, row in enumerate(spec[1]):
            if not isinstance(row, (list, tuple)):
                raise AssertionError(f"{path}.mat[{r_i}] must be list/tuple")
            for c_i, cell in enumerate(row):
                validate_spec2d(cell, f"{path}.mat[{r_i}][{c_i}]")
    elif tag == "box":
        if len(spec) != 4:
            raise AssertionError(f"{path}: ('box', label, inner, focused) expected, got {spec!r}")
        if spec[2] is not None:
            validate_spec2d(spec[2], f"{path}.box.inner")


def normalize_math_text(s):
    """Normalize textbook unicode symbols to ASCII for algebraic inspection helpers."""
    if not isinstance(s, str):
        s = str(s)
    repl = [
        ("\u2212", "-"),   # unicode minus
        ("\u2013", "-"),   # en dash
        ("\u00b7", "*"),   # middle dot
        ("\u00d7", "*"),   # multiplication sign
        ("\u00f7", "/"),   # division sign
        ("\u03c0", "pi"),
        ("\u221e", "oo"),
        ("\u00b2", "^2"),
        ("\u00b3", "^3"),
        ("\u2074", "^4"),
        ("\u2075", "^5"),
        ("\u2076", "^6"),
        ("\u2077", "^7"),
        ("\u2078", "^8"),
        ("\u2079", "^9"),
        ("\u221a", "sqrt"),
        ("\u2264", "<="),
        ("\u2265", ">="),
        ("\u2032", "'"),
    ]
    for a, b in repl:
        s = s.replace(a, b)
    return s.strip()


def _toplevel(s, seps):
    d, out = 0, []
    for i, c in enumerate(s):
        if c in "([{":
            d += 1
        elif c in ")]}":
            d -= 1
        elif d == 0 and c in seps:
            out.append(i)
    return out


def _split_top(s, sep):
    cuts = _toplevel(s, sep)
    if sep == "=":
        cuts = [
            i for i in cuts
            if (i == 0 or s[i - 1] not in "<>!=") and (i + 1 >= len(s) or s[i + 1] != "=")
        ]
    parts, last = [], 0
    for i in cuts:
        parts.append(s[last:i])
        last = i + 1
    parts.append(s[last:])
    return [p.strip() for p in parts]


def _strip_parens(s):
    s = s.strip()
    while s.startswith("(") and s.endswith(")"):
        d = 0
        for i, c in enumerate(s):
            d += (c == "(") - (c == ")")
            if d == 0 and i < len(s) - 1:
                return s
        s = s[1:-1].strip()
    return s


def _make_explicit_mul(s):
    s = normalize_math_text(s)
    # Remove spaces around * / ^ for reliable splitting
    s = re.sub(r"\s+", " ", s)
    # Insert * between digit and letter/(, between ) and letter/digit/(, and between adjacent single-letter vars like xy in monomials?
    # Careful not to split function names like sin, cos, sqrt, pi.
    s = re.sub(r"(\d)([A-Za-z(])", r"\1*\2", s)
    s = re.sub(r"\)([A-Za-z\d(])", r")*\1", s)
    # Insert * between single variable followed by '(' if not a known func
    funcs = {"sin", "cos", "tan", "csc", "sec", "cot", "asin", "acos", "atan",
             "arcsin", "arccos", "arctan", "ln", "log", "sqrt", "abs", "exp", "factor"}
    def _var_paren(m):
        tok = m.group(1)
        if tok in funcs:
            return m.group(0)
        return tok + "*("
    s = re.sub(r"\b([A-Za-z][A-Za-z0-9]*)\(", _var_paren, s)
    # Handle space-separated implicit multiplication like "x y" or "x (y+1)"
    s = re.sub(r"([A-Za-z0-9)])\s+([A-Za-z(])", r"\1*\2", s)
    return s


def _has_var(s):
    return bool(re.search(r"\b(?!pi\b|e\b|i\b)[A-Za-z_]\w*\b(?!\s*\()", s))


def count_nonconst_factors(expr_str):
    """Count non-constant factors in a factored expression (adapted from FlowCE factorcheck.py).
    Multiplicity counts: (x-1)^2 has 2 factors; x*y*(x+1) has 3 factors; 3*(x+2) has 1 factor.
    """
    e = _strip_parens(_make_explicit_mul(expr_str))
    if e.startswith("-"):
        e = e[1:].strip()
    if not _has_var(e):
        return 0
    # Top-level sum is a single factor
    if [i for i in _toplevel(e, "+-") if i > 0 and e[i - 1] not in "*/^(eE "]:
        return 1
    n = 0
    for piece in _split_top(e, "*"):
        for k, q in enumerate(_split_top(piece, "/")):
            if k:
                continue  # denominator is not a numerator factor
            q = q.strip()
            if q.startswith("-"):
                q = q[1:].strip()
            pw = _split_top(q, "^")
            q_stripped = _strip_parens(q)
            if len(pw) == 2 and re.fullmatch(r"\d+", _strip_parens(pw[1])) and _has_var(pw[0]):
                n += int(_strip_parens(pw[1])) * count_nonconst_factors(pw[0])
            elif len(_split_top(q_stripped, "*")) > 1:
                n += count_nonconst_factors(q_stripped)
            elif re.fullmatch(r"[a-z]{2,}", q_stripped) and q_stripped not in ("pi", "oo"):
                # e.g., printed as "xy" without '*'
                n += len(q_stripped)
            else:
                n += 1 if _has_var(q_stripped) else 0
    return n


def strip_plus_c(exact_str):
    """Remove trailing '+ C' (or '+C') from an antiderivative string for numeric evaluation."""
    s = normalize_math_text(exact_str)
    s = re.sub(r"\s*\+\s*C\s*$", "", s)
    return s.strip()


def audit_circuitpython_source(src, filename, allowed_siblings):
    """Parse AST and return list of CircuitPython/Evo compliance violation strings."""
    violations = []
    try:
        tree = ast.parse(src, filename=filename)
    except SyntaxError as exc:
        return [f"{filename}: SyntaxError at line {exc.lineno}: {exc.msg}"]

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".")[0]
                if top in FORBIDDEN_STDLIB_IMPORTS or (
                    top not in ALLOWED_STDLIB_IMPORTS and top not in allowed_siblings
                ):
                    violations.append(
                        f"{filename}:{node.lineno}: forbidden import '{alias.name}'"
                    )
        elif isinstance(node, ast.ImportFrom):
            if node.level and node.level > 0:
                violations.append(
                    f"{filename}:{node.lineno}: relative import not supported cleanly on TI-Python"
                )
            elif node.module:
                top = node.module.split(".")[0]
                if top in FORBIDDEN_STDLIB_IMPORTS or (
                    top not in ALLOWED_STDLIB_IMPORTS and top not in allowed_siblings
                ):
                    violations.append(
                        f"{filename}:{node.lineno}: forbidden from-import '{node.module}'"
                    )
        elif hasattr(ast, "Match") and isinstance(node, ast.Match):
            violations.append(
                f"{filename}:{node.lineno}: Python 3.10 match/case unsupported in CircuitPython"
            )
    return violations


def evo_checksum_ref(body):
    """Independent reference implementation of TI-84 Evo 2-byte trailer checksum
    (proven from TI Connect Evo $249/$285, verified 9/9 on real hardware files)."""
    n = len(body)
    if n < 3:
        return 0
    adj = n - 3
    wcnt = (adj >> 1) - (adj & 1)
    if wcnt <= 0:
        return 0
    cs = 0
    for i in range(wcnt):
        cs ^= body[i * 2] | (body[i * 2 + 1] << 8)
    return cs & 0xFFFF


def _indep_cbor_decode(buf, pos=0):
    """Minimal independent CBOR decoder for verifying TI-84 Evo .8x(letter)2 files."""
    if pos >= len(buf):
        raise AssertionError(f"Unexpected CBOR EOF at {pos}")
    b = buf[pos]
    pos += 1
    major, ai = b >> 5, b & 0x1F

    def read_u(a, p):
        if a < 24:
            return a, p
        if a == 24:
            return buf[p], p + 1
        if a == 25:
            return struct.unpack_from(">H", buf, p)[0], p + 2
        if a == 26:
            return struct.unpack_from(">I", buf, p)[0], p + 4
        if a == 27:
            return struct.unpack_from(">Q", buf, p)[0], p + 8
        raise AssertionError(f"Unsupported CBOR ai={a} at {p}")

    if major == 0:
        return read_u(ai, pos)
    if major == 1:
        v, pos = read_u(ai, pos)
        return -1 - v, pos
    if major == 2:
        n, pos = read_u(ai, pos)
        return bytes(buf[pos:pos + n]), pos + n
    if major == 3:
        n, pos = read_u(ai, pos)
        return bytes(buf[pos:pos + n]).decode("utf-8"), pos + n
    if major == 4:
        arr = []
        if ai == 31:
            while buf[pos] != 0xFF:
                v, pos = _indep_cbor_decode(buf, pos)
                arr.append(v)
            return arr, pos + 1
        n, pos = read_u(ai, pos)
        for _ in range(n):
            v, pos = _indep_cbor_decode(buf, pos)
            arr.append(v)
        return arr, pos
    if major == 5:
        mp = {}
        if ai == 31:
            while buf[pos] != 0xFF:
                k, pos = _indep_cbor_decode(buf, pos)
                v, pos = _indep_cbor_decode(buf, pos)
                mp[k] = v
            return mp, pos + 1
        n, pos = read_u(ai, pos)
        for _ in range(n):
            k, pos = _indep_cbor_decode(buf, pos)
            v, pos = _indep_cbor_decode(buf, pos)
            mp[k] = v
        return mp, pos
    raise AssertionError(f"Unsupported CBOR major={major} at {pos - 1}")


def _indep_decode_evo_name(raw):
    if len(raw) % 2 != 0:
        raise AssertionError(f"Odd Evo token name length: {len(raw)}")
    out = []
    for i in range(0, len(raw), 2):
        w = raw[i] | (raw[i + 1] << 8)
        if w == 0:
            break
        if 0xE800 <= w <= 0xE819:
            out.append(chr(ord("A") + (w - 0xE800)))
        elif 0xE401 <= w <= 0xE40A:
            out.append(chr(ord("0") + (w - 0xE401)))
        elif w == 0xE400:
            out.append("_")
        elif 0x0030 <= w <= 0x007A:
            out.append(chr(w))
        elif w == 0xE81A:
            out.append("\u03b8")
        else:
            raise AssertionError(f"Unknown Evo name token 0x{w:04x}")
    return "".join(out)


def parse_evo_8xpy2(data):
    """Independent byte-level TI-84 Evo .8xpy2 (metaData.type=15) CBOR binary parser & validator.
    Verifies indefinite-length CBOR map (BF..FF), 2-byte big-endian XOR-fold checksum,
    16-bit LE name tokens, subtype-1 (13 01 00 00) Python payload (NO PYCD\\x00),
    Section 0 name + Section 2 UTF-8 source, and TI Connect Evo 65,535 B payload cap.
    """
    if len(data) < 20:
        raise AssertionError(f".8xpy2 too short: {len(data)} bytes")
    if data.startswith(b"**TI83F*"):
        raise AssertionError("Legacy **TI83F* .8xv header detected; TI-84 Evo requires CBOR .8xpy2!")
    body = data[:-2]
    stored_cs = (data[-2] << 8) | data[-1]
    calc_cs = evo_checksum_ref(body)
    if stored_cs != calc_cs:
        raise AssertionError(f"Evo checksum mismatch: stored={stored_cs:04x} != calc={calc_cs:04x}")
    if body[0] != 0xBF or body[-1] != 0xFF:
        raise AssertionError(f"Expected CBOR indefinite map BF..FF, got {body[0]:02x}..{body[-1]:02x}")
    doc, end_pos = _indep_cbor_decode(body, 0)
    if end_pos != len(body):
        raise AssertionError(f"Trailing bytes after CBOR root map: {end_pos} != {len(body)}")
    md = doc.get("metaData")
    if not isinstance(md, dict):
        raise AssertionError("Missing metaData map in CBOR root")
    if md.get("type") != 15:
        raise AssertionError(f"Expected metaData.type=15 (Python Program), got {md.get('type')!r}")
    if md.get("version") != 1 or doc.get("version") != 1:
        raise AssertionError(f"Unexpected schema versions: meta={md.get('version')}, root={doc.get('version')}")
    varname = _indep_decode_evo_name(md["name"])
    if not VALID_VARNAME_RE.match(varname):
        raise AssertionError(f"Invalid TI-84 Evo varname: {varname!r}")
    payload = doc["data"]
    if doc.get("size") != len(payload):
        raise AssertionError(f"CBOR size={doc.get('size')} != len(data)={len(payload)}")
    if len(payload) > MAX_EVO_PY_PAYLOAD:
        raise AssertionError(f"Payload {len(payload)} B exceeds TI Connect Evo 65,535 B limit")
    if b"PYCD\x00" in payload[:16]:
        raise AssertionError("Legacy CE PYCD\\x00 prefix must NOT appear in TI-84 Evo .8xpy2 payload")
    if payload[:4] != b"\x13\x01\x00\x00":
        raise AssertionError(f"Expected subtype-1 Python header 13 01 00 00, got {payload[:4].hex()}")
    total_sz = struct.unpack_from("<I", payload, 4)[0]
    if total_sz != len(payload):
        raise AssertionError(f"Subtype-1 total_size={total_sz} != len(payload)={len(payload)}")
    # Section 0 (name) + Section 2 (source)
    pos = 8
    sec0_word = struct.unpack_from("<I", payload, pos)[0]
    pos += 4
    n_len, n_kind = sec0_word & 0xFFFFFF, sec0_word >> 24
    if n_kind != 0:
        raise AssertionError(f"Expected Section 0 kind=0, got {n_kind}")
    inner_name = payload[pos:pos + n_len].decode("ascii")
    pos += n_len
    if payload[pos] != 0:
        raise AssertionError("Section 0 missing NUL terminator")
    pos += 1
    if inner_name != varname:
        raise AssertionError(f"Inner name {inner_name!r} != metaData.name {varname!r}")

    sec2_word = struct.unpack_from("<I", payload, pos)[0]
    pos += 4
    s_len, s_kind = sec2_word & 0xFFFFFF, sec2_word >> 24
    if s_kind != 2:
        raise AssertionError(f"Expected Section 2 kind=2, got {s_kind}")
    src_bytes = payload[pos:pos + s_len]
    pos += s_len
    if s_len > 0:
        if payload[pos] not in (0x00, 0x0A):
            raise AssertionError(f"Section 2 unexpected terminator 0x{payload[pos]:02x}")
        pos += 1
    if pos != total_sz:
        raise AssertionError(f"Section parsing ended at {pos} != total_sz {total_sz}")
    return {
        "varname": varname,
        "type": md["type"],
        "checksum_hex": f"{stored_cs:04x}",
        "py_source": src_bytes.decode("utf-8"),
        "source_bytes": src_bytes,
        "total_size": len(data),
        "payload_size": len(payload),
        "cbor_size": len(body),
    }


def parse_complex_solutions(exact_str):
    """Best-effort extraction of numeric/complex root values from a solve() output string.
    Handles forms like 'x = 3i, x = -3i', 'x = -2, 5', '{3i, -3i}', '[2, 3]', 'x = 1 + sqrt(2), x = 1 - sqrt(2)'.
    """
    s = normalize_math_text(exact_str)
    s = s.strip()
    if s.startswith(("[", "{", "(")) and s.endswith(("]", "}", ")")):
        s = s[1:-1]
    # Split on ',' or ';' or ' or '
    raw_parts = re.split(r"\s*(?:,|;|\bor\b)\s*", s)
    vals = []
    for part in raw_parts:
        part = part.strip()
        if not part:
            continue
        if "=" in part:
            part = part.split("=", 1)[1].strip()
        # Handle "+-" / "±"
        if "\u00b1" in part or "+-" in part:
            p1 = part.replace("\u00b1", "+").replace("+-", "+")
            p2 = part.replace("\u00b1", "-").replace("+-", "-")
            candidates = [p1, p2]
        else:
            candidates = [part]
        for cand in candidates:
            v = _eval_scalar_complex(cand)
            if v is not None:
                vals.append(v)
    return vals


def _eval_scalar_complex(expr_text):
    """Safely evaluate a constant symbolic/complex string in Python for test assertions."""
    s = normalize_math_text(expr_text)
    s = s.replace("^", "**")
    s = re.sub(r"(\d)([A-Za-z(])", r"\1*\2", s)
    s = re.sub(r"\)([A-Za-z\d(])", r")*\1", s)
    # Replace standalone 'i' with '1j'
    s = re.sub(r"\bi\b", "1j", s)
    # Replace 'pi' and 'e'
    ns = {
        "__builtins__": {},
        "pi": math.pi,
        "e": math.e,
        "sqrt": cmath.sqrt,
        "ln": cmath.log,
        "log": lambda x, b=10: cmath.log(x) / cmath.log(b),
        "sin": cmath.sin,
        "cos": cmath.cos,
        "tan": cmath.tan,
        "asin": cmath.asin,
        "acos": cmath.acos,
        "atan": cmath.atan,
        "arcsin": cmath.asin,
        "arccos": cmath.acos,
        "arctan": cmath.atan,
        "abs": abs,
        "exp": cmath.exp,
    }
    try:
        val = eval(s, ns, {})
        if isinstance(val, (int, float, complex)):
            return complex(val)
    except Exception:
        return None
    return None


# ---------------------------------------------------------------------------
# 1. CircuitPython & TI-84 Evo Packaging Audit
# ---------------------------------------------------------------------------

class TestCircuitPythonAudit(unittest.TestCase):
    EXPECTED_CORE_MODULES = {
        "flowevo.py",
        "fectrl.py",
        "fehome.py",
        "feui.py",
        "feplt.py",
        "fe2d.py",
        "feedit.py",
        "feedp.py",
        "fenum.py",
        "fecore.py",
        "febase.py",
        "feparse.py",
        "fefmt.py",
        "fecas.py",
        "fesimp.py",
        "fefac.py",
        "fealg.py",
        "fediff.py",
        "fecalc.py",
        "felim.py",
        "festep.py",
        "festfac.py",
        "festalg.py",
        "festcal.py",
        "festlim.py",
        "fegrph.py",
        "fegrx.py",
        "fegrut.py",
        "fepop.py",
        "feapps.py",
        "feappc.py",
        "feappp.py",
    }
    EXPECTED_PACK_MODULES = {
        "fepksr.py",
        "fepkvc.py",
        "fepkde.py",
        "fepkst.py",
    }

    def test_evo_directory_and_filenames(self):
        self.assertTrue(os.path.isdir(EVO_DIR), f"Missing {EVO_DIR}")
        py_files = sorted(f for f in os.listdir(EVO_DIR) if f.endswith(".py"))
        self.assertGreater(len(py_files), 0, "No .py files found in evo/")

        bad_names = [f for f in py_files if not VALID_EVO_FILENAME_RE.match(f)]
        self.assertEqual(
            bad_names,
            [],
            f"Invalid TI-84 Evo module filenames (must match ^[a-z][a-z0-9]{{0,7}}\\.py$): {bad_names}",
        )

        # Verify expected core & pack modules exist
        present = set(py_files)
        missing_core = sorted(self.EXPECTED_CORE_MODULES - present)
        missing_packs = sorted(self.EXPECTED_PACK_MODULES - present)
        self.assertEqual(missing_core, [], f"Missing core modules in evo/: {missing_core}")
        self.assertEqual(missing_packs, [], f"Missing pack modules in evo/: {missing_packs}")

    def test_no_pycache_or_pyc_in_evo(self):
        for root, dirs, files in os.walk(EVO_DIR):
            self.assertNotIn("__pycache__", dirs, f"__pycache__ found under {root}")
            pyc = [f for f in files if f.endswith(".pyc")]
            self.assertEqual(pyc, [], f".pyc files found under {root}: {pyc}")

    def test_ast_and_circuitpython_imports(self):
        self.assertTrue(os.path.isdir(EVO_DIR), f"Missing {EVO_DIR}")
        py_files = sorted(f for f in os.listdir(EVO_DIR) if f.endswith(".py"))
        self.assertGreater(len(py_files), 0)
        allowed_siblings = {os.path.splitext(f)[0] for f in py_files}

        all_violations = []
        for fn in py_files:
            full = os.path.join(EVO_DIR, fn)
            with open(full, "r", encoding="utf-8") as fh:
                src = fh.read()
            all_violations.extend(audit_circuitpython_source(src, fn, allowed_siblings))

        self.assertEqual(
            all_violations,
            [],
            "CircuitPython compliance violations:\n  " + "\n  ".join(all_violations),
        )

    def test_feui_ti_plotlib_fallback_when_ti_draw_absent(self):
        """Verify evo/feui.py falls back cleanly to ti_plotlib when ti_draw is missing."""
        sim_dir = os.path.join(REPO_ROOT, "sim")
        script = (
            "import sys\n"
            f"sys.path.insert(0, {sim_dir!r})\n"
            f"sys.path.insert(0, {EVO_DIR!r})\n"
            "import ti_plotlib, ti_system\n"
            "fb_mod = ti_plotlib._d\n"
            "sys.modules['ti_draw'] = None\n"
            "import feui, fecore\n"
            "bk = feui.get_backend()\n"
            "assert 'Plotlib' in type(bk).__name__ or 'plotlib' in str(bk).lower(), f'Expected plotlib backend, got {bk!r}'\n"
            "th = feui.get_theme('Paper')\n"
            "feui.clear(th['bg'])\n"
            "feui.draw_chrome_header('FlowEvo', 'RAD', th)\n"
            "feui.draw_softkeys(['Alg', 'Calc', 'Trig', 'Sym', 'more'], -1, th)\n"
            "box = feui.layout_2d(fecore.to_2d(fecore.parse_expr('pi^2/6')), size='lg')\n"
            "feui.draw_2d_top(40, 60, box, th['fg'], th)\n"
            "feui.draw_circle(160, 140, 18, th['accent'], fill=True)\n"
            "feui.flush()\n"
            "img = fb_mod.get_framebuffer_image()\n"
            "colors = set(img.getdata())\n"
            "assert len(colors) >= 4, f'Expected rich rendered pixels via ti_plotlib fallback, got {len(colors)} colors'\n"
            "print('PLOTLIB_FALLBACK_OK', type(bk).__name__, len(colors))\n"
        )
        proc = subprocess.run(
            [sys.executable, "-B", "-c", script],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"feui ti_plotlib fallback failed (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        self.assertIn("PLOTLIB_FALLBACK_OK", proc.stdout)


# ---------------------------------------------------------------------------
# 2. CAS Core (fecore, fecas) Verification
# ---------------------------------------------------------------------------

class TestCasCore(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import fecore
        import fecas
        cls.fecore = fecore
        cls.fecas = fecas

    def _eval(self, text, env=None, simplify=True, angle_mode="rad"):
        res = self.fecas.eval_cas(text, env=env, simplify=simplify, angle_mode=angle_mode)
        self.assertIsInstance(res, dict, f"eval_cas({text!r}) did not return dict")
        for key in ("ok", "expr", "exact", "approx", "spec2d", "forms", "is_antideriv", "error"):
            self.assertIn(key, res, f"eval_cas({text!r}) missing key {key!r}")
        if res["ok"]:
            validate_spec2d(res["spec2d"], f"eval_cas({text!r}).spec2d")
        return res

    def _assert_ok(self, text, **kwargs):
        res = self._eval(text, **kwargs)
        self.assertTrue(res["ok"], f"eval_cas({text!r}) failed: error={res.get('error')!r}, res={res!r}")
        self.assertIsNone(res["error"], f"eval_cas({text!r}) ok=True but error={res['error']!r}")
        return res

    def _assert_numeric_close(self, text, expected, tol=1e-5, angle_mode="rad", env=None):
        res = self._assert_ok(text, angle_mode=angle_mode, env=env)
        val = self.fecas.eval_num(res["expr"] if res["expr"] is not None else res["exact"], {}, env=env, angle_mode=angle_mode)
        if val is None and res["approx"] is not None:
            val = float(normalize_math_text(res["approx"]))
        self.assertIsNotNone(val, f"eval_cas({text!r}) -> {res['exact']!r} could not evaluate numerically")
        self.assertAlmostEqual(
            val, expected, delta=max(tol, abs(expected) * tol),
            msg=f"{text!r} -> exact={res['exact']!r}, val={val}, expected={expected}",
        )
        return res

    def _assert_expr_equiv_1var(self, expr_or_str, ref_fn, var="x", points=None, tol=1e-5, angle_mode="rad", msg=""):
        if points is None:
            points = [-2.3, -1.1, 0.37, 1.41, 2.73]
        checked = 0
        for x in points:
            expected = ref_fn(x)
            got = self.fecas.eval_num(expr_or_str, {var: x, "C": 0.0}, angle_mode=angle_mode)
            self.assertIsNotNone(got, f"{msg}: eval_num returned None at {var}={x} for {expr_or_str!r}")
            scale = max(1.0, abs(expected))
            self.assertLessEqual(
                abs(got - expected),
                tol * scale,
                f"{msg}: mismatch at {var}={x}: got={got}, expected={expected} (expr={expr_or_str!r})",
            )
            checked += 1
        self.assertGreater(checked, 0)

    def _assert_antideriv(self, integrand_text, var="x", points=None, tol=1e-4):
        if points is None:
            points = [0.43, 0.87, 1.31, 1.89, 2.41]
        res = self._assert_ok(f"integrate({integrand_text}, {var})")
        self.assertTrue(
            res["is_antideriv"] or ("+ C" in normalize_math_text(res["exact"])),
            f"integrate({integrand_text}, {var}) missing is_antideriv/+ C: {res!r}",
        )
        # Verify by finite difference d/dx F(x) == f(x)
        h = 1e-5
        target_expr = res["expr"] if res["expr"] is not None else strip_plus_c(res["exact"])
        for x in points:
            f_val = self.fecas.eval_num(integrand_text, {var: x})
            self.assertIsNotNone(f_val, f"integrand {integrand_text!r} failed eval_num at {var}={x}")
            fp = self.fecas.eval_num(target_expr, {var: x + h, "C": 0.0})
            fm = self.fecas.eval_num(target_expr, {var: x - h, "C": 0.0})
            if fp is None or fm is None:
                # Fallback to stripped string if expr had special wrapper
                clean = strip_plus_c(res["exact"])
                fp = self.fecas.eval_num(clean, {var: x + h, "C": 0.0})
                fm = self.fecas.eval_num(clean, {var: x - h, "C": 0.0})
            self.assertIsNotNone(
                fp, f"antiderivative {res['exact']!r} returned None at {var}={x+h}"
            )
            self.assertIsNotNone(
                fm, f"antiderivative {res['exact']!r} returned None at {var}={x-h}"
            )
            deriv_num = (fp - fm) / (2.0 * h)
            scale = max(1.0, abs(f_val))
            self.assertLessEqual(
                abs(deriv_num - f_val),
                tol * scale,
                f"Antiderivative check failed for int({integrand_text}, {var}) = {res['exact']!r} "
                f"at {var}={x}: dF/dx={deriv_num} != f(x)={f_val}",
            )
        return res

    # --- Parsing & Exact Arithmetic ---

    def test_implicit_multiplication_and_unicode(self):
        cases = [
            ("2x", lambda x: 2 * x),
            ("x sin(x)", lambda x: x * math.sin(x)),
            ("3(x+1)", lambda x: 3 * (x + 1)),
            ("(x+1)(x-2)", lambda x: (x + 1) * (x - 2)),
            ("2x^2 − 3x + 1", lambda x: 2 * x * x - 3 * x + 1),
        ]
        for text, fn in cases:
            with self.subTest(expr=text):
                expr = self.fecore.parse_expr(text)
                validate_spec2d(self.fecore.to_2d(expr), f"to_2d({text!r})")
                self._assert_expr_equiv_1var(expr, fn, msg=text)

        # Two-variable implicit multiplication "x y"
        expr_xy = self.fecore.parse_expr("x y + 2x")
        val = self.fecas.eval_num(expr_xy, {"x": 3.0, "y": 5.0})
        self.assertAlmostEqual(val, 21.0, places=6)

    def test_logs_exact_and_bases(self):
        r1 = self._assert_numeric_close("log(8, 4)", 1.5)
        self.assertIn("3/2", normalize_math_text(r1["exact"]).replace(" ", ""),
                      f"log(8, 4) should be exact 3/2, got {r1['exact']!r}")
        r2 = self._assert_numeric_close("log(100)", 2.0)
        self.assertEqual(normalize_math_text(r2["exact"]).replace(" ", ""), "2")
        r3 = self._assert_numeric_close("ln(e^3)", 3.0)
        self.assertEqual(normalize_math_text(r3["exact"]).replace(" ", ""), "3")
        r4 = self._assert_numeric_close("log(27, 9)", 1.5)
        self.assertIn("3/2", normalize_math_text(r4["exact"]).replace(" ", ""))

    def test_exact_e_notation_past_1e38(self):
        # FlowCE 3.0 feature: E-notation past 10^38 worked out exactly (not overflowed float32)
        r1 = self._assert_ok("1E40 + 1")
        s1 = normalize_math_text(r1["exact"]).replace(" ", "")
        self.assertEqual(s1, str(10**40 + 1), f"1E40 + 1 not exact: got {r1['exact']!r}")

        r2 = self._assert_ok("1E50 / 1E45")
        s2 = normalize_math_text(r2["exact"]).replace(" ", "")
        self.assertEqual(s2, "100000", f"1E50 / 1E45 not exact: got {r2['exact']!r}")

        r3 = self._assert_ok("2.5E40 * 4")
        s3 = normalize_math_text(r3["exact"]).replace(" ", "")
        self.assertIn(s3, (str(10**41), "10^41"), f"2.5E40 * 4 not exact: got {r3['exact']!r}")

    def test_arccos_decimals_and_angle_modes(self):
        self._assert_numeric_close("arccos(0.5)", math.acos(0.5), tol=1e-5)
        self._assert_numeric_close("arccos(-0.5)", math.acos(-0.5), tol=1e-5)
        self._assert_numeric_close("arccos(0.6)", math.acos(0.6), tol=1e-5)
        self._assert_numeric_close("acos(0.8)", math.acos(0.8), tol=1e-5)
        # Degree mode
        self._assert_numeric_close("sin(30)", 0.5, tol=1e-5, angle_mode="deg")
        self._assert_numeric_close("arccos(0.5)", 60.0, tol=1e-4, angle_mode="deg")

    def test_complex_arithmetic_and_solutions(self):
        r = self._assert_ok("(2+3i)*(1-4i)")
        cval = _eval_scalar_complex(r["exact"])
        self.assertIsNotNone(cval, f"Could not parse complex product {r['exact']!r}")
        self.assertAlmostEqual(cval.real, 14.0, places=5)
        self.assertAlmostEqual(cval.imag, -5.0, places=5)

        for cmd in ("solve(x^2+9=0, x)", "solve(x^2+9=0)", "csolve(x^2+9=0, x)"):
            with self.subTest(cmd=cmd):
                rs = self._assert_ok(cmd)
                roots = parse_complex_solutions(rs["exact"])
                self.assertEqual(len(roots), 2, f"{cmd} expected 2 complex roots, got {rs['exact']!r} -> {roots}")
                # Check {3j, -3j}
                matched_pos = any(abs(z - 3j) < 1e-5 for z in roots)
                matched_neg = any(abs(z + 3j) < 1e-5 for z in roots)
                self.assertTrue(matched_pos and matched_neg, f"{cmd} expected +/-3i, got {rs['exact']!r}")

        rs2 = self._assert_ok("solve(x^2+2x+5=0, x)")
        roots2 = parse_complex_solutions(rs2["exact"])
        self.assertEqual(len(roots2), 2, f"solve(x^2+2x+5=0) got {rs2['exact']!r}")
        self.assertTrue(any(abs(z - (-1 + 2j)) < 1e-5 for z in roots2), f"Missing -1+2i in {rs2['exact']!r}")
        self.assertTrue(any(abs(z - (-1 - 2j)) < 1e-5 for z in roots2), f"Missing -1-2i in {rs2['exact']!r}")

    def test_variables_and_ans(self):
        env = {}
        self._assert_ok("5 -> b", env=env)
        self._assert_numeric_close("2b + 1", 11.0, env=env)
        self._assert_ok("a := 3", env=env)
        self._assert_numeric_close("a^2 + b", 14.0, env=env)
        env["Ans"] = self.fecore.parse_expr("7")
        self._assert_numeric_close("Ans * 2", 14.0, env=env)

    # --- Factoring Across All FlowCE Families ---

    def test_factoring_all_families(self):
        # (poly, vars_list, min_nonconst_factors, is_irreducible)
        cases = [
            # GCF numeric & multi-var
            ("10x+15", ["x"], 1, False),
            ("6x^2*y+9x*y^2", ["x", "y"], 3, False),
            ("12x^2*y+18x*y^2", ["x", "y"], 3, False),
            # Negative lead
            ("-4x^2+16", ["x"], 2, False),
            ("-3x^2+10x-8", ["x"], 2, False),
            # Linear binomial GCF
            ("7y+14", ["y"], 1, False),
            ("2x+4y", ["x", "y"], 1, False),
            # 4-term grouping (in-order & rearranged)
            ("x*y+2x+3y+6", ["x", "y"], 2, False),
            ("x^3-2x^2-9x+18", ["x"], 3, False),
            ("x*y+6+2*x+3*y", ["x", "y"], 2, False),
            ("3*y+2*x+6+x*y", ["x", "y"], 2, False),
            ("a*x-b*y-b*x+a*y", ["a", "b", "x", "y"], 2, False),
            # x^2+bx+c and x^2+bxy+cy^2
            ("x^2-5x+6", ["x"], 2, False),
            ("x^2+x-20", ["x"], 2, False),
            ("x^2+5x*y+6y^2", ["x", "y"], 2, False),
            ("x^2-x*y-12y^2", ["x", "y"], 2, False),
            # ax^2+bx+c and ax^2+bxy+cy^2
            ("3x^2+11x+6", ["x"], 2, False),
            ("6x^2-x-2", ["x"], 2, False),
            ("2x^2+7x*y+3y^2", ["x", "y"], 2, False),
            ("6x^2+7x*y-3y^2", ["x", "y"], 2, False),
            # Difference of squares
            ("x^2-25", ["x"], 2, False),
            ("4x^2-9y^2", ["x", "y"], 2, False),
            ("x^4-16", ["x"], 3, False),
            # Perfect squares
            ("x^2+10x+25", ["x"], 2, False),
            ("4x^2+12x*y+9y^2", ["x", "y"], 2, False),
            # Sum & difference of cubes
            ("8x^3+27y^3", ["x", "y"], 2, False),
            ("x^3-8", ["x"], 2, False),
            ("27a^3-64b^3", ["a", "b"], 2, False),
            # Combined multi-stage
            ("x^3-x", ["x"], 3, False),
            ("2x^3*y-8x*y^3", ["x", "y"], 4, False),
            ("x^3-4x^2+x+6", ["x"], 3, False),
            ("x^4-10x^2+9", ["x"], 4, False),
            # Irreducible
            ("x^2+1", ["x"], 1, True),
            ("x^2+y^2", ["x", "y"], 1, True),
            ("x^2+x+1", ["x"], 1, True),
        ]
        # Test points for multi-variable equivalence verification
        pts_pool = [
            {"x": 1.7, "y": 2.3, "a": 1.9, "b": -1.3},
            {"x": -2.1, "y": 1.4, "a": 2.7, "b": 0.9},
            {"x": 3.1, "y": -1.8, "a": -1.5, "b": 2.2},
            {"x": 0.7, "y": 3.2, "a": 1.1, "b": 3.4},
        ]
        for poly, vlist, min_factors, is_irred in cases:
            with self.subTest(poly=poly):
                res = self._assert_ok(f"factor({poly})")
                exact = res["exact"]
                # 1. Algebraic equivalence at multiple points
                for pt in pts_pool:
                    sub = {v: pt[v] for v in vlist}
                    orig_v = self.fecas.eval_num(poly, sub)
                    fact_v = self.fecas.eval_num(res["expr"] if res["expr"] is not None else exact, sub)
                    self.assertIsNotNone(fact_v, f"factor({poly})={exact!r} eval_num failed at {sub}")
                    scale = max(1.0, abs(orig_v))
                    self.assertLessEqual(
                        abs(fact_v - orig_v),
                        1e-5 * scale,
                        f"factor({poly})={exact!r} NOT algebraically equal at {sub}: {fact_v} != {orig_v}",
                    )
                # 2. Structural factor count
                nf = count_nonconst_factors(exact)
                if is_irred:
                    self.assertEqual(
                        nf, 1, f"Irreducible {poly} should stay 1 factor, got {exact!r} (nf={nf})"
                    )
                else:
                    self.assertGreaterEqual(
                        nf, min_factors,
                        f"factor({poly})={exact!r} under-factored: got {nf} factors, expected >= {min_factors}",
                    )
                    # For numeric GCF cases like 10x+15, 7y+14, 2x+4y, ensure numeric GCF was pulled out
                    if min_factors == 1:
                        self.assertIn(
                            "(", exact,
                            f"GCF factor({poly}) expected pulled-out factor with parens, got {exact!r}",
                        )

    # --- Algebra: Equations, Systems, Inequalities, Partfrac, Division, Forms ---

    def test_equations_suite(self):
        eq_cases = [
            ("solve(3x - 7 = 2x + 5, x)", [12.0]),
            ("solve(x^2 - 5x + 6 = 0, x)", [2.0, 3.0]),
            ("solve(x^2 - 2x - 1 = 0, x)", [1.0 + math.sqrt(2.0), 1.0 - math.sqrt(2.0)]),
            ("solve((x+2)/(x-1) = 3, x)", [2.5]),
            ("solve(sqrt(2x+3) = 5, x)", [11.0]),
            ("solve(abs(2x-3) = 7, x)", [5.0, -2.0]),
            ("solve(2^x = 8, x)", [3.0]),
            ("solve(e^(2x) = 5, x)", [math.log(5.0) / 2.0]),
            ("solve(log(x, 2) = 3, x)", [8.0]),
            ("solve(ln(x-1) = 2, x)", [math.e**2 + 1.0]),
        ]
        for cmd, expected_roots in eq_cases:
            with self.subTest(cmd=cmd):
                res = self._assert_ok(cmd)
                got = parse_complex_solutions(res["exact"])
                self.assertGreaterEqual(
                    len(got), len(expected_roots),
                    f"{cmd} -> {res['exact']!r}: parsed {got}, expected {expected_roots}",
                )
                for er in expected_roots:
                    self.assertTrue(
                        any(abs(z - er) < 1e-4 for z in got),
                        f"{cmd} -> {res['exact']!r}: missing root {er} in {got}",
                    )

        # Trig equation: sin(x) = 1/2 should include pi/6 (0.523598...)
        r_trig = self._assert_ok("solve(sin(x) = 1/2, x)")
        got_trig = parse_complex_solutions(r_trig["exact"])
        self.assertTrue(
            any(abs(math.sin(z.real) - 0.5) < 1e-4 for z in got_trig if abs(z.imag) < 1e-5)
            or ("pi/6" in normalize_math_text(r_trig["exact"]).replace(" ", "")),
            f"solve(sin(x)=1/2, x) unexpected output: {r_trig['exact']!r}",
        )

        # Extraneous radical equation must report no solution
        r_ext = self._assert_ok("solve(sqrt(x+2) = -3, x)")
        self.assertIn("no solution", r_ext["exact"].lower(), f"Expected no solution, got {r_ext['exact']!r}")

    def test_system_2x2(self):
        # Test list syntax from brief (2x2 and 3x3)
        res = self._assert_ok("solve([2x+y=5, x-y=1], [x, y])")
        s = normalize_math_text(res["exact"])
        # Verify x=2 and y=1 appear
        self.assertTrue(
            ("2" in s and "1" in s),
            f"2x2 system solve([2x+y=5, x-y=1], [x,y]) unexpected result: {res['exact']!r}",
        )
        # Check exact values if formatted as x = 2, y = 1
        m_x = re.search(r"x\s*=\s*(-?\d+(?:/\d+)?)", s)
        m_y = re.search(r"y\s*=\s*(-?\d+(?:/\d+)?)", s)
        if m_x and m_y:
            self.assertEqual(m_x.group(1), "2")
            self.assertEqual(m_y.group(1), "1")

        # 3x3 linear system
        r3 = self._assert_ok("solve([x+y+z=6, x-y+z=2, 2x+y-z=1], [x, y, z])")
        s3 = normalize_math_text(r3["exact"])
        self.assertIn("x = 1", s3)
        self.assertIn("y = 2", s3)
        self.assertIn("z = 3", s3)

    def test_inequalities(self):
        r1 = self._assert_ok("solve(x^2 - 4 < 0, x)")
        s1 = normalize_math_text(r1["exact"]).replace(" ", "")
        self.assertTrue(
            "(-2,2)" in s1 or "-2<x<2" in s1,
            f"solve(x^2-4<0, x) expected (-2, 2) or -2 < x < 2, got {r1['exact']!r}",
        )
        r2 = self._assert_ok("solve(2x - 6 >= 0, x)")
        s2 = normalize_math_text(r2["exact"]).replace(" ", "")
        self.assertTrue(
            "[3,oo)" in s2 or "x>=3" in s2,
            f"solve(2x-6>=0, x) expected [3, oo) or x >= 3, got {r2['exact']!r}",
        )

    def test_partial_fractions_and_poly_division(self):
        r_pf = self._assert_ok("partfrac((3x+5)/((x-1)*(x+2)), x)")
        # (3x+5)/((x-1)(x+2)) = (8/3)/(x-1) + (1/3)/(x+2)
        self._assert_expr_equiv_1var(
            r_pf["expr"] if r_pf["expr"] is not None else r_pf["exact"],
            lambda x: (3 * x + 5) / ((x - 1) * (x + 2)),
            points=[-3.5, -0.5, 0.2, 2.5, 4.1],
            msg="partfrac",
        )
        # Should be split into a sum of fractions (contains '+' or '-' between two terms with '/')
        s_pf = normalize_math_text(r_pf["exact"])
        self.assertGreaterEqual(s_pf.count("/"), 2, f"partfrac did not split fraction: {s_pf!r}")

        r_q = self._assert_ok("quo(x^3 - 2x^2 + 3x - 4, x - 2, x)")
        self._assert_expr_equiv_1var(
            r_q["expr"] if r_q["expr"] is not None else r_q["exact"],
            lambda x: x**2 + 3,
            msg="quo",
        )
        r_r = self._assert_numeric_close("rem(x^3 - 2x^2 + 3x - 4, x - 2, x)", 2.0)
        self.assertEqual(normalize_math_text(r_r["exact"]).replace(" ", ""), "2")

    def test_f4_alternate_forms(self):
        # Quadratic polynomial should have multiple equivalent forms (factored, completed square, etc.)
        r_quad = self._assert_ok("x^2 - 5x + 6")
        forms = r_quad["forms"]
        self.assertIsInstance(forms, list)
        self.assertGreater(len(forms), 0, "Expected non-empty F4 forms for x^2 - 5x + 6")
        for item in forms:
            self.assertEqual(len(item), 3, f"Form item must be (label, exact_str, spec2d): {item!r}")
            label, fstr, fspec = item
            self.assertIsInstance(label, str)
            self.assertIsInstance(fstr, str)
            validate_spec2d(fspec, f"forms[{label!r}]")
            # Algebraic forms must evaluate equal to x^2 - 5x + 6
            if not any(k in label.lower() for k in ("deriv", "check", "quotient", "rem")):
                self._assert_expr_equiv_1var(
                    fstr, lambda x: x**2 - 5 * x + 6,
                    msg=f"F4 form {label!r}={fstr!r}",
                )

        # Antiderivative forms should include a derivative check or alternate form
        r_int = self._assert_ok("integrate(x*sin(x), x)")
        self.assertIsInstance(r_int["forms"], list)
        self.assertGreater(len(r_int["forms"]), 0, "Expected F4 forms on antiderivative")
        for label, fstr, fspec in r_int["forms"]:
            validate_spec2d(fspec, f"int.forms[{label!r}]")

    # --- Calculus 1-2 ---

    def test_derivatives(self):
        cases = [
            ("diff(x^4 - 3x^2 + 2x - 7, x)", lambda x: 4 * x**3 - 6 * x + 2, [-2.1, -0.4, 0.8, 2.3]),
            ("diff(sin(x^2), x)", lambda x: 2 * x * math.cos(x**2), [-1.7, -0.5, 0.7, 1.9]),
            ("diff(x^2 * e^x, x)", lambda x: (x**2 + 2 * x) * math.exp(x), [-1.5, -0.3, 0.6, 1.4]),
            ("diff((x+1)/(x-1), x)", lambda x: -2.0 / (x - 1) ** 2, [-2.0, -0.4, 0.3, 2.5]),
            ("diff(tan(x), x)", lambda x: 1.0 / (math.cos(x) ** 2), [-1.1, -0.4, 0.5, 1.0]),
            ("diff(arctan(x), x)", lambda x: 1.0 / (1.0 + x**2), [-2.2, -0.6, 0.7, 2.4]),
            ("diff(ln(x^2+1), x)", lambda x: 2 * x / (x**2 + 1), [-2.1, -0.5, 0.8, 2.3]),
            ("diff(2^x, x)", lambda x: math.log(2.0) * (2.0**x), [-1.5, 0.0, 0.7, 2.1]),
            ("diff(sin(x), x, 2)", lambda x: -math.sin(x), [-1.8, -0.4, 0.9, 2.2]),
        ]
        for cmd, ref_fn, pts in cases:
            with self.subTest(cmd=cmd):
                res = self._assert_ok(cmd)
                self._assert_expr_equiv_1var(
                    res["expr"] if res["expr"] is not None else res["exact"],
                    ref_fn, points=pts, msg=cmd,
                )

    def test_indefinite_integrals_finite_difference_verified(self):
        cases = [
            # Basic & u-sub
            ("x^3 - 2x + 5", [0.4, 1.2, 2.1, -1.3]),
            ("1/x", [0.5, 1.3, 2.7, 4.1]),
            ("e^(3x)", [-0.5, 0.2, 0.7, 1.1]),
            ("2x*cos(x^2)", [0.3, 0.8, 1.3, 1.7]),
            ("x/(x^2+1)", [-1.8, -0.5, 0.6, 2.1]),
            # Integration by parts (single, repeated, cyclic)
            ("x*sin(x)", [-1.7, -0.4, 0.7, 2.1]),
            ("x*e^x", [-1.2, -0.3, 0.5, 1.4]),
            ("ln(x)", [0.4, 1.1, 2.3, 3.7]),
            ("x^2*cos(x)", [-1.4, -0.3, 0.6, 1.8]),
            ("e^x*sin(x)", [-0.9, 0.2, 0.9, 1.5]),
            # Partial fractions integrals
            ("1/(x^2 - 1)", [1.5, 2.2, 3.1, 4.5]),
            ("(2x + 3)/((x - 1)*(x + 2))", [1.5, 2.3, 3.4, 4.2]),
            # Trig powers & trig-sub / inv-trig
            ("sin(x)^2", [-1.3, 0.3, 1.1, 2.2]),
            ("sec(x)^3", [-0.8, -0.3, 0.4, 0.9]),
            ("1/(x^2 + 4)", [-2.1, -0.5, 0.8, 2.5]),
            ("1/sqrt(1 - x^2)", [-0.7, -0.25, 0.3, 0.65]),
        ]
        for integrand, pts in cases:
            with self.subTest(integrand=integrand):
                self._assert_antideriv(integrand, "x", points=pts)

        # Also test 'int(...)' alias
        r_alias = self._assert_ok("int(x*sin(x), x)")
        self.assertTrue(r_alias["is_antideriv"] or ("+ C" in normalize_math_text(r_alias["exact"])))

    def test_definite_and_improper_integrals(self):
        self._assert_numeric_close("integrate(x^2, x, 0, 3)", 9.0)
        self._assert_numeric_close("integrate(sin(x), x, 0, pi)", 2.0)
        r_pi4 = self._assert_numeric_close("integrate(1/(1+x^2), x, 0, 1)", math.pi / 4.0)
        self.assertIn("pi", normalize_math_text(r_pi4["exact"]).lower(),
                      f"Expected exact pi/4, got {r_pi4['exact']!r}")

        # Improper convergent
        self._assert_numeric_close("integrate(e^(-x), x, 0, oo)", 1.0, tol=1e-4)
        self._assert_numeric_close("integrate(1/x^2, x, 1, oo)", 1.0, tol=1e-4)

        # Improper divergent
        r_div = self._assert_ok("integrate(1/x, x, 1, oo)")
        self.assertIn(
            "diverg", r_div["exact"].lower(),
            f"integrate(1/x, x, 1, oo) expected 'diverges', got {r_div['exact']!r}",
        )

    def test_limits(self):
        self._assert_numeric_close("limit(x^2 + 3x, x, 2)", 10.0)
        self._assert_numeric_close("limit((x^2 - 1)/(x - 1), x, 1)", 2.0)
        self._assert_numeric_close("limit(sin(x)/x, x, 0)", 1.0)
        self._assert_numeric_close("limit((e^x - 1 - x)/x^2, x, 0)", 0.5)
        self._assert_numeric_close("limit((1 - cos(x))/x^2, x, 0)", 0.5)
        self._assert_numeric_close("limit((3x^2 + 1)/(2x^2 - 5), x, oo)", 1.5)

        # One-sided / does not exist
        r_dne1 = self._assert_ok("limit(1/x, x, 0)")
        low1 = r_dne1["exact"].lower()
        self.assertTrue(
            "does not exist" in low1 or "dne" in low1 or "undef" in low1,
            f"limit(1/x, x, 0) expected 'does not exist', got {r_dne1['exact']!r}",
        )
        r_dne2 = self._assert_ok("limit(abs(x)/x, x, 0)")
        low2 = r_dne2["exact"].lower()
        self.assertTrue(
            "does not exist" in low2 or "dne" in low2,
            f"limit(abs(x)/x, x, 0) expected 'does not exist', got {r_dne2['exact']!r}",
        )

    def test_sums_and_taylor(self):
        self._assert_numeric_close("sum(k, k, 1, 10)", 55.0)
        self._assert_numeric_close("sum((1/2)^n, n, 0, oo)", 2.0)
        self._assert_numeric_close("sum(1/(n*(n+1)), n, 1, oo)", 1.0)

        r_basel = self._assert_numeric_close("sum(1/n^2, n, 1, oo)", math.pi**2 / 6.0)
        s_basel = normalize_math_text(r_basel["exact"]).lower()
        self.assertTrue(
            "pi" in s_basel and "6" in s_basel,
            f"Basel sum expected exact pi^2/6, got {r_basel['exact']!r}",
        )

        # Power series & Riemann sum
        r_ps = self._assert_ok("sum(x^n/n, n, 1, oo)")
        self._assert_expr_equiv_1var(
            r_ps["expr"] if r_ps["expr"] is not None else r_ps["exact"],
            lambda x: -math.log(1.0 - x),
            points=[-0.7, -0.2, 0.3, 0.6],
            msg="sum(x^n/n, n, 1, oo)",
        )
        self._assert_numeric_close("riemann(x^2, x, 0, 1, 4)", 7.0 / 32.0)

        # Taylor series with O(x^n)
        r_tsin = self._assert_ok("taylor(sin(x), x, 0, 5)")
        s_tsin = normalize_math_text(r_tsin["exact"])
        self.assertRegex(s_tsin, r"O\s*\(\s*x\s*\^\s*6\s*\)", f"taylor(sin(x),x,0,5) missing O(x^6): {s_tsin!r}")
        poly_sin = re.sub(r"\s*\+\s*O\s*\([^)]*\)\s*$", "", s_tsin)
        self._assert_expr_equiv_1var(
            poly_sin,
            lambda x: x - x**3 / 6.0 + x**5 / 120.0,
            points=[-0.9, -0.3, 0.4, 0.8],
            msg="taylor(sin(x),x,0,5)",
        )

        r_texp = self._assert_ok("taylor(e^x, x, 0, 4)")
        s_texp = normalize_math_text(r_texp["exact"])
        self.assertRegex(s_texp, r"O\s*\(\s*x\s*\^\s*5\s*\)", f"taylor(e^x,x,0,4) missing O(x^5): {s_texp!r}")
        poly_exp = re.sub(r"\s*\+\s*O\s*\([^)]*\)\s*$", "", s_texp)
        self._assert_expr_equiv_1var(
            poly_exp,
            lambda x: 1.0 + x + x**2 / 2.0 + x**3 / 6.0 + x**4 / 24.0,
            points=[-0.8, -0.2, 0.5, 1.1],
            msg="taylor(e^x,x,0,4)",
        )

    def test_eval_num_accuracy_and_domain_poles(self):
        v = self.fecas.eval_num("sin(x)/x", {"x": 0.5})
        self.assertIsNotNone(v)
        self.assertAlmostEqual(v, math.sin(0.5) / 0.5, places=9)
        self.assertIsNone(self.fecas.eval_num("1/x", {"x": 0.0}), "1/0 should return None")
        self.assertIsNone(self.fecas.eval_num("sqrt(x)", {"x": -1.0}), "sqrt(-1) should return None in real eval_num")
        self.assertIsNone(self.fecas.eval_num("ln(x)", {"x": 0.0}), "ln(0) should return None")
        self.assertIsNone(self.fecas.eval_num("ln(x)", {"x": -2.0}), "ln(-2) should return None")

    def test_approx_str_and_register_pack_cmd(self):
        e_pi = self.fecore.parse_expr("pi^2/6")
        ap = self.fecore.approx_str(e_pi, digits=6)
        self.assertIsNotNone(ap)
        self.assertAlmostEqual(float(normalize_math_text(ap)), math.pi**2 / 6.0, places=4)
        e_sym = self.fecore.parse_expr("x^2 + 1")
        self.assertIsNone(self.fecore.approx_str(e_sym), "approx_str on symbolic expr should return None")

        # Dynamic pack command hook
        def _double_hook(args, env=None, angle_mode="rad"):
            val = self.fecas.eval_num(args[0], {}, env=env, angle_mode=angle_mode)
            return self.fecore.parse_expr(str(int(round(val * 2))))

        self.fecas.register_pack_cmd("_fe_test_dbl", _double_hook)
        r = self._assert_ok("_fe_test_dbl(21)")
        self.assertEqual(normalize_math_text(r["exact"]).replace(" ", ""), "42")


# ---------------------------------------------------------------------------
# 3. Steps & Modular Packs Verification (festep, fepksr, fepkvc, fepkde, fepkst)
# ---------------------------------------------------------------------------

class TestStepsAndPacks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import fecore
        import fecas
        import festep
        cls.fecore = fecore
        cls.fecas = fecas
        cls.festep = festep

    def _explain(self, text, method_idx=0, env=None, angle_mode="rad"):
        res = self.festep.explain_steps(text, env=env, method_idx=method_idx, angle_mode=angle_mode)
        self.assertIsInstance(res, dict, f"explain_steps({text!r}) did not return dict")
        for key in ("has_steps", "title", "problem_2d", "answer_2d", "answer_str", "steps", "methods", "method_idx"):
            self.assertIn(key, res, f"explain_steps({text!r}) missing key {key!r}")
        if res["has_steps"]:
            validate_spec2d(res["problem_2d"], f"steps({text!r}).problem_2d")
            validate_spec2d(res["answer_2d"], f"steps({text!r}).answer_2d")
            self.assertGreater(len(res["steps"]), 0, f"has_steps=True but steps list empty for {text!r}")
            for i, st in enumerate(res["steps"]):
                for sk in ("rule", "text", "before_2d", "after_2d", "expr_str", "substeps"):
                    self.assertIn(sk, st, f"steps({text!r}).steps[{i}] missing key {sk!r}")
                if st["before_2d"] is not None:
                    validate_spec2d(st["before_2d"], f"steps({text!r}).steps[{i}].before_2d")
                if st["after_2d"] is not None:
                    validate_spec2d(st["after_2d"], f"steps({text!r}).steps[{i}].after_2d")
        return res

    # --- Factoring Step-by-Step Algebraic Equivalence Audit ---

    def test_factoring_steps_algebraic_equivalence(self):
        # Inspired by FlowCE tools/hostgiac/factorcheck.py:
        # verify EVERY identity chain step numerically at multiple test points AND confirm final factored answer!
        cases = [
            # (poly, vars, expect_prime, require_keyword_or_None)
            ("6x^2*y+9x*y^2", ["x", "y"], False, None),
            ("-4x^2+16", ["x"], False, None),
            ("7y+14", ["y"], False, None),
            ("x*y+2x+3y+6", ["x", "y"], False, "group"),
            ("x*y+6+2*x+3*y", ["x", "y"], False, "rearrange"),
            ("x^2-5x+6", ["x"], False, None),
            ("x^2+5x*y+6y^2", ["x", "y"], False, None),
            ("3x^2+11x+6", ["x"], False, None),
            ("2x^2+7x*y+3y^2", ["x", "y"], False, None),
            ("4x^2-9y^2", ["x", "y"], False, "square"),
            ("4x^2+12x*y+9y^2", ["x", "y"], False, "square"),
            ("8x^3+27y^3", ["x", "y"], False, "cube"),
            ("x^3-8y^3", ["x", "y"], False, "cube"),
            ("x^3-x", ["x"], False, None),
            ("2x^3*y-8x*y^3", ["x", "y"], False, None),
            ("x^2+1", ["x"], True, "does not factor"),
            ("x^2+y^2", ["x", "y"], True, "does not factor"),
        ]
        pts = [
            {"x": 1.37, "y": 2.19, "a": 1.61, "b": -1.23},
            {"x": -1.83, "y": 1.47, "a": 2.31, "b": 0.89},
            {"x": 2.71, "y": -1.13, "a": -1.41, "b": 2.09},
            {"x": 0.63, "y": 2.83, "a": 1.17, "b": 3.11},
        ]

        for poly, vlist, is_prime, keyword in cases:
            with self.subTest(poly=poly):
                res = self._explain(f"factor({poly})")
                self.assertTrue(res["has_steps"], f"factor({poly}) expected has_steps=True")
                ans_str = res["answer_str"]
                self.assertTrue(ans_str, f"factor({poly}) empty answer_str")

                # 1. Final answer must equal original polynomial at every test point
                for pt in pts:
                    sub = {v: pt[v] for v in vlist}
                    orig_v = self.fecas.eval_num(poly, sub)
                    ans_v = self.fecas.eval_num(ans_str, sub)
                    self.assertIsNotNone(ans_v, f"factor({poly}) answer_str={ans_str!r} failed eval_num at {sub}")
                    self.assertLessEqual(
                        abs(ans_v - orig_v),
                        1e-5 * max(1.0, abs(orig_v)),
                        f"factor({poly}) answer_str={ans_str!r} != input at {sub}: {ans_v} vs {orig_v}",
                    )

                # 2. Final answer factor count matches fecas.eval_cas(factor(...))
                cas_ans = self.fecas.eval_cas(f"factor({poly})")
                if cas_ans["ok"] and not is_prime:
                    self.assertEqual(
                        count_nonconst_factors(ans_str),
                        count_nonconst_factors(cas_ans["exact"]),
                        f"factor({poly}): steps answer {ans_str!r} factor count != CAS {cas_ans['exact']!r}",
                    )

                # 3. Check EVERY identity chain step ("A = B = C") for exact algebraic equivalence
                all_text = " ".join(
                    f"{st['rule']} {st['text']} {st['expr_str']}" for st in res["steps"]
                ).lower()
                if keyword is not None:
                    self.assertIn(
                        keyword, all_text,
                        f"factor({poly}) expected keyword {keyword!r} in steps, got: {all_text!r}",
                    )

                for idx, st in enumerate(res["steps"]):
                    es = normalize_math_text(st["expr_str"])
                    if not es:
                        continue
                    # Strip optional human label prefix like "Check: (x-2)(x-3) = x^2-5x+6"
                    if ":" in es:
                        prefix, rest = es.split(":", 1)
                        if not any(ch in prefix for ch in "=+-*/^()"):
                            es = rest.strip()
                    # Skip comma-separated fact lines like "p*q = 6, p + q = -5" or root lines "x = ..."
                    commas = _split_top(es, ",")
                    if len(commas) > 1:
                        # Check numeric facts if purely numeric (e.g. "2*3=6, 2+3=5")
                        for c in commas:
                            sides = _split_top(c, "=")
                            if len(sides) == 2 and not _has_var(sides[0]) and not _has_var(sides[1]):
                                lv = self.fecas.eval_num(sides[0], {})
                                rv = self.fecas.eval_num(sides[1], {})
                                if lv is not None and rv is not None:
                                    self.assertAlmostEqual(
                                        lv, rv, places=5,
                                        msg=f"factor({poly}) step {idx} false fact: {c!r}",
                                    )
                        continue
                    sides = _split_top(es, "=")
                    if len(sides) >= 2:
                        # Skip single-var assignment like "u = x^2" or "a = 2x"
                        if re.fullmatch(r"[A-Za-z]\w*", sides[0].strip()):
                            continue
                        for pt in pts:
                            sub = {v: pt[v] for v in vlist}
                            v0 = self.fecas.eval_num(sides[0], sub)
                            if v0 is None:
                                continue
                            for s_i, side in enumerate(sides[1:], 1):
                                vi = self.fecas.eval_num(side, sub)
                                self.assertIsNotNone(
                                    vi,
                                    f"factor({poly}) step {idx} side {s_i} ({side!r}) failed eval_num at {sub}",
                                )
                                self.assertLessEqual(
                                    abs(vi - v0),
                                    1e-4 * max(1.0, abs(v0)),
                                    f"factor({poly}) step {idx} INVALID algebraic step {es!r} at {sub}: "
                                    f"{sides[0]!r}={v0} != {side!r}={vi}",
                                )

    # --- Calculus & Algebra Step Coverage ---

    def test_calculus_and_algebra_steps(self):
        # Integration by parts
        r_ibp = self._explain("integrate(x*sin(x), x)")
        self.assertTrue(r_ibp["has_steps"], "int(x*sin(x), x) should have steps")
        ibp_txt = " ".join(f"{s['rule']} {s['text']}" for s in r_ibp["steps"]).lower()
        self.assertIn("parts", ibp_txt, f"Expected integration by parts explanation, got: {ibp_txt!r}")
        # Verify antiderivative answer by finite diff
        ans_clean = strip_plus_c(r_ibp["answer_str"])
        h = 1e-5
        for x in (0.5, 1.2, 2.1):
            fp = self.fecas.eval_num(ans_clean, {"x": x + h, "C": 0.0})
            fm = self.fecas.eval_num(ans_clean, {"x": x - h, "C": 0.0})
            self.assertIsNotNone(fp)
            self.assertAlmostEqual((fp - fm) / (2 * h), x * math.sin(x), delta=1e-3)

        # Chain rule derivative
        r_ch = self._explain("diff(sin(x^2), x)")
        self.assertTrue(r_ch["has_steps"], "diff(sin(x^2), x) should have steps")
        ch_txt = " ".join(f"{s['rule']} {s['text']}" for s in r_ch["steps"]).lower()
        self.assertIn("chain", ch_txt, f"Expected chain rule in diff(sin(x^2),x) steps: {ch_txt!r}")
        for x in (-1.2, 0.7, 1.9):
            got = self.fecas.eval_num(r_ch["answer_str"], {"x": x})
            self.assertAlmostEqual(got, 2 * x * math.cos(x**2), delta=1e-4)

        # Limit sin(x)/x
        r_lim = self._explain("limit(sin(x)/x, x, 0)")
        self.assertTrue(r_lim["has_steps"], "limit(sin(x)/x, x, 0) should have steps")
        self.assertEqual(normalize_math_text(r_lim["answer_str"]).replace(" ", ""), "1")

        # Quadratic equation + F4 alternate method (method_idx=0 vs method_idx=1)
        r_q0 = self._explain("solve(x^2 - 5x + 6 = 0, x)", method_idx=0)
        self.assertTrue(r_q0["has_steps"], "Quadratic solve should have steps")
        self.assertGreaterEqual(
            len(r_q0["methods"]), 2,
            f"Quadratic solve should offer >=2 F4 methods, got {r_q0['methods']!r}",
        )
        r_q1 = self._explain("solve(x^2 - 5x + 6 = 0, x)", method_idx=1)
        self.assertTrue(r_q1["has_steps"], "Quadratic solve method_idx=1 should have steps")
        self.assertNotEqual(
            r_q0["methods"][r_q0["method_idx"]],
            r_q1["methods"][r_q1["method_idx"]],
            "F4 method_idx=0 and method_idx=1 selected the same method!",
        )
        for rq in (r_q0, r_q1):
            roots = parse_complex_solutions(rq["answer_str"])
            self.assertTrue(any(abs(z - 2) < 1e-4 for z in roots) and any(abs(z - 3) < 1e-4 for z in roots))

        # 2x2 system elimination
        r_sys = self._explain("solve([2x+y=5, x-y=1], [x, y])")
        self.assertTrue(r_sys["has_steps"], "2x2 system should have steps")
        sys_txt = " ".join(f"{s['rule']} {s['text']}" for s in r_sys["steps"]).lower()
        self.assertTrue(
            "elimin" in sys_txt or "substit" in sys_txt,
            f"Expected elimination/substitution in system steps: {sys_txt!r}",
        )

        # Inequality intervals
        r_ineq = self._explain("solve(x^2 - 4 < 0, x)")
        self.assertTrue(r_ineq["has_steps"], "Inequality x^2 - 4 < 0 should have steps")
        ineq_txt = " ".join(f"{s['rule']} {s['text']}" for s in r_ineq["steps"]).lower()
        self.assertTrue(
            "interval" in ineq_txt or "test" in ineq_txt or "critical" in ineq_txt or "sign" in ineq_txt,
            f"Expected interval/test-point explanation in inequality steps: {ineq_txt!r}",
        )

        # Polynomial division: Long Division vs Synthetic Division (method_idx=0 vs 1)
        r_div0 = self._explain("quo(x^3 - 2x^2 + 3x - 4, x - 2, x)", method_idx=0)
        self.assertTrue(r_div0["has_steps"], "Polynomial division should have steps")
        self.assertGreaterEqual(
            len(r_div0["methods"]), 2,
            f"Polynomial division should offer Long & Synthetic division methods, got {r_div0['methods']!r}",
        )
        methods_low = " ".join(m.lower() for m in r_div0["methods"])
        self.assertIn("long", methods_low)
        self.assertIn("synthetic", methods_low)
        r_div1 = self._explain("quo(x^3 - 2x^2 + 3x - 4, x - 2, x)", method_idx=1)
        self.assertTrue(r_div1["has_steps"], "Polynomial division method_idx=1 should have steps")

    # --- Modular Pack: fepksr (Series & Sequences) ---

    def test_pack_fepksr_series(self):
        import fepksr

        # Convergence tests
        conv_cases = [
            ("(1/2)^n", "converg"),
            ("1/n^2", "converg"),
            ("1/n", "diverg"),
            ("(-1)^n/n", "converg"),
            ("n/(n+1)", "diverg"),
            ("2^n/n!", "converg"),
        ]
        for term, expect in conv_cases:
            with self.subTest(term=term):
                res = fepksr.convergence_test(term, var="n", start=1)
                self.assertIsInstance(res, dict)
                blob = json.dumps(res, default=str).lower()
                self.assertIn(expect, blob, f"convergence_test({term!r}) expected {expect!r}, got {res!r}")

        # Interval of convergence
        ioc1 = fepksr.interval_of_convergence("x^n/n", var="n", xvar="x")
        self.assertIsInstance(ioc1, dict)
        blob1 = normalize_math_text(json.dumps(ioc1, default=str))
        self.assertTrue(
            "[-1, 1)" in blob1 or "[-1,1)" in blob1,
            f"interval_of_convergence(x^n/n) expected [-1, 1), got {ioc1!r}",
        )

        ioc2 = fepksr.interval_of_convergence("x^n/n!", var="n", xvar="x")
        blob2 = normalize_math_text(json.dumps(ioc2, default=str)).lower()
        self.assertTrue(
            "oo" in blob2 or "inf" in blob2,
            f"interval_of_convergence(x^n/n!) expected infinite radius / (-oo, oo), got {ioc2!r}",
        )

        # Series steps & Taylor sigma
        s_steps = fepksr.series_steps("sum(1/n^2, n, 1, oo)")
        self.assertIsInstance(s_steps, dict)
        self.assertTrue(s_steps.get("has_steps", True))

        tsig = fepksr.taylor_sigma("e^x", var="x", center=0)
        self.assertIsNotNone(tsig)

    # --- Modular Pack: fepkvc (Vectors, Lines & Curves) ---

    def test_pack_fepkvc_vectors(self):
        import fepkvc

        # Check via eval_cas pack commands OR direct functions on fepkvc
        r_dot = self.fecas.eval_cas("dot([1, 2, 3], [4, 5, 6])")
        self.assertTrue(r_dot["ok"], f"dot failed: {r_dot!r}")
        self.assertEqual(normalize_math_text(r_dot["exact"]).replace(" ", ""), "32")

        r_cross = self.fecas.eval_cas("cross([1, 0, 0], [0, 1, 0])")
        self.assertTrue(r_cross["ok"], f"cross failed: {r_cross!r}")
        self.assertIn("0", r_cross["exact"])
        self.assertIn("1", r_cross["exact"])
        # Exact [0, 0, 1] check
        nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", normalize_math_text(r_cross["exact"]))]
        self.assertEqual(nums, [0.0, 0.0, 1.0], f"cross([1,0,0],[0,1,0]) expected [0,0,1], got {r_cross['exact']!r}")

        r_proj = self.fecas.eval_cas("proj([3, 4], [1, 0])")
        self.assertTrue(r_proj["ok"], f"proj failed: {r_proj!r}")
        nums_p = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", normalize_math_text(r_proj["exact"]))]
        self.assertEqual(nums_p, [3.0, 0.0], f"proj([3,4],[1,0]) expected [3,0], got {r_proj['exact']!r}")

        r_grad = self.fecas.eval_cas("grad(x^2*y + y^3, [x, y])")
        if not r_grad["ok"]:
            r_grad = self.fecas.eval_cas("grad(x^2*y + y^3)")
        self.assertTrue(r_grad["ok"], f"grad failed: {r_grad!r}")
        g_txt = normalize_math_text(r_grad["exact"])
        self.assertIn("2", g_txt)
        self.assertIn("3", g_txt)

        # Space curve arc length on helix r(t) = [cos(t), sin(t), t], t in [0, 2*pi] -> 2*sqrt(2)*pi
        arc_fn = getattr(fepkvc, "arc_length", None) or getattr(fepkvc, "curve_arc_length", None)
        if arc_fn is not None:
            arc_res = arc_fn(["cos(t)", "sin(t)", "t"], 0, "2*pi", "t")
            blob = json.dumps(arc_res, default=str) if isinstance(arc_res, dict) else str(arc_res)
            # Evaluate numeric approximation if present
            want = 2.0 * math.sqrt(2.0) * math.pi
            found_close = False
            if isinstance(arc_res, dict):
                for k in ("approx", "value", "numeric", "result"):
                    v = arc_res.get(k)
                    if isinstance(v, (int, float)) and abs(v - want) < 1e-2:
                        found_close = True
                    elif isinstance(v, str):
                        cv = _eval_scalar_complex(v)
                        if cv is not None and abs(cv.real - want) < 1e-2:
                            found_close = True
                if not found_close and "exact" in arc_res:
                    cv = _eval_scalar_complex(arc_res["exact"])
                    if cv is not None and abs(cv.real - want) < 1e-2:
                        found_close = True
            self.assertTrue(found_close, f"Helix arc_length expected ~{want:.5f}, got {blob!r}")
        else:
            r_arc = self.fecas.eval_cas("arclen([cos(t), sin(t), t], t, 0, 2*pi)")
            self.assertTrue(r_arc["ok"], f"No arc_length helper or arclen CAS cmd in fepkvc: {r_arc!r}")

    # --- Modular Pack: fepkde (Differential Equations) ---

    def test_pack_fepkde_odes(self):
        import fepkde

        # Slope field helper
        s_val = fepkde.slope_at("x + y", 1.0, 2.0)
        self.assertIsNotNone(s_val)
        self.assertAlmostEqual(s_val, 3.0, places=5)

        # 2nd-order constant coeff homogeneous: y'' + 4y = 0 -> C1*cos(2x) + C2*sin(2x)
        r_ode2 = self.fecas.eval_cas("desolve(y'' + 4y = 0)")
        if not r_ode2["ok"]:
            r_ode2 = self.fecas.eval_cas("desolve(y'' + 4*y = 0, x, y)")
        self.assertTrue(r_ode2["ok"], f"desolve(y''+4y=0) failed: {r_ode2!r}")
        s2 = normalize_math_text(r_ode2["exact"])
        self.assertIn("cos", s2.lower(), f"y''+4y=0 missing cos(2x): {s2!r}")
        self.assertIn("sin", s2.lower(), f"y''+4y=0 missing sin(2x): {s2!r}")
        # Numerically verify y'' + 4y = 0 with C1=1.5, C2=-0.7
        rhs2 = s2.split("=", 1)[1].strip() if "=" in s2 else s2
        h = 1e-4
        for x in (0.3, 1.1, 2.0):
            ym = self.fecas.eval_num(rhs2, {"x": x - h, "C1": 1.5, "C2": -0.7, "c1": 1.5, "c2": -0.7})
            y0 = self.fecas.eval_num(rhs2, {"x": x, "C1": 1.5, "C2": -0.7, "c1": 1.5, "c2": -0.7})
            yp = self.fecas.eval_num(rhs2, {"x": x + h, "C1": 1.5, "C2": -0.7, "c1": 1.5, "c2": -0.7})
            self.assertIsNotNone(y0, f"Could not eval ODE solution {rhs2!r}")
            ypp = (yp - 2 * y0 + ym) / (h * h)
            self.assertLess(abs(ypp + 4 * y0), 1e-2, f"ODE solution {s2!r} fails y''+4y=0 at x={x}")

        # Separable ODE: y' = x*y -> C*e^(x^2/2)
        r_sep = self.fecas.eval_cas("desolve(y' = x*y)")
        if not r_sep["ok"]:
            r_sep = self.fecas.eval_cas("desolve(y' = x*y, x, y)")
        self.assertTrue(r_sep["ok"], f"desolve(y'=x*y) failed: {r_sep!r}")
        s_sep = normalize_math_text(r_sep["exact"])
        rhs_sep = s_sep.split("=", 1)[1].strip() if "=" in s_sep else s_sep
        for x in (0.4, 1.2):
            y0 = self.fecas.eval_num(rhs_sep, {"x": x, "C": 2.0, "C1": 2.0, "c": 2.0})
            yp = self.fecas.eval_num(rhs_sep, {"x": x + h, "C": 2.0, "C1": 2.0, "c": 2.0})
            ym = self.fecas.eval_num(rhs_sep, {"x": x - h, "C": 2.0, "C1": 2.0, "c": 2.0})
            self.assertIsNotNone(y0, f"Could not eval separable solution {rhs_sep!r}")
            self.assertAlmostEqual((yp - ym) / (2 * h), x * y0, delta=1e-2)

        # 1st-order linear IVP: y' + y = e^x, y(0) = 1 -> y = (1/2)e^x + (1/2)e^(-x)
        r_ivp = self.fecas.eval_cas("desolve(y' + y = e^x, y(0) = 1)")
        if not r_ivp["ok"]:
            solve_ode = getattr(fepkde, "solve_ode", None) or getattr(fepkde, "desolve", None)
            self.assertIsNotNone(solve_ode, f"IVP desolve failed and no solve_ode helper: {r_ivp!r}")
            r_ivp = solve_ode("y' + y = e^x", ic="y(0) = 1")
        s_ivp = normalize_math_text(r_ivp["exact"] if isinstance(r_ivp, dict) and "exact" in r_ivp else str(r_ivp))
        rhs_ivp = s_ivp.split("=", 1)[1].strip() if "=" in s_ivp else s_ivp
        for x in (0.0, 0.5, 1.3):
            got = self.fecas.eval_num(rhs_ivp, {"x": x})
            want = 0.5 * math.exp(x) + 0.5 * math.exp(-x)
            self.assertIsNotNone(got, f"Could not eval IVP solution {rhs_ivp!r}")
            self.assertAlmostEqual(got, want, delta=1e-4, msg=f"IVP mismatch at x={x}: {s_ivp!r}")

    # --- Modular Pack: fepkst (Statistics, Probability & analyze(f)) ---

    def test_pack_fepkst_stats_prob_analyze(self):
        import fepkst

        # 1. analyze_func("x^3 - 3x")
        an = fepkst.analyze_func("x^3 - 3x", var="x", angle_mode="rad")
        self.assertIsInstance(an, dict)
        for k in ("domain", "intercepts", "asymptotes", "monotonicity", "extrema", "concavity", "inflections", "rows"):
            self.assertIn(k, an, f"analyze_func missing key {k!r}")
        self.assertGreater(len(an["rows"]), 0)
        for label, val_str, val_2d in an["rows"]:
            self.assertIsInstance(label, str)
            self.assertIsInstance(val_str, str)
            if val_2d is not None:
                validate_spec2d(val_2d, f"analyze.rows[{label!r}]")
        ext_blob = json.dumps(an["extrema"], default=str)
        self.assertIn("-1", ext_blob, f"x^3-3x extrema missing x=-1: {ext_blob}")
        self.assertIn("1", ext_blob, f"x^3-3x extrema missing x=1: {ext_blob}")

        # 2. five_num_summary
        fns = fepkst.five_num_summary([2, 4, 6, 8, 10, 12, 14])
        self.assertAlmostEqual(fns["min"], 2.0, places=5)
        self.assertAlmostEqual(fns["med"], 8.0, places=5)
        self.assertAlmostEqual(fns["max"], 14.0, places=5)
        self.assertAlmostEqual(fns["mean"], 8.0, places=5)
        self.assertEqual(fns["n"], 7)
        self.assertAlmostEqual(fns["Q1"], 4.0, places=5)
        self.assertAlmostEqual(fns["Q3"], 12.0, places=5)
        self.assertAlmostEqual(fns["sigma_x"], 4.0, places=5)
        self.assertAlmostEqual(fns["sx"], math.sqrt(112.0 / 6.0), places=5)

        # 3. fit_regression with r^2
        reg_lin = fepkst.fit_regression([1, 2, 3, 4, 5], [3, 5, 7, 9, 11], kind="lin")
        self.assertAlmostEqual(reg_lin["r2"], 1.0, places=6)
        self.assertAlmostEqual(reg_lin["fn"](10), 21.0, places=4)

        reg_quad = fepkst.fit_regression([-2, -1, 0, 1, 2], [5, 2, 1, 2, 5], kind="quad")
        self.assertAlmostEqual(reg_quad["r2"], 1.0, places=5)
        self.assertAlmostEqual(reg_quad["fn"](3), 10.0, places=4)

        reg_exp = fepkst.fit_regression([0, 1, 2, 3], [2, 2 * math.e, 2 * math.e**2, 2 * math.e**3], kind="exp")
        self.assertAlmostEqual(reg_exp["r2"], 1.0, places=4)

        # 4. Distributions (checked against FlowCE tools/prob/prob_test.cc reference values!)
        def _res_num(d):
            self.assertIsInstance(d, dict)
            self.assertIn("result", d)
            v = d["result"]
            return float(v) if not isinstance(v, (int, float)) else v

        # Normal
        n_pdf0 = _res_num(fepkst.dist_calc("normal", "pdf", {"mu": 0, "sigma": 1, "x": 0}))
        self.assertAlmostEqual(n_pdf0, 0.398942, delta=5e-4)

        n_cdf_196 = _res_num(fepkst.dist_calc("normal", "cdf", {"mu": 0, "sigma": 1, "lo": -1e9, "hi": 1.96, "x": 1.96}))
        self.assertAlmostEqual(n_cdf_196, 0.975002, delta=1e-3)

        n_cdf_11 = _res_num(fepkst.dist_calc("normal", "cdf", {"mu": 0, "sigma": 1, "lo": -1, "hi": 1}))
        self.assertAlmostEqual(n_cdf_11, 0.682689, delta=1e-3)

        n_inv = _res_num(fepkst.dist_calc("normal", "inv", {"mu": 0, "sigma": 1, "p": 0.975, "area": 0.975}))
        self.assertAlmostEqual(n_inv, 1.959964, delta=2e-3)

        # Student-t (df=24, x=2.31 -> 0.985099; inv(0.975, df=24) -> 2.063899)
        t_cdf = _res_num(fepkst.dist_calc("t", "cdf", {"df": 24, "lo": -1e9, "hi": 2.31, "x": 2.31}))
        self.assertAlmostEqual(t_cdf, 0.985099, delta=2e-3)

        t_inv = _res_num(fepkst.dist_calc("t", "inv", {"df": 24, "p": 0.975, "area": 0.975}))
        self.assertAlmostEqual(t_inv, 2.063899, delta=5e-3)

        # Chi-square (df=5, x=3.2 -> 0.330817; df=1, x=3.841459 -> 0.95)
        chi_cdf = _res_num(fepkst.dist_calc("chi2", "cdf", {"df": 5, "lo": 0, "hi": 3.2, "x": 3.2}))
        self.assertAlmostEqual(chi_cdf, 0.330817, delta=2e-3)

        # Binomial (n=20, p=0.3: pmf(5)=0.178863, cdf(5)=0.416371)
        b_pmf = _res_num(fepkst.dist_calc("binomial", "pmf", {"n": 20, "p": 0.3, "k": 5, "x": 5}))
        self.assertAlmostEqual(b_pmf, 0.178863, delta=1e-3)

        b_cdf = _res_num(fepkst.dist_calc("binomial", "cdf", {"n": 20, "p": 0.3, "k": 5, "x": 5, "lo": 0, "hi": 5}))
        self.assertAlmostEqual(b_cdf, 0.416371, delta=1e-3)

        # Poisson (lam=4: pmf(3)=0.195367, cdf(6)-cdf(1)=0.797748)
        p_pmf = _res_num(fepkst.dist_calc("poisson", "pmf", {"lam": 4, "mu": 4, "k": 3, "x": 3}))
        self.assertAlmostEqual(p_pmf, 0.195367, delta=1e-3)

        p_cdf = _res_num(fepkst.dist_calc("poisson", "cdf", {"lam": 4, "mu": 4, "k": 3, "x": 3, "lo": 0, "hi": 3}))
        want_pcdf = sum(math.exp(-4) * (4**k) / math.factorial(k) for k in range(4))
        self.assertAlmostEqual(p_cdf, want_pcdf, delta=1e-3)

        # Hypothesis tests & confidence intervals (ttest, tint, chi2 gof)
        tt = fepkst.dist_calc("t", "ttest", {"data": [10, 12, 11, 13, 14], "mu0": 10})
        self.assertTrue(tt.get("ok"))
        self.assertAlmostEqual(tt["t_stat"], 2.828427, delta=1e-3)
        self.assertAlmostEqual(tt["p_value"], 0.047421, delta=1e-3)
        self.assertGreater(len(tt.get("curve", [])), 10)

        ti = fepkst.dist_calc("t", "tint", {"data": [10, 12, 11, 13, 14], "conf": 0.95})
        self.assertTrue(ti.get("ok"))
        self.assertAlmostEqual(ti["lo"], 10.0368, delta=1e-2)
        self.assertAlmostEqual(ti["hi"], 13.9632, delta=1e-2)

        gof = fepkst.dist_calc("chi2", "gof", {"obs": [18, 22, 20], "exp": [20, 20, 20]})
        self.assertTrue(gof.get("ok"))
        self.assertAlmostEqual(gof["chi2"], 0.4, delta=1e-5)
        self.assertAlmostEqual(gof["p_value"], 0.818731, delta=1e-3)

    def test_flowce_factoring_corpora_252_problems(self):
        """Verify all 252 tagged problems across FlowCE's 5 factoring corpora end at an
        algebraically equivalent answer and every identity chain step is algebraically valid."""
        pts = [
            {"x": 1.37, "y": 2.19, "z": 1.53, "a": 1.61, "b": -1.23, "c": 0.91, "d": 2.07, "m": 1.43, "n": -1.17, "p": 1.79, "q": 0.83},
            {"x": -1.83, "y": 1.47, "z": -0.97, "a": 2.31, "b": 0.89, "c": -1.31, "d": 1.13, "m": -0.77, "n": 2.11, "p": -1.29, "q": 1.67},
        ]
        checked = 0
        failures = []
        for fn in (
            "corpus_core_gcf.txt",
            "corpus_grouping.txt",
            "corpus_onevar.txt",
            "corpus_special.txt",
            "corpus_trinomials.txt",
        ):
            path = os.path.join(FACTOR_CORPUS_DIR, fn)
            self.assertTrue(os.path.isfile(path), f"Missing corpus {path}")
            with open(path, "r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    m = re.match(r"^(factor\(.+\))\s*(?:#\s*expect:\s*(\S+))?", line)
                    if not m or m.group(2) not in ("steps", "prime"):
                        continue
                    prob, tag = m.group(1), m.group(2)
                    poly = prob[len("factor("):-1]
                    checked += 1
                    res = self.festep.explain_steps(prob)
                    if not res.get("has_steps"):
                        failures.append(f"{fn}: {prob} -> NO STEPS (expected {tag})")
                        continue
                    ans = res["answer_str"]
                    bad = False
                    for pt in pts:
                        ov = self.fecas.eval_num(poly, pt)
                        av = self.fecas.eval_num(ans, pt)
                        if ov is None or av is None or abs(ov - av) > 1e-4 * max(1.0, abs(ov)):
                            failures.append(f"{fn}: {prob} -> answer {ans!r} mismatch ({av} != {ov})")
                            bad = True
                            break
                    if bad:
                        continue
                    for idx, st in enumerate(res["steps"]):
                        es = normalize_math_text(st["expr_str"])
                        if not es:
                            continue
                        if ":" in es:
                            pref, rest = es.split(":", 1)
                            if not any(ch in pref for ch in "=+-*/^()"):
                                es = rest.strip()
                        if len(_split_top(es, ",")) > 1:
                            continue
                        sides = _split_top(es, "=")
                        if len(sides) >= 2 and not re.fullmatch(r"[A-Za-z]\w*", sides[0].strip()):
                            for pt in pts:
                                v0 = self.fecas.eval_num(sides[0], pt)
                                if v0 is None:
                                    continue
                                for side in sides[1:]:
                                    vi = self.fecas.eval_num(side, pt)
                                    if vi is None or abs(vi - v0) > 1e-4 * max(1.0, abs(v0)):
                                        failures.append(f"{fn}: {prob} step {idx} invalid {es!r} ({vi} != {v0})")
                                        bad = True
                                        break
                                if bad:
                                    break
                        if bad:
                            break
        self.assertGreaterEqual(checked, 250, f"Expected >=250 corpus problems, checked {checked}")
        self.assertEqual(failures, [], f"{len(failures)}/{checked} corpus failures:\n  " + "\n  ".join(failures[:15]))

    # --- Graceful Degradation When Optional Packs Are Absent ---

    def test_graceful_degradation_without_optional_packs(self):
        # Run in an isolated Python -B subprocess where all fepk* modules are blocked via sys.modules=None
        script = (
            "import sys\n"
            f"sys.path.insert(0, {EVO_DIR!r})\n"
            "for mod in ('fepksr', 'fepkvc', 'fepkde', 'fepkst'):\n"
            "    sys.modules[mod] = None\n"
            "import fecore, fecas, festep\n"
            "r1 = fecas.eval_cas('integrate(x*sin(x), x)')\n"
            "assert r1['ok'], f'int failed without packs: {r1}'\n"
            "r2 = fecas.eval_cas('factor(x^2 - 5x + 6)')\n"
            "assert r2['ok'], f'factor failed without packs: {r2}'\n"
            "r3 = fecas.eval_cas('sum(1/n^2, n, 1, oo)')\n"
            "assert r3['ok'], f'basel sum failed without packs: {r3}'\n"
            "s1 = festep.explain_steps('factor(x^2 - 5x + 6)')\n"
            "assert s1['has_steps'], f'factor steps failed without packs: {s1}'\n"
            "s2 = festep.explain_steps('integrate(x*sin(x), x)')\n"
            "assert s2['has_steps'], f'int steps failed without packs: {s2}'\n"
            "# Pack-only command must degrade gracefully (no unhandled ImportError/crash)\n"
            "r_miss = fecas.eval_cas('desolve(y\\'+y=0)')\n"
            "assert isinstance(r_miss, dict), f'missing pack command did not return dict: {r_miss}'\n"
            "print('DEGRADATION_OK')\n"
        )
        proc = subprocess.run(
            [sys.executable, "-B", "-c", script],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"Graceful degradation failed (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        self.assertIn("DEGRADATION_OK", proc.stdout)


# ---------------------------------------------------------------------------
# 4. TI-84 Evo .8x(letter)2 (CBOR .8xpy2) & Minified .py Packager Verification
# ---------------------------------------------------------------------------

class TestPackager8xv(unittest.TestCase):
    def test_evo_format_vectors_and_minifier(self):
        """Verify pack_8xv against EVO_FORMAT_SPEC.md byte-exact protocol vectors,
        odd/even checksum parity, Connect Evo 65,535 B payload cap, and minifier round-trip."""
        import pack_8xv

        # 1. Exact 109-byte CBOR test vector from EVO_FORMAT_SPEC.md Section 6.1 (pyscript / "print(42)\n")
        want_cbor = bytes.fromhex(
            "bf686d65746144617461bf64747970650f6776657273696f6e01"
            "646e616d65500fe818e812e802e811e808e80fe813e8ff"
            "6776657273696f6e016473697a65182464646174615824"
            "1301000024000000080000005059534352495054000a0000027072696e74283432290a00ff"
        )
        got_cbor = pack_8xv.build_evo_python_cbor("pyscript", "print(42)\n")
        self.assertEqual(len(got_cbor), 109)
        self.assertEqual(got_cbor, want_cbor, "109-byte pyscript CBOR vector mismatch!")

        # 2. Exact FACTS token name encoding (Section 5.1) & PYSCRIPT Kermit URL encoding (Section 5.3)
        facts_tok = pack_8xv.encode_evo_name("FACTS", null_terminate=True)
        self.assertEqual(facts_tok.hex(), "05e800e802e813e812e80000")
        self.assertEqual(pack_8xv.decode_evo_name(facts_tok), "FACTS")

        pyscript_url = pack_8xv.url_encode_evo_name(
            pack_8xv.encode_evo_name("PYSCRIPT", null_terminate=False)
        )
        self.assertEqual(
            pyscript_url,
            "%EE%A0%8F%EE%A0%98%EE%A0%92%EE%A0%82%EE%A0%91%EE%A0%88%EE%A0%8F%EE%A0%93",
        )

        # 3. Checksum odd/even length parity check (Section 4.1)
        for length in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 109, 110, 360, 593):
            buf = bytes((i * 37 + 13) & 0xFF for i in range(length))
            self.assertEqual(
                pack_8xv.evo_checksum(buf),
                evo_checksum_ref(buf),
                f"evo_checksum parity mismatch at len={length}",
            )
            # Verify trailer is stored BIG-ENDIAN
            if length >= 5:
                cs = evo_checksum_ref(buf)
                framed = buf + struct.pack(">H", cs)
                self.assertTrue(pack_8xv.verify_evo_checksum(framed))
                # Flipping one byte in checksummed region must fail verification (for length >= 7)
                if length >= 7:
                    bad = bytearray(framed)
                    bad[0] ^= 0xFF
                    self.assertFalse(pack_8xv.verify_evo_checksum(bytes(bad)))

        # 4. Hard 65,535 B TI Connect Evo payload limit ($234)
        max_src_len = MAX_EVO_PY_PAYLOAD - 18 - len("FETEST")
        ok_payload = pack_8xv.build_evo_python_source_payload("FETEST", "a" * max_src_len)
        self.assertEqual(len(ok_payload), MAX_EVO_PY_PAYLOAD)
        with self.assertRaises(ValueError):
            pack_8xv.build_evo_python_source_payload("FETEST", "a" * (max_src_len + 1))

        # 5. Minifier + .8xpy2 full round-trip verified by BOTH independent parser & pack_8xv.verify_evo_file
        sample_src = (
            '"""Module docstring that should be stripped."""\n'
            "# Top comment\n"
            "import math\n\n"
            "def f(x):\n"
            '    """Function docstring."""\n'
            "    # inline comment\n"
            "    return math.sin(x) + 1\n"
        )
        mini = pack_8xv.minify_python(sample_src)
        self.assertIsInstance(mini, str)
        self.assertLess(len(mini), len(sample_src))
        ast.parse(mini)
        ns = {}
        exec(mini, ns)
        self.assertAlmostEqual(ns["f"](0.5), math.sin(0.5) + 1.0, places=9)

        raw = pack_8xv.build_evo_python_file("FETEST", mini)
        parsed = parse_evo_8xpy2(raw)
        self.assertEqual(parsed["varname"], "FETEST")
        self.assertEqual(parsed["type"], 15)
        self.assertEqual(parsed["py_source"], mini)
        vinfo = pack_8xv.verify_evo_file(raw, check_ast=True)
        self.assertTrue(vinfo["ok"], f"verify_evo_file failed: {vinfo['errors']}")
        self.assertEqual(vinfo["checksum_hex"], parsed["checksum_hex"])

    def test_minifier_comprehension_outer_local_regression(self):
        """Regression test for #18: Python 3 evaluates generators[0].iter in the enclosing
        function scope, so local renaming must NOT mismatch outer locals used as comprehension iterables."""
        import pack_8xv

        src = (
            "def check_all(a, b):\n"
            "    items = [a, b]\n"
            "    r1 = any(x is None for x in items)\n"
            "    r2 = [x * 2 for x in items if x is not None]\n"
            "    r3 = {x for x in items if x is not None}\n"
            "    r4 = {x: x + 1 for x in items if x is not None}\n"
            "    return (r1, r2, sorted(r3), r4)\n"
        )
        mini = pack_8xv.minify_python(src)
        ast.parse(mini)
        ns = {}
        exec(mini, ns)
        self.assertEqual(ns["check_all"](3, 5), (False, [6, 10], [3, 5], {3: 4, 5: 6}))
        self.assertEqual(ns["check_all"](3, None), (True, [6], [3], {3: 4}))

    def test_minified_8xpy2_runtime_execution(self):
        """Extract all 12 .8xpy2 containers from dist/evo/8xpy2/ via our independent CBOR parser
        and execute CAS, steps, all 4 packs, and minified FEUI (under ti_plotlib fallback) in isolation."""
        manifest_path = os.path.join(DIST_EVO_DIR, "manifest.json")
        self.assertTrue(os.path.isfile(manifest_path), f"Missing {manifest_path}; run build_evo.py first")
        with open(manifest_path, "r", encoding="utf-8") as fh:
            manifest = json.load(fh)

        sim_dir = os.path.join(REPO_ROOT, "sim")
        with tempfile.TemporaryDirectory(prefix="flowevo_8xpy2_rt_") as tmpdir:
            for entry in list(manifest["core"]) + list(manifest["packs"]):
                f_evo = os.path.join(DIST_EVO_DIR, entry["file"])
                with open(f_evo, "rb") as fh:
                    parsed = parse_evo_8xpy2(fh.read())
                mod_name = parsed["varname"].lower()
                with open(os.path.join(tmpdir, f"{mod_name}.py"), "w", encoding="utf-8") as out:
                    out.write(parsed["py_source"])

            smoke = (
                "import sys\n"
                f"sys.path.insert(0, {sim_dir!r})\n"
                f"sys.path.insert(0, {tmpdir!r})\n"
                "import ti_plotlib, ti_system\n"
                "fb_mod = ti_plotlib._d\n"
                "sp_calls = []\n"
                "_orig_sp = ti_plotlib.show_plot\n"
                "def _spy_sp():\n"
                "    sp_calls.append(1)\n"
                "    return _orig_sp()\n"
                "ti_plotlib.show_plot = _spy_sp\n"
                "sys.modules['ti_draw'] = None\n"
                "import fecore, fecas, festep, fepksr, fepkvc, fepkde, fepkst, feui, feedit, fegrph, feapps, flowevo\n"
                "assert fecas.eval_cas('log(8, 4)')['exact'].replace(' ', '') == '3/2'\n"
                "assert fecas.eval_cas('solve(x^2+9=0, x)')['ok']\n"
                "assert fecas.eval_cas('integrate(x*sin(x), x)')['ok']\n"
                "assert fecas.eval_cas('integrate(1/(x^2-1), x)')['ok']\n"
                "assert fecas.eval_cas('integrate(e^(-x), x, 0, oo)')['exact'].strip() == '1'\n"
                "assert fecas.eval_cas('sum(1/n^2, n, 1, oo)')['ok']\n"
                "assert festep.explain_steps('factor(x*y+6+2*x+3*y)')['has_steps']\n"
                "assert festep.explain_steps('integrate(x*sin(x), x)')['has_steps']\n"
                "assert festep.explain_steps('solve(x^2-5x+6=0, x)', method_idx=1)['has_steps']\n"
                "assert fepksr.interval_of_convergence('x^n/n', var='n', xvar='x')\n"
                "assert fepkvc.arc_length(['cos(t)', 'sin(t)', 't'], 0, '2*pi', 't')['ok']\n"
                "assert fepkde.ode_steps(\"y'' + 4y = 0\")['has_steps']\n"
                "assert fepkst.analyze_func('x^3 - 3x')['rows']\n"
                "# Also verify minified FEUI + FlowEvoApp run cleanly under ti_plotlib fallback\n"
                "app = flowevo.FlowEvoApp()\n"
                "app.evaluate_input('sum(1/n^2, n, 1, oo)')\n"
                "app.render()\n"
                "assert len(sp_calls) >= 1, 'Expected minified FEUI to flush via ti_plotlib.show_plot()'\n"
                "assert len(set(fb_mod.get_framebuffer_image().getdata())) >= 4\n"
                "print('MINIFIED_8XPY2_RUNTIME_OK')\n"
            )
            proc = subprocess.run(
                [sys.executable, "-B", "-c", smoke],
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(
                proc.returncode,
                0,
                f"Minified .8xpy2 runtime execution FAILED (rc={proc.returncode}):\n"
                f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
            )
            self.assertIn("MINIFIED_8XPY2_RUNTIME_OK", proc.stdout)

    def test_dist_evo_8xpy2_py_zips_embedded_bundle_and_budget(self):
        manifest_path = os.path.join(DIST_EVO_DIR, "manifest.json")
        if not os.path.isfile(manifest_path):
            build_script = os.path.join(TOOLS_EVO_DIR, "build_evo.py")
            self.assertTrue(os.path.isfile(build_script), f"Missing {build_script}")
            proc = subprocess.run(
                [sys.executable, "-B", build_script],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(
                proc.returncode,
                0,
                f"build_evo.py failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
            )

        # Ensure ZERO stale legacy .8xv / .b84 files remain in dist/evo/
        self.assertFalse(
            os.path.exists(os.path.join(DIST_EVO_DIR, "8xv")),
            "Stale legacy dist/evo/8xv/ directory must be removed for TI-84 Evo!",
        )
        stale_b84 = [f for f in os.listdir(DIST_EVO_DIR) if f.lower().endswith(".b84")]
        self.assertEqual(stale_b84, [], f"Stale legacy .b84 bundles remain: {stale_b84}")

        with open(manifest_path, "r", encoding="utf-8") as fh:
            manifest = json.load(fh)

        for key in (
            "version", "target", "format", "evo_type", "max_payload_bytes",
            "ram_budget_bytes", "archive_budget_bytes", "transport", "bundles", "totals", "core", "packs",
        ):
            self.assertIn(key, manifest, f"manifest.json missing key {key!r}")
        self.assertEqual(manifest["format"], "8xpy2+py")
        self.assertEqual(manifest["evo_type"], 15)
        self.assertEqual(manifest["max_payload_bytes"], MAX_EVO_PY_PAYLOAD)
        self.assertEqual(manifest["ram_budget_bytes"], RAM_BUDGET_BYTES)
        self.assertEqual(manifest["archive_budget_bytes"], ARCHIVE_BUDGET_BYTES)
        self.assertEqual(manifest["transport"]["protocol"], "webserial-kermit")
        self.assertEqual(manifest["transport"]["usb_vendor_id"].lower(), "0x0451")
        self.assertEqual(manifest["transport"]["usb_product_id"].lower(), "0xe018")
        self.assertEqual(manifest["transport"]["baud_rate"], 115200)

        evo_py_stems = {
            os.path.splitext(f)[0].upper()
            for f in os.listdir(EVO_DIR)
            if f.endswith(".py")
        }
        allowed_siblings = {s.lower() for s in evo_py_stems}

        all_entries = list(manifest["core"]) + list(manifest["packs"])
        self.assertEqual(len(manifest["core"]), 32, "Expected 32 core modules in manifest")
        self.assertEqual(len(manifest["packs"]), 4, "Expected 4 optional packs in manifest")
        for entry in manifest["core"]:
            cap = 10500 if entry["varname"] == "FLOWEVO" else 19000
            self.assertLessEqual(
                entry["size_py"],
                cap,
                f"Core module {entry['varname']} ({entry['size_py']} B) exceeds {cap} B MicroPython compile budget!",
            )

        seen_varnames = set()
        total_8xpy2_bytes = 0

        for entry in all_entries:
            varname = entry["varname"]
            seen_varnames.add(varname)
            f_evo = os.path.join(DIST_EVO_DIR, entry["file"])
            f_py = os.path.join(DIST_EVO_DIR, entry["py_file"])
            self.assertTrue(os.path.isfile(f_evo), f"Missing generated .8xpy2: {f_evo}")
            self.assertTrue(os.path.isfile(f_py), f"Missing minified .py: {f_py}")

            with open(f_evo, "rb") as fh:
                raw_evo = fh.read()
            with open(f_py, "rb") as fh:
                raw_py = fh.read()

            self.assertEqual(len(raw_evo), entry["size_8xpy2"], f"size_8xpy2 mismatch for {varname}")
            self.assertEqual(len(raw_py), entry["size_py"], f"size_py mismatch for {varname}")

            # Independent CBOR + big-endian XOR-fold checksum + subtype-1 Python payload verification
            parsed = parse_evo_8xpy2(raw_evo)
            self.assertEqual(parsed["varname"], varname)
            self.assertEqual(parsed["checksum_hex"], entry["checksum"])
            self.assertEqual(parsed["payload_size"], entry["size_payload"])
            self.assertEqual(parsed["source_bytes"], raw_py, f"{varname}: .py on disk differs from .8xpy2 payload")

            # Verify TI Connect Evo hard 65,535 B payload limit (18 + len(name) + len(src) <= 65535)
            calc_payload = 18 + len(varname) + len(raw_py)
            self.assertEqual(calc_payload, parsed["payload_size"])
            self.assertLessEqual(
                calc_payload,
                MAX_EVO_PY_PAYLOAD,
                f"{varname}: payload {calc_payload} B exceeds Connect Evo 65,535 B limit!",
            )

            # Minified Python inside .8xpy2/.py must be valid AST AND pass CircuitPython import audit!
            violations = audit_circuitpython_source(
                parsed["py_source"], f"{varname}.8xpy2", allowed_siblings
            )
            self.assertEqual(
                violations, [],
                f"Minified .8xpy2 payload for {varname} failed AST/CircuitPython audit:\n"
                + "\n".join(violations),
            )
            total_8xpy2_bytes += len(raw_evo)

        missing_from_manifest = sorted(evo_py_stems - seen_varnames)
        self.assertEqual(
            missing_from_manifest, [],
            f"evo/*.py modules missing from dist/evo/manifest.json: {missing_from_manifest}",
        )

        # Verify TI-84 Evo RAM (512 KB) & Archive (3 MB) budgets
        core_8xpy2_bytes = sum(e["size_8xpy2"] for e in manifest["core"])
        self.assertLess(
            core_8xpy2_bytes,
            RAM_BUDGET_BYTES,
            f"Core .8xpy2 size ({core_8xpy2_bytes} B) exceeds 512 KB RAM budget!",
        )
        self.assertLess(
            total_8xpy2_bytes,
            RAM_BUDGET_BYTES,
            f"Full .8xpy2 size ({total_8xpy2_bytes} B) exceeds 512 KB RAM budget!",
        )
        self.assertLess(
            total_8xpy2_bytes,
            ARCHIVE_BUDGET_BYTES,
            f"Full .8xpy2 size ({total_8xpy2_bytes} B) exceeds 3 MB Archive budget!",
        )

        # Verify all 4 ZIP bundles (minified .py for connectevo.ti.com + .8xpy2 for direct serial/WebTILP)
        core_varnames = {e["varname"] for e in manifest["core"]}
        full_varnames = seen_varnames
        bundle_checks = [
            ("FlowEvo-Core-py.zip", "py", core_varnames),
            ("FlowEvo-Full-py.zip", "py", full_varnames),
            ("FlowEvo-Core-8xpy2.zip", "8xpy2", core_varnames),
            ("FlowEvo-Full-8xpy2.zip", "8xpy2", full_varnames),
        ]
        for zname, zkind, expected_vars in bundle_checks:
            zpath = os.path.join(DIST_EVO_DIR, zname)
            self.assertTrue(os.path.isfile(zpath), f"Missing bundle {zpath}")
            with zipfile.ZipFile(zpath, "r") as zf:
                found_vars = set()
                for n in zf.namelist():
                    raw_entry = zf.read(n)
                    if zkind == "8xpy2" and n.lower().endswith(".8xpy2"):
                        inner = parse_evo_8xpy2(raw_entry)
                        found_vars.add(inner["varname"])
                    elif zkind == "py" and n.lower().endswith(".py"):
                        stem = os.path.splitext(os.path.basename(n))[0].upper()
                        ast.parse(raw_entry.decode("utf-8"))
                        self.assertLessEqual(18 + len(stem) + len(raw_entry), MAX_EVO_PY_PAYLOAD)
                        found_vars.add(stem)
                self.assertEqual(
                    found_vars, expected_vars,
                    f"{zname} entries {found_vars} != expected {expected_vars}",
                )

        # Verify dist/evo/embedded_bundle.js (classic non-module JS offline bundle for file://)
        emb_path = os.path.join(DIST_EVO_DIR, "embedded_bundle.js")
        self.assertTrue(os.path.isfile(emb_path), f"Missing {emb_path}")
        with open(emb_path, "r", encoding="utf-8") as fh:
            emb_js = fh.read()
        self.assertNotRegex(emb_js, r"^\s*(?:import|export)\b", "embedded_bundle.js must be classic non-module JS!")
        self.assertIn("FLOWEVO_BUNDLE_DATA", emb_js, "embedded_bundle.js missing FLOWEVO_BUNDLE_DATA assignment")
        m_js = re.search(r"var\s+data\s*=\s*(\{.*\});", emb_js, re.S)
        if m_js is None:
            m_js = re.search(r"FLOWEVO_BUNDLE_DATA\s*=\s*(\{.*\})\s*;?", emb_js, re.S)
        self.assertIsNotNone(m_js, "embedded_bundle.js missing JSON bundle payload")
        emb_obj = json.loads(m_js.group(1))
        self.assertEqual(emb_obj["manifest"], manifest)
        files_map = emb_obj["files"]
        self.assertIn("manifest.json", files_map)
        for entry in all_entries:
            for rel in (entry["file"], entry["py_file"]):
                self.assertIn(rel, files_map, f"embedded_bundle.js missing {rel}")
                decoded = base64.b64decode(files_map[rel])
                with open(os.path.join(DIST_EVO_DIR, rel), "rb") as fh:
                    disk_bytes = fh.read()
                self.assertEqual(decoded, disk_bytes, f"embedded_bundle.js base64 mismatch for {rel}")

    def test_low_memory_startup_isolation_overlay_eviction_and_retry(self):
        """Verify minified Core .8xpy2 modules enforce low-RAM startup isolation,
        automatic module eviction under MicroPython gc.mem_free(), string-only env
        (zero AST retention), Graph decoupled from CAS, and MemoryError auto-retry."""
        manifest_path = os.path.join(DIST_EVO_DIR, "manifest.json")
        self.assertTrue(os.path.isfile(manifest_path), f"Missing {manifest_path}")
        with open(manifest_path, "r", encoding="utf-8") as fh:
            manifest = json.load(fh)

        sim_dir = os.path.join(REPO_ROOT, "sim")
        with tempfile.TemporaryDirectory(prefix="flowevo_lowmem_") as tmpdir:
            for entry in manifest["core"]:
                f_evo = os.path.join(DIST_EVO_DIR, entry["file"])
                with open(f_evo, "rb") as fh:
                    parsed = parse_evo_8xpy2(fh.read())
                with open(os.path.join(tmpdir, f"{parsed['varname'].lower()}.py"), "w", encoding="utf-8") as out:
                    out.write(parsed["py_source"])

            script = (
                "import gc, sys\n"
                f"sys.path.insert(0, {sim_dir!r})\n"
                f"sys.path.insert(0, {tmpdir!r})\n"
                "def fe_loaded():\n"
                "    return sorted(m for m in sys.modules if m.startswith(('fe', 'flowevo')) and sys.modules[m] is not None)\n"
                "import flowevo\n"
                "assert fe_loaded() == ['flowevo'], f'Eager imports on flowevo import: {fe_loaded()}'\n"
                "app = flowevo.FlowEvoApp()\n"
                "app.render()\n"
                "assert fe_loaded() == ['feedit', 'feui', 'flowevo'], f'Unexpected modules on Home welcome: {fe_loaded()}'\n"
                "# Simulate TI-84 Evo constrained MicroPython gc.mem_free()\n"
                "gc.mem_free = lambda: 40000\n"
                "app.evaluate_input('5 -> b')\n"
                "app.evaluate_input('b + 2')\n"
                "assert app.history[-1]['exact'].strip() == '7', app.history[-1]\n"
                "assert all(isinstance(v, (str, int, float)) for v in app.env.values()), f'AST leaked into env: {app.env}'\n"
                "app.evaluate_input('integrate(x*sin(x), x)')\n"
                "app.render()\n"
                "assert app.history[-1]['ok'] and 'cos(x)' in app.history[-1]['exact']\n"
                "for heavy in ('fecore', 'feparse', 'fecas', 'fealg', 'fecalc', 'festep', 'festalg', 'festcal', 'fegrph', 'feapps'):\n"
                "    assert heavy not in sys.modules, f'Heavy module {heavy} was not evicted after eval!'\n"
                "# Open Steps screen -> computes steps then evicts festep/festalg/festcal\n"
                "app.step_key('enter')\n"
                "app.render()\n"
                "for sm in ('festep', 'festalg', 'festcal', 'fecas', 'fealg', 'fecalc', 'feapps'):\n"
                "    assert sm not in sys.modules, f'Step/CAS module {sm} remained loaded during Steps render!'\n"
                "app.step_key('clear')\n"
                "# Open Graph screen -> must NOT import fecas/fealg/fecalc/feedit\n"
                "app.evaluate_input('graph(x^3 - 3*x)')\n"
                "app.render()\n"
                "for gm in ('fecas', 'fealg', 'fecalc', 'feedit', 'festep', 'feapps'):\n"
                "    assert gm not in sys.modules, f'Unexpected module {gm} loaded on Graph screen!'\n"
                "app.step_key('clear')\n"
                "app.render()\n"
                "assert 'fegrph' not in sys.modules and 'fegrx' not in sys.modules, f'Graph not evicted on close: {fe_loaded()}'\n"
                "# Verify automatic MemoryError retry with full UI swap recovers cleanly\n"
                "calls = [0]\n"
                "import fecas\n"
                "_orig_eval = fecas.eval_cas\n"
                "def _flaky_eval(*a, **kw):\n"
                "    calls[0] += 1\n"
                "    if calls[0] == 1:\n"
                "        raise MemoryError('simulated heap exhaustion')\n"
                "    return _orig_eval(*a, **kw)\n"
                "fecas.eval_cas = _flaky_eval\n"
                "app.evaluate_input('factor(x^2 - 5*x + 6)')\n"
                "assert app.history[-1]['ok'], f'MemoryError retry failed: {app.history[-1]}'\n"
                "assert '2' in app.history[-1]['exact'] and '3' in app.history[-1]['exact']\n"
                "print('LOW_MEM_OVERLAY_OK')\n"
            )
            proc = subprocess.run(
                [sys.executable, "-B", "-c", script],
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(
                proc.returncode,
                0,
                f"Low-memory overlay verification FAILED (rc={proc.returncode}):\n"
                f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
            )
            self.assertIn("LOW_MEM_OVERLAY_OK", proc.stdout)

    def test_micropython_124kb_heap_simulation_all_workflows(self):
        """Simulate TI-84 Evo's ~124 KB MicroPython GC heap across all 10 Core workflows
        using the actual minified dist/evo/py/*.py files, enforcing Home idle <= 62 KB
        and peak <= 108 KB on every workflow."""
        manifest_path = os.path.join(DIST_EVO_DIR, "manifest.json")
        self.assertTrue(os.path.isfile(manifest_path), f"Missing {manifest_path}")
        with open(manifest_path, "r", encoding="utf-8") as fh:
            manifest = json.load(fh)

        for entry in manifest["core"]:
            cap = 10500 if entry["varname"] == "FLOWEVO" else 19000
            self.assertLessEqual(entry["size_py"], cap)

        sim_dir = os.path.join(REPO_ROOT, "sim")
        with tempfile.TemporaryDirectory(prefix="flowevo_heap124_") as tmpdir:
            for entry in manifest["core"]:
                src_p = os.path.join(DIST_EVO_DIR, entry["py_file"])
                with open(src_p, "rb") as fh:
                    raw_py = fh.read()
                with open(os.path.join(tmpdir, f"{entry['id']}.py"), "wb") as out:
                    out.write(raw_py)

            script = (
                "import builtins, gc, json, sys\n"
                f"sys.path.insert(0, {sim_dir!r})\n"
                f"sys.path.insert(0, {tmpdir!r})\n"
                f"m = json.load(open({manifest_path!r}, encoding='utf-8'))\n"
                "sizes = {e['id']: e['size_py'] for e in m['core'] + m['packs']}\n"
                "HEAP_TOTAL, BASE_USED = 126976, 16384\n"
                "peak, peak_info = [0], ['']\n"
                "def resident_now():\n"
                "    return BASE_USED + sum(int(0.95 * sizes[k]) for k in list(sys.modules) if k in sizes)\n"
                "def cur_mem_free():\n"
                "    return max(0, HEAP_TOTAL - resident_now())\n"
                "orig_import = builtins.__import__\n"
                "def tracked_import(name, globals=None, locals=None, fromlist=(), level=0):\n"
                "    top = name.split('.')[0]\n"
                "    if top in sizes and top not in sys.modules:\n"
                "        spike = resident_now() + int(2.2 * sizes[top])\n"
                "        if spike > peak[0]:\n"
                "            peak[0] = spike\n"
                "            peak_info[0] = f'import {top}({sizes[top]}B) on {sorted(k for k in sys.modules if k in sizes)}'\n"
                "    res = orig_import(name, globals, locals, fromlist, level)\n"
                "    r = resident_now()\n"
                "    if r > peak[0]:\n"
                "        peak[0] = r\n"
                "        peak_info[0] = f'resident {sorted(k for k in sys.modules if k in sizes)}'\n"
                "    return res\n"
                "gc.mem_free = cur_mem_free\n"
                "builtins.__import__ = tracked_import\n"
                "try:\n"
                "    def check_wf(label, fn):\n"
                "        peak[0], peak_info[0] = resident_now(), 'start'\n"
                "        fn()\n"
                "        end_r = resident_now()\n"
                "        assert peak[0] <= 108000, f'{label} exceeded 108KB: {peak[0]}B ({peak_info[0]})'\n"
                "        print(f'WF_OK {label}: peak={peak[0]}B end={end_r}B')\n"
                "        return end_r\n"
                "    import flowevo\n"
                "    app = flowevo.FlowEvoApp()\n"
                "    idle_r = check_wf('boot_home', lambda: app.render())\n"
                "    assert idle_r <= 62000, f'Home idle exceeded 62KB: {idle_r}B'\n"
                "    check_wf('f1_popover', lambda: (app.step_key('f1'), app.render(), app.step_key('clear'), app.render()))\n"
                "    check_wf('scalar', lambda: (app.evaluate_input('2+2'), app.render()))\n"
                "    assert app.history[-1]['ok'] and app.history[-1]['exact'].strip() == '4'\n"
                "    check_wf('factor', lambda: (app.evaluate_input('factor(x^2-5*x+6)'), app.render()))\n"
                "    assert app.history[-1]['ok'] and '2' in app.history[-1]['exact'] and '3' in app.history[-1]['exact']\n"
                "    check_wf('integrate_ibp', lambda: (app.evaluate_input('integrate(x*sin(x), x)'), app.render()))\n"
                "    assert app.history[-1]['ok'] and 'cos(x)' in app.history[-1]['exact']\n"
                "    check_wf('limit_sinc', lambda: (app.evaluate_input('limit(sin(x)/x, x, 0)'), app.render()))\n"
                "    assert app.history[-1]['ok'] and app.history[-1]['exact'].strip() == '1'\n"
                "    check_wf('integrate_rat', lambda: (app.evaluate_input('integrate(1/(x^2-1), x)'), app.render()))\n"
                "    assert app.history[-1]['ok'] and 'ln(' in app.history[-1]['exact']\n"
                "    def run_steps(s):\n"
                "        app.evaluate_input(s); app.step_key('enter'); app.render(); app.step_key('clear'); app.render()\n"
                "    check_wf('steps_integrate', lambda: run_steps('integrate(x*sin(x), x)'))\n"
                "    check_wf('steps_limit', lambda: run_steps('limit(sin(x)/x, x, 0)'))\n"
                "    def run_graph():\n"
                "        app.evaluate_input('graph(x^3-3*x)'); app.render(); app.step_key('right'); app.render(); app.step_key('clear'); app.render()\n"
                "    check_wf('graph_trace', run_graph)\n"
                "    def run_calc_app():\n"
                "        app._open_appc_screen('AppsFormScreen', app, 0, prefill_f='x+2'); app.render()\n"
                "        app.step_key('enter'); app.screen.eds[1].set_from_str('x^2'); app.render()\n"
                "        app.step_key('enter'); app.step_key('enter'); app.step_key('enter'); app.render()\n"
                "    check_wf('calc_apps_area', run_calc_app)\n"
                "    assert app.history[-1]['ok'] and ('9/2' in app.history[-1]['exact'] or '4.5' in app.history[-1]['exact']), app.history[-1]\n"
                "    print('HEAP_124KB_ALL_OK')\n"
                "finally:\n"
                "    builtins.__import__ = orig_import\n"
                "    if hasattr(gc, 'mem_free'):\n"
                "        del gc.mem_free\n"
            )
            proc = subprocess.run(
                [sys.executable, "-B", "-c", script],
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(
                proc.returncode,
                0,
                f"124KB heap simulation FAILED (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
            )
            self.assertIn("HEAP_124KB_ALL_OK", proc.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
