# feappp.py - FlowEvo Statistics & Probability Screens (lazy-loaded)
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
    for ln in feui.wrap_text(feature + " requires the Stats, Probability & Analyze pack (FEPKST).", W - 56, "sm"):
        feui.draw_text(28, y, ln, th["fg"], "sm")
        y += 13
    feui.draw_text(28, 136, "Install FEPKST via FlowEvo Installer", th["muted"], "sm")
    feui.draw_softkeys(["", "", "", "", "back"], -1, th)


class StatsScreen:
    FITS = (("lin", "Linear"), ("quad", "Quadratic"), ("exp", "Exponential"), ("pow", "Power"), ("ln", "Logarithmic"))

    def __init__(self, app):
        self.app = app
        self.view = "data"
        self.sr = self.sc = self.scroll = self.ov_col = self.fit_sel = self.ed_sel = 0
        self.editing = False
        self.buf = ""
        self.err = ""
        self.ov = self.fit = None

    def _commit(self):
        if not self.editing:
            return True
        txt, self.editing, self.buf = self.buf.strip(), False, ""
        if not txt:
            return True
        import feparse
        v = feparse.eval_num_ast(txt, {}, env=self.app.env, angle_mode=self.app.angle_mode)
        if v is None or math.isnan(v) or math.isinf(v):
            self.err = "Not a number"
            return False
        lst = self.app.stats_x if self.sc == 0 else self.app.stats_y
        while len(lst) < self.sr:
            lst.append(0.0)
        if self.sr == len(lst):
            lst.append(float(v))
        else:
            lst[self.sr] = float(v)
        self.app.save_session()
        return True

    def _open_ov(self, col):
        lst = self.app.stats_x if col == 0 else self.app.stats_y
        if not lst:
            self.err = "No data (press F5 -> demo)"
            return
        pk = _get_fepkst()
        r = pk.five_num_summary(lst) if pk else None
        if not r or not r.get("ok"):
            self.err = "Invalid data"
            return
        self.ov_col, self.ov, self.view = col, r, "onevar"

    def _open_fit(self, idx):
        n = min(len(self.app.stats_x), len(self.app.stats_y))
        if n < 2:
            self.err, self.view = "Need >=2 (x,y) pairs", "data"
            return
        pk = _get_fepkst()
        r = None if not pk else pk.fit_regression(self.app.stats_x[:n], self.app.stats_y[:n], kind=self.FITS[idx % 5][0])
        if not r or not r.get("ok"):
            self.err, self.view = (r.get("error") if r else "Fit failed"), "data"
            return
        self.fit, self.view = r, "fit"

    def step_key(self, key):
        self.err = ""
        if _get_fepkst() is None:
            return ("back", None) if key in ("clear", "esc", "quit", "enter", "f5") else None
        if self.view == "onevar":
            if key in ("clear", "esc", "quit", "enter", "f5"):
                self.view = "data"
            elif key in ("f1", "f2"):
                self._open_ov(0 if key == "f1" else 1)
            return None
        if self.view == "fit_menu":
            if key in ("clear", "esc", "f5"):
                self.view = "data"
            elif key == "up":
                self.fit_sel = (self.fit_sel - 1) % 5
            elif key == "down":
                self.fit_sel = (self.fit_sel + 1) % 5
            elif key in ("1", "2", "3", "4", "5"):
                self._open_fit(int(key) - 1)
            elif key == "enter":
                self._open_fit(self.fit_sel)
            return None
        if self.view == "fit":
            if key in ("clear", "esc", "quit", "f5"):
                self.view = "data"
            elif key == "f1":
                n = min(len(self.app.stats_x), len(self.app.stats_y))
                return ("graph_fit", (self.app.stats_x[:n], self.app.stats_y[:n], self.fit.get("expr_str", "")))
            elif key == "f3":
                self.view = "fit_menu"
            return None
        if self.view == "edit_menu":
            if key in ("clear", "esc", "f5"):
                self.view = "data"
            elif key == "up":
                self.ed_sel = (self.ed_sel - 1) % 4
            elif key == "down":
                self.ed_sel = (self.ed_sel + 1) % 4
            elif key in ("1", "2", "3", "4"):
                self.ed_sel = int(key) - 1
                key = "enter"
            if key == "enter":
                if self.ed_sel == 0:
                    self.app.stats_x = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]
                    self.app.stats_y = [52.0, 58.0, 61.0, 65.0, 69.0, 74.0, 79.0, 85.0]
                elif self.ed_sel == 1:
                    self.app.stats_x = []
                elif self.ed_sel == 2:
                    self.app.stats_y = []
                else:
                    self.app.stats_x, self.app.stats_y = [], []
                self.sr = 0
                self.app.save_session()
                self.view = "data"
            return None

        if key in ("esc", "quit"):
            return ("back", None)
        if key == "clear":
            if self.editing:
                self.editing, self.buf = False, ""
                return None
            return ("back", None)
        if key in ("f1", "f2"):
            self._commit()
            self._open_ov(0 if key == "f1" else 1)
            return None
        if key == "f3":
            self._commit()
            self.view = "fit_menu"
            return None
        if key == "f4":
            self._commit()
            n = min(len(self.app.stats_x), len(self.app.stats_y))
            if n < 1:
                self.err = "Need >=1 (x,y) pair"
                return None
            return ("graph_fit", (self.app.stats_x[:n], self.app.stats_y[:n], None))
        if key == "f5":
            self._commit()
            self.ed_sel, self.view = 0, "edit_menu"
            return None
        nr = max(len(self.app.stats_x), len(self.app.stats_y))
        if key == "up" and self._commit() and self.sr > 0:
            self.sr -= 1
        elif key == "down" and self._commit() and self.sr < nr:
            self.sr += 1
        elif key == "left" and self._commit():
            self.sc = 0
        elif key == "right" and self._commit():
            self.sc = 1
        elif key == "enter":
            if self.editing:
                if self._commit():
                    self.sr = min(max(len(self.app.stats_x), len(self.app.stats_y)), self.sr + 1)
            else:
                lst = self.app.stats_x if self.sc == 0 else self.app.stats_y
                self.editing, self.buf = True, (_fmt_short(lst[self.sr], 6) if self.sr < len(lst) else "")
        elif key in ("del", "backspace"):
            if self.editing:
                self.buf = self.buf[:-1]
            else:
                lst = self.app.stats_x if self.sc == 0 else self.app.stats_y
                if self.sr < len(lst):
                    lst.pop(self.sr)
                    self.app.save_session()
        else:
            ch = _k2ch(key)
            if ch and ch in "0123456789.-+/":
                if not self.editing:
                    self.editing, self.buf = True, ""
                if len(self.buf) < 16:
                    self.buf += ch
        return None

    def render(self):
        th = self.app.theme
        feui.clear(th["bg"])
        if _get_fepkst() is None:
            _draw_pack_missing("STATISTICS", "Statistics", th)
            feui.flush()
            return
        if self.view == "onevar":
            self._draw_ov(th)
        elif self.view == "fit":
            self._draw_fit(th)
        else:
            self._draw_data(th)
            if self.view == "fit_menu":
                feui.draw_popup_menu(80, 96, [lbl for _, lbl in self.FITS], self.fit_sel, th, title="Fit Curve")
            elif self.view == "edit_menu":
                feui.draw_popup_menu(140, 114, ["Load example data", "Clear X (L1)", "Clear Y (L2)", "Clear All"], self.ed_sel, th, title="Edit Data")
        feui.flush()

    def _draw_data(self, th):
        feui.draw_chrome_header("STATISTICS  DATA", "FlowEvo", th)
        y0, hh, rh, vis = HDR_H + 1, 20, 18, 8
        feui.fill_rect(0, y0, W, hh, th["accent_bg"])
        feui.draw_text(8, y0 + 5, "#", th["muted"], "sm")
        feui.draw_text(44, y0 + 4, "x  L1", th["accent"], "md", bold=True)
        feui.draw_text(184, y0 + 4, "y  L2", th["accent"], "md", bold=True)
        nr = max(len(self.app.stats_x), len(self.app.stats_y))
        if self.sr < self.scroll:
            self.scroll = self.sr
        elif self.sr >= self.scroll + vis:
            self.scroll = self.sr - vis + 1
        for r in range(vis):
            i, ry = self.scroll + r, y0 + hh + r * rh
            if r & 1:
                feui.fill_rect(0, ry, W, rh, th["card_bg"])
            if i > nr:
                continue
            if i < nr:
                feui.draw_text(8, ry + 4, str(i + 1), th["muted"], "sm")
            for k in (0, 1):
                lst, cx0 = (self.app.stats_x, 36) if k == 0 else (self.app.stats_y, 178)
                on = (i == self.sr and k == self.sc)
                if on:
                    feui.fill_rrect(cx0, ry + 1, 136, rh - 2, 4, th["accent_bg"] if self.editing else th["sel_bg"])
                    if self.editing:
                        feui.draw_rrect(cx0, ry + 1, 136, rh - 2, 4, th["accent"])
                if on and self.editing:
                    feui.draw_text(cx0 + 126, ry + 4, self.buf, th["fg"], "sm", align="right")
                    feui.fill_rect(cx0 + 128, ry + 3, 2, rh - 6, th["accent"])
                elif i < len(lst):
                    feui.draw_text(cx0 + 128, ry + 4, _fmt_short(lst[i], 6), th["sel_fg"] if on else th["fg"], "sm", align="right")
                elif i == nr:
                    feui.draw_text(cx0 + 128, ry + 4, "+", th["sel_fg"] if on else th["muted"], "sm", align="right")
        fy = y0 + hh + vis * rh + 4
        if self.err:
            feui.draw_text(8, fy, self.err, th["error"], "sm")
        else:
            feui.draw_text(8, fy, str(min(len(self.app.stats_x), len(self.app.stats_y))) + " pairs  type+enter  F5:demo", th["muted"], "sm")
        feui.draw_softkeys(["x stats", "y stats", "fit", "plot", "edit"], -1, th)

    def _draw_ov(self, th):
        o = self.ov
        feui.draw_chrome_header("STATS  " + ("y" if self.ov_col else "x"), "FlowEvo", th)
        feui.draw_text(12, HDR_H + 5, ("y L2" if self.ov_col else "x L1") + "  " + str(o["n"]) + " values", th["accent"], "md", bold=True)
        mn, q1, med, q3, mx = o["min"], o["Q1"], o["med"], o["Q3"], o["max"]
        lo, hi = (mn - 1.0, mx + 1.0) if mn == mx else (mn, mx)
        by = 68
        px = lambda v: 24 + int(round((v - lo) * (W - 48) / (hi - lo)))
        A, B, M, C, Z = px(mn), px(q1), px(med), px(q3), px(mx)
        feui.fill_rect(A, by - 1, max(1, B - A), 2, th["fg"])
        feui.fill_rect(C, by - 1, max(1, Z - C), 2, th["fg"])
        feui.fill_rect(A, by - 8, 2, 16, th["fg"])
        feui.fill_rect(Z - 1, by - 8, 2, 16, th["fg"])
        feui.fill_rrect(B, by - 14, max(4, C - B + 1), 28, 4, th["accent_bg"])
        feui.draw_rrect(B, by - 14, max(4, C - B + 1), 28, 4, th["accent"])
        feui.fill_rect(M - 1, by - 14, 3, 28, th["accent"])
        last_r = -50
        for px_i, val, is_m in ((A, mn, False), (B, q1, False), (M, med, True), (C, q3, False), (Z, mx, False)):
            s = _fmt_short(val, 4)
            tw = feui.text_width(s, "sm")
            tx = max(4, min(W - tw - 4, px_i - tw // 2))
            if tx >= last_r + 5:
                feui.draw_text(tx, by + 20, s, th["accent"] if is_m else th["muted"], "sm", bold=is_m)
                last_r = tx + tw
        L = (("n", str(o["n"])), ("mean", _fmt_short(o["mean"], 5)), ("sum", _fmt_short(o["sum"], 5)), ("sample SD", _fmt_short(o["sx"], 5)), ("pop SD", _fmt_short(o["sigma_x"], 5)))
        R = (("min", _fmt_short(mn, 5)), ("Q1", _fmt_short(q1, 5)), ("median", _fmt_short(med, 5)), ("Q3", _fmt_short(q3, 5)), ("max", _fmt_short(mx, 5)))
        for i in range(5):
            ry = 122 + i * 17
            feui.draw_text(14, ry, L[i][0], th["muted"], "sm")
            feui.draw_text(146, ry, L[i][1], th["fg"], "sm", align="right")
            feui.draw_text(172, ry, R[i][0], th["muted"], "sm")
            feui.draw_text(306, ry, R[i][1], th["fg"], "sm", align="right")
        feui.draw_softkeys(["x", "y", "", "", "back"], self.ov_col, th)

    def _draw_fit(self, th):
        r = self.fit
        feui.draw_chrome_header("FIT  " + str(r.get("name", "")).upper(), "FlowEvo", th)
        feui.draw_text(12, HDR_H + 5, r.get("name", "") + "  y = " + r.get("form", ""), th["accent"], "md", bold=True)
        _draw_spec2d_top(_safe_spec2d(r.get("eq", "")), 12, HDR_H + 26, W - 24, th["fg"], th, "md", "center", 42)
        ys_y = 112
        if r.get("r") is not None:
            feui.draw_text(14, ys_y, "r = " + _fmt_short(r["r"], 5), th["fg"], "md")
            ys_y += 20
        if r.get("r2") is not None:
            feui.draw_text(14, ys_y, "r\u00b2 = " + _fmt_short(r["r2"], 5), th["accent"], "md", bold=True)
            ys_y += 20
        feui.draw_text(14, ys_y, str(r.get("n", 0)) + " points", th["muted"], "sm")
        bx, by, bw, bh = 152, 102, 156, 106
        feui.fill_rrect(bx, by, bw, bh, 6, th["card_bg"])
        feui.draw_rrect(bx, by, bw, bh, 6, th["border"])
        n = min(len(self.app.stats_x), len(self.app.stats_y))
        xs, ys = self.app.stats_x[:n], self.app.stats_y[:n]
        if xs and ys:
            x0, x1 = min(xs), max(xs)
            y0, y1 = min(ys), max(ys)
            dx, dy = max(1e-3, (x1 - x0) * 0.15), max(1e-3, (y1 - y0) * 0.18)
            x0, x1, y0, y1 = x0 - dx, x1 + dx, y0 - dy, y1 + dy
            mpx = lambda v: bx + 6 + int(round((v - x0) * (bw - 12) / (x1 - x0)))
            mpy = lambda v: max(by + 3, min(by + bh - 3, by + bh - 6 - int(round((v - y0) * (bh - 12) / (y1 - y0)))))
            fn = r.get("fn")
            if fn:
                prev = None
                for k in range(48):
                    xv = x0 + (x1 - x0) * k / 47.0
                    try:
                        yv = fn(xv)
                    except Exception:
                        yv = None
                    if yv is not None and not math.isnan(yv) and not math.isinf(yv):
                        pt = (mpx(xv), mpy(yv))
                        if prev:
                            feui.draw_line(prev[0], prev[1], pt[0], pt[1], th["accent"])
                        prev = pt
                    else:
                        prev = None
            for i in range(n):
                feui.draw_circle(mpx(xs[i]), mpy(ys[i]), 2, th["fg"], fill=True)
        feui.draw_softkeys(["graph", "", "model", "", "back"], -1, th)


class ProbScreen:
    DISTS = (("normal", "Normal"), ("t", "Student-t"), ("chi2", "Chi-square"), ("binomial", "Binomial"), ("poisson", "Poisson"))
    TESTS = (("ttest", "1-Sample t-Test"), ("tint", "1-Sample t-Int"), ("gof", "Chi-Sq GOF"))

    def __init__(self, app):
        self.app = app
        self.di = self.mi = self.fsel = self.psel = 0
        self.tid = self.pop = self.res = None
        self.editing, self.buf = False, ""
        self.P = {
            "normal": {"mu": 0.0, "sigma": 1.0, "a": -1.0, "b": 1.0, "p": 0.95},
            "t": {"df": 10.0, "a": -2.0, "b": 2.0, "p": 0.95},
            "chi2": {"df": 5.0, "a": 1.0, "b": 9.0, "p": 0.95},
            "binomial": {"n": 10.0, "p": 0.5, "a": 3.0, "b": 7.0},
            "poisson": {"lam": 4.0, "a": 2.0, "b": 6.0},
            "ttest": {"mu0": 5.0, "xbar": 6.0, "s": 1.5, "n": 16.0},
            "tint": {"xbar": 6.0, "s": 1.5, "n": 16.0, "conf": 0.95},
            "gof": {"obs": [18.0, 22.0, 20.0], "exp": [20.0, 20.0, 20.0]},
        }
        if _get_fepkst() is not None:
            self._calc()

    def _fields(self):
        if self.tid == "ttest":
            return (("mu0", "\u03bc0"), ("xbar", "xbar"), ("s", "s"), ("n", "n"))
        if self.tid == "tint":
            return (("xbar", "xbar"), ("s", "s"), ("n", "n"), ("conf", "C"))
        if self.tid == "gof":
            return ()
        d = self.DISTS[self.di][0]
        base = {"normal": [("mu", "\u03bc"), ("sigma", "\u03c3")], "t": [("df", "df")], "chi2": [("df", "df")], "binomial": [("n", "n"), ("p", "p")], "poisson": [("lam", "\u03bb")]}[d]
        if self.mi == 3 and d in ("normal", "t", "chi2"):
            return tuple(base + [("p", "area")])
        if self.mi == 0:
            return tuple(base + [("a", "lo"), ("b", "hi")])
        return tuple(base + ([("b", "x")] if self.mi == 1 else [("a", "x")]))

    def _calc(self):
        try:
            if self.tid in ("ttest", "tint"):
                self.res = _get_fepkst().dist_calc("t", self.tid, dict(self.P[self.tid]))
            elif self.tid == "gof":
                self.res = _get_fepkst().dist_calc("chi2", "gof", dict(self.P["gof"]))
            else:
                d = self.DISTS[self.di][0]
                p = dict(self.P[d])
                if self.mi == 3 and d in ("normal", "t", "chi2"):
                    self.res = _get_fepkst().dist_calc(d, "inv", p)
                else:
                    if self.mi == 1:
                        p["a"] = -1e9 if d in ("normal", "t") else 0.0
                    elif self.mi == 2:
                        p["b"] = 1e9
                    self.res = _get_fepkst().dist_calc(d, "cdf", p)
        except Exception as e:
            self.res = {"ok": False, "error": str(e)}

    def _commit(self):
        if not self.editing:
            return
        self.editing = False
        fs = self._fields()
        if 0 <= self.fsel < len(fs):
            import feparse
            v = feparse.eval_num_ast(self.buf, {}, env=self.app.env, angle_mode=self.app.angle_mode)
            if v is not None and not math.isnan(v) and not math.isinf(v):
                self.P[self.tid or self.DISTS[self.di][0]][fs[self.fsel][0]] = float(v)
        self.buf = ""
        self._calc()

    def step_key(self, key):
        if _get_fepkst() is None:
            return ("back", None) if key in ("clear", "esc", "quit", "enter", "f5") else None
        if self.pop:
            items = self.DISTS if self.pop == "dist" else self.TESTS
            if key in ("clear", "esc", "f5"):
                self.pop = None
            elif key == "up":
                self.psel = (self.psel - 1) % len(items)
            elif key == "down":
                self.psel = (self.psel + 1) % len(items)
            elif key in ("1", "2", "3", "4", "5") and int(key) <= len(items):
                self.psel, key = int(key) - 1, "enter"
            if key == "enter":
                if self.pop == "dist":
                    self.tid, self.di = None, self.psel
                    if self.DISTS[self.di][0] in ("binomial", "poisson") and self.mi == 3:
                        self.mi = 0
                else:
                    self.tid = self.TESTS[self.psel][0]
                self.fsel, self.pop = 0, None
                self._calc()
            return None
        if key in ("esc", "quit", "f5"):
            return ("back", None)
        if key == "clear":
            if self.editing:
                self.editing, self.buf = False, ""
                return None
            return ("back", None)
        if key == "f1":
            self._commit()
            self.pop, self.psel = "dist", self.di
        elif key == "f2" and not self.tid:
            self._commit()
            self.mi, self.fsel = (self.mi + 1) % 3, 0
            self._calc()
        elif key == "f3" and not self.tid and self.DISTS[self.di][0] in ("normal", "t", "chi2"):
            self._commit()
            self.mi, self.fsel = (0 if self.mi == 3 else 3), 0
            self._calc()
        elif key == "f4":
            self._commit()
            self.pop, self.psel = "tests", 0
        else:
            fs = self._fields()
            if key in ("left", "up") and fs:
                self._commit()
                self.fsel = (self.fsel - 1) % len(fs)
            elif key in ("right", "down") and fs:
                self._commit()
                self.fsel = (self.fsel + 1) % len(fs)
            elif key == "enter":
                if self.editing:
                    self._commit()
                elif fs:
                    bkt = self.tid or self.DISTS[self.di][0]
                    self.editing, self.buf = True, _fmt_short(self.P[bkt][fs[self.fsel][0]], 5)
            elif key in ("del", "backspace") and self.editing:
                self.buf = self.buf[:-1]
            else:
                ch = _k2ch(key)
                if ch and ch in "0123456789.-" and fs:
                    if not self.editing:
                        self.editing, self.buf = True, ""
                    if len(self.buf) < 12:
                        self.buf += ch
        return None

    def render(self):
        th = self.app.theme
        feui.clear(th["bg"])
        if _get_fepkst() is None:
            _draw_pack_missing("PROBABILITY", "Probability", th)
            feui.flush()
            return
        feui.draw_chrome_header("PROBABILITY", "FlowEvo", th)
        fs = self._fields()
        bkt = self.tid or self.DISTS[self.di][0]
        title = dict(self.TESTS).get(self.tid) if self.tid else self.DISTS[self.di][1]
        x = 10
        feui.draw_text(x, HDR_H + 6, title, th["accent"], "md", bold=True)
        x += feui.text_width(title, "md", bold=True) + 8
        sp = len(fs) if self.tid else (2 if bkt in ("normal", "binomial") else 1)
        for i in range(min(sp, len(fs))):
            x = self._chip(i, fs[i], bkt, x, HDR_H + 3, th)
        self._plot(th)
        x = 10
        for i in range(sp, len(fs)):
            x = self._chip(i, fs[i], bkt, x, 156, th)
        if self.res and self.res.get("ok"):
            rs = self.res.get("result_str", "")
            if self.tid:
                disp = rs
            elif self.mi == 3:
                disp = "x = " + rs
            elif self.mi == 0:
                disp = "P(" + _fmt_short(self.P[bkt]["a"], 3) + "\u2264X\u2264" + _fmt_short(self.P[bkt]["b"], 3) + ")=" + rs
            elif self.mi == 1:
                disp = "P(X\u2264" + _fmt_short(self.P[bkt]["b"], 3) + ")=" + rs
            else:
                disp = "P(X\u2265" + _fmt_short(self.P[bkt]["a"], 3) + ")=" + rs
            feui.draw_text(W // 2, 184, disp, th["fg"], "md", bold=True, align="center", max_w=W - 16)
            det = self.res.get("details") or []
            if self.tid and det:
                feui.draw_text(W // 2, 202, "  ".join(k + "=" + v for k, v in det[:3]), th["muted"], "sm", align="center", max_w=W - 16)
        elif self.res:
            feui.draw_text(12, 186, str(self.res.get("error", "Error")), th["error"], "sm", max_w=W - 24)
        f2 = "" if self.tid else ("a\u2264X\u2264b", "X\u2264x", "X\u2265x", "inv")[self.mi]
        f3 = "" if (self.tid or bkt in ("binomial", "poisson")) else ("area" if self.mi == 3 else "inverse")
        feui.draw_softkeys(["dist", f2, f3, "tests", "back"], -1, th)
        if self.pop == "dist":
            feui.draw_popup_menu(8, 100, [n for _, n in self.DISTS], self.psel, th, title="Distribution")
        elif self.pop == "tests":
            feui.draw_popup_menu(140, 120, [n for _, n in self.TESTS], self.psel, th, title="Tests & Int.")
        feui.flush()

    def _chip(self, i, fd, bkt, x, y, th):
        k, lbl = fd
        on = (i == self.fsel)
        feui.draw_text(x, y + 4, lbl, th["muted"], "sm")
        x += feui.text_width(lbl, "sm") + 3
        vs = self.buf if (on and self.editing) else _fmt_short(self.P[bkt][k], 4)
        bw = max(26, feui.text_width(vs, "sm") + 10)
        feui.fill_rrect(x, y, bw, 17, 4, th["accent_bg"] if on else th.get("tile_bg", th["card_bg"]))
        if on:
            feui.draw_rrect(x, y, bw, 17, 4, th["accent"])
        feui.draw_text(x + bw // 2, y + 4, vs, th["accent"] if on else th["fg"], "sm", bold=on, align="center")
        return x + bw + 7

    def _plot(self, th):
        pl, pr, pt, pb = 16, W - 16, 46, 134
        cv = (self.res.get("curve") or []) if (self.res and self.res.get("ok")) else []
        if not cv:
            feui.draw_line(pl, pb, pr, pb, th["fg"])
            return
        xlo, xhi = self.res.get("x_range") or (cv[0][0], cv[-1][0])
        if xhi <= xlo:
            xhi = xlo + 1.0
        ym = max(p[1] for p in cv) or 1.0
        px = lambda v: pl + int(round((v - xlo) * (pr - pl) / (xhi - xlo)))
        py = lambda v: pb - int(round((v / ym) * (pb - pt)))
        if self.res.get("discrete"):
            bw = max(3, (pr - pl) // max(1, len(cv) + 1) - 2)
            for xv, yv, sh in cv:
                h = max(1, pb - py(yv))
                feui.fill_rect(px(xv) - bw // 2, pb - h, bw, h, th["accent"] if sh else th["border"])
        else:
            for i in range(len(cv) - 1):
                p1x, p1y, sh1 = px(cv[i][0]), py(cv[i][1]), cv[i][2]
                p2x, p2y, sh2 = px(cv[i + 1][0]), py(cv[i + 1][1]), cv[i + 1][2]
                if sh1 or sh2:
                    my = (p1y + p2y) // 2
                    if pb > my:
                        feui.fill_rect(p1x, my, max(1, p2x - p1x), pb - my, th["accent_bg"])
            for i in range(len(cv) - 1):
                p1x, p1y, p2x, p2y = px(cv[i][0]), py(cv[i][1]), px(cv[i + 1][0]), py(cv[i + 1][1])
                feui.draw_line(p1x, p1y, p2x, p2y, th["accent"])
                feui.draw_line(p1x, max(pt, p1y - 1), p2x, max(pt, p2y - 1), th["accent"])
        feui.draw_line(pl - 4, pb, pr + 4, pb, th["fg"])
        for v in (xlo, 0.5 * (xlo + xhi), xhi):
            feui.draw_text(px(v), pb + 4, _fmt_short(v, 3), th["muted"], "sm", align="center")

