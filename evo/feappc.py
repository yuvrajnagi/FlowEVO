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
        sp = feparse.to_2d(feparse.parse_expr(s))
        if sp:
            return sp
    except Exception:
        pass
    return ("sym", s)


_fit_layout_2d = feui.fit_layout_2d
_draw_spec2d_top = feui.draw_spec2d_top
_wrap_text = feui.wrap_text


def _fmt_short(v, sig=5):
    if v is None:
        return "none"
    try:
        if math.isnan(v) or math.isinf(v):
            return "undef"
    except Exception:
        return str(v)
    if abs(v) < 1e-11:
        return "0"
    a = abs(v)
    if a >= 1e6 or a < 1e-4:
        return ("{0:." + str(max(1, sig - 1)) + "e}").format(v).replace("e+0", "e").replace("e+", "e").replace("e-0", "e-")
    dec = max(0, min(5, sig - 1 - int(math.floor(math.log10(a)))))
    s = ("{0:." + str(dec) + "f}").format(v)
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def _draw_pack_missing(hdr, feature, th):
    feui.draw_chrome_header(hdr, "Pack Missing", th)
    feui.fill_rrect(16, 58, W - 32, 98, 7, th["card_bg"])
    feui.draw_rrect(16, 58, W - 32, 98, 7, th["border"])
    feui.draw_text(28, 70, "Pack not installed", th["error"], "md", bold=True)
    y = 92
    for ln in _wrap_text(feature + " requires the Stats, Probability & Analyze pack (FEPKST).", W - 56, "sm"):
        feui.draw_text(28, y, ln, th["fg"], "sm")
        y += 13
    feui.draw_text(28, 136, "Install FEPKST via FlowEvo Installer", th["muted"], "sm")
    feui.draw_softkeys(["", "", "", "", "back"], -1, th)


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


def _find_intersections(f_s, g_s, env, ang):
    import feparse
    diff = "(" + f_s + ")-(" + g_s + ")"
    roots = []
    try:
        import fecas
        r = fecas.eval_cas("solve(" + diff + "=0,x)", env=env, simplify=True, angle_mode=ang)
        if r.get("ok") and r.get("exact"):
            cl = r["exact"].replace("[", "").replace("]", "").replace("{", "").replace("}", "")
            for p in cl.split(","):
                p = p.split("=")[-1].strip()
                if not p or ("i" in p and "pi" not in p):
                    continue
                v = feparse.eval_num_ast(p, {}, env=env, angle_mode=ang)
                if v is not None and not math.isnan(v) and not math.isinf(v):
                    roots.append((v, p))
    except Exception:
        pass
    if len(roots) < 2:
        try:
            ast = feparse.parse_expr(diff)
            px, py = -12.0, feparse.eval_num_ast(ast, {"x": -12.0}, env=env, angle_mode=ang)
            for i in range(1, 121):
                x = -12.0 + 0.2 * i
                y = feparse.eval_num_ast(ast, {"x": x}, env=env, angle_mode=ang)
                if py is not None and y is not None:
                    if abs(y) < 1e-7:
                        roots.append((x, _fmt_short(x, 5)))
                    elif py * y < 0:
                        lo, hi, flo = px, x, py
                        for _ in range(22):
                            m = 0.5 * (lo + hi)
                            fm = feparse.eval_num_ast(ast, {"x": m}, env=env, angle_mode=ang)
                            if fm is None:
                                break
                            if flo * fm <= 0:
                                hi = m
                            else:
                                lo, flo = m, fm
                        rv = 0.5 * (lo + hi)
                        if abs(rv - round(rv)) < 1e-4:
                            rv = float(round(rv))
                        roots.append((rv, _fmt_short(rv, 5)))
                px, py = x, y
        except Exception:
            pass
    roots.sort(key=lambda t: t[0])
    out = []
    for v, s in roots:
        if not out or abs(v - out[-1][0]) > 1e-3:
            out.append((v, s))
    return out


def _simpson_expr(expr, a, b, env, ang):
    import feparse
    try:
        ast = feparse.parse_expr(expr)
    except Exception:
        ast = expr
    n, h, tot = 64, (b - a) / 64.0, 0.0
    for i in range(n + 1):
        v = feparse.eval_num_ast(ast, {"x": a + i * h}, env=env, angle_mode=ang)
        if v is None or math.isnan(v) or math.isinf(v):
            return None
        tot += (1.0 if i in (0, n) else (4.0 if (i & 1) else 2.0)) * v
    return tot * h / 3.0


def evaluate_application(aid, vals, env, ang):
    import fecas
    import feparse
    f = (vals.get("f") or "").strip()
    g = (vals.get("g") or "").strip() or "0"
    a_s, b_s = (vals.get("a") or "").strip(), (vals.get("b") or "").strip()
    ax_s = (vals.get("axis") or "").strip() or "0"
    if not f:
        return {"ok": False, "error": "Enter a curve f(x) first"}
    steps = []
    if aid in ("area", "washers", "shells") and not a_s and not b_s:
        pts = _find_intersections(f, g, env, ang)
        if len(pts) < 2:
            return {"ok": False, "error": "Curves need 2 intersections or bounds"}
        a_v, a_s = pts[0]
        b_v, b_s = pts[-1]
        steps.append({"rule": "Find intersections", "text": "Solve f(x) = g(x) for bounds.", "before_2d": _safe_spec2d(f + "=" + g), "after_2d": _safe_spec2d("x=" + a_s + ", x=" + b_s), "expr_str": "x=" + a_s + "," + b_s, "substeps": []})
    else:
        if not a_s or not b_s:
            return {"ok": False, "error": "Enter both bounds a and b"}
        a_v = feparse.eval_num_ast(a_s, {}, env=env, angle_mode=ang)
        b_v = feparse.eval_num_ast(b_s, {}, env=env, angle_mode=ang)
        if a_v is None or b_v is None:
            return {"ok": False, "error": "Invalid bounds"}
        if a_v > b_v:
            a_v, b_v, a_s, b_s = b_v, a_v, b_s, a_s

    mid = 0.5 * (a_v + b_v)
    fm = feparse.eval_num_ast(f, {"x": mid}, env=env, angle_mode=ang) or 0.0
    gm = feparse.eval_num_ast(g, {"x": mid}, env=env, angle_mode=ang) or 0.0
    top, bot = (g, f) if gm > fm else (f, g)

    if aid == "area":
        ig = "(" + top + ")" if bot == "0" else "(" + top + ")-(" + bot + ")"
        cmd = "integrate(" + ig + ",x," + a_s + "," + b_s + ")"
        title, note = "Area between curves", "Area = \u222b (top - bottom) dx"
    elif aid == "washers":
        cv = feparse.eval_num_ast(ax_s, {}, env=env, angle_mode=ang) or 0.0
        R, r = (("(" + g + ")-(" + ax_s + ")", "(" + f + ")-(" + ax_s + ")") if abs(gm - cv) > abs(fm - cv) else ("(" + f + ")-(" + ax_s + ")", "(" + g + ")-(" + ax_s + ")"))
        if ax_s == "0":
            R, r = "(" + (g if abs(gm) > abs(fm) else f) + ")", "(" + (f if abs(gm) > abs(fm) else g) + ")"
        ig = "pi*(" + R + "^2-" + r + "^2)" if (g != "0" or ax_s != "0") else "pi*" + R + "^2"
        cmd = "integrate(" + ig + ",x," + a_s + "," + b_s + ")"
        title, note = "Volume (Washers)", "V = \u03c0 \u222b (R\u00b2 - r\u00b2) dx"
    elif aid == "shells":
        cv = feparse.eval_num_ast(ax_s, {}, env=env, angle_mode=ang) or 0.0
        rad = "x" if (ax_s == "0" and mid >= 0) else ("(-x)" if ax_s == "0" else ("(x-(" + ax_s + "))" if mid >= cv else "((" + ax_s + ")-x)"))
        ig = "2*pi*" + rad + "*((" + top + ")-(" + bot + "))"
        cmd = "integrate(" + ig + ",x," + a_s + "," + b_s + ")"
        title, note = "Volume (Shells)", "V = 2\u03c0 \u222b r(x) h(x) dx"
    elif aid == "arclength":
        df = fecas.eval_cas("diff(" + f + ",x)", env=env, simplify=True, angle_mode=ang).get("exact") or "diff(" + f + ",x)"
        steps.append({"rule": "Derivative", "text": "Compute dy/dx.", "before_2d": _safe_spec2d("diff(" + f + ",x)"), "after_2d": _safe_spec2d(df), "expr_str": df, "substeps": []})
        ig = "sqrt(1+(" + df + ")^2)"
        cmd = "integrate(" + ig + ",x," + a_s + "," + b_s + ")"
        title, note = "Arc length", "L = \u222b \u221a(1 + (dy/dx)\u00b2) dx"
    elif aid == "surface":
        df = fecas.eval_cas("diff(" + f + ",x)", env=env, simplify=True, angle_mode=ang).get("exact") or "diff(" + f + ",x)"
        rad = "(" + f + ")" if ax_s == "0" else "abs((" + f + ")-(" + ax_s + "))"
        ig = "2*pi*" + rad + "*sqrt(1+(" + df + ")^2)"
        cmd = "integrate(" + ig + ",x," + a_s + "," + b_s + ")"
        title, note = "Surface area", "S = 2\u03c0 \u222b r \u221a(1 + (dy/dx)\u00b2) dx"
    else:
        ig = f
        cmd = "(1/((" + b_s + ")-(" + a_s + ")))*integrate(" + f + ",x," + a_s + "," + b_s + ")"
        title, note = "Average value", "f_avg = 1/(b-a) \u222b f(x) dx"

    setup_2d = _safe_spec2d(cmd)
    steps.append({"rule": "Set up integral", "text": note, "before_2d": None, "after_2d": setup_2d, "expr_str": cmd, "substeps": []})
    res = fecas.eval_cas(cmd, env=env, simplify=True, angle_mode=ang)
    exact = res.get("exact") if res.get("ok") else None
    approx = res.get("approx") if res.get("ok") else None
    ans_2d = res.get("spec2d") if res.get("ok") else None
    if not exact or "integrate(" in str(exact):
        nv = _simpson_expr(ig, a_v, b_v, env, ang)
        if nv is not None:
            if aid == "average" and b_v != a_v:
                nv /= (b_v - a_v)
            approx = _fmt_short(nv, 6)
            exact, ans_2d = approx, ("num", approx)
    try:
        import festep
        sr = festep.explain_steps(cmd, env=env, method_idx=0, angle_mode=ang)
        if sr and sr.get("has_steps"):
            steps.extend(sr.get("steps") or [])
    except Exception:
        pass
    if not exact:
        return {"ok": False, "error": res.get("error") or "Evaluation failed"}
    ans_2d = ans_2d or _safe_spec2d(exact)
    return {
        "ok": True, "title": title, "in_str": cmd, "in_spec": setup_2d, "exact": exact,
        "approx": approx, "spec2d": ans_2d, "forms": res.get("forms") if res.get("ok") else [],
        "steps_data": {"has_steps": True, "title": title, "problem_2d": setup_2d, "answer_2d": ans_2d, "answer_str": exact, "steps": steps, "methods": [title], "method_idx": 0},
    }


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

