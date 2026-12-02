# feplt.py - Lazy ti_plotlib graphics backend adapter (loaded only when ti_draw is absent)
import math

SCREEN_W = 320
SCREEN_H = 240


class PlotlibBackend:
    """Adapter mapping ti_draw primitives onto built-in TI-84 Evo ti_plotlib."""

    def __init__(self, tp):
        self.tp = tp
        self._col = None
        self._init_window()

    def _init_window(self):
        tp = self.tp
        try:
            tp.window(0, SCREEN_W - 1, 0, SCREEN_H - 1)
        except Exception:
            pass
        try:
            tp.axes('off')
        except Exception:
            pass
        try:
            tp.pen('thin', 'solid')
        except Exception:
            pass

    def use_buffer(self):
        self._init_window()

    def set_color(self, r, g, b):
        c = (int(r), int(g), int(b))
        if c != self._col:
            self.tp.color(c[0], c[1], c[2])
            self._col = c

    def clear_bg(self, rgb):
        self._col = None
        try:
            self.tp.cls()
        except Exception:
            pass
        self._init_window()
        c = (int(rgb[0]), int(rgb[1]), int(rgb[2]))
        if c != (255, 255, 255):
            self.set_color(c[0], c[1], c[2])
            self.fill_rect(0, 0, SCREEN_W, SCREEN_H)

    def draw_line(self, x1, y1, x2, y2):
        self.tp.line(int(x1), 239 - int(y1), int(x2), 239 - int(y2), '')

    def fill_rect(self, x, y, w, h):
        x0, y0, w, h = int(x), int(y), int(w), int(h)
        if w <= 0 or h <= 0:
            return
        x1, y1, ln = x0 + w - 1, y0 + h - 1, self.tp.line
        if h == 1:
            ln(x0, 239 - y0, x1, 239 - y0, '')
        elif w == 1:
            ln(x0, 239 - y0, x0, 239 - y1, '')
        elif h <= w:
            for ry in range(y0, y0 + h):
                ln(x0, 239 - ry, x1, 239 - ry, '')
        else:
            ya, yb = 239 - y0, 239 - y1
            for cx in range(x0, x0 + w):
                ln(cx, ya, cx, yb, '')

    def draw_rect(self, x, y, w, h):
        x0, y0, w, h = int(x), int(y), int(w), int(h)
        if w <= 0 or h <= 0:
            return
        x1, ya, yb, ln = x0 + w - 1, 239 - y0, 239 - (y0 + h - 1), self.tp.line
        ln(x0, ya, x1, ya, '')
        if h > 1:
            ln(x0, yb, x1, yb, '')
        if h > 2:
            ln(x0, ya - 1, x0, yb + 1, '')
            if w > 1:
                ln(x1, ya - 1, x1, yb + 1, '')

    def fill_circle(self, cx, cy, r):
        cx, cy, r = int(cx), int(cy), int(r)
        if r <= 0:
            self.draw_line(cx, cy, cx, cy)
            return
        rr, ln = r * r, self.tp.line
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(0, rr - dy * dy)))
            yp = 239 - (cy + dy)
            ln(cx - dx, yp, cx + dx, yp, '')

    def draw_circle(self, cx, cy, r):
        cx, cy, r = int(cx), int(cy), int(r)
        if r <= 0:
            self.draw_line(cx, cy, cx, cy)
            return
        segs = 12 if r <= 5 else 24
        step, px, py, ln = (2.0 * math.pi) / segs, cx + r, cy, self.tp.line
        for i in range(1, segs + 1):
            ang = i * step
            nx, ny = int(cx + r * math.cos(ang) + 0.5), int(cy + r * math.sin(ang) + 0.5)
            ln(px, 239 - py, nx, 239 - ny, '')
            px, py = nx, ny

    def draw_text(self, x, y, text):
        row = max(1, min(14, int(y) // 17 + 1))
        al = 'left' if x < 106 else ('center' if x < 214 else 'right')
        try:
            self.tp.text_at(row, str(text), al)
        except Exception:
            pass

    def paint_buffer(self):
        try:
            self.tp.show_plot()
        except Exception:
            pass


_PlotlibBackend = PlotlibBackend
