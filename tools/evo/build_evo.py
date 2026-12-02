"""Build & package all FlowEvo TI-Python modules (`evo/*.py`) for TI-84 Evo into `dist/evo/`.

Generates genuine TI-84 Evo binaries per `tools/evo/EVO_FORMAT_SPEC.md` (NO legacy TI-84 Plus CE
`**TI83F*` `.8xv` / `.b84` files!):
  - `dist/evo/8xpy2/<VARNAME>.8xpy2`   Genuine TI-84 Evo type-15 CBOR Python containers + 2B BE Evo checksum
  - `dist/evo/py/<VARNAME>.py`         Minified `.py` files (all `18 + len(name) + len(src) <= 65,535` B)
                                       ready for direct drag-and-drop into TI Connect Evo (`connectevo.ti.com`)
  - `dist/evo/FlowEvo-Core-py.zip`     ZIP of 8 core minified `.py` files for `connectevo.ti.com`
  - `dist/evo/FlowEvo-Full-py.zip`     ZIP of all 12 minified `.py` files for `connectevo.ti.com`
  - `dist/evo/FlowEvo-Core-8xpy2.zip`  ZIP of 8 core `.8xpy2` CBOR containers (for WebSerial / `evo_usb.py`)
  - `dist/evo/FlowEvo-Full-8xpy2.zip`  ZIP of all 12 `.8xpy2` CBOR containers
  - `dist/evo/manifest.json`           Exact sizes, payload sizes, checksums, transport & budget metadata
  - `dist/evo/embedded_bundle.js`      Classic non-module JS embedding `manifest.json` + all `.8xpy2` + `.py`
                                       files so `site_evo/index.html` works 100% offline over `file://`

Usage:
  python -B tools/evo/build_evo.py
"""

import argparse
import ast
import base64
import json
import os
import re
import shutil
import sys

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(_THIS_DIR))
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

import pack_8xv

RAM_BUDGET_BYTES = 524288       # ~512 KB TI-84 Evo user RAM
ARCHIVE_BUDGET_BYTES = 3145728  # ~3 MB TI-84 Evo Flash Archive
MAX_PAYLOAD_BYTES = pack_8xv.MAX_EVO_PY_PAYLOAD  # 65,535 B hard limit in TI Connect Evo ($234)
MAX_CORE_MIN_PY_BYTES = 19000   # Keep every core module <= 19 KB minified for 124 KB MicroPython heap
MAX_FLOWEVO_MIN_PY_BYTES = 10500
VERSION = "1.0.0"
TARGET = "TI-84 Evo"

MODNAME_RE = re.compile(r"^[a-z][a-z0-9]{0,7}$")

# Canonical ordering & descriptions for FlowEvo core modules (modularized for 124 KB MicroPython heap)
CORE_SPECS = [
    ("flowevo", "FLOWEVO", "Main FlowEvo app shell, staged memory manager, and screen router"),
    ("fectrl",  "FECTRL",  "Cold-path session/eval controller and Calculus Applications math evaluator"),
    ("fehome",  "FEHOME",  "Home console renderer, key handler, popover and What-next actions"),
    ("feui",    "FEUI",    "320x240 graphics (ti_draw + lazy ti_plotlib fallback), packed fonts & 9 lazy themes"),
    ("feplt",   "FEPLT",   "Lazy ti_plotlib graphics adapter (loaded only when ti_draw is absent)"),
    ("fe2d",    "FE2D",    "2D textbook math typesetter and renderer (lazy-loaded by feui)"),
    ("feedit",  "FEEDIT",  "Live 2D textbook math input editor and editable slot/node tree"),
    ("feedp",   "FEEDP",   "Packed command hints, 2D template builders & string-to-slot parser (lazy)"),
    ("fenum",   "FENUM",   "Pure-float RPN expression compiler & evaluator for Graph/Apps (no CAS)"),
    ("fecore",  "FECORE",  "Symbolic AST, exact rational math, and canonical constructors"),
    ("febase",  "FEBASE",  "Radicals, exact trig/log tables, complex/numeric AST evaluation"),
    ("feparse", "FEPARSE", "Expression lexer and recursive-descent AST parser"),
    ("fefmt",   "FEFMT",   "Symbolic-to-string, approximate decimal, and 2D spec formatters"),
    ("fecas",   "FECAS",   "3-stage CAS router (parse -> solve -> format) with automatic eviction"),
    ("fesimp",  "FESIMP",  "Polynomial ring helpers, expand, simplify, fractions & rational linear solver"),
    ("fefac",   "FEFAC",   "Univariate/multivariate factoring, poly division, complete square & partfrac"),
    ("fealg",   "FEALG",   "Algebra CAS solver: equations, systems, inequalities, and matrices"),
    ("fediff",  "FEDIFF",  "Standalone symbolic differentiation engine (used by fecas/fecalc/felim)"),
    ("fecalc",  "FECALC",  "Calculus CAS integration engine: indefinite and definite integrals"),
    ("felim",   "FELIM",   "Calculus limits, finite/infinite sums, Taylor series, and Riemann sums"),
    ("festep",  "FESTEP",  "Step-by-step solver router, shared helpers, and staged 2D formatter"),
    ("festfac", "FESTFAC", "Factoring and polynomial division step-by-step solver"),
    ("festalg", "FESTALG", "Equations, quadratic, linear systems, and inequality step solver"),
    ("festcal", "FESTCAL", "Derivative and integral step-by-step solver"),
    ("festlim", "FESTLIM", "Limit, sum, and Taylor expansion step-by-step solver"),
    ("fegrph",  "FEGRPH",  "Core interactive 320x240 graph screen (uses fenum, decoupled from CAS)"),
    ("fegrx",   "FEGRX",   "Extended graph modes, key points, area/minmax, and overlays"),
    ("fegrut",  "FEGRUT",  "Graph menus, prompts, value table, and mode parsing"),
    ("fepop",   "FEPOP",   "F1-F5/math PopoverMenu, popup widget & pack availability checks"),
    ("feapps",  "FEAPPS",  "Lightweight overlays: History, Catalog, Themes, and Mode screens"),
    ("feappc",  "FEAPPC",  "Steps viewer, Calculus Applications forms, and Analyze screen"),
    ("feappp",  "FEAPPP",  "Statistics and Probability screens (lazy-loaded on demand)"),
]

# Canonical ordering & metadata for FlowEvo 3.0 modular optional packs
PACK_SPECS = [
    ("series",  "Series and sequences",              "fepksr", "FEPKSR",
     "Convergence tests, interval of convergence, Taylor sigma forms, and sequences"),
    ("vectors", "Vectors, lines and curves",         "fepkvc", "FEPKVC",
     "Dot/cross products, projections, 3D lines/planes, space curves, arc length, and gradients"),
    ("diffeq",  "Differential equations",            "fepkde", "FEPKDE",
     "Separable, 1st-order linear, 2nd-order constant-coefficient ODEs, IVPs, and slope fields"),
    ("stats",   "Statistics, probability & analyze", "fepkst", "FEPKST",
     "analyze(f) curve study, 5-number summary, regressions, and Normal/t/Chi2/Binomial/Poisson"),
]


def write_embedded_bundle_js(dist_dir, manifest, file_bytes_map):
    """Write classic non-module `embedded_bundle.js` for 100% offline `file://` support.

    Exposes `window.FLOWEVO_BUNDLE_DATA = { manifest: <obj>, files: { "<relpath>": "<base64>", ... } }`
    (and `module.exports` for Node verification) without any ESM `import`/`export` syntax.
    """
    b64_files = {}
    for rel_path in sorted(file_bytes_map.keys()):
        raw = file_bytes_map[rel_path]
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        b64_files[rel_path] = base64.b64encode(bytes(raw)).decode("ascii")

    payload = {
        "manifest": manifest,
        "files": b64_files,
    }
    js_json = json.dumps(payload, separators=(",", ":"), ensure_ascii=True)
    js_src = (
        "// Auto-generated by tools/evo/build_evo.py — offline bundle for file:// & local installer.\n"
        "(function (root) {\n"
        "  var data = " + js_json + ";\n"
        "  if (typeof window !== 'undefined') window.FLOWEVO_BUNDLE_DATA = data;\n"
        "  if (root && typeof root === 'object') root.FLOWEVO_BUNDLE_DATA = data;\n"
        "  if (typeof module !== 'undefined' && module.exports) module.exports = data;\n"
        "})(typeof globalThis !== 'undefined' ? globalThis : this);\n"
    )
    out_path = os.path.join(dist_dir, "embedded_bundle.js")
    with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(js_src)
    return out_path


def _clean_legacy_artifacts(dist_dir):
    """Remove obsolete legacy TI-84 Plus CE `.8xv` / `.b84` outputs so only genuine Evo files exist."""
    legacy_8xv_dir = os.path.join(dist_dir, "8xv")
    if os.path.isdir(legacy_8xv_dir):
        shutil.rmtree(legacy_8xv_dir)
    for fname in ("FlowEvo-Core.b84", "FlowEvo-Full.b84"):
        fpath = os.path.join(dist_dir, fname)
        if os.path.isfile(fpath):
            os.remove(fpath)


def build_evo(evo_dir=None, dist_dir=None, quiet=False):
    """Scan `evo/*.py`, minify, build `.8xpy2` + minified `.py` + `.zip` + `manifest.json` + `embedded_bundle.js`."""
    evo_dir = os.path.abspath(evo_dir or os.path.join(_REPO_ROOT, "evo"))
    dist_dir = os.path.abspath(dist_dir or os.path.join(_REPO_ROOT, "dist", "evo"))
    out_8xpy2_dir = os.path.join(dist_dir, "8xpy2")
    out_py_dir = os.path.join(dist_dir, "py")

    if not os.path.isdir(evo_dir):
        raise FileNotFoundError("Source directory does not exist: %s" % evo_dir)

    py_files = sorted(f for f in os.listdir(evo_dir) if f.endswith(".py") and not f.startswith("__"))
    if not py_files:
        raise FileNotFoundError("No .py modules found in %s" % evo_dir)

    # Validate every filename is <= 8 lowercase alphanumeric chars (TI-84 Evo Python program name rule)
    stems = {}
    for fname in py_files:
        stem = fname[:-3]
        if not MODNAME_RE.match(stem):
            raise ValueError(
                "Invalid calculator module filename %r: stem must match ^[a-z][a-z0-9]{0,7}$ "
                "(<=8 lowercase alphanumeric chars, no underscores)" % fname
            )
        stems[stem] = os.path.join(evo_dir, fname)

    os.makedirs(dist_dir, exist_ok=True)
    _clean_legacy_artifacts(dist_dir)
    os.makedirs(out_8xpy2_dir, exist_ok=True)
    os.makedirs(out_py_dir, exist_ok=True)

    # Clean stale outputs in 8xpy2/ and py/ (important on case-insensitive Windows SMB shares)
    for d in (out_8xpy2_dir, out_py_dir):
        for old in os.listdir(d):
            old_p = os.path.join(d, old)
            if os.path.isfile(old_p):
                os.remove(old_p)

    # Pre-read all sources & collect cross-module attribute/import references via AST so strictly
    # file-private `_` helpers can be safely minified without colliding with cross-file access.
    raw_sources = {}
    all_attrs = set()
    from_imports = {stem: set() for stem in stems}
    for stem, src_path in stems.items():
        with open(src_path, "r", encoding="utf-8") as fh:
            raw_src = fh.read()
        tree = ast.parse(raw_src, filename=src_path)
        norm_raw = raw_src.replace("\r\n", "\n").replace("\r", "\n")
        raw_sources[stem] = norm_raw
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute):
                all_attrs.add(node.attr)
            elif isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.isidentifier():
                all_attrs.add(node.value)
            elif isinstance(node, ast.ImportFrom) and node.module in from_imports:
                for al in node.names:
                    from_imports[node.module].add(al.name)
    # Also scan sim/ and tests/evo/ for attribute/from-import references so test hooks stay intact
    for extra_dir in (os.path.join(_REPO_ROOT, "sim"), os.path.join(_REPO_ROOT, "tests", "evo")):
        if os.path.isdir(extra_dir):
            for fn in os.listdir(extra_dir):
                if fn.endswith(".py"):
                    try:
                        with open(os.path.join(extra_dir, fn), "r", encoding="utf-8") as fh:
                            et = ast.parse(fh.read())
                        for node in ast.walk(et):
                            if isinstance(node, ast.Attribute):
                                all_attrs.add(node.attr)
                            elif isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.isidentifier():
                                all_attrs.add(node.value)
                            elif isinstance(node, ast.ImportFrom) and node.module in from_imports:
                                for al in node.names:
                                    from_imports[node.module].add(al.name)
                    except Exception:
                        pass

    core_entries = []
    pack_entries = []
    core_py_map = {}
    full_py_map = {}
    core_8xpy2_map = {}
    full_8xpy2_map = {}
    embedded_map = {}

    def process_module(stem, varname, desc, pack_meta=None):
        norm_raw = raw_sources[stem]
        size_raw_py = len(norm_raw.encode("utf-8"))

        # Minify with cross-file-verified private helper shortening so EVERY .py fits
        # under TI Connect Evo's hard 65,535 B payload limit (18 + len(name) + len(src) <= 65535).
        external_names = all_attrs | from_imports.get(stem, set())
        min_src = pack_8xv.minify_python(norm_raw, external_names=external_names)
        min_bytes = min_src.encode("utf-8")
        size_py = len(min_bytes)

        # Build & strictly verify genuine TI-84 Evo type-15 CBOR `.8xpy2` container
        raw_8xpy2 = pack_8xv.build_evo_python_file(varname, min_bytes)
        vinfo = pack_8xv.verify_evo_file(raw_8xpy2, check_ast=True, strict=True)
        assert vinfo["varname"] == varname
        assert vinfo["type"] == pack_8xv.EVO_TYPE_PYTHON
        assert vinfo["size_payload"] <= MAX_PAYLOAD_BYTES

        # Write minified `.py` for direct upload to TI Connect Evo (`connectevo.ti.com`)
        py_fname = "%s.py" % varname
        py_rel = "py/%s" % py_fname
        py_out_path = os.path.join(out_py_dir, py_fname)
        with open(py_out_path, "wb") as fh:
            fh.write(min_bytes)

        # Write genuine `.8xpy2` CBOR container (for WebSerial Kermit / `evo_usb.py` / WebTILP)
        ev_fname = "%s.8xpy2" % varname
        ev_rel = "8xpy2/%s" % ev_fname
        ev_out_path = os.path.join(out_8xpy2_dir, ev_fname)
        with open(ev_out_path, "wb") as fh:
            fh.write(raw_8xpy2)

        full_py_map[py_fname] = min_bytes
        full_8xpy2_map[ev_fname] = raw_8xpy2
        embedded_map[ev_rel] = raw_8xpy2
        embedded_map[py_rel] = min_bytes

        if pack_meta is None:
            core_py_map[py_fname] = min_bytes
            core_8xpy2_map[ev_fname] = raw_8xpy2
            entry = {
                "id": stem,
                "varname": varname,
                "file": ev_rel,
                "py_file": py_rel,
                "size_8xpy2": len(raw_8xpy2),
                "size_payload": vinfo["size_payload"],
                "size_py": size_py,
                "size_raw_py": size_raw_py,
                "checksum": vinfo["checksum_hex"],
                "desc": desc,
            }
            core_entries.append(entry)
        else:
            pack_id, pack_name = pack_meta
            entry = {
                "id": pack_id,
                "name": pack_name,
                "varname": varname,
                "file": ev_rel,
                "py_file": py_rel,
                "size_8xpy2": len(raw_8xpy2),
                "size_payload": vinfo["size_payload"],
                "size_py": size_py,
                "size_raw_py": size_raw_py,
                "checksum": vinfo["checksum_hex"],
                "desc": desc,
            }
            pack_entries.append(entry)
        return entry

    # 1. Process canonical core modules in order
    handled = set()
    for stem, varname, desc in CORE_SPECS:
        if stem in stems:
            process_module(stem, varname, desc, pack_meta=None)
            handled.add(stem)

    # 2. Process canonical optional packs in order
    for pack_id, pack_name, stem, varname, desc in PACK_SPECS:
        if stem in stems:
            process_module(stem, varname, desc, pack_meta=(pack_id, pack_name))
            handled.add(stem)

    # 3. Any extra valid modules in evo/ are included as core modules
    for stem in sorted(stems.keys()):
        if stem not in handled:
            process_module(stem, stem.upper(), "FlowEvo module %s" % stem, pack_meta=None)
            handled.add(stem)

    # 4. Build & verify ZIP distribution bundles (minified .py for connectevo.ti.com + .8xpy2)
    core_py_zip = pack_8xv.build_zip_bundle(
        core_py_map, comment="FlowEvo Core (.py) for TI Connect Evo (https://connectevo.ti.com)"
    )
    full_py_zip = pack_8xv.build_zip_bundle(
        full_py_map, comment="FlowEvo Full (.py) for TI Connect Evo (https://connectevo.ti.com)"
    )
    core_8xpy2_zip = pack_8xv.build_zip_bundle(
        core_8xpy2_map, comment="FlowEvo Core (.8xpy2 CBOR) for TI-84 Evo"
    )
    full_8xpy2_zip = pack_8xv.build_zip_bundle(
        full_8xpy2_map, comment="FlowEvo Full (.8xpy2 CBOR) for TI-84 Evo"
    )

    bundle_files = [
        ("FlowEvo-Core-py.zip", core_py_zip, "py"),
        ("FlowEvo-Full-py.zip", full_py_zip, "py"),
        ("FlowEvo-Core-8xpy2.zip", core_8xpy2_zip, "8xpy2"),
        ("FlowEvo-Full-8xpy2.zip", full_8xpy2_zip, "8xpy2"),
    ]
    for bname, bbytes, bkind in bundle_files:
        bpath = os.path.join(dist_dir, bname)
        with open(bpath, "wb") as fh:
            fh.write(bbytes)
        vres = pack_8xv.verify_zip_bundle(bbytes, kind=bkind, check_ast=True)
        if not vres["ok"]:
            raise RuntimeError("%s verification failed: %s" % (bname, vres["errors"]))

    # 5. Compute budgets & write manifest.json + embedded_bundle.js
    core_8xpy2_total = sum(e["size_8xpy2"] for e in core_entries)
    core_payload_total = sum(e["size_payload"] for e in core_entries)
    core_py_total = sum(e["size_py"] for e in core_entries)
    core_raw_py_total = sum(e["size_raw_py"] for e in core_entries)

    packs_8xpy2_total = sum(e["size_8xpy2"] for e in pack_entries)
    packs_payload_total = sum(e["size_payload"] for e in pack_entries)
    packs_py_total = sum(e["size_py"] for e in pack_entries)
    packs_raw_py_total = sum(e["size_raw_py"] for e in pack_entries)

    full_8xpy2_total = core_8xpy2_total + packs_8xpy2_total
    full_payload_total = core_payload_total + packs_payload_total
    full_py_total = core_py_total + packs_py_total
    full_raw_py_total = core_raw_py_total + packs_raw_py_total

    manifest = {
        "version": VERSION,
        "target": TARGET,
        "format": "8xpy2+py",
        "evo_type": pack_8xv.EVO_TYPE_PYTHON,
        "max_payload_bytes": MAX_PAYLOAD_BYTES,
        "ram_budget_bytes": RAM_BUDGET_BYTES,
        "archive_budget_bytes": ARCHIVE_BUDGET_BYTES,
        "transport": {
            "protocol": "webserial-kermit",
            "usb_vendor_id": "0x0451",
            "usb_product_id": "0xE018",
            "baud_rate": 115200,
            "connect_evo_url": "https://connectevo.ti.com/",
        },
        "bundles": {
            "core_py_zip": {"file": "FlowEvo-Core-py.zip", "size": len(core_py_zip), "count": len(core_py_map)},
            "full_py_zip": {"file": "FlowEvo-Full-py.zip", "size": len(full_py_zip), "count": len(full_py_map)},
            "core_8xpy2_zip": {"file": "FlowEvo-Core-8xpy2.zip", "size": len(core_8xpy2_zip), "count": len(core_8xpy2_map)},
            "full_8xpy2_zip": {"file": "FlowEvo-Full-8xpy2.zip", "size": len(full_8xpy2_zip), "count": len(full_8xpy2_map)},
        },
        "totals": {
            "core_8xpy2_bytes": core_8xpy2_total,
            "core_payload_bytes": core_payload_total,
            "core_py_bytes": core_py_total,
            "core_raw_py_bytes": core_raw_py_total,
            "packs_8xpy2_bytes": packs_8xpy2_total,
            "packs_payload_bytes": packs_payload_total,
            "packs_py_bytes": packs_py_total,
            "packs_raw_py_bytes": packs_raw_py_total,
            "full_8xpy2_bytes": full_8xpy2_total,
            "full_payload_bytes": full_payload_total,
            "full_py_bytes": full_py_total,
            "full_raw_py_bytes": full_raw_py_total,
        },
        "core": core_entries,
        "packs": pack_entries,
    }

    manifest_path = os.path.join(dist_dir, "manifest.json")
    manifest_text = json.dumps(manifest, indent=2) + "\n"
    with open(manifest_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(manifest_text)

    embedded_map["manifest.json"] = manifest_text.encode("utf-8")
    embedded_path = write_embedded_bundle_js(dist_dir, manifest, embedded_map)

    if full_8xpy2_total > ARCHIVE_BUDGET_BYTES:
        raise RuntimeError(
            "Full build exceeds TI-84 Evo 3 MB Archive budget: %d > %d"
            % (full_8xpy2_total, ARCHIVE_BUDGET_BYTES)
        )
    if core_8xpy2_total > RAM_BUDGET_BYTES:
        raise RuntimeError(
            "Core build exceeds TI-84 Evo 512 KB RAM budget: %d > %d"
            % (core_8xpy2_total, RAM_BUDGET_BYTES)
        )
    for e in core_entries:
        cap = MAX_FLOWEVO_MIN_PY_BYTES if e["varname"] == "FLOWEVO" else MAX_CORE_MIN_PY_BYTES
        if e["size_py"] > cap:
            raise RuntimeError(
                "Core module %s (%d B) exceeds %d B MicroPython compile-heap budget"
                % (e["varname"], e["size_py"], cap)
            )

    if not quiet:
        print("=== FlowEvo TI-84 Evo Build Report (.8xpy2 CBOR + Minified .py) ===")
        print("%-10s %-9s %9s %9s %9s %9s  %6s  %s" % (
            "Module", "EvoName", "Raw .py", "Min .py", "Payload", ".8xpy2", "CkSum", "Role"
        ))
        print("-" * 88)
        for e in core_entries:
            print("%-10s %-9s %8dB %8dB %8dB %8dB  0x%s  core" % (
                e["id"], e["varname"], e["size_raw_py"], e["size_py"],
                e["size_payload"], e["size_8xpy2"], e["checksum"]
            ))
        for e in pack_entries:
            print("%-10s %-9s %8dB %8dB %8dB %8dB  0x%s  pack (%s)" % (
                e["id"], e["varname"], e["size_raw_py"], e["size_py"],
                e["size_payload"], e["size_8xpy2"], e["checksum"], e["name"]
            ))
        print("-" * 88)
        print("Core total : %7d B .8xpy2 (%5.1f%% of 512KB RAM, %4.2f%% of 3MB Archive) | Core-py.zip: %d B | Core-8xpy2.zip: %d B" % (
            core_8xpy2_total, 100.0 * core_8xpy2_total / RAM_BUDGET_BYTES,
            100.0 * core_8xpy2_total / ARCHIVE_BUDGET_BYTES, len(core_py_zip), len(core_8xpy2_zip)
        ))
        print("Full total : %7d B .8xpy2 (%5.1f%% of 512KB RAM, %4.2f%% of 3MB Archive) | Full-py.zip: %d B | Full-8xpy2.zip: %d B" % (
            full_8xpy2_total, 100.0 * full_8xpy2_total / RAM_BUDGET_BYTES,
            100.0 * full_8xpy2_total / ARCHIVE_BUDGET_BYTES, len(full_py_zip), len(full_8xpy2_zip)
        ))
        print("Manifest   : %s" % manifest_path)
        print("Embedded   : %s (%d B)" % (embedded_path, os.path.getsize(embedded_path)))

    return manifest


def main():
    parser = argparse.ArgumentParser(description="Build FlowEvo TI-84 Evo .8xpy2 CBOR files, minified .py files, and ZIP bundles")
    parser.add_argument("--evo-dir", default=None, help="Source directory containing evo/*.py")
    parser.add_argument("--dist-dir", default=None, help="Output directory (default: dist/evo)")
    parser.add_argument("--quiet", action="store_true", help="Suppress summary table")
    args = parser.parse_args()
    build_evo(evo_dir=args.evo_dir, dist_dir=args.dist_dir, quiet=args.quiet)


if __name__ == "__main__":
    main()
