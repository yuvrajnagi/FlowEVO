// dusb_evo.js — TI-84 Evo WebSerial (navigator.serial) + Kermit + CBOR (.8xpy2) transport.
//
// Implements the byte-verified TI Connect Evo (https://connectevo.ti.com/) protocol:
//   - Browser API: WebSerial (navigator.serial), VID 0x0451 / PID 0xE018, 115200 8N1
//   - Wire framing: Kermit (SOH/CR, check types 1-3, long packets up to 2040 B, hh01/ URIs)
//   - Container: TI-84 Evo CBOR indefinite-length map + 2-byte big-endian XOR checksum
//   - Python scripts: metaData.type = 15, subtype 1 (13 01 00 00), hard 65,535 B payload limit
//
// Classic UMD/IIFE script (ZERO ESM import/export) — works cleanly on file://, localhost, HTTPS,
// and Node.js CommonJS tests. Exposes window.FlowEvoUsb and module.exports.
// Free software under the GNU GPL, version 3 or later.

(function (root, factory) {
  var api = factory();
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.FlowEvoUsb = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : this), function () {
  'use strict';

  // --- TI-84 Evo USB CDC-ACM & Protocol Constants ---

  var TI_VENDOR_ID = 0x0451;
  var TI_EVO_PRODUCT_ID = 0xe018;
  var TI_SERIAL_FILTERS = [{ usbVendorId: TI_VENDOR_ID, usbProductId: TI_EVO_PRODUCT_ID }];
  var TI_SERIAL_OPTIONS = Object.freeze({
    baudRate: 115200,
    dataBits: 8,
    parity: 'none',
    stopBits: 1,
    bufferSize: 16384,
  });

  var EVO_TYPE_PYTHON = 15;
  var MAX_EVO_PY_PAYLOAD = 65535; // Hard limit in TI Connect Evo ($234)

  // Kermit framing constants
  var SOH = 0x01;
  var CR = 0x0d;
  var DEFAULT_QCTL = 0x23; // '#'
  var DEFAULT_REPT = 0x7e; // '~'
  // S_INIT from connectevo.ti.com / evo_usb.py: 7e 30 20 40 2d 23 59 31 7e 2e 22 35 4d
  var S_INIT = new Uint8Array([0x7e, 0x30, 0x20, 0x40, 0x2d, 0x23, 0x59, 0x31, 0x7e, 0x2e, 0x22, 0x35, 0x4d]);

  var KERMIT_ERRORS = Object.freeze({
    OK: 'Success',
    ER: 'Unknown calculator error',
    PM: 'Invalid parameter (name or memory target rejected)',
    NP: 'Serial port unavailable',
    NM: 'Not enough free memory on calculator (try Archive or remove unused files)',
    FL: 'Flash write error',
    IN: 'Invalid request',
    NC: 'Client resource not found',
    NF: 'Resource not found on calculator',
    CN: 'Transfer cancelled',
    TO: 'Calculator timed out',
    DI: 'Calculator disconnected',
    UN: 'Unsupported request',
    NV: 'File version is newer than calculator OS',
    VE: 'Variable already exists',
    DP: 'Invalid data payload (check file format and 65,535 B limit)',
    BZ: 'Calculator is busy — return to the TI-84 Evo home screen and retry',
    LB: 'Calculator battery too low for transfer',
    WT: 'Waiting for user on calculator',
    OW: 'Overwrite requested',
    OA: 'Overwrite all requested',
    OM: 'File omitted',
    QU: 'User quit transfer',
    NR: 'Calculator not ready to receive',
    DR: 'Flash defragmentation initiated — retry in a moment',
  });

  // --- Byte & String Helpers ---

  function toUint8Array(input) {
    if (input instanceof Uint8Array) return input;
    if (ArrayBuffer.isView(input)) {
      return new Uint8Array(input.buffer, input.byteOffset, input.byteLength);
    }
    if (input instanceof ArrayBuffer) return new Uint8Array(input);
    if (typeof input === 'string') return new TextEncoder().encode(input);
    throw new TypeError('Expected Uint8Array, ArrayBuffer, or string');
  }

  function concatBytes(chunks) {
    var total = 0;
    for (var i = 0; i < chunks.length; i++) total += chunks[i].length;
    var out = new Uint8Array(total);
    var offset = 0;
    for (var j = 0; j < chunks.length; j++) {
      out.set(chunks[j], offset);
      offset += chunks[j].length;
    }
    return out;
  }

  function tochar(x) {
    return (x + 0x20) & 0xff;
  }

  function unchar(x) {
    return (x - 0x20) & 0xff;
  }

  function sleep(ms) {
    return new Promise(function (resolve) { setTimeout(resolve, ms); });
  }

  // --- Structured Link Errors ---

  class EvoLinkError extends Error {
    constructor(code, message, wireCode) {
      super(message);
      this.name = 'EvoLinkError';
      this.code = code;
      if (wireCode) this.wireCode = wireCode;
    }
  }

  // --- WebSerial Capability & Secure-Context Diagnostics ---

  function isWebSerialSupported() {
    return typeof navigator !== 'undefined' && Boolean(navigator.serial);
  }

  function getSerialStatus() {
    var isFile = typeof location !== 'undefined' && location.protocol === 'file:';
    var isSecure = typeof window === 'undefined' ? true : Boolean(window.isSecureContext);
    var hasSerial = isWebSerialSupported();

    if (hasSerial) {
      return { supported: true, reason: 'ok', message: '' };
    }
    if (isFile) {
      return {
        supported: false,
        reason: 'file',
        message:
          'Chrome and Edge hide WebSerial (navigator.serial) on local file:// pages because file:// is not a secure context. ' +
          'Double-click serve_site.bat (or run "python -B tools/evo/serve_site.py") to open http://127.0.0.1:8765/ for direct USB-C transfer, ' +
          'or click the working Download button on the right and drag the minified .py files into TI Connect Evo (https://connectevo.ti.com/).',
      };
    }
    if (!isSecure) {
      return {
        supported: false,
        reason: 'insecure',
        message:
          'WebSerial requires https:// or http://127.0.0.1 (localhost). ' +
          'Double-click serve_site.bat (or run "python -B tools/evo/serve_site.py") to open http://127.0.0.1:8765/, ' +
          'or download the minified .py ZIP on the right and upload at TI Connect Evo (https://connectevo.ti.com/).',
      };
    }
    return {
      supported: false,
      reason: 'browser',
      message:
        'WebSerial is not supported in this browser (Firefox and Safari do not implement WebSerial). ' +
        'Open http://127.0.0.1:8765/ in Chrome or Edge for direct USB-C transfer, ' +
        'or download the minified .py ZIP on the right and upload at TI Connect Evo (https://connectevo.ti.com/).',
    };
  }

  function unsupportedTransportMessage() {
    return getSerialStatus().message;
  }

  // --- Exact TI-84 Evo 2-Byte Checksum (Proven from TI Connect Evo $249 / WEB_addCRC) ---

  function evoChecksum(bodyInput) {
    var body = toUint8Array(bodyInput);
    var n = body.length;
    if (n < 3) return 0;
    var adjusted = n - 3;
    var wordCount = (adjusted >> 1) - (adjusted & 1);
    if (wordCount <= 0) return 0;
    var cs = 0;
    for (var i = 0; i < wordCount; i++) {
      cs ^= body[i * 2] | (body[i * 2 + 1] << 8);
    }
    return cs & 0xffff;
  }

  function verifyEvoChecksum(rawInput) {
    var raw = toUint8Array(rawInput);
    if (raw.length < 5) return false;
    var expected = (raw[raw.length - 2] << 8) | raw[raw.length - 1];
    return evoChecksum(raw.subarray(0, raw.length - 2)) === expected;
  }

  // --- Minimal Self-Contained CBOR Encoder & Decoder ---

  function cborHead(major, n) {
    var base = major << 5;
    if (n < 24) return new Uint8Array([base | n]);
    if (n < 0x100) return new Uint8Array([base | 24, n]);
    if (n < 0x10000) return new Uint8Array([base | 25, (n >> 8) & 0xff, n & 0xff]);
    var out = new Uint8Array(5);
    out[0] = base | 26;
    out[1] = (n >>> 24) & 0xff;
    out[2] = (n >>> 16) & 0xff;
    out[3] = (n >>> 8) & 0xff;
    out[4] = n & 0xff;
    return out;
  }

  function cborUint(n) {
    return cborHead(0, n);
  }

  function cborBytes(b) {
    var raw = toUint8Array(b);
    return concatBytes([cborHead(2, raw.length), raw]);
  }

  function cborText(s) {
    var raw = new TextEncoder().encode(String(s));
    return concatBytes([cborHead(3, raw.length), raw]);
  }

  function decodeCbor(input) {
    var buf = toUint8Array(input);
    var dv = new DataView(buf.buffer, buf.byteOffset, buf.byteLength);
    var pos = 0;

    function readLen(ai) {
      if (ai < 24) return ai;
      if (ai === 24) { var v1 = buf[pos]; pos += 1; return v1; }
      if (ai === 25) { var v2 = dv.getUint16(pos, false); pos += 2; return v2; }
      if (ai === 26) { var v4 = dv.getUint32(pos, false); pos += 4; return v4; }
      if (ai === 27) {
        var hi = dv.getUint32(pos, false);
        var lo = dv.getUint32(pos + 4, false);
        pos += 8;
        return hi * 4294967296 + lo;
      }
      throw new EvoLinkError('cbor', 'Unsupported CBOR additional info: ' + ai);
    }

    function readItem() {
      if (pos >= buf.length) throw new EvoLinkError('cbor', 'Unexpected end of CBOR data');
      var ib = buf[pos++];
      var major = ib >> 5;
      var ai = ib & 0x1f;

      if (major === 0) return readLen(ai);
      if (major === 1) return -1 - readLen(ai);
      if (major === 2) {
        if (ai === 31) {
          var parts = [];
          while (buf[pos] !== 0xff) parts.push(readItem());
          pos++;
          return concatBytes(parts);
        }
        var blen = readLen(ai);
        var slice = buf.slice(pos, pos + blen);
        pos += blen;
        return slice;
      }
      if (major === 3) {
        if (ai === 31) {
          var str = '';
          while (buf[pos] !== 0xff) str += readItem();
          pos++;
          return str;
        }
        var tlen = readLen(ai);
        var txt = new TextDecoder().decode(buf.subarray(pos, pos + tlen));
        pos += tlen;
        return txt;
      }
      if (major === 4) {
        var arr = [];
        if (ai === 31) {
          while (buf[pos] !== 0xff) arr.push(readItem());
          pos++;
        } else {
          var alen = readLen(ai);
          for (var i = 0; i < alen; i++) arr.push(readItem());
        }
        return arr;
      }
      if (major === 5) {
        var map = {};
        if (ai === 31) {
          while (buf[pos] !== 0xff) {
            var k1 = readItem();
            map[k1] = readItem();
          }
          pos++;
        } else {
          var mlen = readLen(ai);
          for (var j = 0; j < mlen; j++) {
            var k2 = readItem();
            map[k2] = readItem();
          }
        }
        return map;
      }
      if (major === 6) {
        readLen(ai); // skip semantic tag
        return readItem();
      }
      if (major === 7) {
        if (ai === 20) return false;
        if (ai === 21) return true;
        if (ai === 22 || ai === 23) return null;
        if (ai === 25) { pos += 2; return 0; } // float16 placeholder
        if (ai === 26) { var f4 = dv.getFloat32(pos, false); pos += 4; return f4; }
        if (ai === 27) { var f8 = dv.getFloat64(pos, false); pos += 8; return f8; }
      }
      throw new EvoLinkError('cbor', 'Unsupported CBOR byte 0x' + ib.toString(16));
    }

    return { value: readItem(), bytesRead: pos };
  }

  // --- TI-84 Evo 16-bit Token Name Encoding & URI Percent-Encoding ---

  function encodeEvoName(name, opts) {
    var o = opts || {};
    var allowLower = Boolean(o.allowLowercase);
    var nullTerm = o.nullTerminate === undefined ? false : Boolean(o.nullTerminate);
    if (!name || name.length < 1 || name.length > 8) {
      throw new EvoLinkError('file', 'TI-84 Evo name must be 1..8 characters: ' + name);
    }
    var bytes = [];
    for (var i = 0; i < name.length; i++) {
      var ch = name.charCodeAt(i);
      var word;
      if (ch >= 65 && ch <= 90) {
        word = 0xe800 + (ch - 65);
      } else if (ch >= 97 && ch <= 122) {
        word = allowLower ? ch : (0xe800 + (ch - 97));
      } else if (ch >= 48 && ch <= 57) {
        word = 0xe401 + (ch - 48);
      } else if (ch === 95) { // '_'
        word = 0xe400;
      } else if (name[i] === '\u03b8' || name[i] === '\u0398') {
        word = 0xe81a;
      } else {
        throw new EvoLinkError('file', 'Unsupported TI-84 Evo name character: ' + name[i]);
      }
      bytes.push(word & 0xff, (word >> 8) & 0xff);
    }
    if (nullTerm) bytes.push(0x00, 0x00);
    return new Uint8Array(bytes);
  }

  function decodeEvoName(rawInput) {
    var raw = toUint8Array(rawInput);
    if (raw.length % 2 !== 0) {
      throw new EvoLinkError('file', 'Evo token name byte length must be even.');
    }
    var out = '';
    for (var i = 0; i < raw.length; i += 2) {
      var w = raw[i] | (raw[i + 1] << 8);
      if (w === 0) break;
      if (w >= 0xe800 && w <= 0xe819) out += String.fromCharCode(65 + (w - 0xe800));
      else if ((w >= 0x61 && w <= 0x7a) || (w >= 0x41 && w <= 0x5a) || (w >= 0x30 && w <= 0x39)) out += String.fromCharCode(w);
      else if (w >= 0xe401 && w <= 0xe40a) out += String.fromCharCode(48 + (w - 0xe401));
      else if (w === 0xe400 || w === 0x5f) out += '_';
      else if (w === 0xe81a) out += '\u03b8';
      else throw new EvoLinkError('file', 'Unknown Evo name token 0x' + w.toString(16));
    }
    return out;
  }

  function urlEncodeEvoName(tokenBytesInput) {
    var raw = toUint8Array(tokenBytesInput);
    var enc = new TextEncoder();
    var parts = [];
    for (var i = 0; i < raw.length; i += 2) {
      var w = raw[i] | (raw[i + 1] << 8);
      if (w === 0) break;
      var utf8 = enc.encode(String.fromCharCode(w));
      for (var j = 0; j < utf8.length; j++) {
        parts.push('%' + utf8[j].toString(16).toUpperCase().padStart(2, '0'));
      }
    }
    return parts.join('');
  }

  // --- TI-84 Evo Type-15 Python Container (.8xpy2) Builder & Parser ---

  function buildEvoPythonPayload(name, sourceInput) {
    var src = toUint8Array(sourceInput);
    // Strip UTF-8 BOM if present
    if (src.length >= 3 && src[0] === 0xef && src[1] === 0xbb && src[2] === 0xbf) {
      src = src.subarray(3);
    }
    var upper = String(name).toUpperCase();
    if (!/^[A-Z][A-Z0-9_]{0,7}$/.test(upper)) {
      throw new EvoLinkError('file', 'Invalid TI-84 Evo Python script name: ' + name);
    }
    var nameBytes = new TextEncoder().encode(upper);
    var nLen = nameBytes.length;
    var sLen = src.length;

    // Section 0: uint24_le(N) | (0 << 24) + ASCII name + 0x00
    var sec0 = new Uint8Array(4 + nLen + 1);
    var s0dv = new DataView(sec0.buffer);
    s0dv.setUint32(0, nLen & 0x00ffffff, true);
    sec0.set(nameBytes, 4);
    sec0[4 + nLen] = 0x00;

    // Section 2: uint24_le(S) | (2 << 24) + UTF-8 source + (0x00 if S > 0)
    var sec2 = new Uint8Array(4 + (sLen > 0 ? sLen + 1 : 0));
    var s2dv = new DataView(sec2.buffer);
    s2dv.setUint32(0, (sLen & 0x00ffffff) | 0x02000000, true);
    if (sLen > 0) {
      sec2.set(src, 4);
      sec2[4 + sLen] = 0x00;
    }

    var total = 8 + sec0.length + sec2.length;
    if (total > MAX_EVO_PY_PAYLOAD) {
      throw new EvoLinkError(
        'file',
        upper + ' Python payload (' + total + ' B) exceeds TI-84 Evo 65,535 B limit.'
      );
    }

    var hdr = new Uint8Array(8);
    hdr[0] = 0x13;
    hdr[1] = 0x01;
    hdr[2] = 0x00;
    hdr[3] = 0x00;
    new DataView(hdr.buffer).setUint32(4, total, true);
    return concatBytes([hdr, sec0, sec2]);
  }

  function buildEvoPythonCbor(name, sourceInput, opts) {
    var o = opts || {};
    var payload = buildEvoPythonPayload(name, sourceInput);
    var tok = encodeEvoName(name, { nullTerminate: Boolean(o.nullTerminateName) });
    var parts = [
      new Uint8Array([0xbf]),
      cborText('metaData'), new Uint8Array([0xbf]),
      cborText('type'), cborUint(EVO_TYPE_PYTHON),
      cborText('version'), cborUint(1),
    ];
    if (o.includeFlags) {
      parts.push(cborText('flags'), cborUint(o.flags === undefined ? 1 : o.flags));
    }
    parts.push(
      cborText('name'), cborBytes(tok), new Uint8Array([0xff]),
      cborText('version'), cborUint(1),
      cborText('size'), cborUint(payload.length),
      cborText('data'), cborBytes(payload), new Uint8Array([0xff])
    );
    return concatBytes(parts);
  }

  function buildEvoPythonFile(name, sourceInput, opts) {
    var body = buildEvoPythonCbor(name, sourceInput, opts);
    var cs = evoChecksum(body);
    return concatBytes([body, new Uint8Array([(cs >> 8) & 0xff, cs & 0xff])]);
  }

  function parseEvoFile(rawInput) {
    var raw = toUint8Array(rawInput);
    if (raw.length < 7 || raw[0] !== 0xbf) {
      throw new EvoLinkError('file', 'Not a valid TI-84 Evo CBOR (.8x*2) file.');
    }
    if (!verifyEvoChecksum(raw)) {
      throw new EvoLinkError('file', 'TI-84 Evo file checksum mismatch.');
    }
    var body = raw.slice(0, raw.length - 2);
    var decoded = decodeCbor(body);
    var obj = decoded.value;
    if (!obj || !obj.metaData || !(obj.data instanceof Uint8Array)) {
      throw new EvoLinkError('file', 'Incomplete TI-84 Evo CBOR structure.');
    }
    var meta = obj.metaData;
    var nameBytes = meta.name instanceof Uint8Array ? meta.name : new Uint8Array(0);
    var name = nameBytes.length ? decodeEvoName(nameBytes) : '';
    var info = {
      type: meta.type,
      name: name,
      nameBytes: nameBytes,
      version: obj.version,
      size: obj.size,
      data: obj.data,
      cborBody: body,
      checksum: (raw[raw.length - 2] << 8) | raw[raw.length - 1],
      source: null,
    };

    // Extract Python subtype-1 UTF-8 source if type === 15
    if (meta.type === EVO_TYPE_PYTHON && obj.data.length >= 12 && obj.data[0] === 0x13 && obj.data[1] === 0x01) {
      var d = obj.data;
      var ddv = new DataView(d.buffer, d.byteOffset, d.byteLength);
      var off = 8;
      var totalLen = ddv.getUint32(4, true);
      while (off + 4 <= Math.min(d.length, totalLen)) {
        var hdrWord = ddv.getUint32(off, true);
        var secLen = hdrWord & 0x00ffffff;
        var secKind = (hdrWord >>> 24) & 0xff;
        off += 4;
        if (secKind === 2) {
          info.source = new TextDecoder().decode(d.subarray(off, off + secLen));
        }
        off += secLen + (secLen > 0 ? 1 : 0);
      }
    }
    return info;
  }

  // --- Kermit Protocol Framing, Checksums (1-3), & Data Encoding/Decoding ---

  function kermitCheck(buf, checkType) {
    var ct = checkType || 1;
    if (ct === 1) {
      var s1 = 0;
      for (var i = 0; i < buf.length; i++) s1 = (s1 + buf[i]) & 0xffff;
      return new Uint8Array([tochar((s1 + ((s1 >> 6) & 3)) & 0x3f)]);
    }
    if (ct === 2) {
      var s2 = 0;
      for (var j = 0; j < buf.length; j++) s2 = (s2 + buf[j]) & 0xffff;
      return new Uint8Array([tochar((s2 >> 6) & 0x3f), tochar(s2 & 0x3f)]);
    }
    if (ct === 3) {
      var crc = 0;
      for (var k = 0; k < buf.length; k++) {
        var b = buf[k];
        var q = (crc ^ b) & 0x0f;
        crc = (crc >> 4) ^ (q * 0x1081);
        q = (crc ^ (b >> 4)) & 0x0f;
        crc = (crc >> 4) ^ (q * 0x1081);
      }
      return new Uint8Array([
        tochar((crc >> 12) & 0x0f),
        tochar((crc >> 6) & 0x3f),
        tochar(crc & 0x3f),
      ]);
    }
    throw new EvoLinkError('protocol', 'Unsupported Kermit block check type: ' + ct);
  }

  function buildKermitPacket(seq, typeChar, dataInput, checkType) {
    var ct = checkType || 1;
    var typeByte = typeof typeChar === 'string' ? typeChar.charCodeAt(0) : typeChar;
    var data = dataInput ? toUint8Array(dataInput) : new Uint8Array(0);
    var shortLen = data.length + 2 + ct;

    if (shortLen <= 94) {
      var sBody = concatBytes([new Uint8Array([tochar(shortLen), tochar(seq & 63), typeByte]), data]);
      var sChk = kermitCheck(sBody, ct);
      return concatBytes([new Uint8Array([SOH]), sBody, sChk, new Uint8Array([CR])]);
    }

    var dlen = data.length + ct;
    var hdr = new Uint8Array([
      tochar(0),
      tochar(seq & 63),
      typeByte,
      tochar(Math.floor(dlen / 95)),
      tochar(dlen % 95),
    ]);
    var hchk = kermitCheck(hdr, 1);
    var lBody = concatBytes([hdr, hchk, data]);
    var lChk = kermitCheck(lBody, ct);
    return concatBytes([new Uint8Array([SOH]), lBody, lChk, new Uint8Array([CR])]);
  }

  function parseKermitPacket(frameInput, checkType) {
    var ct = checkType || 1;
    var raw = toUint8Array(frameInput);
    var start = raw.length > 0 && raw[0] === SOH ? 1 : 0;
    var end = raw.length > start && raw[raw.length - 1] === CR ? raw.length - 1 : raw.length;
    var f = raw.subarray(start, end);
    if (f.length < 3 + ct) {
      throw new EvoLinkError('protocol', 'Truncated Kermit packet.');
    }

    var lenVal = unchar(f[0]);
    var seq = unchar(f[1]);
    var type = String.fromCharCode(f[2]);
    // S and E packets always carry type-1 block check in Kermit
    var effCt = (type === 'S' || type === 'E') ? 1 : ct;

    var data;
    var body;
    var rxChk;
    if (lenVal === 0) {
      if (f.length < 6 + effCt) throw new EvoLinkError('protocol', 'Truncated extended Kermit packet.');
      var hdr = f.subarray(0, 5);
      if (kermitCheck(hdr, 1)[0] !== f[5]) {
        throw new EvoLinkError('protocol', 'Kermit extended header checksum mismatch.');
      }
      var dlen = unchar(f[3]) * 95 + unchar(f[4]);
      var dataLen = dlen - effCt;
      if (dataLen < 0 || 6 + dataLen + effCt > f.length) {
        throw new EvoLinkError('protocol', 'Invalid extended Kermit payload length.');
      }
      body = f.subarray(0, 6 + dataLen);
      rxChk = f.subarray(6 + dataLen, 6 + dataLen + effCt);
      data = f.slice(6, 6 + dataLen);
    } else {
      var sDataLen = lenVal - 2 - effCt;
      if (sDataLen < 0 || 3 + sDataLen + effCt > f.length) {
        throw new EvoLinkError('protocol', 'Invalid short Kermit payload length.');
      }
      body = f.subarray(0, 3 + sDataLen);
      rxChk = f.subarray(3 + sDataLen, 3 + sDataLen + effCt);
      data = f.slice(3, 3 + sDataLen);
    }

    var calcChk = kermitCheck(body, effCt);
    for (var i = 0; i < effCt; i++) {
      if (calcChk[i] !== rxChk[i]) {
        throw new EvoLinkError('protocol', 'Kermit block checksum mismatch (type ' + effCt + ').');
      }
    }
    return { seq: seq, type: type, data: data };
  }

  function defaultSession() {
    return {
      maxPacketLen: 2040,
      qctl: DEFAULT_QCTL,
      qbin: 0,
      checkType: 1,
      rept: DEFAULT_REPT,
    };
  }

  function applySessionFromY(rdata, session) {
    var s = session || defaultSession();
    if (!rdata || rdata.length === 0) return s;
    var maxShort = rdata.length > 0 ? Math.max(40, unchar(rdata[0])) : 94;
    if (rdata.length > 5 && rdata[5] >= 0x21 && rdata[5] <= 0x7e) {
      s.qctl = rdata[5];
    }
    if (rdata.length > 6) {
      var qb = rdata[6];
      s.qbin = (qb === 0x59 || qb === 0x4e || qb === 0x20 || qb === 0) ? 0 : qb;
    }
    if (rdata.length > 7) {
      var ctChar = String.fromCharCode(rdata[7]);
      if (ctChar === '1' || ctChar === '2' || ctChar === '3') {
        s.checkType = Number(ctChar);
      }
    }
    if (rdata.length > 8) {
      s.rept = (rdata[8] === 0x20 || rdata[8] === 0) ? 0 : rdata[8];
    }
    var longCap = rdata.length > 9 && ((unchar(rdata[9]) & 0x02) !== 0);
    if (longCap && rdata.length > 12) {
      var maxlx = unchar(rdata[11]) * 95 + unchar(rdata[12]);
      s.maxPacketLen = maxlx > 94 ? Math.min(2040, maxlx) : maxShort;
    } else {
      s.maxPacketLen = maxShort;
    }
    return s;
  }

  function kermitEncodeByte(b, session) {
    var out = [];
    var v = b & 0xff;
    if (session.qbin && (v & 0x80)) {
      out.push(session.qbin);
      v &= 0x7f;
    }
    var low7 = v & 0x7f;
    if (low7 < 0x20 || low7 === 0x7f) {
      out.push(session.qctl, v ^ 0x40);
    } else if (v === session.qctl || (session.rept && v === session.rept) || (session.qbin && v === session.qbin)) {
      out.push(session.qctl, v);
    } else {
      out.push(v);
    }
    return out;
  }

  // Element-aligned Kermit encoding into D-packet chunks (never splits #X or ~CX)
  function kermitEncodeChunks(rawInput, session) {
    var raw = toUint8Array(rawInput);
    var s = session || defaultSession();
    var maxChunk = Math.max(16, Math.min(2000, (s.maxPacketLen || 94) - (s.checkType || 1) - 8));
    var chunks = [];
    var cur = [];
    var curRawBytes = 0;

    function flush() {
      if (cur.length > 0) {
        chunks.push({ encoded: new Uint8Array(cur), rawCount: curRawBytes });
        cur = [];
        curRawBytes = 0;
      }
    }

    var i = 0;
    while (i < raw.length) {
      var b = raw[i];
      var run = 1;
      if (s.rept) {
        while (run < 94 && i + run < raw.length && raw[i + run] === b) run++;
      }
      var elem;
      var consumed;
      if (s.rept && run >= 3) {
        elem = [s.rept, tochar(run)].concat(kermitEncodeByte(b, s));
        consumed = run;
      } else {
        elem = kermitEncodeByte(b, s);
        consumed = 1;
      }
      if (cur.length + elem.length > maxChunk) {
        flush();
      }
      for (var k = 0; k < elem.length; k++) cur.push(elem[k]);
      curRawBytes += consumed;
      i += consumed;
    }
    flush();
    return chunks;
  }

  function kermitDecodeData(encodedInput, session) {
    var buf = toUint8Array(encodedInput);
    var s = session || defaultSession();
    var out = [];
    var i = 0;
    while (i < buf.length) {
      var count = 1;
      if (s.rept && buf[i] === s.rept && i + 2 < buf.length) {
        count = unchar(buf[i + 1]);
        i += 2;
      }
      var highBit = 0;
      if (s.qbin && buf[i] === s.qbin && i + 1 < buf.length) {
        highBit = 0x80;
        i += 1;
      }
      var b = buf[i++];
      if (b === s.qctl && i < buf.length) {
        var next = buf[i++];
        var c7 = next & 0x7f;
        b = (c7 === 0x3f || (c7 >= 0x40 && c7 <= 0x5f)) ? (next ^ 0x40) : next;
      }
      var val = (b | highBit) & 0xff;
      for (var r = 0; r < count; r++) out.push(val);
    }
    return new Uint8Array(out);
  }

  function buildKermitAttrs(rawLen) {
    var lenStr = String(rawLen);
    var attrStr = '"' + String.fromCharCode(tochar(2)) + 'B8' +
      '1' + String.fromCharCode(tochar(lenStr.length)) + lenStr +
      '@' + String.fromCharCode(tochar(0));
    return new TextEncoder().encode(attrStr);
  }

  function decodeKermitError(dataBytes) {
    var txt = new TextDecoder().decode(dataBytes).trim();
    var code = txt.slice(0, 2).toUpperCase();
    var desc = KERMIT_ERRORS[code] || ('Calculator error: ' + (txt || 'unknown'));
    return new EvoLinkError('calc', desc + (code ? ' [' + code + ']' : ''), code || 'ER');
  }

  // --- TI-84 Evo WebSerial + Kermit Client ---

  class EvoCalculator {
    constructor(port) {
      this.port = port;
      this.reader = null;
      this.writer = null;
      this._rxBuf = [];
      this._opened = false;
    }

    get name() {
      return 'TI-84 Evo';
    }

    static async request() {
      var status = getSerialStatus();
      if (!status.supported) {
        throw new EvoLinkError(status.reason === 'file' ? 'file_context' : 'unsupported', status.message);
      }
      var port = await navigator.serial.requestPort({ filters: TI_SERIAL_FILTERS });
      var calc = new EvoCalculator(port);
      await calc.open();
      return calc;
    }

    static async getPaired() {
      if (!isWebSerialSupported()) return [];
      var ports = await navigator.serial.getPorts();
      return ports.filter(function (p) {
        if (typeof p.getInfo !== 'function') return true;
        var info = p.getInfo();
        return !info.usbVendorId || info.usbVendorId === TI_VENDOR_ID;
      });
    }

    async open() {
      try {
        await this.port.open(TI_SERIAL_OPTIONS);
        this.reader = this.port.readable.getReader();
        this.writer = this.port.writable.getWriter();
        this._rxBuf = [];
        this._opened = true;
      } catch (e) {
        throw new EvoLinkError('claim', String((e && e.message) || e));
      }
    }

    async close() {
      this._opened = false;
      if (this.reader) {
        try { await this.reader.cancel(); } catch (_) {}
        try { this.reader.releaseLock(); } catch (_) {}
        this.reader = null;
      }
      if (this.writer) {
        try { this.writer.releaseLock(); } catch (_) {}
        this.writer = null;
      }
      try {
        await this.port.close();
      } catch (_) {}
    }

    async _writeRaw(bytes) {
      await this.writer.write(bytes);
    }

    async _readFrame(timeoutMs) {
      var deadline = Date.now() + (timeoutMs || 15000);
      for (;;) {
        // Scan buffered bytes for SOH ... CR
        var sohIdx = this._rxBuf.indexOf(SOH);
        if (sohIdx > 0) this._rxBuf.splice(0, sohIdx);
        if (sohIdx >= 0) {
          var crIdx = this._rxBuf.indexOf(CR, 1);
          if (crIdx > 0) {
            var frame = new Uint8Array(this._rxBuf.splice(0, crIdx + 1));
            return frame;
          }
        }
        var remaining = deadline - Date.now();
        if (remaining <= 0) {
          throw new EvoLinkError('timeout', 'Timed out waiting for TI-84 Evo Kermit reply.');
        }
        var timer;
        var res = await Promise.race([
          this.reader.read(),
          new Promise(function (_, reject) {
            timer = setTimeout(function () {
              reject(new EvoLinkError('timeout', 'Timed out waiting for TI-84 Evo serial reply.'));
            }, remaining);
          }),
        ]).finally(function () { clearTimeout(timer); });

        if (res.done) {
          throw new EvoLinkError('disconnect', 'TI-84 Evo serial connection closed.');
        }
        if (res.value && res.value.length) {
          for (var i = 0; i < res.value.length; i++) this._rxBuf.push(res.value[i]);
        }
      }
    }

    async _sendAndExpectY(seq, type, data, checkType, timeoutMs) {
      var pkt = buildKermitPacket(seq, type, data, checkType);
      var expectCheck = (type === 'S') ? 1 : checkType;
      for (var attempt = 0; attempt < 4; attempt++) {
        await this._writeRaw(pkt);
        var frame = await this._readFrame(timeoutMs || 15000);
        var rx = parseKermitPacket(frame, expectCheck);
        if (rx.type === 'Y' && rx.seq === (seq & 63)) {
          return rx;
        }
        if (rx.type === 'E') {
          throw decodeKermitError(rx.data);
        }
        if (rx.type === 'N') {
          this._rxBuf = [];
          await sleep(40);
          continue;
        }
      }
      throw new EvoLinkError('protocol', 'TI-84 Evo did not acknowledge Kermit ' + type + ' packet.');
    }

    async kermitPut(uri, rawBytesInput, onProgress) {
      var rawBytes = toUint8Array(rawBytesInput);
      var session = defaultSession();
      var seq = 0;

      // 1. S_INIT handshake (always type-1 block check)
      var sReply = await this._sendAndExpectY(seq, 'S', S_INIT, 1, 15000);
      applySessionFromY(sReply.data, session);
      seq = (seq + 1) & 63;

      // 2. File header (URI)
      await this._sendAndExpectY(seq, 'F', new TextEncoder().encode(uri), session.checkType, 15000);
      seq = (seq + 1) & 63;

      // 3. Attributes (raw byte length)
      await this._sendAndExpectY(seq, 'A', buildKermitAttrs(rawBytes.length), session.checkType, 15000);
      seq = (seq + 1) & 63;

      // 4. Data chunks (element-aligned)
      var chunks = kermitEncodeChunks(rawBytes, session);
      var sentRaw = 0;
      for (var i = 0; i < chunks.length; i++) {
        await this._sendAndExpectY(seq, 'D', chunks[i].encoded, session.checkType, 20000);
        seq = (seq + 1) & 63;
        sentRaw += chunks[i].rawCount;
        if (onProgress) onProgress(sentRaw, rawBytes.length);
      }

      // 5. EOF (Z) and EOT (B)
      await this._sendAndExpectY(seq, 'Z', new Uint8Array(0), session.checkType, 30000);
      seq = (seq + 1) & 63;
      await this._sendAndExpectY(seq, 'B', new Uint8Array(0), session.checkType, 15000);
    }

    async kermitGet(uri) {
      // Phase 1: send 1-byte 'h' (0x68) PUT request to the GET endpoint
      await this.kermitPut(uri, new Uint8Array([0x68]), null);

      // Phase 2: receive reverse Kermit stream (S -> F -> A -> D* -> Z -> B)
      var session = defaultSession();
      var dataParts = [];

      // Expect S
      var sFrame = await this._readFrame(15000);
      var sPkt = parseKermitPacket(sFrame, 1);
      if (sPkt.type === 'E') throw decodeKermitError(sPkt.data);
      if (sPkt.type !== 'S') throw new EvoLinkError('protocol', 'Expected reverse Kermit S, got ' + sPkt.type);
      applySessionFromY(sPkt.data, session);
      await this._writeRaw(buildKermitPacket(sPkt.seq, 'Y', sPkt.data, 1));

      // Loop F, A, D*, Z, B
      for (;;) {
        var frame = await this._readFrame(20000);
        var pkt = parseKermitPacket(frame, session.checkType);
        if (pkt.type === 'E') throw decodeKermitError(pkt.data);
        await this._writeRaw(buildKermitPacket(pkt.seq, 'Y', new Uint8Array(0), session.checkType));
        if (pkt.type === 'D') {
          dataParts.push(kermitDecodeData(pkt.data, session));
        } else if (pkt.type === 'B') {
          break;
        }
      }
      return concatBytes(dataParts);
    }

    async getDeviceInfo() {
      var attrsRaw = await this.kermitGet('hh01/get/hh01/sys/attributes');
      var dynRaw = await this.kermitGet('hh01/get/hh01/inf/res?name=dynamicinfo');
      var attrs = decodeCbor(attrsRaw).value || {};
      var dyn = decodeCbor(dynRaw).value || {};

      var productName = attrs.product || 'TI-84 Evo';
      var osText = attrs['pkg-version'] || attrs['bsp-version'] || 'TI-84 Evo OS';
      return {
        productName: String(productName),
        osText: String(osText),
        totalRam: typeof attrs['total-ram'] === 'number' ? attrs['total-ram'] : 524288,
        totalFlash: typeof attrs['total-flash'] === 'number' ? attrs['total-flash'] : 3145728,
        freeRam: typeof dyn.ram === 'number' ? dyn.ram : null,
        freeFlash: typeof dyn.archive === 'number' ? dyn.archive : null,
        ptt: Boolean(dyn.ptt),
        rawAttributes: attrs,
        rawDynamic: dyn,
      };
    }

    // Send a FlowEvo Python module from either minified .py source OR a verified .8xpy2 CBOR container
    async sendPythonModule(name, sourceOrEvoBytes, opts) {
      var o = opts || {};
      var archive = Boolean(o.archive); // Default false -> memtarget=0 (RAM, matching connectevo.ti.com)
      var onProgress = o.onProgress || null;
      var raw = toUint8Array(sourceOrEvoBytes);

      var varName = String(name).toUpperCase();
      var cborBody;
      if (raw.length >= 7 && raw[0] === 0xbf && verifyEvoChecksum(raw)) {
        var parsed = parseEvoFile(raw);
        if (parsed.type !== EVO_TYPE_PYTHON) {
          throw new EvoLinkError('file', 'Expected type-15 Python container, got type ' + parsed.type);
        }
        varName = parsed.name || varName;
        cborBody = parsed.cborBody; // Raw CBOR without 2-byte on-disk trailer
      } else {
        cborBody = buildEvoPythonCbor(varName, raw, { includeFlags: false, nullTerminateName: false });
      }

      var tokBytes = encodeEvoName(varName, { nullTerminate: false });
      var urlName = urlEncodeEvoName(tokBytes);
      var memtarget = archive ? 1 : 0;
      var uri = 'hh01/xfr/var?name=' + urlName + '&type=15&memtarget=' + memtarget + '&policy=1';

      await this.kermitPut(uri, cborBody, function (sent, total) {
        if (onProgress) onProgress(sent, total, varName);
      });

      return {
        name: varName,
        type: EVO_TYPE_PYTHON,
        memtarget: memtarget,
        bytesSent: cborBody.length,
      };
    }
  }

  return {
    TI_VENDOR_ID: TI_VENDOR_ID,
    TI_EVO_PRODUCT_ID: TI_EVO_PRODUCT_ID,
    TI_SERIAL_FILTERS: TI_SERIAL_FILTERS,
    TI_SERIAL_OPTIONS: TI_SERIAL_OPTIONS,
    EVO_TYPE_PYTHON: EVO_TYPE_PYTHON,
    MAX_EVO_PY_PAYLOAD: MAX_EVO_PY_PAYLOAD,
    SOH: SOH,
    CR: CR,
    S_INIT: S_INIT,
    KERMIT_ERRORS: KERMIT_ERRORS,
    evoChecksum: evoChecksum,
    verifyEvoChecksum: verifyEvoChecksum,
    cborUint: cborUint,
    cborBytes: cborBytes,
    cborText: cborText,
    decodeCbor: decodeCbor,
    encodeEvoName: encodeEvoName,
    decodeEvoName: decodeEvoName,
    urlEncodeEvoName: urlEncodeEvoName,
    buildEvoPythonPayload: buildEvoPythonPayload,
    buildEvoPythonCbor: buildEvoPythonCbor,
    buildEvoPythonFile: buildEvoPythonFile,
    parseEvoFile: parseEvoFile,
    kermitCheck: kermitCheck,
    buildKermitPacket: buildKermitPacket,
    parseKermitPacket: parseKermitPacket,
    defaultSession: defaultSession,
    applySessionFromY: applySessionFromY,
    kermitEncodeChunks: kermitEncodeChunks,
    kermitDecodeData: kermitDecodeData,
    buildKermitAttrs: buildKermitAttrs,
    decodeKermitError: decodeKermitError,
    isWebSerialSupported: isWebSerialSupported,
    getSerialStatus: getSerialStatus,
    // Compatibility aliases
    isWebUsbSupported: isWebSerialSupported,
    getWebUsbStatus: getSerialStatus,
    unsupportedTransportMessage: unsupportedTransportMessage,
    EvoLinkError: EvoLinkError,
    EvoCalculator: EvoCalculator,
  };
});
