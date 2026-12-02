import gc
import math
import sys

import feui

W = 320
H = 240
HDR_H = 16
SK_Y = 222

_PACK_MODS = {"series": "fepksr", "vectors": "fepkvc", "diffeq": "fepkde", "stats": "fepkst"}
_PACK_AVAIL = {}


def _has_pack(k):
    mn = _PACK_MODS.get(k)
    if not mn:
        return False
    if mn in sys.modules:
        return sys.modules[mn] is not None
    if k in _PACK_AVAIL:
        return _PACK_AVAIL[k]
    try:
        __import__(mn)
        ok = True
        if mn in sys.modules:
            del sys.modules[mn]
            gc.collect()
    except Exception:
        ok = False
    _PACK_AVAIL[k] = ok
    return ok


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


def _k2ch(k):
    if len(k) == 1 and 32 <= ord(k) < 127:
        return k
    return {"neg": "-", "var_x": "x", "lparen": "(", "rparen": ")", "comma": ","}.get(k, "")


def _draw_popup_menu(x, y, items, sel_idx, theme, title=None):
    import fepop
    return fepop._draw_popup_menu(x, y, items, sel_idx, theme, title)


_CATALOG_DATA = "integrate|integrate(f,x,[a,b])|calculus|Integral|integrate(x*sin(x),x)\ndiff|diff(f,x,[n])|calculus|Derivative|diff(sin(x^2),x)\nlimit|limit(f,x,a,[dir])|calculus|Limit|limit(sin(x)/x,x,0)\nsum|sum(f,n,a,b)|calculus|Summation|sum(1/n^2,n,1,oo)\ntaylor|taylor(f,x,a,n)|calculus|Taylor poly|taylor(sin(x),x,0,5)\nseries|series(f,x,a,n)|calculus|Power series|series(e^x,x,0,4)\nriemann|riemann(f,x,a,b,n)|calculus|Riemann sum|riemann(x^2,x,0,1,4)\nimplicitdiff|implicitdiff(eq,x,y)|calculus|Implicit dy/dx|implicitdiff(x^2+y^2=1,x,y)\nanalyze|analyze(f)|calculus|Curve study|analyze((x^2-1)/(x-2))\narea|area(f,g,a,b)|calculus|Area betw curves|area(x+2,x^2)\nvolume|volume(f,g,a,b)|calculus|Volume of rev|volume(x,x^2,0,1)\narclength|arclength(f,a,b)|calculus|Arc length|arclength(x^(3/2),0,4)\nsurfacearea|surfacearea(f,a,b)|calculus|Surface area|surfacearea(sqrt(x),0,1)\naverage|average(f,a,b)|calculus|Avg value|average(x^2,0,3)\ndesolve|desolve(y'=f,x,y)|calculus|Solve ODE|desolve(y''+4*y=0,x,y)\nconverges|converges(a_n,n)|calculus|Series test|converges(1/n^2,n)\nioc|ioc(a_n,n,x)|calculus|Interval conv|ioc(x^n/n,n,x)\nfactor|factor(expr)|algebra|Factor poly|factor(x^3-x)\nexpand|expand(expr)|algebra|Expand|expand((x+1)^3)\nsimplify|simplify(expr)|algebra|Simplify|simplify((x^2-1)/(x-1))\nsolve|solve(eq,x)|algebra|Solve eq/sys|solve(x^2-5*x+6=0,x)\ncsolve|csolve(eq,x)|algebra|Complex solve|csolve(x^2+9=0,x)\npartfrac|partfrac(expr,x)|algebra|Partial frac|partfrac(1/(x^2-1),x)\nquo|quo(p,q,x)|algebra|Poly quotient|quo(x^3-1,x-1,x)\nrem|rem(p,q,x)|algebra|Poly remainder|rem(x^3+2,x-1,x)\nsubst|subst(expr,x=a)|algebra|Substitute|subst(x^2+1,x=3)\nabs|abs(x)|algebra|Abs value|abs(-5)\nsqrt|sqrt(x)|algebra|Square root|sqrt(12)\nsurd|surd(x,n)|algebra|Real nth root|surd(27,3)\nln|ln(x)|algebra|Natural log|ln(e^3)\nlog|log(x,[b])|algebra|Log base 10/b|log(8,4)\nlogb|logb(x,b)|algebra|Log base b|logb(8,2)\nexp|exp(x)|algebra|Exp e^x|exp(0)\nsin|sin(x)|trig|Sine|sin(pi/6)\ncos|cos(x)|trig|Cosine|cos(pi/3)\ntan|tan(x)|trig|Tangent|tan(pi/4)\narcsin|arcsin(x)|trig|Inverse sin|arcsin(1/2)\narccos|arccos(x)|trig|Inverse cos|arccos(0.5)\narctan|arctan(x)|trig|Inverse tan|arctan(1)\ncsc|csc(x)|trig|Cosecant|csc(pi/6)\nsec|sec(x)|trig|Secant|sec(pi/3)\ncot|cot(x)|trig|Cotangent|cot(pi/4)\nsinh|sinh(x)|trig|Hyp sine|sinh(0)\ncosh|cosh(x)|trig|Hyp cosine|cosh(0)\ntanh|tanh(x)|trig|Hyp tan|tanh(0)\ndot|dot(u,v)|numbers|Dot product|dot([1,2,3],[4,5,6])\ncross|cross(u,v)|numbers|Cross product|cross([1,0,0],[0,1,0])\nproj|proj(u,v)|numbers|Vector proj|proj([3,4],[1,0])\ngrad|grad(f,[x,y])|calculus|Gradient|grad(x^2*y,[x,y])\ngcd|gcd(a,b)|numbers|GCD|gcd(24,36)\nlcm|lcm(a,b)|numbers|LCM|lcm(12,18)\ndet|det(A)|numbers|Matrix det|det([[1,2],[3,4]])\nre|re(z)|numbers|Real part|re(3+4*i)\nim|im(z)|numbers|Imag part|im(3+4*i)\nconj|conj(z)|numbers|Conjugate|conj(2+3*i)\nmean|mean(L)|numbers|Mean|mean([2,4,6,8])\nmedian|median(L)|numbers|Median|median([1,3,7,9])\nstddev|stddev(L)|numbers|Sample SD|stddev([2,4,5,7])\ngraph|graph(f)|calculus|Graph curve|graph(x^3-3*x)\nplotpolar|plotpolar(r,theta)|calculus|Polar curve|plotpolar(2*cos(2*theta),theta)\nplotparam|plotparam([x,y],t)|calculus|Param curve|plotparam([3*cos(t),2*sin(t)],t)\nplotfield|plotfield(f,x,y)|calculus|Slope field|plotfield(x-y,x,y)\n"


def _iter_catalog():
    p = 0
    n = len(_CATALOG_DATA)
    while p < n:
        e = _CATALOG_DATA.find("\n", p)
        if e < 0:
            e = n
        if e > p:
            yield tuple(_CATALOG_DATA[p:e].split("|"))
        p = e + 1


def lookup_hint(text):
    s = str(text or "").strip()
    if not s:
        return None
    d, cand = 0, None
    for j in range(len(s) - 1, -1, -1):
        c = s[j]
        if c == ")":
            d += 1
        elif c == "(":
            if d > 0:
                d -= 1
            else:
                k = j - 1
                while k >= 0 and (s[k].isalnum() or s[k] == "_"):
                    k -= 1
                cand = s[k + 1:j].lower()
                break
    if not cand:
        k = len(s) - 1
        while k >= 0 and (s[k].isalnum() or s[k] == "_"):
            k -= 1
        cand = s[k + 1:].lower()
    if not cand or len(cand) < 2:
        return None
    for name, sig, _, desc, ex in _iter_catalog():
        if name == cand or name.startswith(cand):
            return sig + " - " + desc + " (" + ex + ")"
    return None


def PopoverMenu(app, menu_id):
    import fepop
    return fepop.PopoverMenu(app, menu_id)


class HistoryScreen:
    def __init__(self, app):
        self.app = app
        self.sel = max(0, len(app.history) - 1)
        self.paste_ans = False
        self.scroll = max(0, self.sel - 2)

    def step_key(self, key):
        if key in ("clear", "esc", "quit", "f5"):
            return ("back", None)
        n = len(self.app.history)
        if not n:
            return ("back", None) if key in ("enter", "down") else None
        if key == "up" and self.sel > 0:
            self.sel -= 1
        elif key == "down":
            if self.sel < n - 1:
                self.sel += 1
            else:
                return ("back", None)
        elif key == "left":
            self.paste_ans = False
        elif key == "right":
            self.paste_ans = True
        elif key == "enter":
            e = self.app.history[self.sel]
            return ("paste", e["exact"] if (self.paste_ans and e.get("exact")) else e["in_str"])
        return None

    def render(self):
        th = self.app.theme
        feui.clear(th["bg"])
        n = len(self.app.history)
        feui.draw_chrome_header("HISTORY  " + (str(self.sel + 1) + " / " + str(n) if n else "empty"), "FlowEvo", th)
        if not n:
            feui.draw_text(W // 2, 104, "No calculations yet", th["muted"], "md", align="center")
            feui.draw_softkeys(["", "", "", "", "back"], -1, th)
            feui.flush()
            return
        if self.sel < self.scroll:
            self.scroll = self.sel
        elif self.sel >= self.scroll + 3:
            self.scroll = self.sel - 2
        y = HDR_H + 6
        for i in range(self.scroll, min(n, self.scroll + 3)):
            e = self.app.history[i]
            on = (i == self.sel)
            if on:
                feui.fill_rrect(6, y, W - 12, 56, 6, th["accent_bg"])
                feui.draw_rrect(6, y, W - 12, 56, 6, th["accent"])
            else:
                feui.draw_line(10, y + 56, W - 10, y + 56, th["border"])
            ic = th["accent"] if (on and not self.paste_ans) else th["muted"]
            ac = th["accent"] if (on and self.paste_ans) else th["fg"]
            _draw_spec2d_top(e.get("in_spec") or _safe_spec2d(e["in_str"]), 12, y + 4, W - 26, ic, th, "sm", "left", 20)
            _draw_spec2d_top(e.get("spec2d") or _safe_spec2d(e.get("exact", "")), 12, y + 26, W - 26, ac, th, "md", "right", 26)
            y += 60
        fy = SK_Y - 17
        feui.draw_line(8, fy - 3, W - 8, fy - 3, th["border"])
        feui.draw_text(10, fy, "enter: paste " + ("[answer]" if self.paste_ans else "[input]") + "   \u25c0 in  \u25b6 ans", th["muted"], "sm")
        feui.draw_softkeys(["", "", "", "", "back"], -1, th)
        feui.flush()


class CatalogScreen:
    TABS = ("all", "algebra", "calculus", "trig", "numbers")

    def __init__(self, app):
        self.app = app
        self.query = ""
        self.tab_idx = 0
        self.sel = 0
        self.scroll = 0
        self.matches = []
        self._refilter()

    def _refilter(self):
        q, cat = self.query.lower().strip(), self.TABS[self.tab_idx]
        c0, c1, c2 = [], [], []
        for e in _iter_catalog():
            if cat != "all" and e[2] != cat:
                continue
            if not q or e[0].startswith(q):
                c0.append(e)
            elif q in e[0]:
                c1.append(e)
            elif q in e[3].lower() or q in e[1].lower():
                c2.append(e)
        self.matches = c0 + c1 + c2
        self.sel = min(self.sel, max(0, len(self.matches) - 1))
        self.scroll = 0

    def step_key(self, key):
        if key in ("esc", "quit"):
            return ("back", None)
        if key == "clear":
            if self.query:
                self.query = ""
                self._refilter()
                return None
            return ("back", None)
        if key in ("f1", "f2", "f3", "f4", "f5"):
            self.tab_idx, self.sel = int(key[1]) - 1, 0
            self._refilter()
            return None
        if key == "up" and self.matches:
            self.sel = (self.sel - 1) % len(self.matches)
        elif key == "down" and self.matches:
            self.sel = (self.sel + 1) % len(self.matches)
        elif key in ("del", "backspace") and self.query:
            self.query = self.query[:-1]
            self._refilter()
        elif key == "enter":
            return ("insert", self.matches[self.sel][0] + "(") if self.matches else ("back", None)
        else:
            ch = _k2ch(key)
            if ch and ch.isalnum() and len(self.query) < 16:
                self.query += ch.lower()
                self.sel = 0
                self._refilter()
        return None

    def render(self):
        th = self.app.theme
        feui.clear(th["bg"])
        feui.draw_chrome_header("COMMANDS", "FlowEvo", th)
        sy = HDR_H + 3
        feui.fill_rrect(6, sy, W - 12, 20, 6, th["card_bg"])
        feui.draw_rrect(6, sy, W - 12, 20, 6, th["accent"])
        feui.draw_icon("search", 11, sy + 5, th["muted"])
        feui.draw_text(25, sy + 4, self.query or "type to search...", th["fg"] if self.query else th["muted"], "md")
        if self.query:
            feui.fill_rect(26 + feui.text_width(self.query, "md"), sy + 3, 2, 13, th["accent"])
        feui.draw_text(W - 12, sy + 5, str(len(self.matches)) + " matches", th["muted"], "sm", align="right")
        ly, rh, vis = sy + 24, 18, 7
        if self.sel < self.scroll:
            self.scroll = self.sel
        elif self.sel >= self.scroll + vis:
            self.scroll = self.sel - vis + 1
        for i in range(vis):
            idx = self.scroll + i
            if idx >= len(self.matches):
                break
            nm, sig, _, desc, _ = self.matches[idx]
            ry = ly + i * rh
            on = (idx == self.sel)
            if on:
                feui.fill_rrect(6, ry, W - 14, rh - 1, 4, th["sel_bg"])
            fg, dc = (th["sel_fg"], th["sel_fg"]) if on else (th["fg"], th["muted"])
            feui.draw_text(10, ry + 3, nm, fg, "md", bold=True, max_w=84)
            feui.draw_text(98, ry + 4, desc, dc, "sm", max_w=W - 110)
        feui.draw_scrollbar(W - 5, ly, vis * rh, self.scroll, vis, len(self.matches), th)
        fy = ly + vis * rh + 3
        feui.draw_line(6, fy, W - 6, fy, th["border"])
        if self.matches:
            _, sig, _, _, ex = self.matches[self.sel]
            feui.draw_text(8, fy + 3, sig, th["fg"], "sm", bold=True, max_w=230)
            feui.draw_text(W - 8, fy + 3, "enter insert", th["accent"], "sm", align="right")
            _draw_spec2d_top(_safe_spec2d(ex), 8, fy + 16, W - 16, th["muted"], th, "sm", "left", 24)
        feui.draw_softkeys(self.TABS, self.tab_idx, th)
        feui.flush()


class ThemesScreen:
    def __init__(self, app):
        self.app = app
        self.orig = app.theme_name
        self.names = list(feui.THEME_NAMES)
        self.sel = self.names.index(self.orig) if self.orig in self.names else 0

    def step_key(self, key):
        n = len(self.names)
        if key in ("clear", "esc", "quit", "f5"):
            self.app.set_theme(self.orig)
            return ("back", None)
        if key == "enter":
            self.app.set_theme(self.names[self.sel])
            return ("back", None)
        if key in ("1", "2", "3", "4", "5", "6", "7", "8", "9"):
            i = int(key) - 1
            if i < n:
                self.sel = i
                self.app.set_theme(self.names[i])
                return ("back", None)
        old = self.sel
        if key == "left":
            self.sel = self.sel - 1 if (self.sel % 3) else self.sel + 2
        elif key == "right":
            self.sel = self.sel + 1 if (self.sel % 3 < 2) else self.sel - 2
        elif key == "up":
            self.sel = self.sel - 3 if self.sel >= 3 else self.sel + 6
        elif key == "down":
            self.sel = self.sel + 3 if self.sel < 6 else self.sel - 6
        self.sel = min(self.sel, n - 1)
        if self.sel != old:
            self.app.set_theme(self.names[self.sel])
        return None

    def render(self):
        th = self.app.theme
        feui.clear(th["bg"])
        feui.draw_chrome_header("THEMES  " + self.app.theme_name.upper(), "FlowEvo", th)
        tw, th_h = 98, 54
        pw, ph = 3 * tw + 12, 3 * th_h + 12
        px, py = (W - pw) // 2, HDR_H + (SK_Y - HDR_H - ph) // 2
        feui.fill_rrect(px, py, pw, ph, 7, th["card_bg"])
        feui.draw_rrect(px, py, pw, ph, 7, th["border"])
        for k, nm in enumerate(self.names[:9]):
            pal = feui.THEMES[nm]
            x, y = px + 6 + (k % 3) * tw, py + 6 + (k // 3) * th_h
            on = (k == self.sel)
            feui.fill_rrect(x + 3, y + 3, tw - 6, th_h - 6, 6, pal["bg"])
            feui.draw_rrect(x + 3, y + 3, tw - 6, th_h - 6, 6, th["accent"] if on else pal["border"])
            if on:
                feui.draw_rrect(x + 2, y + 2, tw - 4, th_h - 4, 7, th["accent"])
            feui.draw_text(x + 11, y + 11, nm, pal["fg"], "md", bold=True)
            for j, dc in enumerate((pal["accent"], pal["error"], pal.get("curve4", pal.get("curve3", pal["ok"])), pal["ok"])):
                feui.draw_circle(x + 15 + j * 13, y + 35, 4, dc, fill=True)
        feui.draw_softkeys(["", "", "", "", "back"], 4, th)
        feui.flush()


class ModeScreen:
    def __init__(self, app, start_sub=None):
        self.app = app
        self.sel = 0
        self.sub = start_sub

    def step_key(self, key):
        if self.sub is not None:
            if key in ("clear", "esc", "enter", "f5", "mode"):
                if self.sub == "packs_direct":
                    return ("back", None)
                self.sub = None
            return None
        if key in ("clear", "esc", "mode", "f5"):
            return ("back", None)
        if key == "quit":
            return ("quit", None)
        if key == "up":
            self.sel = (self.sel - 1) % 6
        elif key == "down":
            self.sel = (self.sel + 1) % 6
        elif key in ("1", "2", "3", "4", "5", "6"):
            self.sel, key = int(key) - 1, "enter"
        if key in ("enter", "left", "right"):
            if self.sel == 0:
                self.app.simplify_on = not self.app.simplify_on
                self.app.save_session()
            elif self.sel == 1:
                self.app.angle_mode = "deg" if self.app.angle_mode == "rad" else "rad"
                self.app.save_session()
            elif key == "enter":
                if self.sel == 2:
                    self.sub = "packs"
                elif self.sel == 3:
                    self.sub = "shortcuts"
                elif self.sel == 4:
                    self.sub = "about"
                elif self.sel == 5:
                    return ("quit", None)
        return None

    def render(self):
        th = self.app.theme
        feui.clear(th["bg"])
        if self.sub in ("packs", "packs_direct"):
            feui.draw_chrome_header("INSTALLED PACKS", "FlowEvo", th)
            rows = (
                ("Core CAS, Steps & Graph", "Core", True),
                ("Series & sequences", "FEPKSR", _has_pack("series")),
                ("Vectors, lines & curves", "FEPKVC", _has_pack("vectors")),
                ("Differential equations", "FEPKDE", _has_pack("diffeq")),
                ("Stats, prob & analyze", "FEPKST", _has_pack("stats")),
            )
            y = HDR_H + 10
            for nm, mod, ok in rows:
                feui.fill_rrect(10, y, W - 20, 32, 6, th["card_bg"])
                feui.draw_rrect(10, y, W - 20, 32, 6, th["border"])
                feui.draw_text(18, y + 5, nm, th["fg"], "md", bold=True)
                feui.draw_text(18, y + 19, "32 core modules" if mod == "Core" else (mod + ".8xpy2"), th["muted"], "sm")
                feui.draw_text(W - 18, y + 10, "Installed" if ok else "Not installed", th["ok"] if ok else th["muted"], "sm", bold=ok, align="right")
                y += 37
        elif self.sub == "shortcuts":
            feui.draw_chrome_header("SHORTCUTS", "FlowEvo", th)
            rows = (
                ("F1-F5", "Alg, Calc, Trig, Sym/Forms, More"),
                ("math", "2D templates (frac, root, int, log_b)"),
                ("enter", "Evaluate / Steps on answer"),
                ("F4 ans", "Cycle exact / factored / decimal"),
                ("\u25b6 ans", "What next? action row"),
                ("\u25b2 / \u25bc", "History / Live command search"),
                ("2nd (-)", "Ans (previous answer)"),
                ("2nd ent", "ENTRY (recall last input)"),
                ("sto\u2192", "Store variable (5 -> b)"),
                ("clear", "Clear line / clear answer"),
            )
            for i, (k, d) in enumerate(rows):
                y = HDR_H + 8 + i * 18
                feui.draw_text(10, y, k, th["accent"], "sm", bold=True)
                feui.draw_text(74, y, d, th["fg"], "sm")
        elif self.sub == "about":
            feui.draw_chrome_header("ABOUT FLOWEVO", "FlowEvo", th)
            feui.fill_rrect(14, HDR_H + 14, W - 28, 152, 7, th["card_bg"])
            feui.draw_rrect(14, HDR_H + 14, W - 28, 152, 7, th["border"])
            feui.draw_text(24, HDR_H + 26, "FlowEvo v1.0", th["accent"], "lg", bold=True)
            feui.draw_text(24, HDR_H + 50, "Calculus on your TI-84 Evo", th["fg"], "md")
            feui.draw_text(24, HDR_H + 70, "Pure TI-Python rebuild of FlowCE", th["muted"], "sm")
            feui.draw_text(24, HDR_H + 86, "No jailbreak, no wipe required.", th["muted"], "sm")
            feui.draw_text(24, HDR_H + 106, "Theme: " + self.app.theme_name, th["fg"], "sm")
            if hasattr(gc, "mem_free"):
                try:
                    feui.draw_text(24, HDR_H + 124, "Free RAM: " + str(gc.mem_free() // 1024) + " KB", th["ok"], "sm")
                except Exception:
                    pass
            feui.draw_text(24, HDR_H + 142, "320x240 ti_draw | .8xv PYCD", th["muted"], "sm")
        else:
            feui.draw_chrome_header("MODE & SETTINGS", "FlowEvo", th)
            pcnt = sum(1 for k in ("series", "vectors", "diffeq", "stats") if _has_pack(k))
            rows = (
                ("Simplify answers", "On" if self.app.simplify_on else "Off"),
                ("Angle", "Radians" if self.app.angle_mode == "rad" else "Degrees"),
                ("Installed packs", str(pcnt) + "/4 packs >"),
                ("Shortcuts", "key guide >"),
                ("About FlowEvo", "v1.0 Evo >"),
                ("Quit FlowEvo", ""),
            )
            for i, (lbl, val) in enumerate(rows):
                y = HDR_H + 10 + i * 28
                on = (i == self.sel)
                feui.fill_rrect(10, y, W - 20, 24, 6, th["sel_bg"] if on else th["card_bg"])
                feui.draw_rrect(10, y, W - 20, 24, 6, th["accent"] if on else th["border"])
                feui.draw_text(18, y + 6, lbl, th["sel_fg"] if on else th["fg"], "md", bold=on)
                if val:
                    feui.draw_text(W - 18, y + 7, val, th["sel_fg"] if on else th["accent"], "sm", align="right")
        feui.draw_softkeys(["", "", "", "", "back"], -1, th)
        feui.flush()


# ---- Lazy Factories for Calculus/Steps (feappc) and Stats/Prob (feappp) Screens ----

def StepsScreen(*a, **k):
    import feappc
    return feappc.StepsScreen(*a, **k)


def AppsChooserScreen(*a, **k):
    import feappc
    return feappc.AppsChooserScreen(*a, **k)


def AppsFormScreen(*a, **k):
    import feappc
    return feappc.AppsFormScreen(*a, **k)


def AnalyzeScreen(*a, **k):
    import feappc
    return feappc.AnalyzeScreen(*a, **k)


def evaluate_application(*a, **k):
    import feappc
    return feappc.evaluate_application(*a, **k)


def StatsScreen(*a, **k):
    import feappp
    return feappp.StatsScreen(*a, **k)


def ProbScreen(*a, **k):
    import feappp
    return feappp.ProbScreen(*a, **k)
