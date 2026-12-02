# fepop.py - Lightweight F1-F5/math PopoverMenu, popup menu widget & pack checks (lazy-loaded)
import gc
import sys

import feui

W = 320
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


def _draw_pack_missing(hdr, feature, th):
    feui.draw_chrome_header(hdr, "Pack Missing", th)
    feui.fill_rrect(16, 58, W - 32, 98, 7, th["card_bg"])
    feui.draw_rrect(16, 58, W - 32, 98, 7, th["border"])
    feui.draw_text(28, 70, "Pack not installed", th["error"], "md", bold=True)
    y = 92
    for ln in feui.wrap_text(feature + " requires the Stats, Prob & Analyze pack (FEPKST).", W - 56, "sm"):
        feui.draw_text(28, y, ln, th["fg"], "sm")
        y += 13
    feui.draw_text(28, 136, "Install FEPKST via FlowEvo Installer", th["muted"], "sm")
    feui.draw_softkeys(["", "", "", "", "back"], -1, th)


def _draw_popup_menu(x, y, items, sel_idx, theme, title=None):
    th = feui.get_theme(theme)
    if not items:
        return (x, y, 0, 0)
    parsed = []
    for it in items:
        if isinstance(it, dict):
            parsed.append((str(it.get("label", "")), str(it.get("hint", ""))))
        elif isinstance(it, (tuple, list)):
            parsed.append((str(it[0]) if it else "", str(it[1]) if (len(it) > 1 and it[1] is not None) else ""))
        else:
            parsed.append((str(it), ""))
    row_h, hdr_h, px_p, py_p = 19, (18 if title else 0), 8, 5
    mrw = (feui.text_width(str(title), "sm", bold=True) + 20) if title else 100
    for lbl, hnt in parsed:
        rw = feui.text_width(lbl, "md") + (feui.text_width(hnt, "sm") + 14 if hnt else 0) + 24
        if rw > mrw:
            mrw = rw
    pw = min(W - 16, max(124, mrw))
    vis = min(len(parsed), max(1, (SK_Y - HDR_H - 8 - hdr_h - 2 * py_p) // row_h))
    ph = hdr_h + vis * row_h + 2 * py_p
    px = max(4, min(W - 4 - pw, int(x)))
    py = max(HDR_H + 2, min(SK_Y - 2 - ph, int(y)))
    sel = max(0, min(sel_idx, len(parsed) - 1))
    top_i = max(0, min(len(parsed) - vis, sel - vis + 1 if sel >= vis else 0))
    feui.fill_rrect(px + 2, py + 2, pw, ph, 6, th.get("shadow", th["border"]))
    feui.fill_rrect(px, py, pw, ph, 6, th["card_bg"])
    feui.draw_rrect(px, py, pw, ph, 6, th["border"])
    cy = py + py_p
    if title:
        feui.draw_text(px + px_p, cy + 2, str(title), th["muted"], "sm", bold=True, max_w=pw - 2 * px_p)
        cy += hdr_h - 3
        feui.fill_rect(px + 6, cy, pw - 12, 1, th["border"])
        cy += 3
    sb_p = 6 if len(parsed) > vis else 0
    for i in range(vis):
        idx = top_i + i
        lbl, hnt = parsed[idx]
        ry = cy + i * row_h
        on = (idx == sel)
        if on:
            feui.fill_rrect(px + 4, ry, pw - 8 - sb_p, row_h - 1, 4, th["sel_bg"])
        fg_c, hnt_c = (th["sel_fg"], th["accent_bg"]) if on else (th["fg"], th["muted"])
        nx = px + px_p + 2
        if idx < 10:
            feui.draw_text(nx, ry + 5, str((idx + 1) % 10), fg_c if on else th["accent"], "sm", bold=True)
            nx += 11
        aw = pw - (nx - px) - px_p - sb_p
        if hnt:
            hw = feui.text_width(hnt, "sm")
            feui.draw_text(px + pw - px_p - sb_p, ry + 5, hnt, hnt_c, "sm", align="right", max_w=aw // 2)
            aw -= min(hw + 8, aw // 2 + 4)
        feui.draw_text(nx, ry + 3, lbl, fg_c, "md", bold=on, max_w=max(20, aw))
    if len(parsed) > vis:
        feui.draw_scrollbar(px + pw - 5, cy, vis * row_h - 2, top_i, vis, len(parsed), th)
    return (px, py, pw, ph)


class PopoverMenu:
    """FlowCE F1-F5 menus & math template picker."""

    def __init__(self, app, menu_id):
        self.app = app
        self.menu_id = menu_id
        self.sel = 0
        self.scroll = 0
        self.kind = "list"
        self.cols = 1
        self.wide_last = False
        self.items = []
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
                    _, _, _, ph_box = feui.fit_layout_2d(pv, cw - 8, pref_sz, pv_h)
                    py_off = ty + 2 + max(0, (pv_h - ph_box) // 2)
                    feui.draw_spec2d_top(pv, tx + 4, py_off, cw - 8, fg, th, pref_sz, "center", pv_h)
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
