# TI-84 Evo `.8x(letter)2` Binary Container & `connectevo.ti.com` Protocol Specification

> **Status:** 100% byte-verified against:
> 1. Live **TI Connect™ Evo** (`https://connectevo.ti.com/ticevo/en/`: `main.4fb0b73ace793c03.js`, `assets/library/ticonnect.min.js`, and compiled C/WASM2JS `assets/library/ticonnect.js`).
> 2. **9 real TI-84 Evo hardware files** (5/5 `.8xp2` from `realityexpander/TI-Pre-calculus-Tools-TI-84_CE_EVO_TI-NSpire_CX_II/TI-EVO/`, plus `EMPTY.8xp2`, `EqnsCnfg.8xv2`, `TESTIM8C.8xv2`, and `HELLO.8xpy2` from `adriweb/tivars_lib_cpp` branch `evo`).
> 3. Hardware-tested protocol reference **`Evo-Programming/evo_usb_py`** (`evo_usb.py`) and **`adriweb/tivars_lib_cpp`** (`evo` branch, `src/EvoFormat.cpp`, `src/EvoTypes.h`, `evo-doc/*.md`).

---

## 1. Executive Summary & Critical Findings for FlowEvo

1. **Legacy `**TI83F*` `.8xv` / `.b84` files are 100% incompatible with TI-84 Evo.**
   - TI-84 Evo uses **CBOR indefinite-length maps + a 2-byte big-endian XOR checksum trailer** (`.8x(letter)2`), NOT legacy `**TI83F*` headers.
   - Desktop **TI Connect CE** cannot talk to TI-84 Evo; TI's official tool is web-based **TI Connect™ Evo (`https://connectevo.ti.com/`)**.
2. **Exact 2-byte trailing checksum (proven from TI's `WEB_addCRC` / `$249` in `ticonnect.js`, verified 9/9 on real hardware files):**
   - It is **NOT** CRC-16/XMODEM/CCITT/MODBUS. It is a **16-bit little-endian XOR fold** over `word_count = ((len(body) - 3) >> 1) - ((len(body) - 3) & 1)` words starting at byte `0`, appended as a **2-byte big-endian** trailer (`[cs >> 8, cs & 0xFF]`).
3. **Python scripts on TI-84 Evo are `metaData.type = 15`, NOT `.8xv2` (`type = 8`):**
   - **TI Connect Evo (`https://connectevo.ti.com`) accepted file extensions (`jI`):**
     `[".8ca2", ".8ci2", ".8mp2", ".8xd2", ".8xg2", ".8xl2", ".8xm2", ".8xn2", ".8xp2", ".8xs2", ".8xt2", ".8xv2", ".8xw2", ".8xy2", ".8xz2", ".csv", ".png", ".py"]`.
   - **CRITICAL:** `connectevo.ti.com` accepts **plain `.py` files directly** (multi-select & drag-and-drop supported!) and converts each `.py` into a `type = 15` (`Python Program`) CBOR object in-browser via `WEB_convertPyToPyVar`.
   - **CRITICAL:** `connectevo.ti.com` does **NOT** accept `.8xpy2` in its file picker (`jI` excludes `.8xpy2`), and **rejects** `.8xv2` unless `metaData.type == 8` (ordinary AppVar, NOT a Python script!).
   - **`.8xpy2`** is the raw on-disk `type = 15` Evo CBOR container used by `evo_usb.py`, `tivars_lib_cpp`, WebTILP, and our direct browser installer.
   - **`.8mp2`** (`type = 18`, OS 7.1+ ONLY, Archive-only) is ONLY for compiled MicroPython 1.13 v5 bytecode (`mpy-cross -mcache-lookup-bc`, header `4D 05 03 1F`). Putting plain Python source into `.8mp2` will fail validation.
4. **HARD 65,535-byte payload limit in TI Connect Evo's `.py` converter (`$234` in `ticonnect.js`):**
   - TI Connect Evo checks `if ((uint32_t)payloadLen > 65535) return 0;` and stores `size` in a `uint16_t`.
   - Because `payloadLen = 18 + len(name) + len(utf8_source)`, the **hard maximum `.py` source size** for an `L`-char module name is **`65,517 - L` bytes** (`65,509 B` for an 8-char name).
   - **IMPACT ON FLOWEVO:** Unminified `evo/*.py` files (`FEAPPS` 87.3 KB, `FECAS` 87.3 KB, `FESTEP` 91.0 KB, `FEGRPH` 78.0 KB, `FECORE` 74.9 KB, `FEUI` 72.9 KB, `FEPKST` 72.9 KB) **WILL BE REJECTED** by `connectevo.ti.com`! The **minified** `.py` files (largest is `FEAPPS` at 57,722 B -> payload 57,746 B) ALL fit under 65,535 B. Therefore, **all `.py` files shipped for upload to `connectevo.ti.com` MUST be the minified `.py` files!**
5. **TI-84 Evo uses WebSerial (`navigator.serial`) + Kermit protocol — NOT WebUSB DUSB!**
   - Proven directly from `connectevo.ti.com/ticevo/en/assets/library/ticonnect.min.js` (`TI_USB.CONFIG`):
     - **USB IDs:** `VID = 0x0451` (Texas Instruments), **`PID = 0xE018`** (TI-84 Evo CDC-ACM serial port).
     - **Browser API:** `navigator.serial.requestPort({ filters: [{ usbVendorId: 0x0451, usbProductId: 0xE018 }] })`.
     - **Serial params:** `baudRate: 115200, dataBits: 8, parity: "none", stopBits: 1, bufferSize: 16384`.
     - **Framing:** Standard **Kermit** (`SOH=0x01`, `EOL=0x0D`, `QCTL='#'`, `REPT='~'`, long packets up to 2040 B) carrying `hh01/...` URIs and raw CBOR payloads (without the 2-byte on-disk checksum trailer).

---

## 2. Common `.8x(letter)2` CBOR Container Format

Every on-disk `.8x(letter)2` file has the structure:

```text
+-------------------------------------------------------+------------------+
| CBOR Indefinite-Length Map Body (N bytes)             | Checksum (2 B)   |
|   BF ... FF                                           | uint16_be        |
+-------------------------------------------------------+------------------+
```

### 2.1 Canonical Top-Level Layout

```text
BF                                  # CBOR indefinite-length map
  68 "metaData" : BF                # nested indefinite-length map
    64 "type"    : <uint>           # EvoTypeID (0..18)
    67 "version" : 01               # metadata schema version (always 1)
    65 "flags"   : <uint>           # optional metadata flags (omitted by Connect Evo .py converter)
    64 "name"    : <bstr>           # 16-bit LE token words (usually 00 00 terminated)
  FF                                # end metaData map
  67 "version"   : <uint>           # body schema version (1 for most types; 2 on OS 7.1 .8xn2)
  [68 "arraylen" : <uint>]          # present for token-stream types (.8xp2, .8xy2, .8xl2, .8xm2, .8xn2)
  64 "size"      : <uint>           # exact byte length of `data` bstr
  64 "data"      : <bstr>           # type-specific binary payload
FF                                  # end top-level map
<cs_hi> <cs_lo>                     # 16-bit big-endian Evo checksum over BF..FF
```

### 2.2 Shortest-Form CBOR Primitives Used by TI-84 Evo

TI's CBOR encoder always uses the shortest valid unsigned length encoding:

| Value / Length `n` | Major 0 (`uint`) | Major 2 (`bstr`) | Major 3 (`tstr`) |
|---|---|---|---|
| `0..23` | `0x00 + n` (1 B) | `0x40 + n` (1 B + data) | `0x60 + n` (1 B + utf8) |
| `24..255` | `0x18, n` (2 B) | `0x58, n` (2 B + data) | `0x78, n` (2 B + utf8) |
| `256..65535` | `0x19, hi, lo` (3 B) | `0x59, hi, lo` (3 B + data) | `0x79, hi, lo` (3 B + utf8) |
| `65536..2^32-1` | `0x1A, b3, b2, b1, b0` (5 B) | `0x5A, b3, b2, b1, b0` (5 B + data) | `0x7A, ...` |
| Indefinite start / end | Map `0xBF`, Array `0x9F`, Break `0xFF` | — | — |

---

## 3. Complete `metaData.type`, Extension, & Memory Location Table

Extracted directly from `connectevo.ti.com/ticevo/en/assets/library/ticonnect.min.js` (`TIFile`, `TIFileMemoryLocations`) and `tivars_lib_cpp/src/EvoTypes.h`:

| `type` | Connect Evo Ext | Raw CBOR Ext | Display Name | Memory Policy (`TIFileMemoryLocations`) | Observed `metaData.flags` | Accepted by `connectevo.ti.com` UI? |
|---:|---|---|---|---|---|---|
| `0` | `.8xn2` | `.8xn2` | `Number` | `BOTH_RAM` (2) — RAM default, Archive allowed | `0` (or `8` for `X`/`Y`) | Yes |
| `1` | `.8xl2` | `.8xl2` | `List` | `BOTH_RAM` (2) | `0` | Yes |
| `2` | `.8xp2` | `.8xp2` | `Program` (TI-BASIC) | `BOTH_RAM` (2) | `0` | Yes |
| `3` | `.8xd2` | `.8xd2` | `Graph Database` | `BOTH_RAM` (2) | `0` | Yes |
| `4` | `.8ci2` | `.8ci2` | `Picture` | `ARCHIVE_ONLY` (1) | `1` | Yes |
| `5` | `.8ca2` | `.8ca2` | `Background Image` | `ARCHIVE_ONLY` (1) | `1` | Yes |
| `6` | `.8xm2` | `.8xm2` | `Matrix` | `BOTH_RAM` (2) | `0` | Yes |
| `7` | `.8xy2` | `.8xy2` | `Equation` | `RAM_ONLY` (0) | `4` or `6` | Yes |
| `8` | `.8xv2` | `.8xv2` | `AppVar` (generic / IM8C) | `BOTH_RAM` (2) | `0` (or `1` for some IM8C) | Yes (must have `type=8`) |
| `9` | `.8xg2` | `.8xg2` | `Group` | `ARCHIVE_ONLY` (1) | `0` | Yes |
| `10` | `.8xs2` | `.8xs2` | `String` | `BOTH_RAM` (2) | `0` | Yes |
| `11` | `.8ek2` | `.8ek2` | `APP` (Flash App) | `ARCHIVE_ONLY` (1) | — | No (not in `jI`) |
| `12` | `.8xw2` | `.8xw2` | `Window` | `RAM_ONLY` (0) | `0` | Yes |
| `13` | `.8xz2` | `.8xz2` | `User Zoom` (`RclWindw`) | `RAM_ONLY` (0) | `0` | Yes |
| `14` | `.8xt2` | `.8xt2` | `Table Setup` (`TblSet`) | `RAM_ONLY` (0) | `0` | Yes |
| **`15`** | **`.py`** | **`.8xpy2`** | **`Python Program`** (source; also OS 7.0 MPY) | **`BOTH_RAM` (2)** (source); `ARCHIVE_ONLY` (OS 7.0 MPY) | omitted (Connect Evo) or `1` (calc export) | **`.py` YES; `.8xpy2` NO** |
| `16` | `.8xn2` | `.8xn2` | `CUSTOM SCALAR` | — | — | — |
| `17` | *(nested)* | *(nested)* | Nested settings scalar inside `.8xw2`/`.8xz2`/`.8xt2` | — | `0` or `8` | N/A |
| **`18`** | **`.8mp2`** | **`.8mp2`** | **`Python MPY`** / **`Python Module`** (OS 7.1+ ONLY) | **`ARCHIVE_ONLY` (1)** | **`1`** | **Yes (`.8mp2`)** |

Also accepted by `connectevo.ti.com` upload picker (`jI`) with on-the-fly conversion: `.csv` (converted to List/Matrix ASCII upload `type=60`), `.png` (converted to `type=5` Background Image `160x105` RGB565), `.py` (converted to `type=15` Python Program).

**OS Update Bundle Extensions** (NOT user variable bundles — used by `sendBundle`/`sendOSPackage`):
- `.84b2` (product `23` = TI-84 Evo), `.83b2` (product `24` = TI-83 Evo), `.84tb2` (product `25` = TI-84 Evo T), `.84sb2` (product `26` = TI-84 Evo S). These are ZIP archives containing `METADATA` (`bundle_build_version`, `bundle_target_prodid`) and signed OS package files (`.84pk2`, `.83pk2`, `.84tpk2`, `.84spk2`).

---

## 4. Exact 2-Byte Trailing Checksum Algorithm (100% Mathematically Proven)

### 4.1 Decompilation of TI's `WEB_addCRC` (`$285`) & Checksum Core (`$249`)

Directly from `https://connectevo.ti.com/ticevo/en/assets/library/ticonnect.js`:

```c
uint16_t evo_checksum(const uint8_t *body, int len) {
    if (len < 3) return 0;
    int wordCount = ((uint32_t)(len - 3)) >> 1;
    wordCount -= ((len - 3) & 1);
    uint16_t crc = 0;
    const uint16_t *words = (const uint16_t *)body; // little-endian uint16 reads
    for (int i = 0; i < wordCount; i++) {
        crc ^= words[i];
    }
    return crc;
}
// Trailer written by WEB_addCRC ($285) at offsets [len] and [len + 1]:
//   buf[len]     = (crc >> 8) & 0xFF;  // BIG-ENDIAN high byte
//   buf[len + 1] =  crc       & 0xFF;  // BIG-ENDIAN low byte
```

**Parity Note (Exact Edge Behavior):**
- Let `body = raw[:-2]` and `n = len(body)`.
- If `n` is **odd** (`n >= 5`): `word_count = (n - 3) // 2` — XORs LE 16-bit words covering `body[0 : n - 3]` (last 3 bytes of `body` excluded).
- If `n` is **even** (`n >= 6`): `word_count = ((n - 3) // 2) - 1 = (n - 6) // 2` — XORs LE 16-bit words covering `body[0 : n - 6]` (last 6 bytes of `body` excluded).
- If `n < 5`: `word_count <= 0` -> checksum is `0x0000`.
- **Important:** On-disk `.8x(letter)2` files **MUST** carry this 2-byte big-endian trailer (`WEB_getMetaDataString` validates it and rejects on `CRC mismatch`). Over Kermit serial transfer, `TIConnect.sendFile` strips the last 2 bytes before transmission and the calculator returns raw CBOR without the 2-byte trailer on `GET`.

### 4.2 9/9 Real Hardware Verification Results

| Hardware File | Total Bytes | Body Bytes (`n`) | `n` Parity | `metaData.type` | Stored Trailer | Computed `evo_checksum(body)` | Lossless CBOR Round-Trip |
|---|---:|---:|---|---:|---|---|---|
| `MOD.8xp2` | 147 | 145 | odd | `2` | `cf 36` | `cf 36` | **MATCH (100%)** |
| `FACTS.8xp2` | 281 | 279 | odd | `2` | `ad dd` | `ad dd` | **MATCH (100%)** |
| `MINROOT.8xp2` | 411 | 409 | odd | `2` | `56 63` | `56 63` | **MATCH (100%)** |
| `PIRATIO.8xp2` | 563 | 561 | odd | `2` | `c2 87` | `c2 87` | **MATCH (100%)** |
| `ROOTMATC.8xp2` | 595 | 593 | odd | `2` | `c1 76` | `c1 76` | **MATCH (100%)** |
| `EMPTY.8xp2` | 88 | 86 | even | `2` | `fb 9b` | `fb 9b` | **MATCH (100%)** |
| `EqnsCnfg.8xv2` | 98 | 96 | even | `8` | `a5 a7` | `a5 a7` | **MATCH (100%)** |
| `HELLO.8xpy2` | 362 | 360 | even | `15` | `82 9d` | `82 9d` | **MATCH (100%)** |
| `TESTIM8C.8xv2` | 6962 | 6960 | even | `8` | `7d df` | `7d df` | **MATCH (100%)** |

---

## 5. `metaData.name` 16-Bit Token Encoding & URI Encoding

`metaData.name` is a CBOR byte string (`bstr`) containing **16-bit little-endian** token words (`struct.pack("<H", token)`).

### 5.1 Character-to-Token Mapping (from `ticonnect.min.js` `tokens` & `ticonnect.js` `$236`)

| Character(s) | 16-Bit Token Word | Little-Endian Bytes | Notes |
|---|---|---|---|
| `'A'`..`'Z'` | `0xE800`..`0xE819` (`TOK_VAR_A`..`TOK_VAR_Z`) | `00 E8`..`19 E8` | Uppercase letters; Python `.py` names are uppercased into `0xE800..0xE819` |
| `'a'`..`'z'` | `0x0061`..`0x007A` (`TOK_LC_A`..`TOK_LC_Z`) | `61 00`..`7A 00` | Allowed ONLY in `type = 8` AppVars (e.g., `EqnsCnfg`); Python/Programs use `0xE800..0xE819` |
| `'0'`..`'9'` | `0xE401`..`0xE40A` (`TOK_0`..`TOK_9`) | `01 E4`..`0A E4` | Digits (not allowed as 1st character) |
| `'_'` | `0xE400` (`TOK_UNDERSCORE`) | `00 E4` | Allowed in Python (`type=15`/`18`) positions 2..8 ONLY; forbidden as 1st char |
| `'θ'` / `'Θ'` | `0xE81A` (`TOK_VAR_THETA`) | `1A E8` | Allowed in TI-BASIC/Lists/Scalars; **forbidden as 1st char in Python (`type=15`/`18`)** |
| EOS Terminator | `0x0000` (`TOK_EOS`) | `00 00` | Included in `.8xp2`, `.8xv2`, `.8mp2`, and calc-exported `.8xpy2`; omitted by Connect Evo's `.py` converter and OS 7.0 `.8xpy2`. Readers MUST accept both. |

**Worked Example — `FACTS`:**
`F`=0xE805 (`05 e8`), `A`=0xE800 (`00 e8`), `C`=0xE802 (`02 e8`), `T`=0xE813 (`13 e8`), `S`=0xE812 (`12 e8`), `EOS`=0x0000 (`00 00`) -> `05 e8 00 e8 02 e8 13 e8 12 e8 00 00` (12 bytes -> CBOR `4C` + 12 bytes).

**Built-in Single-Token Variable Names:**
- Lists `L1..L6`: `0xE830..0xE835`; Custom list prefix: `0xE836` (`TOK_VAR_LIST_NAME`) followed by 1–5 name tokens.
- Matrices `[A]..[J]`: `0xE820..0xE829`.
- Equations `Y1..Y9, Y0`: `0xE840..0xE849`; `X1T/Y1T..X6T/Y6T`: `0xE850..0xE85B`; `r1..r6`: `0xE860..0xE865`; `u,v,w`: `0xE870..0xE872`.
- Pics `Pic1..Pic9, Pic0`: `0xE880..0xE889`; GDB `GDB1..GDB9, GDB0`: `0xE890..0xE899`; Strings `Str1..Str9, Str0`: `0xE8A0..0xE8A9`; Images `Image1..Image9, Image0`: `0xE8B0..0xE8B9`; `Window`: `0xE8BA`; `RclWindw`: `0xE8BB`; `TblSet`: `0xE8BC`.

### 5.2 Python Program Name Validation Rules (from `main.js` & `ticonnect.min.js`)

- Length: **1 to 8 characters** (`1 <= len <= 8`).
- First character: **`A-Z`** (in Connect Evo UI: `a-z` is automatically uppercased; `θ`, `_`, and `0-9` are forbidden as 1st character).
- Remaining characters: **`A-Z`**, **`0-9`**, or **`_`** (note: all 12 FlowEvo names `FLOWEVO`, `FECORE`, `FECAS`, `FESTEP`, `FEUI`, `FEEDIT`, `FEGRPH`, `FEAPPS`, `FEPKSR`, `FEPKVC`, `FEPKDE`, `FEPKST` are 4–7 pure ASCII letters — 100% compliant!).

### 5.3 URL Encoding of Token Names for Kermit `hh01/xfr/var` (`$237` / `evo_usb.py`)

Each non-zero 16-bit token word `w` (e.g., `0xE80F`) is treated as a Unicode code point `U+E80F`, UTF-8 encoded (3 bytes: `EE A0 8F`), and uppercase percent-encoded: `%EE%A0%8F`.
- Example: `PYSCRIPT` (`E80F E818 E812 E802 E811 E808 E80F E813`) ->
  `%EE%A0%8F%EE%A0%98%EE%A0%92%EE%A0%82%EE%A0%91%EE%A0%88%EE%A0%8F%EE%A0%93`.

---

## 6. Exact TI-84 Evo File Formats for Python & Related Types

### 6.1 Python Source Programs (`metaData.type = 15`: `.py` via Connect Evo / `.8xpy2` raw CBOR)

Used on **both OS 7.0.x and OS 7.1+**.

#### CBOR Wrapper
```text
BF                            # map(*)
  68 "metaData" : BF
    64 "type"    : 0F         # 15 = PythonScript / Python Program
    67 "version" : 01         # 1
    [65 "flags"  : 01]        # omitted by Connect Evo WEB_convertPyToPyVar & evo_usb.py;
                              # set to 1 in calculator exports (HELLO.8xpy2). Both accepted.
    64 "name"    : <bstr>     # LE uint16 token words (no 00 00 in Connect Evo; 00 00 in calc exports)
  FF
  67 "version"   : 01         # 1
  64 "size"      : <uint>     # exact byte length of `data` (MUST be <= 65535 for Connect Evo!)
  64 "data"      : <bstr>     # subtype-1 Python source object (see below)
FF
<cs_hi> <cs_lo>               # 2-byte big-endian Evo checksum (on-disk .8xpy2 ONLY; omitted on Kermit PUT)
```

#### Inner `data` Payload Layout (Subtype 1 — Source Script)

Note: **NO `PYCD\x00` prefix!** (`PYCD\x00` is legacy TI-84 Plus CE only!)
TI-84 Evo uses an 8-byte object header followed by typed sections (`uint24_le len | (kind << 24)` + `bytes[len]` + `0x00` terminator):

```text
Offset  Size        Field
------  ----------  -------------------------------------------------------------------
0       4           Object header: 13 01 00 00   (0x13 = Python object, 0x01 = source subtype)
4       4           uint32_le total_object_size  (= 8 + len(sec0) + len(sec2) = 18 + N + S for S > 0)

# Section 0: Name (kind = 0x00)
8       3           uint24_le N                  (length of uppercase ASCII name, 1..8)
11      1           uint8     0x00               (section kind 0 = object/import name)
12      N           byte[N]   uppercase ASCII name (e.g. "FLOWEVO", NO ".py" extension)
12+N    1           uint8     0x00               (section 0 NUL terminator, excluded from N)

# Section 2: Python UTF-8 Source (kind = 0x02)
13+N    3           uint24_le S                  (length of UTF-8 source bytes, UTF-8 BOM stripped)
16+N    1           uint8     0x02               (section kind 2 = executable source body)
17+N    S           byte[S]   UTF-8 source bytes (LF `\n` or CRLF `\r\n` both accepted by OS)
17+N+S  1           uint8     0x00               (section 2 NUL terminator, excluded from S;
                                                  omitted only when S == 0; some calc exports end in 0x0A)
```

- **Total `data` byte size (for `S > 0`):** `18 + N + S` bytes.
- **Hard Limit in TI Connect Evo (`ticonnect.js` `$234`):** `18 + N + S <= 65,535` (`0xFFFF`), so **`S <= 65,517 - N`** (`65,509` bytes for an 8-char name).
- **UTF-8 BOM:** TI Connect Evo automatically strips leading `EF BB BF` if present.
- **Verified Hex Dump #1 (`pyscript` / `"print(42)\n"`, 109-byte CBOR body matching `evo_usb.py` & `WEB_convertPyToPyVar`):**
  ```text
  bf 68 6d65746144617461 bf 64 74797065 0f 67 76657273696f6e 01
  64 6e616d65 50 0fe8 18e8 12e8 02e8 11e8 08e8 0fe8 13e8 ff
  67 76657273696f6e 01 64 73697a65 18 24 64 64617461 58 24
  13010000 24000000 08000000 5059534352495054 00 0a000002 7072696e74283432290a 00 ff
  ```
- **Verified Hex Dump #2 (real hardware export `HELLO.8xpy2`, 362 bytes, trailer `82 9d`):**
  `metaData = {type: 15, version: 1, flags: 1, name: 07e8 04e8 0be8 0be8 0ee8 0000}`, `version = 1`, `size = 282` (`19 01 1a`), `data = 13010000 1a010000 05000000 "HELLO" 00 03010002 <259 bytes source> 00`, trailer `82 9d`.

### 6.2 Compiled MicroPython v5 Bytecode Modules (`.8mp2` on OS 7.1+ / `.8xpy2` on OS 7.0)

TI-84 Evo runs **TI-Python based on MicroPython 1.13.0** (`mpy = 0x0305`, format v5, cache-lookup enabled, 31-bit small-int). Compiled modules use **subtype 2 (`13 02 D8 20`)**:

```text
0       4           13 02 D8 20                 (compiled Python module, subtype 2)
4       4           uint32_le total_object_size
8       ...         Section 0 (kind=0x00): ASCII import name + 0x00
                    [Optional Section 1 (kind=0x01): TI editor menu definition bytes + 0x00]
                    Section 2 (kind=0x02): MPY v5 stream beginning `4D 05 03 1F` + 0x00
                    [Optional opaque outer bytes after total_object_size, excluded from total_object_size]
```

- **Compiler requirement:** Official MicroPython 1.13 `mpy-cross -mcache-lookup-bc -s mod.py -o mod.mpy mod.py` (without `-mcache-lookup-bc`, header is `4D 05 02 1F` and is **rejected** by Evo firmware).
- **OS 7.0 vs OS 7.1+ container differences (CRITICAL):**

| Field | OS 7.0.x (`.8xpy2`) | OS 7.1+ (`.8mp2`) |
|---|---|---|
| `metaData.type` | `15` | `18` (`0x12`) |
| `metaData.flags` | omitted | `1` |
| `metaData.name` terminator | omitted | `00 00` |
| Transfer destination | **Archive (`memtarget=1`)** | **Archive (`memtarget=1`)** |
| Accepted by `connectevo.ti.com` | No | **Yes (`.8mp2`)** |
| Sending wrong wrapper | OS 7.0 returns `DP` on type 18 | OS 7.1 rejects type-15 bytecode with `DP` |

- Bytecode modules are stored in Archive, hidden from the normal Python file manager, and directly importable via `import <name>`.

### 6.3 Generic AppVars (`.8xv2`, `metaData.type = 8`)

- `metaData`: `type = 8`, `version = 1`, `flags = 0` (or `1` for some IM8C image AppVars), `name` = 16-bit LE mixed token/ASCII (`a-z` allowed as `0x0061..0x007A`, `00 00` terminated).
- Top-level body: `version = 1`, `size = len(data)`, `data = <opaque app-specific bytes>` (NO `arraylen` key).
- **Do NOT put FlowEvo Python code into `.8xv2`:** `.8xv2` is NOT recognized by the TI-84 Evo Python app as a runnable/importable Python script.

### 6.4 TI-BASIC Programs (`.8xp2`, `metaData.type = 2`)

- `metaData`: `type = 2`, `version = 1`, `flags = 0`, `name` = 16-bit LE uppercase/digit/theta tokens + `00 00`.
- Top-level body: `version = 1`, `arraylen = len(data) // 2`, `size = len(data)`, `data` = little-endian 16-bit TI-84 Evo tokens ending with `00 00` (`TOK_EOS`), newlines encoded as `1C E4` (`0xE41C`).

### 6.5 Group Files (`.8xg2`, `metaData.type = 9`) & Multi-File Distribution

- `.8xg2` is `metaData.type = 9` (`ARCHIVE_ONLY`), accepted by `connectevo.ti.com`, and internally wraps `PURG` GroupObject records (Python objects appear inside `PURG` with internal type `0x11`).
- **UNDOCUMENTED / UNVERIFIED FLAG:** The exact `PURG` record header & checksum layout for synthesizing `.8xg2` files from scratch is **NOT** present in `connectevo.ti.com`'s JS/WASM (groups are created on-calculator) and **NOT** yet implemented in `tivars_lib_cpp` (`evo` branch). **Do NOT guess `.8xg2` synthesis!**
- **Recommended Multi-File Distribution for FlowEvo:**
  1. **For TI Connect Evo (`https://connectevo.ti.com`):** Ship a standard **`.zip` containing the 12 minified `.py` files** (`FLOWEVO.py`, `FECORE.py`, …, `FEPKST.py`, all `<= 65,509 B`) — the user unzips once and drags/selects all 12 `.py` files into `connectevo.ti.com` in a single batch (`multiple: true` is supported!).
  2. **For Direct Browser Install (`site_evo/` over WebSerial) & CLI (`evo_usb.py` / WebTILP):** Use either the minified `.py` files (converted on-the-fly to type-15 CBOR) OR pre-built `.8xpy2` containers (verified with `evo_checksum`), pushed directly over WebSerial Kermit in one click!

---

## 7. Exact `connectevo.ti.com` WebSerial + Kermit Transport Protocol

### 7.1 Physical / Browser Transport Layer (Verified from `ticonnect.min.js`)

| Parameter | Exact Value | Source |
|---|---|---|
| Browser API | **WebSerial (`navigator.serial`)** — Chrome / Edge 89+ over HTTPS or `http://127.0.0.1` / `http://localhost` | `ticonnect.min.js` `TI_USB` (`_0x3d73b3`) |
| USB Filter | `{ usbVendorId: 0x0451, usbProductId: 0xE018 }` | `TI_USB.CONFIG.USB` |
| Serial Open Options | `{ baudRate: 115200, dataBits: 8, parity: "none", stopBits: 1, bufferSize: 16384 }` | `TI_USB.CONFIG.SERIAL` |
| OS Driver | Standard USB CDC-ACM (`COMx` on Windows 10/11 built-in `usbser.sys`, `/dev/cu.usbmodem*` on macOS, `/dev/ttyACM*` on Linux) — **no Zadig/WinUSB needed!** | `evo_usb.py` & WebSerial |
| Note on `navigator.usb` | `connectevo.ti.com` checks `typeof navigator.usb !== "undefined"` only as a Chromium feature-gate; **all actual calculator I/O uses `navigator.serial`!** | `main.js` + `ticonnect.min.js` |

### 7.2 Kermit Packet Framing & Encoding

- **Constants:** `SOH = 0x01`, `CR = 0x0D` (EOL), `QCTL = 0x23` (`'#'`), `REPT = 0x7E` (`'~'`).
- **Helpers:** `tochar(x) = x + 0x20`, `unchar(x) = x - 0x20`, `ctl(x) = x ^ 0x40`.
- **Short Packet** (`n = len(data) + 2 + check_type <= 94`):
  `SOH | tochar(n) | tochar(seq % 64) | type | data | block_check(body, check_type) | CR`
  where `body = [tochar(n), tochar(seq % 64), type] + data`.
- **Extended / Long Packet** (`n > 94`, up to `MAXLX = 2040`):
  `dlen = len(data) + check_type`
  `hdr = [tochar(0), tochar(seq % 64), type, tochar(dlen // 95), tochar(dlen % 95)]`
  `body = hdr + block_check(hdr, 1) + data`
  Packet: `SOH | body | block_check(body, check_type) | CR`.
- **Block Check Types (`check_type` negotiated in `S`/`Y` handshake; default `1`):**
  - Type `1` (1 byte): `s = sum(buf) & 0xFFFF; tochar((s + ((s >> 6) & 3)) & 0x3F)`.
  - Type `2` (2 bytes): `s = sum(buf) & 0xFFFF; [tochar((s >> 6) & 0x3F), tochar(s & 0x3F)]`.
  - Type `3` (3 bytes, CRC-16/KERMIT nibble-step `0x1081`):
    ```js
    let crc = 0;
    for (const b of buf) {
      let q = (crc ^ b) & 0x0F; crc = (crc >> 4) ^ (q * 0x1081);
      q = (crc ^ (b >> 4)) & 0x0F; crc = (crc >> 4) ^ (q * 0x1081);
    }
    // 3 chars: [tochar((crc >> 12) & 0x0F), tochar((crc >> 6) & 0x3F), tochar(crc & 0x3F)]
    ```
- **Data Payload Encoding (`D` packets):**
  - Byte escaping: if `(b & 0x7F) < 0x20 || (b & 0x7F) === 0x7F`, emit `[QCTL, b ^ 0x40]`; if `b === QCTL` or `b === REPT`, emit `[QCTL, b]`; otherwise emit `[b]`.
  - Repeat compression: runs of `3..94` identical bytes emit `[REPT, tochar(run), ...encoded_byte]`.
  - **Element-aligned chunking:** Never split a `D` packet mid-`#X` or mid-`~CX` sequence! Max chunk size: `min(2000, session.maxPacketLen - session.checkType - 8)`.
  - If peer negotiates 8th-bit quoting (`binary_quote` in `Y` byte 6, anything other than `'Y'`, `'N'`, or `0x20`), prefix bytes with bit 7 set by `binary_quote` before control-quoting `(b & 0x7F)`.

### 7.3 `S_INIT` Parameters & File Attributes (`A` Packet)

- **`S_INIT` (13 bytes, hex):** `7e 30 20 40 2d 23 59 31 7e 2e 22 35 4d`
  - `MAXL=94`, `TIME=16`, `NPAD=0`, `PADC=NUL`, `EOL=CR(0x0D)`, `QCTL='#'`, `QBIN='Y'`, `CHKT='1'`, `REPT='~'`, `CAPAS=0x0E` (long packets + sliding windows + attributes), `WINDO=2`, `MAXLX=2040`.
  - Update session parameters from the calculator's `Y` response to `S` (`rdata[5]=QCTL`, `rdata[6]=QBIN`, `rdata[7]=CHKT`, `rdata[8]=REPT`, `rdata[11..12]=MAXLX`).
- **Attribute Packet (`A`) encoding:**
  `attr(tag, val) = tag + tochar(len(val)) + val`
  Standard binary attributes for a payload of `rawLen` bytes:
  `'"' + tochar(2) + 'B8' + '1' + tochar(len(str(rawLen))) + str(rawLen) + '@' + tochar(0)`

### 7.4 Transfer Flows & `hh01/...` Resource URIs

#### A. Sending a Python Script or Evo Variable (`PUT`)
1. `seq=0`, `S`, `S_INIT` -> wait for `Y` (parse session params).
2. `seq=1`, `F`, URI bytes:
   - Python source (`type=15`): `hh01/xfr/var?name=<url_encoded_tokens>&type=15&memtarget=<0|1>&policy=1`
   - Generic `.8x*2` CBOR body: `hh01/xfr/var?memtarget=<0|1>&policy=1` (or include `name=...&type=...`).
   - Query params: `memtarget=0` (RAM) or `1` (Archive); `policy=1` (overwrite existing) or `0` (error `VE` if exists).
3. `seq=2`, `A`, `attrs(rawPayload.length)` -> wait for `Y`.
4. `seq=3..`, `D`, element-aligned Kermit-encoded chunks of **raw CBOR body (NO 2-byte file checksum trailer)** -> wait for `Y` after each packet (`seq = (seq + 1) & 63`).
5. Next `seq`, `Z`, `""` -> wait for `Y`.
6. Next `seq`, `B`, `""` -> wait for `Y`.

*(On `N` / NAK: flush pending bytes and retry same packet up to 3 times. On `E`: abort and decode 2-letter wire error code below.)*

#### B. Querying Calculator Info / Directory / Variable (`GET`)
1. Send request transaction: `S(S_INIT)` -> `F(url)` -> `A(attrs(1))` -> `D(0x68)` -> `Z()` -> `B()` (waiting for `Y` on each).
2. Immediately receive reverse Kermit stream from calculator:
   - Receive `S` -> reply `Y(rseq, rdata)` (and update session if needed).
   - Receive `F` -> reply `Y(rseq)`.
   - Receive `A` -> reply `Y(rseq)`.
   - Loop receive `D` -> reply `Y(rseq)`, append `rdata`; stop when `Z` received -> reply `Y(rseq)`.
   - Receive `B` -> reply `Y(rseq)`.
3. Kermit-decode concatenated `D` chunks -> CBOR bytes.

#### C. Verified `hh01/...` URI Endpoints

| Operation | Flow | Exact URI | Response Format |
|---|---|---|---|
| Device attributes (model, OS, total RAM/Flash, serial) | `GET` | `hh01/get/hh01/sys/attributes` | CBOR map (`product`, `pkg-version`, `bsp-version`, `total-ram`, `total-flash`, `id`) |
| Dynamic free memory & PTT status | `GET` | `hh01/get/hh01/inf/res?name=dynamicinfo` | CBOR map (`ram`, `archive`, `language`, `ptt`) |
| Directory listing | `GET` | `hh01/get/hh01/inf/res?name=directory&gotohome=1` | CBOR map `{data: [{tokName, dispName, type, size, mem}, ...]}` |
| Send variable / Python script | `PUT` | `hh01/xfr/var?name=<tok>&type=<t>&memtarget=<0\|1>&policy=<0\|1>` | `Y` / `E` |
| Download variable | `GET` | `hh01/get/hh01/xfr/var?name=<tok>&type=<t>` | Raw CBOR body (append 2-byte `evo_checksum` to save as `.8x*2`) |
| Delete variable | `PUT` (`b"\x00"`) | `hh01/del/var?name=<tok>&type=<t>` | `Y` / `E` |
| Screenshot (320×240 RGB565 LE) | `GET` | `hh01/get/hh01/sys/screen` | CBOR map `{data: <153600 B RGB565 LE>}` |
| Exit Press-to-Test | `PUT` (`b"x"`) | `hh01/xfr/var?policy=4` | `Y` / `E` |

#### D. Kermit `E`-Packet Two-Letter Error Codes (`XFR_RESULTTYPE`)

| Wire | Code | Meaning | Wire | Code | Meaning |
|---|---:|---|---|---:|---|
| `OK` | 0 | Success | `NV` | 13 | `VERSION_TOO_NEW` |
| `ER` | 1 | `UNKNOWN` | `VE` | 14 | `VAR_EXISTS` |
| `PM` | 2 | `PARAM` (bad name/target) | `DP` | 15 | `INVALID_DATA_PAYLOAD` |
| `NP` | 3 | `NOPORT` | `BZ` | 16 | `CALCULATOR_BUSY` |
| `NM` | 4 | `NOMEM` (storage full) | `LB` | 17 | `LOW_BATT` |
| `FL` | 5 | `FLASH` | `WT` | 18 | `WAIT_USER` |
| `IN` | 6 | `INVALID` | `OW` | 19 | `USER_OVERWRITE` |
| `NC` | 7 | `NOTFOUND_CLI` | `OA` | 20 | `USER_OVERWRITE_ALL` |
| `NF` | 8 | `NOTFOUND_SRV` | `OM` | 21 | `USER_OMIT` |
| `CN` | 9 | `CANCEL` | `QU` | 22 | `USER_QUIT` |
| `TO` | 10 | `TIMEOUT` | `NR` | 23 | `USER_NOT_IN_RECEIVE` |
| `DI` | 11 | `DISCONNECT` | `DR` | 24 | `DEFRAG_INITIATED` |
| `UN` | 12 | `UNSUPPORTED_REQUEST` | | | |

---

## 8. Tested Python Reference Implementation (Stdlib-Only, Python 3.11+)

Tested 9/9 byte-for-byte lossless round-trip on all 9 real hardware files, byte-exact against `HELLO.8xpy2` and `evo_usb.py`'s 109-byte `pyscript` test vector:

```python
import struct

MAX_EVO_PY_PAYLOAD = 65535  # Hard limit in TI Connect Evo ($234)


def evo_checksum(body: bytes) -> int:
    """16-bit TI-84 Evo trailer checksum (proven from TI Connect Evo $249/$285)."""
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


def verify_evo_checksum(raw: bytes) -> bool:
    return len(raw) >= 5 and evo_checksum(raw[:-2]) == ((raw[-2] << 8) | raw[-1])


def _cbor_head(major: int, n: int) -> bytes:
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


def cbor_uint(n: int) -> bytes:
    return _cbor_head(0, n)


def cbor_bytes(b: bytes) -> bytes:
    return _cbor_head(2, len(b)) + b


def cbor_text(s: str) -> bytes:
    raw = s.encode("utf-8")
    return _cbor_head(3, len(raw)) + raw


def encode_evo_name(name: str, *, allow_lowercase: bool = False, null_terminate: bool = True) -> bytes:
    if not (1 <= len(name) <= 8):
        raise ValueError(f"Evo name must be 1..8 chars: {name!r}")
    out = bytearray()
    for ch in name:
        if "A" <= ch <= "Z":
            word = 0xE800 + (ord(ch) - ord("A"))
        elif "a" <= ch <= "z":
            word = ord(ch) if allow_lowercase else (0xE800 + (ord(ch) - ord("a")))
        elif "0" <= ch <= "9":
            word = 0xE401 + (ord(ch) - ord("0"))
        elif ch == "_":
            word = 0xE400
        elif ch in ("θ", "Θ"):
            word = 0xE81A
        else:
            raise ValueError(f"Unsupported Evo name char: {ch!r}")
        out += struct.pack("<H", word)
    if null_terminate:
        out += b"\x00\x00"
    return bytes(out)


def decode_evo_name(raw: bytes) -> str:
    if len(raw) % 2:
        raise ValueError("Evo name byte length must be even")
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
            chars.append("θ")
        else:
            raise ValueError(f"Unknown name token 0x{w:04X}")
    return "".join(chars)


def url_encode_evo_name(name_bytes: bytes) -> str:
    parts = []
    for i in range(0, len(name_bytes), 2):
        w = name_bytes[i] | (name_bytes[i + 1] << 8)
        if w == 0:
            break
        parts.extend(f"%{b:02X}" for b in chr(w).encode("utf-8"))
    return "".join(parts)


def build_evo_python_source_payload(name: str, source: bytes | str) -> bytes:
    src = source.encode("utf-8") if isinstance(source, str) else bytes(source)
    if src.startswith(b"\xef\xbb\xbf"):
        src = src[3:]
    name_ascii = name.upper().encode("ascii")
    if not (1 <= len(name_ascii) <= 8) or not (65 <= name_ascii[0] <= 90):
        raise ValueError(f"Invalid TI-84 Evo Python script name: {name!r}")
    sec0 = struct.pack("<I", len(name_ascii) | (0 << 24)) + name_ascii + b"\x00"
    sec2 = struct.pack("<I", len(src) | (2 << 24)) + (src + b"\x00" if src else b"")
    total = 8 + len(sec0) + len(sec2)
    if total > MAX_EVO_PY_PAYLOAD:
        raise ValueError(f"Payload {total} B exceeds TI Connect Evo 65,535 B limit")
    return b"\x13\x01\x00\x00" + struct.pack("<I", total) + sec0 + sec2


def build_evo_python_cbor(
    name: str,
    source: bytes | str,
    *,
    include_flags: bool = False,
    flags: int = 1,
    null_terminate_name: bool = False,
) -> bytes:
    """Build type-15 CBOR body (without 2-byte checksum) for Kermit PUT."""
    payload = build_evo_python_source_payload(name, source)
    tok = encode_evo_name(name, null_terminate=null_terminate_name)
    out = bytearray(b"\xbf")
    out += cbor_text("metaData") + b"\xbf"
    out += cbor_text("type") + cbor_uint(15)
    out += cbor_text("version") + cbor_uint(1)
    if include_flags:
        out += cbor_text("flags") + cbor_uint(flags)
    out += cbor_text("name") + cbor_bytes(tok) + b"\xff"
    out += cbor_text("version") + cbor_uint(1)
    out += cbor_text("size") + cbor_uint(len(payload))
    out += cbor_text("data") + cbor_bytes(payload) + b"\xff"
    return bytes(out)


def build_evo_python_file(name: str, source: bytes | str, **kwargs) -> bytes:
    """Build on-disk `.8xpy2` file (CBOR body + 2-byte big-endian Evo checksum)."""
    body = build_evo_python_cbor(name, source, **kwargs)
    return body + struct.pack(">H", evo_checksum(body))
```

---

## 9. Swarm Integration Checklist & Open Caveats

### Actionable Requirements by Owner
- **`@sim-packager` (`tools/evo/pack_8xv.py`, `tools/evo/build_evo.py`, `dist/evo/`):**
  1. Replace legacy `**TI83F*` `.8xv` / `.b84` outputs with:
     - **Minified `.py` files** in `dist/evo/py/<VARNAME>.py` (e.g., `FLOWEVO.py`..`FEPKST.py`), every file verified `18 + len(name) + len(src) <= 65,535` B — **this is what users upload directly to `https://connectevo.ti.com/`!**
     - **`.8xpy2` files** in `dist/evo/8xpy2/<VARNAME>.8xpy2` (genuine type-15 Evo CBOR + 2-byte big-endian `evo_checksum`), verified by round-trip parser & `verify_evo_checksum()`.
     - **ZIP archives** (`FlowEvo-Core-py.zip`, `FlowEvo-Full-py.zip` containing the minified `.py` files for one-shot drag-and-drop into `connectevo.ti.com`, plus `.8xpy2` zips for `evo_usb.py` / WebTILP).
     - Update `dist/evo/manifest.json` & `dist/evo/embedded_bundle.js` with exact `.py` and `.8xpy2` sizes, payload sizes (all <= 65,535 B), and checksums.
- **`@web-installer` (`site_evo/`, `FLOWEVO.md`):**
  1. Replace legacy WebUSB DUSB (`0x0451:0xE008`) with **WebSerial (`navigator.serial`, `VID=0x0451, PID=0xE018`, 115200 8N1) + Kermit protocol** (Section 7):
     - Handshake `getAttributes` (`hh01/get/hh01/sys/attributes`) + `getDynamicInfo` (`hh01/get/hh01/inf/res?name=dynamicinfo`).
     - Send each module via `hh01/xfr/var?name=<url_encoded_tokens>&type=15&memtarget=<0|1>&policy=1` with the raw type-15 CBOR body (strip 2-byte trailer if reading `.8xpy2`, or build directly from minified `.py`).
     - Provide RAM (`memtarget=0`, Connect Evo default) vs Archive (`memtarget=1`) toggle (default RAM or auto-fallback to Archive on `NM`/`PM`/`DP`).
  2. Update manual transfer instructions & download buttons to **TI Connect™ Evo (`https://connectevo.ti.com/`)** with **minified `.py` files** (ZIP download -> unzip -> select all `.py` files -> drag into `connectevo.ti.com`), removing all legacy TI Connect CE / `.8xv` / `.b84` instructions!
- **`@math-verifier` & `@ui-web-verifier`:**
  1. Verify `evo_checksum` against the 9 hardware test vectors in Section 4.2, verify every built `.8xpy2` passes `verify_evo_checksum` + CBOR decode + Python AST parse, and verify every minified `.py` has `18 + len(name) + len(src) <= 65,535`.
  2. Verify mocked WebSerial Kermit handshake (`S`/`F`/`A`/`D`/`Z`/`B`, check types 1–3, `E` error decoding) and offline `file://` button flows.

### Honest Caveats / Undocumented Items Flagged
1. **`.8xg2` Group File Synthesis:** Exact `PURG` group record binary layout is not published in `connectevo.ti.com` or `tivars_lib_cpp`; therefore FlowEvo should distribute multi-file `.zip` archives of minified `.py` files (which `connectevo.ti.com` accepts in one multi-file drag-and-drop) rather than guessing `.8xg2` bytes.
2. **RAM vs Archive for Imported Python Source Modules (`type = 15`):** `connectevo.ti.com` classifies `type = 15` as `BOTH_RAM` with default `RAM` (`memtarget=0`), and `evo_usb.py` also defaults `.py` uploads to `memtarget=0` (RAM). Whether TI-84 Evo's Python interpreter resolves `import fecore` when `FECORE` is an archived type-15 source script (`memtarget=1`) vs RAM (`memtarget=0`) has not been physically hardware-tested in this session (archived type-18 `.8mp2` modules *are* proven importable from Archive). Recommended default: `memtarget=0` (RAM) for Core (361 KB < 512 KB RAM), with an explicit Archive toggle/fallback option for Full (494 KB).
3. **`.8mp2` Bytecode Compilation:** Producing `.8mp2` requires the exact **MicroPython 1.13 `mpy-cross -mcache-lookup-bc`** binary (not present in this Windows Python environment) and is incompatible with OS 7.0. Shipping minified `.py` + `.8xpy2` works universally across **both OS 7.0 and OS 7.1+**.
