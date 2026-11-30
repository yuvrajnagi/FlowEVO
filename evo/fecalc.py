# FlowEvo CAS Calculus Engine (lazy-loaded by fecas)
import math
import fecore as fc
from fecore import (Int, Rat, Flt, Sym, Add, Pow, Call, Str, ZERO, ONE, NEG_ONE, TWO, HALF, PI, E, OO, NEG_OO, UNDEF, is_num, is_exact_num, is_zero, is_one, is_neg_one, is_neg_num, is_inf, num_as_rat, num_val, mk_rat, mk_mul, mk_add, has_sym, free_vars, subst, eval_call_basic)
from feparse import (eval_num_ast as eval_num, to_str, expr_to_poly_1var, poly1_deg, _r_sub)

def _c(n, *a): return Call(n, a)
_P = Pow
_ec = eval_call_basic
_hv = has_sym
_fv = free_vars
_sb = subst
_p1 = expr_to_poly_1var
_z = is_zero
_o = is_one
_in = is_inf
_nm = is_num
_em = is_exact_num
_ng = is_neg_num
_no = is_neg_one
_mr = mk_rat
_ma = mk_add
_mm = mk_mul
_en = eval_num

from fealg import (_S, _af, _cf, _ex, _fnode, _rsub, _s1, combine_fraction, partfrac_expr)

# ---- Symbolic Differentiation ----

def diff_expr(e, var_name, order=1):
    if order <= 0: return e
    if e.tag == 'rel' and e.op == '=':
        F = e.lhs - e.rhs; vs = _fv(F) - {var_name}
        dep = 'y' if 'y' in vs else (sorted(vs)[0] if vs else None)
        return _S(-diff_expr(F, var_name, 1) / diff_expr(F, dep, 1)) if dep else diff_expr(F, var_name, order)
    cur = e
    for _ in range(order): cur = _S(_d1(cur, var_name))
    return cur

_df = diff_expr

def _d1(e, x):
    t = e.tag
    if t in ('int', 'rat', 'flt', 'str'): return ZERO
    if t == 'sym': return ONE if e.name == x else ZERO
    if not _hv(e, x): return ZERO
    if t == 'add': return _ma([_d1(y, x) for y in e.terms])
    if t == 'mul':
        fs = e.factors
        out = [_mm(list(fs[:i]) + [df] + list(fs[i + 1:])) for i, f in enumerate(fs) for df in (_d1(f, x),) if not _z(df)]
        return _ma(out) if out else ZERO
    if t == 'pow':
        b, ex = e.base, e.exp; hb, he = _hv(b, x), _hv(ex, x)
        if hb and not he: return ex * (b ** (ex - 1)) * _d1(b, x)
        if not hb and he: return e * (ONE if b == E else _ec('ln', (b,))) * _d1(ex, x)
        return e * (_d1(ex, x) * _ec('ln', (b,)) + ex * _d1(b, x) / b)
    if t == 'call':
        nm, a = e.name, e.args
        if len(a) == 1:
            u = a[0]; du = _d1(u, x)
            if _z(du): return ZERO
            if nm == 'sin': return _c('cos', u) * du
            if nm == 'cos': return -_c('sin', u) * du
            if nm == 'tan': return (_c('sec', u) ** 2) * du
            if nm == 'cot': return -(_c('csc', u) ** 2) * du
            if nm == 'sec': return _c('sec', u) * _c('tan', u) * du
            if nm == 'csc': return -_c('csc', u) * _c('cot', u) * du
            if nm == 'asin': return du / ((1 - u ** 2) ** HALF)
            if nm == 'acos': return -du / ((1 - u ** 2) ** HALF)
            if nm == 'atan': return du / (1 + u ** 2)
            if nm == 'sinh': return _c('cosh', u) * du
            if nm == 'cosh': return _c('sinh', u) * du
            if nm == 'tanh': return du / (_c('cosh', u) ** 2)
            if nm == 'ln': return du / u
            if nm == 'log': return du / (u * _c('ln', Int(10)))
            if nm == 'abs': return u * du / _c('abs', u)
        if nm == 'logb' and len(a) == 2:
            u, b = a
            return _d1(u, x) / (u * _ec('ln', (b,))) if not _hv(b, x) else _d1(_c('ln', u) / _c('ln', b), x)
        return _c('diff', e, Sym(x))
    return ZERO

# ---- Symbolic & Definite Integration ----

def _lab(u, x):
    if not _hv(u, x): return None
    du = _df(u, x)
    return None if (_z(du) or _hv(du, x)) else (du, _S(_sb(u, x, ZERO)))

def _scv(e, x):
    if not _hv(e, x): return (e, ONE)
    if e.tag == 'mul':
        cs = [f for f in e.factors if not _hv(f, x)]
        vs = [f for f in e.factors if _hv(f, x)]
        return (_mm(cs) if cs else ONE, _mm(vs) if vs else ONE)
    return (ONE, e)

def _tint(f, x):
    if not _hv(f, x): return f * Sym(x)
    if f == Sym(x): return HALF * _P(Sym(x), TWO)
    if f.tag == 'pow':
        b, ex = f.base, f.exp
        if not _hv(ex, x):
            lin = _lab(b, x)
            if lin:
                a = lin[0]
                return _c('ln', _c('abs', b)) / a if _no(ex) else (b ** (ex + 1)) / (a * (ex + 1))
            if b.tag == 'call' and len(b.args) == 1 and ex.tag == 'int':
                u, k, nm = b.args[0], ex.v, b.name; lin2 = _lab(u, x)
                if lin2:
                    a = lin2[0]
                    if nm == 'cos' and k < 0: nm, k = 'sec', -k
                    elif nm == 'sin' and k < 0: nm, k = 'csc', -k
                    if nm == 'sec' and k == 1: return _c('ln', _c('abs', _c('sec', u) + _c('tan', u))) / a
                    if nm == 'csc' and k == 1: return -_c('ln', _c('abs', _c('csc', u) + _c('cot', u))) / a
                    if nm == 'sec' and k == 2: return _c('tan', u) / a
                    if nm == 'csc' and k == 2: return -_c('cot', u) / a
                    if nm == 'sec' and k == 3: return (_c('sec', u) * _c('tan', u) + _c('ln', _c('abs', _c('sec', u) + _c('tan', u)))) / (2 * a)
                    if nm == 'csc' and k == 3: return (-_c('csc', u) * _c('cot', u) + _c('ln', _c('abs', _c('csc', u) - _c('cot', u)))) / (2 * a)
                    if nm == 'tan' and k == 2: return _c('tan', u) / a - Sym(x)
                    if nm == 'cot' and k == 2: return -_c('cot', u) / a - Sym(x)
                    if nm == 'sin' and k == 2: return HALF * Sym(x) - _c('sin', 2 * u) / (4 * a)
                    if nm == 'cos' and k == 2: return HALF * Sym(x) + _c('sin', 2 * u) / (4 * a)
        if not _hv(b, x):
            lin = _lab(ex, x)
            if lin: return f / lin[0] if b == E else f / (lin[0] * _ec('ln', (b,)))
    if f.tag == 'call' and len(f.args) == 1:
        u = f.args[0]; lin = _lab(u, x)
        if lin:
            a, nm = lin[0], f.name
            if nm == 'sin': return -_c('cos', u) / a
            if nm == 'cos': return _c('sin', u) / a
            if nm == 'tan': return -_c('ln', _c('abs', _c('cos', u))) / a
            if nm == 'cot': return _c('ln', _c('abs', _c('sin', u))) / a
            if nm == 'sec': return _c('ln', _c('abs', _c('sec', u) + _c('tan', u))) / a
            if nm == 'csc': return -_c('ln', _c('abs', _c('csc', u) + _c('cot', u))) / a
            if nm == 'ln': return (u * _c('ln', u) - u) / a
            if nm == 'log': return (u * _c('ln', u) - u) / (a * _c('ln', Int(10)))
            if nm == 'sinh': return _c('cosh', u) / a
            if nm == 'cosh': return _c('sinh', u) / a
            if nm == 'tanh': return _c('ln', _c('cosh', u)) / a
            if nm == 'asin': return (u * _c('asin', u) + (1 - u ** 2) ** HALF) / a
            if nm == 'acos': return (u * _c('acos', u) - (1 - u ** 2) ** HALF) / a
            if nm == 'atan': return (u * _c('atan', u) - HALF * _c('ln', 1 + u ** 2)) / a
            if nm == 'abs': return HALF * u * _c('abs', u) / a
    if f.tag == 'mul' and len(f.factors) == 2:
        f0, f1 = f.factors
        if f0.tag == 'call' and f1.tag == 'call' and f0.args == f1.args and len(f0.args) == 1:
            lin = _lab(f0.args[0], x)
            if lin:
                s = {f0.name, f1.name}
                if s == {'sec', 'tan'}: return _c('sec', f0.args[0]) / lin[0]
                if s == {'csc', 'cot'}: return -_c('csc', f0.args[0]) / lin[0]
    return None

def _tpint(f, x):
    c, u, m, n = ONE, None, 0, 0
    def _w(nd, em):
        nonlocal c, u, m, n
        if not _hv(nd, x): c = c * (nd ** Int(em)); return True
        if nd.tag == 'mul': return all(_w(sf, em) for sf in nd.factors)
        if nd.tag == 'pow' and nd.exp.tag == 'int': return _w(nd.base, em * nd.exp.v)
        if nd.tag == 'call' and len(nd.args) == 1 and nd.name in ('sin', 'cos', 'tan', 'sec', 'csc', 'cot'):
            if u is None: u = nd.args[0]
            elif u != nd.args[0]: return False
            nm = nd.name
            if nm == 'sin': m += em
            elif nm == 'cos': n += em
            elif nm == 'tan': m += em; n -= em
            elif nm == 'cot': m -= em; n += em
            elif nm == 'sec': n -= em
            elif nm == 'csc': m -= em
            return True
        return False
    if not _w(f, 1) or u is None: return None
    lin = _lab(u, x)
    if not lin: return None
    a, k, t = lin[0], -(m + n), Sym('_tp')
    for cond, pw1, pw2, sg2, sgc, fn in (
        (k >= 2 and (k & 1) == 0 and m >= 0, m, k // 2 - 1, 1, 1, 'tan'),
        (k >= 2 and (k & 1) == 0 and n >= 0, n, k // 2 - 1, 1, -1, 'cot'),
        ((n & 1) and n >= 1 and (not ((m & 1) and m >= 1) or n <= m), m, (n - 1) // 2, -1, 1, 'sin'),
        ((m & 1) and m >= 1, n, (m - 1) // 2, -1, -1, 'cos'),
    ):
        if cond:
            F = _ii(_ex((t ** Int(pw1)) * ((1 + Int(sg2) * t ** 2) ** Int(pw2))), '_tp', 3)
            if F is not None: return ((c if sgc > 0 else -c) * _sb(F, '_tp', _c(fn, u))) / a
    if m >= 0 and n >= 0 and not (m & 1) and not (n & 1) and m + n <= 8:
        c2u = _c('cos', 2 * u)
        return _ii(_ex(c * ((HALF * (1 - c2u)) ** Int(m // 2)) * ((HALF * (1 + c2u)) ** Int(n // 2))), x, 3)
    if m >= 3 and n == -m:
        p2 = _tpint(_c('tan', u) ** Int(m - 2), x)
        if p2 is not None: return c * ((_c('tan', u) ** Int(m - 1)) / (Int(m - 1) * a) - p2)
    return None

def _ipoly(e, x):
    p = _p1(e, x)
    if p is None: return None
    xs = Sym(x)
    return _ma([_mr(pn, qn * (d + 1)) * (xs ** Int(d + 1)) for d, (pn, qn) in p.items()]) if p else ZERO

def _ipf_t(t, x):
    if _p1(t, x) is not None: return _ipoly(t, x)
    c, g = _scv(t, x)
    if not _o(c):
        ig = _ipf_t(g, x)
        return None if ig is None else c * ig
    tb = _tint(t, x)
    if tb is not None: return tb
    num, den = _af(t); pd, pn = _p1(den, x), _p1(num, x)
    if pd is not None and pn is not None and poly1_deg(pd) == 2 and poly1_deg(pn) <= 1:
        a, b, c0 = _mr(*pd.get(2, (0, 1))), _mr(*pd.get(1, (0, 1))), _mr(*pd.get(0, (0, 1)))
        B, C = _mr(*pn.get(1, (0, 1))), _mr(*pn.get(0, (0, 1)))
        dc = 4 * a * c0 - b ** 2; dv = _en(dc, {})
        if dv is not None and dv > 0:
            res = [] if _z(B) else [(B / (2 * a)) * _c('ln', den)]
            rc = C - B * b / (2 * a)
            if not _z(rc):
                sq = dc ** HALF
                res.append((2 * rc / sq) * _c('atan', (2 * a * Sym(x) + b) / sq))
            return _ma(res) if res else ZERO
    if den.tag == 'pow' and den.exp.tag == 'int' and den.exp.v >= 2 and not _hv(num, x):
        lin = _lab(den.base, x)
        if lin: return num / (lin[0] * Int(1 - den.exp.v) * (den.base ** Int(den.exp.v - 1)))
    return None

def _irat(f, x):
    num, den = _cf(*_af(f)); pn, pd = _p1(num, x), _p1(den, x)
    if pn is None or not pd: return None
    if poly1_deg(pd) == 0: return _ipoly(num / den, x)
    pf = partfrac_expr(num / den, x)
    acc = [_ipf_t(t, x) for t in (pf.terms if pf.tag == 'add' else (pf,))]
    return _ma(acc) if all(a is not None for a in acc) else None

def _iqrad(f, x):
    rad = _fnode(f, lambda n: n.tag == 'pow' and n.exp.tag == 'rat' and n.exp.q == 2 and _hv(n.base, x) and _p1(n.base, x) is not None and poly1_deg(_p1(n.base, x)) == 2)
    if rad is None: return None
    p = _p1(rad.base, x)
    A, B, C = _mr(*p.get(2, (0, 1))), _mr(*p.get(1, (0, 1))), _mr(*p.get(0, (0, 1)))
    if not _z(B):
        sh = B / (2 * A); us = Sym('_qs'); Fu = _iqrad(_S(_sb(f, x, us - sh)), '_qs')
        return None if Fu is None else _sb(Fu, '_qs', Sym(x) + sh)
    Av, Cv = _en(A, {}), _en(C, {})
    if not Av or not Cv: return None
    xs, mn = Sym(x), rad.exp.p; cf, vf = _scv(_S(f / rad), x)
    k = 0 if _o(vf) else (1 if vf == xs else (vf.exp.v if (vf.tag == 'pow' and vf.base == xs and vf.exp.tag == 'int') else None))
    if k is None: return None
    if (k & 1) and k >= 1:
        us = Sym('_qu')
        F = _ii(_ex((cf / (2 * A)) * (((us - C) / A) ** Int((k - 1) // 2)) * (us ** Rat(mn, 2))), '_qu', 4)
        return None if F is None else _sb(F, '_qu', rad.base)
    s = (-A if Av < 0 else A) ** HALF; a2 = -C if Cv < 0 else C; ar = a2 ** HALF
    u, rsq, sc = s * xs, rad.base ** HALF, cf / (s ** Int(k + 1))
    if Av < 0 and Cv > 0:
        bf = _c('asin', u / ar)
        tbl = {(0, -1): bf, (0, 1): HALF * (u * rsq + a2 * bf), (0, -3): u / (a2 * rsq), (2, -1): HALF * (a2 * bf - u * rsq), (-2, -1): -rsq / (a2 * u)}
        return sc * tbl[(k, mn)] if (k, mn) in tbl else None
    if Av > 0:
        sg = ONE if Cv > 0 else NEG_ONE; lt = _c('ln', _c('abs', u + rsq))
        tbl = {(0, -1): lt, (0, 1): HALF * (u * rsq + sg * a2 * lt), (0, -3): sg * u / (a2 * rsq), (2, -1): HALF * (u * rsq - sg * a2 * lt), (-2, -1): -sg * rsq / (a2 * u)}
        return sc * tbl[(k, mn)] if (k, mn) in tbl else None
    return None

def _iusub(f, x, depth):
    cands, seen = [], set()
    def _col(e):
        if not _hv(e, x) or e == Sym(x): return
        t = e.tag
        if t == 'call':
            for a in e.args:
                if _hv(a, x) and a != Sym(x): cands.append(a)
                _col(a)
            cands.append(e)
        elif t == 'pow':
            for p in (e.base, e.exp):
                if _hv(p, x) and p != Sym(x): cands.append(p)
                _col(p)
        elif t == 'mul':
            for sf in e.factors: _col(sf)
        elif t == 'add':
            cands.append(e)
            for sf in e.terms: _col(sf)
    _col(f); us = Sym('_u')
    for u in cands:
        if u in seen or u == f: continue
        seen.add(u); du = _df(u, x)
        if _z(du): continue
        qu = _S(_rsub(_S(f / du), u, us))
        if _hv(qu, x):
            lin = _lab(u, x)
            if lin: qu = _S(_sb(qu, x, (us - lin[1]) / lin[0]))
        if not _hv(qu, x):
            Fu = _ii(qu, '_u', depth + 1)
            if Fu is not None: return _S(_sb(Fu, '_u', u))
    return None

def _iibp(f, x, depth):
    if depth >= 3: return None
    if f.tag == 'mul':
        ef, tf, rest = None, None, []
        for fac in f.factors:
            if ef is None and fac.tag == 'pow' and fac.base == E and _lab(fac.exp, x): ef = fac
            elif tf is None and fac.tag == 'call' and fac.name in ('sin', 'cos') and len(fac.args) == 1 and _lab(fac.args[0], x): tf = fac
            else: rest.append(fac)
        if ef is not None and tf is not None and all(not _hv(r, x) for r in rest):
            a, b, ang = _lab(ef.exp, x)[0], _lab(tf.args[0], x)[0], tf.args[0]
            num = (a * _c('sin', ang) - b * _c('cos', ang)) if tf.name == 'sin' else (a * _c('cos', ang) + b * _c('sin', ang))
            return ((_mm(rest) if rest else ONE) * ef * num) / (a ** 2 + b ** 2)
    else:
        if f.tag == 'pow' and f.base.tag == 'call' and f.base.name in ('ln', 'asin', 'acos', 'atan') and f.exp.tag == 'int' and 2 <= f.exp.v <= 4:
            v = Sym(x); rem = _ii(v * _df(f, x), x, depth + 1)
            return None if rem is None else _S(f * v - rem)
        return None
    facs = list(f.factors)
    def _rk(fac):
        if not _hv(fac, x): return 99
        b = fac.base if fac.tag == 'pow' else fac
        if b.tag == 'call' and b.name in ('ln', 'log', 'logb'): return 1
        if b.tag == 'call' and b.name in ('asin', 'acos', 'atan'): return 2
        if _p1(fac, x) is not None: return 3
        if b.tag == 'call' and b.name in ('sin', 'cos', 'sec', 'csc', 'tan', 'cot'): return 4
        return 5 if (fac.tag == 'pow' and not _hv(fac.base, x)) else 6
    pf = [fac for fac in facs if _p1(fac, x) is not None and _hv(fac, x)]
    of = [fac for fac in facs if fac not in pf]
    if pf and of and all(_rk(y) >= 4 for y in of):
        up = _ex(_mm(pf)); pd = _p1(up, x)
        if pd is not None and 1 <= poly1_deg(pd) <= 5:
            cu, cv, sgn, ts, ok = up, _mm(of), ONE, [], True
            for _ in range(poly1_deg(pd) + 1):
                cv = _tint(cv, x)
                if cv is None: ok = False; break
                ts.append(sgn * cu * cv); cu = _df(cu, x); sgn = -sgn
                if _z(cu): break
            if ok and _z(cu): return _S(_ex(_ma(ts)))
    for i in sorted(range(len(facs)), key=lambda j: _rk(facs[j])):
        if _rk(facs[i]) > 3: break
        u, dv = facs[i], _mm(facs[:i] + facs[i + 1:])
        v = _ii(dv, x, depth + 1)
        if v is None: continue
        rem = _ii(_S(v * _df(u, x)), x, depth + 1)
        if rem is not None: return _S(u * v - rem)
    return None

def indef_integrate(f, x, depth=0):
    if depth > 5: return None
    f = _S(f)
    if _z(f): return ZERO
    if not _hv(f, x): return f * Sym(x)
    c, g = _scv(f, x)
    if not _o(c):
        ig = indef_integrate(g, x, depth)
        return None if ig is None else _S(c * ig)
    if f.tag == 'add':
        ps = [indef_integrate(t, x, depth) for t in f.terms]
        if all(p is not None for p in ps): return _S(_ma(ps))
    for fn in (_tint, _ipoly, _tpint, _irat, _iqrad):
        r = fn(f, x)
        if r is not None: return _S(r)
    if depth < 4:
        r = _iusub(f, x, depth)
        if r is not None: return r
    r = _iibp(f, x, depth)
    if r is not None: return r
    ef = _ex(f)
    return indef_integrate(ef, x, depth + 1) if (ef != f and ef.tag == 'add') else None

_ii = indef_integrate

def _nint(f, x, a, b, am='rad'):
    if a == b: return 0.0
    n = 64; h = (b - a) / n
    fa, fb = _en(f, {x: a}, angle_mode=am), _en(f, {x: b}, angle_mode=am)
    if fa is None or fb is None:
        s = 0.0
        for k in range(n):
            v = _en(f, {x: a + (k + 0.5) * h}, angle_mode=am)
            if v is None: return None
            s += v
        return s * h
    s = fa + fb
    for k in range(1, n):
        v = _en(f, {x: a + k * h}, angle_mode=am)
        if v is None: return None
        s += (4.0 if (k & 1) else 2.0) * v
    return s * h / 3.0

def _ebnd(F, x, pt, d, am='rad'):
    if _in(pt): return limit_expr(F, x, pt, None, am)
    try:
        v = _S(_sb(F, x, pt), am)
        if v != UNDEF and not _in(v) and not _hv(v, 'undef') and not _hv(v, 'oo'): return v
    except Exception: pass
    return limit_expr(F, x, pt, d, am)

def _ftc(F, x, a, b, am='rad'):
    vb, va = _ebnd(F, x, b, None if _in(b) else '-', am), _ebnd(F, x, a, None if _in(a) else '+', am)
    if any(v is None or v == UNDEF or v.tag == 'str' or _in(v) for v in (va, vb)): return Str('diverges')
    r = _S(vb - va, am)
    return Str('diverges') if (r == UNDEF or _in(r)) else r

def def_integrate(f, x, a, b, angle_mode='rad'):
    a, b = _S(a, angle_mode), _S(b, angle_mode)
    if a == b: return ZERO
    _, den = _af(f)
    av = -math.inf if _in(a) == -1 else (math.inf if _in(a) == 1 else _en(a, {}, angle_mode=angle_mode))
    bv = -math.inf if _in(b) == -1 else (math.inf if _in(b) == 1 else _en(b, {}, angle_mode=angle_mode))
    pin = []
    if _hv(den, x) and av is not None and bv is not None:
        lv, hv = (av, bv) if av < bv else (bv, av)
        for p in _s1(den, x, False, angle_mode):
            pv = _en(p, {}, angle_mode=angle_mode)
            if pv is not None and lv + 1e-9 < pv < hv - 1e-9: pin.append((pv, p))
    F = _ii(f, x)
    if F is not None:
        if pin:
            pin.sort(key=lambda t: t[0])
            pts = [a] + [p for _, p in pin] + [b]; tot = ZERO
            for i in range(len(pts) - 1):
                seg = _ftc(F, x, pts[i], pts[i + 1], angle_mode)
                if seg.tag == 'str': return seg
                tot = tot + seg
            return _S(tot, angle_mode)
        return _ftc(F, x, a, b, angle_mode)
    if av is not None and bv is not None and not math.isinf(av) and not math.isinf(bv):
        nv = _nint(f, x, av, bv, angle_mode)
        if nv is not None: return Flt(nv)
    return _c('integrate', f, Sym(x), a, b)

# ---- Limits Engine ----

def _dlim(f, x, tgt, am='rad'):
    try:
        v = _S(_sb(f, x, tgt), am)
        if v != UNDEF and not _hv(v, 'undef') and not _hv(v, 'oo'): return v
    except Exception: pass
    return None

def _rconj(f, x):
    num, den = _af(f)
    for part, is_n in ((num, True), (den, False)):
        if part.tag == 'add' and len(part.terms) == 2:
            t0, t1 = part.terms
            if any((t.tag == 'pow' and t.exp == HALF) or (t.tag == 'mul' and any(sf.tag == 'pow' and sf.exp == HALF for sf in t.factors)) for t in (t0, t1)):
                cj = t0 - t1
                nn, nd = _cf(*((_ex(num * cj), den * cj) if is_n else (num * cj, _ex(den * cj))))
                return nn / nd
    return None

def _snear(f, x, an, d, am='rad'):
    eps = 1e-5 if d == '+' else -1e-5
    v1, v2 = _en(f, {x: an + eps}, angle_mode=am), _en(f, {x: an + eps * 0.1}, angle_mode=am)
    return 0 if (v1 is None or v2 is None) else (1 if (v1 > 0 and v2 > 0) else (-1 if (v1 < 0 and v2 < 0) else 0))

def _lim_inf(f, x, sinf, am='rad', depth=0):
    if depth > 5: return UNDEF
    if not _hv(f, x): return f
    if f == Sym(x): return OO if sinf > 0 else NEG_OO
    rec = lambda e2: _lim_inf(e2, x, sinf, am, depth + 1)
    c, g = _scv(f, x)
    if not _o(c):
        L = rec(g)
        return L if (L == UNDEF or L.tag == 'str') else c * L
    if f.tag == 'call' and len(f.args) == 1:
        al = rec(f.args[0])
        if f.name in ('sin', 'cos', 'tan'):
            if _in(al): return Str('does not exist (oscillates)')
            if al != UNDEF and al.tag != 'str': return _ec(f.name, (al,), am)
        elif f.name == 'ln':
            if _in(al) == 1: return OO
            if _z(al): return NEG_OO
            if al != UNDEF and al.tag != 'str': return _ec('ln', (al,), am)
        elif f.name == 'atan':
            if _in(al) == 1: return PI / 2
            if _in(al) == -1: return -PI / 2
            if al != UNDEF and al.tag != 'str': return _ec('atan', (al,), am)
    if f.tag == 'pow' and f.base == E:
        el = rec(f.exp)
        if _in(el) == 1: return OO
        if _in(el) == -1: return ZERO
        if el != UNDEF and el.tag != 'str': return E ** el
    num, den = _af(f); pn, pd = _p1(num, x), _p1(den, x)
    if pn is not None and pd:
        dn, dd = poly1_deg(pn), poly1_deg(pd)
        if dn < dd: return ZERO
        lc = _mr(*pn[dn]) / _mr(*pd[dd])
        if dn == dd: return lc
        sg = -1 if _ng(lc) else 1
        if sinf < 0 and ((dn - dd) & 1): sg = -sg
        return OO if sg > 0 else NEG_OO
    if f.tag == 'pow' and _hv(f.base, x) and _hv(f.exp, x):
        if _o(rec(f.base)) and _in(rec(f.exp)):
            xl = rec(f.exp * _c('ln', f.base))
            if xl != UNDEF and xl.tag != 'str': return E ** xl
    if f.tag == 'add':
        rc = _rconj(f, x)
        if rc is not None and rc != f: return rec(rc)
        ls = [rec(t) for t in f.terms]
        if all(l != UNDEF and l.tag != 'str' for l in ls):
            res = _ma(ls)
            if res != UNDEF: return res
    if not _o(den):
        nl, dl = rec(num), rec(den)
        if _in(nl) and _in(dl):
            ddx = _df(den, x)
            if not _z(ddx): return rec(_S(_df(num, x) / ddx, am))
        if nl != UNDEF and dl != UNDEF and nl.tag != 'str' and dl.tag != 'str' and _in(dl) and not _in(nl): return ZERO
    return _lo(_S(_sb(f, x, ONE / Sym('_t')), am), '_t', ZERO, '+' if sinf > 0 else '-', am, depth + 1)

def limit_one_sided(f, x, target, direction, angle_mode='rad', depth=0):
    if depth > 5: return UNDEF
    if not _hv(f, x): return f
    it = _in(target)
    if it: return _lim_inf(f, x, it, angle_mode, depth)
    rec = lambda e2: limit_one_sided(e2, x, target, direction, angle_mode, depth + 1)
    tn = _en(target, {}, angle_mode=angle_mode)
    ac = _fnode(f, lambda n: n.tag == 'call' and n.name == 'abs' and _hv(n, x))
    if ac is not None and tn is not None and direction in ('+', '-'):
        sg = _snear(ac.args[0], x, tn, direction, angle_mode)
        if sg: return rec(_S(_rsub(f, ac, ac.args[0] if sg > 0 else -ac.args[0]), angle_mode))
    dv = _dlim(f, x, target, angle_mode)
    if dv is not None: return dv
    c, g = _scv(f, x)
    if not _o(c):
        L = rec(g)
        return L if (L == UNDEF or L.tag == 'str') else c * L
    if f.tag == 'pow' and f.base == E:
        el = rec(f.exp)
        if _in(el) == 1: return OO
        if _in(el) == -1: return ZERO
        if el != UNDEF and el.tag != 'str': return E ** el
    if f.tag == 'call' and f.name == 'ln' and len(f.args) == 1 and _z(rec(f.args[0])): return NEG_OO
    if f.tag == 'add':
        rc = _rconj(f, x)
        if rc is not None and rc != f:
            r = rec(rc)
            if r != UNDEF: return r
        cf = combine_fraction(f)
        if cf != f: return rec(cf)
    if f.tag == 'pow' and _hv(f.base, x) and _hv(f.exp, x):
        bl, el = rec(f.base), rec(f.exp)
        if (_o(bl) and _in(el)) or (_z(bl) and _z(el)) or (_in(bl) and _z(el)):
            xl = rec(f.exp * _c('ln', f.base))
            if xl != UNDEF and xl.tag != 'str': return E ** xl
    num, den = _cf(*_af(f)); fce = num / den
    if fce != f:
        dv = _dlim(fce, x, target, angle_mode)
        if dv is not None: return dv
    rc = _rconj(fce, x)
    if rc is not None and rc != fce:
        return _dlim(rc, x, target, angle_mode) or rec(rc)
    nv, dvl = _dlim(num, x, target, angle_mode), _dlim(den, x, target, angle_mode)
    if nv is not None and dvl is not None and _z(nv) and _z(dvl):
        ddx = _df(den, x)
        if not _z(ddx): return rec(_S(_df(num, x) / ddx, angle_mode))
    if dvl is not None and _z(dvl) and nv is not None and not _z(nv):
        if tn is not None and direction in ('+', '-'):
            sg = _snear(fce, x, tn, direction, angle_mode)
            if sg: return OO if sg > 0 else NEG_OO
        return UNDEF
    if f.tag == 'mul' and _o(den):
        for i, fac in enumerate(f.factors):
            v1 = _dlim(fac, x, target, angle_mode)
            if v1 is not None and _z(v1):
                dh = _df(ONE / fac, x)
                if not _z(dh):
                    r = rec(_S(_df(_mm(f.factors[:i] + f.factors[i + 1:]), x) / dh, angle_mode))
                    if r != UNDEF: return r
    if not _o(den) and (nv is None or _in(nv)) and (dvl is None or _in(dvl)):
        ddx = _df(den, x)
        if not _z(ddx): return rec(_S(_df(num, x) / ddx, angle_mode))
    return UNDEF

_lo = limit_one_sided

def limit_expr(f, x, target, direction=None, angle_mode='rad'):
    f, target = _S(f, angle_mode), _S(target, angle_mode)
    if _in(target): return _lim_inf(f, x, _in(target), angle_mode)
    if direction in ('+', '-'): return _lo(f, x, target, direction, angle_mode)
    if _fnode(f, lambda n: n.tag == 'call' and n.name == 'abs' and _hv(n, x)) is None:
        dv = _dlim(f, x, target, angle_mode)
        if dv is not None: return dv
    L, R = _lo(f, x, target, '-', angle_mode), _lo(f, x, target, '+', angle_mode)
    if L == R and L != UNDEF: return L
    if L != UNDEF or R != UNDEF:
        return Str('does not exist: ' + (to_str(L) if L != UNDEF else 'undefined') + ' from the left, ' + (to_str(R) if R != UNDEF else 'undefined') + ' from the right')
    return UNDEF

# ---- Sums, Series, Taylor & Riemann ----

def _sgeo(f, n):
    r, q = ONE, ONE
    def _w(nd, sg):
        nonlocal r, q
        if nd.tag == 'mul':
            for sf in nd.factors: _w(sf, sg)
            return
        if nd.tag == 'pow':
            if not _hv(nd.base, n) and _hv(nd.exp, n):
                lin = _lab(nd.exp, n)
                if lin: r, q = r * (nd.base ** (Int(sg) * lin[0])), q * (nd.base ** (Int(sg) * lin[1])); return
            if _no(nd.exp): _w(nd.base, -sg); return
        q = (q * nd) if sg > 0 else (q / nd)
    _w(f, 1)
    return (_S(q), _S(r))

def _stele(f, n, a_int):
    num, den = _af(f)
    if _p1(num, n) is None or _p1(den, n) is None: return None
    pf = partfrac_expr(f, n)
    if pf.tag != 'add': return None
    ents = []
    for t in pf.terms:
        tn, td = _af(t)
        if _hv(tn, n): return None
        lin = _lab(td, n)
        if not lin or not _em(lin[0]) or not _em(lin[1]): return None
        shr = num_as_rat(lin[1] / lin[0])
        if shr is None: return None
        ents.append((tn / lin[0], shr))
    bsh, ints, cs = ents[0][1], [], ZERO
    for cn, shr in ents:
        df = _r_sub(shr, bsh)
        if df[1] != 1: return None
        ints.append(df[0]); cs = cs + cn
    if not _z(cs): return None
    M, tot = max(ints), ZERO
    for (cn, shr), di in zip(ents, ints):
        she = _mr(*shr)
        for m in range(M - di):
            dv = Int(a_int + m) + she
            if _z(dv): return Str('diverges')
            tot = tot + cn / dv
    return _S(tot)

def _lt(tot, f, n, frm, to):
    acc = tot
    for k in range(frm, to): acc = acc - _sb(f, n, Int(k))
    for k in range(to, frm): acc = acc + _sb(f, n, Int(k))
    return _S(acc)

def sum_expr(f, n, lo, hi, angle_mode='rad'):
    f, lo, hi = _S(f, angle_mode), _S(lo, angle_mode), _S(hi, angle_mode)
    if lo.tag == 'int' and hi.tag == 'int':
        a, b = lo.v, hi.v
        if b < a: return ZERO
        if b - a <= 250: return _S(_ma([_S(_sb(f, n, Int(k)), angle_mode) for k in range(a, b + 1)]), angle_mode)
        if b - a <= 50000:
            s = 0.0
            for k in range(a, b + 1):
                v = _en(f, {n: float(k)}, angle_mode=angle_mode)
                if v is None: return UNDEF
                s += v
            return Flt(s)
    if lo.tag == 'int' and not _in(hi) and hi.tag == 'sym':
        p = _p1(f, n)
        if p is not None and poly1_deg(p) <= 3:
            N = hi
            fs = (N, N * (N + 1) / 2, N * (N + 1) * (2 * N + 1) / 6, (N ** 2) * ((N + 1) ** 2) / 4)
            s = _ma([_mr(*pq) * fs[d] for d, pq in p.items()])
            return _S(_lt(s, f, n, 1, lo.v) if lo.v != 1 else s, angle_mode)
    if _in(hi) == 1 and lo.tag == 'int':
        a, ns = lo.v, Sym(n); q, r = _sgeo(f, n); rv = _en(r, {})
        if not _hv(q, n):
            if rv is not None and abs(rv) >= 1.0 - 1e-12: return Str('diverges')
            if rv is not None or _fv(r): return _S((q * (r ** Int(a))) / (1 - r), angle_mode)
        cn = _S(q * ns)
        if not _hv(cn, n):
            if rv is not None:
                if rv >= 1.0 - 1e-12 or rv < -1.0 - 1e-12: return Str('diverges')
                return _lt(-cn * _c('ln', TWO if abs(rv + 1.0) < 1e-12 else 1 - r), f, n, 1, a)
            if _fv(r): return _lt(-cn * _c('ln', 1 - r), f, n, 1, a)
        cm = _S(q / ns)
        if not _hv(cm, n):
            if rv is not None and abs(rv) >= 1.0 - 1e-12: return Str('diverges')
            if rv is not None or _fv(r): return _lt(cm * r / ((1 - r) ** 2), f, n, 1, a)
        cf = _S(q * _c('fact', ns))
        if not _hv(cf, n): return _lt(cf * (E ** r), f, n, 0, a)
        if not _hv(r, n) and r in (ONE, NEG_ONE):
            cp, vp = _scv(q, n)
            pe = NEG_ONE if vp == ns else (-vp.exp if (vp.tag == 'pow' and vp.base == ns and _em(vp.exp)) else None)
            if pe is not None:
                pv = num_val(pe)
                if r == ONE:
                    if pv <= 1.0: return Str('diverges')
                    for k, dk in ((2, 6), (4, 90), (6, 945)):
                        if pe == Int(k): return _lt(cp * (PI ** k) / dk, f, n, 1, a)
                else:
                    if pv <= 0.0: return Str('diverges')
                    if pe == ONE: return _lt(-cp * _c('ln', TWO), f, n, 1, a)
                    if pe == TWO: return _lt(-cp * (PI ** 2) / 12, f, n, 1, a)
        if r == NEG_ONE:
            clb = _S(q * (2 * ns + 1))
            if not _hv(clb, n): return _lt(clb * PI / 4, f, n, 0, a)
        tel = _stele(f, n, a)
        if tel is not None: return tel
        if not (_fv(f) - {n}):
            lim = limit_expr(f, n, OO, None, angle_mode)
            if lim.tag == 'str' or _in(lim) or (lim != UNDEF and not _z(lim)): return Str('diverges')
    return _c('sum', f, Sym(n), lo, hi)

def taylor_expr(f, x, center=ZERO, order=5, angle_mode='rad'):
    n = max(0, min(15, order.v if order.tag == 'int' else int(order)))
    dx = Sym(x) if _z(center) else Sym(x) - center
    ts, cur, fk = [], _S(f, angle_mode), 1
    for k in range(n + 1):
        if k: cur = _df(cur, x, 1); fk *= k
        ck = _dlim(cur, x, center, angle_mode) or limit_expr(cur, x, center, None, angle_mode)
        if ck is None or ck == UNDEF or ck.tag == 'str' or _in(ck): return UNDEF
        cf = _S(ck / Int(fk), angle_mode)
        if not _z(cf):
            ts.append(cf if k == 0 else ((dx if _o(cf) else cf * dx) if k == 1 else (_P(dx, Int(k)) if _o(cf) else cf * _P(dx, Int(k)))))
    ts.append(_c('O', _P(dx, Int(n + 1))))
    return ts[0] if len(ts) == 1 else Add(tuple(ts))

def riemann_expr(f, x, a, b, n, method='left', angle_mode='rad'):
    ni = n.v if n.tag == 'int' else int(_en(n, {}) or 0)
    if not (0 < ni <= 10000): return UNDEF
    m = (method.name if method.tag == 'sym' else (method.text if method.tag == 'str' else str(method))).lower()
    is_tr = m in ('trap', 'trapezoid'); is_sp = m in ('simp', 'simpson') and (ni & 1) == 0
    if ni <= 50 and _em(a) and _em(b):
        dx = (b - a) / Int(ni)
        if is_tr: return _S(dx * (HALF * (_sb(f, x, a) + _sb(f, x, b)) + _ma([_sb(f, x, a + Int(k) * dx) for k in range(1, ni)])), angle_mode)
        if is_sp: return _S((dx / 3) * (_sb(f, x, a) + _sb(f, x, b) + _ma([Int(4 if (k & 1) else 2) * _sb(f, x, a + Int(k) * dx) for k in range(1, ni)])), angle_mode)
        off = ZERO if m == 'left' else (ONE if m == 'right' else HALF)
        return _S(dx * _ma([_sb(f, x, a + (Int(k) + off) * dx) for k in range(ni)]), angle_mode)
    av, bv = _en(a, {}, angle_mode=angle_mode), _en(b, {}, angle_mode=angle_mode)
    if av is None or bv is None: return UNDEF
    h = (bv - av) / ni
    evp = lambda xp: _en(f, {x: xp}, angle_mode=angle_mode)
    if is_tr or is_sp:
        va, vb = evp(av), evp(bv)
        if va is None or vb is None: return UNDEF
        s = (va + vb) if is_sp else 0.5 * (va + vb)
        for k in range(1, ni):
            v = evp(av + k * h)
            if v is None: return UNDEF
            s += ((4.0 if (k & 1) else 2.0) if is_sp else 1.0) * v
        return Flt(s * h / (3.0 if is_sp else 1.0))
    off = 0.0 if m == 'left' else (1.0 if m == 'right' else 0.5); s = 0.0
    for k in range(ni):
        v = evp(av + (k + off) * h)
        if v is None: return UNDEF
        s += v
    return Flt(s * h)

