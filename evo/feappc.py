# feappc.py - FlowEvo Steps, Calculus Applications & Analyze Screens (lazy-loaded)
import gc
import math
import sys

import feui

W = 320
H = 240
HDR_H = 16
SK_Y = 222


def _get_fepkst():
    if "fepkst" in sys.modules:
        return sys.modules["fepkst"]
    try:
        import fepkst
        return fepkst
    except Exception:
        return None


def _safe_spec2d(x):
    if isinstance(x, tuple) and x:
        return x
    s = str(x or "")
    if not s:
        return ("sym", "")
    try:
        import feparse
        import fefmt
        sp = fefmt.to_2d(feparse.parse_expr(s))
        if sp:
            return sp
    except Exception:
        pass
    return ("sym", s)


_fit_layout_2d = feui.fit_layout_2d
_draw_spec2d_top = feui.draw_spec2d_top
_wrap_text = feui.wrap_text
_fmt_short = feui._fmt_short
_draw_pack_missing = feui._draw_pack_missing


class StepsScreen:
    """FlowCE step-by-step screen with side substeps & F4 alternate methods."""

    def __init__(self, app, expr_str, custom_result=None):
        self.app = app
        self.expr_str = expr_str
        self.method_idx = 0
        self.cur_idx = 0
        self.expanded = {}
        self.data = custom_result
        if self.data is None:
            self._load()

    def _load(self):
        try:
            if hasattr(self.app, "_compute_steps"):
                self.data = self.app._compute_steps(self.expr_str, self.method_idx)
            else:
                import festep
                self.data = festep.explain_steps(self.expr_str, env=self.app.env, method_idx=self.method_idx, angle_mode=self.app.angle_mode)
        except MemoryError:
            gc.collect()
            self.data = {"has_steps": False, "error": "Out of memory", "steps": [], "methods": []}
        except Exception as e:
            self.data = {"has_steps": False, "error": str(e), "steps": [], "methods": []}
        self.cur_idx = 0
        self.expanded = {}

    def _total(self):
        if not self.data or not self.data.get("has_steps"):
            return 0
        return len(self.data.get("steps") or []) + (1 if (self.data.get("answer_2d") or self.data.get("answer_str")) else 0)

    def step_key(self, key):
        if key in ("clear", "esc", "quit", "f5"):
            return ("back", None)
        if not self.data or not self.data.get("has_steps"):
            return ("back", None) if key == "enter" else None
        tot = self._total()
        steps = self.data.get("steps") or []
        methods = self.data.get("methods") or []
        if key in ("down", "right") and self.cur_idx < tot - 1:
            self.cur_idx += 1
        elif key in ("up", "left") and self.cur_idx > 0:
            self.cur_idx -= 1
        elif key == "f4" and len(methods) > 1:
            self.method_idx = (self.method_idx + 1) % len(methods)
            self._load()
        elif key in ("enter", "f1"):
            if self.cur_idx < len(steps) and (steps[self.cur_idx].get("substeps") or []):
                self.expanded[self.cur_idx] = not self.expanded.get(self.cur_idx, False)
            elif key == "enter":
                if self.cur_idx < tot - 1:
                    self.cur_idx += 1
                else:
                    return ("back", None)
        return None

    def render(self):
        th = self.app.theme
        feui.clear(th["bg"])
        if not self.data or not self.data.get("has_steps"):
            feui.draw_chrome_header("STEPS", "FlowEvo", th)
            err = (self.data.get("error") if self.data else None) or "No steps for this one"
            prob = (self.data.get("problem_2d") if self.data else None) or _safe_spec2d(self.expr_str)
            _draw_spec2d_top(prob, 12, HDR_H + 14, W - 24, th["fg"], th, "md", "center", 44)
            feui.fill_rrect(24, 96, W - 48, 52, 7, th["card_bg"])
            feui.draw_rrect(24, 96, W - 48, 52, 7, th["border"])
            feui.draw_text(W // 2, 108, err, th["fg"], "md", bold=True, align="center")
            feui.draw_text(W // 2, 128, "Press clear or enter to return", th["muted"], "sm", align="center")
            feui.draw_softkeys(["", "", "", "", "back"], -1, th)
            feui.flush()
            return

        steps = self.data.get("steps") or []
        methods = self.data.get("methods") or []
        tot = self._total()
        rhdr = "F4: method" if len(methods) > 1 else "FlowEvo"
        feui.draw_chrome_header("STEPS  " + str(self.cur_idx + 1) + " / " + str(tot), rhdr, th)
        y = HDR_H + 4
        if self.cur_idx == 0:
            prob = self.data.get("problem_2d") or _safe_spec2d(self.expr_str)
            _, ph = _draw_spec2d_top(prob, 10, y, W - 24, th["fg"], th, "md", "center", 42)
            y += min(ph, 42) + 6

        end_y = SK_Y - 4
        idx = self.cur_idx
        while idx < tot and y < end_y - 24:
            on = (idx == self.cur_idx)
            if idx < len(steps):
                y += self._draw_step(idx, steps[idx], y, end_y - y, on, th) + 6
            else:
                ans = self.data.get("answer_2d") or _safe_spec2d(self.data.get("answer_str", ""))
                _, _, _, ah = _fit_layout_2d(ans, W - 36, "lg", 54)
                ch = min(end_y - y, max(44, ah + 28))
                feui.fill_rrect(8, y, W - 18, ch, 7, th["accent_bg"])
                feui.draw_rrect(8, y, W - 18, ch, 7, th["accent"] if on else th["border"])
                feui.draw_text(16, y + 5, "ANSWER", th["accent"], "sm", bold=True)
                _draw_spec2d_top(ans, 16, y + 18, W - 34, th["fg"], th, "lg", "center", max(20, ch - 22))
                y += ch + 6
            idx += 1

        feui.draw_scrollbar(W - 4, HDR_H + 6, SK_Y - HDR_H - 12, self.cur_idx, 1, tot, th)
        f1 = ""
        if self.cur_idx < len(steps) and (steps[self.cur_idx].get("substeps") or []):
            f1 = "hide sub" if self.expanded.get(self.cur_idx) else "substeps"
        feui.draw_softkeys([f1, "\u25b2 prev", "\u25bc next", "method" if len(methods) > 1 else "", "back"], -1, th)
        feui.flush()

    def _draw_step(self, idx, st, yt, mh, active, th):
        x, w = 8, W - 18
        rule, txt = st.get("rule") or "Step", st.get("text") or ""
        b2d, a2d = st.get("before_2d"), st.get("after_2d")
        subs = st.get("substeps") or []
        exp = self.expanded.get(idx, False)
        lines = _wrap_text(txt, w - 16, "sm")[:3] if txt else []
        h = 30 + len(lines) * 11
        if b2d:
            h += min(_fit_layout_2d(b2d, w - 16, "sm", 30)[3], 30) + 4
        if a2d:
            h += min(_fit_layout_2d(a2d, w - 16, "md", 44)[3], 44) + 6
        if subs:
            h += (14 + min(3, len(subs)) * 15) if exp else 16
        ch = min(mh, max(46, h + 4))
        feui.fill_rrect(x, yt, w, ch, 7, th["accent_bg"] if active else th["card_bg"])
        feui.draw_rrect(x, yt, w, ch, 7, th["accent"] if active else th["border"])
        feui.set_clip(x + 2, yt + 2, w - 4, ch - 4)
        cy = yt + 5
        feui.draw_text(x + 8, cy, "STEP " + str(idx + 1), th["accent"], "sm", bold=True)
        cy += 11
        feui.draw_text(x + 8, cy, rule, th["fg"], "md", bold=True, max_w=w - 16)
        cy += 14
        for ln in lines:
            feui.draw_text(x + 8, cy, ln, th["muted"], "sm")
            cy += 11
        if b2d and cy + 14 < yt + ch:
            _, bh = _draw_spec2d_top(b2d, x + 10, cy + 2, w - 20, th["muted"], th, "sm", "center", 30)
            cy += min(bh, 30) + 4
        if a2d and cy + 14 < yt + ch:
            _, ah = _draw_spec2d_top(a2d, x + 10, cy + 2, w - 20, th["fg"], th, "md", "center", 44)
            cy += min(ah, 44) + 4
        if subs and cy + 11 < yt + ch:
            if not exp:
                feui.draw_text(x + 8, cy + 1, "[enter] Side work (" + str(len(subs)) + ")", th["accent"], "sm", bold=True)
            else:
                feui.draw_text(x + 8, cy + 1, "Side work:", th["accent"], "sm", bold=True)
                cy += 12
                for sb in subs[:3]:
                    s_lbl = sb.get("rule") or sb.get("text") or ""
                    s_ex = sb.get("expr_str") or ""
                    feui.draw_text(x + 12, cy, ("- " + s_lbl + (": " + s_ex if s_ex else "")), th["fg"], "sm", max_w=w - 20)
                    cy += 13
        feui.clear_clip()
        return ch


APPS_DEFS = (
    ("area", "Area between curves", ("int", ("sym", "f-g"), ("sym", "x"), ("sym", "a"), ("sym", "b")),
     (("f", "between y=", "", "curve in x"), ("g", "and y=", "0: x-axis", "other curve"), ("a", "from x=", "where they meet", "blank=auto"), ("b", "to x=", "where they meet", "blank=auto"))),
    ("washers", "Volume (Washers)", ("row", [("sym", "\u03c0"), ("int", ("sym", "R\u00b2-r\u00b2"), ("sym", "x"), ("sym", "a"), ("sym", "b"))]),
     (("f", "between y=", "", "outer curve"), ("g", "and y=", "0: x-axis", "inner curve"), ("a", "from x=", "where they meet", "blank=auto"), ("b", "to x=", "where they meet", "blank=auto"), ("axis", "around y=", "0: x-axis", "axis y=c"))),
    ("shells", "Volume (Shells)", ("row", [("sym", "2\u03c0"), ("int", ("sym", "r\u00b7h"), ("sym", "x"), ("sym", "a"), ("sym", "b"))]),
     (("f", "between y=", "", "top curve"), ("g", "and y=", "0: x-axis", "bottom curve"), ("a", "from x=", "where they meet", "blank=auto"), ("b", "to x=", "where they meet", "blank=auto"), ("axis", "around x=", "0: y-axis", "axis x=c"))),
    ("arclength", "Arc length", ("int", ("sqrt", ("row", [("num", "1"), ("op", "+"), ("pow", ("paren", ("sym", "y'")), ("num", "2"))]), None), ("sym", "x"), ("sym", "a"), ("sym", "b")),
     (("f", "curve y=", "", "y=f(x)"), ("a", "from x=", "", "lower bound"), ("b", "to x=", "", "upper bound"))),
    ("surface", "Surface area", ("row", [("sym", "2\u03c0"), ("int", ("sym", "y"), ("sym", "s"), ("sym", "a"), ("sym", "b"))]),
     (("f", "curve y=", "", "y=f(x)"), ("a", "from x=", "", "lower bound"), ("b", "to x=", "", "upper bound"), ("axis", "around y=", "0: x-axis", "axis y=c"))),
    ("average", "Average value", ("row", [("frac", ("num", "1"), ("sym", "b-a")), ("int", ("sym", "f"), ("sym", "x"), ("sym", "a"), ("sym", "b"))]),
     (("f", "f(x) =", "", "function in x"), ("a", "from x=", "", "start a"), ("b", "to x=", "", "end b"))),
)


class AppsChooserScreen:
    def __init__(self, app):
        self.app = app
        self.sel = 0

    def step_key(self, key):
        if key in ("clear", "esc", "quit", "f5"):
            return ("back", None)
        if key in ("1", "2", "3", "4", "5", "6"):
            return ("open_form", int(key) - 1)
        if key == "left":
            self.sel = (self.sel - 1) % 6
        elif key == "right":
            self.sel = (self.sel + 1) % 6
        elif key == "up":
            self.sel = (self.sel - 2) % 6
        elif key == "down":
            self.sel = (self.sel + 2) % 6
        elif key == "enter":
            return ("open_form", self.sel)
        return None

    def render(self):
        th = self.app.theme
        feui.clear(th["bg"])
        feui.draw_chrome_header("CALCULUS APPLICATIONS", "FlowEvo", th)
        for i, (_, title, pv, _) in enumerate(APPS_DEFS):
            tx, ty = 8 + (i % 2) * 152, HDR_H + 8 + (i // 2) * 62
            on = (i == self.sel)
            bg = th["sel_bg"] if on else th["card_bg"]
            fg, sub = (th["sel_fg"], th["sel_fg"]) if on else (th["fg"], th["muted"])
            feui.fill_rrect(tx + 3, ty + 3, 146, 56, 6, bg)
            feui.draw_rrect(tx + 3, ty + 3, 146, 56, 6, th["accent"] if on else th["border"])
            _draw_spec2d_top(pv, tx + 6, ty + 7, 140, fg, th, "sm", "center", 32)
            feui.draw_text(tx + 76, ty + 44, str(i + 1) + ". " + title, sub, "sm", align="center")
        feui.draw_softkeys(["", "", "", "", "back"], -1, th)
        feui.flush()


def evaluate_application(*a, **kw):
    import fectrl
    return fectrl.evaluate_application(*a, **kw)


class AppsFormScreen:
    def __init__(self, app, idx, prefill_f=""):
        self.app = app
        self.aid, self.title, _, self.fields = APPS_DEFS[idx % len(APPS_DEFS)]
        self.sel = 0
        self.err = ""
        self.eds = []
        for i in range(len(self.fields)):
            import feedit
            ed = feedit.MathEditor()
            if i == 0 and prefill_f:
                ed.set_from_str(prefill_f)
            self.eds.append(ed)

    def step_key(self, key):
        self.err = ""
        ed = self.eds[self.sel]
        if key in ("esc", "quit", "f5"):
            return ("back", None)
        if key == "clear":
            if not ed.is_empty():
                ed.reset()
                return None
            return ("back", None)
        if key == "up":
            if ed.handle_key("up") in (None, "open_history") and self.sel > 0:
                self.sel -= 1
            return None
        if key == "down":
            if ed.handle_key("down") in (None, "open_search") and self.sel < len(self.eds) - 1:
                self.sel += 1
            return None
        if key == "enter":
            if self.sel < len(self.eds) - 1:
                self.sel += 1
                return None
            vals = {self.fields[i][0]: self.eds[i].to_expr_str() for i in range(len(self.fields))}
            if self.app is not None and hasattr(self.app, "_run_application"):
                return ("run_app", (self.aid, vals))
            res = evaluate_application(self.aid, vals, self.app.env, self.app.angle_mode)
            if not res.get("ok"):
                self.err = res.get("error", "Check inputs")
                return None
            return ("app_result", res)
        ed.handle_key(key)
        return None

    def render(self):
        th = self.app.theme
        feui.clear(th["bg"])
        feui.draw_chrome_header("APPLICATIONS", "FlowEvo", th)
        n, rh = len(self.fields), 28
        pw, ph = 308, 26 + n * rh + 24
        px, py = 6, max(HDR_H + 4, SK_Y - ph - 4)
        feui.fill_rrect(px, py, pw, ph, 7, th["card_bg"])
        feui.draw_rrect(px, py, pw, ph, 7, th["border"])
        feui.draw_text(px + 10, py + 6, self.title, th["fg"], "md", bold=True)
        fx, fw = px + 92, pw - 102
        for i, (_, lbl, emp, _) in enumerate(self.fields):
            ry = py + 26 + i * rh
            on = (i == self.sel)
            feui.draw_text(fx - 6, ry + 7, lbl, th["fg"] if on else th["muted"], "sm", align="right")
            feui.fill_rrect(fx, ry + 1, fw, rh - 5, 5, th["accent_bg"] if on else th.get("tile_bg", th["bg"]))
            if on:
                feui.draw_rrect(fx, ry + 1, fw, rh - 5, 5, th["accent"])
            ed = self.eds[i]
            if ed.is_empty():
                if on:
                    feui.fill_rect(fx + 5, ry + 5, 2, rh - 13, th["accent"])
                if emp:
                    feui.draw_text(fx + 10, ry + 7, emp, th["muted"], "sm", max_w=fw - 14)
            else:
                feui.set_clip(fx + 3, ry + 2, fw - 6, rh - 7)
                _draw_spec2d_top(ed.to_2d_spec(show_caret=on), fx + 5, ry + 4, fw - 10, th["fg"], th, "sm", "left", rh - 8)
                feui.clear_clip()
        hy = py + ph - 18
        feui.draw_text(px + 10, hy, self.err or self.fields[self.sel][3], th["error"] if self.err else th["muted"], "sm", max_w=195)
        feui.draw_text(px + pw - 10, hy, "next enter" if self.sel < n - 1 else "compute enter", th["accent"], "sm", bold=True, align="right")
        feui.draw_softkeys(["", "", "", "", "back"], -1, th)
        feui.flush()


class AnalyzeScreen:
    def __init__(self, app, expr_str):
        self.app = app
        self.expr_str = (expr_str or "x^3-3*x").strip()
        self.sel = 0
        self.sections = []
        self.err = None
        pk = _get_fepkst()
        self._has_pk = pk is not None
        if pk is not None:
            try:
                r = pk.analyze_func(self.expr_str, var="x", angle_mode=app.angle_mode)
                if not r or not r.get("ok"):
                    self.err = (r.get("error") if r else None) or "Cannot analyze"
                else:
                    for lbl, vs, v2d in (r.get("rows") or []):
                        if str(lbl).strip().lower() == "function":
                            continue
                        self.sections.append((str(lbl).upper(), str(vs), v2d))
            except Exception as e:
                self.err = str(e)

    def step_key(self, key):
        if key in ("clear", "esc", "quit", "f5"):
            return ("back", None)
        if key == "f1" and self._has_pk:
            return ("graph", self.expr_str)
        n = len(self.sections)
        if n:
            if key in ("down", "right") and self.sel < n - 1:
                self.sel += 1
            elif key in ("up", "left") and self.sel > 0:
                self.sel -= 1
        return None

    def render(self):
        th = self.app.theme
        feui.clear(th["bg"])
        if not self._has_pk:
            _draw_pack_missing("ANALYZE", "analyze(f)", th)
            feui.flush()
            return
        n = len(self.sections)
        feui.draw_chrome_header("ANALYSIS  " + (str(self.sel + 1) + " / " + str(n) if n else ""), "FlowEvo", th)
        if self.err:
            feui.draw_text(14, 80, self.err, th["error"], "md", max_w=W - 28)
            feui.draw_softkeys(["graph", "", "", "", "back"], -1, th)
            feui.flush()
            return
        y = HDR_H + 4
        if self.sel == 0:
            _, ph = _draw_spec2d_top(("row", [("sym", "f(x)="), _safe_spec2d(self.expr_str)]), 10, y, W - 24, th["fg"], th, "md", "center", 38)
            y += min(ph, 38) + 6
        idx = self.sel
        while idx < n and y < SK_Y - 26:
            lbl, vs, v2d = self.sections[idx]
            on = (idx == self.sel)
            use_2d = (v2d is not None and len(vs) < 28)
            if use_2d:
                _, _, _, vh = _fit_layout_2d(v2d, W - 36, "sm", 40)
                ch = min(SK_Y - 4 - y, max(36, 20 + vh + 6))
            else:
                lines = _wrap_text(vs, W - 36, "sm")
                ch = min(SK_Y - 4 - y, max(36, 22 + min(3, len(lines)) * 12))
            if on:
                feui.fill_rrect(8, y, W - 18, ch, 6, th["accent_bg"])
                feui.draw_rrect(8, y, W - 18, ch, 6, th["accent"])
            else:
                feui.draw_line(10, y + ch, W - 12, y + ch, th["border"])
            feui.set_clip(10, y + 2, W - 22, ch - 4)
            feui.draw_text(16, y + 4, lbl, th["accent"], "sm", bold=True)
            if use_2d:
                _draw_spec2d_top(v2d, 16, y + 17, W - 36, th["fg"], th, "sm", "left", max(14, ch - 20))
            else:
                ty = y + 17
                for ln in lines[:3]:
                    if ty + 10 < y + ch:
                        feui.draw_text(16, ty, ln, th["fg"], "sm")
                        ty += 12
            feui.clear_clip()
            y += ch + 5
            idx += 1
        feui.draw_scrollbar(W - 4, HDR_H + 6, SK_Y - HDR_H - 12, self.sel, 1, n, th)
        feui.draw_softkeys(["graph", "\u25b2", "\u25bc", "", "back"], -1, th)
        feui.flush()

