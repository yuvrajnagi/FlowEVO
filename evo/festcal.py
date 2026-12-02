# festcal.py - FlowEvo Derivative, Integral, Limit, Sum & Taylor Steps (lazy-loaded)
import math
import festep as _fs
from festep import (
    _FUNCS, _MPoly, _ceval, _eval_num_str, _fnum, _no, _norm, _ok,
    _ppoly, _qd, _qstr, _split, _st, _subv, _unpar,
)

def factor_steps(expr_str):
    return _fs.factor_steps(expr_str)

# =========================================================================
# 5. CALCULUS: DERIVATIVES, INTEGRALS & LIMITS
# =========================================================================

def _pcast(text):
    s = _norm(text).strip()
    if not s:
        return None
    toks, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if c.isspace():
            i += 1
        elif c.isdigit() or (c == '.' and i + 1 < n and s[i + 1].isdigit()):
            j = i + 1
            while j < n and (s[j].isdigit() or s[j] == '.'):
                j += 1
            toks.append(('N', s[i:j]))
            i = j
        elif c.isalpha():
            j = i + 1
            while j < n and (s[j].isalnum() or s[j] == '_'):
                j += 1
            toks.append(('I', s[i:j]))
            i = j
        elif c in '+-*/^(),':
            toks.append((c, c))
            i += 1
        else:
            return None
    ft = []
    for k, tk in enumerate(toks):
        ft.append(tk)
        if k + 1 < len(toks):
            a, av = tk
            b = toks[k + 1][0]
            if (a in ('N', ')') and b in ('I', '(')) or (a == ')' and b == 'N') or (a == 'I' and av not in _FUNCS and b in ('I', '(')):
                ft.append(('*', '*'))
    pos, L = [0], len(ft)
    pk = lambda: ft[pos[0]] if pos[0] < L else ('EOF', None)

    def eat(t=None):
        tk = pk()
        if t is not None and tk[0] != t:
            raise ValueError()
        pos[0] += 1
        return tk

    def pa():
        lf = pm()
        while pk()[0] in '+-':
            op = eat()[0]
            lf = (op, lf, pm())
        return lf

    def pm():
        lf = pu()
        while pk()[0] in '*/':
            op = eat()[0]
            lf = (op, lf, pu())
        return lf

    def pu():
        if pk()[0] == '-':
            eat('-')
            return ('neg', pu())
        if pk()[0] == '+':
            eat('+')
            return pu()
        return pp()

    def pp():
        b = pat()
        if pk()[0] == '^':
            eat('^')
            return ('^', b, pu())
        return b

    def pat():
        tk = pk()
        if tk[0] == 'N':
            eat('N')
            return ('num', tk[1])
        if tk[0] == 'I':
            nm = eat('I')[1]
            if pk()[0] == '(':
                eat('(')
                a = [pa()]
                while pk()[0] == ',':
                    eat(',')
                    a.append(pa())
                eat(')')
                return ('call', nm, a)
            return ('sym', nm)
        if tk[0] == '(':
            eat('(')
            e = pa()
            eat(')')
            return e
        raise ValueError()

    try:
        r = pa()
        return r if pos[0] == L else None
    except Exception:
        return None


def _ahas(nd, v):
    t = nd[0]
    if t == 'num':
        return False
    if t == 'sym':
        return nd[1] == v
    if t == 'neg':
        return _ahas(nd[1], v)
    if t == 'call':
        return any(_ahas(a, v) for a in nd[2])
    return _ahas(nd[1], v) or _ahas(nd[2], v)


def _astr(nd, pr=0):
    t = nd[0]
    if t in ('num', 'sym'):
        return nd[1]
    if t == 'neg':
        s = '-' + _astr(nd[1], 3)
        return '(' + s + ')' if pr > 2 else s
    if t == 'call':
        return '%s(%s)' % (nd[1], ', '.join(_astr(a, 0) for a in nd[2]))
    if t in '+-':
        s = '%s %s %s' % (_astr(nd[1], 1), t, _astr(nd[2], 2 if t == '-' else 1))
        return '(' + s + ')' if pr > 1 else s
    if t in '*/':
        s = '%s%s%s' % (_astr(nd[1], 2), t, _astr(nd[2], 3 if t == '/' else 2))
        return '(' + s + ')' if pr > 2 else s
    if t == '^':
        s = '%s^%s' % (_astr(nd[1], 4), _astr(nd[2], 3))
        return '(' + s + ')' if pr > 3 else s
    return str(nd)


def _simp(s, am='rad'):
    t = s.strip()
    if not t or not any(c in t for c in '+-*/^'):
        return s
    i = t.find('(')
    if i > 0 and t.count('(') == 1 and t.endswith(')') and t[:i].lstrip('-').isalnum() and t[i + 1:-1].isalnum():
        return s
    return _ceval('simplify(%s)' % s, am) or s


_DTAB = {
    'sin': ('cos(%s)', "d/du sin(u)=cos(u)"), 'cos': ('-sin(%s)', "d/du cos(u)=-sin(u)"),
    'tan': ('sec(%s)^2', "d/du tan(u)=sec(u)^2"), 'csc': ('-csc(%s)*cot(%s)', "d/du csc(u)=-csc*cot"),
    'sec': ('sec(%s)*tan(%s)', "d/du sec(u)=sec*tan"), 'cot': ('-csc(%s)^2', "d/du cot(u)=-csc^2"),
    'exp': ('e^(%s)', "d/du e^u=e^u"), 'ln': ('1/(%s)', "d/du ln(u)=1/u"),
    'sqrt': ('1/(2*sqrt(%s))', "d/du sqrt(u)=1/(2*sqrt(u))"),
    'asin': ('1/sqrt(1-(%s)^2)', "d/du arcsin(u)"), 'arcsin': ('1/sqrt(1-(%s)^2)', "d/du arcsin(u)"),
    'acos': ('-1/sqrt(1-(%s)^2)', "d/du arccos(u)"), 'arccos': ('-1/sqrt(1-(%s)^2)', "d/du arccos(u)"),
    'atan': ('1/(1+(%s)^2)', "d/du arctan(u)"), 'arctan': ('1/(1+(%s)^2)', "d/du arctan(u)"),
}


def _dnode(nd, v):
    o = _astr(nd)
    if not _ahas(nd, v):
        return '0', [_st('Constant rule', 'Derivative of constant is 0', 'diff(%s, %s)' % (o, v), '0')]
    t = nd[0]
    if t == 'sym':
        return '1', [_st('Identity rule', 'd/d%s(%s) = 1' % (v, v), 'diff(%s, %s)' % (v, v), '1')]
    if t == 'neg':
        dr, ds = _dnode(nd[1], v)
        r = dr[1:] if dr.startswith('-') else ('-(' + dr + ')' if ('+' in dr or '-' in dr[1:]) else '-' + dr)
        return r, [_st('Constant multiple rule', 'Factor out -1', 'diff(%s, %s)' % (o, v), r, ds)]
    if t in '+-':
        d1, s1 = _dnode(nd[1], v)
        d2, s2 = _dnode(nd[2], v)
        cb = (d2 if t == '+' else (d2[1:] if d2.startswith('-') else '-' + d2)) if d1 == '0' else (d1 if d2 == '0' else '%s %s %s' % (d1, t, ('(' + d2 + ')') if (t == '-' and ('+' in d2 or '-' in d2[1:])) else d2))
        return cb, [_st('Sum rule' if t == '+' else 'Difference rule', 'Differentiate term by term', 'diff(%s, %s)' % (o, v), cb, s1 + s2)]
    if t == '*':
        u, w = nd[1], nd[2]
        if not _ahas(u, v):
            dw, sw = _dnode(w, v)
            us = _astr(u, 2)
            r = _simp('0' if dw == '0' else (us if dw == '1' else '%s*(%s)' % (us, dw)))
            return r, [_st('Constant multiple rule', 'Pull constant %s outside' % us, 'diff(%s, %s)' % (o, v), r, sw)]
        if not _ahas(w, v):
            du, su = _dnode(u, v)
            ws = _astr(w, 2)
            r = _simp('0' if du == '0' else (ws if du == '1' else '(%s)*%s' % (du, ws)))
            return r, [_st('Constant multiple rule', 'Pull constant %s outside' % ws, 'diff(%s, %s)' % (o, v), r, su)]
        du, su = _dnode(u, v)
        dw, sw = _dnode(w, v)
        raw = '(%s)*(%s) + (%s)*(%s)' % (du, _astr(w, 2), _astr(u, 2), dw)
        r = _simp(raw)
        st = [_st('Product rule', "(u*v)' = u'*v + u*v'", 'diff(%s, %s)' % (o, v), raw, su + sw)]
        if r != raw:
            st.append(_st('Simplify', 'Combine terms', raw, r))
        return r, st
    if t == '/':
        u, w = nd[1], nd[2]
        if not _ahas(w, v):
            du, su = _dnode(u, v)
            ws = _astr(w, 3)
            r = _simp('(%s)/(%s)' % (du, ws))
            return r, [_st('Constant multiple rule', 'Pull 1/%s outside' % ws, 'diff(%s, %s)' % (o, v), r, su)]
        du, su = _dnode(u, v)
        dw, sw = _dnode(w, v)
        us, ws = _astr(u, 2), _astr(w, 2)
        raw = '((%s)*(%s) - (%s)*(%s))/(%s)^2' % (du, ws, us, dw, ws)
        r = _simp(raw)
        st = [_st('Quotient rule', "(u/v)' = (u'*v - u*v')/v^2", 'diff(%s, %s)' % (o, v), raw, su + sw)]
        if r != raw:
            st.append(_st('Simplify', 'Simplify quotient', raw, r))
        return r, st
    if t == '^':
        b, e = nd[1], nd[2]
        hb, he = _ahas(b, v), _ahas(e, v)
        bs, es = _astr(b, 3), _astr(e, 3)
        if hb and not he:
            ev = _eval_num_str(es)
            nm1 = _fnum(ev - 1.0) if ev is not None else '(%s-1)' % es
            pw = '1' if nm1 == '0' else (bs if nm1 == '1' else '%s^%s' % (bs, nm1))
            out = es if pw == '1' else '%s*%s' % (es, pw)
            if b == ('sym', v):
                r = _simp(out)
                return r, [_st('Power rule', 'd/d%s(%s^n) = n*%s^(n-1)' % (v, v, v), 'diff(%s, %s)' % (o, v), r)]
            db, sb = _dnode(b, v)
            raw = '(%s)*(%s)' % (out, db)
            r = _simp(raw)
            st = [_st('Chain rule', 'Power rule with u = ' + bs, 'diff(%s, %s)' % (o, v), raw, sb)]
            if r != raw:
                st.append(_st('Simplify', 'Simplify product', raw, r))
            return r, st
        if not hb and he:
            de, se = _dnode(e, v)
            lp = '' if bs == 'e' else '*ln(%s)' % bs
            r = _simp('%s%s' % (o, lp) if de == '1' else '%s%s*(%s)' % (o, lp, de))
            return r, [_st('Exponential rule' if e == ('sym', v) else 'Chain rule', 'd/d%s(%s^u)' % (v, bs), 'diff(%s, %s)' % (o, v), r, [] if e == ('sym', v) else se)]
        du, su = _dnode(b, v)
        dv, sv = _dnode(e, v)
        r = _simp('(%s)*((%s)*ln(%s) + (%s)*(%s)/(%s))' % (o, dv, bs, es, du, bs))
        return r, [_st('Logarithmic differentiation', 'Rewrite u^v = e^(v*ln(u))', 'diff(%s, %s)' % (o, v), r, su + sv)]
    if t == 'call':
        fn, args = nd[1].lower(), nd[2]
        u = args[0]
        us = _astr(u)
        if fn == 'log':
            bs = _astr(args[1]) if len(args) > 1 else '10'
            out, ds = '1/((%s)*ln(%s))' % (us, bs), 'd/du log_%s(u)' % bs
        elif fn in _DTAB:
            pt, ds = _DTAB[fn]
            out = pt % (us, us) if pt.count('%s') == 2 else pt % us
        else:
            return (_ceval('diff(%s, %s)' % (o, v)) or o), []
        if u == ('sym', v):
            r = _simp(out)
            return r, [_st('Known derivative', ds, 'diff(%s, %s)' % (o, v), r)]
        du, su = _dnode(u, v)
        raw = '(%s)*(%s)' % (out, du)
        r = _simp(raw)
        st = [_st('Chain rule', '%s with u = %s' % (ds, us), 'diff(%s, %s)' % (o, v), raw, su)]
        if r != raw:
            st.append(_st('Simplify', 'Multiply outer and inner derivatives', raw, r))
        return r, st
    return '0', []


def deriv_steps(ex, v='x', order=1, am='rad'):
    cur, st = ex, []
    prob = 'diff(%s, %s)' % (ex, v) if order == 1 else 'diff(%s, %s, %d)' % (ex, v, order)
    for k in range(1, order + 1):
        ast = _pcast(cur)
        if ast is None:
            return _no('Derivative', prob)
        r, sk = _dnode(ast, v)
        if order > 1:
            st.append(_st('Derivative #%d' % k, 'Differentiate wrt ' + v, 'diff(%s, %s)' % (cur, v), r, sk))
        else:
            st.extend(sk)
        cur = r
    cr = _ceval(prob, am)
    return _ok('Derivative', prob, cr if (cr and 'diff(' not in cr) else cur, st, ['Differentiation Rules'])


def _indef_steps(ex, v='x', am='rad'):
    s = _norm(ex).strip()
    sc = s.replace(' ', '')
    prob = 'integrate(%s, %s)' % (s, v)

    # 1) Integration by Parts (LIATE)
    ibp = (
        ('x*sin(x)', 'x', 'sin(x)*dx', 'dx', '-cos(x)', '-cos(x)', '-x*cos(x) + sin(x)'),
        ('x*cos(x)', 'x', 'cos(x)*dx', 'dx', 'sin(x)', 'sin(x)', 'x*sin(x) + cos(x)'),
        ('x*e^x', 'x', 'e^x*dx', 'dx', 'e^x', 'e^x', '(x - 1)*e^x'),
        ('x*exp(x)', 'x', 'e^x*dx', 'dx', 'e^x', 'e^x', '(x - 1)*e^x'),
        ('ln(x)', 'ln(x)', 'dx', '(1/x)*dx', 'x', '1', 'x*ln(x) - x'),
        ('x*ln(x)', 'ln(x)', 'x*dx', '(1/x)*dx', 'x^2/2', 'x/2', '(x^2/2)*ln(x) - x^2/4'),
        ('arctan(x)', 'arctan(x)', 'dx', '1/(1+x^2)*dx', 'x', 'x/(1+x^2)', 'x*arctan(x) - ln(1+x^2)/2'),
        ('atan(x)', 'arctan(x)', 'dx', '1/(1+x^2)*dx', 'x', 'x/(1+x^2)', 'x*arctan(x) - ln(1+x^2)/2'),
        ('arcsin(x)', 'arcsin(x)', 'dx', '1/sqrt(1-x^2)*dx', 'x', 'x/sqrt(1-x^2)', 'x*arcsin(x) + sqrt(1-x^2)'),
        ('x^2*e^x', 'x^2', 'e^x*dx', '2*x*dx', 'e^x', '2*x*e^x', '(x^2 - 2*x + 2)*e^x'),
        ('x^2*sin(x)', 'x^2', 'sin(x)*dx', '2*x*dx', '-cos(x)', '-2*x*cos(x)', '(2 - x^2)*cos(x) + 2*x*sin(x)'),
        ('x^2*cos(x)', 'x^2', 'cos(x)*dx', '2*x*dx', 'sin(x)', '2*x*sin(x)', '(x^2 - 2)*sin(x) + 2*x*cos(x)'),
        ('e^x*sin(x)', 'sin(x)', 'e^x*dx', 'cos(x)*dx', 'e^x', 'e^x*cos(x)', 'e^x*(sin(x) - cos(x))/2'),
        ('e^x*cos(x)', 'cos(x)', 'e^x*dx', '-sin(x)*dx', 'e^x', '-e^x*sin(x)', 'e^x*(sin(x) + cos(x))/2'),
        ('sec(x)^3', 'sec(x)', 'sec(x)^2*dx', 'sec(x)*tan(x)*dx', 'tan(x)', 'sec(x)*tan(x)^2', '(sec(x)*tan(x) + ln(abs(sec(x)+tan(x))))/2'),
    )
    scx = sc if v == 'x' else _subv(sc, v, 'x').replace('(', '').replace(')', '')
    for pt, u, dv, du, vv, vdu, ant in ibp:
        if scx == pt:
            if v != 'x':
                u, dv, du, vv, vdu, ant = [_subv(z, 'x', v) for z in (u, dv, du, vv, vdu, ant)]
            return ant, [
                _st('Integration by parts (LIATE)', 'u = %s, dv = %s => du = %s, v = %s' % (u, dv, du, vv), prob, 'u=%s, dv=%s, du=%s, v=%s' % (u, dv, du, vv)),
                _st('Apply u*v - int(v*du)', 'Substitute into IBP formula', None, '(%s)*(%s) - integrate(%s, %s)' % (u, vv, vdu, v)),
                _st('Evaluate remaining integral', 'Finish antiderivative', None, ant + ' + C'),
            ]

    # 2) Trig powers & Trig sub
    trig_id = {
        'sin(%s)^2' % v: ('Half-angle identity', 'sin^2 = (1-cos(2%s))/2' % v, '%s/2 - sin(2*%s)/4' % (v, v)),
        'cos(%s)^2' % v: ('Half-angle identity', 'cos^2 = (1+cos(2%s))/2' % v, '%s/2 + sin(2*%s)/4' % (v, v)),
        'tan(%s)^2' % v: ('Pythagorean identity', 'tan^2 = sec^2 - 1', 'tan(%s) - %s' % (v, v)),
    }
    if sc in trig_id:
        rl, ds, ant = trig_id[sc]
        return ant, [_st(rl, ds, prob, ant + ' + C')]
    if sc.startswith('sqrt(') and sc.endswith(')') and '%s^2' % v in sc:
        rad = sc[5:-1]
        rp = _ppoly(rad)
        if rp is not None and rp.tdeg() == 2 and rp.vars() == [v]:
            c2, c1, c0 = rp.terms.get(((v, 2),), (0, 1)), rp.terms.get(((v, 1),), (0, 1)), rp.terms.get((), (0, 1))
            if c1[0] == 0 and c2 == (-1, 1) and c0[0] > 0:
                as_ = _fnum(math.sqrt(c0[0] / c0[1]))
                ant = '(%s/2)*sqrt(%s) + (%s/2)*arcsin(%s/%s)' % (v, rad, _qstr(c0), v, as_)
                return ant, [
                    _st('Trigonometric substitution', 'Let %s = %s*sin(t)' % (v, as_), prob, 'integrate(%s*cos(t)^2, t)' % _qstr(c0)),
                    _st('Back-substitute', 'Use right triangle for t', None, ant + ' + C'),
                ]

    # 3) Partial Fractions
    sp = _split(s, '/')
    if len(sp) == 2:
        Np, Dp = _ppoly(sp[0]), _ppoly(sp[1])
        if Np is not None and Dp is not None and Dp.vars() == [v] and Dp.tdeg() == 2 and Np.tdeg() < 2:
            a, b, c = Dp.terms.get(((v, 2),), (0, 1)), Dp.terms.get(((v, 1),), (0, 1)), Dp.terms.get((), (0, 1))
            fa, fb, fc = a[0] / a[1], b[0] / b[1], c[0] / c[1]
            D = fb * fb - 4 * fa * fc
            if D > 1e-9:
                sd = math.sqrt(D)
                r1, r2 = (-fb - sd) / (2 * fa), (-fb + sd) / (2 * fa)
                n1, n2 = _eval_num_str(sp[0], {v: r1}), _eval_num_str(sp[0], {v: r2})
                if n1 is not None and n2 is not None:
                    Ac, Bc = n1 / (fa * (r1 - r2)), n2 / (fa * (r2 - r1))
                    As, Bs = _fnum(Ac), _fnum(Bc)
                    f1 = v if abs(r1) < 1e-9 else ('%s - %s' % (v, _fnum(r1)) if r1 > 0 else '%s + %s' % (v, _fnum(-r1)))
                    f2 = v if abs(r2) < 1e-9 else ('%s - %s' % (v, _fnum(r2)) if r2 > 0 else '%s + %s' % (v, _fnum(-r2)))
                    pf = '(%s)/(%s) + (%s)/(%s)' % (As, f1, Bs, f2)
                    ant = ('%s*ln(abs(%s)) + %s*ln(abs(%s))' % (As, f1, Bs, f2)).replace('+ -', '- ')
                    return ant, [
                        _st('Factor denominator', 'Split into linear factors', Dp.to_str(), '(%s)*(%s)' % (f1, f2)),
                        _st('Partial fraction decomposition', 'A=%s, B=%s via cover-up' % (As, Bs), s, pf),
                        _st('Integrate each term', 'int(1/(x-r)) = ln|x-r|', 'integrate(%s, %s)' % (pf, v), ant + ' + C'),
                    ]
            elif abs(fb) < 1e-9 and fa > 0 and fc > 0 and Np.is_const():
                av = math.sqrt(fc / fa)
                ant = '%s*arctan(%s/%s)' % (_fnum((Np.cval()[0] / Np.cval()[1]) / (fa * av)), v, _fnum(av))
                return ant, [_st('Arctangent formula', 'int(1/(a^2+x^2))=(1/a)*arctan(x/a)', prob, ant + ' + C')]

    # 4) Polynomial / Power rule (pure exact rational math, zero CAS load)
    P = _ppoly(s)
    if P is not None and (not P.vars() or P.vars() == [v]):
        rts, subs = [], []
        for m in P.ckeys():
            q = P.terms[m]
            pw = m[0][1] if m else 0
            nq = _qd(q, (pw + 1, 1))
            tm = _MPoly({((v, pw + 1),): nq}).to_str()
            subs.append(_st('Constant rule' if pw == 0 else 'Power rule', 'int(%s^%d)' % (v, pw), 'integrate(%s, %s)' % (_MPoly({m: q}).to_str(), v), tm))
            rts.append((nq, pw + 1))
        ant = _MPoly({((v, pw),): nq for nq, pw in rts}).to_str()
        st = (subs if len(rts) == 1 else [_st('Sum and power rules', 'Integrate term by term', prob, ant, subs)]) + [_st('Add + C', 'Constant of integration', None, ant + ' + C')]
        return ant, st

    # 5) Basic known integrals
    bas = {
        '1/' + v: ('ln(abs(%s))' % v, 'Integral of 1/x'), 'sin(' + v + ')': ('-cos(%s)' % v, 'Known integral'),
        'cos(' + v + ')': ('sin(%s)' % v, 'Known integral'), 'sec(' + v + ')^2': ('tan(%s)' % v, 'Known integral'),
        'e^' + v: ('e^' + v, 'Known integral'), 'exp(' + v + ')': ('e^' + v, 'Known integral'),
        '1/(1+%s^2)' % v: ('arctan(%s)' % v, 'Arctangent formula'), '1/sqrt(1-%s^2)' % v: ('arcsin(%s)' % v, 'Arcsine formula'),
    }
    if sc in bas:
        ant, rl = bas[sc]
        return ant, [_st(rl, 'Apply standard antiderivative', prob, ant + ' + C')]

    # 6) Lazy CAS antiderivative for u-Substitution & general fallback
    ca = _ceval(prob, am)
    if ca:
        ca = ca.strip()
        if ca.endswith('+ C'):
            ca = ca[:-3].strip()
        elif ca.endswith('+C'):
            ca = ca[:-2].strip()
        if 'integrate(' in ca or 'int(' in ca:
            ca = None

    ast = _pcast(s)
    if ast is not None and ca is not None:
        cands = []
        def gather(nd):
            t = nd[0]
            if t == 'call' and nd[2]:
                if _ahas(nd[2][0], v) and nd[2][0] != ('sym', v):
                    cands.append(nd[2][0])
                for a in nd[2]:
                    gather(a)
            elif t in ('^', '/'):
                for ch in (nd[1], nd[2]):
                    if t == '^' or ch is nd[2]:
                        if _ahas(ch, v) and ch != ('sym', v):
                            cands.append(ch)
                    gather(ch)
            elif t in '+-*':
                gather(nd[1]); gather(nd[2])
            elif t == 'neg':
                gather(nd[1])
        gather(ast)
        if 'ln(%s)' % v in sc and '/' + v in sc:
            cands.insert(0, ('call', 'ln', [('sym', v)]))
        cac = ca.replace(' ', '')
        for un in cands:
            us = _astr(un)
            du, _ = _dnode(un, v)
            if du != '0' and us.replace(' ', '') in cac:
                return ca, [
                    _st('u-Substitution', 'Let u = %s, du = (%s)*d%s' % (us, du, v), prob, 'u = %s, du = (%s)*d%s' % (us, du, v)),
                    _st('Integrate in u & back-substitute', 'Replace u with ' + us, None, ca + ' + C'),
                ]
    if ca is not None:
        return ca, [_st('Evaluate antiderivative', 'Standard integration rules', prob, ca + ' + C')]
    return None, []


def integral_steps(ex, v='x', lo=None, hi=None, am='rad'):
    if lo is None or hi is None:
        prob = 'integrate(%s, %s)' % (ex, v)
        ant, st = _indef_steps(ex, v, am)
        return _ok('Indefinite Integral', prob, ant + ' + C', st, ['Antiderivative']) if ant is not None else _no('Integral', prob)
    prob = 'integrate(%s, %s, %s, %s)' % (ex, v, lo, hi)
    ant, st = _indef_steps(ex, v, am)
    if ant is None:
        return _no('Definite Integral', prob)
    ls, hs = str(lo).strip(), str(hi).strip()
    steps = [_st('Find antiderivative F(%s)' % v, 'Indefinite integral first', 'integrate(%s, %s)' % (ex, v), 'F(%s) = %s' % (v, ant), st)]
    if ls.lower() in ('-oo', 'oo', '-inf', 'inf') or hs.lower() in ('oo', '-oo', 'inf', '-inf'):
        cd = _ceval(prob, am)
        steps.append(_st('Improper integral as limit', 'Replace infinite bound with t -> oo', prob, cd or 'limit'))
        return _ok('Improper Integral', prob, cd, steps, ['Improper FTC']) if cd else _no('Improper Integral', prob)
    steps.append(_st('Fundamental Theorem of Calculus', 'Evaluate F(%s) - F(%s)' % (hs, ls), prob, '(%s) - (%s)' % (_subv(ant, v, hs), _subv(ant, v, ls))))
    cd = _ceval(prob, am)
    if cd and 'integrate(' not in cd and 'int(' not in cd:
        ans = cd
    else:
        vb, va = _eval_num_str(ant, {v: _eval_num_str(hs, am=am)}, am), _eval_num_str(ant, {v: _eval_num_str(ls, am=am)}, am)
        ans = _fnum(vb - va) if (vb is not None and va is not None) else '(%s)-(%s)' % (_subv(ant, v, hs), _subv(ant, v, ls))
    steps.append(_st('Simplify', 'Exact definite integral', None, ans))
    return _ok('Definite Integral', prob, ans, steps, ['Fundamental Theorem of Calculus'])


def limit_steps(ex, v='x', tgt='0', direc=None, am='rad'):
    import festlim
    return festlim.limit_steps(ex, v, tgt, direc, am)


def _fb_sum(ts, v, lo, hi):
    import festlim
    return festlim._fb_sum(ts, v, lo, hi)


def _fb_taylor(ex, v='x', ctr='0', ord_s='4', am='rad'):
    import festlim
    return festlim._fb_taylor(ex, v, ctr, ord_s, am)


