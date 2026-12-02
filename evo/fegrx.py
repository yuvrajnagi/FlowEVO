# fegrx.py - Extended GraphScreen analysis & alternate curve modes (lazy-loaded by fegrph)
import gc
import math
import sys
import feui
from fegrph import (
    SCREEN_W, PLOT_TOP, PLOT_BOT, PLOT_H, _is_finite, _fmt_num,
)


def _exact_nice_label(val):
    if not _is_finite(val):
        return "?"
    if abs(val) < 1e-6:
        return "0"
    iv = round(val)
    if abs(val - iv) < 1e-5:
        return str(int(iv))
    for q in (2, 3, 4, 5, 6, 8, 10, 12):
        p = round(val * q)
        if p != 0 and abs(val - p / float(q)) < 1e-5:
            a, b = abs(int(p)), q
            while b:
                a, b = b, a % b
            num, den = int(p) // a, q // a
            return str(num) if den == 1 else (str(num) + "/" + str(den))
    for q in (1, 2, 3, 4, 6):
        r = val / (math.pi / q)
        p = round(r)
        if p != 0 and abs(r - p) < 1e-4 and abs(p) <= 12:
            ps = "" if p == 1 else ("-" if p == -1 else str(int(p)))
            return (ps + "\u03c0") if q == 1 else (ps + "\u03c0/" + str(q))
    s2 = val * val
    k2 = round(s2)
    if 2 <= k2 <= 20 and abs(s2 - k2) < 1e-4:
        rk = int(round(math.sqrt(k2)))
        if rk * rk != k2:
            return ("-" if val < 0 else "") + "\u221a" + str(int(k2))
    return _fmt_num(val, 4)


def _recompute_field_curves(self):
    self.field_curves = []
    if self.mode != "field":
        return
    span = self.vx1 - self.vx0
    h = span / 80.0
    for (x0, y0) in self.field_ics:
        curves = []
        for sgn in (1.0, -1.0):
            hs = sgn * h
            pts = [(x0, y0)] if sgn > 0 else []
            x, y = x0, y0
            for _ in range(90):
                k1 = self._eval_slope_field(x, y)
                if k1 is None or abs(k1) > 1e4:
                    break
                k2 = self._eval_slope_field(x + 0.5 * hs, y + 0.5 * hs * k1)
                if k2 is None:
                    break
                k3 = self._eval_slope_field(x + 0.5 * hs, y + 0.5 * hs * k2)
                if k3 is None:
                    break
                k4 = self._eval_slope_field(x + hs, y + hs * k3)
                if k4 is None:
                    break
                y += (hs / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
                x += hs
                if not _is_finite(y) or abs(y) > 1e4 or x > self.vx1 + span * 0.2 or x < self.vx0 - span * 0.2:
                    break
                pts.append((x, y))
            curves.append(pts)
        curves[1].reverse()
        self.field_curves.append(curves[1] + curves[0])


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
    yspan = self.vy1 - self.vy0

    def add_kp(kind, x, y):
        if not _is_finite(x) or not _is_finite(y) or x < self.vx0 - 1e-4 or x > self.vx1 + 1e-4 or abs(y) > 1e5:
            return
        for kp in self.key_points:
            if abs(kp["x"] - x) < tol_dup and abs(kp["y"] - y) < yspan * 0.03:
                if kind not in kp["kind"]:
                    kp["kind"] = kp["kind"] + "/" + kind
                return
        self.key_points.append({
            "kind": kind, "x": x, "y": y, "f": idx,
            "label": "(" + _fmt_num(x, 3) + ", " + _fmt_num(y, 3) + ")",
            "exact": "(" + _exact_nice_label(x) + ", " + _exact_nice_label(y) + ")",
        })

    f_fn = lambda t: self._eval_f(idx, t)
    for i in range(n):
        y1, y2 = ys[i], ys[i + 1]
        if y1 is None or y2 is None:
            continue
        if abs(y1) < 1e-7:
            add_kp("Zero", xs[i], 0.0)
        elif y1 * y2 < 0 and abs(y2 - y1) < yspan * 10.0:
            r = self._bisect(f_fn, xs[i], xs[i + 1])
            if r is not None:
                yr = f_fn(r)
                if yr is not None and abs(yr) < yspan * 0.2:
                    add_kp("Zero", r, 0.0)
        elif i > 0 and ys[i - 1] is not None:
            if abs(y1) < abs(ys[i - 1]) and abs(y1) <= abs(y2) and abs(y1) < yspan * 0.02:
                r = self._bisect(lambda t: self._slope_func(idx, t), xs[i - 1], xs[i + 1])
                if r is not None:
                    yr = f_fn(r)
                    if yr is not None and abs(yr) < 1e-3:
                        add_kp("Zero", r, 0.0)

    d1 = [self._slope_func(idx, x) for x in xs]
    df_fn = lambda t: self._slope_func(idx, t)
    for i in range(n):
        s1, s2 = d1[i], d1[i + 1]
        if s1 is not None and s2 is not None and s1 * s2 < 0 and abs(s2 - s1) < 1e4:
            r = self._bisect(df_fn, xs[i], xs[i + 1])
            if r is not None:
                yr = f_fn(r)
                if yr is not None:
                    add_kp("Local max" if s1 > 0 else "Local min", r, yr)

    d2 = [(xs[i], self._curv_func(idx, xs[i])) for i in range(0, n + 1, 2)]
    d2_fn = lambda t: self._curv_func(idx, t)
    for i in range(len(d2) - 1):
        x1, c1 = d2[i]
        x2, c2 = d2[i + 1]
        if c1 is not None and c2 is not None and c1 * c2 < 0 and abs(c2 - c1) < 1e4:
            r = self._bisect(d2_fn, x1, x2, iters=18)
            if r is not None:
                yr = f_fn(r)
                if yr is not None:
                    add_kp("Inflection", r, yr)

    if self.vx0 <= 0.0 <= self.vx1:
        y0 = f_fn(0.0)
        if y0 is not None:
            add_kp("y-int", 0.0, y0)

    if len(self.compiled) >= 2:
        def diff_fn(t):
            a, b = self._eval_f(0, t), self._eval_f(1, t)
            return (a - b) if (a is not None and b is not None) else None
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
        R = center = None
        if y2 is not None and abs(y2) > 1e-7:
            s = 1.0 + m * m
            R = (s * math.sqrt(s)) / abs(y2)
            center = (x - m * s / y2, y + s / y2)
        return m, R, center
    if self.mode in ("param", "polar"):
        h = (self.t1 - self.t0) / 2000.0
        H = (self.t1 - self.t0) / 100.0
        pa, pb = self._eval_param_pt(self.tx - h), self._eval_param_pt(self.tx + h)
        if pa is None or pb is None:
            return None, None, None
        dx, dy = (pb[0] - pa[0]) / (2.0 * h), (pb[1] - pa[1]) / (2.0 * h)
        m = None if abs(dx) < 1e-6 else dy / dx
        pc, pd = self._eval_param_pt(self.tx - H), self._eval_param_pt(self.tx + H)
        R = center = None
        if pc is not None and pd is not None:
            ddx, ddy = (pd[0] - 2.0 * x + pc[0]) / (H * H), (pd[1] - 2.0 * y + pc[1]) / (H * H)
            s, det = dx * dx + dy * dy, dx * ddy - dy * ddx
            if abs(det) > 1e-7:
                R = (s * math.sqrt(s)) / abs(det)
                center = (x - dy * s / det, y + dx * s / det)
        return m, R, center
    if self.mode == "field":
        return self._eval_slope_field(x, y), None, None
    return None, None, None


def _simpson(self, idx, a, b, n=64):
    if a == b:
        return 0.0
    sign = 1.0
    if b < a:
        a, b, sign = b, a, -1.0
    h, total = (b - a) / float(n), 0.0
    for i in range(n + 1):
        y = self._eval_f(idx, a + i * h)
        if y is None:
            return None
        total += (1.0 if (i == 0 or i == n) else (4.0 if (i & 1) else 2.0)) * y
    return sign * total * h / 3.0


def set_area(self, a, b):
    if a > b:
        a, b = b, a
    lbl = ""
    if self.mode == "func" and self.exprs:
        try:
            cmd = "integrate(" + self.exprs[self.trace_idx] + ", x, " + _fmt_num(a, 5) + ", " + _fmt_num(b, 5) + ")"
            import fecas
            res = fecas.eval_cas(cmd, env=self._env(), simplify=True, angle_mode=self._angle(), want_forms=False)
            if res.get("ok") and res.get("exact"):
                lbl = res["exact"]
                if res.get("approx") and res["approx"] != lbl:
                    lbl = lbl + " \u2248 " + res["approx"]
            if getattr(gc, "mem_free", None) is not None:
                for m in ("fecas", "fesimp", "fealg", "fecalc", "felim", "fefmt", "feparse", "febase", "fecore"):
                    sys.modules.pop(m, None)
                gc.collect()
        except Exception:
            lbl = ""
        if not lbl:
            v = _simpson(self, self.trace_idx, a, b)
            lbl = _fmt_num(v, 5) if v is not None else "?"
    self.area_range = (a, b, lbl)
    self.readout_note = "Area[" + _fmt_num(a, 3) + "," + _fmt_num(b, 3) + "] = " + lbl


def compute_interval_minmax(self, a, b):
    if a > b:
        a, b = b, a
    if self.mode != "func" or not self.compiled:
        return
    idx, cands, n = self.trace_idx, [a, b], 60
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
    best_max = best_min = None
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
    G = 6
    nx, ny = (SCREEN_W - 1) // G + 2, (PLOT_H - 1) // G + 2
    pw, ph = (self.vx1 - self.vx0) / float(SCREEN_W - 1), (self.vy1 - self.vy0) / float(PLOT_H - 1)
    xs = [self.vx0 + i * G * pw for i in range(nx)]
    cx_off, cy_off = (0, 1, 1, 0, 0), (0, 0, 1, 1, 0)
    for idx in range(len(self.compiled)):
        col = self._curve_color(idx)
        row_a = [self._eval_xy(idx, xs[i], self.vy1) for i in range(nx)]
        for r in range(ny - 1):
            py_top = PLOT_TOP + r * G
            y_next = self.vy1 - (r + 1) * G * ph
            row_b = [self._eval_xy(idx, xs[i], y_next) for i in range(nx)]
            for i in range(nx - 1):
                vs = (row_a[i], row_a[i + 1], row_b[i + 1], row_b[i])
                if None in vs:
                    continue
                ss = tuple(1 if v >= 0 else -1 for v in vs)
                if ss[0] == ss[1] == ss[2] == ss[3]:
                    continue
                pts = []
                for k in range(4):
                    nk = (k + 1) & 3
                    if ss[k] != ss[nk]:
                        denom = vs[k] - vs[nk]
                        t = 0.5 if abs(denom) < 1e-12 else vs[k] / denom
                        pts.append((
                            int(round((i + cx_off[k] + (cx_off[nk] - cx_off[k]) * t) * G)),
                            int(round(py_top + (cy_off[k] + (cy_off[nk] - cy_off[k]) * t) * G)),
                        ))
                if len(pts) >= 2:
                    self._draw_clipped_seg(pts[0][0], pts[0][1], pts[1][0], pts[1][1], col)
                if len(pts) == 4:
                    self._draw_clipped_seg(pts[2][0], pts[2][1], pts[3][0], pts[3][1], col)
            row_a = row_b


def _render_param_polar(self, th):
    col, n, prev = self._curve_color(0), 200, None
    for i in range(n + 1):
        pt = self._eval_param_pt(self.t0 + (self.t1 - self.t0) * i / float(n))
        if pt is None:
            prev = None
            continue
        px, py = self._px(pt[0]), self._py(pt[1])
        if prev is not None and abs(px - prev[0]) < SCREEN_W and abs(py - prev[1]) < PLOT_H:
            self._draw_clipped_seg(prev[0], prev[1], px, py, col)
        prev = (px, py)


def _render_field(self, th):
    cols, rows, seg_len = 16, 11, 6.0
    ratio = (float(PLOT_H - 1) / (self.vy1 - self.vy0)) / (float(SCREEN_W - 1) / (self.vx1 - self.vx0))
    for r in range(rows):
        py = PLOT_TOP + int((r + 0.5) * PLOT_H / float(rows))
        y = self.vy1 - (py - PLOT_TOP) * (self.vy1 - self.vy0) / float(PLOT_H - 1)
        for c in range(cols):
            px = int((c + 0.5) * SCREEN_W / float(cols))
            x = self.vx0 + px * (self.vx1 - self.vx0) / float(SCREEN_W - 1)
            m = self._eval_slope_field(x, y)
            if m is None:
                continue
            sy_dir = -m * ratio
            mag = math.sqrt(1.0 + sy_dir * sy_dir)
            dx, dy = int(round(seg_len / mag)), int(round(seg_len * sy_dir / mag))
            self._draw_clipped_seg(px - dx, py - dy, px + dx, py + dy, th["muted"])
    for idx, pts in enumerate(self.field_curves):
        col, prev = self._curve_color(idx), None
        for (x, y) in pts:
            px, py = self._px(x), self._py(y)
            if prev is not None:
                self._draw_clipped_seg(prev[0], prev[1], px, py, col)
            prev = (px, py)


def _render_key_points(self, th):
    placed = []
    col = self._curve_color(self.trace_idx)
    for kp in self.key_points:
        px, py = self._px(kp["x"]), self._py(kp["y"])
        if 2 <= px < SCREEN_W - 2 and PLOT_TOP + 2 <= py <= PLOT_BOT - 2:
            feui.draw_circle(px, py, 3, col, fill=True)
    if not self.labels_on:
        return
    max_lbl_y = PLOT_BOT - (36 if (self.trace_on or self.readout_note) else 10)
    bh = feui.line_height("sm") + 3
    for kp in self.key_points:
        px, py = self._px(kp["x"]), self._py(kp["y"])
        if not (4 <= px < SCREEN_W - 4 and PLOT_TOP + 4 <= py <= PLOT_BOT - 4):
            continue
        txt = kp["label"]
        bw = feui.text_width(txt, "sm") + 6
        if "min" in kp["kind"]:
            cands = ((px - bw // 2, py + 7), (px - bw // 2, py - bh - 7), (px + 6, py + 5), (px - bw - 6, py + 5))
        else:
            cands = ((px - bw // 2, py - bh - 7), (px - bw // 2, py + 7), (px + 6, py - bh - 4), (px - bw - 6, py - bh - 4))
        for (bx, by) in cands:
            if bx < 2 or bx + bw > SCREEN_W - 2 or by < PLOT_TOP + 2 or by + bh > max_lbl_y:
                continue
            if not any(bx < ax1 + 2 and bx + bw + 2 > ax0 and by < ay1 + 2 and by + bh + 2 > ay0 for (ax0, ay0, ax1, ay1) in placed):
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
    m, R, center = _trace_slope_and_radius(self)
    if self.tan_on and m is not None:
        self._draw_clipped_seg(0, self._py(y + m * (self.vx0 - x)), SCREEN_W - 1, self._py(y + m * (self.vx1 - x)), th["curve2"])
    if self.norm_on and m is not None:
        if abs(m) < 1e-6:
            feui.draw_line(self._px(x), PLOT_TOP, self._px(x), PLOT_BOT, th["curve3"])
        else:
            mn = -1.0 / m
            self._draw_clipped_seg(0, self._py(y + mn * (self.vx0 - x)), SCREEN_W - 1, self._py(y + mn * (self.vx1 - x)), th["curve3"])
    if self.osc_on and R is not None and center is not None and R < (self.vx1 - self.vx0) * 5.0:
        cx, cy = center
        prev = None
        for i in range(57):
            ang = 2.0 * math.pi * i / 56.0
            px, py = self._px(cx + R * math.cos(ang)), self._py(cy + R * math.sin(ang))
            if prev is not None:
                self._draw_clipped_seg(prev[0], prev[1], px, py, th["muted"])
            prev = (px, py)
    tpx, tpy = self._px(x), self._py(y)
    if 0 <= tpx < SCREEN_W and PLOT_TOP <= tpy <= PLOT_BOT:
        feui.draw_circle(tpx, tpy, 4, th["accent"], fill=True)
        feui.draw_circle(tpx, tpy, 5, th["fg"], fill=False)
