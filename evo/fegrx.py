# fegrx.py - Extended GraphScreen analysis, modes & overlays (lazy-loaded by fegrph)
import math
import feui
from fegrph import (
    SCREEN_W, SCREEN_H, HEADER_H, SOFTKEY_Y, PLOT_TOP, PLOT_BOT, PLOT_H,
    _is_finite, _fmt_num, _exact_nice_label, _parse_float_expr, _compile_expr,
)


def _recompute_field_curves(self):
    self.field_curves = []
    if self.mode != "field":
        return
    span = self.vx1 - self.vx0
    h = span / 80.0
    for (x0, y0) in self.field_ics:
        # Integrate forward and backward using RK4
        fwd = [(x0, y0)]
        x, y = x0, y0
        for _ in range(90):
            k1 = self._eval_slope_field(x, y)
            if k1 is None or abs(k1) > 1e4:
                break
            k2 = self._eval_slope_field(x + 0.5 * h, y + 0.5 * h * k1)
            if k2 is None:
                break
            k3 = self._eval_slope_field(x + 0.5 * h, y + 0.5 * h * k2)
            if k3 is None:
                break
            k4 = self._eval_slope_field(x + h, y + h * k3)
            if k4 is None:
                break
            y = y + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
            x = x + h
            if not _is_finite(y) or abs(y) > 1e4 or x > self.vx1 + span * 0.2:
                break
            fwd.append((x, y))
        bwd = []
        x, y = x0, y0
        for _ in range(90):
            k1 = self._eval_slope_field(x, y)
            if k1 is None or abs(k1) > 1e4:
                break
            k2 = self._eval_slope_field(x - 0.5 * h, y - 0.5 * h * k1)
            if k2 is None:
                break
            k3 = self._eval_slope_field(x - 0.5 * h, y - 0.5 * h * k2)
            if k3 is None:
                break
            k4 = self._eval_slope_field(x - h, y - h * k3)
            if k4 is None:
                break
            y = y - (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
            x = x - h
            if not _is_finite(y) or abs(y) > 1e4 or x < self.vx0 - span * 0.2:
                break
            bwd.append((x, y))
        bwd.reverse()
        self.field_curves.append(bwd + fwd)


def detect_key_points(self):
    self.key_points = []
    self.kp_dirty = False
    if self.mode != "func" or not self.compiled:
        return
    idx = self.trace_idx if self.trace_idx < len(self.compiled) else 0
    span = self.vx1 - self.vx0
    n = 120
    dx = span / float(n)
    xs = [self.vx0 + i * dx for i in range(n + 1)]
    ys = [self._eval_f(idx, x) for x in xs]
    tol_dup = span * 0.012

    def add_kp(kind, x, y):
        if not _is_finite(x) or not _is_finite(y):
            return
        if x < self.vx0 - 1e-4 or x > self.vx1 + 1e-4:
            return
        if abs(y) > 1e5:
            return
        for kp in self.key_points:
            if abs(kp["x"] - x) < tol_dup and abs(kp["y"] - y) < (self.vy1 - self.vy0) * 0.03:
                if kind not in kp["kind"]:
                    kp["kind"] = kp["kind"] + "/" + kind
                return
        xl = _exact_nice_label(x)
        yl = _exact_nice_label(y)
        self.key_points.append({
            "kind": kind,
            "x": x,
            "y": y,
            "f": idx,
            "label": "(" + _fmt_num(x, 3) + ", " + _fmt_num(y, 3) + ")",
            "exact": "(" + xl + ", " + yl + ")",
        })

    # 1. Zeros
    f_fn = lambda t: self._eval_f(idx, t)
    for i in range(n):
        y1, y2 = ys[i], ys[i + 1]
        if y1 is None or y2 is None:
            continue
        if abs(y1) < 1e-7:
            add_kp("Zero", xs[i], 0.0)
        elif y1 * y2 < 0 and abs(y2 - y1) < (self.vy1 - self.vy0) * 10.0:
            r = self._bisect(f_fn, xs[i], xs[i + 1])
            if r is not None:
                yr = f_fn(r)
                if yr is not None and abs(yr) < (self.vy1 - self.vy0) * 0.2:
                    add_kp("Zero", r, 0.0)
        elif i > 0 and ys[i - 1] is not None:
            # Touching root (even multiplicity)
            if abs(y1) < abs(ys[i - 1]) and abs(y1) <= abs(y2) and abs(y1) < (self.vy1 - self.vy0) * 0.02:
                # Refine min of |f|
                r = self._bisect(lambda t: self._slope_func(idx, t), xs[i - 1], xs[i + 1])
                if r is not None:
                    yr = f_fn(r)
                    if yr is not None and abs(yr) < 1e-3:
                        add_kp("Zero", r, 0.0)

    # 2. Local Extrema via f'(x) sign changes
    d1 = [self._slope_func(idx, x) for x in xs]
    df_fn = lambda t: self._slope_func(idx, t)
    for i in range(n):
        s1, s2 = d1[i], d1[i + 1]
        if s1 is None or s2 is None:
            continue
        if s1 * s2 < 0 and abs(s2 - s1) < 1e4:
            r = self._bisect(df_fn, xs[i], xs[i + 1])
            if r is not None:
                yr = f_fn(r)
                if yr is not None:
                    kind = "Local max" if s1 > 0 else "Local min"
                    add_kp(kind, r, yr)

    # 3. Inflection Points via f''(x) sign changes
    d2 = []
    for i in range(0, n + 1, 2):
        d2.append((xs[i], self._curv_func(idx, xs[i])))
    d2_fn = lambda t: self._curv_func(idx, t)
    for i in range(len(d2) - 1):
        x1, c1 = d2[i]
        x2, c2 = d2[i + 1]
        if c1 is None or c2 is None:
            continue
        if c1 * c2 < 0 and abs(c2 - c1) < 1e4:
            r = self._bisect(d2_fn, x1, x2, iters=18)
            if r is not None:
                yr = f_fn(r)
                if yr is not None:
                    add_kp("Inflection", r, yr)

    # 4. y-intercept if x=0 is inside view
    if self.vx0 <= 0.0 <= self.vx1:
        y0 = f_fn(0.0)
        if y0 is not None:
            add_kp("y-int", 0.0, y0)

    # 5. Intersections if 2+ curves
    if len(self.compiled) >= 2:
        diff_fn = lambda t: (
            (self._eval_f(0, t) - self._eval_f(1, t))
            if (self._eval_f(0, t) is not None and self._eval_f(1, t) is not None)
            else None
        )
        prev = diff_fn(xs[0])
        for i in range(n):
            cur = diff_fn(xs[i + 1])
            if prev is not None and cur is not None and prev * cur < 0:
                r = self._bisect(diff_fn, xs[i], xs[i + 1])
                if r is not None:
                    yr = self._eval_f(0, r)
                    if yr is not None:
                        add_kp("Intersect", r, yr)
            prev = cur

    self.key_points.sort(key=lambda kp: kp["x"])
    if len(self.key_points) > 16:
        self.key_points = self.key_points[:16]


def _trace_slope_and_radius(self):
    pt = self._trace_pt()
    if pt is None:
        return None, None, None
    x, y = pt
    if self.mode == "func":
        m = self._slope_func(self.trace_idx, x)
        y2 = self._curv_func(self.trace_idx, x)
        if m is None:
            return None, None, None
        R = None
        center = None
        if y2 is not None and abs(y2) > 1e-7:
            s = 1.0 + m * m
            R = (s * math.sqrt(s)) / abs(y2)
            cx = x - m * s / y2
            cy = y + s / y2
            center = (cx, cy)
        return m, R, center
    if self.mode in ("param", "polar"):
        h = (self.t1 - self.t0) / 2000.0
        H = (self.t1 - self.t0) / 100.0
        pa = self._eval_param_pt(self.tx - h)
        pb = self._eval_param_pt(self.tx + h)
        if pa is None or pb is None:
            return None, None, None
        dx = (pb[0] - pa[0]) / (2.0 * h)
        dy = (pb[1] - pa[1]) / (2.0 * h)
        m = None if abs(dx) < 1e-6 else dy / dx
        pc = self._eval_param_pt(self.tx - H)
        pd = self._eval_param_pt(self.tx + H)
        R = None
        center = None
        if pc is not None and pd is not None:
            ddx = (pd[0] - 2.0 * x + pc[0]) / (H * H)
            ddy = (pd[1] - 2.0 * y + pc[1]) / (H * H)
            s = dx * dx + dy * dy
            det = dx * ddy - dy * ddx
            if abs(det) > 1e-7:
                R = (s * math.sqrt(s)) / abs(det)
                cx = x - dy * s / det
                cy = y + dx * s / det
                center = (cx, cy)
        return m, R, center
    if self.mode == "field":
        m = self._eval_slope_field(x, y)
        return m, None, None
    return None, None, None


def _simpson(self, idx, a, b, n=64):
    if a == b:
        return 0.0
    sign = 1.0
    if b < a:
        a, b = b, a
        sign = -1.0
    h = (b - a) / float(n)
    total = 0.0
    for i in range(n + 1):
        x = a + i * h
        y = self._eval_f(idx, x)
        if y is None:
            return None
        w = 1.0 if (i == 0 or i == n) else (4.0 if (i & 1) else 2.0)
        total += w * y
    return sign * total * h / 3.0


def set_area(self, a, b):
    if a > b:
        a, b = b, a
    lbl = ""
    if self.mode == "func" and self.exprs:
        try:
            cmd = "integrate(" + self.exprs[self.trace_idx] + ", x, " + _fmt_num(a, 5) + ", " + _fmt_num(b, 5) + ")"
            import fecas
            res = fecas.eval_cas(cmd, env=self._env(), simplify=True, angle_mode=self._angle())
            if res.get("ok") and res.get("exact"):
                lbl = res["exact"]
                if res.get("approx") and res["approx"] != lbl:
                    lbl = lbl + " \u2248 " + res["approx"]
        except Exception:
            lbl = ""
        if not lbl:
            v = self._simpson(self.trace_idx, a, b)
            lbl = _fmt_num(v, 5) if v is not None else "?"
    self.area_range = (a, b, lbl)
    self.readout_note = "Area[" + _fmt_num(a, 3) + "," + _fmt_num(b, 3) + "] = " + lbl


def compute_interval_minmax(self, a, b):
    if a > b:
        a, b = b, a
    if self.mode != "func" or not self.compiled:
        return
    idx = self.trace_idx
    cands = [a, b]
    n = 60
    dx = (b - a) / float(n)
    prev_s = self._slope_func(idx, a)
    for i in range(1, n + 1):
        x = a + i * dx
        s = self._slope_func(idx, x)
        if prev_s is not None and s is not None and prev_s * s <= 0:
            r = self._bisect(lambda t: self._slope_func(idx, t), x - dx, x, iters=16)
            if r is not None:
                cands.append(r)
        prev_s = s
    best_max = None
    best_min = None
    for cx in cands:
        cy = self._eval_f(idx, cx)
        if cy is None:
            continue
        if best_max is None or cy > best_max[1]:
            best_max = (cx, cy)
        if best_min is None or cy < best_min[1]:
            best_min = (cx, cy)
    if best_max and best_min:
        self.minmax_pts = [(best_max[0], best_max[1], "Max"), (best_min[0], best_min[1], "Min")]
        self.readout_note = (
            "Max(" + _fmt_num(best_max[0], 3) + "," + _fmt_num(best_max[1], 3) + ") "
            "Min(" + _fmt_num(best_min[0], 3) + "," + _fmt_num(best_min[1], 3) + ")"
        )


def _render_implicit(self, th):
    # Marching squares on GxG pixel grid
    G = 6
    nx = (SCREEN_W - 1) // G + 2
    ny = (PLOT_H - 1) // G + 2
    pw = (self.vx1 - self.vx0) / float(SCREEN_W - 1)
    ph = (self.vy1 - self.vy0) / float(PLOT_H - 1)
    xs = [self.vx0 + i * G * pw for i in range(nx)]
    cx_off = (0, 1, 1, 0, 0)
    cy_off = (0, 0, 1, 1, 0)

    for idx in range(len(self.compiled)):
        col = self._curve_color(idx)
        y = self.vy1
        row_a = [self._eval_xy(idx, xs[i], y) for i in range(nx)]
        for r in range(ny - 1):
            py_top = PLOT_TOP + r * G
            y_next = self.vy1 - (r + 1) * G * ph
            row_b = [self._eval_xy(idx, xs[i], y_next) for i in range(nx)]
            for i in range(nx - 1):
                v0 = row_a[i]
                v1 = row_a[i + 1]
                v2 = row_b[i + 1]
                v3 = row_b[i]
                if v0 is None or v1 is None or v2 is None or v3 is None:
                    continue
                s0 = 1 if v0 >= 0 else -1
                s1 = 1 if v1 >= 0 else -1
                s2 = 1 if v2 >= 0 else -1
                s3 = 1 if v3 >= 0 else -1
                if s0 == s1 == s2 == s3:
                    continue
                vs = (v0, v1, v2, v3)
                ss = (s0, s1, s2, s3)
                pts = []
                for k in range(4):
                    nk = (k + 1) & 3
                    if ss[k] != ss[nk]:
                        denom = vs[k] - vs[nk]
                        t = 0.5 if abs(denom) < 1e-12 else vs[k] / denom
                        px_e = int(round((i + cx_off[k] + (cx_off[nk] - cx_off[k]) * t) * G))
                        py_e = int(round(py_top + (cy_off[k] + (cy_off[nk] - cy_off[k]) * t) * G))
                        pts.append((px_e, py_e))
                if len(pts) >= 2:
                    self._draw_clipped_seg(pts[0][0], pts[0][1], pts[1][0], pts[1][1], col)
                if len(pts) == 4:
                    self._draw_clipped_seg(pts[2][0], pts[2][1], pts[3][0], pts[3][1], col)
            row_a = row_b


def _render_param_polar(self, th):
    col = self._curve_color(0)
    n = 200
    prev = None
    for i in range(n + 1):
        t = self.t0 + (self.t1 - self.t0) * i / float(n)
        pt = self._eval_param_pt(t)
        if pt is None:
            prev = None
            continue
        px, py = self._px(pt[0]), self._py(pt[1])
        if prev is not None:
            if abs(px - prev[0]) < SCREEN_W and abs(py - prev[1]) < PLOT_H:
                self._draw_clipped_seg(prev[0], prev[1], px, py, col)
        prev = (px, py)


def _render_field(self, th):
    # 16 x 11 direction ticks
    cols = 16
    rows = 11
    seg_len = 6.0
    px_per_x = float(SCREEN_W - 1) / (self.vx1 - self.vx0)
    py_per_y = float(PLOT_H - 1) / (self.vy1 - self.vy0)
    for r in range(rows):
        py = PLOT_TOP + int((r + 0.5) * PLOT_H / float(rows))
        y = self.vy1 - (py - PLOT_TOP) * (self.vy1 - self.vy0) / float(PLOT_H - 1)
        for c in range(cols):
            px = int((c + 0.5) * SCREEN_W / float(cols))
            x = self.vx0 + px * (self.vx1 - self.vx0) / float(SCREEN_W - 1)
            m = self._eval_slope_field(x, y)
            if m is None:
                continue
            # Screen slope = -m * (py_per_y / px_per_x)
            sx_dir = 1.0
            sy_dir = -m * (py_per_y / px_per_x)
            mag = math.sqrt(sx_dir * sx_dir + sy_dir * sy_dir)
            if mag < 1e-9:
                continue
            dx = int(round(seg_len * sx_dir / mag))
            dy = int(round(seg_len * sy_dir / mag))
            self._draw_clipped_seg(px - dx, py - dy, px + dx, py + dy, th["muted"])

    # RK4 integral curves
    for idx, pts in enumerate(self.field_curves):
        col = self._curve_color(idx)
        prev = None
        for (x, y) in pts:
            px, py = self._px(x), self._py(y)
            if prev is not None:
                self._draw_clipped_seg(prev[0], prev[1], px, py, col)
            prev = (px, py)


def _render_key_points(self, th):
    placed = []  # list of (x0, y0, x1, y1)
    col = self._curve_color(self.trace_idx)
    for kp in self.key_points:
        px = self._px(kp["x"])
        py = self._py(kp["y"])
        if not (2 <= px < SCREEN_W - 2 and PLOT_TOP + 2 <= py <= PLOT_BOT - 2):
            continue
        feui.draw_circle(px, py, 3, col, fill=True)

    if not self.labels_on:
        return

    max_lbl_y = PLOT_BOT - (36 if (self.trace_on or self.readout_note) else 10)
    lh = feui.line_height("sm")
    for kp in self.key_points:
        px = self._px(kp["x"])
        py = self._py(kp["y"])
        if not (4 <= px < SCREEN_W - 4 and PLOT_TOP + 4 <= py <= PLOT_BOT - 4):
            continue
        txt = kp["label"]
        tw = feui.text_width(txt, "sm")
        bw = tw + 6
        bh = lh + 3
        if "min" in kp["kind"]:
            cands = [
                (px - bw // 2, py + 7),
                (px - bw // 2, py - bh - 7),
                (px + 6, py + 5),
                (px - bw - 6, py + 5),
            ]
        else:
            cands = [
                (px - bw // 2, py - bh - 7),
                (px - bw // 2, py + 7),
                (px + 6, py - bh - 4),
                (px - bw - 6, py - bh - 4),
            ]
        for (bx, by) in cands:
            if bx < 2 or bx + bw > SCREEN_W - 2 or by < PLOT_TOP + 2 or by + bh > max_lbl_y:
                continue
            hit = False
            for (ax0, ay0, ax1, ay1) in placed:
                if bx < ax1 + 2 and bx + bw + 2 > ax0 and by < ay1 + 2 and by + bh + 2 > ay0:
                    hit = True
                    break
            if not hit:
                feui.fill_rrect(bx, by, bw, bh, 3, th["card_bg"])
                feui.draw_rrect(bx, by, bw, bh, 3, th["border"])
                feui.draw_text(bx + 3, by + 2, txt, th["fg"], "sm")
                placed.append((bx, by, bx + bw, by + bh))
                break


def _render_overlays_on_plot(self, th):
    if not self.trace_on:
        return
    pt = self._trace_pt()
    if pt is None:
        if self.mode == "func":
            px = self._px(self.tx)
            if 0 <= px < SCREEN_W:
                feui.draw_line(px, PLOT_TOP, px, PLOT_BOT, th["accent_bg"])
        return
    x, y = pt
    m, R, center = self._trace_slope_and_radius()

    # Tangent line
    if self.tan_on and m is not None:
        ya = y + m * (self.vx0 - x)
        yb = y + m * (self.vx1 - x)
        self._draw_clipped_seg(0, self._py(ya), SCREEN_W - 1, self._py(yb), th["curve2"])

    # Normal line
    if self.norm_on and m is not None:
        if abs(m) < 1e-6:
            px = self._px(x)
            feui.draw_line(px, PLOT_TOP, px, PLOT_BOT, th["curve3"])
        else:
            mn = -1.0 / m
            ya = y + mn * (self.vx0 - x)
            yb = y + mn * (self.vx1 - x)
            self._draw_clipped_seg(0, self._py(ya), SCREEN_W - 1, self._py(yb), th["curve3"])

    # Osculating circle
    if self.osc_on and R is not None and center is not None and R < (self.vx1 - self.vx0) * 5.0:
        cx, cy = center
        nseg = 56
        prev = None
        for i in range(nseg + 1):
            ang = 2.0 * math.pi * i / float(nseg)
            px = self._px(cx + R * math.cos(ang))
            py = self._py(cy + R * math.sin(ang))
            if prev is not None:
                self._draw_clipped_seg(prev[0], prev[1], px, py, th["muted"])
            prev = (px, py)

    # Trace cursor dot
    tpx, tpy = self._px(x), self._py(y)
    if 0 <= tpx < SCREEN_W and PLOT_TOP <= tpy <= PLOT_BOT:
        feui.draw_circle(tpx, tpy, 4, th["accent"], fill=True)
        feui.draw_circle(tpx, tpy, 5, th["fg"], fill=False)


def _render_menu_overlay(self, th):
    n = len(self.menu_items)
    max_vis = 8
    if self.menu_sel < self.menu_scroll:
        self.menu_scroll = self.menu_sel
    elif self.menu_sel >= self.menu_scroll + max_vis:
        self.menu_scroll = self.menu_sel - max_vis + 1
    vis_items = self.menu_items[self.menu_scroll:self.menu_scroll + max_vis]
    rh = 18
    pw = 216
    ph = 20 + len(vis_items) * rh + 6
    px = self.menu_anchor * 64 + 32 - pw // 2
    if px < 4:
        px = 4
    if px + pw > SCREEN_W - 4:
        px = SCREEN_W - 4 - pw
    py = SOFTKEY_Y - ph - 2
    if py < HEADER_H + 2:
        py = HEADER_H + 2

    feui.fill_rect(px, py, pw, ph, th["card_bg"])
    feui.draw_rect(px, py, pw, ph, th["border"])
    feui.fill_rect(px + 1, py + 1, pw - 2, 17, th["accent_bg"])
    feui.draw_text(px + 6, py + 3, self.menu_title, th["accent"], "sm")

    for i, (lbl, hint) in enumerate(vis_items):
        real_i = self.menu_scroll + i
        ry = py + 20 + i * rh
        on = (real_i == self.menu_sel)
        if on:
            feui.fill_rect(px + 3, ry, pw - 6, rh - 1, th["sel_bg"])
            fg = th["sel_fg"]
            hcol = th["sel_fg"]
        else:
            fg = th["fg"]
            hcol = th["muted"]
        prefix = str(real_i + 1) + ": " if real_i < 9 else "   "
        feui.draw_text(px + 6, ry + 3, (prefix + lbl)[:24], fg, "sm")
        if hint:
            hw = feui.text_width(hint, "sm")
            feui.draw_text(px + pw - hw - 8, ry + 3, hint, hcol, "sm")


def _render_prompt_overlay(self, th):
    if not self.prompt_queue:
        return
    _, title, _ = self.prompt_queue[0]
    pw = 240
    ph = 68
    px = (SCREEN_W - pw) // 2
    py = (SCREEN_H - ph) // 2
    feui.fill_rect(px, py, pw, ph, th["card_bg"])
    feui.draw_rect(px, py, pw, ph, th["accent"])
    feui.draw_text(px + 10, py + 8, title, th["fg"], "md")
    feui.fill_rect(px + 10, py + 28, pw - 20, 20, th["bg"])
    feui.draw_rect(px + 10, py + 28, pw - 20, 20, th["border"])
    txt = self.prompt_buf
    feui.draw_text(px + 14, py + 32, txt[-28:], th["fg"], "md")
    cx = px + 14 + feui.text_width(txt[-28:], "md")
    if cx < px + pw - 14:
        feui.fill_rect(cx + 1, py + 31, 2, 14, th["accent"])
    feui.draw_text(px + 10, py + 53, "enter: OK   clear: cancel", th["muted"], "sm")


def _render_table(self, th):
    feui.draw_chrome_header("TABLE OF VALUES", "FlowEvo", th)
    y0 = HEADER_H + 2
    rh = 18
    if self.mode == "param":
        headers = ["t", "x(t)", "y(t)"]
    elif self.mode == "polar":
        headers = ["\u03b8", "r(\u03b8)", "x", "y"]
    else:
        headers = ["x"] + ["y" + str(i + 1) for i in range(min(3, max(1, len(self.compiled))))]
    nc = len(headers)
    cw = SCREEN_W // nc
    feui.fill_rect(0, y0, SCREEN_W, rh, th["accent_bg"])
    for c, h in enumerate(headers):
        feui.draw_text(c * cw + 8, y0 + 3, h, th["accent"], "md")
    feui.draw_line(0, y0 + rh, SCREEN_W - 1, y0 + rh, th["border"])

    for r in range(9):
        ry = y0 + rh + 1 + r * rh
        if r & 1:
            feui.fill_rect(0, ry, SCREEN_W, rh, th["card_bg"])
        xv = self.table_x0 + r * self.table_step
        row_vals = [_fmt_num(xv, 5)]
        if self.mode == "param":
            pt = self._eval_param_pt(xv)
            if pt:
                row_vals.append(_fmt_num(pt[0], 5))
                row_vals.append(_fmt_num(pt[1], 5))
            else:
                row_vals.extend(["undef", "undef"])
        elif self.mode == "polar":
            rv = self._eval_polar_r(xv)
            if rv is not None:
                row_vals.append(_fmt_num(rv, 4))
                row_vals.append(_fmt_num(rv * math.cos(xv), 4))
                row_vals.append(_fmt_num(rv * math.sin(xv), 4))
            else:
                row_vals.extend(["undef", "undef", "undef"])
        else:
            for i in range(nc - 1):
                yv = self._eval_f(i, xv)
                row_vals.append(_fmt_num(yv, 5) if yv is not None else "undef")
        for c, val in enumerate(row_vals):
            col = th["accent"] if c == 0 else th["fg"]
            feui.draw_text(c * cw + 8, ry + 3, val[:12], col, "sm")

    feui.draw_text(6, SOFTKEY_Y - 14, "\u25b2/\u25bc scroll  \u25c0/\u25b6 step=" + _fmt_num(self.table_step, 3), th["muted"], "sm")
    feui.draw_softkeys(["", "", "", "graph", "back"], 3, th)



def _open_zoom_menu(self):
    self.overlay = "zoom"
    self.menu_title = "Zoom"
    self.menu_anchor = 1
    self.menu_sel = 0
    self.menu_scroll = 0
    self.menu_items = [
        ("Standard", "[-10, 10]"),
        ("Trig", "[-2\u03c0, 2\u03c0]"),
        ("Fit curve", "auto Y"),
        ("Square", "1:1 aspect"),
        ("Zoom in", "+"),
        ("Zoom out", "-"),
        ("Window...", "custom"),
    ]


def _open_points_menu(self):
    if self.mode == "func" and self.kp_dirty:
        self.detect_key_points()
    self.overlay = "points"
    self.menu_title = "Key Points & Tools"
    self.menu_anchor = 2
    self.menu_sel = 0
    self.menu_scroll = 0
    items = []
    if self.mode == "field":
        items.append(("Solution thru (x0,y0)", "RK4"))
        items.append(("Clear solutions", ""))
        items.append(("Tangent line", "on" if self.tan_on else "off"))
        items.append(("Normal line", "on" if self.norm_on else "off"))
    else:
        items.append(("Tangent line", "on" if self.tan_on else "off"))
        items.append(("Normal line", "on" if self.norm_on else "off"))
        items.append(("Osculating circle", "on" if self.osc_on else "off"))
        if self.mode == "func":
            items.append(("Integral area [a,b]", "shade"))
            items.append(("Interval Max/Min", "[a,b]"))
            items.append(("Value at x =", "jump"))
            items.append(("Key point labels", "on" if self.labels_on else "off"))
            for kp in self.key_points:
                items.append((kp["kind"] + " " + kp["exact"], kp["label"]))
    self.menu_items = items


def _open_more_menu(self):
    self.overlay = "more"
    self.menu_title = "Graph More"
    self.menu_anchor = 4
    self.menu_sel = 0
    self.menu_scroll = 0
    items = [
        ("Graph mode...", self.mode),
        ("Edit expression...", ""),
    ]
    if self.mode == "func" and self.exprs:
        items.append(("Graph f'(x) too", "on" if self.deriv_added else ""))
        items.append(("Analyze f(x)", "card"))
    items.append(("Grid", "on" if self.grid_on else "off"))
    items.append(("Clear overlays", ""))
    items.append(("Back to Home", "esc"))
    self.menu_items = items


def _open_modes_menu(self):
    self.overlay = "modes"
    self.menu_title = "Graph Mode"
    self.menu_anchor = 4
    self.menu_sel = 0
    self.menu_scroll = 0
    self.menu_items = [
        ("Function y = f(x)", "y=f(x)"),
        ("Implicit F(x,y)=0", "conic"),
        ("Parametric (x(t),y(t))", "x(t),y(t)"),
        ("Polar r(\u03b8)", "r(\u03b8)"),
        ("Slope field y'=f(x,y)", "ODE"),
    ]


def _open_table(self):
    self.overlay = "table"
    if self.mode in ("param", "polar"):
        self.table_step = (self.t1 - self.t0) / 16.0
        self.table_x0 = self.tx if self.trace_on else self.t0
    else:
        self.table_step = _nice_step(self.vx1 - self.vx0, SCREEN_W, 24)
        cx = self.tx if self.trace_on else 0.5 * (self.vx0 + self.vx1)
        self.table_x0 = math.floor(cx / self.table_step) * self.table_step - 3.0 * self.table_step


def _start_prompt(self, queue, callback):
    self.overlay = "prompt"
    self.prompt_queue = list(queue)
    self.prompt_vals = {}
    self.prompt_cb = callback
    if self.prompt_queue:
        self.prompt_buf = self.prompt_queue[0][2]


def _exec_zoom(self, idx):
    cx = self.tx if (self.trace_on and self.mode == "func") else 0.5 * (self.vx0 + self.vx1)
    cy = 0.5 * (self.vy0 + self.vy1)
    if self.trace_on:
        pt = self._trace_pt()
        if pt:
            cx, cy = pt
    if idx == 0:  # Standard
        self.vx0, self.vx1, self.vy0, self.vy1 = -10.0, 10.0, -10.0, 10.0
    elif idx == 1:  # Trig
        self.vx0, self.vx1 = -2.0 * math.pi, 2.0 * math.pi
        self.vy0, self.vy1 = -4.0, 4.0
    elif idx == 2:  # Fit
        if self.mode in ("param", "polar"):
            self._fit_parametric_or_polar()
        elif self.mode == "func":
            self._fit_y()
    elif idx == 3:  # Square
        self._square_view()
    elif idx == 4:  # Zoom in
        self._zoom_at(cx, cy, 0.5)
    elif idx == 5:  # Zoom out
        self._zoom_at(cx, cy, 2.0)
    elif idx == 6:  # Custom Window
        self._start_prompt([
            ("x0", "Window x min", _fmt_num(self.vx0, 4)),
            ("x1", "Window x max", _fmt_num(self.vx1, 4)),
            ("y0", "Window y min", _fmt_num(self.vy0, 4)),
            ("y1", "Window y max", _fmt_num(self.vy1, 4)),
        ], self._apply_window_prompt)
        return
    self.kp_dirty = True
    if self.mode == "field":
        self._recompute_field_curves()
    self.overlay = None


def _apply_window_prompt(self, vals):
    x0 = _parse_float_expr(vals.get("x0", ""), self._env(), self._angle())
    x1 = _parse_float_expr(vals.get("x1", ""), self._env(), self._angle())
    y0 = _parse_float_expr(vals.get("y0", ""), self._env(), self._angle())
    y1 = _parse_float_expr(vals.get("y1", ""), self._env(), self._angle())
    if None not in (x0, x1, y0, y1) and x0 < x1 and y0 < y1:
        self.vx0, self.vx1, self.vy0, self.vy1 = x0, x1, y0, y1
        self.kp_dirty = True
        if self.mode == "field":
            self._recompute_field_curves()


def _exec_points(self, idx):
    if self.mode == "field":
        if idx == 0:
            self._start_prompt([
                ("x0", "Solution thru x0 =", "0"),
                ("y0", "Solution thru y0 =", "1"),
            ], self._apply_field_ic)
            return
        elif idx == 1:
            self.field_ics = []
            self.field_curves = []
        elif idx == 2:
            self.toggle_tangent()
        elif idx == 3:
            self.toggle_normal()
        self.overlay = None
        return

    if idx == 0:
        self.toggle_tangent()
        self.overlay = None
    elif idx == 1:
        self.toggle_normal()
        self.overlay = None
    elif idx == 2:
        self.toggle_osculating()
        self.overlay = None
    elif self.mode == "func":
        if idx == 3:
            self._start_prompt([
                ("a", "Integral area from x =", "0"),
                ("b", "Integral area to x =", "2"),
            ], self._apply_area_prompt)
        elif idx == 4:
            self._start_prompt([
                ("a", "Max/Min from x =", "-2"),
                ("b", "Max/Min to x =", "2"),
            ], self._apply_minmax_prompt)
        elif idx == 5:
            self._start_prompt([
                ("x", "Jump to value x =", "0"),
            ], self._apply_value_at_prompt)
        elif idx == 6:
            self.labels_on = not self.labels_on
            self.overlay = None
        else:
            kp_i = idx - 7
            if 0 <= kp_i < len(self.key_points):
                kp = self.key_points[kp_i]
                self.trace_on = True
                self.trace_idx = kp["f"]
                self.tx = kp["x"]
                self.readout_note = kp["kind"] + " " + kp["exact"]
                self._follow_trace()
            self.overlay = None
    else:
        self.overlay = None


def _apply_field_ic(self, vals):
    x0 = _parse_float_expr(vals.get("x0", ""), self._env(), self._angle())
    y0 = _parse_float_expr(vals.get("y0", ""), self._env(), self._angle())
    if x0 is not None and y0 is not None:
        if len(self.field_ics) >= 4:
            self.field_ics.pop(0)
        self.field_ics.append((x0, y0))
        self._recompute_field_curves()


def _apply_area_prompt(self, vals):
    a = _parse_float_expr(vals.get("a", ""), self._env(), self._angle())
    b = _parse_float_expr(vals.get("b", ""), self._env(), self._angle())
    if a is not None and b is not None and a != b:
        self.set_area(a, b)


def _apply_minmax_prompt(self, vals):
    a = _parse_float_expr(vals.get("a", ""), self._env(), self._angle())
    b = _parse_float_expr(vals.get("b", ""), self._env(), self._angle())
    if a is not None and b is not None and a != b:
        self.compute_interval_minmax(a, b)


def _apply_value_at_prompt(self, vals):
    x = _parse_float_expr(vals.get("x", ""), self._env(), self._angle())
    if x is not None:
        self.trace_on = True
        self.tx = x
        y = self._eval_f(self.trace_idx, x)
        if y is not None:
            self.readout_note = "f(" + _exact_nice_label(x) + ") = " + _exact_nice_label(y)
        else:
            self.readout_note = "Undefined at x=" + _fmt_num(x, 4)
        self._follow_trace()


def _exec_more(self, idx):
    label = self.menu_items[idx][0]
    if label.startswith("Graph mode"):
        self._open_modes_menu()
        return None
    if label.startswith("Edit expr"):
        self._start_prompt([
            ("expr", "Expression to graph", self.raw_expr),
        ], self._apply_edit_expr)
        return None
    if label.startswith("Graph f'"):
        if self.mode == "func" and self.exprs and not self.deriv_added:
            try:
                import fecas
                res = fecas.eval_cas("diff(" + self.exprs[0] + ", x)", env=self._env(), simplify=True, angle_mode=self._angle())
                if res.get("ok") and res.get("exact"):
                    self.exprs.append(res["exact"])
                    self.compiled.append(_compile_expr(res["exact"]))
                    self.deriv_added = True
                    self.kp_dirty = True
            except Exception:
                pass
        self.overlay = None
        return None
    if label.startswith("Analyze"):
        self.overlay = None
        if self.exprs:
            return "analyze:" + self.exprs[0]
        return None
    if label == "Grid":
        self.grid_on = not self.grid_on
        self.overlay = None
        return None
    if label == "Clear overlays":
        self.tan_on = False
        self.norm_on = False
        self.osc_on = False
        self.area_range = None
        self.minmax_pts = None
        self.readout_note = ""
        self.overlay = None
        return None
    if label.startswith("Back"):
        self.overlay = None
        return "back"
    self.overlay = None
    return None


def _exec_modes(self, idx):
    defaults = [
        ("func", "x^3 - 3*x", "y = f(x)"),
        ("implicit", "x^2/9 + y^2/4 = 1", "F(x, y) = 0"),
        ("param", "[3*cos(t), 2*sin(t)]", "[x(t), y(t)]"),
        ("polar", "2*cos(2*theta)", "r(theta)"),
        ("field", "x - y", "y' = f(x, y)"),
    ]
    m, ex, title = defaults[idx % len(defaults)]
    self._start_prompt([
        ("expr", title, ex),
    ], lambda vals, mode_val=m: self.set_expr(vals.get("expr", ex), mode=mode_val))


def _apply_edit_expr(self, vals):
    s = vals.get("expr", "").strip()
    if s:
        self.set_expr(s)

