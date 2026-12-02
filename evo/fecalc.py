# FlowEvo CAS Differentiation & Integration Engine (lazy-loaded by fecas)
import gc
import math
import sys
from fecore import (Int, Rat, Flt, Sym, Pow, Call, Str, ZERO, ONE, NEG_ONE, TWO, HALF, E, UNDEF, is_zero, is_one, is_neg_one, is_inf, mk_rat, mk_mul, mk_add, has_sym, free_vars, subst, eval_call_basic, eval_num_ast as eval_num)
from fesimp import (expr_to_poly_1var, poly1_deg, _S, _af, _cf, _ex, _fnode, _rsub)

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
_no = is_neg_one
_mr = mk_rat
_ma = mk_add
_mm = mk_mul
_en = eval_num

def diff_expr(e, var_name, order=1):
    import fediff
    r = fediff.diff_expr(e, var_name, order)
    if getattr(gc, 'mem_free', None) is not None and 'fediff' in sys.modules:
        del sys.modules['fediff']
        gc.collect()
    return r

_df = diff_expr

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
    import fefac
    pf = fefac.partfrac_expr(num / den, x)
    if getattr(gc, 'mem_free', None) is not None and 'fefac' in sys.modules:
        del sys.modules['fefac']
        gc.collect()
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
integrate_indef = indef_integrate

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
    if _in(pt):
        import felim
        return felim.limit_expr(F, x, pt, None, am)
    try:
        v = _S(_sb(F, x, pt), am)
        if v != UNDEF and not _in(v) and not _hv(v, 'undef') and not _hv(v, 'oo'): return v
    except Exception: pass
    import felim
    return felim.limit_expr(F, x, pt, d, am)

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
        import fealg
        for p in fealg.solve_1var(den, x, False, angle_mode):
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

# ---- Lazy Delegators to felim ----

def limit_one_sided(f, x, target, direction, angle_mode='rad', depth=0): import felim; return felim.limit_one_sided(f, x, target, direction, angle_mode, depth)
def limit_expr(f, x, target, direction=None, angle_mode='rad'): import felim; return felim.limit_expr(f, x, target, direction, angle_mode)
def sum_expr(f, n, lo, hi, angle_mode='rad'): import felim; return felim.sum_expr(f, n, lo, hi, angle_mode)
def taylor_expr(f, x, center=ZERO, order=5, angle_mode='rad'): import felim; return felim.taylor_expr(f, x, center, order, angle_mode)
def riemann_expr(f, x, a, b, n, method='left', angle_mode='rad'): import felim; return felim.riemann_expr(f, x, a, b, n, method, angle_mode)

