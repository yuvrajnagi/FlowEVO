"""Desktop TI-84 Evo Python Simulator & Headless Verification Harness for FlowEvo.

Headless API (no GUI / tkinter required):
    from sim import evo_sim
    evo_sim.reset_sim()
    evo_sim.push_keys(['x', '^', '2', 'enter'])
    img = evo_sim.get_framebuffer_image()
    evo_sim.save_screenshot('out.png', scale=2)
    result = evo_sim.run_headless_script([
        {'keys': ['x', '/', '2', 'enter'], 'capture': 'home.png'},
    ], scale=2)

Interactive GUI:
    python -B sim/evo_sim.py
"""

import argparse
import os
import sys
import threading
import time
import traceback
from PIL import Image

_SIM_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(_SIM_DIR)
_EVO_DIR = os.path.join(_REPO_ROOT, "evo")


_CACHED_MODS = None


def ensure_paths():
    """Ensure `sim/` and `evo/` are on `sys.path` and unify `ti_*` module aliases."""
    global _CACHED_MODS
    if _SIM_DIR not in sys.path:
        sys.path.insert(0, _SIM_DIR)
    if _EVO_DIR not in sys.path:
        sys.path.insert(1, _EVO_DIR)

    if _CACHED_MODS is not None:
        return _CACHED_MODS

    # Unify `ti_draw` / `sim.ti_draw` etc. one-by-one BEFORE loading dependents so
    # all callers share one framebuffer & key queue regardless of import style.
    if __package__:
        from . import ti_draw as _td
        sys.modules["ti_draw"] = _td
        sys.modules[__package__ + ".ti_draw"] = _td

        from . import ti_system as _ts
        sys.modules["ti_system"] = _ts
        sys.modules[__package__ + ".ti_system"] = _ts

        from . import ti_plotlib as _tp
        sys.modules["ti_plotlib"] = _tp
        sys.modules[__package__ + ".ti_plotlib"] = _tp
    else:
        import ti_draw as _td
        sys.modules["ti_draw"] = _td
        if "sim" in sys.modules:
            sys.modules["sim.ti_draw"] = _td

        import ti_system as _ts
        sys.modules["ti_system"] = _ts
        if "sim" in sys.modules:
            sys.modules["sim.ti_system"] = _ts

        import ti_plotlib as _tp
        sys.modules["ti_plotlib"] = _tp
        if "sim" in sys.modules:
            sys.modules["sim.ti_plotlib"] = _tp
    _CACHED_MODS = (_td, _ts, _tp)
    return _CACHED_MODS


ti_draw, ti_system, ti_plotlib = ensure_paths()


# --- Headless Test Harness API ---

def reset_sim(headless=True):
    """Reset simulator display, key queue, variables, and plotlib state."""
    ti_draw.reset()
    ti_system.reset(headless=headless)
    ti_plotlib.reset()


def push_keys(keys):
    """Enqueue a sequence of canonical key tokens (or a single key) into `ti_system`."""
    ti_system.push_keys(keys)


def get_framebuffer_image():
    """Return the current 320x240 RGB PIL.Image copy of the TI-84 Evo screen."""
    return ti_draw.get_framebuffer_image()


def save_screenshot(path, scale=1):
    """Save the current framebuffer as a crisp PNG (scale=1 -> 320x240, scale=2 -> 640x480)."""
    img = get_framebuffer_image()
    s = max(1, int(scale))
    if s > 1:
        resample = getattr(Image, "Resampling", Image).NEAREST
        img = img.resize((img.width * s, img.height * s), resample=resample)
    out_path = os.path.abspath(str(path))
    parent = os.path.dirname(out_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    img.save(out_path, format="PNG")
    return out_path


def keys_for_text(text):
    """Convert an ASCII expression string into canonical FlowEvo key tokens."""
    mapping = {
        "(": "lparen",
        ")": "rparen",
        ",": "comma",
        " ": None,
    }
    out = []
    for ch in str(text):
        if ch in mapping:
            tok = mapping[ch]
            if tok is not None:
                out.append(tok)
        elif ch.isalpha():
            out.append(ch.lower())
        else:
            out.append(ch)
    return out


def _normalize_step(step):
    if isinstance(step, str):
        return {"keys": [step], "capture": None, "scale": None, "label": step, "callback": None}
    if isinstance(step, (tuple, list)):
        if len(step) == 2 and not isinstance(step[0], str):
            keys, cap = step
            return {"keys": list(keys), "capture": cap, "scale": None, "label": None, "callback": None}
        if len(step) == 2 and (step[1] is None or (isinstance(step[1], str) and step[1].lower().endswith(".png"))):
            keys = [step[0]] if isinstance(step[0], str) else list(step[0])
            return {"keys": keys, "capture": step[1], "scale": None, "label": None, "callback": None}
        return {"keys": list(step), "capture": None, "scale": None, "label": None, "callback": None}
    if isinstance(step, dict):
        keys = step.get("keys", [])
        if isinstance(keys, str):
            keys = [keys]
        elif keys is None:
            keys = []
        else:
            keys = list(keys)
        if "text" in step and step["text"]:
            keys = keys_for_text(step["text"]) + keys
        cap = step.get("capture") or step.get("screenshot") or step.get("save")
        return {
            "keys": keys,
            "capture": cap,
            "scale": step.get("scale"),
            "label": step.get("label"),
            "callback": step.get("callback"),
        }
    raise TypeError("Unsupported headless step format: %r" % (type(step),))


def _flush_render(app):
    if hasattr(app, "render") and callable(app.render):
        app.render()
    ti_draw.paint_buffer()


def run_headless_script(key_steps_and_captures, app=None, scale=1, reset=True):
    """Drive `FlowEvoApp` headlessly through scripted key steps and capture PNG screenshots.

    Each element of `key_steps_and_captures` can be:
      - dict: `{"keys": [...], "text": "...", "capture": "path.png", "scale": 2, "label": "...", "callback": fn}`
      - 2-tuple: `(keys_list, capture_path_or_None)`
      - str: single key token

    Returns:
      `{"app": app, "captures": [{"label": ..., "path": ..., "image": PIL.Image}, ...],
        "paths": [...], "last_image": PIL.Image}`
    """
    ensure_paths()
    if reset:
        reset_sim(headless=True)
    else:
        ti_system.set_headless(True)

    if app is None:
        import flowevo
        app = flowevo.FlowEvoApp()

    _flush_render(app)
    captures = []
    paths = []

    for idx, raw_step in enumerate(key_steps_and_captures):
        step = _normalize_step(raw_step)
        exited = False
        for key in step["keys"]:
            try:
                if hasattr(app, "step_key") and callable(app.step_key):
                    res = app.step_key(key)
                    if res is False:
                        exited = True
                        break
                elif hasattr(app, "handle_key") and callable(app.handle_key):
                    res = app.handle_key(key)
                    if res is False:
                        exited = True
                        break
                else:
                    push_keys([key])
            except SystemExit:
                exited = True
                break

        _flush_render(app)
        img = get_framebuffer_image()
        saved_path = None
        if step["capture"]:
            st_scale = step["scale"] if step["scale"] is not None else scale
            saved_path = save_screenshot(step["capture"], scale=st_scale)
            paths.append(saved_path)

        if step["callback"] is not None:
            step["callback"](app, img)

        captures.append({
            "index": idx,
            "label": step["label"] or ("step_%d" % idx),
            "path": saved_path,
            "image": img,
        })
        if exited:
            break

    last_img = captures[-1]["image"] if captures else get_framebuffer_image()
    return {
        "app": app,
        "captures": captures,
        "paths": paths,
        "last_image": last_img,
    }


def run_wait_key_script(entry_fn, keys, capture_path=None, scale=1, reset=True):
    """Run any blocking `ti_system.wait_key()` entry function headlessly over `keys`."""
    ensure_paths()
    if reset:
        reset_sim(headless=True)
    else:
        ti_system.set_headless(True)
    ti_system.set_stop_on_empty(True)
    push_keys(keys)
    try:
        entry_fn()
    except (ti_system.HeadlessQueueEmpty, SystemExit):
        pass
    finally:
        ti_system.set_stop_on_empty(False)
    ti_draw.paint_buffer()
    img = get_framebuffer_image()
    saved = save_screenshot(capture_path, scale=scale) if capture_path else None
    return {"image": img, "path": saved}


# --- Fallback splash when evo/flowevo.py is not yet present ---

def _run_placeholder_splash():
    ti_draw.use_buffer()
    ti_draw.clear(247, 248, 250)
    ti_draw.set_color(15, 118, 110)
    ti_draw.fill_rect(0, 0, 320, 22)
    ti_draw.set_color(255, 255, 255)
    ti_draw.draw_text(8, 5, "FlowEvo  TI-84 Evo Simulator")
    ti_draw.set_color(30, 41, 59)
    ti_draw.draw_text(16, 48, "Waiting for evo/flowevo.py...")
    ti_draw.set_color(100, 116, 139)
    ti_draw.draw_text(16, 72, "Press keys below to test input queue.")
    last_key = ""
    while True:
        ti_draw.set_color(247, 248, 250)
        ti_draw.fill_rect(16, 100, 288, 24)
        ti_draw.set_color(15, 118, 110)
        ti_draw.draw_text(16, 104, "Last key: " + (last_key or "(none)"))
        # Softkey strip
        ti_draw.set_color(235, 238, 242)
        ti_draw.fill_rect(0, 222, 320, 18)
        labels = ["Alg", "Calc", "Trig", "Sym", "more"]
        for i, lbl in enumerate(labels):
            x = i * 64
            ti_draw.set_color(200, 206, 214)
            ti_draw.draw_rect(x, 222, 64, 18)
            ti_draw.set_color(30, 41, 59)
            ti_draw.draw_text(x + 14, 225, lbl)
        ti_draw.paint_buffer()
        k = ti_system.wait_key()
        last_key = str(k)


# --- Interactive Tkinter TI-84 Evo Desktop Simulator ---

def launch_gui():
    """Launch the interactive 2x (640x480) Tkinter TI-84 Evo desktop simulator."""
    import tkinter as tk
    from tkinter import filedialog
    from PIL import ImageTk

    ensure_paths()
    reset_sim(headless=False)

    root = tk.Tk()
    root.title("FlowEvo — TI-84 Evo Desktop Simulator")
    root.configure(bg="#181c24")
    root.resizable(False, False)

    SCALE = 2
    CANVAS_W = ti_draw.SCREEN_W * SCALE
    CANVAS_H = ti_draw.SCREEN_H * SCALE
    resample_nearest = getattr(Image, "Resampling", Image).NEAREST

    state = {
        "photo": None,
        "dirty": True,
        "worker": None,
        "closing": False,
        "shot_count": 0,
    }

    # --- Top bar ---
    top = tk.Frame(root, bg="#181c24", padx=12, pady=8)
    top.pack(fill="x")

    tk.Label(
        top,
        text="TI-84 Evo",
        fg="#2dd4bf",
        bg="#181c24",
        font=("Segoe UI", 12, "bold"),
    ).pack(side="left")

    tk.Label(
        top,
        text="  FlowEvo Python Simulator (320×240 @ 2×)",
        fg="#94a3b8",
        bg="#181c24",
        font=("Segoe UI", 9),
    ).pack(side="left")

    status_var = tk.StringVar(value="Ready")
    tk.Label(
        top,
        textvariable=status_var,
        fg="#cbd5e1",
        bg="#181c24",
        font=("Consolas", 9),
    ).pack(side="right", padx=(8, 0))

    def on_save_screenshot(_event=None):
        state["shot_count"] += 1
        default_name = "flowevo_%s_%02d.png" % (time.strftime("%Y%m%d_%H%M%S"), state["shot_count"])
        path = filedialog.asksaveasfilename(
            parent=root,
            title="Save TI-84 Evo Screenshot",
            initialfile=default_name,
            defaultextension=".png",
            filetypes=[("PNG Image", "*.png")],
        )
        if path:
            save_screenshot(path, scale=SCALE)
            status_var.set("Saved: " + os.path.basename(path))

    def send_key(token):
        status_var.set("Key: " + str(token))
        ti_system.push_key(token)

    def start_worker():
        def _target():
            try:
                import flowevo
                if hasattr(flowevo, "main") and callable(flowevo.main):
                    flowevo.main()
                else:
                    _run_placeholder_splash()
            except ti_system.SimulatorAbort:
                return
            except ImportError:
                try:
                    _run_placeholder_splash()
                except ti_system.SimulatorAbort:
                    return
            except Exception as exc:
                tb = traceback.format_exc()
                sys.stderr.write(tb + "\n")
                ti_draw.clear(30, 15, 20)
                ti_draw.set_color(248, 113, 113)
                ti_draw.draw_text(8, 10, "FlowEvo runtime error:")
                ti_draw.set_color(241, 245, 249)
                y = 28
                for line in str(exc).splitlines()[:10]:
                    ti_draw.draw_text(8, y, line[:48])
                    y += 14
                ti_draw.paint_buffer()

        t = threading.Thread(target=_target, daemon=True, name="flowevo-app")
        state["worker"] = t
        t.start()

    def on_reset(_event=None):
        ti_system.abort()
        if state["worker"] is not None and state["worker"].is_alive():
            state["worker"].join(timeout=0.3)
        reset_sim(headless=False)
        status_var.set("Reset")
        start_worker()

    btn_style = {
        "bg": "#262d3d",
        "fg": "#e2e8f0",
        "activebackground": "#334155",
        "activeforeground": "#ffffff",
        "relief": "flat",
        "bd": 0,
        "padx": 10,
        "pady": 4,
        "font": ("Segoe UI", 9, "bold"),
        "cursor": "hand2",
    }
    tk.Button(top, text="Save Screenshot", command=on_save_screenshot, **btn_style).pack(side="right", padx=4)
    tk.Button(top, text="Reset", command=on_reset, **btn_style).pack(side="right", padx=4)

    # --- Screen bezel + 640x480 canvas ---
    bezel = tk.Frame(root, bg="#0b0f17", padx=10, pady=10, highlightbackground="#334155", highlightthickness=1)
    bezel.pack(padx=14, pady=(0, 8))

    canvas = tk.Canvas(bezel, width=CANVAS_W, height=CANVAS_H, bg="#000000", highlightthickness=0)
    canvas.pack()
    canvas_img_id = canvas.create_image(0, 0, anchor="nw")

    def refresh_canvas():
        if state["closing"]:
            return
        if state["dirty"]:
            state["dirty"] = False
            img = ti_draw.get_framebuffer_image().resize((CANVAS_W, CANVAS_H), resample=resample_nearest)
            photo = ImageTk.PhotoImage(img)
            state["photo"] = photo
            canvas.itemconfig(canvas_img_id, image=photo)
        root.after(20, refresh_canvas)

    def on_fb_flush():
        state["dirty"] = True

    ti_draw.set_flush_callback(on_fb_flush)

    # --- Calculator Keypad ---
    pad = tk.Frame(root, bg="#181c24", padx=14, pady=6)
    pad.pack(fill="x")

    # Softkey row (F1-F5 aligned directly under screen)
    f_row = tk.Frame(pad, bg="#181c24")
    f_row.pack(fill="x", pady=(0, 8))
    softkeys = [
        ("F1  y=", "f1"),
        ("F2  win", "f2"),
        ("F3  zoom", "f3"),
        ("F4  trace", "f4"),
        ("F5  graph", "f5"),
    ]
    for i, (label, tok) in enumerate(softkeys):
        f_row.columnconfigure(i, weight=1)
        tk.Button(
            f_row,
            text=label,
            command=lambda t=tok: send_key(t),
            bg="#0f766e",
            fg="#f8fafc",
            activebackground="#14b8a6",
            activeforeground="#ffffff",
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            pady=5,
            cursor="hand2",
        ).grid(row=0, column=i, sticky="ew", padx=3)

    # Main keypad grid (left: calculator keys, right: D-pad + quick ops)
    body = tk.Frame(pad, bg="#181c24")
    body.pack(fill="x")

    left_grid = tk.Frame(body, bg="#181c24")
    left_grid.pack(side="left", fill="both", expand=True)

    # Key color themes
    C_DARK = ("#252c3b", "#e2e8f0")
    C_NUM = ("#333c4f", "#f8fafc")
    C_BLUE = ("#2563eb", "#ffffff")
    C_GREEN = ("#16a34a", "#ffffff")
    C_OP = ("#1e293b", "#38bdf8")
    C_ENTER = ("#0d9488", "#ffffff")
    C_CLR = ("#991b1b", "#fee2e2")

    rows = [
        [("2nd", "2nd", C_BLUE), ("mode", "mode", C_DARK), ("del", "del", C_DARK),
         ("alpha", "alpha", C_GREEN), ("X,T,θ,n", "var_x", C_DARK), ("clear", "clear", C_CLR)],
        [("math", "math", C_DARK), ("sin", "sin", C_DARK), ("cos", "cos", C_DARK),
         ("tan", "tan", C_DARK), ("^", "^", C_OP), ("/", "/", C_OP)],
        [("x²", "sq", C_DARK), ("√", "sqrt", C_DARK), ("ln", "ln", C_DARK),
         ("log", "log", C_DARK), ("(", "lparen", C_DARK), (")", "rparen", C_DARK)],
        [("sto→", "sto", C_DARK), ("7", "7", C_NUM), ("8", "8", C_NUM),
         ("9", "9", C_NUM), ("*", "*", C_OP), (",", "comma", C_DARK)],
        [("=", "=", C_DARK), ("4", "4", C_NUM), ("5", "5", C_NUM),
         ("6", "6", C_NUM), ("-", "-", C_OP), ("Ans", "ans", C_DARK)],
        [("entry", "entry", C_DARK), ("1", "1", C_NUM), ("2", "2", C_NUM),
         ("3", "3", C_NUM), ("+", "+", C_OP), ("quit", "quit", C_DARK)],
        [("(-)", "neg", C_DARK), ("0", "0", C_NUM), (".", ".", C_NUM),
         ("enter", "enter", C_ENTER)],
    ]

    for r_idx, row in enumerate(rows):
        for c_idx, (lbl, tok, (bg, fg)) in enumerate(row):
            left_grid.columnconfigure(c_idx, weight=1)
            colspan = 3 if tok == "enter" else 1
            tk.Button(
                left_grid,
                text=lbl,
                command=lambda t=tok: send_key(t),
                bg=bg,
                fg=fg,
                activebackground="#475569",
                activeforeground="#ffffff",
                relief="flat",
                font=("Segoe UI", 9, "bold"),
                pady=5,
                cursor="hand2",
            ).grid(row=r_idx, column=c_idx, columnspan=colspan, sticky="ew", padx=2, pady=2)

    # D-Pad on right
    dpad = tk.Frame(body, bg="#181c24", padx=10)
    dpad.pack(side="right", anchor="n", pady=8)

    tk.Label(dpad, text="NAV", fg="#64748b", bg="#181c24", font=("Segoe UI", 8, "bold")).grid(row=0, column=0, columnspan=3, pady=(0, 4))
    nav_btn = {
        "bg": "#2b3447",
        "fg": "#f8fafc",
        "activebackground": "#475569",
        "activeforeground": "#ffffff",
        "relief": "flat",
        "width": 4,
        "pady": 6,
        "font": ("Segoe UI", 11, "bold"),
        "cursor": "hand2",
    }
    tk.Button(dpad, text="▲", command=lambda: send_key("up"), **nav_btn).grid(row=1, column=1, padx=2, pady=2)
    tk.Button(dpad, text="◀", command=lambda: send_key("left"), **nav_btn).grid(row=2, column=0, padx=2, pady=2)
    tk.Button(dpad, text="OK", command=lambda: send_key("enter"), bg="#0f766e", fg="#ffffff",
              activebackground="#14b8a6", activeforeground="#ffffff", relief="flat", width=4, pady=6,
              font=("Segoe UI", 9, "bold"), cursor="hand2").grid(row=2, column=1, padx=2, pady=2)
    tk.Button(dpad, text="▶", command=lambda: send_key("right"), **nav_btn).grid(row=2, column=2, padx=2, pady=2)
    tk.Button(dpad, text="▼", command=lambda: send_key("down"), **nav_btn).grid(row=3, column=1, padx=2, pady=2)

    tk.Label(
        root,
        text="Keys: F1–F5 softkeys · Arrows nav · Enter eval · Esc clear · Backspace del · Tab math · Ctrl+S screenshot",
        fg="#64748b",
        bg="#181c24",
        font=("Segoe UI", 8),
        pady=6,
    ).pack()

    # --- PC Keyboard Bindings ---
    keysym_map = {
        "F1": "f1",
        "F2": "f2",
        "F3": "f3",
        "F4": "f4",
        "F5": "f5",
        "F6": "entry",
        "F7": "ans",
        "F8": "2nd",
        "F9": "alpha",
        "Left": "left",
        "Right": "right",
        "Up": "up",
        "Down": "down",
        "Return": "enter",
        "KP_Enter": "enter",
        "BackSpace": "del",
        "Delete": "del",
        "Escape": "clear",
        "Tab": "math",
    }

    char_map = {
        "(": "lparen",
        ")": "rparen",
        ",": "comma",
        "_": "neg",
    }

    def on_key_press(event):
        ctrl = (event.state & 0x4) != 0
        if ctrl:
            ks = event.keysym.lower()
            if ks == "s":
                on_save_screenshot()
                return "break"
            if ks == "r":
                on_reset()
                return "break"
            if ks == "m":
                send_key("mode")
                return "break"
            return None

        if event.keysym in keysym_map:
            send_key(keysym_map[event.keysym])
            return "break"

        ch = event.char
        if ch:
            if ch in char_map:
                send_key(char_map[ch])
                return "break"
            if ch in "0123456789.+-*/^=":
                send_key(ch)
                return "break"
            if ch.isalpha() and len(ch) == 1:
                send_key(ch.lower())
                return "break"
        return None

    root.bind("<KeyPress>", on_key_press)

    def on_close():
        state["closing"] = True
        ti_draw.set_flush_callback(None)
        ti_system.abort()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)

    start_worker()
    refresh_canvas()
    root.mainloop()


def _cli():
    parser = argparse.ArgumentParser(description="FlowEvo TI-84 Evo Desktop Simulator")
    parser.add_argument("--headless-check", action="store_true", help="Run headless drawing/queue smoke check and exit")
    parser.add_argument("--screenshot", default=None, help="Run FlowEvo headlessly and save PNG screenshot")
    parser.add_argument("--keys", default="", help="Comma-separated key tokens for --screenshot")
    parser.add_argument("--scale", type=int, default=2, help="Screenshot scale factor (1=320x240, 2=640x480)")
    args = parser.parse_args()

    if args.headless_check:
        reset_sim(headless=True)
        ti_draw.use_buffer()
        ti_draw.clear(245, 247, 250)
        ti_draw.set_color(15, 118, 110)
        ti_draw.fill_rect(0, 0, 320, 20)
        ti_draw.set_color(255, 255, 255)
        ti_draw.draw_text(8, 4, "FlowEvo Simulator OK")
        ti_draw.paint_buffer()
        img = get_framebuffer_image()
        assert img.size == (320, 240), "Unexpected size: %r" % (img.size,)
        assert img.getpixel((5, 5)) == (15, 118, 110)
        push_keys(["f1", "enter"])
        assert ti_system.wait_key() == "f1"
        assert ti_system.get_key() == "enter"
        assert ti_system.get_key() == ""
        print("evo_sim headless-check OK (320x240)")
        return

    if args.screenshot:
        keys = [k.strip() for k in args.keys.split(",") if k.strip()]
        res = run_headless_script([{"keys": keys, "capture": args.screenshot}], scale=args.scale)
        print("Saved:", res["paths"])
        return

    launch_gui()


if __name__ == "__main__":
    _cli()
