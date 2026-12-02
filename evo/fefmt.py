# fefmt.py - Symbolic string, decimal & 2D textbook spec formatter (lazy-loaded)
import math
from fecore import (
    Int, Flt, Pow, HALF, UNDEF, igcd, is_num, is_exact_num, is_one, is_neg_num, is_inf,
    num_as_rat, mk_neg, _format_float, _num_neg,
)


def exact_sci_parts(num, den=1):
    if num == 0:
        return ('0', 0)
    neg = (num < 0) ^ (den < 0)
    num, den = abs(num), abs(den)
    g = igcd(num, den)
    num //= g
    den //= g
    c2 = c5 = 0
    while (den & 1) == 0:
        den >>= 1
        c2 += 1
    while den % 5 == 0:
        den //= 5
        c5 += 1
    if den != 1:
        return None
    k = c2 if c2 > c5 else c5
    if k > c2:
        num *= 1 << (k - c2)
    elif k > c5:
        num *= 5 ** (k - c5)
    s = str(num)
    e10 = len(s) - 1 - k
    st = s.rstrip('0')
    if len(st) > 12:
        return None
    m = st if len(st) == 1 else st[0] + '.' + st[1:]
    return (('-' + m) if neg else m, e10)


def _split_num_den(e):
    if e.tag == 'rat':
        return (-1, [Int(-e.p)], [Int(e.q)]) if e.p < 0 else (1, [Int(e.p)], [Int(e.q)])
    if e.tag == 'pow' and is_exact_num(e.exp) and is_neg_num(e.exp):
        pe = _num_neg(e.exp)
        return (1, [], [e.base if is_one(pe) else Pow(e.base, pe)])
    if e.tag == 'mul':
        sgn, num, den = 1, [], []
        for f in e.factors:
            ft = f.tag
            if ft == 'int':
                if f.v < 0: sgn = -sgn
                if abs(f.v) != 1: num.append(Int(abs(f.v)))
            elif ft == 'rat':
                p = f.p
                if p < 0: sgn, p = -sgn, -p
                if p != 1: num.append(Int(p))
                if f.q != 1: den.append(Int(f.q))
            elif ft == 'flt':
                if f.v < 0: sgn = -sgn
                if abs(f.v) != 1.0: num.append(Flt(abs(f.v)))
            elif ft == 'pow' and is_exact_num(f.exp) and is_neg_num(f.exp):
                pe = _num_neg(f.exp)
                den.append(f.base if is_one(pe) else Pow(f.base, pe))
            else:
                num.append(f)
        return (sgn, num, den)
    return (1, [e], [])


def _is_neg_expr(e):
    return is_neg_num(e) if is_num(e) else (e.tag == 'mul' and is_num(e.factors[0]) and is_neg_num(e.factors[0]))


def _format_mul_list(items):
    if not items: return '1'
    parts = []
    for i, f in enumerate(items):
        s = ('(' + to_str(f) + ')') if f.tag in ('add', 'rel', 'rat') else to_str(f)
        if i > 0:
            pr = items[i - 1]
            omit = ((pr.tag == 'int' and ((f.tag == 'sym' and len(f.name) == 1) or
                     (f.tag == 'pow' and f.base.tag == 'sym' and len(f.base.name) == 1)))
                    or (pr.tag in ('add', 'rel') and f.tag in ('add', 'rel'))
                    or (pr.tag == 'pow' and pr.base.tag == 'add' and (f.tag == 'add' or (f.tag == 'pow' and f.base.tag == 'add'))))
            parts.append(s if omit else '*' + s)
        else:
            parts.append(s)
    return ''.join(parts)


def to_str(e, plus_c=False):
    s = _to_str_core(e)
    return s + ' + C' if plus_c else s


def _to_str_core(e):
    t = e.tag
    if t == 'int': return str(e.v)
    if t == 'rat': return str(e.p) + '/' + str(e.q)
    if t == 'flt': return _format_float(e.v, 6) or str(e.v)
    if t == 'sym': return e.name
    if t == 'str': return e.text
    if t == 'add':
        out = [_to_str_core(e.terms[0])]
        for x in e.terms[1:]:
            out.append((' - ' + _to_str_core(mk_neg(x))) if _is_neg_expr(x) else (' + ' + _to_str_core(x)))
        return ''.join(out)
    if t == 'mul':
        sgn, num, den = _split_num_den(e)
        pre = '-' if sgn < 0 else ''
        if not den: return pre + _format_mul_list(num)
        ns = ('(' + _to_str_core(num[0]) + ')') if (len(num) == 1 and num[0].tag == 'add') else (_format_mul_list(num) if num else '1')
        if len(den) == 1:
            d0 = den[0]
            ds = ('(' + _to_str_core(d0) + ')') if d0.tag in ('add', 'mul', 'rat') else _to_str_core(d0)
        else:
            ds = '(' + _format_mul_list(den) + ')'
        return pre + ns + '/' + ds
    if t == 'pow':
        if e.exp == HALF: return 'sqrt(' + _to_str_core(e.base) + ')'
        if is_exact_num(e.exp) and is_neg_num(e.exp):
            pe = _num_neg(e.exp)
            d = e.base if is_one(pe) else Pow(e.base, pe)
            ds = _to_str_core(d)
            return '1/' + (('(' + ds + ')') if d.tag in ('add', 'mul', 'rat') else ds)
        bs = _to_str_core(e.base)
        if e.base.tag in ('add', 'mul', 'pow', 'rat') or is_neg_num(e.base): bs = '(' + bs + ')'
        es = _to_str_core(e.exp)
        if e.exp.tag in ('add', 'mul', 'pow', 'rat') or is_neg_num(e.exp): es = '(' + es + ')'
        return bs + '^' + es
    if t == 'call':
        nm, a = e.name, e.args
        if nm == 'logb' and len(a) == 2: return 'log(' + _to_str_core(a[0]) + ', ' + _to_str_core(a[1]) + ')'
        if nm == 'abs' and len(a) == 1: return '|' + _to_str_core(a[0]) + '|'
        if nm == 'fact' and len(a) == 1:
            s = _to_str_core(a[0])
            return ('(' + s + ')!') if a[0].tag in ('add', 'mul', 'pow', 'rat') else s + '!'
        if nm == 'and': return ' and '.join(_to_str_core(x) for x in a)
        if nm == 'union': return ' U '.join(_to_str_core(x) for x in a)
        if nm == 'interval' and len(a) == 4:
            lb = '[' if (a[2].tag == 'int' and a[2].v == 1) else '('
            rb = ']' if (a[3].tag == 'int' and a[3].v == 1) else ')'
            return lb + _to_str_core(a[0]) + ', ' + _to_str_core(a[1]) + rb
        if nm == 'assign' and len(a) == 2: return _to_str_core(a[0]) + ' := ' + _to_str_core(a[1])
        return nm + '(' + ', '.join(_to_str_core(x) for x in a) + ')'
    if t == 'rel': return _to_str_core(e.lhs) + ' ' + e.op + ' ' + _to_str_core(e.rhs)
    if t in ('lst', 'vec'): return '[' + ', '.join(_to_str_core(x) for x in e.items) + ']'
    if t == 'set': return '{' + ', '.join(_to_str_core(x) for x in e.items) + '}'
    if t == 'mat': return '[' + ', '.join('[' + ', '.join(_to_str_core(c) for c in r) + ']' for r in e.rows) + ']'
    return str(e)


def approx_str(e, digits=6, angle_mode='rad'):
    if e.tag in ('rel', 'lst', 'vec', 'set', 'mat', 'str') or e == UNDEF or is_inf(e):
        return None
    if e.tag == 'int' and abs(e.v) >= 10 ** 300:
        sp = exact_sci_parts(e.v, 1)
        if sp is not None: return sp[0] + 'e' + str(sp[1])
        s = str(abs(e.v))
        m = (s[0] + '.' + s[1:digits]).rstrip('0').rstrip('.')
        return ('-' if e.v < 0 else '') + m + 'e' + str(len(s) - 1)
    if e.tag == 'int':
        return _format_float(float(e.v), digits)
    if e.tag == 'rat':
        return _format_float(e.p / e.q, digits)
    if e.tag == 'flt':
        return _format_float(e.v, digits)
    import febase
    v = febase.eval_complex(e, None, angle_mode)
    if v is None: return None
    if isinstance(v, complex):
        re, im = v.real, v.imag
        if abs(im) < 1e-12 * max(1.0, abs(re)): return _format_float(re, digits)
        rs, ims = _format_float(re, digits), _format_float(abs(im), digits)
        if rs is None or ims is None: return None
        is_part = ('' if ims == '1' else ims) + 'i'
        if abs(re) < 1e-12 * max(1.0, abs(im)): return ('-' if im < 0 else '') + is_part
        return rs + (' - ' if im < 0 else ' + ') + is_part
    return _format_float(v, digits)


_SYM_2D = {'pi': '\u03c0', 'theta': '\u03b8', 'oo': '\u221e'}
_REL_2D = {'=': '=', '<': '<', '>': '>', '<=': '\u2264', '>=': '\u2265', '!=': '\u2260'}


def _sym_2d(name):
    if name in _SYM_2D: return ('sym', _SYM_2D[name])
    if name.endswith("'"):
        base = name.rstrip("'")
        return ('row', [('sym', base), ('sym', '\u2032' * (len(name) - len(base)))])
    if '_' in name:
        p = name.split('_', 1)
        if p[0] and p[1]:
            return ('sub', ('sym', p[0]), ('num', p[1]) if p[1].isdigit() else ('sym', p[1]))
    return ('sym', name)


def _mul_list_2d(items):
    if not items: return ('num', '1')
    if len(items) == 1:
        f = items[0]
        return ('paren', to_2d(f)) if f.tag == 'add' else to_2d(f)
    row = []
    for i, f in enumerate(items):
        sp = ('paren', to_2d(f)) if f.tag in ('add', 'rel', 'rat') else to_2d(f)
        if i > 0:
            pr = items[i - 1]
            if ((is_num(pr) and is_num(f)) or (f.tag == 'pow' and is_num(f.base) and f.exp != HALF)
                    or (pr.tag == 'pow' and is_num(pr.base) and f.tag in ('int', 'flt'))
                    or (pr.tag == 'call' and f.tag == 'call')):
                row.append(('op', '\u00b7'))
        row.append(sp)
    return ('row', row)


def to_2d(e, plus_c=False):
    sp = _to_2d_core(e)
    if plus_c:
        return ('row', (list(sp[1]) if sp[0] == 'row' else [sp]) + [('op', '+'), ('sym', 'C')])
    return sp


def _to_2d_core(e):
    t = e.tag
    if t == 'int':
        return ('row', [('op', '\u2212'), ('num', str(-e.v))]) if e.v < 0 else ('num', str(e.v))
    if t == 'rat':
        fr = ('frac', ('num', str(abs(e.p))), ('num', str(e.q)))
        return ('row', [('op', '\u2212'), fr]) if e.p < 0 else fr
    if t == 'flt':
        s = _format_float(e.v, 6) or str(e.v)
        return ('row', [('op', '\u2212'), ('num', s[1:])]) if s.startswith('-') else ('num', s)
    if t == 'sym': return _sym_2d(e.name)
    if t == 'str': return ('sym', e.text)
    if t == 'add':
        row = [_to_2d_core(e.terms[0])]
        for x in e.terms[1:]:
            if _is_neg_expr(x): row.extend([('op', '\u2212'), _to_2d_core(mk_neg(x))])
            else: row.extend([('op', '+'), _to_2d_core(x)])
        return ('row', row)
    if t == 'mul':
        sgn, num, den = _split_num_den(e)
        if not den:
            body = _mul_list_2d(num)
            if sgn < 0:
                return ('row', [('op', '\u2212')] + (list(body[1]) if body[0] == 'row' else [body]))
            return body
        nsp = ('num', '1') if not num else (_to_2d_core(num[0]) if (len(num) == 1 and num[0].tag == 'add') else _mul_list_2d(num))
        dsp = _to_2d_core(den[0]) if (len(den) == 1 and den[0].tag == 'add') else _mul_list_2d(den)
        fr = ('frac', nsp, dsp)
        return ('row', [('op', '\u2212'), fr]) if sgn < 0 else fr
    if t == 'pow':
        if e.exp == HALF: return ('sqrt', _to_2d_core(e.base), None)
        if e.exp.tag == 'rat' and e.exp.p == 1 and e.exp.q >= 3:
            return ('sqrt', _to_2d_core(e.base), ('num', str(e.exp.q)))
        if is_exact_num(e.exp) and is_neg_num(e.exp):
            pe = _num_neg(e.exp)
            return ('frac', ('num', '1'), _to_2d_core(e.base if is_one(pe) else Pow(e.base, pe)))
        bs = _to_2d_core(e.base)
        if e.base.tag in ('add', 'mul', 'pow', 'rat') or is_neg_num(e.base): bs = ('paren', bs)
        return ('pow', bs, _to_2d_core(e.exp))
    if t == 'call':
        nm, a = e.name, e.args
        if nm == 'abs' and len(a) == 1: return ('abs', _to_2d_core(a[0]))
        if nm == 'logb' and len(a) == 2: return ('logb', _to_2d_core(a[1]), _to_2d_core(a[0]))
        if nm == 'integrate' and len(a) >= 2:
            return ('int', _to_2d_core(a[0]), _to_2d_core(a[1]), _to_2d_core(a[2]) if len(a) >= 4 else None, _to_2d_core(a[3]) if len(a) >= 4 else None)
        if nm == 'sum' and len(a) == 4:
            return ('sum', _to_2d_core(a[0]), _to_2d_core(a[1]), _to_2d_core(a[2]), _to_2d_core(a[3]))
        if nm == 'limit' and len(a) >= 3:
            return ('lim', _to_2d_core(a[0]), _to_2d_core(a[1]), _to_2d_core(a[2]), a[3].text if (len(a) >= 4 and a[3].tag == 'str') else None)
        if nm == 'diff' and len(a) >= 2:
            return ('deriv', _to_2d_core(a[0]), _to_2d_core(a[1]), a[2].v if (len(a) >= 3 and a[2].tag == 'int') else 1)
        if nm == 'fact' and len(a) == 1:
            asp = ('paren', _to_2d_core(a[0])) if a[0].tag in ('add', 'mul', 'pow', 'rat') else _to_2d_core(a[0])
            return ('row', [asp, ('op', '!')])
        if nm in ('and', 'union'):
            sep = ('op', ' and ') if nm == 'and' else ('op', ' \u222a ')
            row = []
            for i, x in enumerate(a):
                if i: row.append(sep)
                row.append(_to_2d_core(x))
            return ('row', row)
        if nm == 'interval' and len(a) == 4:
            lb = '[' if (a[2].tag == 'int' and a[2].v == 1) else '('
            rb = ']' if (a[3].tag == 'int' and a[3].v == 1) else ')'
            return ('row', [('op', lb), _to_2d_core(a[0]), ('op', ', '), _to_2d_core(a[1]), ('op', rb)])
        if nm == 'assign' and len(a) == 2:
            return ('row', [_to_2d_core(a[0]), ('op', ' := '), _to_2d_core(a[1])])
        ir = []
        for i, x in enumerate(a):
            if i: ir.append(('op', ', '))
            ir.append(_to_2d_core(x))
        return ('row', [('sym', nm), ('paren', ir[0] if len(ir) == 1 else ('row', ir))])
    if t == 'rel':
        return ('row', [_to_2d_core(e.lhs), ('op', _REL_2D.get(e.op, e.op)), _to_2d_core(e.rhs)])
    if t in ('lst', 'vec', 'set'):
        lb, rb = ('{', '}') if t == 'set' else ('[', ']')
        row = [('op', lb)]
        for i, x in enumerate(e.items):
            if i: row.append(('op', ', '))
            row.append(_to_2d_core(x))
        row.append(('op', rb))
        return ('row', row)
    if t == 'mat':
        return ('mat', [[_to_2d_core(c) for c in r] for r in e.rows])
    return ('sym', str(e))


def fsci(e, us):
    if not us or not is_exact_num(e): return None
    sp = exact_sci_parts(*num_as_rat(e))
    if sp is None or abs(sp[1]) < 15: return None
    m, e10 = sp; es = str(e10) if e10 >= 0 else '(' + str(e10) + ')'
    if m == '1': return ('10^' + es, ('pow', ('num', '10'), ('num', str(e10))))
    if m == '-1': return ('-10^' + es, ('row', [('op', '\u2212'), ('pow', ('num', '10'), ('num', str(e10)))]))
    msp = ('row', [('op', '\u2212'), ('num', m[1:])]) if m.startswith('-') else ('num', m)
    return (m + '*10^' + es, ('row', [msp, ('op', '\u00d7'), ('pow', ('num', '10'), ('num', str(e10)))]))
