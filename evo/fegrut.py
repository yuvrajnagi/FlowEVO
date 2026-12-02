# fegrut.py - GraphScreen menus, prompts, table & mode parsing (lazy-loaded by fegrph)
import gc
import math
import sys
import feui
from fegrph import (
    SCREEN_W, SCREEN_H, HEADER_H, SOFTKEY_Y, PLOT_TOP, PLOT_BOT, PLOT_H,
    _fmt_num, _nice_step, _parse_float_expr, _compile_expr,
)


def _split_top_level(s, sep=","):
    parts, d, cur = [], 0, []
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


def detect_mode_and_parse(raw_expr):
    s = (raw_expr or "").strip()
    if not s:
        return "func", ["x^3 - 3*x"]
    low = s.lower()
    if low.startswith("plotpolar(") and s.endswith(")"):
        parts = _split_top_level(s[10:-1], ",")
        return "polar", [parts[0] if parts else "2*cos(2*theta)"]
    if low.startswith("plotparam(") and s.endswith(")"):
        parts = _split_top_level(s[10:-1], ",")
        if parts:
            pair = parts[0].strip()
            if pair.startswith("[") and pair.endswith("]"):
                xy = _split_top_level(pair[1:-1], ",")
                if len(xy) >= 2:
                    return "param", [xy[0], xy[1]]
            if len(parts) >= 2:
                return "param", [parts[0], parts[1]]
    if low.startswith("plotfield(") and s.endswith(")"):
        parts = _split_top_level(s[10:-1], ",")
        return "field", [parts[0] if parts else "x - y"]
    if low.startswith("graph(") and s.endswith(")"):
        s = s[6:-1].strip()
        low = s.lower()
    elif low.startswith("plot(") and s.endswith(")"):
        s = s[5:-1].strip()
        low = s.lower()
    if "y'" in s or "dy/dx" in low:
        if "=" in s:
            rhs = s.split("=", 1)[1].strip()
            return "field", [rhs if rhs else "x - y"]
        return "field", [s]
    if (low.startswith("r=") or low.startswith("r =")) and "x" not in low:
        return "polar", [s.split("=", 1)[1].strip()]
    if ("theta" in low or "\u03b8" in s) and "x" not in low and "=" not in s:
        return "polar", [s.replace("\u03b8", "theta")]
    if (s.startswith("[") and s.endswith("]")) or (s.startswith("(") and s.endswith(")")):
        parts = _split_top_level(s[1:-1], ",")
        if len(parts) == 2 and ("t" in parts[0] or "t" in parts[1]) and "x" not in parts[0] and "x" not in parts[1]:
            return "param", [parts[0], parts[1]]
        if s.startswith("[") and parts and "=" not in parts[0]:
            return "func", [p for p in parts if p]
    if "=" in s and "<=" not in s and ">=" not in s and "!=" not in s:
        lhs, rhs = s.split("=", 1)
        ls, rs = lhs.strip(), rhs.strip()
        if ls == "y" and "y" not in rs:
            return "func", [rs]
        if rs == "y" and "y" not in ls:
            return "func", [ls]
        if ls == "r":
            return "polar", [rs.replace("\u03b8", "theta")]
        return "implicit", ["(" + ls + ")-(" + rs + ")"]
    if ";" in s:
        parts = [p.strip() for p in s.split(";") if p.strip()]
        if parts:
            return "func", parts
    return "func", [s]


def _key_to_char(key):
    if len(key) == 1 and 32 <= ord(key) < 127:
        return key
    return {
        "neg": "-", "var_x": "x", "lparen": "(", "rparen": ")", "comma": ",",
        "sq": "^2", "sqrt": "sqrt(", "sin": "sin(", "cos": "cos(", "tan": "tan(",
        "ln": "ln(", "log": "log(",
    }.get(key, "")


def step_overlay_key(self, key):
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
                cb, vals = self.prompt_cb, self.prompt_vals
                self.overlay = None
                if cb:
                    cb(vals)
            return None
        if key in ("del", "backspace"):
            self.prompt_buf = self.prompt_buf[:-1]
            return None
        ch = _key_to_char(key)
        if ch:
            self.prompt_buf += ch
        return None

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
                _open_zoom_menu(self)
            return None
        if key == "f3":
            if self.overlay == "points":
                self.overlay = None
            else:
                _open_points_menu(self)
            return None
        if key == "f4":
            _open_table(self)
            return None
        if key == "f5":
            if self.overlay == "more":
                self.overlay = None
            else:
                _open_more_menu(self)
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
                _exec_zoom(self, self.menu_sel)
            elif ov == "points":
                _exec_points(self, self.menu_sel)
            elif ov == "more":
                return _exec_more(self, self.menu_sel)
            elif ov == "modes":
                _exec_modes(self, self.menu_sel)
        return None
    return None


def _render_menu_overlay(self, th):
    max_vis = 8
    if self.menu_sel < self.menu_scroll:
        self.menu_scroll = self.menu_sel
    elif self.menu_sel >= self.menu_scroll + max_vis:
        self.menu_scroll = self.menu_sel - max_vis + 1
    vis_items = self.menu_items[self.menu_scroll:self.menu_scroll + max_vis]
    rh, pw = 18, 216
    ph = 26 + len(vis_items) * rh
    px = max(4, min(SCREEN_W - 4 - pw, self.menu_anchor * 64 + 32 - pw // 2))
    py = max(HEADER_H + 2, SOFTKEY_Y - ph - 2)
    feui.fill_rect(px, py, pw, ph, th["card_bg"])
    feui.draw_rect(px, py, pw, ph, th["border"])
    feui.fill_rect(px + 1, py + 1, pw - 2, 17, th["accent_bg"])
    feui.draw_text(px + 6, py + 3, self.menu_title, th["accent"], "sm")
    for i, (lbl, hint) in enumerate(vis_items):
        ri = self.menu_scroll + i
        ry = py + 20 + i * rh
        on = (ri == self.menu_sel)
        if on:
            feui.fill_rect(px + 3, ry, pw - 6, rh - 1, th["sel_bg"])
            fg = hcol = th["sel_fg"]
        else:
            fg, hcol = th["fg"], th["muted"]
        prefix = (str(ri + 1) + ": ") if ri < 9 else "   "
        feui.draw_text(px + 6, ry + 3, (prefix + lbl)[:24], fg, "sm")
        if hint:
            feui.draw_text(px + pw - feui.text_width(hint, "sm") - 8, ry + 3, hint, hcol, "sm")


def _render_prompt_overlay(self, th):
    if not self.prompt_queue:
        return
    _, title, _ = self.prompt_queue[0]
    pw, ph = 240, 68
    px, py = (SCREEN_W - pw) // 2, (SCREEN_H - ph) // 2
    feui.fill_rect(px, py, pw, ph, th["card_bg"])
    feui.draw_rect(px, py, pw, ph, th["accent"])
    feui.draw_text(px + 10, py + 8, title, th["fg"], "md")
    feui.fill_rect(px + 10, py + 28, pw - 20, 20, th["bg"])
    feui.draw_rect(px + 10, py + 28, pw - 20, 20, th["border"])
    txt = self.prompt_buf[-28:]
    feui.draw_text(px + 14, py + 32, txt, th["fg"], "md")
    cx = px + 14 + feui.text_width(txt, "md")
    if cx < px + pw - 14:
        feui.fill_rect(cx + 1, py + 31, 2, 14, th["accent"])
    feui.draw_text(px + 10, py + 53, "enter: OK   clear: cancel", th["muted"], "sm")


def _render_table(self, th):
    feui.draw_chrome_header("TABLE OF VALUES", "FlowEvo", th)
    y0, rh = HEADER_H + 2, 18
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
            row_vals.extend([_fmt_num(pt[0], 5), _fmt_num(pt[1], 5)] if pt else ["undef", "undef"])
        elif self.mode == "polar":
            rv = self._eval_polar_r(xv)
            if rv is not None:
                row_vals.extend([_fmt_num(rv, 4), _fmt_num(rv * math.cos(xv), 4), _fmt_num(rv * math.sin(xv), 4)])
            else:
                row_vals.extend(["undef", "undef", "undef"])
        else:
            for i in range(nc - 1):
                yv = self._eval_f(i, xv)
                row_vals.append(_fmt_num(yv, 5) if yv is not None else "undef")
        for c, val in enumerate(row_vals):
            feui.draw_text(c * cw + 8, ry + 3, val[:12], th["accent"] if c == 0 else th["fg"], "sm")
    feui.draw_text(6, SOFTKEY_Y - 14, "\u25b2/\u25bc scroll  \u25c0/\u25b6 step=" + _fmt_num(self.table_step, 3), th["muted"], "sm")
    feui.draw_softkeys(["", "", "", "graph", "back"], 3, th)


def _open_zoom_menu(self):
    self.overlay, self.menu_title, self.menu_anchor, self.menu_sel, self.menu_scroll = "zoom", "Zoom", 1, 0, 0
    self.menu_items = [
        ("Standard", "[-10, 10]"), ("Trig", "[-2\u03c0, 2\u03c0]"), ("Fit curve", "auto Y"),
        ("Square", "1:1 aspect"), ("Zoom in", "+"), ("Zoom out", "-"), ("Window...", "custom"),
    ]


def _open_points_menu(self):
    if self.mode == "func" and self.kp_dirty:
        self.detect_key_points()
    self.overlay, self.menu_title, self.menu_anchor, self.menu_sel, self.menu_scroll = "points", "Key Points & Tools", 2, 0, 0
    if self.mode == "field":
        items = [
            ("Solution thru (x0,y0)", "RK4"), ("Clear solutions", ""),
            ("Tangent line", "on" if self.tan_on else "off"), ("Normal line", "on" if self.norm_on else "off"),
        ]
    else:
        items = [
            ("Tangent line", "on" if self.tan_on else "off"),
            ("Normal line", "on" if self.norm_on else "off"),
            ("Osculating circle", "on" if self.osc_on else "off"),
        ]
        if self.mode == "func":
            items.extend([
                ("Integral area [a,b]", "shade"), ("Interval Max/Min", "[a,b]"),
                ("Value at x =", "jump"), ("Key point labels", "on" if self.labels_on else "off"),
            ])
            for kp in self.key_points:
                items.append((kp["kind"] + " " + kp["exact"], kp["label"]))
    self.menu_items = items


def _open_more_menu(self):
    self.overlay, self.menu_title, self.menu_anchor, self.menu_sel, self.menu_scroll = "more", "Graph More", 4, 0, 0
    items = [("Graph mode...", self.mode), ("Edit expression...", "")]
    if self.mode == "func" and self.exprs:
        items.append(("Graph f'(x) too", "on" if self.deriv_added else ""))
        items.append(("Analyze f(x)", "card"))
    items.extend([("Grid", "on" if self.grid_on else "off"), ("Clear overlays", ""), ("Back to Home", "esc")])
    self.menu_items = items


def _open_modes_menu(self):
    self.overlay, self.menu_title, self.menu_anchor, self.menu_sel, self.menu_scroll = "modes", "Graph Mode", 4, 0, 0
    self.menu_items = [
        ("Function y = f(x)", "y=f(x)"), ("Implicit F(x,y)=0", "conic"),
        ("Parametric (x(t),y(t))", "x(t),y(t)"), ("Polar r(\u03b8)", "r(\u03b8)"), ("Slope field y'=f(x,y)", "ODE"),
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
    if idx == 0:
        self.vx0, self.vx1, self.vy0, self.vy1 = -10.0, 10.0, -10.0, 10.0
    elif idx == 1:
        self.vx0, self.vx1, self.vy0, self.vy1 = -2.0 * math.pi, 2.0 * math.pi, -4.0, 4.0
    elif idx == 2:
        if self.mode in ("param", "polar"):
            self._fit_parametric_or_polar()
        elif self.mode == "func":
            self._fit_y()
    elif idx == 3:
        self._square_view()
    elif idx == 4:
        self._zoom_at(cx, cy, 0.5)
    elif idx == 5:
        self._zoom_at(cx, cy, 2.0)
    elif idx == 6:
        _start_prompt(self, [
            ("x0", "Window x min", _fmt_num(self.vx0, 4)), ("x1", "Window x max", _fmt_num(self.vx1, 4)),
            ("y0", "Window y min", _fmt_num(self.vy0, 4)), ("y1", "Window y max", _fmt_num(self.vy1, 4)),
        ], self._apply_window_prompt)
        return
    self.kp_dirty = True
    if self.mode == "field":
        self._recompute_field_curves()
    self.overlay = None


def _apply_window_prompt(self, vals):
    env, ang = self._env(), self._angle()
    x0 = _parse_float_expr(vals.get("x0", ""), env, ang)
    x1 = _parse_float_expr(vals.get("x1", ""), env, ang)
    y0 = _parse_float_expr(vals.get("y0", ""), env, ang)
    y1 = _parse_float_expr(vals.get("y1", ""), env, ang)
    if None not in (x0, x1, y0, y1) and x0 < x1 and y0 < y1:
        self.vx0, self.vx1, self.vy0, self.vy1 = x0, x1, y0, y1
        self.kp_dirty = True
        if self.mode == "field":
            self._recompute_field_curves()


def _exec_points(self, idx):
    if self.mode == "field":
        if idx == 0:
            _start_prompt(self, [("x0", "Solution thru x0 =", "0"), ("y0", "Solution thru y0 =", "1")], self._apply_field_ic)
            return
        elif idx == 1:
            self.field_ics, self.field_curves = [], []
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
            _start_prompt(self, [("a", "Integral area from x =", "0"), ("b", "Integral area to x =", "2")], self._apply_area_prompt)
        elif idx == 4:
            _start_prompt(self, [("a", "Max/Min from x =", "-2"), ("b", "Max/Min to x =", "2")], self._apply_minmax_prompt)
        elif idx == 5:
            _start_prompt(self, [("x", "Jump to value x =", "0")], self._apply_value_at_prompt)
        elif idx == 6:
            self.labels_on = not self.labels_on
            self.overlay = None
        else:
            kp_i = idx - 7
            if 0 <= kp_i < len(self.key_points):
                kp = self.key_points[kp_i]
                self.trace_on, self.trace_idx, self.tx = True, kp["f"], kp["x"]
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
        import fegrx
        self.trace_on, self.tx = True, x
        y = self._eval_f(self.trace_idx, x)
        if y is not None:
            self.readout_note = "f(" + fegrx._exact_nice_label(x) + ") = " + fegrx._exact_nice_label(y)
        else:
            self.readout_note = "Undefined at x=" + _fmt_num(x, 4)
        self._follow_trace()


def _exec_more(self, idx):
    label = self.menu_items[idx][0]
    if label.startswith("Graph mode"):
        _open_modes_menu(self)
        return None
    if label.startswith("Edit expr"):
        _start_prompt(self, [("expr", "Expression to graph", self.raw_expr)], self._apply_edit_expr)
        return None
    if label.startswith("Graph f'"):
        if self.mode == "func" and self.exprs and not self.deriv_added:
            try:
                import fecas
                res = fecas.eval_cas("diff(" + self.exprs[0] + ", x)", env=self._env(), simplify=True, angle_mode=self._angle(), want_forms=False)
                if res.get("ok") and res.get("exact"):
                    self.exprs.append(res["exact"])
                    self.compiled.append(_compile_expr(res["exact"]))
                    self.deriv_added = True
                    self.kp_dirty = True
                if getattr(gc, "mem_free", None) is not None:
                    for m in ("fecas", "fesimp", "fealg", "fecalc", "felim", "fefmt", "feparse", "febase", "fecore"):
                        sys.modules.pop(m, None)
                    gc.collect()
            except Exception:
                pass
        self.overlay = None
        return None
    if label.startswith("Analyze"):
        self.overlay = None
        return ("analyze:" + self.exprs[0]) if self.exprs else None
    if label == "Grid":
        self.grid_on = not self.grid_on
        self.overlay = None
        return None
    if label == "Clear overlays":
        self.tan_on = self.norm_on = self.osc_on = False
        self.area_range = self.minmax_pts = None
        self.readout_note = ""
        self.overlay = None
        return None
    if label.startswith("Back"):
        self.overlay = None
        return "back"
    self.overlay = None
    return None


def _exec_modes(self, idx):
    defaults = (
        ("func", "x^3 - 3*x", "y = f(x)"),
        ("implicit", "x^2/9 + y^2/4 = 1", "F(x, y) = 0"),
        ("param", "[3*cos(t), 2*sin(t)]", "[x(t), y(t)]"),
        ("polar", "2*cos(2*theta)", "r(theta)"),
        ("field", "x - y", "y' = f(x, y)"),
    )
    m, ex, title = defaults[idx % len(defaults)]
    _start_prompt(self, [("expr", title, ex)], lambda vals, mv=m: self.set_expr(vals.get("expr", ex), mode=mv))


def _apply_edit_expr(self, vals):
    s = vals.get("expr", "").strip()
    if s:
        self.set_expr(s)
