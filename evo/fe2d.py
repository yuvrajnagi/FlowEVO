# fe2d.py - 2D textbook math layout and renderer (lazy-loaded by feui)
import feui

# ---------------------------------------------------------------------------
# 2D Textbook Math Layout & Renderer
# ---------------------------------------------------------------------------
_SCRIPT_SIZE = {'xl': 'md', 'lg': 'sm', 'md': 'sm', 'sm': 'xs', 'xs': 'xs'}
_FRAC_SIZE = {'xl': 'lg', 'lg': 'md', 'md': 'sm', 'sm': 'sm', 'xs': 'xs'}

_UPRIGHT_SYMS = ('d', 'O')

_SYM_SUBST = {
    'pi': '\u03c0',
    'oo': '\u221e',
    'inf': '\u221e',
    'infinity': '\u221e',
    'theta': '\u03b8',
    'mu': '\u03bc',
    'sigma': '\u03c3',
    'lambda': '\u03bb',
    'Delta': '\u0394',
    '<=': '\u2264',
    '>=': '\u2265',
    '!=': '\u2260',
    '->': '\u2192',
    '=>': '\u2192',
    '+-': '\u00b1',
    '...': '\u2026',
    'approx': '\u2248',
}

_BIN_OPS = (
    '+', '-', '\u2212', '=', '<', '>', '<=', '>=', '!=',
    '\u2264', '\u2265', '\u2260', '->', '=>', '\u2192',
    ':=', '\u00b1', '\u00d7', '\u00f7', '\u2248',
)

class MathBox:
    """Measured 2D math box supporting both attribute (b.w) and dict (b['w']) access."""
    __slots__ = ('kind', 'size', 'w', 'h', 'ascent', 'descent', 'data', 'children')

    def __init__(self, kind, size, w, ascent, descent, data=None, children=None):
        self.kind = kind
        self.size = size
        self.w = int(w)
        self.ascent = int(ascent)
        self.descent = int(descent)
        self.h = self.ascent + self.descent
        self.data = data
        self.children = children if children is not None else []

    def __getitem__(self, key):
        return getattr(self, key)

    def get(self, key, default=None):
        return getattr(self, key, default)

def _norm_spec(s):
    if s is None:
        return ('row', [])
    if isinstance(s, MathBox):
        return s
    if isinstance(s, tuple):
        return s
    return ('sym', str(s))

def _is_empty_spec(spec):
    if spec is None:
        return True
    if not isinstance(spec, tuple) or len(spec) == 0:
        return False
    tag = spec[0]
    if tag == 'row':
        items = spec[1]
        if not items:
            return True
        if len(items) == 1 and isinstance(items[0], tuple) and items[0][0] == 'caret':
            return True
        return False
    if tag in ('sym', 'num', 'op') and not spec[1]:
        return True
    return False

def _spec_has_caret(spec):
    if not isinstance(spec, tuple) or not spec:
        return False
    if spec[0] == 'caret':
        return True
    if spec[0] == 'row':
        for c in spec[1]:
            if isinstance(c, tuple) and c and c[0] == 'caret':
                return True
    return False

def _display_sym(text):
    if text in _SYM_SUBST:
        return _SYM_SUBST[text]
    if len(text) == 1 and text == "'":
        return '\u2032'
    if text == "''":
        return '\u2033'
    if text == '-':
        return '\u2212'
    # Replace embedded unicode-friendly sequences inside short tokens
    if '-' in text and not any(c in text for c in (' ',)):
        text = text.replace('->', '\u2192')
    return text

def _is_italic_sym(raw_text, disp_text):
    if raw_text in _UPRIGHT_SYMS:
        return False
    if disp_text == '\u03b8':
        return True
    if len(disp_text) == 1:
        o = ord(disp_text)
        if (65 <= o <= 90) or (97 <= o <= 122):
            return True
    return False

def _math_axis(size):
    asc = feui.font_ascent(size)
    return (asc * 42) // 100

def layout_2d(spec2d, size='md'):
    """Measure and lay out a shared spec2d tuple into a MathBox."""
    if isinstance(spec2d, MathBox):
        return spec2d
    spec = _norm_spec(spec2d)
    if not isinstance(spec, tuple) or len(spec) == 0:
        return MathBox('empty', size, 0, feui.font_ascent(size), feui.font_descent(size))

    tag = spec[0]
    asc = feui.font_ascent(size)
    desc = feui.font_descent(size)
    sc_sz = _SCRIPT_SIZE.get(size, 'xs')
    fr_sz = _FRAC_SIZE.get(size, 'sm')

    if tag == 'num':
        txt = str(spec[1]).replace('-', '\u2212')
        w = feui.text_width(txt, size)
        return MathBox('text', size, w, asc, desc, (txt, False))

    if tag == 'sym':
        raw = str(spec[1])
        disp = _display_sym(raw)
        it = _is_italic_sym(raw, disp)
        w = feui.text_width(disp, size) + (1 if it else 0)
        return MathBox('text', size, w, asc, desc, (disp, it))

    if tag == 'op':
        raw = str(spec[1])
        if raw == '-':
            disp = '\u2212'
        elif raw == '*':
            disp = '\u00b7'
        elif raw == "'":
            disp = '\u2032'
        elif raw == "''":
            disp = '\u2033'
        else:
            disp = _SYM_SUBST.get(raw, raw)
        pad_l = 0
        pad_r = 0
        if raw in _BIN_OPS or disp in _BIN_OPS:
            p = 3 if size in ('lg', 'xl') else 2
            pad_l = p
            pad_r = p
        elif raw == '*' or disp == '\u00b7':
            pad_l = 1
            pad_r = 1
        elif raw in (',', ';'):
            pad_r = 3 if size in ('lg', 'xl') else 2
        w = pad_l + feui.text_width(disp, size) + pad_r
        return MathBox('op', size, w, asc, desc, (disp, pad_l))

    if tag == 'caret':
        cw = 2
        return MathBox('caret', size, cw, asc + 1, desc, None)

    if tag == 'row':
        items = spec[1]
        if not items:
            return MathBox('row', size, 0, asc, desc, None, [])
        ch_boxes = []
        x = 0
        max_a = asc
        max_d = desc
        prev_tag = None
        prev_is_prefix = True
        for it in items:
            # Unary +/- at start of row or right after operator/opener gets tight spacing
            if (prev_is_prefix and isinstance(it, tuple) and len(it) >= 2 and
                    it[0] == 'op' and str(it[1]) in ('-', '\u2212', '+')):
                disp = '\u2212' if str(it[1]) == '-' else str(it[1])
                b = MathBox('op', size, feui.text_width(disp, size) + 1, asc, desc, (disp, 0))
            else:
                b = layout_2d(it, size)
            # Subtle 1px gap between adjacent tokens when needed
            if prev_tag is not None and b.kind not in ('caret', 'op') and prev_tag not in ('caret', 'op'):
                if x > 0:
                    x += 1
            ch_boxes.append((x, 0, b))
            x += b.w
            if b.ascent > max_a:
                max_a = b.ascent
            if b.descent > max_d:
                max_d = b.descent
            prev_tag = b.kind
            if isinstance(it, tuple) and it and it[0] == 'caret':
                pass
            elif isinstance(it, tuple) and len(it) >= 2 and it[0] == 'op':
                raw_op = str(it[1]).strip()
                prev_is_prefix = raw_op not in (')', ']', '}', '!', "'", "''", '\u2032', '\u2033')
            else:
                prev_is_prefix = False
        return MathBox('row', size, x, max_a, max_d, None, ch_boxes)

    if tag in ('paren', 'bracket', 'brace'):
        inner = layout_2d(spec[1], size)
        lch = spec[2] if len(spec) > 2 else ('(' if tag == 'paren' else ('[' if tag == 'bracket' else '{'))
        rch = spec[3] if len(spec) > 3 else (')' if tag == 'paren' else (']' if tag == 'bracket' else '}'))
        pa = max(asc, inner.ascent + 1)
        pd = max(desc, inner.descent + 1)
        ph = pa + pd
        base_h = asc + desc
        if ph <= base_h + 3:
            pw = feui.text_width(lch, size) + 1
        else:
            pw = 6 if size in ('lg', 'xl') else (5 if ph > 24 else 4)
        total_w = pw + inner.w + pw
        return MathBox('delim', size, total_w, pa, pd, (lch, rch, pw), [(pw, 0, inner)])

    if tag == 'abs':
        inner = layout_2d(spec[1], size)
        pa = max(asc, inner.ascent + 1)
        pd = max(desc, inner.descent + 1)
        bw = 4 if size in ('lg', 'xl') else 3
        return MathBox('abs', size, bw + inner.w + bw, pa, pd, bw, [(bw, 0, inner)])

    if tag == 'frac':
        num = layout_2d(spec[1], fr_sz)
        den = layout_2d(spec[2], fr_sz)
        bar_h = 2 if size in ('lg', 'xl') else 1
        gap = 2
        pad_x = 3 if size in ('lg', 'xl') else 2
        inner_w = max(num.w, den.w)
        bar_w = inner_w + 2 * pad_x
        total_w = bar_w + 2
        ax = _math_axis(size)
        bar_top = -ax - bar_h // 2
        bar_bot = bar_top + bar_h
        num_y = bar_top - gap - num.descent
        den_y = bar_bot + gap + den.ascent
        num_x = 1 + (bar_w - num.w) // 2
        den_x = 1 + (bar_w - den.w) // 2
        fa = max(asc, -(num_y - num.ascent))
        fd = max(desc, den_y + den.descent)
        return MathBox('frac', size, total_w, fa, fd, (1, bar_top, bar_w, bar_h),
                       [(num_x, num_y, num), (den_x, den_y, den)])

    if tag == 'pow':
        base = layout_2d(spec[1], size)
        exp = layout_2d(spec[2], sc_sz)
        # Raise exponent baseline cleanly above baseline (or near shoulder of tall base)
        min_raise = (asc * 55) // 100
        shoulder = base.ascent - (asc * 35) // 100
        raise_px = shoulder if shoulder > min_raise else min_raise
        exp_y = -raise_px
        pa = max(base.ascent, raise_px + exp.ascent)
        pd = max(base.descent, exp.descent - raise_px)
        gap_x = 1
        return MathBox('pow', size, base.w + gap_x + exp.w, pa, pd, None,
                       [(0, 0, base), (base.w + gap_x, exp_y, exp)])

    if tag == 'sub':
        base = layout_2d(spec[1], size)
        sub = layout_2d(spec[2], sc_sz)
        drop_px = max((asc * 35) // 100, base.descent + 1)
        sa = max(base.ascent, sub.ascent - drop_px)
        sd = max(base.descent, drop_px + sub.descent)
        return MathBox('sub', size, base.w + 1 + sub.w, sa, sd, None,
                       [(0, 0, base), (base.w + 1, drop_px, sub)])

    if tag == 'sqrt':
        rad = layout_2d(spec[1], size)
        idx_spec = spec[2] if len(spec) > 2 else None
        bar_h = 2 if size in ('lg', 'xl') else 1
        gap_top = 2
        rw = 9 if size in ('lg', 'xl') else 7
        idx_box = None
        pre_x = 0
        if idx_spec is not None and not _is_empty_spec(idx_spec):
            idx_box = layout_2d(idx_spec, sc_sz)
            if idx_box.w > rw - 3:
                pre_x = idx_box.w - (rw - 3)
        elif idx_spec is not None and isinstance(idx_spec, tuple) and idx_spec[0] == 'box':
            idx_box = layout_2d(idx_spec, sc_sz)
            if idx_box.w > rw - 3:
                pre_x = idx_box.w - (rw - 3)
        ra = max(asc, rad.ascent) + gap_top + bar_h
        rd = max(desc, rad.descent)
        children = [(pre_x + rw + 1, 0, rad)]
        if idx_box is not None:
            ix = pre_x + rw - 3 - idx_box.w
            if ix < 0:
                ix = 0
            iy = -(ra // 2) - idx_box.descent + 1
            if -(iy - idx_box.ascent) > ra:
                ra = -(iy - idx_box.ascent)
            children.append((ix, iy, idx_box))
        total_w = pre_x + rw + 1 + rad.w + 2
        return MathBox('sqrt', size, total_w, ra, rd,
                       (pre_x, rw, -(max(asc, rad.ascent) + gap_top + bar_h),
                        max(asc, rad.ascent) + gap_top + bar_h + rd, bar_h, rad.w + 3),
                       children)

    if tag == 'int':
        body = layout_2d(spec[1], size)
        var_spec = spec[2] if len(spec) > 2 else ('sym', 'x')
        lo_spec = spec[3] if len(spec) > 3 else None
        hi_spec = spec[4] if len(spec) > 4 else None
        var_box = layout_2d(var_spec, size)
        d_box = layout_2d(('sym', 'd'), size)
        sw = 10 if size in ('lg', 'xl') else 8
        ia = max(asc + 4, body.ascent + 3)
        id_ = max(desc + 4, body.descent + 3)
        children = []
        x = sw
        lim_w = 0
        if hi_spec is not None:
            hi_b = layout_2d(hi_spec, sc_sz)
            hi_y = -ia + hi_b.ascent
            if -(hi_y - hi_b.ascent) > ia:
                ia = -(hi_y - hi_b.ascent)
            children.append((x + 1, hi_y, hi_b))
            if hi_b.w + 1 > lim_w:
                lim_w = hi_b.w + 1
        if lo_spec is not None:
            lo_b = layout_2d(lo_spec, sc_sz)
            lo_y = id_ - lo_b.descent
            if lo_y + lo_b.descent > id_:
                id_ = lo_y + lo_b.descent
            children.append((x, lo_y, lo_b))
            if lo_b.w > lim_w:
                lim_w = lo_b.w
        x += (lim_w + 3) if lim_w else 2
        children.append((x, 0, body))
        x += body.w + (3 if size in ('lg', 'xl') else 2)
        children.append((x, 0, d_box))
        x += d_box.w + 1
        children.append((x, 0, var_box))
        x += var_box.w + 1
        return MathBox('int', size, x, ia, id_, (sw, -ia, ia + id_), children)

    if tag == 'sum':
        body = layout_2d(spec[1], size)
        var_spec = spec[2] if len(spec) > 2 else None
        lo_spec = spec[3] if len(spec) > 3 else None
        hi_spec = spec[4] if len(spec) > 4 else None
        sig_h = 20 if size in ('lg', 'xl') else (15 if size == 'md' else 12)
        sig_w = (sig_h * 3) // 4
        ax = _math_axis(size)
        sig_top = -ax - sig_h // 2
        sig_bot = sig_top + sig_h
        # Build lower label (var=lo)
        lo_box = None
        if lo_spec is not None and var_spec is not None:
            lo_row = ('row', [_norm_spec(var_spec), ('op', '='), _norm_spec(lo_spec)])
            lo_box = layout_2d(lo_row, sc_sz)
        elif lo_spec is not None:
            lo_box = layout_2d(lo_spec, sc_sz)
        hi_box = layout_2d(hi_spec, sc_sz) if hi_spec is not None else None
        col_w = sig_w
        if lo_box is not None and lo_box.w > col_w:
            col_w = lo_box.w
        if hi_box is not None and hi_box.w > col_w:
            col_w = hi_box.w
        children = []
        sa = max(asc, -sig_top, body.ascent)
        sd = max(desc, sig_bot, body.descent)
        if hi_box is not None:
            hy = sig_top - 2 - hi_box.descent
            children.append(((col_w - hi_box.w) // 2, hy, hi_box))
            if -(hy - hi_box.ascent) > sa:
                sa = -(hy - hi_box.ascent)
        if lo_box is not None:
            ly = sig_bot + 2 + lo_box.ascent
            children.append(((col_w - lo_box.w) // 2, ly, lo_box))
            if ly + lo_box.descent > sd:
                sd = ly + lo_box.descent
        bx = col_w + (4 if size in ('lg', 'xl') else 3)
        children.append((bx, 0, body))
        return MathBox('sum', size, bx + body.w, sa, sd,
                       ((col_w - sig_w) // 2, sig_top, sig_w, sig_h), children)

    if tag == 'lim':
        body = layout_2d(spec[1], size)
        var_spec = spec[2] if len(spec) > 2 else ('sym', 'x')
        tgt_spec = spec[3] if len(spec) > 3 else ('num', '0')
        dir_str = spec[4] if len(spec) > 4 else None
        lim_lbl = layout_2d(('sym', 'lim'), size)
        tgt_n = _norm_spec(tgt_spec)
        if dir_str in ('+', '-'):
            tgt_n = ('pow', tgt_n, ('sym', '\u2212' if dir_str == '-' else '+'))
        under = layout_2d(('row', [_norm_spec(var_spec), ('op', '->'), tgt_n]), sc_sz)
        col_w = max(lim_lbl.w, under.w)
        uy = desc + 1 + under.ascent
        la = max(asc, lim_lbl.ascent, body.ascent)
        ld = max(desc, uy + under.descent, body.descent)
        bx = col_w + 3
        children = [
            ((col_w - lim_lbl.w) // 2, 0, lim_lbl),
            ((col_w - under.w) // 2, uy, under),
            (bx, 0, body),
        ]
        return MathBox('row', size, bx + body.w, la, ld, None, children)

    if tag == 'deriv':
        body = layout_2d(spec[1], size)
        var_spec = spec[2] if len(spec) > 2 else ('sym', 'x')
        order = spec[3] if len(spec) > 3 else 1
        if order and order > 1:
            num_s = ('pow', ('sym', 'd'), ('num', str(order)))
            den_s = ('row', [('sym', 'd'), ('pow', _norm_spec(var_spec), ('num', str(order)))])
        else:
            num_s = ('sym', 'd')
            den_s = ('row', [('sym', 'd'), _norm_spec(var_spec)])
        frac_b = layout_2d(('frac', num_s, den_s), size)
        body_in = spec[1]
        # Wrap body in brackets/parens if it isn't already a box/paren
        if isinstance(body_in, tuple) and body_in and body_in[0] not in ('paren', 'bracket', 'box'):
            body = layout_2d(('bracket', body_in), size)
        gap = 2
        da = max(frac_b.ascent, body.ascent)
        dd = max(frac_b.descent, body.descent)
        return MathBox('row', size, frac_b.w + gap + body.w, da, dd, None,
                       [(0, 0, frac_b), (frac_b.w + gap, 0, body)])

    if tag == 'logb':
        base_b = layout_2d(spec[1], sc_sz)
        arg_b = layout_2d(('paren', spec[2]), size)
        log_b = layout_2d(('sym', 'log'), size)
        drop = max((asc * 35) // 100, 2)
        la = max(log_b.ascent, arg_b.ascent)
        ld = max(log_b.descent, drop + base_b.descent, arg_b.descent)
        x1 = log_b.w + 1
        x2 = x1 + base_b.w + 1
        return MathBox('row', size, x2 + arg_b.w, la, ld, None,
                       [(0, 0, log_b), (x1, drop, base_b), (x2, 0, arg_b)])

    if tag == 'mat':
        rows = spec[1]
        if not rows:
            return MathBox('row', size, 0, asc, desc)
        nrows = len(rows)
        ncols = max(len(r) for r in rows)
        grid = []
        col_w = [0] * ncols
        row_a = [asc] * nrows
        row_d = [desc] * nrows
        cell_sz = fr_sz if nrows >= 2 else size
        for r in range(nrows):
            grow = []
            for c in range(ncols):
                cell_s = rows[r][c] if c < len(rows[r]) else ('num', '0')
                cb = layout_2d(cell_s, cell_sz)
                grow.append(cb)
                if cb.w > col_w[c]:
                    col_w[c] = cb.w
                if cb.ascent > row_a[r]:
                    row_a[r] = cb.ascent
                if cb.descent > row_d[r]:
                    row_d[r] = cb.descent
            grid.append(grow)
        hgap = 7 if size in ('lg', 'xl') else 5
        vgap = 3
        total_h = sum(row_a[r] + row_d[r] for r in range(nrows)) + vgap * (nrows - 1)
        ax = _math_axis(size)
        top_y = -ax - total_h // 2
        bw = 5 if size in ('lg', 'xl') else 4
        children = []
        cy = top_y
        for r in range(nrows):
            bl = cy + row_a[r]
            cx = bw + 1
            for c in range(ncols):
                cb = grid[r][c]
                children.append((cx + (col_w[c] - cb.w) // 2, bl, cb))
                cx += col_w[c] + hgap
            cy += row_a[r] + row_d[r] + vgap
        inner_w = sum(col_w) + hgap * max(0, ncols - 1) + 2
        ma = max(asc, -top_y + 1)
        md = max(desc, top_y + total_h + 1)
        return MathBox('mat', size, bw + inner_w + bw, ma, md, (bw, top_y, total_h), children)

    if tag == 'box':
        label = str(spec[1]) if len(spec) > 1 and spec[1] else ''
        inner_s = spec[2] if len(spec) > 2 else None
        focused = bool(spec[3]) if len(spec) > 3 else False
        empty = _is_empty_spec(inner_s)
        has_c = _spec_has_caret(inner_s)
        if empty:
            lbl_sz = sc_sz
            lw = feui.text_width(label, lbl_sz) if label else 0
            min_w = 10 if size in ('lg', 'xl') else 8
            bw = max(min_w, lw + 4)
            ba = asc + 1
            bd = desc + 1
            return MathBox('empty_box', size, bw, ba, bd, (label, lbl_sz, focused, has_c), [])
        inner_b = layout_2d(inner_s, size)
        return MathBox('filled_box', size, inner_b.w, inner_b.ascent, inner_b.descent,
                       focused, [(0, 0, inner_b)])

    # Fallback: stringify unknown spec
    txt = str(spec)
    return MathBox('text', size, feui.text_width(txt, size), asc, desc, (txt, False))

def layout_2d_fit(spec2d, max_w, max_h, preferred='lg'):
    """Fit spec2d into (max_w, max_h), stepping down from preferred size. Returns (box, size)."""
    ladder = ('xl', 'lg', 'md', 'sm', 'xs')
    start = 0
    for i in range(len(ladder)):
        if ladder[i] == preferred:
            start = i
            break
    best = None
    best_sz = ladder[-1]
    for i in range(start, len(ladder)):
        sz = ladder[i]
        b = layout_2d(spec2d, sz)
        best = b
        best_sz = sz
        if b.w <= max_w and b.h <= max_h:
            return b, sz
    return best, best_sz

def _draw_tall_paren(x, y_top, pw, h, is_left, rgb):
    if h <= 14:
        ch = '(' if is_left else ')'
        feui.draw_text(x, y_top + (h - feui.line_height('sm')) // 2, ch, rgb, 'sm')
        return
    # Smooth curved FlowCE parenthesis using top curve, stem, bottom curve
    x_in = x + 1 if is_left else x + pw - 2
    x_out = x + pw - 1 if is_left else x
    curve_h = min(6, h // 4)
    # Vertical middle stem
    feui.fill_rect(x_in, y_top + curve_h, 1, max(1, h - 2 * curve_h), rgb)
    if h >= 26:
        # Subtle 2px thickness in middle third for textbook weight
        mid_off = h // 4
        x_in2 = x_in + (1 if is_left else -1)
        feui.fill_rect(x_in2, y_top + mid_off, 1, h - 2 * mid_off, rgb)
    # Top and bottom curved tips
    feui.draw_line(x_in, y_top + curve_h, x_out, y_top, rgb)
    feui.draw_line(x_in, y_top + h - 1 - curve_h, x_out, y_top + h - 1, rgb)

def _draw_tall_bracket(x, y_top, bw, h, is_left, rgb):
    xs = x + 1 if is_left else x + bw - 2
    feui.fill_rect(xs, y_top, 1, h, rgb)
    tx = xs if is_left else x
    feui.fill_rect(tx, y_top, bw - 1, 1, rgb)
    feui.fill_rect(tx, y_top + h - 1, bw - 1, 1, rgb)

def _draw_tall_brace(x, y_top, bw, h, is_left, rgb):
    xm = x + bw // 2
    x_out = x + bw - 1 if is_left else x
    x_in = x if is_left else x + bw - 1
    ym = y_top + h // 2
    feui.draw_line(x_out, y_top, xm, y_top + 2, rgb)
    feui.draw_line(xm, y_top + 2, xm, ym - 2, rgb)
    feui.draw_line(xm, ym - 2, x_in, ym, rgb)
    feui.draw_line(x_in, ym, xm, ym + 2, rgb)
    feui.draw_line(xm, ym + 2, xm, y_top + h - 3, rgb)
    feui.draw_line(xm, y_top + h - 3, x_out, y_top + h - 1, rgb)

def _draw_sigma_sign(x, y_top, sw, h, rgb):
    yb = y_top + h - 1
    ym = y_top + h // 2
    xm = x + (sw * 58) // 100
    # Top bar + serif
    feui.fill_rect(x, y_top, sw, 1, rgb)
    feui.fill_rect(x + sw - 1, y_top, 1, 3, rgb)
    # Diagonals
    feui.draw_line(x, y_top, xm, ym, rgb)
    feui.draw_line(x + 1, y_top, xm + 1, ym, rgb)
    feui.draw_line(xm, ym, x, yb, rgb)
    # Bottom bar + serif
    feui.fill_rect(x, yb, sw, 1, rgb)
    feui.fill_rect(x + sw - 1, yb - 2, 1, 3, rgb)

def draw_2d(x, y_baseline, box, fg_rgb, theme=None):
    """Draw a laid-out MathBox (or raw spec2d) with left edge x and baseline y_baseline."""
    if isinstance(box, tuple):
        box = layout_2d(box)
    if box is None:
        return
    if theme is None:
        theme = feui.THEMES['Paper']
    acc = theme['accent']
    acc_bg = theme['accent_bg']
    muted = theme['muted']
    border = theme['border']
    x = int(x)
    yb = int(y_baseline)
    k = box.kind

    if k == 'text':
        txt, it = box.data
        feui.draw_text_baseline(x, yb, txt, fg_rgb, size=box.size, italic=it)
        return

    if k == 'op':
        disp, pad_l = box.data
        feui.draw_text_baseline(x + pad_l, yb, disp, fg_rgb, size=box.size)
        return

    if k == 'caret':
        feui.fill_rect(x, yb - box.ascent, 2, box.h, acc)
        return

    if k == 'empty_box':
        label, lbl_sz, focused, has_c = box.data
        bx = x
        by = yb - box.ascent
        bw = box.w
        bh = box.h
        if focused:
            feui.fill_rrect(bx, by, bw, bh, 2, acc_bg)
            feui.draw_rrect(bx, by, bw, bh, 2, acc)
        else:
            # Crisp FlowCE placeholder box outline
            feui.draw_rrect(bx, by, bw, bh, 2, acc if label else border)
        if label:
            lw = feui.text_width(label, lbl_sz)
            lh = feui.font_ascent(lbl_sz) + feui.font_descent(lbl_sz)
            feui.draw_text(bx + (bw - lw) // 2, by + (bh - lh) // 2, label, muted, size=lbl_sz, italic=True)
        if has_c or focused:
            cx = bx + 2 if label else bx + bw // 2 - 1
            feui.fill_rect(cx, by + 2, 2, max(4, bh - 4), acc)
        return

    if k == 'filled_box':
        for cx, cy, ch in box.children:
            draw_2d(x + cx, yb + cy, ch, fg_rgb, theme)
        return

    if k == 'delim':
        lch, rch, pw = box.data
        y_top = yb - box.ascent
        ph = box.h
        base_h = feui.font_ascent(box.size) + feui.font_descent(box.size)
        if ph <= base_h + 3:
            feui.draw_text_baseline(x, yb, lch, fg_rgb, size=box.size)
            feui.draw_text_baseline(x + box.w - pw + 1, yb, rch, fg_rgb, size=box.size)
        elif lch == '(':
            _draw_tall_paren(x, y_top, pw, ph, True, fg_rgb)
            _draw_tall_paren(x + box.w - pw, y_top, pw, ph, False, fg_rgb)
        elif lch == '[':
            _draw_tall_bracket(x, y_top, pw, ph, True, fg_rgb)
            _draw_tall_bracket(x + box.w - pw, y_top, pw, ph, False, fg_rgb)
        else:
            _draw_tall_brace(x, y_top, pw, ph, True, fg_rgb)
            _draw_tall_brace(x + box.w - pw, y_top, pw, ph, False, fg_rgb)
        for cx, cy, ch in box.children:
            draw_2d(x + cx, yb + cy, ch, fg_rgb, theme)
        return

    if k == 'abs':
        bw = box.data
        y_top = yb - box.ascent
        bar_t = 2 if box.size in ('lg', 'xl') else 1
        feui.fill_rect(x + bw // 2, y_top, bar_t, box.h, fg_rgb)
        feui.fill_rect(x + box.w - bw // 2 - bar_t, y_top, bar_t, box.h, fg_rgb)
        for cx, cy, ch in box.children:
            draw_2d(x + cx, yb + cy, ch, fg_rgb, theme)
        return

    if k == 'frac':
        bx, by, bw, bh = box.data
        feui.fill_rect(x + bx, yb + by, bw, bh, fg_rgb)
        for cx, cy, ch in box.children:
            draw_2d(x + cx, yb + cy, ch, fg_rgb, theme)
        return

    if k == 'sqrt':
        pre_x, rw, top_off, rad_h, bar_h, bar_w = box.data
        rx = x + pre_x
        ry = yb + top_off
        bot_y = ry + rad_h - 1
        mid_y = bot_y - max(3, rad_h // 3)
        # Tick, down stroke, up stroke, overbar
        feui.draw_line(rx, mid_y + 1, rx + 2, mid_y, fg_rgb)
        feui.draw_line(rx + 2, mid_y, rx + rw // 2, bot_y, fg_rgb)
        feui.draw_line(rx + 3, mid_y, rx + rw // 2 + 1, bot_y, fg_rgb)
        feui.draw_line(rx + rw // 2, bot_y, rx + rw, ry, fg_rgb)
        feui.fill_rect(rx + rw, ry, bar_w, bar_h, fg_rgb)
        for cx, cy, ch in box.children:
            draw_2d(x + cx, yb + cy, ch, fg_rgb, theme)
        return

    if k == 'int':
        sw, top_off, ih = box.data
        feui._draw_integral_sign(x, yb + top_off, sw, ih, fg_rgb)
        for cx, cy, ch in box.children:
            draw_2d(x + cx, yb + cy, ch, fg_rgb, theme)
        return

    if k == 'sum':
        sx, top_off, sw, sh = box.data
        _draw_sigma_sign(x + sx, yb + top_off, sw, sh, fg_rgb)
        for cx, cy, ch in box.children:
            draw_2d(x + cx, yb + cy, ch, fg_rgb, theme)
        return

    if k == 'mat':
        bw, top_off, th = box.data
        _draw_tall_bracket(x, yb + top_off, bw, th, True, fg_rgb)
        _draw_tall_bracket(x + box.w - bw, yb + top_off, bw, th, False, fg_rgb)
        for cx, cy, ch in box.children:
            draw_2d(x + cx, yb + cy, ch, fg_rgb, theme)
        return

    # Generic container (row, pow, sub, etc.)
    for cx, cy, ch in box.children:
        draw_2d(x + cx, yb + cy, ch, fg_rgb, theme)

def draw_2d_top(x, y_top, box, fg_rgb, theme=None):
    """Draw a laid-out MathBox (or raw spec2d) with top-left at (x, y_top)."""
    if isinstance(box, tuple):
        box = layout_2d(box)
    if box is None:
        return
    draw_2d(x, int(y_top) + box.ascent, box, fg_rgb, theme=theme)

def fit_layout_2d(spec, max_w, pref='md', max_h=80):
    try:
        b, sz = layout_2d_fit(spec, max_w, max_h, preferred=pref)
        return b, sz, b.w, b.h
    except Exception:
        pass
    try:
        b = layout_2d(spec, pref)
        return b, pref, b.w, b.h
    except Exception:
        return None, 'sm', 0, 12

def draw_spec2d_top(spec, x, y, max_w, fg, th, pref_size='md', align='left', max_h=80):
    b, _, w, h = fit_layout_2d(spec, max_w, pref_size, max_h)
    if b is None:
        return 0, 12
    dx = x + (max_w - w) // 2 if align == 'center' else (x + max_w - w if align == 'right' else x)
    if dx < 2:
        dx = 2
    try:
        draw_2d_top(dx, y, b, fg, th)
    except Exception:
        pass
    return w, h

