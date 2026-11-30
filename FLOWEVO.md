# FlowEvo — Calculus on your TI-84 Evo

**FlowEvo** is a complete pure-Python rebuild of [FlowCE](README.md) engineered natively for **stock TI-Python** on the **TI-84 Evo** (156 MHz ARM Cortex CPU, 320×240 display with automatic `ti_draw` / `ti_plotlib` backend support, ~512 KB user RAM, ~3 MB Archive, OS 7.0 & 7.1+).

Type math the way it looks in a live 2D textbook editor. Get exact symbolic answers (`π²/6`, `sin(x) − x·cos(x) + C`, `x = 3i, −3i`), decimal approximations directly underneath, and step-by-step solutions matching textbook methods — all without jailbreaking or wiping your calculator.

---

## Why Stock TI-Python on TI-84 Evo Works Without a Jailbreak

| | **FlowCE (Older eZ80 Calculator)** | **FlowEvo (TI-84 Evo)** |
|---|---|---|
| **Runtime** | Compiled eZ80 native Flash App (Giac C/C++) | Pure MicroPython/CircuitPython-compatible Python on built-in stock TI-Python (156 MHz ARM) |
| **Jailbreak required?** | Yes — third-party jailbreak & custom installer | **No** — runs natively in stock TI-Python |
| **Memory wipe required?** | Yes — ~2.8 MB app erases apps & archived files | **No** — transfers modular type-15 Python scripts alongside your existing files |
| **Native file format** | Legacy eZ80 Flash App files (incompatible with Evo) | Minified `.py` (for **TI Connect Evo**) & native TI-84 Evo **`.8xpy2`** CBOR containers (type 15, subtype 1, 2-byte big-endian XOR checksum) |
| **Transfer tool & wire protocol** | Legacy desktop software | **TI Connect™ Evo (`https://connectevo.ti.com/`)** OR direct browser **WebSerial (`0451:E018`, 115200 8N1) + Kermit** (`site_evo/index.html`) |
| **Graphics compatibility** | Custom eZ80 LCD driver | `ti_draw` primary with automatic `ti_plotlib` fallback on units where `ti_draw` is absent |

Because every FlowEvo module uses only MicroPython/CircuitPython-safe stdlib (`math`, `random`, `time`, `sys`, `gc`) plus TI's built-in `ti_system` and `ti_draw`/`ti_plotlib` modules, and every minified `.py` fits well under TI Connect Evo's hard **65,535-byte** type-15 payload limit, TI-OS runs FlowEvo natively out of the box.

---

## Feature Overview

- **Strict FlowCE 320×240 Layout:** Exact FlowCE header bar (`RAD`/`DEG` indicator & title), scrollable 2D history with right-aligned textbook answers and muted decimal sub-lines, live 2D input box with command hint bar, and F1–F5 bottom softkey strip (`Alg | Calc | Trig | Sym | more`).
- **Dual Graphics Backend (`feui`):** Uses `ti_draw` when available and automatically falls back to `ti_plotlib` (`window(0, 319, 0, 239)`, inverted y-axis, crisp proportional bitmap fonts and geometry primitives) on stock TI-84 Evo units without `ti_draw`.
- **Live 2D Textbook Math Editor (`feedit`):**
  - `/` automatically wraps the preceding term into a 2D fraction numerator and moves the cursor to the denominator.
  - `^` opens a live exponent box; `√` opens a radical box; `math` opens labeled 2D templates (fractions, nth roots, indefinite & definite integrals, derivatives, limits, sums, and arbitrary-base `log_b(x)`).
  - Full TI key semantics: `(-)` unary minus, `2nd (-)` for `Ans`, leading `+`/`−`/`×`/`÷`/`^`/`x²` prepends `Ans`, `2nd enter` (`entry`) recalls previous inputs, `sto→` stores variables (`5 -> b`), and `F1`/`F2` actions wrap the current input (or `Ans` on an empty line).
- **Symbolic CAS Engine (`fecore`, `fecas`):**
  - Exact rational & radical arithmetic, E-notation beyond `10³⁸`, exact `log(8, 4) = 3/2`, exact trig values, `arccos` of decimals, and complex roots (`solve(x^2+9=0)` → `x = 3i, x = -3i`).
  - Univariate & multivariate factoring, expand, simplify, combine fractions, partial fractions, polynomial division (`quo`, `rem`), completing the square, equations, 2×2/3×3 linear systems, and inequalities in interval notation.
  - Calculus 1–2: derivatives (product, quotient, chain, implicit, higher-order), indefinite (`+ C`) & definite integrals (u-sub, integration by parts, partial fractions, trig powers & trig substitution), improper integrals (`diverges` detection), limits (factoring, conjugates, L'Hôpital, infinity, one-sided DNE checks), sums & series (geometric, telescoping, Basel `∑ 1/n² = π²/6`, power series), Taylor series with `O(xⁿ)`, and Riemann sums.
  - Press **`F4`** on an answer for **Other forms** (simplified, one fraction, factored, expanded, completed square, long division quotient + remainder, antiderivative derivative check, decimal).
  - Press **`▶`** after an answer for the **"What next?"** action row (`Factor`, `Solve = 0`, `Graph`, `Derivative`, `Integrate`, `Steps`, `Analyze`).
- **Textbook Step-by-Step Solver (`festep`):**
  - Press **`enter`** right after an answer to view worked steps with rule badges and expandable side substeps; press **`F4`** to switch alternate methods (e.g., Quadratic Formula vs. Factoring vs. Completing the Square; Long Division vs. Synthetic Division).
  - Covers FlowCE 3.0 factoring families (GCF, negative leading terms, 4-term grouping with rearrangement, `x²+bx+c`, `ax²+bx+c` ac-method, two-variable quadratics, difference of squares, perfect squares, sum/difference of cubes, multi-stage combinations, and `"Does not factor further"`), algebra equations/systems/inequalities, derivatives, integrals, limits, sums, and Taylor series.
- **Interactive 320×240 Graph Screen (`fegrph`):**
  - Plots functions `y = f(x)`, implicit conics `F(x, y) = 0`, parametric `(x(t), y(t))`, polar `r(θ)`, and ODE slope fields `y' = f(x, y)`.
  - Pan with arrows, zoom with `+`/`−` or `F2` Zoom menu, trace with `F1`, inspect labeled key points (zeros, local extrema, inflections), tangent/normal lines, osculating circle (`m` and `R`), shaded integral area, and interval max/min with `F3`, and view a value table with `F4`.
- **Calculus → Applications Worksheet Forms (`feapps`):**
  - Guided forms for **Area between curves** (blank bounds automatically solve curve intersections), **Volume (Washers)**, **Volume (Shells)**, **Arc length**, **Surface area**, and **Average value** — returning exact setup, exact/decimal answer, and full step-by-step derivation on `enter`.
- **`analyze(f)` One-Page Study (`fepkst`, `feapps`):**
  - Summarizes domain, intercepts, asymptotes, increasing/decreasing intervals, local extrema, concavity, and inflection points on a single scrollable screen.
- **Statistics & Probability (`fepkst`, `feapps`):**
  - Editable X/Y data table, 5-number summary + visual 320×240 box plot, scatter plot + curve fits (`lin`, `quad`, `exp`, `pow`, `ln`) with `r` and `r²`, and Normal, Student-t, Chi-square, Binomial, and Poisson calculators with shaded distribution curves and hypothesis tests.
- **Nine FlowCE Color Themes (`feui`, `feapps`):**
  - **Paper**, **Night**, **Sand**, **Mint**, **Arctic**, **Ember**, **Rose**, **Grape**, and **Forest** — selectable in `more` → **Themes** via a 3×3 live-preview grid.
- **FlowEvo 3.0 Modular Add-On Packs:**
  - Optional packs (`FEPKSR`, `FEPKVC`, `FEPKDE`, `FEPKST`) register dynamically at startup via `try/except ImportError`. Omitting any pack saves RAM and storage while FlowEvo degrades gracefully with clear notices.

---

## Installing FlowEvo on a TI-84 Evo

### Option 1: Direct USB-C Install via Browser WebSerial + Kermit (Recommended)

FlowEvo's web installer (`site_evo/index.html`) speaks TI-84 Evo's native **WebSerial (`navigator.serial`, VID `0x0451`, PID `0xE018`, 115200 8N1) + Kermit** protocol directly over standard USB CDC-ACM (no Zadig or custom USB driver needed on Windows 10/11, macOS, or Linux!).

Because Chrome and Edge require a secure origin (`http://127.0.0.1` / `localhost` or `https://`) for WebSerial:

1. **Launch the local server** (one click on Windows or one command anywhere):
   - **Windows:** Double-click **`serve_site.bat`** in the repository root.
   - **Any OS:** Run:
     ```bash
     python -B tools/evo/serve_site.py
     ```
   This starts `http://127.0.0.1:8765/` and opens `site_evo/index.html` in your browser automatically.
2. Pick your optional add-on packs in the **Modular Pack Picker** (Core alone is ~363 KB; Full with all 4 packs is ~497 KB).
3. Plug in your TI-84 Evo using a **USB-C data cable**, turn it on (home screen), and close `connectevo.ti.com` if open in another tab.
4. Click **Connect TI-84 Evo**, confirm memory target (`memtarget=0` RAM is default matching TI Connect Evo; optional `memtarget=1` Archive toggle available), and click **Install FlowEvo**.

### Option 2: TI Connect™ Evo (`https://connectevo.ti.com/`) — Works 100% Offline Even on `file://`

`site_evo/index.html` uses classic non-module scripts plus an embedded offline bundle (`site_evo/files/embedded_bundle.js`), so opening `site_evo/index.html` directly via `file://` works completely offline with every pack toggle and download button functional!

1. Open **`site_evo/index.html`** (either via `serve_site.bat` or directly via `file://`), choose your packs, and click **Download minified `.py` scripts (.zip) — for TI Connect Evo** (or grab a prebuilt ZIP from `dist/evo/` or `site_evo/files/`: `FlowEvo-Full-py.zip` / `FlowEvo-Core-py.zip`).
2. Unzip the downloaded archive — every `.py` file inside is already minified under TI Connect Evo's **65,535-byte** type-15 limit (`<= 61.6 KB`).
3. Open **[TI Connect™ Evo (https://connectevo.ti.com/)](https://connectevo.ti.com/)** in Chrome or Edge, connect your TI-84 Evo via USB-C, and drag all extracted `.py` files into TI Connect Evo in one batch. (TI Connect Evo automatically converts each `.py` into a native type-15 TI-84 Evo Python script.)
4. For CLI / third-party tools (`evo_usb.py`, WebTILP), click **Download `.8xpy2` containers (.zip)** (or use `FlowEvo-Full-8xpy2.zip` / `FlowEvo-Core-8xpy2.zip`).

### Launching on the Calculator (3 Steps)

1. Press **`Home`** and open **Python**.
2. Select **`FLOWEVO`** from your script list.
3. Press **`Run`** (`F4` or `enter`).

> **Note for Linux WebSerial users:** add your user to `dialout` (`sudo usermod -aG dialout $USER`) or add a udev rule in `/etc/udev/rules.d/69-ti-evo.rules`:
> ```udev
> SUBSYSTEM=="tty", ATTRS{idVendor}=="0451", ATTRS{idProduct}=="e018", TAG+="uaccess"
> ```
> Then reload udev (`sudo udevadm control --reload-rules`) and replug USB-C.

---

## Running the Desktop Simulator

FlowEvo includes a full desktop TI-84 Evo Python simulator (`sim/evo_sim.py`) mocking `ti_draw`, `ti_system`, and `ti_plotlib` over a pixel-accurate 320×240 Pillow framebuffer and a 2× (640×480) Tkinter GUI with clickable calculator keys and PC keyboard bindings.

```bash
# Launch the interactive GUI desktop simulator
python -B sim/evo_sim.py

# Run headless drawing & key-queue smoke check
python -B sim/evo_sim.py --headless-check

# Capture a headless PNG screenshot from scripted keys
python -B sim/evo_sim.py --screenshot out.png --keys "x,^,2,+,1,enter" --scale 2
```

> Always pass `-B` (`PYTHONDONTWRITEBYTECODE=1`) to avoid writing `.pyc` files into the repository or SMB workspace.

---

## Building TI-84 Evo `.8xpy2` Containers, Minified `.py` & Offline Bundles

The pure-Python packager (`tools/evo/build_evo.py` & `tools/evo/pack_8xv.py`, implementing the verified specification in [`tools/evo/EVO_FORMAT_SPEC.md`](tools/evo/EVO_FORMAT_SPEC.md)) validates every `evo/*.py` filename (`<=8` lowercase alphanumeric characters), minifies Python source safely (verified with `ast.parse` and `18 + len(name) + len(src) <= 65,535` B), builds genuine TI-84 Evo type-15 CBOR `.8xpy2` containers with the exact 2-byte big-endian XOR checksum, generates ZIP bundles, builds `manifest.json`, and emits `embedded_bundle.js` for offline `file://` operation.

```bash
python -B tools/evo/build_evo.py
```

Build outputs under `dist/evo/` (and mirrored into `site_evo/files/`):
- `dist/evo/py/<VARNAME>.py` — Minified Python scripts (`<= 61.6 KB` each) ready for direct drag-and-drop upload into **TI Connect Evo (`https://connectevo.ti.com/`)**
- `dist/evo/8xpy2/<VARNAME>.8xpy2` — Verified TI-84 Evo type-15 CBOR containers with 2-byte big-endian `evo_checksum`
- `dist/evo/FlowEvo-Core-py.zip` & `dist/evo/FlowEvo-Full-py.zip` — Minified `.py` ZIP archives for TI Connect Evo
- `dist/evo/FlowEvo-Core-8xpy2.zip` & `dist/evo/FlowEvo-Full-8xpy2.zip` — `.8xpy2` CBOR ZIP archives for `evo_usb.py` / WebTILP
- `dist/evo/manifest.json` — Exact module sizes, payloads, checksums, and transport metadata
- `dist/evo/embedded_bundle.js` — Classic non-module JS bundle (`window.FLOWEVO_BUNDLE_DATA`) enabling 100% offline `file://` operation in `site_evo/index.html`

---

## Running Automated Tests

FlowEvo has two comprehensive verification suites:

```bash
# 1. CAS math, textbook steps, modular packs, CircuitPython audit, ti_plotlib fallback & .8xpy2/checksum verification
python -B tests/evo/test_cas_and_steps.py

# 2. End-to-end UI screens, 2D editor, headless simulator screenshots, offline file:// DOM & WebSerial/Kermit audit
python -B tests/evo/test_ui_and_web.py
```

---

## Keyboard Shortcuts

| Calculator Key | Desktop Simulator (`evo_sim.py`) | Action in FlowEvo |
|---|---|---|
| `F1` – `F5` | `F1` – `F5` | Softkey menus: **Alg**, **Calc**, **Trig**, **Sym**, **more** (context-sensitive in Graph & Steps screens) |
| `▲` / `▼` / `◀` / `▶` | Arrow keys | Navigate 2D boxes; on top-level line: `▲` History, `▼` Search catalog; after answer: `▶` What next? |
| `enter` | `Enter` | Evaluate expression; on empty line right after an answer: open **Step-by-Step** screen |
| `F4` (on answer / steps) | `F4` | Cycle **Other forms** on Home screen, or toggle **Alternate method** on Steps screen |
| `math` | `Tab` | Open 2D templates (`frac`, `√`, `nthroot`, `∫`, definite `∫`, `d/dx`, `lim`, `∑`, `0: log_b`) |
| `mode` | `Ctrl+M` | Open Settings (Simplify answers, RAD/DEG angle mode, Installed packs, Shortcuts, About) |
| `clear` | `Esc` | Clear current input line (or clear answer on empty line); exit popup/subscreen |
| `del` | `Backspace` / `Delete` | Delete character or unwrap 2D template cleanly |
| `(-)` | `_` (underscore) | Unary minus sign (`-`) |
| `2nd (-)` (`Ans`) | `F7` | Insert last answer (`Ans`) |
| `2nd enter` (`entry`) | `F6` | Cycle previous input lines |
| `2nd` / `alpha` | `F8` / `F9` | Secondary / Alpha modifier keys |
| `/` and `^` | `/` and `^` | Auto-wrap preceding term into 2D fraction / open 2D exponent box |
| `sto→` | Keypad `sto→` | Insert variable assignment (`->`) |
| `2nd mode` (`quit`) | Keypad `quit` | Quit FlowEvo cleanly |
| — | `Ctrl+S` / `Ctrl+R` | Save 2× PNG screenshot / Reset simulator |

---

## Module Architecture

Every calculator module under `evo/` uses a filename of **at most 8 lowercase alphanumeric characters** (no underscores) so it maps 1:1 to a TI-84 Evo type-15 Python module name (`1..8` chars, starting with `A-Z`) and Python `import` name on TI-Python.

### Core Modules (Always Installed — 17 small overlay modules, every file <= 27.7 KB minified)

To stay comfortably inside the TI-84 Evo's constrained MicroPython heap (~124 KB runtime heap) without `MemoryError`, FlowEvo splits its core into small (`<= 28 KB` minified) on-demand overlay modules, packs bitmap fonts, themes, hints, and catalog data into flat binary/string tables, stores `Ans`/variables as plain strings (zero AST retention), and automatically evicts inactive engines via `sys.modules` + `gc.collect()` (with automatic low-memory UI swap and `MemoryError` retry). At startup, only `FLOWEVO`, `FEUI`, and `FEEDIT` load.

| Source File | TI-84 Evo Module | Minified `.py` | `.8xpy2` | Responsibility |
|---|---|---:|---:|---|
| `evo/flowevo.py` | `FLOWEVO` | 25,546 B | 25,646 B | Entry point (`main()`), `FlowEvoApp` controller, overlay memory manager, Home screen |
| `evo/feui.py` | `FEUI` | 22,658 B | 22,749 B | 320×240 graphics (`ti_draw` + `ti_plotlib` fallback), packed binary fonts, 9 lazy themes, key normalization |
| `evo/fe2d.py` | `FE2D` | 15,053 B | 15,144 B | 2D textbook math typesetter & renderer (lazy-loaded by `feui`) |
| `evo/feedit.py` | `FEEDIT` | 25,770 B | 25,867 B | Live 2D textbook `MathEditor`, template boxes, and packed command hints |
| `evo/fecore.py` | `FECORE` | 27,440 B | 27,537 B | Symbolic AST, exact rational/radical math, canonical constructors, basic calls |
| `evo/feparse.py` | `FEPARSE` | 27,690 B | 27,790 B | Expression lexer/parser, `to_str`, `eval_complex`, `eval_num_ast`, `approx_str`, `to_2d`, poly utils |
| `evo/fecas.py` | `FECAS` | 15,647 B | 15,741 B | Thin CAS router (`eval_cas`), F4 alternate forms, and lazy per-command pack loader |
| `evo/fealg.py` | `FEALG` | 25,121 B | 25,215 B | Algebra CAS engine (expand, simplify, factor, partfrac, quo/rem, solve, systems, inequalities) |
| `evo/fecalc.py` | `FECALC` | 24,419 B | 24,516 B | Calculus CAS engine (derivatives, indefinite/definite integrals, limits, sums, Taylor, Riemann) |
| `evo/festep.py` | `FESTEP` | 15,205 B | 15,302 B | Step-by-step solver router (`explain_steps`) and shared polynomial/exact utilities |
| `evo/festalg.py` | `FESTALG` | 25,106 B | 25,206 B | Factoring, polynomial division, equation, system & inequality step solvers |
| `evo/festcal.py` | `FESTCAL` | 21,801 B | 21,901 B | Derivative, integral, limit, sum & Taylor step solvers |
| `evo/fegrph.py` | `FEGRPH` | 25,362 B | 25,459 B | Core interactive 320×240 graph screen (uses `feparse` directly, zero top-level `fecas`) |
| `evo/fegrx.py` | `FEGRX` | 21,488 B | 21,582 B | Extended graph modes, key points, area/minmax, value table & menu overlays |
| `evo/feapps.py` | `FEAPPS` | 24,549 B | 24,646 B | Lightweight overlays: F1–F5 popovers, History, packed Catalog, Themes & Mode |
| `evo/feappc.py` | `FEAPPC` | 18,799 B | 18,896 B | Steps viewer, Calculus Applications forms & `analyze(f)` screen |
| `evo/feappp.py` | `FEAPPP` | 17,601 B | 17,698 B | Statistics & Probability screens (lazy-loaded on demand) |

### Optional Modular Packs (133,449 B total `.8xpy2` / 133,061 B minified `.py`)

| Pack ID | Source File | TI-84 Evo Module | Minified `.py` | `.8xpy2` | Capabilities |
|---|---|---|---:|---:|---|
| `series` | `evo/fepksr.py` | `FEPKSR` | 30,965 B | 31,062 B | Convergence tests, interval of convergence, Taylor series in sigma notation, sequences & recurrences |
| `vectors` | `evo/fepkvc.py` | `FEPKVC` | 30,544 B | 30,641 B | Dot/cross products, projections, 3D lines & planes, space curves `r(t)`, arc length, curvature, gradients, multiple integrals |
| `diffeq` | `evo/fepkde.py` | `FEPKDE` | 29,312 B | 29,409 B | Separable, 1st-order linear, and 2nd-order constant-coefficient ODEs, IVPs, and `slope_at` for slope fields |
| `stats` | `evo/fepkst.py` | `FEPKST` | 42,240 B | 42,337 B | `analyze_func` curve analysis, 5-number summaries, regressions (`lin`/`quad`/`exp`/`pow`/`ln` + `r²`), Normal/t/χ²/Binomial/Poisson & tests |

### Shared `spec2d` Contract & MicroPython/CircuitPython Rules

- All symbolic, step, editor, and rendering modules exchange lightweight tuple trees (`spec2d`): `('sym', s)`, `('num', s)`, `('op', s)`, `('row', [...])`, `('paren', x)`, `('frac', n, d)`, `('pow', b, e)`, `('sub', b, s)`, `('sqrt', r, idx)`, `('abs', x)`, `('int', body, var, lo, hi)`, `('sum', body, var, lo, hi)`, `('lim', body, var, target, dir)`, `('deriv', body, var, order)`, `('logb', b, arg)`, `('mat', rows)`, `('box', label, inner, focused)`, and `('caret',)`.
- Files inside `evo/*.py` import **only** stock TI-Python stdlib (`math`, `random`, `time`, `sys`, `gc`), `ti_draw`, `ti_plotlib`, `ti_system`, and sibling `fe*` modules — never CPython-only modules such as `re`, `typing`, `dataclasses`, `collections`, `itertools`, `functools`, or `json`.

### Supporting Files & Directories

- `sim/` — Desktop TI-84 Evo simulator (`ti_draw.py`, `ti_system.py`, `ti_plotlib.py`, `evo_sim.py`).
- `tools/evo/` — TI-84 Evo format spec (`EVO_FORMAT_SPEC.md`), `.8xpy2` + minified `.py` packager (`pack_8xv.py`, `build_evo.py`), and local WebSerial server (`serve_site.py`).
- `serve_site.bat` — Windows one-click launcher for `http://127.0.0.1:8765/`.
- `site_evo/` — Self-contained WebSerial + offline `file://` TI Connect Evo installer (`index.html`, `style.css`, `dusb_evo.js`, `installer_evo.js`, `icon.svg`, `files/`).
- `tests/evo/` — Automated math/packager tests (`test_cas_and_steps.py`) and UI/simulator/web tests (`test_ui_and_web.py`).

---

## Credits & License

FlowEvo builds on the design and math UX of **FlowCE** by Tommy Bell (and upstream KhiCAS / DeltaCE inspirations), rebuilt from scratch in pure Python for stock TI-Python on the TI-84 Evo. TI-84 Evo CBOR container & Kermit serial protocol details are documented in [`tools/evo/EVO_FORMAT_SPEC.md`](tools/evo/EVO_FORMAT_SPEC.md).

Licensed under the **GNU General Public License v3.0 or later** ([LICENSE](LICENSE)). Not affiliated with Texas Instruments; TI-84 Evo and TI Connect Evo are trademarks of Texas Instruments.
