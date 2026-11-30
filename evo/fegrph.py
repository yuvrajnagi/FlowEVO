import gc
import math
import sys

import feui
import feparse

SCREEN_W = 320
SCREEN_H = 240
HEADER_H = 17
SOFTKEY_Y = 222
PLOT_TOP = HEADER_H
PLOT_BOT = SOFTKEY_Y - 1
PLOT_H = PLOT_BOT - PLOT_TOP


def _is_finite(v):
    if v is None:
        return False
    try:
        return not (math.isnan(v) or math.isinf(v))
    except Exception:
        return False


def _fmt_num(v, sig=5):
    if not _is_finite(v):
        return "undef"
    if abs(v) < 1e-11:
        return "0"
    a = abs(v)
    if a >= 1e6 or (a > 0 and a < 1e-4):
        s = ("{0:." + str(max(1, sig - 1)) + "e}").format(v)
        return s.replace("e+0", "e").replace("e+", "e").replace("e-0", "e-")
    # Round to significant digits
    try:
        mag = int(math.floor(math.log10(a)))
    except Exception:
        mag = 0
    dec = max(0, sig - 1 - mag)
    if dec > 5:
        dec = 5
    fmt = "{0:." + str(dec) + "f}"
    s = fmt.format(v)
    if "." in s:
        while s.endswith("0"):
            s = s[:-1]
        if s.endswith("."):
            s = s[:-1]
    if s == "-0":
        return "0"
    return s


def _nice_step(span, pixels, min_px):
    if span <= 0 or pixels <= 0:
        return 1.0
    raw = span * float(min_px) / float(pixels)
    if raw <= 0 or not _is_finite(raw):
        return 1.0
    mag = 1.0
    k = 0
    while mag * 10.0 <= raw and k < 40:
        mag *= 10.0
        k += 1
    k = 0
    while mag > raw and k < 40:
        mag /= 10.0
        k += 1
    r = raw / mag
    if r <= 1.0:
        mult = 1.0
    elif r <= 2.0:
        mult = 2.0
    elif r <= 5.0:
        mult = 5.0
    else:
        mult = 10.0
    return mult * mag


def _strip_outer_parens(s):
    s = s.strip()
    while len(s) >= 2 and s[0] == "(" and s[-1] == ")":
        d = 0
        ok = True
        for i in range(len(s) - 1):
            c = s[i]
            if c == "(":
                d += 1
            elif c == ")":
                d -= 1
                if d == 0:
                    ok = False
                    break
        if ok:
            s = s[1:-1].strip()
        else:
            break
    return s


def _split_top_level(s, sep=","):
    parts = []
    d = 0
    cur = []
    for ch in s:
        if ch in "([{":
            d += 1
            cur.append(ch)
        elif ch in ")]}":
            if d > 0:
                d -= 1
            cur.append(ch)
        elif ch == sep and d == 0:
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    tail = "".join(cur).strip()
    if tail or parts:
        parts.append(tail)
    return parts


def _parse_float_expr(s, env=None, angle_mode="rad"):
    if not s:
        return None
    txt = s.strip()
    if not txt:
        return None
    try:
        v = feparse.eval_num_ast(txt, {}, env=env, angle_mode=angle_mode)
        if _is_finite(v):
            return float(v)
    except Exception:
        pass
    try:
        return float(txt)
    except Exception:
        return None


def _exact_nice_label(val):
    if not _is_finite(val):
        return "?"
    if abs(val) < 1e-6:
        return "0"
    # Check integer
    iv = round(val)
    if abs(val - iv) < 1e-5:
        return str(int(iv))
    # Check simple fractions p/q (q <= 12)
    for q in (2, 3, 4, 5, 6, 8, 10, 12):
        p = round(val * q)
        if p != 0 and abs(val - p / float(q)) < 1e-5:
            # Reduce
            a, b = abs(int(p)), q
            while b:
                a, b = b, a % b
            num = int(p) // a
            den = q // a
            if den == 1:
                return str(num)
            return str(num) + "/" + str(den)
    # Check multiples of pi/k
    for q in (1, 2, 3, 4, 6):
        r = val / (math.pi / q)
        p = round(r)
        if p != 0 and abs(r - p) < 1e-4 and abs(p) <= 12:
            if q == 1:
                if p == 1:
                    return "\u03c0"
                if p == -1:
                    return "-\u03c0"
                return str(int(p)) + "\u03c0"
            if p == 1:
                return "\u03c0/" + str(q)
            if p == -1:
                return "-\u03c0/" + str(q)
            return str(int(p)) + "\u03c0/" + str(q)
    # Check +/- sqrt(k)
    s2 = val * val
    k2 = round(s2)
    if k2 >= 2 and k2 <= 20 and abs(s2 - k2) < 1e-4:
        # Make sure k2 is not a perfect square
        rk = int(round(math.sqrt(k2)))
        if rk * rk != k2:
            return ("-" if val < 0 else "") + "\u221a" + str(int(k2))
    return _fmt_num(val, 4)


def _detect_mode_and_parse(raw_expr):
    s = (raw_expr or "").strip()
    if not s:
        return "func", ["x^3 - 3*x"]
    low = s.lower()
    if low.startswith("plotpolar(") and s.endswith(")"):
        inner = s[10:-1]
        parts = _split_top_level(inner, ",")
        return "polar", [parts[0] if parts else "2*cos(2*theta)"]
    if low.startswith("plotparam(") and s.endswith(")"):
        inner = s[10:-1]
        parts = _split_top_level(inner, ",")
        if parts:
            pair = parts[0].strip()
            if pair.startswith("[") and pair.endswith("]"):
                xy = _split_top_level(pair[1:-1], ",")
                if len(xy) >= 2:
                    return "param", [xy[0], xy[1]]
            if len(parts) >= 2:
                return "param", [parts[0], parts[1]]
    if low.startswith("plotfield(") and s.endswith(")"):
        inner = s[10:-1]
        parts = _split_top_level(inner, ",")
        return "field", [parts[0] if parts else "x - y"]
    if low.startswith("graph(") and s.endswith(")"):
        s = s[6:-1].strip()
    elif low.startswith("plot(") and s.endswith(")"):
        s = s[5:-1].strip()

    # Check slope field notation: y' = ... or dy/dx = ...
    if "y'" in s or "dy/dx" in low:
        if "=" in s:
            rhs = s.split("=", 1)[1].strip()
            return "field", [rhs if rhs else "x - y"]
        return "field", [s]

    # Check polar notation: r = ... or theta in expression
    if (low.startswith("r=") or low.startswith("r =")) and "x" not in low:
        return "polar", [s.split("=", 1)[1].strip()]
    if ("theta" in low or "\u03b8" in s) and "x" not in low and "=" not in s:
        return "polar", [s.replace("\u03b8", "theta")]

    # Check parametric notation: [x(t), y(t)] or (x(t), y(t))
    if (s.startswith("[") and s.endswith("]")) or (s.startswith("(") and s.endswith(")")):
        parts = _split_top_level(s[1:-1], ",")
        if len(parts) == 2 and ("t" in parts[0] or "t" in parts[1]) and "x" not in parts[0] and "x" not in parts[1]:
            return "param", [parts[0], parts[1]]
        if s.startswith("[") and len(parts) >= 1 and "=" not in parts[0]:
            return "func", [p for p in parts if p]

    # Check explicit y = f(x) vs implicit F(x, y) = 0
    if "=" in s and "<=" not in s and ">=" not in s and "!=" not in s:
        lhs, rhs = s.split("=", 1)
        ls = lhs.strip()
        rs = rhs.strip()
        if ls == "y" and "y" not in rs:
            return "func", [rs]
        if rs == "y" and "y" not in ls:
            return "func", [ls]
        if ls == "r":
            return "polar", [rs.replace("\u03b8", "theta")]
        # Implicit equation F(x, y) = lhs - (rhs) = 0
        return "implicit", ["(" + ls + ")-(" + rs + ")"]

    # Semicolon separated multiple functions
    if ";" in s:
        parts = [p.strip() for p in s.split(";") if p.strip()]
        if parts:
            return "func", parts

    return "func", [s]


def _compile_expr(expr_str):
    try:
        return feparse.parse_expr(expr_str)
    except Exception:
        return expr_str


class GraphScreen:
    """Interactive 320x240 FlowCE Graph Screen (event-driven step_key + render)."""

    def __init__(self, app, expr_str="x^3 - 3*x", mode=None, points=None):
        self.app = app
        self.raw_expr = expr_str or "x^3 - 3*x"
        self.mode = "func"
        self.exprs = []
        self.compiled = []
        self.vx0 = -10.0
        self.vx1 = 10.0
        self.vy0 = -6.5
        self.vy1 = 6.5
        self.t0 = 0.0
        self.t1 = 2.0 * math.pi
        self.grid_on = True
        self.trace_on = False
        self.trace_idx = 0
        self.tx = 0.0
        self.labels_on = True
        self.key_points = []
        self.kp_dirty = True
        self.tan_on = False
        self.norm_on = False
        self.osc_on = False
        self.area_range = None  # (a, b, label_str)
        self.minmax_pts = None  # [(x, y, 'Max'), (x, y, 'Min')]
        self.readout_note = ""
        self.status_msg = ""
        self.data_points = points or []  # list of (x, y)
        self.field_ics = [(0.0, 1.0)]
        self.field_curves = []
        self.deriv_added = False

        # Sub-overlays: None, 'zoom', 'points', 'more', 'modes', 'table', 'prompt'
        self.overlay = None
        self.menu_sel = 0
        self.menu_scroll = 0
        self.menu_items = []
        self.menu_title = ""
        self.menu_anchor = 0

        # Value table state
        self.table_x0 = -4.0
        self.table_step = 1.0

        # Prompt state for numeric/expr inputs (Area a/b, Interval a/b, Value at x, Window, Edit Expr, Field IC)
        self.prompt_queue = []   # list of (key_name, title, default_str)
        self.prompt_vals = {}
        self.prompt_buf = ""
        self.prompt_cb = None

        self.set_expr(self.raw_expr, mode=mode)

    def _theme(self):
        return self.app.theme

    def _angle(self):
        return self.app.angle_mode

    def _env(self):
        return self.app.env

    def _curve_color(self, idx):
        th = self._theme()
        cols = [
            th.get("curve1", th["accent"]),
            th.get("curve2", th["error"]),
            th.get("curve3", th["ok"]),
            th.get("accent", (36, 92, 204)),
        ]
        return cols[idx % len(cols)]

    def set_expr(self, expr_str, mode=None):
        self.raw_expr = (expr_str or "x^3 - 3*x").strip()
        det_mode, parts = _detect_mode_and_parse(self.raw_expr)
        self.mode = mode if mode else det_mode
        if self.mode == "param" and len(parts) < 2:
            parts = [parts[0] if parts else "3*cos(t)", "2*sin(t)"]
        self.exprs = [p.replace("\u03b8", "theta") for p in parts if p]
        if not self.exprs:
            self.exprs = ["x"]
        self.compiled = [_compile_expr(e) for e in self.exprs]
        self.trace_on = False
        self.tan_on = False
        self.norm_on = False
        self.osc_on = False
        self.area_range = None
        self.minmax_pts = None
        self.readout_note = ""
        self.deriv_added = False
        self.kp_dirty = True
        self.key_points = []
        self.trace_idx = 0

        # Set good default window per mode
        if self.mode == "func":
            self.vx0, self.vx1 = -6.0, 6.0
            self.vy0, self.vy1 = -6.0, 6.0
            self._auto_window_func()
            self.tx = 0.0
        elif self.mode == "implicit":
            self.vx0, self.vx1 = -8.0, 8.0
            self._square_view()
            self.tx = 0.0
        elif self.mode == "param":
            self.t0, self.t1 = 0.0, 2.0 * math.pi
            self._fit_parametric_or_polar()
            self.tx = self.t0
        elif self.mode == "polar":
            self.t0, self.t1 = 0.0, 2.0 * math.pi
            self._fit_parametric_or_polar()
            self.tx = 0.0
        elif self.mode == "field":
            self.vx0, self.vx1 = -5.0, 5.0
            self._square_view()
            self.field_ics = [(0.0, 1.0)]
            self._recompute_field_curves()
            self.tx = 0.0

        if self.data_points:
            self._fit_data_points()

    def set_points(self, xs, ys, fit_expr=None):
        self.data_points = []
        n = min(len(xs), len(ys))
        for i in range(n):
            try:
                self.data_points.append((float(xs[i]), float(ys[i])))
            except Exception:
                pass
        if fit_expr:
            self.set_expr(fit_expr, mode="func")
        else:
            self.mode = "func"
            self.exprs = []
            self.compiled = []
        self._fit_data_points()

    def _fit_data_points(self):
        if not self.data_points:
            return
        xs = [p[0] for p in self.data_points]
        ys = [p[1] for p in self.data_points]
        xlo, xhi = min(xs), max(xs)
        ylo, yhi = min(ys), max(ys)
        dx = max(1.0, (xhi - xlo) * 0.2)
        dy = max(1.0, (yhi - ylo) * 0.25)
        self.vx0, self.vx1 = xlo - dx, xhi + dx
        self.vy0, self.vy1 = ylo - dy, yhi + dy

    def _eval_f(self, idx, x):
        if idx < 0 or idx >= len(self.compiled):
            return None
        try:
            v = feparse.eval_num_ast(self.compiled[idx], {"x": x}, env=self._env(), angle_mode=self._angle())
            return v if _is_finite(v) else None
        except Exception:
            return None

    def _eval_xy(self, idx, x, y):
        if idx < 0 or idx >= len(self.compiled):
            return None
        try:
            v = feparse.eval_num_ast(self.compiled[idx], {"x": x, "y": y}, env=self._env(), angle_mode=self._angle())
            return v if _is_finite(v) else None
        except Exception:
            return None

    def _eval_slope_field(self, x, y):
        pk = sys.modules.get("fepkde")
        if pk is None and "fepkde" not in sys.modules:
            try:
                import fepkde as pk
            except Exception:
                pk = None
        if pk is not None and hasattr(pk, "slope_at"):
            try:
                v = pk.slope_at(self.exprs[0], x, y)
                if _is_finite(v):
                    return float(v)
            except Exception:
                pass
        return self._eval_xy(0, x, y)

    def _eval_param_pt(self, t):
        if self.mode == "param" and len(self.compiled) >= 2:
            try:
                x = feparse.eval_num_ast(self.compiled[0], {"t": t, "x": t}, env=self._env(), angle_mode=self._angle())
                y = feparse.eval_num_ast(self.compiled[1], {"t": t, "x": t}, env=self._env(), angle_mode=self._angle())
                if _is_finite(x) and _is_finite(y):
                    return (x, y)
            except Exception:
                return None
        elif self.mode == "polar" and len(self.compiled) >= 1:
            try:
                r = feparse.eval_num_ast(self.compiled[0], {"theta": t, "t": t, "x": t}, env=self._env(), angle_mode=self._angle())
                if _is_finite(r):
                    return (r * math.cos(t), r * math.sin(t))
            except Exception:
                return None
        return None

    def _eval_polar_r(self, th):
        if not self.compiled:
            return None
        try:
            r = feparse.eval_num_ast(self.compiled[0], {"theta": th, "t": th, "x": th}, env=self._env(), angle_mode=self._angle())
            return r if _is_finite(r) else None
        except Exception:
            return None

    def _auto_window_func(self):
        if not self.compiled:
            return
        vals = []
        in_view = 0
        n = 64
        for i in range(n + 1):
            x = self.vx0 + (self.vx1 - self.vx0) * i / float(n)
            y = self._eval_f(0, x)
            if y is not None and abs(y) < 1e4:
                vals.append(y)
                if -6.0 <= y <= 6.0:
                    in_view += 1
        if not vals:
            self.vx0, self.vx1, self.vy0, self.vy1 = -10.0, 10.0, -10.0, 10.0
            return
        lo = min(vals)
        hi = max(vals)
        # Keep clean FlowCE [-6, 6] window if enough curve lies inside it and it's not flat!
        if in_view * 4 >= len(vals) and (hi - lo) >= 2.5:
            self.vy0, self.vy1 = -6.0, 6.0
            return
        vals.sort()
        lo = vals[max(0, len(vals) // 10)]
        hi = vals[min(len(vals) - 1, len(vals) * 9 // 10)]
        if hi - lo < 1e-4:
            lo -= 3.0
            hi += 3.0
        pad = (hi - lo) * 0.35
        self.vy0 = lo - pad
        self.vy1 = hi + pad

    def _fit_y(self):
        if not self.compiled:
            return
        lo = None
        hi = None
        for idx in range(len(self.compiled)):
            for i in range(81):
                x = self.vx0 + (self.vx1 - self.vx0) * i / 80.0
                y = self._eval_f(idx, x)
                if y is not None and abs(y) < 1e5:
                    if lo is None or y < lo:
                        lo = y
                    if hi is None or y > hi:
                        hi = y
        if lo is None or hi is None:
            self.vy0, self.vy1 = -10.0, 10.0
            return
        if hi - lo < 1e-4:
            lo -= 2.0
            hi += 2.0
        pad = (hi - lo) * 0.25
        self.vy0 = lo - pad
        self.vy1 = hi + pad

    def _fit_parametric_or_polar(self):
        xlo = xhi = ylo = yhi = None
        n = 120
        for i in range(n + 1):
            t = self.t0 + (self.t1 - self.t0) * i / float(n)
            pt = self._eval_param_pt(t)
            if pt is None:
                continue
            x, y = pt
            if abs(x) > 1e4 or abs(y) > 1e4:
                continue
            if xlo is None or x < xlo:
                xlo = x
            if xhi is None or x > xhi:
                xhi = x
            if ylo is None or y < ylo:
                ylo = y
            if yhi is None or y > yhi:
                yhi = y
        if xlo is None:
            self.vx0, self.vx1 = -5.0, 5.0
            self._square_view()
            return
        cx = 0.5 * (xlo + xhi)
        cy = 0.5 * (ylo + yhi)
        w = max(2.0, (xhi - xlo) * 1.35)
        h = max(2.0, (yhi - ylo) * 1.35)
        aspect = float(SCREEN_W) / float(PLOT_H)
        if w / h < aspect:
            w = h * aspect
        else:
            h = w / aspect
        self.vx0 = cx - w * 0.5
        self.vx1 = cx + w * 0.5
        self.vy0 = cy - h * 0.5
        self.vy1 = cy + h * 0.5

    def _square_view(self):
        cy = 0.5 * (self.vy0 + self.vy1)
        h = (self.vx1 - self.vx0) * float(PLOT_H) / float(SCREEN_W)
        self.vy0 = cy - h * 0.5
        self.vy1 = cy + h * 0.5

    def _px(self, x):
        return int(round((x - self.vx0) * (SCREEN_W - 1) / (self.vx1 - self.vx0)))

    def _py(self, y):
        return int(round(PLOT_TOP + (self.vy1 - y) * (PLOT_H - 1) / (self.vy1 - self.vy0)))

    def _col_x(self, px):
        return self.vx0 + (self.vx1 - self.vx0) * float(px) / float(SCREEN_W - 1)

    def _recompute_field_curves(self):
        import fegrx; return fegrx._recompute_field_curves(self)

    def _bisect(self, fn, a, b, iters=22):
        fa = fn(a)
        fb = fn(b)
        if fa is None or fb is None:
            return None
        if abs(fa) < 1e-9:
            return a
        if abs(fb) < 1e-9:
            return b
        if fa * fb > 0:
            return None
        lo, hi = a, b
        flo = fa
        for _ in range(iters):
            mid = 0.5 * (lo + hi)
            fm = fn(mid)
            if fm is None:
                return mid
            if abs(fm) < 1e-9:
                return mid
            if flo * fm <= 0:
                hi = mid
            else:
                lo = mid
                flo = fm
        return 0.5 * (lo + hi)

    def _slope_func(self, idx, x):
        h = max(1e-5, (self.vx1 - self.vx0) / 4000.0)
        y1 = self._eval_f(idx, x - h)
        y2 = self._eval_f(idx, x + h)
        if y1 is None or y2 is None:
            return None
        return (y2 - y1) / (2.0 * h)

    def _curv_func(self, idx, x):
        H = max(1e-4, (self.vx1 - self.vx0) / 100.0)
        y0 = self._eval_f(idx, x)
        ym1 = self._eval_f(idx, x - H)
        yp1 = self._eval_f(idx, x + H)
        ym2 = self._eval_f(idx, x - 2.0 * H)
        yp2 = self._eval_f(idx, x + 2.0 * H)
        if None in (y0, ym1, yp1, ym2, yp2):
            return None
        d1 = (yp1 - 2.0 * y0 + ym1) / (H * H)
        d2 = (yp2 - 2.0 * y0 + ym2) / (4.0 * H * H)
        return (4.0 * d1 - d2) / 3.0

    def detect_key_points(self):
        try:
            import fegrx
            return fegrx.detect_key_points(self)
        except MemoryError:
            self.key_points = []
            self.kp_dirty = False
            gc.collect()

    def _trace_pt(self):
        if self.mode == "func":
            y = self._eval_f(self.trace_idx, self.tx)
            if y is None:
                return None
            return (self.tx, y)
        if self.mode in ("param", "polar"):
            return self._eval_param_pt(self.tx)
        if self.mode == "field" and self.field_curves:
            pts = self.field_curves[self.trace_idx % len(self.field_curves)]
            if pts:
                best = pts[0]
                bd = abs(best[0] - self.tx)
                for p in pts:
                    d = abs(p[0] - self.tx)
                    if d < bd:
                        bd = d
                        best = p
                return best
        return None

    def _trace_slope_and_radius(self):
        import fegrx; return fegrx._trace_slope_and_radius(self)

    def _simpson(self, idx, a, b, n=64):
        import fegrx; return fegrx._simpson(self, idx, a, b, n)

    def set_area(self, a, b):
        import fegrx; return fegrx.set_area(self, a, b)

    def compute_interval_minmax(self, a, b):
        import fegrx; return fegrx.compute_interval_minmax(self, a, b)

    # ---- Public programmatic helpers (great for scripted testing!) ----
    def toggle_trace(self):
        self.trace_on = not self.trace_on
        if self.trace_on:
            if self.mode in ("param", "polar"):
                self.tx = self.t0
            else:
                self.tx = 0.5 * (self.vx0 + self.vx1)

    def toggle_tangent(self):
        self.tan_on = not self.tan_on
        if self.tan_on and not self.trace_on:
            self.trace_on = True
            if self.mode == "func":
                self.tx = 0.5 * (self.vx0 + self.vx1)

    def toggle_normal(self):
        self.norm_on = not self.norm_on
        if self.norm_on and not self.trace_on:
            self.trace_on = True
            if self.mode == "func":
                self.tx = 0.5 * (self.vx0 + self.vx1)

    def toggle_osculating(self):
        self.osc_on = not self.osc_on
        if self.osc_on:
            self._square_view()
            if not self.trace_on:
                self.trace_on = True
                if self.mode == "func":
                    self.tx = 0.5 * (self.vx0 + self.vx1)

    def toggle_labels(self):
        self.labels_on = not self.labels_on

    # ---- Menu openers ----
    def _open_zoom_menu(self):
        import fegrx; return fegrx._open_zoom_menu(self)

    def _open_points_menu(self):
        import fegrx; return fegrx._open_points_menu(self)

    def _open_more_menu(self):
        import fegrx; return fegrx._open_more_menu(self)

    def _open_modes_menu(self):
        import fegrx; return fegrx._open_modes_menu(self)

    def _open_table(self):
        import fegrx; return fegrx._open_table(self)

    def _start_prompt(self, specs, done_cb):
        import fegrx; return fegrx._start_prompt(self, specs, done_cb)

    def _exec_zoom(self, idx):
        import fegrx; return fegrx._exec_zoom(self, idx)

    def _apply_window_prompt(self, vals):
        import fegrx; return fegrx._apply_window_prompt(self, vals)

    def _exec_points(self, idx):
        import fegrx; return fegrx._exec_points(self, idx)

    def _apply_field_ic(self, vals):
        import fegrx; return fegrx._apply_field_ic(self, vals)

    def _apply_area_prompt(self, vals):
        import fegrx; return fegrx._apply_area_prompt(self, vals)

    def _apply_minmax_prompt(self, vals):
        import fegrx; return fegrx._apply_minmax_prompt(self, vals)

    def _apply_value_at_prompt(self, vals):
        import fegrx; return fegrx._apply_value_at_prompt(self, vals)

    def _exec_more(self, idx):
        import fegrx; return fegrx._exec_more(self, idx)

    def _exec_modes(self, idx):
        import fegrx; return fegrx._exec_modes(self, idx)

    def _apply_edit_expr(self, vals):
        import fegrx; return fegrx._apply_edit_expr(self, vals)

    def _zoom_at(self, cx, cy, factor):
        w = (self.vx1 - self.vx0) * factor
        h = (self.vy1 - self.vy0) * factor
        if w < 1e-4 or w > 1e6 or h < 1e-4 or h > 1e6:
            return
        self.vx0 = cx + (self.vx0 - cx) * factor
        self.vx1 = cx + (self.vx1 - cx) * factor
        self.vy0 = cy + (self.vy0 - cy) * factor
        self.vy1 = cy + (self.vy1 - cy) * factor
        self.kp_dirty = True
        if self.mode == "field":
            self._recompute_field_curves()

    def _follow_trace(self):
        pt = self._trace_pt()
        if pt is None:
            return
        x, y = pt
        w = self.vx1 - self.vx0
        h = self.vy1 - self.vy0
        if x < self.vx0 + w * 0.08 or x > self.vx1 - w * 0.08:
            self.vx0 = x - w * 0.5
            self.vx1 = x + w * 0.5
            self.kp_dirty = True
        if y < self.vy0 + h * 0.1 or y > self.vy1 - h * 0.1:
            self.vy0 = y - h * 0.5
            self.vy1 = y + h * 0.5
            self.kp_dirty = True

    def step_key(self, key):
        self.status_msg = ""
        # Handle inline prompt overlay
        if self.overlay == "prompt":
            if key in ("clear", "esc", "quit"):
                self.overlay = None
                return None
            if key == "enter":
                kname = self.prompt_queue[0][0]
                self.prompt_vals[kname] = self.prompt_buf
                self.prompt_queue.pop(0)
                if self.prompt_queue:
                    self.prompt_buf = self.prompt_queue[0][2]
                else:
                    cb = self.prompt_cb
                    vals = self.prompt_vals
                    self.overlay = None
                    if cb:
                        cb(vals)
                return None
            if key in ("del", "backspace"):
                self.prompt_buf = self.prompt_buf[:-1]
                return None
            ch = self._key_to_char(key)
            if ch:
                self.prompt_buf += ch
            return None

        # Handle value table overlay
        if self.overlay == "table":
            if key in ("clear", "esc", "enter", "f4", "f5"):
                self.overlay = None
                return None
            if key == "up":
                self.table_x0 -= 3.0 * self.table_step
            elif key == "down":
                self.table_x0 += 3.0 * self.table_step
            elif key == "left":
                self.table_step = max(0.05, self.table_step * 0.5)
            elif key == "right":
                self.table_step = min(1000.0, self.table_step * 2.0)
            return None

        # Handle popup menus (zoom, points, more, modes)
        if self.overlay in ("zoom", "points", "more", "modes"):
            if key in ("clear", "esc"):
                self.overlay = None
                return None
            if key == "f1":
                self.overlay = None
                self.toggle_trace()
                return None
            if key == "f2":
                if self.overlay == "zoom":
                    self.overlay = None
                else:
                    self._open_zoom_menu()
                return None
            if key == "f3":
                if self.overlay == "points":
                    self.overlay = None
                else:
                    self._open_points_menu()
                return None
            if key == "f4":
                self._open_table()
                return None
            if key == "f5":
                if self.overlay == "more":
                    self.overlay = None
                else:
                    self._open_more_menu()
                return None
            n = len(self.menu_items)
            if key == "up" and n:
                self.menu_sel = (self.menu_sel - 1) % n
            elif key == "down" and n:
                self.menu_sel = (self.menu_sel + 1) % n
            elif key in ("1", "2", "3", "4", "5", "6", "7", "8", "9"):
                idx = int(key) - 1
                if idx < n:
                    self.menu_sel = idx
                    key = "enter"
            if key == "enter" and n:
                ov = self.overlay
                if ov == "zoom":
                    self._exec_zoom(self.menu_sel)
                elif ov == "points":
                    self._exec_points(self.menu_sel)
                elif ov == "more":
                    return self._exec_more(self.menu_sel)
                elif ov == "modes":
                    self._exec_modes(self.menu_sel)
            return None

        # Main graph view controls
        if key in ("clear", "esc", "quit"):
            return "back"
        if key == "f1":
            self.toggle_trace()
            return None
        if key == "f2":
            self._open_zoom_menu()
            return None
        if key == "f3":
            self._open_points_menu()
            return None
        if key == "f4":
            self._open_table()
            return None
        if key == "f5":
            self._open_more_menu()
            return None

        # Zoom keys
        if key == "+":
            cx = 0.5 * (self.vx0 + self.vx1)
            cy = 0.5 * (self.vy0 + self.vy1)
            if self.trace_on:
                pt = self._trace_pt()
                if pt:
                    cx, cy = pt
            self._zoom_at(cx, cy, 0.75)
            return None
        if key in ("-", "neg"):
            cx = 0.5 * (self.vx0 + self.vx1)
            cy = 0.5 * (self.vy0 + self.vy1)
            if self.trace_on:
                pt = self._trace_pt()
                if pt:
                    cx, cy = pt
            self._zoom_at(cx, cy, 1.333333)
            return None

        # Navigation: trace or pan
        if self.trace_on:
            if key in ("left", "right"):
                d = 1.0 if key == "right" else -1.0
                if self.mode in ("param", "polar"):
                    self.tx += d * (self.t1 - self.t0) / 48.0
                    if self.tx < self.t0:
                        self.tx = self.t0
                    elif self.tx > self.t1:
                        self.tx = self.t1
                else:
                    self.tx += d * (self.vx1 - self.vx0) / 40.0
                self.readout_note = ""
                self._follow_trace()
                return None
            if key in ("up", "down"):
                if self.mode == "func" and len(self.compiled) > 1:
                    self.trace_idx = (self.trace_idx + (1 if key == "down" else -1)) % len(self.compiled)
                    self.kp_dirty = True
                elif self.mode == "field" and len(self.field_curves) > 1:
                    self.trace_idx = (self.trace_idx + 1) % len(self.field_curves)
                return None
            if key == "enter":
                # Jump to next key point on enter in trace mode
                if self.mode == "func":
                    if self.kp_dirty:
                        self.detect_key_points()
                    if self.key_points:
                        nxt = None
                        for kp in self.key_points:
                            if kp["x"] > self.tx + 1e-4:
                                nxt = kp
                                break
                        if nxt is None:
                            nxt = self.key_points[0]
                        self.tx = nxt["x"]
                        self.readout_note = nxt["kind"] + " " + nxt["exact"]
                        self._follow_trace()
                return None
        else:
            dx = (self.vx1 - self.vx0) * 0.14
            dy = (self.vy1 - self.vy0) * 0.14
            if key == "left":
                self.vx0 -= dx
                self.vx1 -= dx
                self.kp_dirty = True
            elif key == "right":
                self.vx0 += dx
                self.vx1 += dx
                self.kp_dirty = True
            elif key == "up":
                self.vy0 += dy
                self.vy1 += dy
                self.kp_dirty = True
            elif key == "down":
                self.vy0 -= dy
                self.vy1 -= dy
                self.kp_dirty = True
            if self.mode == "field" and key in ("left", "right", "up", "down"):
                self._recompute_field_curves()
        return None

    def _key_to_char(self, key):
        if len(key) == 1 and 32 <= ord(key) < 127:
            return key
        m = {
            "neg": "-",
            "var_x": "x",
            "lparen": "(",
            "rparen": ")",
            "comma": ",",
            "sq": "^2",
            "sqrt": "sqrt(",
            "sin": "sin(",
            "cos": "cos(",
            "tan": "tan(",
            "ln": "ln(",
            "log": "log(",
        }
        return m.get(key, "")

    # ---- Rendering ----
    def render(self):
        th = self._theme()
        feui.clear(th["bg"])

        if self.overlay == "table":
            self._render_table(th)
            feui.flush()
            return

        # Auto-detect key points on first render of func mode
        if self.mode == "func" and self.kp_dirty and self.compiled:
            self.detect_key_points()

        # Header
        mode_tag = "TRACE" if self.trace_on else "PAN"
        if self.mode == "implicit":
            mode_tag = "CONIC"
        elif self.mode == "param":
            mode_tag = "PARAM"
        elif self.mode == "polar":
            mode_tag = "POLAR"
        elif self.mode == "field":
            mode_tag = "FIELD"
        left_hdr = "GRAPH  " + mode_tag
        if self.status_msg:
            left_hdr = self.status_msg
        feui.draw_chrome_header(left_hdr, "FlowEvo", th)

        # Plot background + grid + axes
        self._render_grid_axes(th)

        # Shaded integral area
        if self.mode == "func" and self.area_range is not None and self.compiled:
            self._render_area_shade(th)

        # Curves by mode
        if self.mode == "func":
            self._render_funcs(th)
        elif self.mode == "implicit":
            self._render_implicit(th)
        elif self.mode in ("param", "polar"):
            self._render_param_polar(th)
        elif self.mode == "field":
            self._render_field(th)

        # Data scatter points overlay
        if self.data_points:
            for (dx, dy) in self.data_points:
                px, py = self._px(dx), self._py(dy)
                if 2 <= px < SCREEN_W - 2 and PLOT_TOP + 2 <= py < PLOT_BOT - 2:
                    feui.draw_circle(px, py, 3, th["fg"], fill=True)

        # Tangent / Normal / Osculating Circle / Trace Dot (drawn under key point labels)
        self._render_overlays_on_plot(th)

        # Key points & crisp pill labels (on top of lines so text is never struck through)
        if self.mode == "func" and self.key_points:
            self._render_key_points(th)

        # Interval Max/Min highlights
        if self.minmax_pts:
            for (mx, my, tag) in self.minmax_pts:
                px, py = self._px(mx), self._py(my)
                if 0 <= px < SCREEN_W and PLOT_TOP <= py < PLOT_BOT:
                    feui.draw_circle(px, py, 4, th["error"], fill=True)

        # Re-draw trace cursor dot on top of key point dots
        if self.trace_on:
            pt = self._trace_pt()
            if pt is not None:
                tpx, tpy = self._px(pt[0]), self._py(pt[1])
                if 0 <= tpx < SCREEN_W and PLOT_TOP <= tpy <= PLOT_BOT:
                    feui.draw_circle(tpx, tpy, 4, th["accent"], fill=True)
                    feui.draw_circle(tpx, tpy, 5, th["fg"], fill=False)

        # Floating readout strip when trace or note active
        self._render_readout(th)

        # Softkeys
        f1_lbl = "trace" if self.trace_on else "pan"
        active_tab = 0
        if self.overlay == "zoom":
            active_tab = 1
        elif self.overlay == "points":
            active_tab = 2
        elif self.overlay in ("more", "modes"):
            active_tab = 4
        feui.draw_softkeys([f1_lbl, "zoom", "points", "table", "more"], active_tab, th)

        # Menus or Prompt overlay
        if self.overlay in ("zoom", "points", "more", "modes"):
            self._render_menu_overlay(th)
        elif self.overlay == "prompt":
            self._render_prompt_overlay(th)

        feui.flush()

    def _render_grid_axes(self, th):
        sx = _nice_step(self.vx1 - self.vx0, SCREEN_W, 52)
        sy = _nice_step(self.vy1 - self.vy0, PLOT_H, 40)
        ax = self._px(0.0)
        ay = self._py(0.0)

        if self.grid_on:
            # Vertical grid lines
            k0 = int(math.ceil(self.vx0 / sx))
            k1 = int(math.floor(self.vx1 / sx))
            for k in range(k0, min(k1 + 1, k0 + 25)):
                px = self._px(k * sx)
                if 0 <= px < SCREEN_W:
                    feui.draw_line(px, PLOT_TOP, px, PLOT_BOT, th["grid"])
            # Horizontal grid lines
            k0 = int(math.ceil(self.vy0 / sy))
            k1 = int(math.floor(self.vy1 / sy))
            for k in range(k0, min(k1 + 1, k0 + 20)):
                py = self._py(k * sy)
                if PLOT_TOP <= py <= PLOT_BOT:
                    feui.draw_line(0, py, SCREEN_W - 1, py, th["grid"])

        # Axes
        if 0 <= ax < SCREEN_W:
            feui.draw_line(ax, PLOT_TOP, ax, PLOT_BOT, th["muted"])
        if PLOT_TOP <= ay <= PLOT_BOT:
            feui.draw_line(0, ay, SCREEN_W - 1, ay, th["muted"])

        # Tick labels
        lbl_y = ay + 3
        if lbl_y < PLOT_TOP + 2:
            lbl_y = PLOT_TOP + 2
        elif lbl_y > PLOT_BOT - 12:
            lbl_y = PLOT_BOT - 12

        k0 = int(math.ceil(self.vx0 / sx))
        k1 = int(math.floor(self.vx1 / sx))
        last_x = -50
        for k in range(k0, min(k1 + 1, k0 + 25)):
            if k == 0:
                continue
            val = k * sx
            px = self._px(val)
            txt = _fmt_num(val, 4)
            tw = feui.text_width(txt, "sm")
            lx = px - tw // 2
            if lx > last_x + 6 and lx >= 2 and lx + tw <= SCREEN_W - 2:
                feui.draw_text(lx, lbl_y, txt, th["muted"], "sm")
                last_x = lx + tw

        k0 = int(math.ceil(self.vy0 / sy))
        k1 = int(math.floor(self.vy1 / sy))
        for k in range(k0, min(k1 + 1, k0 + 20)):
            if k == 0:
                continue
            val = k * sy
            py = self._py(val)
            txt = _fmt_num(val, 4)
            tw = feui.text_width(txt, "sm")
            if ax < 6:
                lx = 3
            elif ax > SCREEN_W - 6:
                lx = SCREEN_W - tw - 3
            elif ax - tw - 4 >= 2:
                lx = ax - tw - 4
            else:
                lx = ax + 4
            ly = py - 5
            if PLOT_TOP + 2 <= ly <= PLOT_BOT - 12:
                feui.draw_text(lx, ly, txt, th["muted"], "sm")

    def _render_area_shade(self, th):
        a, b, _ = self.area_range
        pa = max(0, self._px(a))
        pb = min(SCREEN_W - 1, self._px(b))
        ay = self._py(0.0)
        ay_c = max(PLOT_TOP, min(PLOT_BOT, ay))
        col = th["accent_bg"]
        for c in range(pa, pb + 1, 2):
            x = self._col_x(c)
            y = self._eval_f(self.trace_idx, x)
            if y is None:
                continue
            py = max(PLOT_TOP, min(PLOT_BOT, self._py(y)))
            y0 = min(py, ay_c)
            y1 = max(py, ay_c)
            if y1 > y0:
                feui.fill_rect(c, y0, 2, y1 - y0, col)

    def _draw_clipped_seg(self, x1, y1, x2, y2, color):
        # Quick reject
        if (y1 < PLOT_TOP and y2 < PLOT_TOP) or (y1 > PLOT_BOT and y2 > PLOT_BOT):
            return
        if (x1 < 0 and x2 < 0) or (x1 >= SCREEN_W and x2 >= SCREEN_W):
            return
        # Clip y to [PLOT_TOP, PLOT_BOT]
        dx = x2 - x1
        dy = y2 - y1
        if y1 < PLOT_TOP and dy != 0:
            t = float(PLOT_TOP - y1) / float(dy)
            x1 = int(round(x1 + dx * t))
            y1 = PLOT_TOP
        elif y1 > PLOT_BOT and dy != 0:
            t = float(PLOT_BOT - y1) / float(dy)
            x1 = int(round(x1 + dx * t))
            y1 = PLOT_BOT
        dx = x2 - x1
        dy = y2 - y1
        if y2 < PLOT_TOP and dy != 0:
            t = float(PLOT_TOP - y1) / float(dy)
            x2 = int(round(x1 + dx * t))
            y2 = PLOT_TOP
        elif y2 > PLOT_BOT and dy != 0:
            t = float(PLOT_BOT - y1) / float(dy)
            x2 = int(round(x1 + dx * t))
            y2 = PLOT_BOT
        if x1 < 0:
            x1 = 0
        if x1 >= SCREEN_W:
            x1 = SCREEN_W - 1
        if x2 < 0:
            x2 = 0
        if x2 >= SCREEN_W:
            x2 = SCREEN_W - 1
        feui.draw_line(x1, y1, x2, y2, color)

    def _render_funcs(self, th):
        step = 2
        for idx in range(len(self.compiled)):
            col = self._curve_color(idx)
            prev_x = None
            prev_y = None
            prev_val = None
            yspan = self.vy1 - self.vy0
            for px in range(0, SCREEN_W, step):
                x = self._col_x(px)
                y = self._eval_f(idx, x)
                if y is None:
                    prev_x = None
                    prev_y = None
                    prev_val = None
                    continue
                py = self._py(y)
                if prev_x is not None:
                    # Detect vertical asymptote jump
                    if abs(y - prev_val) < yspan * 3.5 or (y * prev_val >= 0):
                        self._draw_clipped_seg(prev_x, prev_y, px, py, col)
                        # Slight thickness for crisp readability
                        if PLOT_TOP <= py + 1 <= PLOT_BOT and PLOT_TOP <= prev_y + 1 <= PLOT_BOT:
                            self._draw_clipped_seg(prev_x, prev_y + 1, px, py + 1, col)
                prev_x = px
                prev_y = py
                prev_val = y

    def _render_implicit(self, th):
        import fegrx; return fegrx._render_implicit(self, th)

    def _render_param_polar(self, th):
        import fegrx; return fegrx._render_param_polar(self, th)

    def _render_field(self, th):
        import fegrx; return fegrx._render_field(self, th)

    def _render_key_points(self, th):
        import fegrx; return fegrx._render_key_points(self, th)

    def _render_overlays_on_plot(self, th):
        import fegrx; return fegrx._render_overlays_on_plot(self, th)

    def _render_readout(self, th):
        lines = []
        if self.trace_on:
            pt = self._trace_pt()
            if self.mode == "polar":
                r = self._eval_polar_r(self.tx)
                s = "\u03b8=" + _fmt_num(self.tx, 4) + "  r=" + (_fmt_num(r, 4) if r is not None else "undef")
            elif self.mode == "param":
                if pt:
                    s = "t=" + _fmt_num(self.tx, 3) + "  (" + _fmt_num(pt[0], 3) + ", " + _fmt_num(pt[1], 3) + ")"
                else:
                    s = "t=" + _fmt_num(self.tx, 3) + "  undef"
            else:
                if pt:
                    s = "x=" + _fmt_num(pt[0], 4) + "  y=" + _fmt_num(pt[1], 4)
                else:
                    s = "x=" + _fmt_num(self.tx, 4) + "  y=undef"
            lines.append(s)

            if self.tan_on or self.norm_on or self.osc_on:
                m, R, _ = self._trace_slope_and_radius()
                parts = []
                if (self.tan_on or self.norm_on) and m is not None:
                    parts.append("m=" + _fmt_num(m, 4))
                if self.osc_on:
                    parts.append("R=" + (_fmt_num(R, 4) if R is not None else "\u221e"))
                if parts:
                    lines.append("  ".join(parts))

        if self.readout_note:
            lines.append(self.readout_note)

        if not lines:
            return
        lh = feui.line_height("sm")
        box_h = len(lines) * (lh + 2) + 4
        y0 = PLOT_BOT - box_h - 2
        feui.fill_rect(4, y0, SCREEN_W - 8, box_h, th["card_bg"])
        feui.draw_rect(4, y0, SCREEN_W - 8, box_h, th["border"])
        y = y0 + 2
        for i, ln in enumerate(lines):
            col = th["accent"] if (i == len(lines) - 1 and self.readout_note) else th["fg"]
            feui.draw_text(8, y, ln[:48], col, "sm")
            y += lh + 2

    def _render_menu_overlay(self, th):
        import fegrx; return fegrx._render_menu_overlay(self, th)

    def _render_prompt_overlay(self, th):
        import fegrx; return fegrx._render_prompt_overlay(self, th)

    def _render_table(self, th):
        import fegrx; return fegrx._render_table(self, th)
