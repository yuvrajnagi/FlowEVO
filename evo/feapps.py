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


def _get_fepkst():
    if "fepkst" in sys.modules:
        return sys.modules["fepkst"]
    try:
        import fepkst
        return fepkst
    except Exception:
        return None


def _box_dims(b):
    if isinstance(b, dict):
        return b.get("w", 0), b.get("h", 14), b.get("ascent", 10), b.get("descent", 4)
    return getattr(b, "w", 0), getattr(b, "h", 14), getattr(b, "ascent", 10), getattr(b, "descent", 4)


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


def _fit_layout_2d(spec, max_w, pref="md", max_h=80):
    return feui.fit_layout_2d(spec, max_w, pref, max_h)


def _draw_spec2d_top(spec, x, y, max_w, fg, th, pref_size="md", align="left", max_h=80):
    return feui.draw_spec2d_top(spec, x, y, max_w, fg, th, pref_size, align, max_h)


def _wrap_text(txt, max_w, sz="sm"):
    return feui.wrap_text(txt, max_w, sz)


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


def _k2ch(k):
    if len(k) == 1 and 32 <= ord(k) < 127:
        return k
    return {"neg": "-", "var_x": "x", "lparen": "(", "rparen": ")", "comma": ","}.get(k, "")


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


_CATALOG_DATA = "integrate|integrate(f,x,[a,b])|calculus|Antiderivative or definite integral|integrate(x*sin(x),x)\ndiff|diff(f,x,[n])|calculus|Derivative of f with respect to x|diff(sin(x^2),x)\nlimit|limit(f,x,a,[dir])|calculus|Limit of f as x approaches a|limit(sin(x)/x,x,0)\nsum|sum(f,n,a,b)|calculus|Finite or infinite summation|sum(1/n^2,n,1,oo)\ntaylor|taylor(f,x,a,n)|calculus|Taylor polynomial around x=a|taylor(sin(x),x,0,5)\nseries|series(f,x,a,n)|calculus|Power series with O(x^n)|series(e^x,x,0,4)\nriemann|riemann(f,x,a,b,n)|calculus|Riemann sum approximation|riemann(x^2,x,0,1,4)\nimplicitdiff|implicitdiff(eq,x,y)|calculus|Implicit derivative dy/dx|implicitdiff(x^2+y^2=1,x,y)\nanalyze|analyze(f)|calculus|Domain, intercepts, asymptotes, extrema|analyze((x^2-1)/(x-2))\narea|area(f,g,a,b)|calculus|Area between y=f and y=g|area(x+2,x^2)\nvolume|volume(f,g,a,b)|calculus|Volume of revolution|volume(x,x^2,0,1)\narclength|arclength(f,a,b)|calculus|Arc length of y=f on [a,b]|arclength(x^(3/2),0,4)\nsurfacearea|surfacearea(f,a,b)|calculus|Surface area of revolution|surfacearea(sqrt(x),0,1)\naverage|average(f,a,b)|calculus|Average value of f on [a,b]|average(x^2,0,3)\ndesolve|desolve(y'=f,x,y)|calculus|Solve differential equation|desolve(y''+4*y=0,x,y)\nconverges|converges(a_n,n)|calculus|Series convergence test|converges(1/n^2,n)\nioc|ioc(a_n,n,x)|calculus|Interval & radius of convergence|ioc(x^n/n,n,x)\nfactor|factor(expr)|algebra|Factor polynomial completely|factor(x^3-x)\nexpand|expand(expr)|algebra|Expand products and powers|expand((x+1)^3)\nsimplify|simplify(expr)|algebra|Simplify expression|simplify((x^2-1)/(x-1))\nsolve|solve(eq,x)|algebra|Solve equation, system, or ineq|solve(x^2-5*x+6=0,x)\ncsolve|csolve(eq,x)|algebra|Solve over complex numbers C|csolve(x^2+9=0,x)\npartfrac|partfrac(expr,x)|algebra|Partial fraction decomposition|partfrac(1/(x^2-1),x)\nquo|quo(p,q,x)|algebra|Polynomial division quotient|quo(x^3-1,x-1,x)\nrem|rem(p,q,x)|algebra|Polynomial division remainder|rem(x^3+2,x-1,x)\nsubst|subst(expr,x=a)|algebra|Substitute value for variable|subst(x^2+1,x=3)\nabs|abs(x)|algebra|Absolute value or vector norm|abs(-5)\nsqrt|sqrt(x)|algebra|Square root|sqrt(12)\nsurd|surd(x,n)|algebra|Real nth root of x|surd(27,3)\nln|ln(x)|algebra|Natural logarithm base e|ln(e^3)\nlog|log(x,[b])|algebra|Logarithm base 10 or base b|log(8,4)\nlogb|logb(x,b)|algebra|Logarithm with custom base b|logb(8,2)\nexp|exp(x)|algebra|Exponential e^x|exp(0)\nsin|sin(x)|trig|Sine of x|sin(pi/6)\ncos|cos(x)|trig|Cosine of x|cos(pi/3)\ntan|tan(x)|trig|Tangent of x|tan(pi/4)\narcsin|arcsin(x)|trig|Inverse sine|arcsin(1/2)\narccos|arccos(x)|trig|Inverse cosine|arccos(0.5)\narctan|arctan(x)|trig|Inverse tangent|arctan(1)\ncsc|csc(x)|trig|Cosecant 1/sin(x)|csc(pi/6)\nsec|sec(x)|trig|Secant 1/cos(x)|sec(pi/3)\ncot|cot(x)|trig|Cotangent 1/tan(x)|cot(pi/4)\nsinh|sinh(x)|trig|Hyperbolic sine|sinh(0)\ncosh|cosh(x)|trig|Hyperbolic cosine|cosh(0)\ntanh|tanh(x)|trig|Hyperbolic tangent|tanh(0)\ndot|dot(u,v)|numbers|Vector dot product|dot([1,2,3],[4,5,6])\ncross|cross(u,v)|numbers|3D vector cross product|cross([1,0,0],[0,1,0])\nproj|proj(u,v)|numbers|Projection of u onto v|proj([3,4],[1,0])\ngrad|grad(f,[x,y])|calculus|Gradient vector of f|grad(x^2*y,[x,y])\ngcd|gcd(a,b)|numbers|Greatest common divisor|gcd(24,36)\nlcm|lcm(a,b)|numbers|Least common multiple|lcm(12,18)\ndet|det(A)|numbers|Matrix determinant|det([[1,2],[3,4]])\nre|re(z)|numbers|Real part of complex number|re(3+4*i)\nim|im(z)|numbers|Imaginary part of complex number|im(3+4*i)\nconj|conj(z)|numbers|Complex conjugate|conj(2+3*i)\nmean|mean(L)|numbers|Arithmetic mean of list|mean([2,4,6,8])\nmedian|median(L)|numbers|Median of list|median([1,3,7,9])\nstddev|stddev(L)|numbers|Sample standard deviation|stddev([2,4,5,7])\ngraph|graph(f)|calculus|Interactive 320x240 graph|graph(x^3-3*x)\nplotpolar|plotpolar(r,theta)|calculus|Polar curve r(theta)|plotpolar(2*cos(2*theta),theta)\nplotparam|plotparam([x,y],t)|calculus|Parametric curve|plotparam([3*cos(t),2*sin(t)],t)\nplotfield|plotfield(f,x,y)|calculus|ODE slope field y'=f(x,y)|plotfield(x-y,x,y)\n"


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


class PopoverMenu:
    """FlowCE F1-F5 menus & math template picker."""

    def __init__(self, app, menu_id):
        self.app = app
        self.menu_id = menu_id
        self.sel = 0
        self.scroll = 0
        self.kind = "list"  # list, grid, cards
        self.cols = 1
        self.wide_last = False
        self.items = []  # tuples (label, hint_or_pv, action)
        self._build()

    def _build(self):
        m = self.menu_id
        bx = ("box", "", None, False)
        if m == "f1":
            self.items = [
                ("Factor", "factor(x)", ("wrap", "factor")),
                ("Expand", "expand(x)", ("wrap", "expand")),
                ("Solve", "solve(eq,x)", ("wrap_x", "solve")),
                ("Complex Solve", "csolve(eq,x)", ("wrap_x", "csolve")),
                ("System 2x2", "2 eqs [x,y]", ("insert", "solve([,],[x,y])")),
                ("Inequality", "solve(ineq,x)", ("wrap_x", "solve")),
                ("Partial Frac", "partfrac(f,x)", ("wrap_x", "partfrac")),
                ("Poly Div", "quo(p,q,x)", ("insert", "quo(,,x)")),
                ("Simplify", "simplify(x)", ("wrap", "simplify")),
            ]
        elif m == "f2":
            self.kind, self.cols, self.wide_last = "cards", 3, True
            r3 = [("Analyze f(x)", ("sym", "f(x)"), ("analyze_or_wrap", "analyze"))]
            if _has_pack("diffeq"):
                r3.append(("Diff. eq.", ("sym", "y'=f"), ("insert", "desolve(y'=,x,y)")))
            else:
                r3.append(("Implicit dy/dx", ("frac", ("sym", "dy"), ("sym", "dx")), ("insert", "implicitdiff(,x,y)")))
            if _has_pack("series"):
                r3.append(("Series test", ("sum", ("sym", "a_n"), ("sym", "n"), ("num", "1"), ("sym", "\u221e")), ("insert", "converges(,n)")))
            elif _has_pack("vectors"):
                r3.append(("Vectors", ("sym", "u\u00d7v"), ("insert", "cross([,,],[,,])")))
            else:
                r3.append(("Limit n\u2192\u221e", ("lim", bx, ("sym", "n"), ("sym", "\u221e"), None), ("insert", "limit(,n,oo)")))
            self.items = [
                ("Derivative", ("deriv", bx, ("sym", "x"), 1), ("tpl", "deriv")),
                ("Antideriv.", ("int", bx, ("sym", "x"), None, None), ("tpl", "int")),
                ("Def. int.", ("int", bx, ("sym", "x"), ("sym", "a"), ("sym", "b")), ("tpl", "defint")),
                ("Limit", ("lim", bx, ("sym", "x"), ("sym", "a"), None), ("tpl", "limit")),
                ("Sum", ("sum", bx, ("sym", "n"), ("num", "1"), ("sym", "\u221e")), ("tpl", "sum")),
                ("Taylor", ("sym", "taylor"), ("insert", "taylor(,x,0,5)")),
            ] + r3 + [
                ("0: Applications...", "area, volume, arc length, avg", ("screen", "apps_chooser")),
            ]
        elif m == "f3":
            self.kind, self.cols, self.wide_last = "grid", 3, True
            fns = ("sin", "cos", "tan", "arcsin", "arccos", "arctan", "csc", "sec", "cot", "sinh", "cosh", "tanh")
            self.items = [(f, None, ("wrap_or_fn", f)) for f in fns] + [
                ("0: Trig identities", "simplify trig expression", ("wrap", "simplify")),
            ]
        elif m == "f4":
            self.kind, self.cols = "grid", 4
            syms = (
                ("\u03c0", "pi"), ("e", "e"), ("i", "i"), ("\u221e", "oo"),
                ("\u221a", "tpl:sqrt"), ("\u03b8", "theta"), ("\u2264", "<="), ("\u2265", ">="),
                ("\u2260", "!="), ("\u2192", "->"), ("y\u2032", "y'"), ("y\u2033", "y''"),
                ("log_b", "tpl:logb"), ("|x|", "tpl:abs"), ("=", "="), ("^", "^"),
            )
            self.items = [(d, None, ("tpl", v[4:]) if v.startswith("tpl:") else ("sym", v)) for d, v in syms]
        elif m == "f5":
            self.items = [
                ("Graph", "line or ans", ("screen", "graph")),
                ("Themes", "9 palettes", ("screen", "themes")),
                ("Statistics", "data, fits", ("screen", "stats")),
                ("Probability", "dist, tests", ("screen", "prob")),
                ("Analyze", "f(x) study", ("screen", "analyze")),
                ("All commands", "search", ("screen", "catalog")),
                ("Packs", "pack status", ("screen", "packs")),
                ("Clear History", "", ("cmd", "clear_history")),
                ("Quit", "2nd mode", ("cmd", "quit")),
            ]
        elif m == "math":
            self.kind, self.cols, self.wide_last = "cards", 3, True
            self.items = [
                ("Fraction", ("frac", bx, bx), ("tpl", "frac")),
                ("Square root", ("sqrt", bx, None), ("tpl", "sqrt")),
                ("nth root", ("sqrt", bx, ("sym", "n")), ("tpl", "nthroot")),
                ("Integral", ("int", bx, ("sym", "x"), None, None), ("tpl", "int")),
                ("Def. int.", ("int", bx, ("sym", "x"), ("sym", "a"), ("sym", "b")), ("tpl", "defint")),
                ("Derivative", ("deriv", bx, ("sym", "x"), 1), ("tpl", "deriv")),
                ("Limit", ("lim", bx, ("sym", "x"), ("sym", "a"), None), ("tpl", "limit")),
                ("Sum", ("sum", bx, ("sym", "n"), ("num", "1"), ("sym", "\u221e")), ("tpl", "sum")),
                ("Abs |x|", ("abs", bx), ("tpl", "abs")),
                ("0: log_b(x)", "logarithm with any base", ("tpl", "logb")),
            ]

    def step_key(self, key):
        if key in ("clear", "esc", "quit"):
            return ("close", None)
        if key in ("f1", "f2", "f3", "f4", "f5", "math"):
            return ("close", None) if key == self.menu_id else ("switch_menu", key)
        n = len(self.items)
        if not n:
            return ("close", None)
        if key == "0" and self.wide_last:
            return ("pick", self.items[-1][2])
        if key in ("1", "2", "3", "4", "5", "6", "7", "8", "9"):
            i = int(key) - 1
            if i < n:
                return ("pick", self.items[i][2])
        if key == "enter":
            return ("pick", self.items[self.sel][2])
        if self.kind == "list":
            if key == "up":
                self.sel = (self.sel - 1) % n
            elif key == "down":
                self.sel = (self.sel + 1) % n
        else:
            gn = n - 1 if self.wide_last else n
            if key == "left" and not (self.wide_last and self.sel == n - 1):
                self.sel = (self.sel - 1) % gn
            elif key == "right" and not (self.wide_last and self.sel == n - 1):
                self.sel = (self.sel + 1) % gn
            elif key == "down":
                if self.wide_last and self.sel == n - 1:
                    self.sel = 0
                elif self.sel + self.cols < gn:
                    self.sel += self.cols
                else:
                    self.sel = (n - 1) if self.wide_last else (self.sel % self.cols)
            elif key == "up":
                if self.wide_last and self.sel == n - 1:
                    self.sel = max(0, gn - self.cols)
                elif self.sel >= self.cols:
                    self.sel -= self.cols
                else:
                    self.sel = (n - 1) if self.wide_last else min(gn - 1, ((gn - 1) // self.cols) * self.cols + (self.sel % self.cols))
        return None

    def render_over(self):
        th = self.app.theme
        tab_i = {"f1": 0, "f2": 1, "f3": 2, "f4": 3, "f5": 4, "math": 2}.get(self.menu_id, 0)
        if self.kind == "list":
            vis = min(9, len(self.items))
            if self.sel < self.scroll:
                self.scroll = self.sel
            elif self.sel >= self.scroll + vis:
                self.scroll = self.sel - vis + 1
            rh, pw = 19, 214
            ph = 24 + vis * rh + 6
            px = 4 if self.menu_id == "f1" else (W - pw - 4)
            py = SK_Y - ph - 2
            feui.fill_rrect(px + 2, py + 2, pw, ph, 6, th.get("shadow", th["border"]))
            feui.fill_rrect(px, py, pw, ph, 6, th["card_bg"])
            feui.draw_rrect(px, py, pw, ph, 6, th["border"])
            feui.draw_text(px + 8, py + 5, "Algebra" if self.menu_id == "f1" else "More", th["muted"], "sm", bold=True)
            feui.fill_rect(px + 6, py + 18, pw - 12, 1, th["border"])
            for i in range(vis):
                ri = self.scroll + i
                lbl, hnt, _ = self.items[ri]
                ry = py + 22 + i * rh
                on = (ri == self.sel)
                if on:
                    feui.fill_rrect(px + 5, ry, pw - 10, rh - 1, 4, th["sel_bg"])
                fg, hc = (th["sel_fg"], th["sel_fg"]) if on else (th["fg"], th["muted"])
                feui.draw_text(px + 10, ry + 5, str(ri + 1), fg if on else th["accent"], "sm", bold=True)
                feui.draw_text(px + 22, ry + 4, lbl, fg, "md", bold=on)
                if hnt:
                    feui.draw_text(px + pw - 9, ry + 5, hnt, hc, "sm", align="right")
            return
        n = len(self.items)
        gn = n - 1 if self.wide_last else n
        rows = (gn + self.cols - 1) // self.cols
        cw = 100 if self.cols == 3 else 74
        bh = 28 if self.wide_last else 0
        ch = 50 if self.kind == "cards" else 34
        if rows * ch + bh + 12 > SK_Y - HDR_H - 4:
            ch = (SK_Y - HDR_H - 16 - bh) // max(1, rows)
        pw, ph = self.cols * cw + 12, rows * ch + bh + 12
        px = (W - pw) // 2 if self.menu_id == "math" else max(3, min(W - pw - 3, tab_i * 64 + 32 - pw // 2))
        py = HDR_H + (SK_Y - HDR_H - ph) // 2 if self.menu_id == "math" else SK_Y - ph - 2
        feui.fill_rrect(px + 2, py + 2, pw, ph, 6, th.get("shadow", th["border"]))
        feui.fill_rrect(px, py, pw, ph, 6, th["card_bg"])
        feui.draw_rrect(px, py, pw, ph, 6, th["border"])
        for k in range(gn):
            lbl, pv, _ = self.items[k]
            tx, ty = px + 6 + (k % self.cols) * cw, py + 6 + (k // self.cols) * ch
            on = (k == self.sel)
            bg = th["sel_bg"] if on else th.get("tile_bg", th["bg"])
            fg = th["sel_fg"] if on else th["fg"]
            sub = th["sel_fg"] if on else th["muted"]
            feui.fill_rrect(tx + 2, ty + 2, cw - 4, ch - 4, 5, bg)
            if self.kind == "cards":
                if pv:
                    pv_h = ch - 15
                    feui.set_clip(tx + 3, ty + 2, cw - 6, pv_h)
                    pref_sz = "xs" if (isinstance(pv, tuple) and pv and pv[0] == "sum") else "sm"
                    _, _, _, ph_box = _fit_layout_2d(pv, cw - 8, pref_sz, pv_h)
                    py_off = ty + 2 + max(0, (pv_h - ph_box) // 2)
                    _draw_spec2d_top(pv, tx + 4, py_off, cw - 8, fg, th, pref_sz, "center", pv_h)
                    feui.clear_clip()
                feui.draw_text(tx + cw // 2, ty + ch - 12, lbl, sub, "sm", align="center")
            else:
                feui.draw_text(tx + cw // 2, ty + (ch - feui.line_height("md")) // 2, lbl, fg, "md", bold=on, align="center")
        if self.wide_last:
            lbl, hint, _ = self.items[-1]
            bx, by, bw = px + 8, py + 6 + rows * ch + 2, self.cols * cw - 4
            on = (self.sel == n - 1)
            bg = th["sel_bg"] if on else th["accent_bg"]
            fg = th["sel_fg"] if on else th["fg"]
            sub = th["sel_fg"] if on else th["muted"]
            feui.fill_rrect(bx, by, bw, bh - 4, 5, bg)
            feui.draw_text(bx + 8, by + 3, lbl, fg, "md", bold=True)
            if hint:
                feui.draw_text(bx + 8, by + 15, str(hint)[:44], sub, "sm")
            feui.draw_text(bx + bw - 12, by + 6, ">", sub, "md", bold=True)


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
                feui.draw_text(18, y + 19, "8 core .8xv modules" if mod == "Core" else (mod + ".8xv"), th["muted"], "sm")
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
