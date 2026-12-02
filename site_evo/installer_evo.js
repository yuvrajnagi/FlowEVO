// installer_evo.js — FlowEvo WebSerial installer, modular pack picker, live RAM/Archive
// budget meter, and offline pure-JS ZIP bundler for TI Connect Evo (https://connectevo.ti.com/).
//
// Classic UMD/IIFE script (ZERO ESM import/export) so EVERY button works 100% offline over
// file:// (using window.FLOWEVO_BUNDLE_DATA from files/embedded_bundle.js) AND over
// http://127.0.0.1:8765/ (via serve_site.bat / tools/evo/serve_site.py).
//
// Exposes window.FlowEvoInstaller (browser) and module.exports (Node.js).
// Free software under the GNU GPL, version 3 or later.

(function (root, factory) {
  var usb = (root && root.FlowEvoUsb) || (typeof require === 'function' ? require('./dusb_evo.js') : null);
  var api = factory(root, usb);
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.FlowEvoInstaller = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : this), function (root, usb) {
  'use strict';

  var EvoCalculator = usb ? usb.EvoCalculator : null;
  var TI_VENDOR_ID = usb ? usb.TI_VENDOR_ID : 0x0451;
  var isWebSerialSupported = usb ? usb.isWebSerialSupported : function () { return false; };
  var getSerialStatus = usb
    ? usb.getSerialStatus
    : function () { return { supported: false, reason: 'browser', message: 'WebSerial transport unavailable.' }; };

  // Embedded fallback manifest (superseded by window.FLOWEVO_BUNDLE_DATA.manifest or files/manifest.json)
  var DEFAULT_MANIFEST = {
    "version": "1.0.0",
    "target": "TI-84 Evo",
    "format": "8xpy2+py",
    "evo_type": 15,
    "max_payload_bytes": 65535,
    "ram_budget_bytes": 524288,
    "archive_budget_bytes": 3145728,
    "transport": {
      "protocol": "webserial-kermit",
      "usb_vendor_id": "0x0451",
      "usb_product_id": "0xE018",
      "baud_rate": 115200,
      "connect_evo_url": "https://connectevo.ti.com/"
    },
    "bundles": {
      "core_py_zip": {
        "file": "FlowEvo-Core-py.zip",
        "size": 138282,
        "count": 32
      },
      "full_py_zip": {
        "file": "FlowEvo-Full-py.zip",
        "size": 178044,
        "count": 36
      },
      "core_8xpy2_zip": {
        "file": "FlowEvo-Core-8xpy2.zip",
        "size": 141974,
        "count": 32
      },
      "full_8xpy2_zip": {
        "file": "FlowEvo-Full-8xpy2.zip",
        "size": 182240,
        "count": 36
      }
    },
    "totals": {
      "core_8xpy2_bytes": 396144,
      "core_payload_bytes": 393824,
      "core_py_bytes": 393064,
      "core_raw_py_bytes": 596416,
      "packs_8xpy2_bytes": 128049,
      "packs_payload_bytes": 127757,
      "packs_py_bytes": 127661,
      "packs_raw_py_bytes": 226289,
      "full_8xpy2_bytes": 524193,
      "full_payload_bytes": 521581,
      "full_py_bytes": 520725,
      "full_raw_py_bytes": 822705
    },
    "core": [
      {
        "id": "flowevo",
        "varname": "FLOWEVO",
        "file": "8xpy2/FLOWEVO.8xpy2",
        "py_file": "py/FLOWEVO.py",
        "size_8xpy2": 10491,
        "size_payload": 10416,
        "size_py": 10391,
        "size_raw_py": 16904,
        "checksum": "8786",
        "desc": "Main FlowEvo app shell, staged memory manager, and screen router"
      },
      {
        "id": "fectrl",
        "varname": "FECTRL",
        "file": "8xpy2/FECTRL.8xpy2",
        "py_file": "py/FECTRL.py",
        "size_8xpy2": 14187,
        "size_payload": 14114,
        "size_py": 14090,
        "size_raw_py": 20953,
        "checksum": "0e98",
        "desc": "Cold-path session/eval controller and Calculus Applications math evaluator"
      },
      {
        "id": "fehome",
        "varname": "FEHOME",
        "file": "8xpy2/FEHOME.8xpy2",
        "py_file": "py/FEHOME.py",
        "size_8xpy2": 11277,
        "size_payload": 11204,
        "size_py": 11180,
        "size_raw_py": 16909,
        "checksum": "c766",
        "desc": "Home console renderer, key handler, popover and What-next actions"
      },
      {
        "id": "feui",
        "varname": "FEUI",
        "file": "8xpy2/FEUI.8xpy2",
        "py_file": "py/FEUI.py",
        "size_8xpy2": 18888,
        "size_payload": 18819,
        "size_py": 18797,
        "size_raw_py": 28796,
        "checksum": "b72c",
        "desc": "320x240 graphics (ti_draw + lazy ti_plotlib fallback), packed fonts & 9 lazy themes"
      },
      {
        "id": "feplt",
        "varname": "FEPLT",
        "file": "8xpy2/FEPLT.8xpy2",
        "py_file": "py/FEPLT.py",
        "size_8xpy2": 2148,
        "size_payload": 2077,
        "size_py": 2054,
        "size_raw_py": 3668,
        "checksum": "a490",
        "desc": "Lazy ti_plotlib graphics adapter (loaded only when ti_draw is absent)"
      },
      {
        "id": "fe2d",
        "varname": "FE2D",
        "file": "8xpy2/FE2D.8xpy2",
        "py_file": "py/FE2D.py",
        "size_8xpy2": 15144,
        "size_payload": 15075,
        "size_py": 15053,
        "size_raw_py": 28447,
        "checksum": "f974",
        "desc": "2D textbook math typesetter and renderer (lazy-loaded by feui)"
      },
      {
        "id": "feedit",
        "varname": "FEEDIT",
        "file": "8xpy2/FEEDIT.8xpy2",
        "py_file": "py/FEEDIT.py",
        "size_8xpy2": 17914,
        "size_payload": 17841,
        "size_py": 17817,
        "size_raw_py": 33607,
        "checksum": "a312",
        "desc": "Live 2D textbook math input editor and editable slot/node tree"
      },
      {
        "id": "feedp",
        "varname": "FEEDP",
        "file": "8xpy2/FEEDP.8xpy2",
        "py_file": "py/FEEDP.py",
        "size_8xpy2": 8776,
        "size_payload": 8705,
        "size_py": 8682,
        "size_raw_py": 13076,
        "checksum": "e47c",
        "desc": "Packed command hints, 2D template builders & string-to-slot parser (lazy)"
      },
      {
        "id": "fenum",
        "varname": "FENUM",
        "file": "8xpy2/FENUM.8xpy2",
        "py_file": "py/FENUM.py",
        "size_8xpy2": 5072,
        "size_payload": 5001,
        "size_py": 4978,
        "size_raw_py": 9295,
        "checksum": "bb06",
        "desc": "Pure-float RPN expression compiler & evaluator for Graph/Apps (no CAS)"
      },
      {
        "id": "fecore",
        "varname": "FECORE",
        "file": "8xpy2/FECORE.8xpy2",
        "py_file": "py/FECORE.py",
        "size_8xpy2": 19003,
        "size_payload": 18930,
        "size_py": 18906,
        "size_raw_py": 25698,
        "checksum": "a463",
        "desc": "Symbolic AST, exact rational math, and canonical constructors"
      },
      {
        "id": "febase",
        "varname": "FEBASE",
        "file": "8xpy2/FEBASE.8xpy2",
        "py_file": "py/FEBASE.py",
        "size_8xpy2": 12094,
        "size_payload": 12021,
        "size_py": 11997,
        "size_raw_py": 17126,
        "checksum": "9b48",
        "desc": "Radicals, exact trig/log tables, complex/numeric AST evaluation"
      },
      {
        "id": "feparse",
        "varname": "FEPARSE",
        "file": "8xpy2/FEPARSE.8xpy2",
        "py_file": "py/FEPARSE.py",
        "size_8xpy2": 13240,
        "size_payload": 13165,
        "size_py": 13140,
        "size_raw_py": 18902,
        "checksum": "98b0",
        "desc": "Expression lexer and recursive-descent AST parser"
      },
      {
        "id": "fefmt",
        "varname": "FEFMT",
        "file": "8xpy2/FEFMT.8xpy2",
        "py_file": "py/FEFMT.py",
        "size_8xpy2": 9529,
        "size_payload": 9458,
        "size_py": 9435,
        "size_raw_py": 13978,
        "checksum": "a29c",
        "desc": "Symbolic-to-string, approximate decimal, and 2D spec formatters"
      },
      {
        "id": "fecas",
        "varname": "FECAS",
        "file": "8xpy2/FECAS.8xpy2",
        "py_file": "py/FECAS.py",
        "size_8xpy2": 15118,
        "size_payload": 15047,
        "size_py": 15024,
        "size_raw_py": 21736,
        "checksum": "f1e0",
        "desc": "3-stage CAS router (parse -> solve -> format) with automatic eviction"
      },
      {
        "id": "fesimp",
        "varname": "FESIMP",
        "file": "8xpy2/FESIMP.8xpy2",
        "py_file": "py/FESIMP.py",
        "size_8xpy2": 11835,
        "size_payload": 11762,
        "size_py": 11738,
        "size_raw_py": 16458,
        "checksum": "a811",
        "desc": "Polynomial ring helpers, expand, simplify, fractions & rational linear solver"
      },
      {
        "id": "fefac",
        "varname": "FEFAC",
        "file": "8xpy2/FEFAC.8xpy2",
        "py_file": "py/FEFAC.py",
        "size_8xpy2": 8675,
        "size_payload": 8604,
        "size_py": 8581,
        "size_raw_py": 12897,
        "checksum": "b585",
        "desc": "Univariate/multivariate factoring, poly division, complete square & partfrac"
      },
      {
        "id": "fealg",
        "varname": "FEALG",
        "file": "8xpy2/FEALG.8xpy2",
        "py_file": "py/FEALG.py",
        "size_8xpy2": 11694,
        "size_payload": 11623,
        "size_py": 11600,
        "size_raw_py": 15866,
        "checksum": "e485",
        "desc": "Algebra CAS solver: equations, systems, inequalities, and matrices"
      },
      {
        "id": "fediff",
        "varname": "FEDIFF",
        "file": "8xpy2/FEDIFF.8xpy2",
        "py_file": "py/FEDIFF.py",
        "size_8xpy2": 2063,
        "size_payload": 1990,
        "size_py": 1966,
        "size_raw_py": 2763,
        "checksum": "d574",
        "desc": "Standalone symbolic differentiation engine (used by fecas/fecalc/felim)"
      },
      {
        "id": "fecalc",
        "varname": "FECALC",
        "file": "8xpy2/FECALC.8xpy2",
        "py_file": "py/FECALC.py",
        "size_8xpy2": 13085,
        "size_payload": 13012,
        "size_py": 12988,
        "size_raw_py": 18161,
        "checksum": "8641",
        "desc": "Calculus CAS integration engine: indefinite and definite integrals"
      },
      {
        "id": "felim",
        "varname": "FELIM",
        "file": "8xpy2/FELIM.8xpy2",
        "py_file": "py/FELIM.py",
        "size_8xpy2": 11763,
        "size_payload": 11692,
        "size_py": 11669,
        "size_raw_py": 16367,
        "checksum": "e1e1",
        "desc": "Calculus limits, finite/infinite sums, Taylor series, and Riemann sums"
      },
      {
        "id": "festep",
        "varname": "FESTEP",
        "file": "8xpy2/FESTEP.8xpy2",
        "py_file": "py/FESTEP.py",
        "size_8xpy2": 16222,
        "size_payload": 16149,
        "size_py": 16125,
        "size_raw_py": 25004,
        "checksum": "82bd",
        "desc": "Step-by-step solver router, shared helpers, and staged 2D formatter"
      },
      {
        "id": "festfac",
        "varname": "FESTFAC",
        "file": "8xpy2/FESTFAC.8xpy2",
        "py_file": "py/FESTFAC.py",
        "size_8xpy2": 9687,
        "size_payload": 9612,
        "size_py": 9587,
        "size_raw_py": 14697,
        "checksum": "9576",
        "desc": "Factoring and polynomial division step-by-step solver"
      },
      {
        "id": "festalg",
        "varname": "FESTALG",
        "file": "8xpy2/FESTALG.8xpy2",
        "py_file": "py/FESTALG.py",
        "size_8xpy2": 15980,
        "size_payload": 15905,
        "size_py": 15880,
        "size_raw_py": 23542,
        "checksum": "aff1",
        "desc": "Equations, quadratic, linear systems, and inequality step solver"
      },
      {
        "id": "festcal",
        "varname": "FESTCAL",
        "file": "8xpy2/FESTCAL.8xpy2",
        "py_file": "py/FESTCAL.py",
        "size_8xpy2": 15043,
        "size_payload": 14968,
        "size_py": 14943,
        "size_raw_py": 21905,
        "checksum": "aac7",
        "desc": "Derivative and integral step-by-step solver"
      },
      {
        "id": "festlim",
        "varname": "FESTLIM",
        "file": "8xpy2/FESTLIM.8xpy2",
        "py_file": "py/FESTLIM.py",
        "size_8xpy2": 8071,
        "size_payload": 7996,
        "size_py": 7971,
        "size_raw_py": 11092,
        "checksum": "98a9",
        "desc": "Limit, sum, and Taylor expansion step-by-step solver"
      },
      {
        "id": "fegrph",
        "varname": "FEGRPH",
        "file": "8xpy2/FEGRPH.8xpy2",
        "py_file": "py/FEGRPH.py",
        "size_8xpy2": 18620,
        "size_payload": 18547,
        "size_py": 18523,
        "size_raw_py": 28440,
        "checksum": "11d2",
        "desc": "Core interactive 320x240 graph screen (uses fenum, decoupled from CAS)"
      },
      {
        "id": "fegrx",
        "varname": "FEGRX",
        "file": "8xpy2/FEGRX.8xpy2",
        "py_file": "py/FEGRX.py",
        "size_8xpy2": 11176,
        "size_payload": 11105,
        "size_py": 11082,
        "size_raw_py": 17146,
        "checksum": "f997",
        "desc": "Extended graph modes, key points, area/minmax, and overlays"
      },
      {
        "id": "fegrut",
        "varname": "FEGRUT",
        "file": "8xpy2/FEGRUT.8xpy2",
        "py_file": "py/FEGRUT.py",
        "size_8xpy2": 15137,
        "size_payload": 15064,
        "size_py": 15040,
        "size_raw_py": 20896,
        "checksum": "8445",
        "desc": "Graph menus, prompts, value table, and mode parsing"
      },
      {
        "id": "fepop",
        "varname": "FEPOP",
        "file": "8xpy2/FEPOP.8xpy2",
        "py_file": "py/FEPOP.py",
        "size_8xpy2": 9727,
        "size_payload": 9656,
        "size_py": 9633,
        "size_raw_py": 15390,
        "checksum": "8fc4",
        "desc": "F1-F5/math PopoverMenu, popup widget & pack availability checks"
      },
      {
        "id": "feapps",
        "varname": "FEAPPS",
        "file": "8xpy2/FEAPPS.8xpy2",
        "py_file": "py/FEAPPS.py",
        "size_8xpy2": 15360,
        "size_payload": 15287,
        "size_py": 15263,
        "size_raw_py": 21849,
        "checksum": "9d05",
        "desc": "Lightweight overlays: History, Catalog, Themes, and Mode screens"
      },
      {
        "id": "feappc",
        "varname": "FEAPPC",
        "file": "8xpy2/FEAPPC.8xpy2",
        "py_file": "py/FEAPPC.py",
        "size_8xpy2": 12472,
        "size_payload": 12399,
        "size_py": 12375,
        "size_raw_py": 19023,
        "checksum": "03fa",
        "desc": "Steps viewer, Calculus Applications forms, and Analyze screen"
      },
      {
        "id": "feappp",
        "varname": "FEAPPP",
        "file": "8xpy2/FEAPPP.8xpy2",
        "py_file": "py/FEAPPP.py",
        "size_8xpy2": 16653,
        "size_payload": 16580,
        "size_py": 16556,
        "size_raw_py": 25825,
        "checksum": "c030",
        "desc": "Statistics and Probability screens (lazy-loaded on demand)"
      }
    ],
    "packs": [
      {
        "id": "series",
        "name": "Series and sequences",
        "varname": "FEPKSR",
        "file": "8xpy2/FEPKSR.8xpy2",
        "py_file": "py/FEPKSR.py",
        "size_8xpy2": 30550,
        "size_payload": 30477,
        "size_py": 30453,
        "size_raw_py": 52668,
        "checksum": "f4e6",
        "desc": "Convergence tests, interval of convergence, Taylor sigma forms, and sequences"
      },
      {
        "id": "vectors",
        "name": "Vectors, lines and curves",
        "varname": "FEPKVC",
        "file": "8xpy2/FEPKVC.8xpy2",
        "py_file": "py/FEPKVC.py",
        "size_8xpy2": 29644,
        "size_payload": 29571,
        "size_py": 29547,
        "size_raw_py": 48689,
        "checksum": "2d2a",
        "desc": "Dot/cross products, projections, 3D lines/planes, space curves, arc length, and gradients"
      },
      {
        "id": "diffeq",
        "name": "Differential equations",
        "varname": "FEPKDE",
        "file": "8xpy2/FEPKDE.8xpy2",
        "py_file": "py/FEPKDE.py",
        "size_8xpy2": 28166,
        "size_payload": 28093,
        "size_py": 28069,
        "size_raw_py": 54911,
        "checksum": "e22f",
        "desc": "Separable, 1st-order linear, 2nd-order constant-coefficient ODEs, IVPs, and slope fields"
      },
      {
        "id": "stats",
        "name": "Statistics, probability & analyze",
        "varname": "FEPKST",
        "file": "8xpy2/FEPKST.8xpy2",
        "py_file": "py/FEPKST.py",
        "size_8xpy2": 39689,
        "size_payload": 39616,
        "size_py": 39592,
        "size_raw_py": 70021,
        "checksum": "2087",
        "desc": "analyze(f) curve study, 5-number summary, regressions, and Normal/t/Chi2/Binomial/Poisson"
      }
    ]
  };

  // --- Base64 decoder (browser + Node.js) ---

  function decodeBase64(b64) {
    if (typeof Buffer !== 'undefined' && typeof Buffer.from === 'function') {
      var buf = Buffer.from(b64, 'base64');
      return new Uint8Array(buf.buffer, buf.byteOffset, buf.byteLength);
    }
    var bin = atob(b64);
    var out = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }

  // --- Pure-JS CRC-32 & ZIP (Method 0 STORE) builder ---

  var CRC_TABLE = (function () {
    var tbl = new Uint32Array(256);
    for (var n = 0; n < 256; n++) {
      var c = n;
      for (var k = 0; k < 8; k++) {
        c = (c & 1) ? (0xedb88320 ^ (c >>> 1)) : (c >>> 1);
      }
      tbl[n] = c >>> 0;
    }
    return tbl;
  })();

  function crc32(bytes) {
    var c = 0xffffffff;
    for (var i = 0; i < bytes.length; i++) {
      c = CRC_TABLE[(c ^ bytes[i]) & 0xff] ^ (c >>> 8);
    }
    return (c ^ 0xffffffff) >>> 0;
  }

  function utf8Bytes(str) {
    return new TextEncoder().encode(str);
  }

  // files: [{ name: string, bytes: Uint8Array }] -> Uint8Array (valid ZIP)
  function createZip(files) {
    var localParts = [];
    var centralParts = [];
    var offset = 0;
    var dosTime = 0x0000;
    var dosDate = 0x5c21; // 2026-01-01

    for (var i = 0; i < files.length; i++) {
      var file = files[i];
      var nameBytes = utf8Bytes(file.name);
      var data = file.bytes instanceof Uint8Array ? file.bytes : new Uint8Array(file.bytes);
      var crc = crc32(data);
      var size = data.length;

      var lfh = new Uint8Array(30 + nameBytes.length);
      var ldv = new DataView(lfh.buffer);
      ldv.setUint32(0, 0x04034b50, true);
      ldv.setUint16(4, 20, true);
      ldv.setUint16(6, 0, true);
      ldv.setUint16(8, 0, true); // STORE
      ldv.setUint16(10, dosTime, true);
      ldv.setUint16(12, dosDate, true);
      ldv.setUint32(14, crc, true);
      ldv.setUint32(18, size, true);
      ldv.setUint32(22, size, true);
      ldv.setUint16(26, nameBytes.length, true);
      ldv.setUint16(28, 0, true);
      lfh.set(nameBytes, 30);

      localParts.push(lfh, data);

      var cdfh = new Uint8Array(46 + nameBytes.length);
      var cdv = new DataView(cdfh.buffer);
      cdv.setUint32(0, 0x02014b50, true);
      cdv.setUint16(4, 20, true);
      cdv.setUint16(6, 20, true);
      cdv.setUint16(8, 0, true);
      cdv.setUint16(10, 0, true); // STORE
      cdv.setUint16(12, dosTime, true);
      cdv.setUint16(14, dosDate, true);
      cdv.setUint32(16, crc, true);
      cdv.setUint32(20, size, true);
      cdv.setUint32(24, size, true);
      cdv.setUint16(28, nameBytes.length, true);
      cdv.setUint16(30, 0, true);
      cdv.setUint16(32, 0, true);
      cdv.setUint16(34, 0, true);
      cdv.setUint16(36, 0, true);
      cdv.setUint32(38, 0, true);
      cdv.setUint32(42, offset, true);
      cdfh.set(nameBytes, 46);

      centralParts.push(cdfh);
      offset += lfh.length + data.length;
    }

    var centralSize = 0;
    for (var j = 0; j < centralParts.length; j++) centralSize += centralParts[j].length;

    var eocd = new Uint8Array(22);
    var edv = new DataView(eocd.buffer);
    edv.setUint32(0, 0x06054b50, true);
    edv.setUint16(4, 0, true);
    edv.setUint16(6, 0, true);
    edv.setUint16(8, files.length, true);
    edv.setUint16(10, files.length, true);
    edv.setUint32(12, centralSize, true);
    edv.setUint32(16, offset, true);
    edv.setUint16(20, 0, true);

    var totalLen = offset + centralSize + eocd.length;
    var out = new Uint8Array(totalLen);
    var pos = 0;
    for (var k = 0; k < localParts.length; k++) { out.set(localParts[k], pos); pos += localParts[k].length; }
    for (var m = 0; m < centralParts.length; m++) { out.set(centralParts[m], pos); pos += centralParts[m].length; }
    out.set(eocd, pos);
    return out;
  }

  // --- Installer state & helpers ---

  function $(id) {
    return typeof document !== 'undefined' ? document.getElementById(id) : null;
  }

  function esc(s) {
    return String(s).replace(/[<>&"]/g, function (c) {
      return { '<': '&lt;', '>': '&gt;', '&': '&amp;', '"': '&quot;' }[c];
    });
  }

  function fmtKB(bytes) {
    return (bytes / 1024).toFixed(1) + ' KB';
  }

  function fmtMB(bytes) {
    return bytes >= 1024 * 1024 ? (bytes / (1024 * 1024)).toFixed(2) + ' MB' : fmtKB(bytes);
  }

  function modContainerSize(m) {
    return m.size_8xpy2 || m.size_evo || m.size_min || m.size_py || 0;
  }

  function modMinPySize(m) {
    return m.size_min || m.size_py || modContainerSize(m);
  }

  function modContainerName(m) {
    var rel = m.file || (m.varname + '.8xpy2');
    var idx = rel.lastIndexOf('/');
    return idx >= 0 ? rel.slice(idx + 1) : rel;
  }

  function modPyName(m) {
    var rel = m.py_file || (m.varname + '.py');
    var idx = rel.lastIndexOf('/');
    return idx >= 0 ? rel.slice(idx + 1) : rel;
  }

  var IS_WINDOWS = typeof navigator !== 'undefined' &&
    /Windows/i.test(navigator.userAgentData ? navigator.userAgentData.platform : navigator.userAgent);

  var manifest = DEFAULT_MANIFEST;
  var manifestBase = './files/';
  var selectedPacks = new Set(['series', 'vectors', 'diffeq', 'stats']);
  var calc = null;
  var deviceInfo = null;
  var busy = false;

  function getEmbeddedBundle() {
    if (root && root.FLOWEVO_BUNDLE_DATA && typeof root.FLOWEVO_BUNDLE_DATA === 'object') {
      return root.FLOWEVO_BUNDLE_DATA;
    }
    return null;
  }

  function isFileProtocol() {
    return typeof location !== 'undefined' && location.protocol === 'file:';
  }

  function say(id, html) {
    var el = $(id);
    if (el) el.innerHTML = html;
  }

  function markStep(name, state) {
    if (typeof document === 'undefined') return;
    var li = document.querySelector('.step[data-step="' + name + '"]');
    if (!li) return;
    li.classList.remove('active', 'done');
    if (state) li.classList.add(state);
    var numEl = li.querySelector('.num');
    if (numEl) numEl.textContent = state === 'done' ? '\u2713' : (li.dataset.n || '');
  }

  function getSelectedModules() {
    var core = Array.isArray(manifest.core) ? manifest.core : [];
    var packs = Array.isArray(manifest.packs)
      ? manifest.packs.filter(function (p) { return selectedPacks.has(p.id); })
      : [];
    return core.concat(packs);
  }

  function estimateRamBytes(modules) {
    // FlowEvo uses an on-demand overlay loader (evicting unused engines via sys.modules + gc.collect),
    // so peak runtime RAM is the slim Home shell (flowevo+feui+feedit) + the active engine, not all files at once.
    var maxMod = 0;
    var packExtra = 0;
    var coreIds = new Set((manifest.core || []).map(function (m) { return m.id; }));
    for (var i = 0; i < modules.length; i++) {
      var sz = modMinPySize(modules[i]);
      if (coreIds.has(modules[i].id)) {
        if (sz > maxMod) maxMod = sz;
      } else {
        if (sz > packExtra) packExtra = sz;
      }
    }
    return Math.round(49152 + maxMod * 1.45 + packExtra * 0.35);
  }

  function friendlyError(err) {
    var msg = String((err && err.message) || err);
    if (err && (err.code === 'unsupported' || err.code === 'file_context')) {
      return esc(getSerialStatus().message);
    }
    if (err && err.code === 'claim') {
      if (IS_WINDOWS) {
        var wn = $('win-note');
        if (wn) wn.hidden = false;
        return 'Windows could not open the TI-84 Evo serial port. Close TI Connect Evo (connectevo.ti.com) or any other browser tab using the calculator, unplug and replug USB-C, and try again.';
      }
      return 'The browser could not open the TI-84 Evo serial port. Close any other tab or tool using the calculator, unplug and replug USB-C, and try again.';
    }
    if (err && err.code === 'timeout') {
      return 'The calculator stopped answering. Make sure it is awake on the home screen, replug the USB-C cable, and click Connect TI-84 Evo again.';
    }
    if (err && err.code === 'calc' && err.wireCode === 'NM') {
      return 'Not enough free RAM on the TI-84 Evo [NM]. Check "Store in Archive (memtarget=1)" or deselect optional packs and retry.';
    }
    if (err && err.code === 'calc') {
      return esc(msg);
    }
    if (err && (err.name === 'NetworkError' || err.code === 'disconnect')) {
      return 'The calculator was disconnected. Plug the USB-C cable back in and click Connect TI-84 Evo.';
    }
    if (err && err.name === 'SecurityError') {
      return 'The browser blocked WebSerial access. Open this page via serve_site.bat (http://127.0.0.1:8765/) or HTTPS, then click Connect TI-84 Evo again.';
    }
    return esc(msg);
  }

  // --- Manifest loading (offline window.FLOWEVO_BUNDLE_DATA + HTTP fetch) ---

  async function loadManifest() {
    var embedded = getEmbeddedBundle();
    if (embedded && embedded.manifest && Array.isArray(embedded.manifest.core)) {
      manifest = embedded.manifest;
      manifestBase = './files/';
      updateManifestUI(
        (isFileProtocol() ? 'Offline embedded bundle' : 'Embedded bundle') + ' \u00b7 v' + (manifest.version || '1.0.0')
      );
      if (isFileProtocol()) return;
    }

    if (isFileProtocol()) {
      updateManifestUI('Local offline manifest \u00b7 v' + (manifest.version || '1.0.0'));
      return;
    }

    var candidates = [
      { url: './files/manifest.json', base: './files/', label: 'Bundled site manifest' },
      { url: '../dist/evo/manifest.json', base: '../dist/evo/', label: 'Local build manifest (dist/evo)' },
    ];

    for (var i = 0; i < candidates.length; i++) {
      var cand = candidates[i];
      try {
        var res = await fetch(cand.url, { cache: 'no-store' });
        if (!res.ok) continue;
        var data = await res.json();
        if (data && Array.isArray(data.core) && Array.isArray(data.packs)) {
          manifest = data;
          manifestBase = cand.base;
          updateManifestUI(cand.label + ' \u00b7 v' + (data.version || '1.0.0'));
          return;
        }
      } catch (_) {
        // try next candidate
      }
    }

    if (!embedded) {
      manifest = DEFAULT_MANIFEST;
      manifestBase = './files/';
      updateManifestUI('Embedded default manifest \u00b7 v' + manifest.version);
    }
  }

  function pickPresetBundle(kind) {
    var b = manifest.bundles || {};
    if (kind === 'core') {
      return b.core_py_zip || b.core_py || b.core || { file: 'FlowEvo-Core-py.zip', size: 0 };
    }
    return b.full_py_zip || b.full_py || b.full || { file: 'FlowEvo-Full-py.zip', size: 0 };
  }

  function updateManifestUI(sourceLabel) {
    var vEl = $('version-tag');
    if (vEl) vEl.textContent = manifest.version || '1.0.0';
    var srcEl = $('manifest-source');
    if (srcEl) srcEl.textContent = sourceLabel;

    var coreBundle = pickPresetBundle('core');
    var fullBundle = pickPresetBundle('full');
    var dlCore = $('dl-core');
    if (dlCore) {
      dlCore.href = manifestBase + coreBundle.file;
      dlCore.setAttribute('download', coreBundle.file);
      dlCore.textContent = coreBundle.size
        ? coreBundle.file + ' (' + fmtKB(coreBundle.size) + ', core only)'
        : coreBundle.file + ' (core only)';
    }
    var dlFull = $('dl-full');
    if (dlFull) {
      dlFull.href = manifestBase + fullBundle.file;
      dlFull.setAttribute('download', fullBundle.file);
      dlFull.textContent = fullBundle.size
        ? fullBundle.file + ' (' + fmtKB(fullBundle.size) + ', all packs)'
        : fullBundle.file + ' (all packs)';
    }

    var coreList = $('core-list');
    if (coreList && Array.isArray(manifest.core)) {
      coreList.innerHTML = manifest.core
        .map(function (m) {
          return '<span class="mod-chip" title="' + esc(m.desc || '') + '"><b>' + esc(m.varname) + '</b> <span>' + fmtKB(modMinPySize(m)) + '</span></span>';
        })
        .join('');
    }

    if (Array.isArray(manifest.packs)) {
      for (var i = 0; i < manifest.packs.length; i++) {
        var p = manifest.packs[i];
        var metaEl = document.querySelector('[data-pack-meta="' + p.id + '"]');
        if (metaEl) {
          metaEl.textContent = modPyName(p) + ' \u00b7 ' + fmtKB(modMinPySize(p));
        }
      }
    }

    renderSelection();
  }

  function renderSerialNotice() {
    var status = getSerialStatus();
    var noUsb = $('no-usb');
    if (!noUsb) return;
    if (status.supported) {
      noUsb.hidden = true;
      return;
    }
    noUsb.hidden = false;
    if (status.reason === 'file') {
      noUsb.innerHTML =
        '<strong>Opened directly via <code>file://</code>:</strong> Chrome and Edge disable WebSerial on local files. ' +
        'Double-click <code>serve_site.bat</code> (or run <code>python -B tools/evo/serve_site.py</code>) to open ' +
        '<code>http://127.0.0.1:8765/</code> for direct USB-C install, <strong>or</strong> click the working offline Download button on the right and drag the minified <code>.py</code> files into ' +
        '<a href="https://connectevo.ti.com/" target="_blank" rel="noopener">TI Connect Evo (connectevo.ti.com)</a>.';
    } else if (status.reason === 'insecure') {
      noUsb.innerHTML =
        '<strong>Secure context required for WebSerial:</strong> Open <code>http://127.0.0.1:8765/</code> via <code>serve_site.bat</code> ' +
        '(or HTTPS), or use the Download buttons on the right with <a href="https://connectevo.ti.com/" target="_blank" rel="noopener">TI Connect Evo</a>.';
    } else {
      noUsb.innerHTML =
        '<strong>This browser does not support WebSerial.</strong> Use Chrome or Edge at <code>http://127.0.0.1:8765/</code>, ' +
        'or click the Download buttons on the right and upload the minified <code>.py</code> files at <a href="https://connectevo.ti.com/" target="_blank" rel="noopener">TI Connect Evo (connectevo.ti.com)</a>.';
    }
  }

  function renderSelection() {
    var modules = getSelectedModules();
    var totalBin = modules.reduce(function (sum, m) { return sum + modContainerSize(m); }, 0);
    var estRam = estimateRamBytes(modules);

    var archiveBudget = manifest.archive_budget_bytes || 3145728;
    var ramBudget = manifest.ram_budget_bytes || 524288;

    var archivePct = Math.min(100, (100 * totalBin) / archiveBudget);
    var ramPct = Math.min(100, (100 * estRam) / ramBudget);

    var archLabel = $('archive-used-label');
    var archPctEl = $('archive-pct');
    var archBar = $('archive-bar');
    if (archLabel) archLabel.textContent = fmtKB(totalBin);
    if (archPctEl) archPctEl.textContent = archivePct.toFixed(1) + '%';
    if (archBar) {
      archBar.style.width = Math.max(2, archivePct).toFixed(1) + '%';
      archBar.classList.toggle('warn', archivePct > 85);
    }

    var ramLabel = $('ram-used-label');
    var ramPctEl = $('ram-pct');
    var ramBar = $('ram-bar');
    if (ramLabel) ramLabel.textContent = fmtKB(estRam);
    if (ramPctEl) ramPctEl.textContent = ramPct.toFixed(1) + '%';
    if (ramBar) {
      ramBar.style.width = Math.max(4, ramPct).toFixed(1) + '%';
      ramBar.classList.toggle('warn', ramPct > 85);
    }

    var summary = $('selected-summary');
    if (summary) {
      summary.textContent = modules.length + ' modules selected \u00b7 ' + fmtKB(totalBin) + ' total (each <= 65 KB TI Connect Evo limit)';
    }

    var allPackIds = (manifest.packs || []).map(function (p) { return p.id; });
    var activeCount = allPackIds.filter(function (id) { return selectedPacks.has(id); }).length;
    var pkState = $('pk-state');
    if (pkState) {
      if (activeCount === allPackIds.length && activeCount > 0) {
        pkState.textContent = 'All ' + activeCount + ' optional packs selected';
      } else if (activeCount === 0) {
        pkState.textContent = 'Core only (0 optional packs)';
      } else {
        var names = (manifest.packs || [])
          .filter(function (p) { return selectedPacks.has(p.id); })
          .map(function (p) { return p.name; });
        pkState.textContent = names.join(', ');
      }
    }

    if (typeof document !== 'undefined') {
      document.querySelectorAll('#pack-grid .addon').forEach(function (btn) {
        var on = selectedPacks.has(btn.dataset.pack);
        btn.setAttribute('aria-pressed', String(on));
        btn.disabled = busy;
      });
    }

    var btnAll = $('pk-select-all');
    var btnCore = $('pk-core-only');
    if (btnAll) btnAll.disabled = busy || activeCount === allPackIds.length;
    if (btnCore) btnCore.disabled = busy || activeCount === 0;

    var btnInstall = $('btn-install');
    if (btnInstall) {
      btnInstall.textContent = 'Install FlowEvo (' + modules.length + ' modules)';
      btnInstall.disabled = busy || !calc;
    }

    // NEVER disable #btn-connect when WebSerial is unavailable — clicking explains serve_site.bat & connectevo.ti.com!
    var btnConnect = $('btn-connect');
    if (btnConnect) {
      btnConnect.disabled = busy;
    }

    var btnDisconnect = $('btn-disconnect');
    if (btnDisconnect) {
      btnDisconnect.hidden = !calc;
      btnDisconnect.disabled = busy;
    }

    var optArchive = $('opt-archive');
    if (optArchive) optArchive.disabled = busy;

    var btnPyZip = $('btn-dl-py-zip');
    var btnEvoZip = $('btn-dl-evo-zip');
    if (btnPyZip) btnPyZip.disabled = busy;
    if (btnEvoZip) btnEvoZip.disabled = busy;
  }

  // --- Fetch module bytes (offline window.FLOWEVO_BUNDLE_DATA first on file://, HTTP fetch + fallback) ---

  function lookupEmbeddedBytes(relPath) {
    var embedded = getEmbeddedBundle();
    if (!embedded || !embedded.files || !relPath) return null;
    var norm = String(relPath).replace(/\\/g, '/').replace(/^\.\//, '');
    if (Object.prototype.hasOwnProperty.call(embedded.files, norm)) {
      return decodeBase64(embedded.files[norm]);
    }
    var baseName = norm.indexOf('/') >= 0 ? norm.slice(norm.lastIndexOf('/') + 1) : norm;
    if (Object.prototype.hasOwnProperty.call(embedded.files, baseName)) {
      return decodeBase64(embedded.files[baseName]);
    }
    return null;
  }

  async function fetchRelBytes(relPath, label) {
    if (isFileProtocol()) {
      var emb = lookupEmbeddedBytes(relPath);
      if (emb) return emb;
    }

    if (!isFileProtocol() && typeof fetch === 'function') {
      var bases = [manifestBase, './files/', '../dist/evo/'];
      var tried = new Set();
      for (var i = 0; i < bases.length; i++) {
        var base = bases[i];
        if (tried.has(base)) continue;
        tried.add(base);
        try {
          var res = await fetch(base + relPath, { cache: 'no-store' });
          if (res.ok) return new Uint8Array(await res.arrayBuffer());
        } catch (_) {
          // continue to next candidate
        }
      }
    }

    var fallback = lookupEmbeddedBytes(relPath);
    if (fallback) return fallback;

    throw new Error(
      'Could not load ' + (label || relPath) + '. Run "python -B tools/evo/build_evo.py" or launch serve_site.bat.'
    );
  }

  // --- WebSerial Connect & Transfer ---

  async function renderDeviceStatus(info) {
    var modules = getSelectedModules();
    var totalBytes = modules.reduce(function (s, m) { return s + modContainerSize(m); }, 0);
    var archive = $('opt-archive') ? $('opt-archive').checked : false;

    var rows = [
      '<strong>' + esc(info.productName) + '</strong> (OS ' + esc(info.osText) + ')',
    ];
    if (info.freeRam !== null) {
      var ramOk = archive || info.freeRam >= totalBytes;
      rows.push(
        'Free RAM: <strong>' + fmtKB(info.freeRam) + '</strong>' +
        (!archive ? (ramOk ? ' — ready for RAM transfer (memtarget=0).' : ' — <span class="bad">tight on RAM; consider checking Archive or fewer packs.</span>') : '')
      );
    }
    if (info.freeFlash !== null) {
      var archOk = !archive || info.freeFlash >= totalBytes + 4096;
      rows.push(
        'Free Archive: <strong>' + fmtMB(info.freeFlash) + '</strong>' +
        (archive ? (archOk ? ' — plenty of Archive space (memtarget=1).' : ' — <span class="bad">tight on Archive space.</span>') : '')
      );
    }
    say('st-connect', '<span class="ok">Connected via USB-C WebSerial.</span><ul>' + rows.map(function (r) { return '<li>' + r + '</li>'; }).join('') + '</ul>');
  }

  async function handleConnect() {
    if (busy) return;
    var status = getSerialStatus();
    if (!status.supported) {
      renderSerialNotice();
      var noUsb = $('no-usb');
      if (noUsb) noUsb.hidden = false;
      say('st-connect', '<span class="bad">' + esc(status.message) + '</span>');
      return;
    }

    var wn = $('win-note');
    if (wn) wn.hidden = true;
    say('st-connect', 'Opening browser WebSerial device picker (TI-84 Evo 0451:E018)&hellip;');

    var nextCalc;
    try {
      nextCalc = await EvoCalculator.request();
    } catch (err) {
      if (err && err.name === 'NotFoundError') {
        say(
          'st-connect',
          'No TI-84 Evo selected. Make sure your calculator is powered on, connected with a USB-C data cable, and not open in TI Connect Evo.'
        );
        return;
      }
      say('st-connect', '<span class="bad">' + friendlyError(err) + '</span>');
      return;
    }

    if (calc && calc !== nextCalc) {
      await calc.close();
    }
    calc = nextCalc;

    try {
      say('st-connect', 'Handshaking with TI-84 Evo over Kermit serial&hellip;');
      deviceInfo = await calc.getDeviceInfo();
      await renderDeviceStatus(deviceInfo);
      markStep('connect', 'done');
      markStep('install', 'active');
    } catch (err) {
      await calc.close();
      calc = null;
      deviceInfo = null;
      say('st-connect', '<span class="bad">' + friendlyError(err) + '</span>');
    }
    renderSelection();
  }

  async function handleDisconnect() {
    if (busy || !calc) return;
    var old = calc;
    calc = null;
    deviceInfo = null;
    await old.close();
    say('st-connect', 'TI-84 Evo disconnected.');
    markStep('connect', 'active');
    markStep('install', null);
    renderSelection();
  }

  function renderFileProgressList(modules) {
    var ul = $('file-progress-list');
    if (!ul) return;
    ul.hidden = false;
    ul.innerHTML = modules
      .map(function (m, i) {
        return (
          '<li class="file-row" data-file-idx="' + i + '">' +
          '<span><code>' + esc(m.varname) + '</code> <span class="fine">(' + fmtKB(modContainerSize(m)) + ')</span></span>' +
          '<span class="file-badge queued" id="fbadge-' + i + '">Queued</span>' +
          '</li>'
        );
      })
      .join('');
  }

  function setFileBadge(idx, cls, text) {
    var el = $('fbadge-' + idx);
    if (!el) return;
    el.className = 'file-badge ' + cls;
    el.textContent = text;
  }

  async function handleInstall() {
    if (busy || !calc) return;
    var modules = getSelectedModules();
    if (modules.length === 0) return;

    busy = true;
    renderSelection();

    // Default memtarget=0 (RAM) matching connectevo.ti.com BOTH_RAM default; checkbox enables memtarget=1 (Archive)
    var archive = $('opt-archive') ? $('opt-archive').checked : false;
    var prog = $('progress');
    var bar = $('bar');
    if (prog) prog.hidden = false;
    if (bar) bar.style.width = '0%';

    renderFileProgressList(modules);

    try {
      say('st-install', 'Loading ' + modules.length + ' FlowEvo Python modules&hellip;');
      var payloads = [];
      for (var i = 0; i < modules.length; i++) {
        var mod = modules[i];
        var bytes;
        try {
          bytes = await fetchRelBytes(mod.file, modContainerName(mod));
        } catch (_) {
          bytes = await fetchRelBytes(mod.py_file, modPyName(mod));
        }
        payloads.push({ mod: mod, bytes: bytes });
      }

      var totalBytes = payloads.reduce(function (sum, p) { return sum + p.bytes.length; }, 0) || 1;
      var transferred = 0;
      var autoArchiveHelpers = false;

      for (var j = 0; j < payloads.length; j++) {
        var item = payloads[j];
        var isEntry = item.mod.varname === 'FLOWEVO';
        var useArchive = isEntry ? archive : (archive || autoArchiveHelpers);
        setFileBadge(j, 'sending', 'Sending\u2026');
        say(
          'st-install',
          'Sending <code>' + esc(item.mod.varname) + '</code> (' + (j + 1) + ' of ' + payloads.length + ') to ' + (useArchive ? 'Archive' : 'RAM') + '&hellip;'
        );

        var onProg = function (sentBytes) {
          var pct = Math.min(100, (100 * (transferred + sentBytes)) / totalBytes);
          if (bar) bar.style.width = pct.toFixed(1) + '%';
        };

        try {
          await calc.sendPythonModule(item.mod.varname, item.bytes, {
            archive: useArchive,
            onProgress: onProg,
          });
        } catch (sendErr) {
          var msg = String((sendErr && sendErr.message) || sendErr || '');
          if (!isEntry && !useArchive && (/out of memory|\bNM\b|memory full/i).test(msg)) {
            autoArchiveHelpers = true;
            say(
              'st-install',
              'Calculator RAM full \u2014 switching helper modules to Flash Archive (<code>memtarget=1</code>) and retrying <code>' + esc(item.mod.varname) + '</code>&hellip;'
            );
            await calc.sendPythonModule(item.mod.varname, item.bytes, {
              archive: true,
              onProgress: onProg,
            });
          } else {
            throw sendErr;
          }
        }

        transferred += item.bytes.length;
        if (bar) bar.style.width = Math.min(100, (100 * transferred) / totalBytes).toFixed(1) + '%';
        setFileBadge(j, 'done', 'Sent \u2713');
      }

      if (bar) bar.style.width = '100%';
      say(
        'st-install',
        '<span class="ok">All ' + payloads.length + ' FlowEvo modules transferred cleanly!</span> Your existing apps and files were not modified.'
      );
      markStep('install', 'done');
      markStep('finish', 'active');

      var btnDone = $('btn-finished');
      if (btnDone) btnDone.hidden = false;
      say('st-finish', 'Follow the 3 steps above on your TI-84 Evo to launch <code>FLOWEVO</code>.');
    } catch (err) {
      say('st-install', '<span class="bad">' + friendlyError(err) + '</span>');
      document.querySelectorAll('#file-progress-list .file-badge.sending').forEach(function (el) {
        el.className = 'file-badge err';
        el.textContent = 'Failed';
      });
    } finally {
      busy = false;
      renderSelection();
    }
  }

  // --- Client-side offline ZIP downloads for TI Connect Evo (connectevo.ti.com) ---

  function triggerBlobDownload(bytes, filename, mime) {
    var blob = new Blob([bytes], { type: mime });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
  }

  async function handleBundleDownload(kind) {
    if (busy) return;
    var modules = getSelectedModules();
    if (modules.length === 0) return;

    busy = true;
    renderSelection();
    say(
      'st-download',
      'Building ' + (kind === 'py' ? 'minified .py' : '.8xpy2 CBOR') + ' ZIP with ' + modules.length + ' files&hellip;'
    );

    try {
      var entries = [];
      var activePackNames = (manifest.packs || [])
        .filter(function (p) { return selectedPacks.has(p.id); })
        .map(function (p) { return p.name; });

      for (var i = 0; i < modules.length; i++) {
        var mod = modules[i];
        var bytes;
        var outName;
        if (kind === 'py') {
          outName = modPyName(mod);
          bytes = await fetchRelBytes(mod.py_file, outName);
        } else {
          outName = modContainerName(mod);
          try {
            bytes = await fetchRelBytes(mod.file, outName);
          } catch (_) {
            // Synthesize valid .8xpy2 CBOR container on the fly from minified .py
            var pyBytes = await fetchRelBytes(mod.py_file, modPyName(mod));
            bytes = usb.buildEvoPythonFile(mod.varname, pyBytes);
          }
        }
        entries.push({ name: outName, bytes: bytes });
      }

      var zipBytes = createZip(entries);
      var allCount = (manifest.packs || []).length;
      var suffix = activePackNames.length === 0
        ? 'Core'
        : activePackNames.length === allCount
          ? 'Full'
          : 'Custom';
      var filename = kind === 'py'
        ? 'FlowEvo-' + suffix + '-py.zip'
        : 'FlowEvo-' + suffix + '-8xpy2.zip';
      triggerBlobDownload(zipBytes, filename, 'application/zip');

      var nextTip = kind === 'py'
        ? 'Unzip and drag all <code>.py</code> files into <a href="https://connectevo.ti.com/" target="_blank" rel="noopener">TI Connect Evo (connectevo.ti.com)</a> in one batch.'
        : 'Unzip to transfer with <code>evo_usb.py</code>, WebTILP, or direct Kermit serial tools.';
      say(
        'st-download',
        '<span class="ok">Downloaded <code>' + esc(filename) + '</code></span> (' + fmtKB(zipBytes.length) + ', ' + modules.length + ' files). ' + nextTip
      );
    } catch (err) {
      say('st-download', '<span class="bad">' + friendlyError(err) + '</span>');
    } finally {
      busy = false;
      renderSelection();
    }
  }

  // --- Initialization ---

  function init() {
    document.querySelectorAll('.step').forEach(function (li, idx) {
      li.dataset.n = String(idx + 1);
    });

    // Hero theme toggle micro-interaction
    var heroToggle = $('hero-theme-toggle');
    var heroScreen = $('hero-screen');
    if (heroToggle && heroScreen) {
      heroToggle.addEventListener('click', function () {
        var isNight = heroScreen.classList.toggle('night');
        heroToggle.setAttribute('aria-pressed', String(isNight));
        heroToggle.textContent = isNight ? 'Preview Paper' : 'Preview Night';
        var rightTag = heroScreen.querySelector('.evo-scr-bar span:last-child');
        if (rightTag) rightTag.textContent = isNight ? 'RAD \u00b7 Night' : 'RAD \u00b7 Paper';
      });
    }

    // Pack picker handlers
    document.querySelectorAll('#pack-grid .addon').forEach(function (btn) {
      btn.addEventListener('click', function () {
        if (busy) return;
        var id = btn.dataset.pack;
        if (selectedPacks.has(id)) selectedPacks.delete(id);
        else selectedPacks.add(id);
        renderSelection();
        if (calc && deviceInfo) renderDeviceStatus(deviceInfo);
      });
    });

    var btnAll = $('pk-select-all');
    if (btnAll) {
      btnAll.addEventListener('click', function () {
        if (busy) return;
        selectedPacks = new Set((manifest.packs || []).map(function (p) { return p.id; }));
        renderSelection();
        if (calc && deviceInfo) renderDeviceStatus(deviceInfo);
      });
    }

    var btnCore = $('pk-core-only');
    if (btnCore) {
      btnCore.addEventListener('click', function () {
        if (busy) return;
        selectedPacks = new Set();
        renderSelection();
        if (calc && deviceInfo) renderDeviceStatus(deviceInfo);
      });
    }

    var optArchive = $('opt-archive');
    if (optArchive) {
      optArchive.addEventListener('change', function () {
        if (calc && deviceInfo) renderDeviceStatus(deviceInfo);
      });
    }

    // Offline-capable Download handlers
    var btnPyZip = $('btn-dl-py-zip');
    if (btnPyZip) btnPyZip.addEventListener('click', function () { handleBundleDownload('py'); });

    var btnEvoZip = $('btn-dl-evo-zip');
    if (btnEvoZip) btnEvoZip.addEventListener('click', function () { handleBundleDownload('8xpy2'); });

    // Launch confirmation button
    var btnFinished = $('btn-finished');
    if (btnFinished) {
      btnFinished.addEventListener('click', function () {
        markStep('finish', 'done');
        btnFinished.hidden = true;
        say('st-finish', '<span class="ok">FlowEvo is ready on your TI-84 Evo. Enjoy!</span>');
      });
    }

    // ALWAYS bind #btn-connect (never silently disabled!)
    var btnConn = $('btn-connect');
    if (btnConn) btnConn.addEventListener('click', handleConnect);

    var btnDisc = $('btn-disconnect');
    if (btnDisc) btnDisc.addEventListener('click', handleDisconnect);

    var btnInst = $('btn-install');
    if (btnInst) btnInst.addEventListener('click', handleInstall);

    renderSerialNotice();

    if (isWebSerialSupported() && typeof navigator.serial.addEventListener === 'function') {
      navigator.serial.addEventListener('disconnect', function (ev) {
        if (!calc || ev.target !== calc.port) return;
        calc = null;
        deviceInfo = null;
        if (!busy) {
          say('st-connect', 'TI-84 Evo disconnected. Plug it back in and click Connect TI-84 Evo.');
          markStep('connect', 'active');
          markStep('install', null);
        }
        renderSelection();
      });

      navigator.serial.addEventListener('connect', function (ev) {
        if (busy || calc) return;
        var pInfo = ev.target && typeof ev.target.getInfo === 'function' ? ev.target.getInfo() : null;
        if (pInfo && pInfo.usbVendorId && pInfo.usbVendorId !== TI_VENDOR_ID) return;
        say('st-connect', 'TI-84 Evo detected on USB-C. Click <strong>Connect TI-84 Evo</strong> to connect.');
      });
    }

    window.addEventListener('beforeunload', function (ev) {
      if (busy) {
        ev.preventDefault();
        ev.returnValue = '';
      }
    });

    updateManifestUI('Initializing manifest\u2026');
    loadManifest();
  }

  if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', init);
    } else {
      init();
    }
  }

  return {
    DEFAULT_MANIFEST: DEFAULT_MANIFEST,
    crc32: crc32,
    decodeBase64: decodeBase64,
    createZip: createZip,
    getSelectedModules: getSelectedModules,
    handleBundleDownload: handleBundleDownload,
    handleConnect: handleConnect,
    init: init,
  };
});
