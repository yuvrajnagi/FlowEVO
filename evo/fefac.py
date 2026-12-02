# fefac.py - Polynomial Factoring, Division, Complete Square & Partial Fractions (lazy-loaded)
from fecore import (
    Int, Sym, Add, Pow, ZERO, ONE, TWO, igcd, ilcm, isqrt_floor, iroot_exact,
    is_num, is_exact_num, is_zero, is_one, num_as_rat, mk_rat, mk_mul, mk_add,
    free_vars, expr_size, _skey,
)
from fesimp import (
    expr_to_poly_1var, poly1_mul, poly1_deg, poly1_divmod, poly1_to_expr,
    expr_to_mpoly, mpoly_to_expr, _r_div, _monom_mul, _af, _cf, solve_linear_rat,
)

_P = Pow
_fv = free_vars
_p1 = expr_to_poly_1var
_z = is_zero
_o = is_one
_nm = is_num
_em = is_exact_num
_mr = mk_rat
_ma = mk_add
_mm = mk_mul


def _pick_var(e, default='x'):
    vs = _fv(e)
    if not vs or default in vs: return default
    for c in ('x', 't', 'y', 'n', 'u', 'theta'):
        if c in vs: return c
    return sorted(vs)[0]


def _divs(n, lim=256):
    n = abs(n)
    if not n: return [1]
    sm, lg, d = [], [], 1
    while d * d <= n and len(sm) < lim:
        if n % d == 0:
            sm.append(d)
            if d * d != n: lg.append(n // d)
        d += 1
    return sm + lg[::-1]


def _lk(it):
    m = it[0]
    return (-sum(e for _, e in m), tuple((v, -e) for v, e in m))


def _mp_cont(mp):
    if not mp: return (1, 0, 1, (), {})
    dl = 1
    for _, q in mp.values(): dl = ilcm(dl, q)
    imp = {m: p * (dl // q) for m, (p, q) in mp.items()}
    ng = 0
    for c in imp.values(): ng = igcd(ng, c)
    if not ng: return (1, 0, 1, (), {})
    ms = list(imp.keys()); cm = dict(ms[0])
    for m in ms[1:]:
        dm = dict(m)
        for v in list(cm.keys()):
            if v not in dm: del cm[v]
            else: cm[v] = min(cm[v], dm[v])
    mg = tuple(sorted((v, e) for v, e in cm.items() if e > 0))
    pr = {}
    for m, c in imp.items():
        dm = dict(m)
        for v, e in mg:
            nv = dm[v] - e
            if nv: dm[v] = nv
            else: del dm[v]
        pr[tuple(sorted(dm.items()))] = c // ng
    sgn = -1 if min(pr.items(), key=_lk)[1] < 0 else 1
    if sgn < 0: pr = {m: -c for m, c in pr.items()}
    return (sgn, ng, dl, mg, pr)


def _nimp(imp):
    return (-1, {m: -c for m, c in imp.items()}) if min(imp.items(), key=_lk)[1] < 0 else (1, imp)


def _fquad(a, b, c):
    D = b * b - 4 * a * c
    if D < 0: return None
    s = isqrt_floor(D)
    if s * s != D: return None
    res = []
    for num in (-b + s, -b - s):
        d = 2 * a; g = igcd(num, d); p, q = d // g, -(num // g)
        if p < 0: p, q = -p, -q
        res.append((p, q))
    (p1, q1), (p2, q2) = res
    return ((p1, q1), (p2, q2)) if (p1 * p2 == a and p1 * q2 + p2 * q1 == b and q1 * q2 == c) else None


def _fup(pd):
    deg = max(pd.keys())
    if deg <= 1: return [pd]
    if 0 not in pd:
        md = min(pd.keys())
        return [{1: 1}] * md + _fup({d - md: c for d, c in pd.items()})
    if deg == 2:
        fq = _fquad(pd.get(2, 0), pd.get(1, 0), pd.get(0, 0))
        return [{k: v for k, v in ((1, p), (0, q)) if v} for p, q in fq] if fq else [pd]
    dg = 0
    for d in pd:
        if d > 0: dg = igcd(dg, d)
    if dg > 1:
        sf = _fup({d // dg: c for d, c in pd.items()})
        if len(sf) > 1:
            out = []
            for f in sf: out.extend(_fup({d * dg: c for d, c in f.items()}))
            return out
        if dg % 3 == 0 and len(pd) == 2:
            c0, cd = pd[0], pd[deg]; rd, r0 = iroot_exact(cd, 3), iroot_exact(abs(c0), 3)
            if rd > 0 and r0 > 0:
                m, sg = deg // 3, (1 if c0 > 0 else -1)
                return _fup({m: rd, 0: sg * r0}) + _fup({2 * m: rd * rd, m: -sg * rd * r0, 0: r0 * r0})
        if dg % 2 == 0 and len(pd) == 2 and pd[0] < 0:
            rd, r0 = isqrt_floor(pd[deg]), isqrt_floor(-pd[0])
            if rd * rd == pd[deg] and r0 * r0 == -pd[0]:
                m = deg // 2
                return _fup({m: rd, 0: -r0}) + _fup({m: rd, 0: r0})
    for q in _divs(pd[deg], 64):
        for p in _divs(pd[0], 64):
            if igcd(p, q) != 1: continue
            for sp in (p, -p):
                acc, qk = 0, 1
                for d in range(deg, -1, -1): acc = acc * sp + pd.get(d, 0) * qk; qk *= q
                if acc == 0:
                    rem, qt, ok = dict(pd), {}, True
                    for d in range(deg, 0, -1):
                        c = rem.get(d, 0)
                        if not c: continue
                        if c % q: ok = False; break
                        qc = c // q; qt[d - 1] = qc; rem[d] = 0; rem[d - 1] = rem.get(d - 1, 0) + qc * sp
                    if ok and not rem.get(0, 0):
                        return [{1: q, 0: -sp}] + _fup({d: c for d, c in qt.items() if c})
    if deg == 4:
        a, b, c, d, e = pd.get(4, 0), pd.get(3, 0), pd.get(2, 0), pd.get(1, 0), pd.get(0, 0)
        for a1 in _divs(a, 16):
            a2 = a // a1
            if a1 > a2: continue
            for c1a in _divs(e, 32):
                for c1 in (c1a, -c1a):
                    c2, det, bp = e // c1, a2 * c1 - a1 * (e // c1), None
                    if det:
                        nb1, nb2 = b * c1 - d * a1, a2 * d - c2 * b
                        if nb1 % det == 0 and nb2 % det == 0:
                            b1, b2 = nb1 // det, nb2 // det
                            if b1 * b2 + a1 * c2 + a2 * c1 == c: bp = (b1, b2)
                    elif b % a1 == 0:
                        sb, pb = b // a1, c - a1 * c2 - a2 * c1; dc = sb * sb - 4 * pb
                        if dc >= 0:
                            sd = isqrt_floor(dc)
                            if sd * sd == dc and (sb + sd) % 2 == 0:
                                b1, b2 = (sb + sd) // 2, (sb - sd) // 2
                                if a1 * b2 + a2 * b1 == b and c1 * b2 + c2 * b1 == d: bp = (b1, b2)
                    if bp:
                        f1 = {k: v for k, v in ((2, a1), (1, bp[0]), (0, c1)) if v}
                        f2 = {k: v for k, v in ((2, a2), (1, bp[1]), (0, c2)) if v}
                        return _fup(f1) + _fup(f2)
    return [pd]


def _mdk(m, k):
    out = []
    for v, e in m:
        if e % k: return None
        out.append((v, e // k))
    return tuple(out)


def _pgcf(t1, t2):
    (m1, c1), (m2, c2) = t1, t2
    g, d1, d2 = igcd(c1, c2), dict(m1), dict(m2)
    gm = tuple(sorted((v, min(e, d2[v])) for v, e in d1.items() if v in d2))
    dgm = dict(gm)
    r1 = tuple(sorted((v, e - dgm.get(v, 0)) for v, e in d1.items() if e > dgm.get(v, 0)))
    r2 = tuple(sorted((v, e - dgm.get(v, 0)) for v, e in d2.items() if e > dgm.get(v, 0)))
    sgn, rem = _nimp({r1: c1 // g, r2: c2 // g})
    return (gm, g * sgn, rem)


def _fmp(imp):
    if len(imp) <= 1: return [imp]
    vs = sorted({v for m in imp for v, _ in m})
    if not vs: return [imp]
    if len(vs) == 1:
        v = vs[0]
        return [{(() if d == 0 else ((v, d),)): c for d, c in uf.items()} for uf in _fup({(m[0][1] if m else 0): c for m, c in imp.items()})]
    its = list(imp.items())
    if len(imp) == 2:
        (m1, c1), (m2, c2) = its
        if c1 < 0 < c2: (m1, c1), (m2, c2) = (m2, c2), (m1, c1)
        if c1 > 0 and c2 < 0:
            r1, r2, u1, u2 = isqrt_floor(c1), isqrt_floor(-c2), _mdk(m1, 2), _mdk(m2, 2)
            if r1 * r1 == c1 and r2 * r2 == -c2 and u1 is not None and u2 is not None:
                return _fmp(_nimp({u1: r1, u2: -r2})[1]) + _fmp(_nimp({u1: r1, u2: r2})[1])
        r1, r2, u1, u2 = iroot_exact(abs(c1), 3), iroot_exact(abs(c2), 3), _mdk(m1, 3), _mdk(m2, 3)
        if r1 > 0 and r2 > 0 and u1 is not None and u2 is not None:
            s1, s2 = (r1 if c1 > 0 else -r1), (r2 if c2 > 0 else -r2)
            return _fmp(_nimp({u1: s1, u2: s2})[1]) + _fmp(_nimp({_monom_mul(u1, u1): s1 * s1, _monom_mul(u1, u2): -s1 * s2, _monom_mul(u2, u2): s2 * s2})[1])
        return [imp]
    if len(imp) == 3:
        for i0, i1, i2 in ((0, 1, 2), (0, 2, 1), (1, 0, 2)):
            (m0, c0), (m1, c1), (m2, c2) = its[i0], its[i1], its[i2]
            u, v = _mdk(m0, 2), _mdk(m2, 2)
            if u is not None and v is not None and _monom_mul(u, v) == m1:
                fq = _fquad(*((-c0, -c1, -c2) if c0 < 0 else (c0, c1, c2)))
                if fq:
                    (p1, q1), (p2, q2) = fq
                    return _fmp(_nimp({u: p1, v: q1})[1]) + _fmp(_nimp({u: p2, v: q2})[1])
        return [imp]
    if len(imp) == 4:
        for (i, j), (k, l) in (((0, 1), (2, 3)), ((0, 2), (1, 3)), ((0, 3), (1, 2))):
            g1, c1, r1 = _pgcf(its[i], its[j])
            g2, c2, r2 = _pgcf(its[k], its[l])
            if r1 == r2 and g1 != g2:
                return _fmp(_mp_cont({g1: (c1, 1), g2: (c2, 1)})[4]) + _fmp(_mp_cont({m: (c, 1) for m, c in r1.items()})[4])
    return [imp]


def factor_poly_list(e):
    mp = expr_to_mpoly(e)
    if not mp: return None
    sgn, ng, dl, mg, pr = _mp_cont(mp)
    cr = _mr(sgn * ng, dl)
    cf = ([] if _o(cr) else [cr]) + [Sym(v) if ex == 1 else _P(Sym(v), Int(ex)) for v, ex in mg]
    cont = _mm(cf) if cf else ONE
    if len(pr) == 1 and () in pr: return (cont, [])
    cnt, ord_ = {}, []
    for f in _fmp(pr):
        fe = mpoly_to_expr({m: (c, 1) for m, c in f.items()})
        if fe in cnt: cnt[fe] += 1
        else: cnt[fe] = 1; ord_.append(fe)
    ord_.sort(key=lambda x: (expr_size(x), _skey(x)))
    return (cont, [(fe, cnt[fe]) for fe in ord_])


def factor_expr(e):
    n, d = _af(e)
    if not _o(d):
        n, d = _cf(n, d)
        return factor_expr(n) / factor_expr(d)
    res = factor_poly_list(e)
    if res is None:
        if e.tag == 'add' and len(e.terms) >= 2:
            tfs = [list(t.factors) if t.tag == 'mul' else [t] for t in e.terms]
            cm = []
            for f in list(tfs[0]):
                if not _nm(f) and all(f in tf for tf in tfs[1:]):
                    cm.append(f)
                    for tf in tfs: tf.remove(f)
            if cm: return _mm(cm + [_ma([_mm(tf) if tf else ONE for tf in tfs])])
        return e
    cont, fl = res
    if not fl: return cont
    facs = ([] if _o(cont) else [cont]) + [fe if m == 1 else _P(fe, Int(m)) for fe, m in fl]
    return facs[0] if len(facs) == 1 else _mm(facs)


def poly_quo_rem(pe, qe, var_name=None):
    v = var_name or _pick_var(pe + qe)
    pp, pq = _p1(pe, v), _p1(qe, v)
    if pp is None or not pq: return None
    qd, rd = poly1_divmod(pp, pq)
    return (poly1_to_expr(qd, v), poly1_to_expr(rd, v))


def complete_square(e, var_name=None):
    v = var_name or _pick_var(e)
    p = _p1(e, v)
    if p is None or poly1_deg(p) != 2: return None
    a, b, c = _mr(*p.get(2, (0, 1))), _mr(*p.get(1, (0, 1))), _mr(*p.get(0, (0, 1)))
    if _z(b): return None
    sq = _P(Sym(v) + b / (2 * a), TWO)
    t1 = sq if _o(a) else a * sq
    k = c - b ** 2 / (4 * a)
    return t1 if _z(k) else Add((t1, k))


def partfrac_expr(e, var_name=None):
    v = var_name or _pick_var(e)
    num, den = _cf(*_af(e))
    pn, pd = _p1(num, v), _p1(den, v)
    if pn is None or not pd: return e
    if poly1_deg(pd) <= 0: return num / den
    qd, rd = poly1_divmod(pn, pd)
    qe = poly1_to_expr(qd, v)
    if not rd: return qe
    fr = factor_poly_list(poly1_to_expr(pd, v))
    if fr is None: return e
    cont, fl = fr; x, cn, facs = Sym(v), ONE, []
    for cf in (cont.factors if cont.tag == 'mul' else (cont,)):
        if _em(cf): cn = cn * cf
        elif cf == x: facs.append((x, 1))
        elif cf.tag == 'pow' and cf.base == x and cf.exp.tag == 'int' and cf.exp.v > 0: facs.append((x, cf.exp.v))
        else: return e
    facs.extend(fl)
    if not facs or (len(facs) == 1 and facs[0][1] == 1 and _z(qe)): return num / den
    cnr = num_as_rat(cn)
    rs = {d: _r_div(r, cnr) for d, r in rd.items()}
    dp, fps = {0: (1, 1)}, []
    for fe, m in facs:
        fp = _p1(fe, v)
        if fp is None or not (1 <= poly1_deg(fp) <= 2): return e
        fps.append((fe, fp, m))
        for _ in range(m): dp = poly1_mul(dp, fp)
    degd, cols = poly1_deg(dp), []
    for fe, fp, m in fps:
        df, fpw = poly1_deg(fp), {0: (1, 1)}
        for k in range(1, m + 1):
            fpw = poly1_mul(fpw, fp); cof, _ = poly1_divmod(dp, fpw)
            if df == 1: cols.append(cof)
            else: cols.extend([{d + 1: c for d, c in cof.items()}, cof])
    if len(cols) != degd: return e
    sol = solve_linear_rat([[cols[j].get(i, (0, 1)) for j in range(degd)] for i in range(degd)], [rs.get(i, (0, 1)) for i in range(degd)])
    if isinstance(sol, str): return e
    out, idx = ([] if _z(qe) else [qe]), 0
    for fe, fp, m in fps:
        df = poly1_deg(fp)
        for k in range(1, m + 1):
            dk = fe if k == 1 else _P(fe, Int(k))
            if df == 1:
                c = _mr(*sol[idx]); idx += 1
                if not _z(c): out.append(c / dk)
            else:
                nt = _mr(*sol[idx]) * x + _mr(*sol[idx + 1]); idx += 2
                if not _z(nt): out.append(nt / dk)
    return ZERO if not out else (out[0] if len(out) == 1 else _ma(out))
