"""Lightweight `ti_plotlib` mock delegating all drawing to `sim/ti_draw.py`.

Uses full 320x240 pixel coordinates (0..319, 0..239) so both normal math plotting
and pixel-exact UI fallback (`window(0, 319, 0, 239)` with `y_plot = 239 - y`)
render crisply with 1:1 pixel accuracy.
"""

import math
import sys

_d = sys.modules.get("ti_draw") or sys.modules.get("sim.ti_draw")
if _d is None:
    if __package__:
        from . import ti_draw as _d
    else:
        import ti_draw as _d
sys.modules.setdefault("ti_draw", _d)

_sys = sys.modules.get("ti_system") or sys.modules.get("sim.ti_system")
if _sys is None:
    if __package__:
        from . import ti_system as _sys
    else:
        import ti_system as _sys
sys.modules.setdefault("ti_system", _sys)
sys.modules.setdefault("ti_plotlib", sys.modules[__name__])

_xmin = -10.0
_xmax = 10.0
_ymin = -6.6
_ymax = 6.6
_color = (0, 0, 0)
_pen_size = "thin"
_pen_style = "solid"

# Full 320x240 pixel canvas so `window(0, 319, 0, 239)` maps 1:1 to screen pixels
_PX0 = 0
_PY0 = 0
_PW = 320
_PH = 240


def reset():
    global _xmin, _xmax, _ymin, _ymax, _color, _pen_size, _pen_style
    _xmin, _xmax, _ymin, _ymax = -10.0, 10.0, -6.6, 6.6
    _color = (0, 0, 0)
    _pen_size = "thin"
    _pen_style = "solid"


def _to_px(x, y):
    dx = _xmax - _xmin
    dy = _ymax - _ymin
    if dx == 0 or dy == 0:
        return _PX0, _PY0
    px = _PX0 + (float(x) - _xmin) / dx * (_PW - 1)
    py = _PY0 + (_ymax - float(y)) / dy * (_PH - 1)
    return int(round(px)), int(round(py))


def _valid_num(v):
    if v is None:
        return False
    try:
        fv = float(v)
    except (TypeError, ValueError):
        return False
    return not (math.isnan(fv) or math.isinf(fv))


def _as_seq(val):
    if isinstance(val, (list, tuple)):
        return val
    return [val]


def cls():
    _d.clear()


def window(xmin, xmax, ymin, ymax):
    global _xmin, _xmax, _ymin, _ymax
    _xmin = float(xmin)
    _xmax = float(xmax)
    _ymin = float(ymin)
    _ymax = float(ymax)


def auto_window(xlist, ylist):
    xs = [float(v) for v in _as_seq(xlist) if _valid_num(v)]
    ys = [float(v) for v in _as_seq(ylist) if _valid_num(v)]
    if not xs or not ys:
        return
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    if x0 == x1:
        x0 -= 1.0
        x1 += 1.0
    if y0 == y1:
        y0 -= 1.0
        y1 += 1.0
    dx = (x1 - x0) * 0.1
    dy = (y1 - y0) * 0.1
    window(x0 - dx, x1 + dx, y0 - dy, y1 + dy)


def color(r, g=None, b=None):
    global _color
    if g is None and isinstance(r, (tuple, list)) and len(r) == 3:
        _color = (int(r[0]), int(r[1]), int(r[2]))
    else:
        _color = (int(r), int(0 if g is None else g), int(0 if b is None else b))
    _d.set_color(*_color)


def pen(size="thin", style="solid"):
    global _pen_size, _pen_style
    _pen_size = size
    _pen_style = style
    _d.set_pen(size, style)


def grid(xscl=1, yscl=1, style="dotted"):
    xscl = float(xscl)
    yscl = float(yscl)
    _d.set_color(210, 214, 220)
    _d.set_pen("thin", style if style in ("solid", "dashed", "dotted") else "dotted")
    if xscl > 0:
        x = math.ceil(_xmin / xscl) * xscl
        steps = 0
        while x <= _xmax and steps < 200:
            px, _ = _to_px(x, _ymin)
            _d.draw_line(px, _PY0, px, _PY0 + _PH - 1)
            x += xscl
            steps += 1
    if yscl > 0:
        y = math.ceil(_ymin / yscl) * yscl
        steps = 0
        while y <= _ymax and steps < 200:
            _, py = _to_px(_xmin, y)
            _d.draw_line(_PX0, py, _PX0 + _PW - 1, py)
            y += yscl
            steps += 1
    _d.set_color(*_color)
    _d.set_pen(_pen_size, _pen_style)


def axes(mode="on"):
    m = str(mode).lower()
    if m == "off":
        return
    _d.set_color(90, 96, 108)
    _d.set_pen("thin", "solid")
    if _ymin <= 0.0 <= _ymax:
        _, py = _to_px(_xmin, 0.0)
        _d.draw_line(_PX0, py, _PX0 + _PW - 1, py)
    if _xmin <= 0.0 <= _xmax:
        px, _ = _to_px(0.0, _ymin)
        _d.draw_line(px, _PY0, px, _PY0 + _PH - 1)
    if m == "window":
        _d.draw_text(_PX0 + 2, _PY0 + 2, "y:[%.2g,%.2g]" % (_ymin, _ymax), size=9)
        _d.draw_text(_PX0 + 2, _PY0 + _PH - 12, "x:[%.2g,%.2g]" % (_xmin, _xmax), size=9)
    _d.set_color(*_color)
    _d.set_pen(_pen_size, _pen_style)


def _draw_mark(px, py, mark):
    if not mark or mark == "none":
        return
    _d.plot_xy(px, py, mark)


def scatter(xlist, ylist, mark="o"):
    xs = _as_seq(xlist)
    ys = _as_seq(ylist)
    _d.set_color(*_color)
    _d.set_pen(_pen_size, _pen_style)
    n = min(len(xs), len(ys))
    for i in range(n):
        if _valid_num(xs[i]) and _valid_num(ys[i]):
            px, py = _to_px(xs[i], ys[i])
            _draw_mark(px, py, mark)


def plot(xlist, ylist, mark="o"):
    xs = _as_seq(xlist)
    ys = _as_seq(ylist)
    _d.set_color(*_color)
    _d.set_pen(_pen_size, _pen_style)
    n = min(len(xs), len(ys))
    prev = None
    for i in range(n):
        if _valid_num(xs[i]) and _valid_num(ys[i]):
            cur = _to_px(xs[i], ys[i])
            if prev is not None:
                _d.draw_line(prev[0], prev[1], cur[0], cur[1])
            _draw_mark(cur[0], cur[1], mark)
            prev = cur
        else:
            prev = None


def line(x1, y1, x2, y2, mode="default"):
    _d.set_color(*_color)
    _d.set_pen(_pen_size, _pen_style)
    ax, ay = _to_px(x1, y1)
    bx, by = _to_px(x2, y2)
    _d.draw_line(ax, ay, bx, by)
    if str(mode).lower() == "arrow":
        ang = math.atan2(by - ay, bx - ax)
        for da in (2.6, -2.6):
            hx = int(round(bx + 6 * math.cos(ang + da)))
            hy = int(round(by + 6 * math.sin(ang + da)))
            _d.draw_line(bx, by, hx, hy)


def text_at(row, text, align="left"):
    r = max(1, min(14, int(row)))
    s = str(text)
    w, _ = _d.measure_text(s, size=11)
    y = (r - 1) * 17 + 4
    al = str(align).lower()
    if al == "center":
        x = max(2, (320 - w) // 2)
    elif al == "right":
        x = max(2, 316 - w)
    else:
        x = 4
    _d.set_color(*_color)
    _d.draw_text(x, y, s)


def labels(xlabel, ylabel, xrow=13, yrow=1):
    text_at(xrow, xlabel, "right")
    text_at(yrow, ylabel, "left")


def title(text):
    text_at(1, text, "center")


def show_plot():
    """Flush the drawn plot to the visible framebuffer (non-blocking)."""
    _d.paint_buffer()
