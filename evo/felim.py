# felim.py - Limits, Sums, Series, Taylor & Riemann Sums (lazy-loaded by fecas)
import gc
import sys
from fecore import (
    Int, Flt, Sym, Add, Pow, Call, Str, ZERO, ONE, NEG_ONE, TWO, HALF, PI, E, OO, NEG_OO, UNDEF,
    is_exact_num, is_zero, is_one, is_neg_one, is_neg_num, is_inf, num_as_rat, num_val,
    mk_rat, mk_mul, mk_add, has_sym, free_vars, subst, eval_call_basic, eval_num_ast as eval_num,
)
from fesimp import (
    expr_to_poly_1var, poly1_deg, _r_sub, _S, _af, _cf, _ex, _fnode, _rsub, combine_fraction,
)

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
_em = is_exact_num
_ng = is_neg_num
_no = is_neg_one
_mr = mk_rat
_ma = mk_add
_mm = mk_mul
_en = eval_num


def _evict_hw(names):
    if getattr(gc, 'mem_free', None) is not None:
        freed = False
        for m in names:
            if m in sys.modules:
                del sys.modules[m]
                freed = True
        if freed:
            gc.collect()


def _df(e, x, order=1):
    _evict_hw(('febase',))
    import fediff
    r = fediff.diff_expr(e, x, order)
    _evict_hw(('fediff',))
    return r


def _scv(e, x):
    if not _hv(e, x): return (e, ONE)
    if e.tag == 'mul':
        cs = [f for f in e.factors if not _hv(f, x)]
        vs = [f for f in e.factors if _hv(f, x)]
        return (_mm(cs) if cs else ONE, _mm(vs) if vs else ONE)
    return (ONE, e)


def _lab(u, x):
    if not _hv(u, x): return None
    p = _p1(u, x)
    if p is not None and poly1_deg(p) == 1:
        return (_mr(*p[1]), _mr(*p.get(0, (0, 1))))
    du = _df(u, x)
    return None if (_z(du) or _hv(du, x)) else (du, _S(_sb(u, x, ZERO)))


# ---- Limits Engine ----

def _dlim(f, x, tgt, am='rad'):
    try:
        v = _S(_sb(f, x, tgt), am)
        if v != UNDEF and not _hv(v, 'undef') and not _hv(v, 'oo'): return v
    except Exception: pass
    _evict_hw(('febase',))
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
        import fefmt
        return Str('does not exist: ' + (fefmt.to_str(L) if L != UNDEF else 'undefined') + ' from the left, ' + (fefmt.to_str(R) if R != UNDEF else 'undefined') + ' from the right')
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
    import fealg
    pf = fealg.partfrac_expr(f, n)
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
