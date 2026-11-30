"""Desktop TI-84 Evo `ti_draw` simulator backed by a 320x240 RGB PIL framebuffer.

Coordinates:
- Default pixel space is (0, 0) at top-left to (319, 239) at bottom-right.
- `fill_rect(x, y, w, h)` and `draw_rect(x, y, w, h)` are 1-pixel exact:
  `fill_rect(x, y, w, h)` fills `[x .. x+w-1] x [y .. y+h-1]`.
- `draw_text(x, y, text)` renders crisp text with `(x, y)` as the **top-left**
  origin using a clean ~6x11 monospace font (Consolas / DejaVuSansMono / Pillow default).
"""

import math
import os
import threading
from PIL import Image, ImageDraw, ImageFont

SCREEN_W = 320
SCREEN_H = 240

_lock = threading.RLock()
_fb = Image.new("RGB", (SCREEN_W, SCREEN_H), (255, 255, 255))
_buf = Image.new("RGB", (SCREEN_W, SCREEN_H), (255, 255, 255))
_buffered = False
_color = (0, 0, 0)
_pen_width = 1
_pen_style = "solid"  # "solid" | "dashed" | "dotted"
_flush_cb = None

# Optional user window mapping (None means native pixel coordinates 0..319, 0..239)
_window = None  # (xmin, xmax, ymin, ymax)

_font_cache = {}


def _load_font(size=11):
    size = max(6, int(size))
    if size in _font_cache:
        return _font_cache[size]
    candidates = [
        r"C:\Windows\Fonts\consola.ttf",
        r"C:\Windows\Fonts\DejaVuSansMono.ttf",
        r"C:\Windows\Fonts\lucon.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
        "/System/Library/Fonts/Menlo.ttc",
    ]
    font = None
    for path in candidates:
        if os.path.exists(path):
            try:
                font = ImageFont.truetype(path, size)
                break
            except Exception:
                pass
    if font is None:
        try:
            font = ImageFont.load_default(size=size)
        except TypeError:
            font = ImageFont.load_default()
    _font_cache[size] = font
    return font


def _clamp_byte(v):
    iv = int(round(v))
    if iv < 0:
        return 0
    if iv > 255:
        return 255
    return iv


def _map_xy(x, y):
    if _window is None:
        return int(round(x)), int(round(y))
    xmin, xmax, ymin, ymax = _window
    dx = xmax - xmin
    dy = ymax - ymin
    if dx == 0 or dy == 0:
        return 0, 0
    px = int(round((x - xmin) / dx * (SCREEN_W - 1)))
    py = int(round((ymax - y) / dy * (SCREEN_H - 1)))
    return px, py


def _target_img():
    return _buf if _buffered else _fb


def _notify():
    if not _buffered and _flush_cb is not None:
        try:
            _flush_cb()
        except Exception:
            pass


def set_flush_callback(cb):
    """Register an optional callback invoked whenever the visible framebuffer updates."""
    global _flush_cb
    with _lock:
        _flush_cb = cb


def get_framebuffer_image():
    """Return a thread-safe RGB PIL.Image copy of the visible 320x240 framebuffer."""
    with _lock:
        return _fb.copy()


def get_active_image():
    """Return a copy of the currently active draw target (backbuffer if buffered)."""
    with _lock:
        return _target_img().copy()


def reset():
    """Reset framebuffer, pen, color, window, and buffering state."""
    global _fb, _buf, _buffered, _color, _pen_width, _pen_style, _window
    with _lock:
        _fb = Image.new("RGB", (SCREEN_W, SCREEN_H), (255, 255, 255))
        _buf = Image.new("RGB", (SCREEN_W, SCREEN_H), (255, 255, 255))
        _buffered = False
        _color = (0, 0, 0)
        _pen_width = 1
        _pen_style = "solid"
        _window = None
        cb = _flush_cb
    if cb is not None:
        try:
            cb()
        except Exception:
            pass


# --- TI-Python `ti_draw` public API ---

def get_screen_dim():
    return (SCREEN_W, SCREEN_H)


def use_buffer():
    """Direct subsequent drawing to an offscreen backbuffer until `paint_buffer()`."""
    global _buffered
    with _lock:
        if not _buffered:
            _buf.paste(_fb)
            _buffered = True


def paint_buffer():
    """Copy the offscreen backbuffer to the visible framebuffer and notify display."""
    with _lock:
        if _buffered:
            _fb.paste(_buf)
        cb = _flush_cb
    if cb is not None:
        try:
            cb()
        except Exception:
            pass


def clear(r=None, g=None, b=None):
    """Clear the active drawing surface to white (or optional RGB color)."""
    if r is None:
        bg = (255, 255, 255)
    elif g is None and isinstance(r, (tuple, list)) and len(r) == 3:
        bg = (_clamp_byte(r[0]), _clamp_byte(r[1]), _clamp_byte(r[2]))
    else:
        bg = (_clamp_byte(r), _clamp_byte(g or 0), _clamp_byte(b or 0))
    with _lock:
        img = _target_img()
        draw = ImageDraw.Draw(img)
        draw.rectangle([0, 0, SCREEN_W - 1, SCREEN_H - 1], fill=bg)
        _notify()


def clear_rect(x, y, w, h):
    """Clear a rectangular area to white."""
    with _lock:
        x0, y0 = _map_xy(x, y)
        iw, ih = int(round(w)), int(round(h))
        if iw < 0:
            x0 += iw
            iw = -iw
        if ih < 0:
            y0 += ih
            ih = -ih
        if iw <= 0 or ih <= 0:
            return
        draw = ImageDraw.Draw(_target_img())
        draw.rectangle([x0, y0, x0 + iw - 1, y0 + ih - 1], fill=(255, 255, 255))
        _notify()


def set_color(r, g=None, b=None):
    """Set the active RGB drawing color."""
    global _color
    if g is None and isinstance(r, (tuple, list)) and len(r) == 3:
        rgb = (_clamp_byte(r[0]), _clamp_byte(r[1]), _clamp_byte(r[2]))
    else:
        rgb = (_clamp_byte(r), _clamp_byte(0 if g is None else g), _clamp_byte(0 if b is None else b))
    with _lock:
        _color = rgb


def set_pen(size="thin", style="solid"):
    """Set pen width ('thin'/'medium'/'thick' or 1/2/3) and style ('solid'/'dashed'/'dotted')."""
    global _pen_width, _pen_style
    if isinstance(size, (int, float)):
        pw = max(1, min(8, int(round(size))))
    else:
        s = str(size).lower()
        pw = {"thin": 1, "medium": 2, "thick": 3}.get(s, 1)
    st = str(style).lower()
    if st not in ("solid", "dashed", "dotted"):
        st = "solid"
    with _lock:
        _pen_width = pw
        _pen_style = st


def set_window(xmin, xmax, ymin, ymax):
    """Set mathematical window bounds (or pass None to restore pixel mode)."""
    global _window
    with _lock:
        if xmin is None:
            _window = None
        else:
            _window = (float(xmin), float(xmax), float(ymin), float(ymax))


def auto_window(xs, ys):
    """Auto-fit mathematical window bounds to the given point sequences."""
    if not xs or not ys:
        return
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)
    if xmin == xmax:
        xmin -= 1.0
        xmax += 1.0
    if ymin == ymax:
        ymin -= 1.0
        ymax += 1.0
    dx = (xmax - xmin) * 0.08
    dy = (ymax - ymin) * 0.08
    set_window(xmin - dx, xmax + dx, ymin - dy, ymax + dy)


def _draw_styled_segment(draw, x1, y1, x2, y2, color, width, style):
    if style == "solid":
        draw.line([(x1, y1), (x2, y2)], fill=color, width=width)
        return
    dx = x2 - x1
    dy = y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 0.5:
        draw.rectangle([x1, y1, x1 + width - 1, y1 + width - 1], fill=color)
        return
    on_len, off_len = (4.0, 3.0) if style == "dashed" else (1.2, 2.8)
    ux, uy = dx / dist, dy / dist
    pos = 0.0
    while pos < dist:
        seg_end = min(dist, pos + on_len)
        ax = int(round(x1 + ux * pos))
        ay = int(round(y1 + uy * pos))
        bx = int(round(x1 + ux * seg_end))
        by = int(round(y1 + uy * seg_end))
        draw.line([(ax, ay), (bx, by)], fill=color, width=width)
        pos += on_len + off_len


def fill_rect(x, y, w, h):
    """Draw a filled pixel-aligned rectangle of width `w` and height `h`."""
    with _lock:
        x0, y0 = _map_xy(x, y)
        if _window is not None:
            x1, y1 = _map_xy(x + w, y + h)
            lo_x, hi_x = min(x0, x1), max(x0, x1)
            lo_y, hi_y = min(y0, y1), max(y0, y1)
            if hi_x < lo_x or hi_y < lo_y:
                return
            draw = ImageDraw.Draw(_target_img())
            draw.rectangle([lo_x, lo_y, hi_x, hi_y], fill=_color)
            _notify()
            return
        iw, ih = int(round(w)), int(round(h))
        if iw < 0:
            x0 += iw
            iw = -iw
        if ih < 0:
            y0 += ih
            ih = -ih
        if iw <= 0 or ih <= 0:
            return
        draw = ImageDraw.Draw(_target_img())
        draw.rectangle([x0, y0, x0 + iw - 1, y0 + ih - 1], fill=_color)
        _notify()


def draw_rect(x, y, w, h):
    """Draw a rectangle outline of width `w` and height `h`."""
    with _lock:
        if _window is not None:
            x0, y0 = _map_xy(x, y)
            x1, y1 = _map_xy(x + w, y + h)
            lo_x, hi_x = min(x0, x1), max(x0, x1)
            lo_y, hi_y = min(y0, y1), max(y0, y1)
        else:
            x0, y0 = int(round(x)), int(round(y))
            iw, ih = int(round(w)), int(round(h))
            if iw < 0:
                x0 += iw
                iw = -iw
            if ih < 0:
                y0 += ih
                ih = -ih
            if iw <= 0 or ih <= 0:
                return
            lo_x, hi_x = x0, x0 + iw - 1
            lo_y, hi_y = y0, y0 + ih - 1
        draw = ImageDraw.Draw(_target_img())
        if _pen_style == "solid":
            draw.rectangle([lo_x, lo_y, hi_x, hi_y], outline=_color, width=_pen_width)
        else:
            _draw_styled_segment(draw, lo_x, lo_y, hi_x, lo_y, _color, _pen_width, _pen_style)
            _draw_styled_segment(draw, hi_x, lo_y, hi_x, hi_y, _color, _pen_width, _pen_style)
            _draw_styled_segment(draw, hi_x, hi_y, lo_x, hi_y, _color, _pen_width, _pen_style)
            _draw_styled_segment(draw, lo_x, hi_y, lo_x, lo_y, _color, _pen_width, _pen_style)
        _notify()


def draw_line(x1, y1, x2, y2):
    """Draw a line segment from (x1, y1) to (x2, y2)."""
    with _lock:
        ax, ay = _map_xy(x1, y1)
        bx, by = _map_xy(x2, y2)
        draw = ImageDraw.Draw(_target_img())
        _draw_styled_segment(draw, ax, ay, bx, by, _color, _pen_width, _pen_style)
        _notify()


def fill_circle(x, y, r):
    """Draw a filled circle centered at (x, y) with radius `r`."""
    with _lock:
        cx, cy = _map_xy(x, y)
        ir = int(round(r))
        if ir < 0:
            return
        draw = ImageDraw.Draw(_target_img())
        if ir == 0:
            draw.point((cx, cy), fill=_color)
        else:
            draw.ellipse([cx - ir, cy - ir, cx + ir, cy + ir], fill=_color)
        _notify()


def draw_circle(x, y, r):
    """Draw a circle outline centered at (x, y) with radius `r`."""
    with _lock:
        cx, cy = _map_xy(x, y)
        ir = int(round(r))
        if ir < 0:
            return
        draw = ImageDraw.Draw(_target_img())
        if ir == 0:
            draw.point((cx, cy), fill=_color)
        else:
            draw.ellipse([cx - ir, cy - ir, cx + ir, cy + ir], outline=_color, width=_pen_width)
        _notify()


def _normalize_poly_pts(xs, ys=None):
    if ys is None:
        return [_map_xy(p[0], p[1]) for p in xs]
    n = min(len(xs), len(ys))
    return [_map_xy(xs[i], ys[i]) for i in range(n)]


def draw_poly(xs, ys=None):
    """Draw a closed polygon outline given parallel `xs, ys` lists (or list of points)."""
    with _lock:
        pts = _normalize_poly_pts(xs, ys)
        if len(pts) < 2:
            return
        draw = ImageDraw.Draw(_target_img())
        if _pen_style == "solid":
            draw.polygon(pts, outline=_color, width=_pen_width)
        else:
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                _draw_styled_segment(draw, x1, y1, x2, y2, _color, _pen_width, _pen_style)
        _notify()


def fill_poly(xs, ys=None):
    """Draw a filled polygon given parallel `xs, ys` lists (or list of points)."""
    with _lock:
        pts = _normalize_poly_pts(xs, ys)
        if len(pts) < 3:
            return
        draw = ImageDraw.Draw(_target_img())
        draw.polygon(pts, fill=_color)
        _notify()


def draw_text(x, y, text, size=11):
    """Draw text at top-left pixel coordinate (x, y) using a crisp monospace font."""
    with _lock:
        px, py = _map_xy(x, y)
        s = str(text)
        if not s:
            return
        font = _load_font(size)
        draw = ImageDraw.Draw(_target_img())
        draw.text((px, py), s, fill=_color, font=font)
        _notify()


def measure_text(text, size=11):
    """Helper (non-TI): return (width, height) in pixels for `draw_text`."""
    font = _load_font(size)
    s = str(text)
    if not s:
        return (0, int(size))
    try:
        w = int(round(font.getlength(s)))
    except Exception:
        bbox = font.getbbox(s)
        w = (bbox[2] - bbox[0]) if bbox else len(s) * 6
    return (w, int(size))


def plot_xy(x, y, shape=1):
    """Plot a marker at (x, y). Supports TI shape ints 1..13 or char markers."""
    with _lock:
        cx, cy = _map_xy(x, y)
        draw = ImageDraw.Draw(_target_img())
        if shape in (1, 4, "o", "dot", "circle"):
            draw.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=_color)
        elif shape in (2, "+"):
            draw.line([(cx - 3, cy), (cx + 3, cy)], fill=_color, width=1)
            draw.line([(cx, cy - 3), (cx, cy + 3)], fill=_color, width=1)
        elif shape in (3, "O"):
            draw.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], outline=_color, width=1)
        elif shape in (5, "x", "X"):
            draw.line([(cx - 2, cy - 2), (cx + 2, cy + 2)], fill=_color, width=1)
            draw.line([(cx - 2, cy + 2), (cx + 2, cy - 2)], fill=_color, width=1)
        elif shape in (6, "s", "square"):
            draw.rectangle([cx - 2, cy - 2, cx + 2, cy + 2], fill=_color)
        elif shape in (7, "S"):
            draw.rectangle([cx - 2, cy - 2, cx + 2, cy + 2], outline=_color, width=1)
        elif shape in (8, "d", "diamond"):
            draw.polygon([(cx, cy - 3), (cx + 3, cy), (cx, cy + 3), (cx - 3, cy)], outline=_color)
        elif shape in (9, ".", "pixel"):
            draw.point((cx, cy), fill=_color)
        else:
            draw.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=_color)
        _notify()


def show_draw():
    """Flush buffer (compat helper)."""
    paint_buffer()
