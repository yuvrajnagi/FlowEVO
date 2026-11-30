# feui.py - Strict FlowCE 320x240 graphics, themes, bitmap math font, 2D typesetter & chrome
# CircuitPython / TI-84 Evo stock TI-Python compatible (no forbidden stdlib imports).

import math
import sys

_backend = 'none'
_td = None
try:
    import ti_draw as _td
    _backend = 'ti_draw'
except ImportError:
    _td = None

try:
    import ti_system as _ts
except ImportError:
    _ts = None

SCREEN_W = 320
SCREEN_H = 240
HEADER_H = 16
SOFTKEY_Y = 222
SOFTKEY_H = 18


class _PlotlibBackend:
    """Adapter mapping ti_draw primitives onto built-in TI-84 Evo ti_plotlib."""

    def __init__(self, tp):
        self.tp = tp
        self._col = None
        self._init_window()

    def _init_window(self):
        tp = self.tp
        try:
            tp.window(0, SCREEN_W - 1, 0, SCREEN_H - 1)
        except Exception:
            pass
        try:
            tp.axes('off')
        except Exception:
            pass
        try:
            tp.pen('thin', 'solid')
        except Exception:
            pass

    def use_buffer(self):
        self._init_window()

    def set_color(self, r, g, b):
        c = (int(r), int(g), int(b))
        if c != self._col:
            self.tp.color(c[0], c[1], c[2])
            self._col = c

    def clear_bg(self, rgb):
        self._col = None
        try:
            self.tp.cls()
        except Exception:
            pass
        self._init_window()
        c = (int(rgb[0]), int(rgb[1]), int(rgb[2]))
        if c != (255, 255, 255):
            self.set_color(c[0], c[1], c[2])
            self.fill_rect(0, 0, SCREEN_W, SCREEN_H)

    def draw_line(self, x1, y1, x2, y2):
        self.tp.line(int(x1), 239 - int(y1), int(x2), 239 - int(y2), '')

    def fill_rect(self, x, y, w, h):
        x0 = int(x)
        y0 = int(y)
        w = int(w)
        h = int(h)
        if w <= 0 or h <= 0:
            return
        x1 = x0 + w - 1
        y1 = y0 + h - 1
        ln = self.tp.line
        if h == 1:
            ln(x0, 239 - y0, x1, 239 - y0, '')
        elif w == 1:
            ln(x0, 239 - y0, x0, 239 - y1, '')
        elif h <= w:
            for ry in range(y0, y0 + h):
                yp = 239 - ry
                ln(x0, yp, x1, yp, '')
        else:
            ya = 239 - y0
            yb = 239 - y1
            for cx in range(x0, x0 + w):
                ln(cx, ya, cx, yb, '')

    def draw_rect(self, x, y, w, h):
        x0 = int(x)
        y0 = int(y)
        w = int(w)
        h = int(h)
        if w <= 0 or h <= 0:
            return
        x1 = x0 + w - 1
        y1 = y0 + h - 1
        ya = 239 - y0
        yb = 239 - y1
        ln = self.tp.line
        ln(x0, ya, x1, ya, '')
        if h > 1:
            ln(x0, yb, x1, yb, '')
        if h > 2:
            ln(x0, ya - 1, x0, yb + 1, '')
            if w > 1:
                ln(x1, ya - 1, x1, yb + 1, '')

    def fill_circle(self, cx, cy, r):
        cx = int(cx)
        cy = int(cy)
        r = int(r)
        if r <= 0:
            self.draw_line(cx, cy, cx, cy)
            return
        rr = r * r
        ln = self.tp.line
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(0, rr - dy * dy)))
            yp = 239 - (cy + dy)
            ln(cx - dx, yp, cx + dx, yp, '')

    def draw_circle(self, cx, cy, r):
        cx = int(cx)
        cy = int(cy)
        r = int(r)
        if r <= 0:
            self.draw_line(cx, cy, cx, cy)
            return
        segs = 12 if r <= 5 else 24
        step = (2.0 * math.pi) / segs
        px = cx + r
        py = cy
        ln = self.tp.line
        for i in range(1, segs + 1):
            ang = i * step
            nx = int(cx + r * math.cos(ang) + 0.5)
            ny = int(cy + r * math.sin(ang) + 0.5)
            ln(px, 239 - py, nx, 239 - ny, '')
            px, py = nx, ny

    def draw_text(self, x, y, text):
        row = int(y) // 17 + 1
        if row < 1:
            row = 1
        elif row > 14:
            row = 14
        al = 'left' if x < 106 else ('center' if x < 214 else 'right')
        try:
            self.tp.text_at(row, str(text), al)
        except Exception:
            pass

    def paint_buffer(self):
        try:
            self.tp.show_plot()
        except Exception:
            pass


if _td is None:
    try:
        import ti_plotlib as _tp
        _td = _PlotlibBackend(_tp)
        _backend = 'ti_plotlib'
    except ImportError:
        _td = None
        _backend = 'none'

# ---------------------------------------------------------------------------
# Exact FlowCE 9 Color Themes (extracted from src/ui_gfx.c / src/ui_gfx.h)
# ---------------------------------------------------------------------------
THEME_NAMES = [
    'Paper', 'Night', 'Sand', 'Mint', 'Arctic',
    'Ember', 'Rose', 'Grape', 'Forest',
]

def _d64(s):
    o = bytearray()
    n = len(s)
    i = 0
    while i < n:
        a = ord(s[i]) - 40
        if a > 51: a -= 1
        b = ord(s[i + 1]) - 40
        if b > 51: b -= 1
        o.append((a << 2) | (b >> 4))
        if i + 2 < n:
            c = ord(s[i + 2]) - 40
            if c > 51: c -= 1
            o.append(((b & 15) << 4) | (c >> 2))
            if i + 3 < n:
                d = ord(s[i + 3]) - 40
                if d > 51: d -= 1
                o.append(((c & 3) << 6) | d)
        i += 4
    return bytes(o)

_THB = _d64('fhKc,98AC/>)_g+O1-[4aVSchhhhhhhhhhhh;MAJ1aY2]5CFY]9(D,JaaO@@1-[4fhKc1-[4C/>)_g+Od7+_/J8V1(X7-6SVeaB9OJ@V6N:MhYHP8(D3,9@D1)(=/1BHS=C0HH8.*GfXASB:hhgR<N:MhXX7-.:MhaB9OJ@V6J,Q58(((+3_aBa(1[-ACOCIZbC79X;P]SShhhheeECeeEA:B.g-N8??Wa?M-9fSCeZ^J8@5JfK_aBd79X9ACOCIZbCT^Qe(2[@LYW;G))05>.UJQfh/(a)XZF3Chhhhc7`]c7`]8MI7.@a^OE>f[+9*EL`+_?01/.3;YW;G(a)X>.UJQfh/VVd?-*@H1*=3BWdhheS<bKUMJOG+_,MNF:8Q4[5BG:U;E4S<bQd)GY4a<Tb;@dV1TUbh@?JJZZ=3BOG+_4K:b+UMJKfQL((((*^/4ZGhfg2gSbMZ=<7fH)^J9*PP2*I:6Z^55ZNeSAFaVXL[0);f9K/@HQSfW)>(QQI/4ZGfH)_dS1AZ=<5I9[D((((Zhf?A6;1ABNB+fTG0V=fbb5+:hhhhhg[Shg[SA_5h._R/d3Vc`?bcL?JUe1P+;Q>Jhf?AV=fbB_F,fTG0h4[62*0]1,4W;7hhhBFZ`_-5DCc9h=),EZHR5Lab>LH]<c>X`9`gC+,E5Gf==GfbYWgaC0KQhL4W;3c9hB>W`>-5D>-5D8(((+0=3YhehhcKW2aY=;f;^0eS<+a6-I0F7*LA5J:EURN>]<a3097g@`*eMhdfO_E_PGe=3Yf;^0gBTc<Y=;eS;;H((((Z')

def _unpack_theme(idx):
    o = idx * 67
    b = _THB
    c = [(b[o + i], b[o + i + 1], b[o + i + 2]) for i in range(0, 66, 3)]
    return {
        'bg': c[0], 'fg': c[1], 'muted': c[2], 'accent': c[4], 'accent_bg': c[5],
        'bar_bg': c[8], 'bar_fg': c[9], 'card_bg': c[7], 'border': c[3],
        'sel_bg': c[4], 'sel_fg': c[6], 'error': c[12], 'ok': c[10],
        'grid': c[3], 'curve1': c[4], 'curve2': c[12], 'curve3': c[10],
        'curve4': c[14], 'curve5': c[13], 'shadow': c[11], 'blue': c[15],
        'head_bg': c[16], 'head_fg': c[17], 'head_muted': c[18], 'bar_line': c[19],
        'tile_bg': c[20], 'dim_to': c[21], 'dim_pct': b[o + 66],
    }

class _ThemeMap:
    def __init__(self):
        self._k = None
        self._v = None
    def __contains__(self, k):
        return k in THEME_NAMES
    def __len__(self):
        return len(THEME_NAMES)
    def __iter__(self):
        return iter(THEME_NAMES)
    def keys(self):
        return THEME_NAMES
    def __getitem__(self, k):
        if k == self._k and self._v is not None:
            return self._v
        idx = THEME_NAMES.index(k)
        v = _unpack_theme(idx)
        self._k = k
        self._v = v
        return v
    def get(self, k, default=None):
        if k in THEME_NAMES:
            return self[k]
        return default

THEMES = _ThemeMap()

def get_theme(name_or_idx='Paper'):
    if isinstance(name_or_idx, dict):
        return name_or_idx
    if isinstance(name_or_idx, int):
        name_or_idx = THEME_NAMES[name_or_idx % len(THEME_NAMES)]
    return THEMES.get(name_or_idx, THEMES['Paper'])

def blend_rgb(c1, c2, t):
    if t <= 0.0:
        return c1
    if t >= 1.0:
        return c2
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )

# ---------------------------------------------------------------------------
# Low-level ti_draw Wrapper & Clipping State
# ---------------------------------------------------------------------------
_buf_ready = False
_last_rgb = None
_clip_x0 = 0
_clip_y0 = 0
_clip_x1 = SCREEN_W
_clip_y1 = SCREEN_H

def get_backend():
    _ensure_td()
    return _backend

def reset_backend():
    global _td, _backend, _buf_ready, _last_rgb
    _td = None
    _backend = 'none'
    _buf_ready = False
    _last_rgb = None

def _ensure_td():
    global _td, _backend, _buf_ready
    if _td is None:
        try:
            import ti_draw as td
            _td = td
            _backend = 'ti_draw'
        except ImportError:
            try:
                import ti_plotlib as tp
                _td = _PlotlibBackend(tp)
                _backend = 'ti_plotlib'
            except ImportError:
                _backend = 'none'
                return None
    if not _buf_ready and _td is not None:
        try:
            _td.use_buffer()
        except Exception:
            pass
        _buf_ready = True
    return _td

def _ensure_ts():
    global _ts
    if _ts is None:
        try:
            import ti_system as ts
            _ts = ts
        except ImportError:
            return None
    return _ts

def set_clip(x, y, w, h):
    global _clip_x0, _clip_y0, _clip_x1, _clip_y1
    x0 = int(x)
    y0 = int(y)
    x1 = x0 + int(w)
    y1 = y0 + int(h)
    _clip_x0 = 0 if x0 < 0 else (SCREEN_W if x0 > SCREEN_W else x0)
    _clip_y0 = 0 if y0 < 0 else (SCREEN_H if y0 > SCREEN_H else y0)
    _clip_x1 = 0 if x1 < 0 else (SCREEN_W if x1 > SCREEN_W else x1)
    _clip_y1 = 0 if y1 < 0 else (SCREEN_H if y1 > SCREEN_H else y1)

def clear_clip():
    global _clip_x0, _clip_y0, _clip_x1, _clip_y1
    _clip_x0 = 0
    _clip_y0 = 0
    _clip_x1 = SCREEN_W
    _clip_y1 = SCREEN_H

def _set_col(td, rgb):
    global _last_rgb
    if rgb != _last_rgb:
        td.set_color(int(rgb[0]), int(rgb[1]), int(rgb[2]))
        _last_rgb = rgb

def clear(rgb):
    global _last_rgb
    td = _ensure_td()
    clear_clip()
    if td is None:
        return
    _last_rgb = None
    if isinstance(td, _PlotlibBackend):
        td.clear_bg(rgb)
        return
    _set_col(td, rgb)
    td.fill_rect(0, 0, SCREEN_W, SCREEN_H)

def fill_rect(x, y, w, h, rgb):
    td = _ensure_td()
    if td is None:
        return
    x0 = int(x)
    y0 = int(y)
    x1 = x0 + int(w)
    y1 = y0 + int(h)
    if x0 < _clip_x0:
        x0 = _clip_x0
    if y0 < _clip_y0:
        y0 = _clip_y0
    if x1 > _clip_x1:
        x1 = _clip_x1
    if y1 > _clip_y1:
        y1 = _clip_y1
    if x1 <= x0 or y1 <= y0:
        return
    _set_col(td, rgb)
    td.fill_rect(x0, y0, x1 - x0, y1 - y0)

def draw_rect(x, y, w, h, rgb):
    x = int(x)
    y = int(y)
    w = int(w)
    h = int(h)
    if w <= 0 or h <= 0:
        return
    fill_rect(x, y, w, 1, rgb)
    if h > 1:
        fill_rect(x, y + h - 1, w, 1, rgb)
    if h > 2:
        fill_rect(x, y + 1, 1, h - 2, rgb)
        if w > 1:
            fill_rect(x + w - 1, y + 1, 1, h - 2, rgb)

def fill_rrect(x, y, w, h, r, rgb):
    x = int(x)
    y = int(y)
    w = int(w)
    h = int(h)
    r = int(r)
    if w <= 0 or h <= 0:
        return
    if r <= 0:
        fill_rect(x, y, w, h, rgb)
        return
    if r * 2 > w:
        r = w // 2
    if r * 2 > h:
        r = h // 2
    # Middle solid band
    if h > 2 * r:
        fill_rect(x, y + r, w, h - 2 * r, rgb)
    # Rounded top & bottom corner bands
    rr = r * r
    for j in range(r):
        dy = r - j - 0.5
        dx = int(math.sqrt(max(0.0, rr - dy * dy)) + 0.5)
        ins = r - dx
        if ins < 0:
            ins = 0
        rw = w - 2 * ins
        if rw > 0:
            fill_rect(x + ins, y + j, rw, 1, rgb)
            fill_rect(x + ins, y + h - 1 - j, rw, 1, rgb)

def draw_rrect(x, y, w, h, r, rgb):
    x = int(x)
    y = int(y)
    w = int(w)
    h = int(h)
    r = int(r)
    if w <= 0 or h <= 0:
        return
    if r <= 0:
        draw_rect(x, y, w, h, rgb)
        return
    if r * 2 > w:
        r = w // 2
    if r * 2 > h:
        r = h // 2
    # Straight edges
    if w > 2 * r:
        fill_rect(x + r, y, w - 2 * r, 1, rgb)
        fill_rect(x + r, y + h - 1, w - 2 * r, 1, rgb)
    if h > 2 * r:
        fill_rect(x, y + r, 1, h - 2 * r, rgb)
        fill_rect(x + w - 1, y + r, 1, h - 2 * r, rgb)
    # Continuous 1px corner arcs matching fill_rrect perimeter
    rr = r * r
    ins_list = []
    for j in range(r):
        dy = r - j - 0.5
        dx = int(math.sqrt(max(0.0, rr - dy * dy)) + 0.5)
        ins = r - dx
        if ins < 0:
            ins = 0
        ins_list.append(ins)
    for j in range(r):
        ins = ins_list[j]
        nxt = ins_list[j - 1] if j > 0 else r
        span = nxt - ins
        if span < 1:
            span = 1
        fill_rect(x + ins, y + j, span, 1, rgb)
        fill_rect(x + w - ins - span, y + j, span, 1, rgb)
        fill_rect(x + ins, y + h - 1 - j, span, 1, rgb)
        fill_rect(x + w - ins - span, y + h - 1 - j, span, 1, rgb)

def draw_line(x1, y1, x2, y2, rgb):
    td = _ensure_td()
    if td is None:
        return
    x1 = int(x1)
    y1 = int(y1)
    x2 = int(x2)
    y2 = int(y2)
    if x1 == x2:
        ya = y1 if y1 < y2 else y2
        yb = y2 if y1 < y2 else y1
        fill_rect(x1, ya, 1, yb - ya + 1, rgb)
        return
    if y1 == y2:
        xa = x1 if x1 < x2 else x2
        xb = x2 if x1 < x2 else x1
        fill_rect(xa, y1, xb - xa + 1, 1, rgb)
        return
    # Fast clip-checked line
    if (_clip_x0 == 0 and _clip_y0 == 0 and
            _clip_x1 == SCREEN_W and _clip_y1 == SCREEN_H):
        _set_col(td, rgb)
        td.draw_line(x1, y1, x2, y2)
        return
    # Cohen-Sutherland clip
    def _code(x, y):
        c = 0
        if x < _clip_x0:
            c |= 1
        elif x >= _clip_x1:
            c |= 2
        if y < _clip_y0:
            c |= 4
        elif y >= _clip_y1:
            c |= 8
        return c
    c1 = _code(x1, y1)
    c2 = _code(x2, y2)
    while True:
        if not (c1 | c2):
            _set_col(td, rgb)
            td.draw_line(int(x1), int(y1), int(x2), int(y2))
            return
        if c1 & c2:
            return
        co = c1 if c1 else c2
        if co & 8:
            x = x1 + (x2 - x1) * (_clip_y1 - 1 - y1) / (y2 - y1)
            y = _clip_y1 - 1
        elif co & 4:
            x = x1 + (x2 - x1) * (_clip_y0 - y1) / (y2 - y1)
            y = _clip_y0
        elif co & 2:
            y = y1 + (y2 - y1) * (_clip_x1 - 1 - x1) / (x2 - x1)
            x = _clip_x1 - 1
        else:
            y = y1 + (y2 - y1) * (_clip_x0 - x1) / (x2 - x1)
            x = _clip_x0
        if co == c1:
            x1, y1 = x, y
            c1 = _code(x1, y1)
        else:
            x2, y2 = x, y
            c2 = _code(x2, y2)

def draw_circle(x, y, r, rgb, fill=False):
    td = _ensure_td()
    if td is None:
        return
    cx = int(x)
    cy = int(y)
    r = int(r)
    if r <= 0:
        fill_rect(cx, cy, 1, 1, rgb)
        return
    if (cx - r >= _clip_x0 and cx + r < _clip_x1 and
            cy - r >= _clip_y0 and cy + r < _clip_y1):
        _set_col(td, rgb)
        if fill:
            td.fill_circle(cx, cy, r)
        else:
            td.draw_circle(cx, cy, r)
        return
    # Clipped midpoint circle fallback
    if fill:
        rr = r * r
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(0, rr - dy * dy)))
            fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, rgb)
    else:
        px = r
        py = 0
        err = 1 - r
        while px >= py:
            for ox, oy in ((px, py), (py, px), (-py, px), (-px, py),
                           (-px, -py), (-py, -px), (py, -px), (px, -py)):
                fill_rect(cx + ox, cy + oy, 1, 1, rgb)
            py += 1
            if err < 0:
                err += 2 * py + 1
            else:
                px -= 1
                err += 2 * (py - px + 1)

def flush():
    td = _ensure_td()
    if td is None:
        return
    try:
        td.paint_buffer()
    except Exception:
        pass

# ---------------------------------------------------------------------------
# Proportional Pixel Bitmap Fonts: Native 5x7 ('sm'/'xs', 2x='lg')
# and Native 6x9 ('md', 2x='xl') + Full Math & UI Symbol Coverage
# Each glyph: (width, dy_offset, row_tuple) with MSB at bit (width - 1).
# ---------------------------------------------------------------------------
_UCHAR = 'πθ∞√∫∑≤≥≠→−×÷·′″²³▲▼◀▶≈±°…μσλΔ∂∪'
_F5B = _d64('4((((((((((H(H0*(H0((L(2*H((((((<(PG*HPG*H)8)(e<+H<F)-(A.H8,*Y4(<(X:-(H=,H]H(H0((((((+,*)(8,)(8*488*(H0*(H98((P,/X82(-(()(8G)(8(0H(((((*(H-(((((+X(((*((((((((4+8(,)(H0,*(I8+I,;-9L9+L(,+(8,)(86<(a9(8@0,)f8+I,))H,9+M(*)HP:/X0*<)e8/H,),8b8+I(F,9,9+M(G(80,*(H0<(a9,8a9,8b8+I,9+X,9+J(((X4((X4(08(*(((*(H-(((0,*(8*(-((()e(/X((8((0)(0,*()8+I,))H8()-(6,9D=-I(6<(a9,9e9,9-8/I,9/I,9/M(6,9(8,),6<)a9,9,9,9b8/Y(8/I(8/^(G,)(F,)(8<(a9,)D9,8b8,9,9/Y,9,;(/(H0*(H0/8(D*(H0**H98,90<.)8:,<(0*(H0*(H7<),C-9<9,9-8,9L=,Y,9,=(6,9,9,9,6<)a9,9a8,))8+I,9,9<:+=(F,9,F-)09<(a9,(a),8b8/X8,)(8,)-(9,9,9,9,6<),9,9,9*H98,9,9-9<C,=(9,8P,*I,9<),9*H8,)(98/X,*)(H8/[,/)(8,)(8/8(H0)(8*(8,Y)X,)(8,))^(,*I,(((((<(((((((()eX)(0((((((,((((a)+XL78(H0+HL1*8b((((/*(H0)]()(8D1*8L/8((()HL7*(E((X86)(8,),0/*8L1)X,.8(H0+HL1*8LH(H(*(H0*([0*((0*(H0,8(H0*8P4*HLH(H0*(H0*(=((()P=-9<=8(((+HL1*8M((((.*8L1)L06*8L1+HH08HD1*8L/(8-((((3+(H0*,((((D0)H,68(8,+H8,)(5((((1*8L1)^(((),9,8P,<(((,9,=-8Q((((1)H@1*<01*8L1)X,.8(((+X0,*(eY(X0*)(0*(Z,*(H0*(H0*48@*(H,*(HA8(((2-8(((-((()e2*HP;<(a9,9e9,8bX(((_:<L_(.(+)(8P.(H(884,)(8,)(Y8/Y(0)(H8/^(*)(H,(H(G<(H,(H80()f8(Ie,*)e8(.(()(0h(H8(<(((()e((()8(),2)(P9(-(()((G((8(4(((((@.(((H(80*(((((,(-*HP(((((8(@1(H87(()(+H,.(8a((-(()(aG/X((<((G/Xa,(()((84/+XD+(<(0+(a7+HX0<((2-8(2-8)8)(8G)(8(/[(*)80(((((@(((((((2H):,9,9,9a8,-((((e:,I04<)(0*(X2,9-8)(82*I,9/^(6(8e9,9,6<),9,9,9,8a')
_F6B = _d64('4((((((((((((*(*(H0*(H0((H1(*HP2((((((((@((:,Ke:7Y0:(-(,+I<<+H<=+H9H(+0])(H8,Z4(@(X:,HXB1:0E(*(*(H0((((((((Y(H8,)(8,)(8*488*(H0*(H0*)-((((P,/X82(()8(((,))e,)(((0H((((((((4*)-((((((/X(((((H((((((((((4+<(,)(H0,*(H8,.(F0:4M2;,I09b()(X,)(8,)(86@)aI(80,*)(H7_(F08,)+H,)09bH(H@2,J0h(H0*@+eH0+a)(8,I/N(F0*(g0:,I09bH7X,*)(80*)(8@)aI0:,F0:,I/N(F0:,I/X,)09aH(((+(X(((X4(08(((X4(((4*)-(((H80,(H,(H)8((((/X(G((((<((8*(8*)(H8(.(F08,*)(8()(9H/J,O2:LN0*,F@(X:0:,h0:,I0>(g0:,I7J,I0;bH/J,H0*(H0*,F@+XJ0:,I0:,J7-(G,)(8/I(8,)f8/Y(8,)a8,)(8@)aI0*(O0:,I/N(I0:,I7Z,I0:,X)X0*(H0*(H0/<(e*(H0*(I0:+.(I0J8P4*HL0J-8,)(8,)(8,)(G@*,[3:]I0:,I0>(I4:LM0Z,I0:-H/J,I0:,I0:,F@+aI0:,g0*(H0.(F0:,I0:,M0I^H7J,I0;aL0J,I@)aI0*(F(8,I/M(G)(8,)(8,)(9H0:,I0:,I0:,F@*,I0:,I,I04+.(I0:,I0:]U4Z-H0:,:,HX:,J,I@*,I,I04+(X4+.(h(80,*)(H0+eY)X8,)(8,)(8/<)(8*(H,(H0)(;,/(8,)(8,)(8E8)(P9((((((((<(((((((((((/[(,(H(((((((()8((((+H,7,9,7<)(8,)a9,9,9/M(((((6,9(8,8b8(8,)+Y,9,9,7<(((((a9/Y(9+L(+)(86)(8,)(9:((e9,9,9+X,6<)(8,)a9,9,9,:(*(((*(H0*(H4Z(H(*(H0*(H0,<)(8,),:/)09,:(*(H0*(H0*(H-H((((6J<M1:<M<(((()a9,9,9,=(((((6,9,9,8b:()a9,9,9/I(8<H(7,9,9,8e)(<(((((3+(H0*(I8((((+Y(6(9,68(8,)(a,)(8,(^(((((9,9,9,8f8((((,9,9*HP,@((((*,I0:]U,M(((((9*H82,9-:(),9,9,9+X,6<(((()e*)(H8/],+)(8,*(8,)(4I(H0*(H0*(H0*88X*(H0)(H0*+.(((((A1H(((()H((((7Y0:,I0K@)aI0:,h0:,I/P(((()NNAMN(()X(X8,),HP.(H(<84,)(8,)(80..(h0)(0)(H80+f8((0,*)(0)((G<((8*(8*)(H(/^(((H8G))e0,()X(((,(Oe*)(((@((((((h(((((-(((),2)(P9(()8(((,()e()(((4((((((.)H(((*()(H0((((((()()8P2((((((((8(@1(H87(((((,(6(8@)+H(((()H(((4/Keh((((@(((7[eF+((((-(((84/+XD+(8)8()(@/)aD.)((@(((.:@(.:@((-(()(8G)(8(/X)()HL1)H((((((D((((((((()<=-0(,9,9,9,F,))H((((/Z8L1*8@@)(0*(X4,I0I0>(4+)0:,J,I0;f8+H,)+Y,9,9,6@*,I0:,I0:,:+(')

# Size specification table: (font_bytes, stride, scale, gap, ascent, descent, line_height)
_FONT_SPEC = {
    'xs': (_F5B, 8, 1, 1, 7, 2, 10),
    'sm': (_F5B, 8, 1, 1, 7, 2, 11),
    'md': (_F6B, 10, 1, 1, 9, 3, 14),
    'lg': (_F5B, 8, 2, 2, 14, 4, 19),
    'xl': (_F6B, 10, 2, 2, 18, 5, 24),
}

def _font_info(size):
    return _FONT_SPEC.get(size, _FONT_SPEC['md'])

def _glyph_off(stride, ch):
    o = ord(ch)
    if 32 <= o <= 126:
        return (o - 32) * stride
    pos = _UCHAR.find(ch)
    return (95 + pos) * stride if pos >= 0 else 31 * stride

def line_height(size='md'):
    return _font_info(size)[6]

def font_ascent(size='md'):
    return _font_info(size)[4]

def font_descent(size='md'):
    return _font_info(size)[5]

def text_width(s, size='md', bold=False):
    if not s:
        return 0
    fbuf, stride, sc, gap, _, _, _ = _font_info(size)
    extra = 1 if bold else 0
    w = 0
    n = len(s)
    for idx in range(n):
        w += (fbuf[_glyph_off(stride, s[idx])] >> 4) * sc + extra
        if idx + 1 < n:
            w += gap
    return w

def _draw_glyph(fbuf, stride, sc, ch, x, y, rgb, bold=False, italic=False):
    off = _glyph_off(stride, ch)
    hd = fbuf[off]
    gw = hd >> 4
    dy = hd & 15
    nrows = stride - 1
    r_first = 0
    r_last = nrows - 1
    if italic:
        while r_first < nrows and not fbuf[off + 1 + r_first]:
            r_first += 1
        while r_last > r_first and not fbuf[off + 1 + r_last]:
            r_last -= 1
    span_h = r_last - r_first + 1
    by = y + dy * sc
    b_add = 1 if bold else 0
    for r in range(nrows):
        bits = fbuf[off + 1 + r]
        if not bits:
            continue
        it_dx = 0
        if italic and span_h >= 4:
            it_dx = 1 if (r - r_first) < span_h // 2 else 0
        ry = by + r * sc
        c = 0
        while c < gw:
            if bits & (1 << (gw - 1 - c)):
                c0 = c
                while c < gw and (bits & (1 << (gw - 1 - c))):
                    c += 1
                ext = b_add
                if ext and sc == 1 and c + 1 < gw and (bits & (1 << (gw - 1 - (c + 1)))):
                    ext = 0
                fill_rect(x + c0 * sc + it_dx, ry, (c - c0) * sc + ext, sc, rgb)
            else:
                c += 1
    return gw * sc + b_add

def draw_text(x, y, s, rgb, size='md', bold=False, italic=False,
              align='left', max_w=None):
    """Draw text with top-left at (x, y). Supports align and max_w ellipsis."""
    if not s:
        return 0
    s = str(s)
    fbuf, stride, sc, gap, _, _, _ = _font_info(size)
    if max_w is not None and text_width(s, size, bold) > max_w:
        ell = '\u2026'
        ew = text_width(ell, size, bold)
        out = []
        acc = 0
        extra = 1 if bold else 0
        for ch in s:
            cw = (fbuf[_glyph_off(stride, ch)] >> 4) * sc + extra + (gap if out else 0)
            if acc + cw + ew > max_w:
                break
            out.append(ch)
            acc += cw
        s = ''.join(out) + ell
    tw = text_width(s, size, bold)
    cx = int(x)
    if align == 'center':
        cx -= tw // 2
    elif align == 'right':
        cx -= tw
    cy = int(y)
    n = len(s)
    for idx in range(n):
        adv = _draw_glyph(fbuf, stride, sc, s[idx], cx, cy, rgb, bold=bold, italic=italic)
        cx += adv + (gap if idx + 1 < n else 0)
    return tw

def draw_text_baseline(x, y_baseline, s, rgb, size='md', bold=False,
                       italic=False, align='left'):
    asc = font_ascent(size)
    return draw_text(x, y_baseline - asc, s, rgb, size=size,
                     bold=bold, italic=italic, align=align)

# ---------------------------------------------------------------------------
# 2D Textbook Math Layout & Renderer (lazy-loaded from fe2d)
# ---------------------------------------------------------------------------
def layout_2d(spec2d, size='md'):
    import fe2d
    return fe2d.layout_2d(spec2d, size)

def layout_2d_fit(spec2d, max_w, max_h, preferred='lg'):
    import fe2d
    return fe2d.layout_2d_fit(spec2d, max_w, max_h, preferred)

def draw_2d(x, y_baseline, box, fg_rgb, theme=None):
    import fe2d
    return fe2d.draw_2d(x, y_baseline, box, fg_rgb, theme)

def draw_2d_top(x, y_top, box, fg_rgb, theme=None):
    import fe2d
    return fe2d.draw_2d_top(x, y_top, box, fg_rgb, theme)

def fit_layout_2d(spec, max_w, pref='md', max_h=80):
    import fe2d
    return fe2d.fit_layout_2d(spec, max_w, pref, max_h)

def draw_spec2d_top(spec, x, y, max_w, fg, th, pref_size='md', align='left', max_h=80):
    import fe2d
    return fe2d.draw_spec2d_top(spec, x, y, max_w, fg, th, pref_size, align, max_h)

def wrap_text(txt, max_w, sz='sm'):
    lines, cur = [], ''
    for w in str(txt or '').split(' '):
        if not w:
            continue
        c = (cur + ' ' + w) if cur else w
        if text_width(c, sz) <= max_w or not cur:
            cur = c
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or ['']

# ---------------------------------------------------------------------------
# Strict FlowCE Chrome Helpers (Header, F1-F5 Softkeys, Chips, Popups, Icons)
# ---------------------------------------------------------------------------
def _draw_integral_sign(x, y_top, sw, h, rgb):
    mid_x = x + sw // 2
    draw_line(x + sw - 1, y_top + 1, x + sw - 3, y_top, rgb)
    draw_line(x + sw - 3, y_top, mid_x + 1, y_top + 2, rgb)
    draw_line(mid_x + 1, y_top + 2, mid_x - 1, y_top + h - 3, rgb)
    if h >= 18:
        draw_line(mid_x + 2, y_top + 3, mid_x, y_top + h - 4, rgb)
    draw_line(mid_x - 1, y_top + h - 3, x + 2, y_top + h - 1, rgb)
    draw_line(x + 2, y_top + h - 1, x, y_top + h - 2, rgb)


def draw_icon(name, x, y, rgb):
    """Draw a miniature FlowCE icon centered roughly in a 10x10 box at top-left (x, y)."""
    x = int(x)
    y = int(y)
    if name == 'x2':
        draw_text(x, y + 2, 'x', rgb, 'sm', italic=True)
        draw_text(x + 5, y - 1, '\u00b2', rgb, 'sm')
    elif name == 'int':
        _draw_integral_sign(x + 1, y - 1, 7, 12, rgb)
    elif name == 'wave':
        pts = ((0, 5), (1, 3), (2, 2), (3, 2), (4, 3), (5, 5),
               (6, 7), (7, 8), (8, 8), (9, 7), (10, 5))
        for i in range(len(pts) - 1):
            draw_line(x + pts[i][0], y + pts[i][1],
                      x + pts[i + 1][0], y + pts[i + 1][1], rgb)
    elif name == 'pi':
        draw_text(x + 1, y + 1, '\u03c0', rgb, 'sm', bold=True)
    elif name == 'forms':
        draw_line(x, y + 3, x + 8, y + 3, rgb)
        draw_line(x + 6, y + 1, x + 8, y + 3, rgb)
        draw_line(x + 6, y + 5, x + 8, y + 3, rgb)
        draw_line(x + 1, y + 7, x + 9, y + 7, rgb)
        draw_line(x + 1, y + 7, x + 3, y + 5, rgb)
        draw_line(x + 1, y + 7, x + 3, y + 9, rgb)
    elif name == 'more':
        fill_rect(x, y + 4, 2, 2, rgb)
        fill_rect(x + 4, y + 4, 2, 2, rgb)
        fill_rect(x + 8, y + 4, 2, 2, rgb)
    elif name == 'search':
        draw_circle(x + 4, y + 4, 3, rgb, fill=False)
        draw_line(x + 6, y + 6, x + 9, y + 9, rgb)

def draw_chip(x, y, label, key_hint, theme, active=False):
    """Draw FlowCE pill chip (e.g. 'exact F4' or 'steps enter'). Returns chip width."""
    theme = get_theme(theme)
    w1 = text_width(label, 'sm', bold=True)
    w2 = text_width(key_hint, 'sm', bold=True) if key_hint else 0
    pad = 6
    gap = 5 if key_hint else 0
    tw = pad + w1 + gap + w2 + pad
    bg = theme['accent'] if active else theme['accent_bg']
    fg1 = theme['sel_fg'] if active else theme['accent']
    fg2 = theme['accent_bg'] if active else theme['muted']
    if x >= 0:
        fill_rrect(x, y, tw, 13, 6, bg)
        draw_text(x + pad, y + 3, label, fg1, 'sm', bold=True)
        if key_hint:
            draw_text(x + pad + w1 + gap, y + 3, key_hint, fg2, 'sm', bold=True)
    return tw

def draw_badge(x, y, text, bg_rgb, fg_rgb, size='sm', bold=True):
    w = text_width(text, size, bold=bold) + 10
    h = line_height(size) + 2
    fill_rrect(x, y, w, h, h // 2, bg_rgb)
    draw_text(x + 5, y + 2, text, fg_rgb, size, bold=bold)
    return w

def draw_chrome_header(title, right_text, theme):
    """Strict FlowCE 16px slim top header bar."""
    theme = get_theme(theme)
    hbg = theme.get('head_bg', theme['bg'])
    hfg = theme.get('head_fg', theme['accent'])
    hmut = theme.get('head_muted', theme['muted'])
    fill_rect(0, 0, SCREEN_W, HEADER_H, hbg)
    # Battery icon on far right (FlowCE style: x=298..314, y=4..11)
    bx = SCREEN_W - 22
    draw_rrect(bx, 4, 15, 8, 2, hmut)
    fill_rect(bx + 15, 6, 2, 4, hmut)
    fill_rect(bx + 2, 6, 11, 4, hmut)
    # Left status title
    if title:
        draw_text(8, 4, str(title), hmut, 'sm', bold=True, max_w=175)
    # Right brand / modifier text
    if right_text:
        rt = str(right_text)
        if rt in ('2nd', 'ALPHA', 'alpha', 'A-LOCK'):
            c = theme.get('blue', theme['accent']) if rt == '2nd' else theme['ok']
            bw = text_width(rt, 'sm', bold=True) + 8
            fill_rrect(bx - 6 - bw, 2, bw, 12, 4, c)
            draw_text(bx - 6 - bw + 4, 4, rt, theme['sel_fg'], 'sm', bold=True)
        elif rt.startswith('FlowEvo'):
            rest = rt[7:]
            w_f = text_width('Flow', 'sm', bold=True)
            w_e = text_width('Evo', 'sm', bold=True)
            w_r = (text_width(rest, 'sm') + 2) if rest else 0
            rx = bx - 6 - (w_f + 1 + w_e + w_r)
            draw_text(rx, 4, 'Flow', hmut, 'sm', bold=True)
            draw_text(rx + w_f + 1, 4, 'Evo', hfg, 'sm', bold=True)
            if rest:
                draw_text(rx + w_f + 1 + w_e + 2, 4, rest, hmut, 'sm')
        else:
            draw_text(bx - 6, 4, rt, hmut, 'sm', bold=True, align='right', max_w=115)

def _tab_icon_for(label):
    low = label.strip().lower()
    if low in ('alg', 'algebra'):
        return 'x2'
    if low in ('calc', 'calculus'):
        return 'int'
    if low in ('trig',):
        return 'wave'
    if low in ('sym', 'symbols'):
        return 'pi'
    if low in ('forms', 'form'):
        return 'forms'
    if low in ('more',):
        return 'more'
    return None

def draw_softkeys(labels, active_idx, theme):
    """Strict FlowCE 5-tab F1-F5 bottom bar at y=222..240."""
    theme = get_theme(theme)
    y0 = SOFTKEY_Y
    h = SOFTKEY_H
    fill_rect(0, y0, SCREEN_W, h, theme['bar_bg'])
    fill_rect(0, y0, SCREEN_W, 1, theme.get('bar_line', theme['border']))
    tab_w = SCREEN_W // 5
    for i in range(5):
        lbl = str(labels[i]) if i < len(labels) and labels[i] is not None else ''
        tx = i * tab_w
        is_act = (active_idx == i)
        if is_act:
            fill_rrect(tx + 2, y0 + 1, tab_w - 4, h - 2, 4, theme['accent_bg'])
            fill_rect(tx + 6, y0, tab_w - 12, 2, theme['accent'])
        if not lbl:
            continue
        ic = _tab_icon_for(lbl)
        txt_col = theme['accent'] if is_act else theme['bar_fg']
        lw = text_width(lbl, 'sm', bold=is_act)
        if ic is not None and lw + 13 <= tab_w - 4:
            ic_w = 10
            gap = 2
            tot = ic_w + gap + lw
            sx = tx + (tab_w - tot) // 2
            draw_icon(ic, sx, y0 + 4, theme['accent'])
            draw_text(sx + ic_w + gap, y0 + 6, lbl, txt_col, 'sm', bold=is_act)
        else:
            draw_text(tx + tab_w // 2, y0 + 6, lbl, txt_col, 'sm',
                      bold=is_act, align='center', max_w=tab_w - 6)

def draw_scrollbar(x, y, h, pos, visible, total, theme):
    if total <= visible or total <= 0:
        return
    theme = get_theme(theme)
    fill_rect(x, y, 2, h, theme['border'])
    th = max(12, (h * visible) // total)
    max_pos = max(1, total - visible)
    ty = y + ((h - th) * min(pos, max_pos)) // max_pos
    fill_rect(x, ty, 2, th, theme['accent'])

def draw_popup_menu(x, y, items, sel_idx, theme, title=None):
    """Draw a FlowCE-styled rounded popup menu card. Returns (px, py, pw, ph)."""
    theme = get_theme(theme)
    if not items:
        return (x, y, 0, 0)
    parsed = []
    for it in items:
        if isinstance(it, dict):
            parsed.append((str(it.get('label', '')), str(it.get('hint', '')), it.get('spec2d')))
        elif isinstance(it, (tuple, list)):
            lbl = str(it[0]) if len(it) > 0 else ''
            hnt = str(it[1]) if len(it) > 1 and it[1] is not None else ''
            sp = it[2] if len(it) > 2 else None
            parsed.append((lbl, hnt, sp))
        else:
            parsed.append((str(it), '', None))

    row_h = 19
    hdr_h = 18 if title else 0
    pad_x = 8
    pad_y = 5
    max_row_w = text_width(str(title), 'sm', bold=True) + 20 if title else 100
    for lbl, hnt, _ in parsed:
        rw = text_width(lbl, 'md') + (text_width(hnt, 'sm') + 14 if hnt else 0) + 24
        if rw > max_row_w:
            max_row_w = rw
    pw = min(SCREEN_W - 16, max(124, max_row_w))
    max_h = SOFTKEY_Y - HEADER_H - 8
    max_vis = max(1, (max_h - hdr_h - 2 * pad_y) // row_h)
    vis = min(len(parsed), max_vis)
    ph = hdr_h + vis * row_h + 2 * pad_y

    px = int(x)
    py = int(y)
    if px + pw > SCREEN_W - 4:
        px = SCREEN_W - 4 - pw
    if px < 4:
        px = 4
    if py + ph > SOFTKEY_Y - 2:
        py = SOFTKEY_Y - 2 - ph
    if py < HEADER_H + 2:
        py = HEADER_H + 2

    # Compute scroll window around sel_idx
    sel = max(0, min(sel_idx, len(parsed) - 1))
    top_idx = 0
    if sel >= vis:
        top_idx = sel - vis + 1
    if top_idx + vis > len(parsed):
        top_idx = max(0, len(parsed) - vis)

    # Drop shadow + rounded card + border
    fill_rrect(px + 2, py + 2, pw, ph, 6, theme.get('shadow', theme['border']))
    fill_rrect(px, py, pw, ph, 6, theme['card_bg'])
    draw_rrect(px, py, pw, ph, 6, theme['border'])

    cy = py + pad_y
    if title:
        draw_text(px + pad_x, cy + 2, str(title), theme['muted'], 'sm', bold=True, max_w=pw - 2 * pad_x)
        cy += hdr_h - 3
        fill_rect(px + 6, cy, pw - 12, 1, theme['border'])
        cy += 3

    sb_pad = 6 if len(parsed) > vis else 0
    for i in range(vis):
        idx = top_idx + i
        lbl, hnt, _ = parsed[idx]
        ry = cy + i * row_h
        is_sel = (idx == sel)
        if is_sel:
            fill_rrect(px + 4, ry, pw - 8 - sb_pad, row_h - 1, 4, theme['sel_bg'])
        fg_c = theme['sel_fg'] if is_sel else theme['fg']
        hnt_c = theme['accent_bg'] if is_sel else theme['muted']
        # Numeric shortcut prefix (1..9, 0)
        num_s = str((idx + 1) % 10) if idx < 10 else ''
        nx = px + pad_x + 2
        if num_s:
            draw_text(nx, ry + 5, num_s, fg_c if is_sel else theme['accent'], 'sm', bold=True)
            nx += 11
        avail_w = pw - (nx - px) - pad_x - sb_pad
        if hnt:
            hw = text_width(hnt, 'sm')
            draw_text(px + pw - pad_x - sb_pad, ry + 5, hnt, hnt_c, 'sm', align='right', max_w=avail_w // 2)
            avail_w -= min(hw + 8, avail_w // 2 + 4)
        draw_text(nx, ry + 3, lbl, fg_c, 'md', bold=is_sel, max_w=max(20, avail_w))

    if len(parsed) > vis:
        draw_scrollbar(px + pw - 5, cy, vis * row_h - 2, top_idx, vis, len(parsed), theme)

    return (px, py, pw, ph)

# ---------------------------------------------------------------------------
# Key Normalization (TI-84 Evo / CE ti_system + sim/ti_system.py)
# ---------------------------------------------------------------------------
_STR_KEY_MAP = {
    'return': 'enter', 'exe': 'enter', '\r': 'enter', '\n': 'enter',
    'esc': 'clear', 'escape': 'clear', 'ac': 'clear',
    'delete': 'del', 'backspace': 'del', 'bs': 'del', '\x08': 'del', '\x7f': 'del',
    'y=': 'f1', 'window': 'f2', 'zoom': 'f3', 'trace': 'f4', 'graph': 'f5',
    'second': '2nd', 'shift': '2nd',
    'sto->': 'sto', 'store': 'sto',
    'x_var': 'var_x', 'xt0n': 'var_x', 'x,t,theta,n': 'var_x',
    'x2': 'sq', 'x^2': 'sq', 'square': 'sq',
    '(-)': 'neg', 'chs': 'neg',
    '(': 'lparen', ')': 'rparen', ',': 'comma',
    'plus': '+', 'minus': '-', 'times': '*', 'mul': '*', 'div': '/', 'pow': '^',
    'equal': '=', 'equals': '=', 'period': '.', 'dot': '.',
}

_INT_KEY_MAP = {
    1: 'right', 2: 'left', 3: 'up', 4: 'down',
    5: 'enter', 8: 'del', 9: 'clear', 10: 'del', 13: 'enter', 27: 'clear',
    64: 'quit', 127: 'del',
    137: 'f1', 138: 'f2', 139: 'f3', 140: 'f4', 141: 'f5',
    142: 'mode', 143: 'math', 144: 'sto', 145: 'var_x',
    146: '2nd', 147: 'alpha',
    148: 'sin', 149: 'cos', 150: 'tan', 151: 'ln', 152: 'log',
    153: 'sq', 154: 'sqrt', 155: 'neg', 156: 'ans', 157: 'entry', 158: 'on',
}

def normalize_key(raw):
    """Normalize any TI-84 Evo / CE integer keycode or sim string token to canonical token."""
    if raw is None or raw == '' or raw == 0:
        return ''
    if isinstance(raw, int):
        if raw in _INT_KEY_MAP:
            return _INT_KEY_MAP[raw]
        if 32 <= raw <= 126:
            return normalize_key(chr(raw))
        return ''
    s = str(raw)
    if not s:
        return ''
    low = s.lower()
    if low in _STR_KEY_MAP:
        return _STR_KEY_MAP[low]
    if len(s) == 1:
        if s in '0123456789.+-*/^=':
            return s
        if 'a' <= low <= 'z':
            return low
        if s in '[]{}<>:;!_ ':
            return s
        if s == '\u2212':
            return '-'
        if s == '\u00d7':
            return '*'
        if s == '\u00f7':
            return '/'
        if s == '\u03c0':
            return 'pi'
    return low

def read_key(blocking=True):
    """Read and normalize a key from ti_system (blocking wait_key or non-blocking get_key)."""
    ts = _ensure_ts()
    if ts is None:
        return ''
    if blocking:
        fn = getattr(ts, 'wait_key', None) or getattr(ts, 'get_key', None)
        if fn is None:
            return ''
        while True:
            raw = fn()
            tok = normalize_key(raw)
            if tok:
                return tok
    else:
        fn = getattr(ts, 'get_key', None)
        if fn is None:
            return ''
        return normalize_key(fn())
