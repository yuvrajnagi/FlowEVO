import gc
import math
import sys

import feui
import fenum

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


_fmt_num = feui._fmt_short


def _nice_step(span, pixels, min_px):
    if span <= 0 or pixels <= 0:
        return 1.0
    raw = span * float(min_px) / float(pixels)
    if raw <= 0 or not _is_finite(raw):
        return 1.0
    mag, k = 1.0, 0
    while mag * 10.0 <= raw and k < 40:
        mag *= 10.0
        k += 1
    k = 0
    while mag > raw and k < 40:
        mag /= 10.0
        k += 1
    r = raw / mag
    mult = 1.0 if r <= 1.0 else (2.0 if r <= 2.0 else (5.0 if r <= 5.0 else 10.0))
    return mult * mag


def _parse_float_expr(s, env=None, angle_mode="rad"):
    if not s:
        return None
    txt = s.strip()
    if not txt:
        return None
    v = fenum.eval_float(txt, None, env=env, angle_mode=angle_mode)
    if _is_finite(v):
        return float(v)
    try:
        return float(txt)
    except Exception:
        return None


def _compile_expr(expr_str):
    c = fenum.compile_float(expr_str)
    return c if c is not None else expr_str


def _detect_mode_and_parse(raw_expr):
    s = (raw_expr or "").strip()
    if not s:
        return "func", ["x^3 - 3*x"]
    low = s.lower()
    if not any(t in low for t in ("plot", "graph(", "=", "y'", "dy/dx", "theta", "\u03b8", "[", ";", ",")):
        return "func", [s]
    import fegrut
    res = fegrut.detect_mode_and_parse(s)
    if getattr(gc, "mem_free", None) is not None:
        sys.modules.pop("fegrut", None)
        gc.collect()
    return res


class GraphScreen:
    """Interactive 320x240 FlowCE Graph Screen (event-driven step_key + render)."""

    def __init__(self, app, expr_str="x^3 - 3*x", mode=None, points=None):
        self.app = app
        self.raw_expr = expr_str or "x^3 - 3*x"
        self.mode = "func"
        self.exprs = []
        self.compiled = []
        self.vx0, self.vx1, self.vy0, self.vy1 = -10.0, 10.0, -6.5, 6.5
        self.t0, self.t1 = 0.0, 2.0 * math.pi
        self.grid_on, self.trace_on, self.trace_idx, self.tx = True, False, 0, 0.0
        self.labels_on, self.key_points, self.kp_dirty = True, [], True
        self.tan_on = self.norm_on = self.osc_on = False
        self.area_range = self.minmax_pts = None
        self.readout_note = self.status_msg = ""
        self.data_points = points or []
        self.field_ics = [(0.0, 1.0)]
        self.field_curves = []
        self.deriv_added = False
        self.overlay = None
        self.menu_sel = self.menu_scroll = self.menu_anchor = 0
        self.menu_items = []
        self.menu_title = ""
        self.table_x0, self.table_step = -4.0, 1.0
        self.prompt_queue = []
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
        cols = (
            th.get("curve1", th["accent"]),
            th.get("curve2", th["error"]),
            th.get("curve3", th["ok"]),
            th.get("accent", (36, 92, 204)),
        )
        return cols[idx & 3]

    def set_expr(self, expr_str, mode=None):
        self.raw_expr = (expr_str or "x^3 - 3*x").strip()
        det_mode, parts = _detect_mode_and_parse(self.raw_expr)
        self.mode = mode if mode else det_mode
        if self.mode == "param" and len(parts) < 2:
            parts = [parts[0] if parts else "3*cos(t)", "2*sin(t)"]
        self.exprs = [p.replace("\u03b8", "theta") for p in parts if p] or ["x"]
        self.compiled = [_compile_expr(e) for e in self.exprs]
        self.trace_on = self.tan_on = self.norm_on = self.osc_on = self.deriv_added = False
        self.area_range = self.minmax_pts = None
        self.readout_note = ""
        self.kp_dirty = True
        self.key_points = []
        self.trace_idx = 0

        if self.mode == "func":
            self.vx0, self.vx1, self.vy0, self.vy1 = -6.0, 6.0, -6.0, 6.0
            self._auto_window_func()
            self.tx = 0.0
        elif self.mode == "implicit":
            self.vx0, self.vx1 = -8.0, 8.0
            self._square_view()
            self.tx = 0.0
        elif self.mode in ("param", "polar"):
            self.t0, self.t1 = 0.0, 2.0 * math.pi
            self._fit_parametric_or_polar()
            self.tx = self.t0 if self.mode == "param" else 0.0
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
        for i in range(min(len(xs), len(ys))):
            try:
                self.data_points.append((float(xs[i]), float(ys[i])))
            except Exception:
                pass
        if fit_expr:
            self.set_expr(fit_expr, mode="func")
        else:
            self.mode, self.exprs, self.compiled = "func", [], []
        self._fit_data_points()

    def _fit_data_points(self):
        if not self.data_points:
            return
        xs = [p[0] for p in self.data_points]
        ys = [p[1] for p in self.data_points]
        xlo, xhi, ylo, yhi = min(xs), max(xs), min(ys), max(ys)
        dx, dy = max(1.0, (xhi - xlo) * 0.2), max(1.0, (yhi - ylo) * 0.25)
        self.vx0, self.vx1, self.vy0, self.vy1 = xlo - dx, xhi + dx, ylo - dy, yhi + dy

    def _eval_f(self, idx, x):
        if idx < 0 or idx >= len(self.compiled):
            return None
        return fenum.eval_float(self.compiled[idx], {"x": x}, env=self._env(), angle_mode=self._angle())

    def _eval_xy(self, idx, x, y):
        if idx < 0 or idx >= len(self.compiled):
            return None
        return fenum.eval_float(self.compiled[idx], {"x": x, "y": y}, env=self._env(), angle_mode=self._angle())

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
        env, ang = self._env(), self._angle()
        if self.mode == "param" and len(self.compiled) >= 2:
            vm = {"t": t, "x": t}
            x = fenum.eval_float(self.compiled[0], vm, env=env, angle_mode=ang)
            y = fenum.eval_float(self.compiled[1], vm, env=env, angle_mode=ang)
            if x is not None and y is not None:
                return (x, y)
        elif self.mode == "polar" and self.compiled:
            r = fenum.eval_float(self.compiled[0], {"theta": t, "t": t, "x": t}, env=env, angle_mode=ang)
            if r is not None:
                return (r * math.cos(t), r * math.sin(t))
        return None

    def _eval_polar_r(self, th):
        if not self.compiled:
            return None
        return fenum.eval_float(self.compiled[0], {"theta": th, "t": th, "x": th}, env=self._env(), angle_mode=self._angle())

    def _auto_window_func(self):
        if not self.compiled:
            return
        vals, in_view, n = [], 0, 64
        for i in range(n + 1):
            y = self._eval_f(0, self.vx0 + (self.vx1 - self.vx0) * i / float(n))
            if y is not None and abs(y) < 1e4:
                vals.append(y)
                if -6.0 <= y <= 6.0:
                    in_view += 1
        if not vals:
            self.vx0, self.vx1, self.vy0, self.vy1 = -10.0, 10.0, -10.0, 10.0
            return
        lo, hi = min(vals), max(vals)
        if in_view * 4 >= len(vals) and (hi - lo) >= 2.5:
            self.vy0, self.vy1 = -6.0, 6.0
            return
        vals.sort()
        lo, hi = vals[max(0, len(vals) // 10)], vals[min(len(vals) - 1, len(vals) * 9 // 10)]
        if hi - lo < 1e-4:
            lo, hi = lo - 3.0, hi + 3.0
        pad = (hi - lo) * 0.35
        self.vy0, self.vy1 = lo - pad, hi + pad

    def _fit_y(self):
        if not self.compiled:
            return
        lo = hi = None
        for idx in range(len(self.compiled)):
            for i in range(81):
                y = self._eval_f(idx, self.vx0 + (self.vx1 - self.vx0) * i / 80.0)
                if y is not None and abs(y) < 1e5:
                    lo = y if (lo is None or y < lo) else lo
                    hi = y if (hi is None or y > hi) else hi
        if lo is None:
            self.vy0, self.vy1 = -10.0, 10.0
            return
        if hi - lo < 1e-4:
            lo, hi = lo - 2.0, hi + 2.0
        pad = (hi - lo) * 0.25
        self.vy0, self.vy1 = lo - pad, hi + pad

    def _fit_parametric_or_polar(self):
        xlo = xhi = ylo = yhi = None
        for i in range(121):
            pt = self._eval_param_pt(self.t0 + (self.t1 - self.t0) * i / 120.0)
            if pt is None or abs(pt[0]) > 1e4 or abs(pt[1]) > 1e4:
                continue
            x, y = pt
            xlo = x if (xlo is None or x < xlo) else xlo
            xhi = x if (xhi is None or x > xhi) else xhi
            ylo = y if (ylo is None or y < ylo) else ylo
            yhi = y if (yhi is None or y > yhi) else yhi
        if xlo is None:
            self.vx0, self.vx1 = -5.0, 5.0
            self._square_view()
            return
        cx, cy = 0.5 * (xlo + xhi), 0.5 * (ylo + yhi)
        w, h = max(2.0, (xhi - xlo) * 1.35), max(2.0, (yhi - ylo) * 1.35)
        aspect = float(SCREEN_W) / float(PLOT_H)
        if w / h < aspect:
            w = h * aspect
        else:
            h = w / aspect
        self.vx0, self.vx1, self.vy0, self.vy1 = cx - w * 0.5, cx + w * 0.5, cy - h * 0.5, cy + h * 0.5

    def _square_view(self):
        cy = 0.5 * (self.vy0 + self.vy1)
        h = (self.vx1 - self.vx0) * float(PLOT_H) / float(SCREEN_W)
        self.vy0, self.vy1 = cy - h * 0.5, cy + h * 0.5

    def _px(self, x):
        return int(round((x - self.vx0) * (SCREEN_W - 1) / (self.vx1 - self.vx0)))

    def _py(self, y):
        return int(round(PLOT_TOP + (self.vy1 - y) * (PLOT_H - 1) / (self.vy1 - self.vy0)))

    def _col_x(self, px):
        return self.vx0 + (self.vx1 - self.vx0) * float(px) / float(SCREEN_W - 1)

    def _bisect(self, fn, a, b, iters=22):
        fa, fb = fn(a), fn(b)
        if fa is None or fb is None:
            return None
        if abs(fa) < 1e-9:
            return a
        if abs(fb) < 1e-9:
            return b
        if fa * fb > 0:
            return None
        lo, hi, flo = a, b, fa
        for _ in range(iters):
            mid = 0.5 * (lo + hi)
            fm = fn(mid)
            if fm is None or abs(fm) < 1e-9:
                return mid
            if flo * fm <= 0:
                hi = mid
            else:
                lo, flo = mid, fm
        return 0.5 * (lo + hi)

    def _slope_func(self, idx, x):
        h = max(1e-5, (self.vx1 - self.vx0) / 4000.0)
        y1, y2 = self._eval_f(idx, x - h), self._eval_f(idx, x + h)
        return None if (y1 is None or y2 is None) else (y2 - y1) / (2.0 * h)

    def _curv_func(self, idx, x):
        H = max(1e-4, (self.vx1 - self.vx0) / 100.0)
        y0 = self._eval_f(idx, x)
        ym1, yp1 = self._eval_f(idx, x - H), self._eval_f(idx, x + H)
        ym2, yp2 = self._eval_f(idx, x - 2.0 * H), self._eval_f(idx, x + 2.0 * H)
        if None in (y0, ym1, yp1, ym2, yp2):
            return None
        return (4.0 * (yp1 - 2.0 * y0 + ym1) / (H * H) - (yp2 - 2.0 * y0 + ym2) / (4.0 * H * H)) / 3.0

    def _recompute_field_curves(self):
        import fegrx; return fegrx._recompute_field_curves(self)

    def detect_key_points(self):
        try:
            import fegrx; return fegrx.detect_key_points(self)
        except MemoryError:
            self.key_points, self.kp_dirty = [], False
            gc.collect()

    def _trace_pt(self):
        if self.mode == "func":
            y = self._eval_f(self.trace_idx, self.tx)
            return None if y is None else (self.tx, y)
        if self.mode in ("param", "polar"):
            return self._eval_param_pt(self.tx)
        if self.mode == "field" and self.field_curves:
            pts = self.field_curves[self.trace_idx % len(self.field_curves)]
            if pts:
                return min(pts, key=lambda p: abs(p[0] - self.tx))
        return None

    def _trace_slope_and_radius(self):
        import fegrx; return fegrx._trace_slope_and_radius(self)

    def _simpson(self, idx, a, b, n=64):
        import fegrx; return fegrx._simpson(self, idx, a, b, n)

    def set_area(self, a, b):
        import fegrx; return fegrx.set_area(self, a, b)

    def compute_interval_minmax(self, a, b):
        import fegrx; return fegrx.compute_interval_minmax(self, a, b)

    def toggle_trace(self):
        self.trace_on = not self.trace_on
        if self.trace_on:
            self.tx = self.t0 if self.mode in ("param", "polar") else 0.5 * (self.vx0 + self.vx1)

    def toggle_tangent(self):
        self.tan_on = not self.tan_on
        if self.tan_on and not self.trace_on:
            self.toggle_trace()

    def toggle_normal(self):
        self.norm_on = not self.norm_on
        if self.norm_on and not self.trace_on:
            self.toggle_trace()

    def toggle_osculating(self):
        self.osc_on = not self.osc_on
        if self.osc_on:
            self._square_view()
            if not self.trace_on:
                self.toggle_trace()

    def toggle_labels(self):
        self.labels_on = not self.labels_on

    def _open_zoom_menu(self): import fegrut; return fegrut._open_zoom_menu(self)
    def _open_points_menu(self): import fegrut; return fegrut._open_points_menu(self)
    def _open_more_menu(self): import fegrut; return fegrut._open_more_menu(self)
    def _open_modes_menu(self): import fegrut; return fegrut._open_modes_menu(self)
    def _open_table(self): import fegrut; return fegrut._open_table(self)
    def _start_prompt(self, specs, done_cb): import fegrut; return fegrut._start_prompt(self, specs, done_cb)
    def _exec_zoom(self, idx): import fegrut; return fegrut._exec_zoom(self, idx)
    def _apply_window_prompt(self, vals): import fegrut; return fegrut._apply_window_prompt(self, vals)
    def _exec_points(self, idx): import fegrut; return fegrut._exec_points(self, idx)
    def _apply_field_ic(self, vals): import fegrut; return fegrut._apply_field_ic(self, vals)
    def _apply_area_prompt(self, vals): import fegrut; return fegrut._apply_area_prompt(self, vals)
    def _apply_minmax_prompt(self, vals): import fegrut; return fegrut._apply_minmax_prompt(self, vals)
    def _apply_value_at_prompt(self, vals): import fegrut; return fegrut._apply_value_at_prompt(self, vals)
    def _exec_more(self, idx): import fegrut; return fegrut._exec_more(self, idx)
    def _exec_modes(self, idx): import fegrut; return fegrut._exec_modes(self, idx)
    def _apply_edit_expr(self, vals): import fegrut; return fegrut._apply_edit_expr(self, vals)

    def _zoom_at(self, cx, cy, factor):
        w, h = (self.vx1 - self.vx0) * factor, (self.vy1 - self.vy0) * factor
        if w < 1e-4 or w > 1e6 or h < 1e-4 or h > 1e6:
            return
        self.vx0, self.vx1 = cx + (self.vx0 - cx) * factor, cx + (self.vx1 - cx) * factor
        self.vy0, self.vy1 = cy + (self.vy0 - cy) * factor, cy + (self.vy1 - cy) * factor
        self.kp_dirty = True
        if self.mode == "field":
            self._recompute_field_curves()

    def _follow_trace(self):
        pt = self._trace_pt()
        if pt is None:
            return
        x, y = pt
        w, h = self.vx1 - self.vx0, self.vy1 - self.vy0
        if x < self.vx0 + w * 0.08 or x > self.vx1 - w * 0.08:
            self.vx0, self.vx1, self.kp_dirty = x - w * 0.5, x + w * 0.5, True
        if y < self.vy0 + h * 0.1 or y > self.vy1 - h * 0.1:
            self.vy0, self.vy1, self.kp_dirty = y - h * 0.5, y + h * 0.5, True

    def step_key(self, key):
        self.status_msg = ""
        if self.overlay is not None:
            import fegrut
            return fegrut.step_overlay_key(self, key)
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
        if key in ("+", "-", "neg"):
            cx, cy = 0.5 * (self.vx0 + self.vx1), 0.5 * (self.vy0 + self.vy1)
            if self.trace_on:
                pt = self._trace_pt()
                if pt:
                    cx, cy = pt
            self._zoom_at(cx, cy, 0.75 if key == "+" else 1.333333)
            return None
        if self.trace_on:
            if key in ("left", "right"):
                d = 1.0 if key == "right" else -1.0
                if self.mode in ("param", "polar"):
                    self.tx = max(self.t0, min(self.t1, self.tx + d * (self.t1 - self.t0) / 48.0))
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
            if key == "enter" and self.mode == "func":
                if self.kp_dirty:
                    self.detect_key_points()
                if self.key_points:
                    nxt = next((kp for kp in self.key_points if kp["x"] > self.tx + 1e-4), self.key_points[0])
                    self.tx = nxt["x"]
                    self.readout_note = nxt["kind"] + " " + nxt["exact"]
                    self._follow_trace()
                return None
        else:
            dx, dy = (self.vx1 - self.vx0) * 0.14, (self.vy1 - self.vy0) * 0.14
            if key == "left":
                self.vx0 -= dx; self.vx1 -= dx; self.kp_dirty = True
            elif key == "right":
                self.vx0 += dx; self.vx1 += dx; self.kp_dirty = True
            elif key == "up":
                self.vy0 += dy; self.vy1 += dy; self.kp_dirty = True
            elif key == "down":
                self.vy0 -= dy; self.vy1 -= dy; self.kp_dirty = True
            if self.mode == "field" and key in ("left", "right", "up", "down"):
                self._recompute_field_curves()
        return None

    def render(self):
        th = self._theme()
        feui.clear(th["bg"])
        if self.overlay == "table":
            import fegrut
            fegrut._render_table(self, th)
            feui.flush()
            return
        if self.mode == "func" and self.kp_dirty and self.compiled:
            self.detect_key_points()
        mtags = {"implicit": "CONIC", "param": "PARAM", "polar": "POLAR", "field": "FIELD"}
        mode_tag = mtags.get(self.mode, "TRACE" if self.trace_on else "PAN")
        feui.draw_chrome_header(self.status_msg or ("GRAPH  " + mode_tag), "FlowEvo", th)
        self._render_grid_axes(th)
        if self.mode == "func" and self.area_range is not None and self.compiled:
            self._render_area_shade(th)
        if self.mode == "func":
            self._render_funcs(th)
        else:
            import fegrx
            if self.mode == "implicit":
                fegrx._render_implicit(self, th)
            elif self.mode in ("param", "polar"):
                fegrx._render_param_polar(self, th)
            elif self.mode == "field":
                fegrx._render_field(self, th)
        if self.data_points:
            for (dx, dy) in self.data_points:
                px, py = self._px(dx), self._py(dy)
                if 2 <= px < SCREEN_W - 2 and PLOT_TOP + 2 <= py < PLOT_BOT - 2:
                    feui.draw_circle(px, py, 3, th["fg"], fill=True)
        if self.trace_on:
            import fegrx
            fegrx._render_overlays_on_plot(self, th)
        if self.mode == "func" and self.key_points:
            import fegrx
            fegrx._render_key_points(self, th)
        if self.minmax_pts:
            for (mx, my, _) in self.minmax_pts:
                px, py = self._px(mx), self._py(my)
                if 0 <= px < SCREEN_W and PLOT_TOP <= py < PLOT_BOT:
                    feui.draw_circle(px, py, 4, th["error"], fill=True)
        if self.trace_on:
            pt = self._trace_pt()
            if pt is not None:
                tpx, tpy = self._px(pt[0]), self._py(pt[1])
                if 0 <= tpx < SCREEN_W and PLOT_TOP <= tpy <= PLOT_BOT:
                    feui.draw_circle(tpx, tpy, 4, th["accent"], fill=True)
                    feui.draw_circle(tpx, tpy, 5, th["fg"], fill=False)
        self._render_readout(th)
        atab = {"zoom": 1, "points": 2, "more": 4, "modes": 4}.get(self.overlay, 0)
        feui.draw_softkeys(["trace" if self.trace_on else "pan", "zoom", "points", "table", "more"], atab, th)
        if self.overlay in ("zoom", "points", "more", "modes"):
            import fegrut
            fegrut._render_menu_overlay(self, th)
        elif self.overlay == "prompt":
            import fegrut
            fegrut._render_prompt_overlay(self, th)
        feui.flush()

    def _render_grid_axes(self, th):
        sx = _nice_step(self.vx1 - self.vx0, SCREEN_W, 52)
        sy = _nice_step(self.vy1 - self.vy0, PLOT_H, 40)
        ax, ay = self._px(0.0), self._py(0.0)
        if self.grid_on:
            k0, k1 = int(math.ceil(self.vx0 / sx)), int(math.floor(self.vx1 / sx))
            for k in range(k0, min(k1 + 1, k0 + 25)):
                px = self._px(k * sx)
                if 0 <= px < SCREEN_W:
                    feui.draw_line(px, PLOT_TOP, px, PLOT_BOT, th["grid"])
            k0, k1 = int(math.ceil(self.vy0 / sy)), int(math.floor(self.vy1 / sy))
            for k in range(k0, min(k1 + 1, k0 + 20)):
                py = self._py(k * sy)
                if PLOT_TOP <= py <= PLOT_BOT:
                    feui.draw_line(0, py, SCREEN_W - 1, py, th["grid"])
        if 0 <= ax < SCREEN_W:
            feui.draw_line(ax, PLOT_TOP, ax, PLOT_BOT, th["muted"])
        if PLOT_TOP <= ay <= PLOT_BOT:
            feui.draw_line(0, ay, SCREEN_W - 1, ay, th["muted"])
        lbl_y = max(PLOT_TOP + 2, min(PLOT_BOT - 12, ay + 3))
        k0, k1 = int(math.ceil(self.vx0 / sx)), int(math.floor(self.vx1 / sx))
        last_x = -50
        for k in range(k0, min(k1 + 1, k0 + 25)):
            if k == 0:
                continue
            val = k * sx
            txt = _fmt_num(val, 4)
            tw = feui.text_width(txt, "sm")
            lx = self._px(val) - tw // 2
            if lx > last_x + 6 and lx >= 2 and lx + tw <= SCREEN_W - 2:
                feui.draw_text(lx, lbl_y, txt, th["muted"], "sm")
                last_x = lx + tw
        k0, k1 = int(math.ceil(self.vy0 / sy)), int(math.floor(self.vy1 / sy))
        for k in range(k0, min(k1 + 1, k0 + 20)):
            if k == 0:
                continue
            val = k * sy
            txt = _fmt_num(val, 4)
            tw = feui.text_width(txt, "sm")
            lx = 3 if ax < 6 else (SCREEN_W - tw - 3 if ax > SCREEN_W - 6 else (ax - tw - 4 if ax - tw - 4 >= 2 else ax + 4))
            ly = self._py(val) - 5
            if PLOT_TOP + 2 <= ly <= PLOT_BOT - 12:
                feui.draw_text(lx, ly, txt, th["muted"], "sm")

    def _render_area_shade(self, th):
        a, b, _ = self.area_range
        pa, pb = max(0, self._px(a)), min(SCREEN_W - 1, self._px(b))
        ay_c = max(PLOT_TOP, min(PLOT_BOT, self._py(0.0)))
        col = th["accent_bg"]
        for c in range(pa, pb + 1, 2):
            y = self._eval_f(self.trace_idx, self._col_x(c))
            if y is None:
                continue
            py = max(PLOT_TOP, min(PLOT_BOT, self._py(y)))
            y0, y1 = min(py, ay_c), max(py, ay_c)
            if y1 > y0:
                feui.fill_rect(c, y0, 2, y1 - y0, col)

    def _draw_clipped_seg(self, x1, y1, x2, y2, color):
        if (y1 < PLOT_TOP and y2 < PLOT_TOP) or (y1 > PLOT_BOT and y2 > PLOT_BOT):
            return
        if (x1 < 0 and x2 < 0) or (x1 >= SCREEN_W and x2 >= SCREEN_W):
            return
        dx, dy = x2 - x1, y2 - y1
        if y1 < PLOT_TOP and dy != 0:
            x1, y1 = int(round(x1 + dx * float(PLOT_TOP - y1) / float(dy))), PLOT_TOP
        elif y1 > PLOT_BOT and dy != 0:
            x1, y1 = int(round(x1 + dx * float(PLOT_BOT - y1) / float(dy))), PLOT_BOT
        dx, dy = x2 - x1, y2 - y1
        if y2 < PLOT_TOP and dy != 0:
            x2, y2 = int(round(x1 + dx * float(PLOT_TOP - y1) / float(dy))), PLOT_TOP
        elif y2 > PLOT_BOT and dy != 0:
            x2, y2 = int(round(x1 + dx * float(PLOT_BOT - y1) / float(dy))), PLOT_BOT
        feui.draw_line(max(0, min(SCREEN_W - 1, x1)), y1, max(0, min(SCREEN_W - 1, x2)), y2, color)

    def _render_funcs(self, th):
        yspan = self.vy1 - self.vy0
        for idx in range(len(self.compiled)):
            col = self._curve_color(idx)
            px0 = py0 = pv0 = None
            for px in range(0, SCREEN_W, 2):
                y = self._eval_f(idx, self._col_x(px))
                if y is None:
                    px0 = py0 = pv0 = None
                    continue
                py = self._py(y)
                if px0 is not None and (abs(y - pv0) < yspan * 3.5 or y * pv0 >= 0):
                    self._draw_clipped_seg(px0, py0, px, py, col)
                    if PLOT_TOP <= py + 1 <= PLOT_BOT and PLOT_TOP <= py0 + 1 <= PLOT_BOT:
                        self._draw_clipped_seg(px0, py0 + 1, px, py + 1, col)
                px0, py0, pv0 = px, py, y

    def _render_readout(self, th):
        lines = []
        if self.trace_on:
            pt = self._trace_pt()
            if self.mode == "polar":
                r = self._eval_polar_r(self.tx)
                s = "\u03b8=" + _fmt_num(self.tx, 4) + "  r=" + (_fmt_num(r, 4) if r is not None else "undef")
            elif self.mode == "param":
                s = "t=" + _fmt_num(self.tx, 3) + ("  (" + _fmt_num(pt[0], 3) + ", " + _fmt_num(pt[1], 3) + ")" if pt else "  undef")
            else:
                s = ("x=" + _fmt_num(pt[0], 4) + "  y=" + _fmt_num(pt[1], 4)) if pt else ("x=" + _fmt_num(self.tx, 4) + "  y=undef")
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
            feui.draw_text(8, y, ln[:48], th["accent"] if (i == len(lines) - 1 and self.readout_note) else th["fg"], "sm")
            y += lh + 2
