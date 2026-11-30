# FlowEvo CAS Algebra Engine (lazy-loaded by fecas)
import math
import fecore as fc
from fecore import (Int, Rat, Flt, Sym, Add, Pow, Call, Rel, Vec, Mat, Lst, Str, ZERO, ONE, NEG_ONE, TWO, HALF, PI, E, I, OO, NEG_OO, UNDEF, igcd, ilcm, isqrt_floor, iroot_exact, is_num, is_exact_num, is_zero, is_one, is_neg_one, is_neg_num, is_inf, num_as_rat, num_val, mk_rat, mk_mul, mk_add, has_sym, free_vars, subst, expr_size, eval_call_basic, _split_coeff)
from feparse import (eval_complex, eval_num_ast as eval_num, to_str, expr_to_poly_1var, poly1_mul, poly1_deg, poly1_divmod, poly1_gcd, poly1_to_expr, expr_to_mpoly, mpoly_to_expr, _r_add, _r_sub, _r_mul, _r_div, _monom_mul)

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

def _pick_var(e, default='x'):
    vs = _fv(e)
    if not vs or default in vs: return default
    for c in ('x', 't', 'y', 'n', 'u', 'theta'):
        if c in vs: return c
    return sorted(vs)[0]

# ---- Expansion & Rational Combination ----

def _mul2(a, b):
    if a.tag == 'add' and b.tag == 'add':
        return _ma([t1 * t2 for t1 in a.terms for t2 in b.terms]) if len(a.terms) * len(b.terms) <= 200 else a * b
    if a.tag == 'add': return _ma([t * b for t in a.terms])
    if b.tag == 'add': return _ma([a * t for t in b.terms])
    return a * b

def expand_expr(e):
    t = e.tag
    if t in ('int', 'rat', 'flt', 'sym', 'str'): return e
    if t == 'add': return _ma([expand_expr(x) for x in e.terms])
    if t == 'pow':
        b, ex = expand_expr(e.base), expand_expr(e.exp)
        if b.tag == 'add' and ex.tag == 'int' and 2 <= ex.v <= 16:
            acc = b
            for _ in range(ex.v - 1): acc = _mul2(acc, b)
            return acc
        return b ** ex
    if t == 'mul':
        nf, df = [], []
        for f in e.factors:
            ef = expand_expr(f)
            (df if (ef.tag == 'pow' and _em(ef.exp) and _ng(ef.exp)) else nf).append(ef)
        acc = ONE
        for f in nf: acc = _mul2(acc, f)
        if not df: return acc
        dp = _mm(df)
        return _ma([x * dp for x in acc.terms]) if acc.tag == 'add' else acc * dp
    if t == 'call': return _ec(e.name, tuple(expand_expr(a) for a in e.args))
    if t == 'rel': return Rel(e.op, expand_expr(e.lhs), expand_expr(e.rhs))
    return e

_ex = expand_expr

def _af(e):
    t = e.tag
    if t == 'rat': return (Int(e.p), Int(e.q))
    if t in ('int', 'flt', 'sym', 'str'): return (e, ONE)
    if t == 'pow':
        if _em(e.exp) and _ng(e.exp): return (ONE, e.base ** (-e.exp))
        if e.exp.tag == 'int' and e.exp.v > 0:
            nb, db = _af(e.base)
            if not _o(db): return (nb ** e.exp, db ** e.exp)
        return (e, ONE)
    if t == 'mul':
        num, den = ONE, ONE
        for f in e.factors:
            nf, df = _af(f); num, den = num * nf, den * df
        return (num, den)
    if t == 'add':
        num, den = ZERO, ONE
        for x in e.terms:
            nt, dt = _af(x)
            if dt == den: num = num + nt
            else: num, den = _mul2(num, dt) + _mul2(nt, den), den * dt
        return (num, den)
    return (e, ONE)

def _cf(num, den):
    if _z(num): return (ZERO, ONE)
    if _o(den): return (num, ONE)
    if num == den: return (ONE, ONE)
    if num == -den: return (NEG_ONE, ONE)
    vs = _fv(num) | _fv(den)
    if len(vs) == 1:
        v = next(iter(vs))
        pn, pd = _p1(num, v), _p1(den, v)
        if pn is not None and pd:
            g = poly1_gcd(pn, pd)
            if poly1_deg(g) >= 1: pn, _ = poly1_divmod(pn, g); pd, _ = poly1_divmod(pd, g)
            ld = 1
            for c in list(pn.values()) + list(pd.values()): ld = ilcm(ld, c[1])
            inp = {d: c[0] * (ld // c[1]) for d, c in pn.items()}
            idp = {d: c[0] * (ld // c[1]) for d, c in pd.items()}
            gc = 0
            for c in list(inp.values()) + list(idp.values()): gc = igcd(gc, c)
            if gc > 1:
                inp = {d: c // gc for d, c in inp.items()}
                idp = {d: c // gc for d, c in idp.items()}
            if idp and idp[max(idp.keys())] < 0:
                inp = {d: -c for d, c in inp.items()}
                idp = {d: -c for d, c in idp.items()}
            return (poly1_to_expr({d: (c, 1) for d, c in inp.items()}, v),
                    poly1_to_expr({d: (c, 1) for d, c in idp.items()}, v))
    nl = list(num.factors if num.tag == 'mul' else (num,))
    dl = list(den.factors if den.tag == 'mul' else (den,))
    i = 0
    while i < len(nl):
        if nl[i] in dl: dl.remove(nl[i]); nl.pop(i)
        else: i += 1
    return (_mm(nl) if nl else ONE, _mm(dl) if dl else ONE)

def combine_fraction(e):
    n, d = _cf(*_af(e))
    return n / d

# ---- Exact Rational Linear System Solver ----

def solve_linear_rat(A, b):
    m = len(A)
    if not m: return 'inf'
    n = len(A[0])
    M = [list(A[i]) + [b[i]] for i in range(m)]
    row, pc = 0, []
    for col in range(n):
        piv = next((r for r in range(row, m) if M[r][col][0]), -1)
        if piv < 0: continue
        M[row], M[piv] = M[piv], M[row]
        pv = M[row][col]
        for j in range(col, n + 1): M[row][j] = _r_div(M[row][j], pv)
        for r in range(m):
            if r != row and M[r][col][0]:
                fac = M[r][col]
                for j in range(col, n + 1): M[r][j] = _r_sub(M[r][j], _r_mul(fac, M[row][j]))
        pc.append(col); row += 1
        if row == m: break
    for r in range(row, m):
        if M[r][n][0]: return 'none'
    return 'inf' if len(pc) < n else [M[i][n] for i in range(n)]

# ---- Univariate & Multivariate Polynomial Factoring ----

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
    ord_.sort(key=lambda x: (expr_size(x), to_str(x)))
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

# ---- Polynomial Division, Completing the Square & Partial Fractions ----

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

# ---- Expression Simplification ----

_PYTH2 = (('sin', 'cos', 1), ('sec', 'tan', -1), ('csc', 'cot', -1))
_PYTH1 = (('sin', -1, 'cos', 1), ('cos', -1, 'sin', 1), ('tan', 1, 'sec', 1), ('sec', -1, 'tan', -1), ('cot', 1, 'csc', 1), ('csc', -1, 'cot', -1))
_TMUL = (('tan', 'cos', 'sin'), ('tan', 'cot', None), ('cot', 'sin', 'cos'), ('sec', 'cos', None), ('csc', 'sin', None))

def _ts_add(e):
    if e.tag != 'add': return e
    ts, chg = list(e.terms), True
    while chg:
        chg, sq, ci = False, {}, -1
        for i, t in enumerate(ts):
            if _nm(t): ci = i
            c, cr = _split_coeff(t)
            if cr is not None and cr.tag == 'pow' and cr.exp == TWO and cr.base.tag == 'call' and len(cr.base.args) == 1 and cr.base.name in ('sin', 'cos', 'tan', 'sec', 'cot', 'csc'):
                sq[(cr.base.name, cr.base.args[0])] = (i, c)
        for f1, f2, sg in _PYTH2:
            for (fn, arg), (i1, c1) in list(sq.items()):
                if fn == f1 and (f2, arg) in sq:
                    i2, c2 = sq[(f2, arg)]
                    if (sg == 1 and c1 == c2) or (sg == -1 and c1 == -c2):
                        ts[i1] = c1; ts.pop(i2); chg = True; break
            if chg: break
        if chg:
            e = _ma(ts)
            if e.tag != 'add': return e
            ts = list(e.terms); continue
        if ci >= 0 and len(ts) == 2:
            c0 = ts[ci]
            for (fn, arg), (_, c1) in sq.items():
                for tf, nd, of, osg in _PYTH1:
                    if fn == tf and ((nd == 1 and c1 == c0) or (nd == -1 and c1 == -c0)):
                        return (c0 if osg == 1 else c1) * (_c(of, arg) ** 2)
    return _ma(ts)

def _ts_mul(e):
    if e.tag != 'mul': return e
    fs, chg = list(e.factors), True
    while chg:
        chg = False
        for i, fi in enumerate(fs):
            bi, ei = (fi.base, fi.exp) if fi.tag == 'pow' else (fi, ONE)
            if bi.tag != 'call' or len(bi.args) != 1 or ei.tag != 'int' or ei.v <= 0: continue
            u = bi.args[0]
            for n1, n2, rep in _TMUL:
                if bi.name != n1: continue
                for j, fj in enumerate(fs):
                    if j == i: continue
                    bj, ej = (fj.base, fj.exp) if fj.tag == 'pow' else (fj, ONE)
                    if bj.tag == 'call' and bj.name == n2 and bj.args == (u,) and ej.tag == 'int' and ej.v > 0:
                        k = min(ei.v, ej.v)
                        fs[i], fs[j] = bi ** Int(ei.v - k), bj ** Int(ej.v - k)
                        if rep: fs.append(_c(rep, u) ** Int(k))
                        chg = True; break
                if chg: break
            if chg:
                e = _mm(fs)
                if e.tag != 'mul': return e
                fs = list(e.factors); break
    return _mm(fs)

def _rat_den(e):
    n, d = _af(e)
    if d.tag == 'add' and len(d.terms) == 2 and not _fv(d):
        t0, t1 = d.terms
        if any((t.tag == 'pow' and t.exp == HALF) or (t.tag == 'mul' and any(f.tag == 'pow' and f.exp == HALF for f in t.factors)) for t in (t0, t1)):
            cj = t0 - t1; nd = _ex(d * cj)
            if _em(nd) and not _z(nd): return _ex(n * cj) / nd
    return e

def _ev_rec(e, am='rad'):
    t = e.tag
    if t in ('int', 'rat', 'flt', 'sym', 'str'): return e
    if t == 'add': return _ma([_ev_rec(x, am) for x in e.terms])
    if t == 'mul': return _mm([_ev_rec(x, am) for x in e.factors])
    if t == 'pow': return _ev_rec(e.base, am) ** _ev_rec(e.exp, am)
    if t == 'call': return _ec(e.name, tuple(_ev_rec(a, am) for a in e.args), am)
    if t == 'rel': return Rel(e.op, _ev_rec(e.lhs, am), _ev_rec(e.rhs, am))
    if t in ('lst', 'vec'): return (Lst if t == 'lst' else Vec)(tuple(_ev_rec(x, am) for x in e.items))
    if t == 'mat': return Mat(tuple(tuple(_ev_rec(c, am) for c in r) for r in e.rows))
    return e

def _keep_fac(e):
    if e.tag != 'mul': return False
    return (any(f.tag == 'add' or (f.tag == 'pow' and f.base.tag == 'add') for f in e.factors)
            and all(_nm(f) or expr_to_mpoly(f) is not None for f in e.factors)
            and sum(1 for f in e.factors if not _nm(f)) >= 2)

def simplify_expr(e, angle_mode='rad', keep_factored=False):
    e = _ev_rec(e, angle_mode)
    if e.tag in ('int', 'rat', 'flt', 'sym', 'str', 'rel', 'lst', 'vec', 'set', 'mat'): return e
    if keep_factored and _keep_fac(e): return e
    if e.tag == 'add': e = _ts_add(_ma([simplify_expr(x, angle_mode) for x in e.terms]))
    elif e.tag == 'mul': e = _ts_mul(_mm([simplify_expr(x, angle_mode) for x in e.factors]))
    elif e.tag == 'pow': e = simplify_expr(e.base, angle_mode) ** simplify_expr(e.exp, angle_mode)
    elif e.tag == 'call': e = _ec(e.name, tuple(simplify_expr(a, angle_mode) for a in e.args), angle_mode)
    e = _rat_den(e)
    if e.tag in ('add', 'mul', 'pow') and expr_size(e) <= 80:
        cb = combine_fraction(e)
        if cb != UNDEF and expr_size(cb) < expr_size(e):
            e = _ts_add(cb) if cb.tag == 'add' else (_ts_mul(cb) if cb.tag == 'mul' else cb)
        n, d = _af(e)
        if not _o(d):
            sn = _ts_add(n) if n.tag == 'add' else n
            sd = _ts_add(d) if d.tag == 'add' else d
            if sn != n or sd != d: e = _ts_mul(sn / sd)
    return e

_S = simplify_expr

# ---- Equations, Systems & Inequalities ----

def _dedup(lst):
    out = []
    for x in lst:
        if x not in out: out.append(x)
    return out

def _zchk(expr, v, val, am='rad'):
    try:
        s = _S(_sb(expr, v, val), am)
        if _z(s): return True
        cv = eval_complex(s, None, am)
        return cv is not None and abs(cv) < 1e-6
    except Exception: return False

def _slin(e, v):
    a, b, x = ZERO, ZERO, Sym(v)
    ex = _ex(e)
    for t in (ex.terms if ex.tag == 'add' else (ex,)):
        if not _hv(t, v): b = b + t
        elif t == x: a = a + 1
        elif t.tag == 'mul' and x in t.factors:
            c = _mm([f for f in t.factors if f != x])
            if _hv(c, v): return None
            a = a + c
        else: return None
    return None if _z(a) else _S(-b / a)

def _squad(e, v, ac=False):
    a, b, c, x = ZERO, ZERO, ZERO, Sym(v)
    x2, ex = _P(x, TWO), _ex(e)
    for t in (ex.terms if ex.tag == 'add' else (ex,)):
        if not _hv(t, v): c = c + t
        elif t == x: b = b + 1
        elif t == x2: a = a + 1
        elif t.tag == 'mul' and (x2 in t.factors or x in t.factors):
            is2 = x2 in t.factors
            r = _mm([f for f in t.factors if f != (x2 if is2 else x)])
            if _hv(r, v): return None
            if is2: a = a + r
            else: b = b + r
        else: return None
    if _z(a): return None
    dc = _S(b ** 2 - 4 * a * c); dv = _en(dc, {})
    if dv is not None and dv < -1e-12:
        if not ac: return []
        sq = I * ((-dc) ** HALF)
    else: sq = dc ** HALF
    ta = 2 * a
    return [_S(-b / ta)] if _z(sq) else _dedup([_S((-b + sq) / ta), _S((-b - sq) / ta)])

def _fnode(e, pred):
    if pred(e): return e
    t = e.tag
    ch = e.terms if t == 'add' else (e.factors if t == 'mul' else ((e.base, e.exp) if t == 'pow' else (e.args if t == 'call' else ())))
    for x in ch:
        r = _fnode(x, pred)
        if r is not None: return r
    return None

def _rsub(e, tgt, rep):
    if e == tgt: return rep
    t = e.tag
    if t == 'add': return _ma([_rsub(x, tgt, rep) for x in e.terms])
    if t == 'mul': return _mm([_rsub(x, tgt, rep) for x in e.factors])
    if t == 'pow': return _rsub(e.base, tgt, rep) ** _rsub(e.exp, tgt, rep)
    if t == 'call': return _ec(e.name, tuple(_rsub(a, tgt, rep) for a in e.args))
    return e

def _clogs(e):
    if e.tag != 'add': return e
    for lf in ('ln', 'log', 'logb'):
        lt, ot, bb = [], [], None
        for t in e.terms:
            c, cr = _split_coeff(t)
            if cr is not None and cr.tag == 'call' and cr.name == lf and _em(c):
                if lf == 'logb':
                    if bb is None: bb = cr.args[1]
                    (lt.append((c, cr.args[0])) if cr.args[1] == bb else ot.append(t))
                else: lt.append((c, cr.args[0]))
            else: ot.append(t)
        if len(lt) >= 2:
            pr = ONE
            for c, a in lt: pr = pr * (a ** c)
            return _ma([(_c('logb', pr, bb) if lf == 'logb' else _c(lf, pr))] + ot)
    return e

def _strig(fn, arg, val, v, am='rad'):
    vn = _en(val, {}, angle_mode=am)
    if vn is None: return []
    tpi = Int(360) if am == 'deg' else 2 * PI
    piv = Int(180) if am == 'deg' else PI
    angs = []
    if fn in ('csc', 'sec'):
        if abs(vn) < 1e-12: return []
        fn, val, vn = ('sin' if fn == 'csc' else 'cos'), ONE / val, 1.0 / vn
    elif fn == 'cot':
        if abs(vn) < 1e-12: angs = [piv / 2, Rat(3, 2) * piv]
        else: fn, val, vn = 'tan', ONE / val, 1.0 / vn
    if not angs:
        if fn in ('sin', 'cos') and abs(vn) > 1.0 + 1e-9: return []
        a0 = _ec('a' + fn, (val,), am)
        angs = [a0, _S((piv - a0) if fn == 'sin' else ((tpi - a0) if fn == 'cos' else (a0 + piv)), am)]
    sols, pnum = [], (360.0 if am == 'deg' else 2.0 * math.pi)
    _pa = _p1(arg, v)
    if _pa is not None and poly1_deg(_pa) <= 1:
        _c1 = _pa.get(1)
        mn = (_c1[0] / _c1[1]) if _c1 else 0.0
    else:
        import fecalc as _fcl
        m = _fcl.diff_expr(arg, v); mn = _en(m, {}) if not _hv(m, v) else None
    per, np = (piv if fn == 'tan' else tpi), (int(abs(mn)) + 1 if (mn is not None and 1 <= abs(mn) <= 8) else 1)
    for a in angs:
        for k in range(-np, np + 2):
            r = _slin(arg - _S(a + Int(k) * per, am), v)
            if r is None: continue
            rv = _en(r, {}, angle_mode=am)
            if rv is not None and -1e-7 <= rv < pnum - 1e-7: sols.append(ZERO if abs(rv) < 1e-9 else r)
    sols = _dedup(sols); sols.sort(key=lambda s: _en(s, {}, angle_mode=am) or 0.0)
    return sols

def solve_1var(eq, v, allow_complex=False, angle_mode='rad', depth=0):
    if depth > 6: return []
    f = (eq.lhs - eq.rhs) if (eq.tag == 'rel' and eq.op == '=') else eq
    of = f; f = _clogs(f); num, den = _cf(*_af(f))
    rec = lambda e2, vv=v, ac=allow_complex: solve_1var(e2, vv, ac, angle_mode, depth + 1)
    poles = rec(den, v, False) if _hv(den, v) else []
    def _flt(sols):
        out = []
        for s in sols:
            sv = eval_complex(s, None, angle_mode)
            if any(s == p or (sv is not None and eval_complex(p, None, angle_mode) is not None and abs(sv - eval_complex(p, None, angle_mode)) < 1e-8) for p in poles): continue
            out.append(s)
        return _dedup(out)
    if num.tag == 'mul':
        sols = []
        for fac in num.factors:
            if _hv(fac, v): sols.extend(rec(fac))
        return _flt(sols)
    if num.tag == 'pow' and _em(num.exp) and not _ng(num.exp) and _hv(num.base, v): return _flt(rec(num.base))
    lin = _slin(num, v)
    if lin is not None: return _flt([lin])
    qd = _squad(num, v, allow_complex)
    if qd is not None: return _flt(qd)
    p1 = _p1(num, v)
    if p1 is not None and poly1_deg(p1) >= 2:
        deg = poly1_deg(p1)
        if len(p1) == 2 and 0 in p1:
            rhs = -_mr(*p1[0]) / _mr(*p1[deg]); rv = _en(rhs, {})
            if deg & 1: return _flt([rhs ** Rat(1, deg)])
            if rv is not None and rv > 0: r = rhs ** Rat(1, deg); return _flt([r, -r])
            return _flt([ZERO]) if rv == 0 else []
        fr = factor_poly_list(num)
        if fr is not None:
            sols = [ZERO] if _hv(fr[0], v) else []
            for fe, _ in fr[1]:
                fd = poly1_deg(_p1(fe, v) or {})
                if fd == 1:
                    r = _slin(fe, v)
                    if r is not None: sols.append(r)
                elif fd == 2: sols.extend(_squad(fe, v, allow_complex) or [])
                else: sols.extend(_nroots(fe, v, angle_mode))
            return _flt(sols)
    ac = _fnode(num, lambda n: n.tag == 'call' and n.name == 'abs' and _hv(n, v))
    if ac is not None:
        u = ac.args[0]
        return _flt([c for c in _dedup(rec(_rsub(num, ac, u), v, False) + rec(_rsub(num, ac, -u), v, False)) if _zchk(of, v, c, angle_mode)])
    sq = _fnode(num, lambda n: n.tag == 'pow' and n.exp == HALF and _hv(n.base, v))
    if sq is not None:
        tv = _slin(_rsub(num, sq, Sym('_r')), '_r')
        if tv is not None: return _flt([c for c in rec(sq.base - tv ** 2, v, False) if _zchk(of, v, c, angle_mode)])
    lc = _fnode(num, lambda n: n.tag == 'call' and n.name in ('ln', 'log', 'logb') and _hv(n, v))
    if lc is not None:
        sub = _rsub(num, lc, Sym('_l'))
        if not _hv(sub, v):
            bb = E if lc.name == 'ln' else (Int(10) if lc.name == 'log' else lc.args[1])
            cs = []
            for lv in rec(sub, '_l', False): cs.extend(rec(lc.args[0] - bb ** lv, v, False))
            return _flt([c for c in cs if _zchk(of, v, c, angle_mode)])
    ex = _fnode(num, lambda n: n.tag == 'pow' and not _hv(n.base, v) and _hv(n.exp, v))
    if ex is not None:
        tmp = Sym('_e'); sub = _rsub(_rsub(num, ex, tmp), ex.base ** (2 * ex.exp), tmp ** 2)
        if not _hv(sub, v):
            cs = []
            for ev in rec(sub, '_e', False):
                en = _en(ev, {})
                if en is not None and en <= 0: continue
                lg = _ec('ln', (ev,)) if ex.base == E else (_ec('log', (ev,)) if ex.base == Int(10) else _ec('logb', (ev, ex.base)))
                cs.extend(rec(ex.exp - lg, v, False))
            return _flt(cs)
    tc = _fnode(num, lambda n: n.tag == 'call' and n.name in ('sin', 'cos', 'tan', 'csc', 'sec', 'cot') and _hv(n, v))
    if tc is not None:
        sub = _rsub(num, tc, Sym('_t'))
        if not _hv(sub, v):
            cs = []
            for tv in rec(sub, '_t', False): cs.extend(_strig(tc.name, tc.args[0], tv, v, angle_mode))
            return _flt(cs)
    return _flt(_nroots(num, v, angle_mode)) if not (_fv(num) - {v}) else []

_s1 = solve_1var

def _nroots(e, v, am='rad'):
    rs, px, py = [], -20.0, _en(e, {v: -20.0}, angle_mode=am)
    for k in range(1, 161):
        cx = -20.0 + k * 0.25; cy = _en(e, {v: cx}, angle_mode=am)
        if py is not None and cy is not None:
            if abs(cy) < 1e-11: rs.append(cx)
            elif py * cy < 0:
                lo, hi, yl = px, cx, py
                for _ in range(45):
                    mid = 0.5 * (lo + hi); ym = _en(e, {v: mid}, angle_mode=am)
                    if ym is None: break
                    if abs(ym) < 1e-12: lo = hi = mid; break
                    if yl * ym <= 0: hi = mid
                    else: lo, yl = mid, ym
                r = 0.5 * (lo + hi); yr = _en(e, {v: r}, angle_mode=am)
                if yr is not None and abs(yr) < 1e-5: rs.append(r)
        px, py = cx, cy
    out = []
    for r in rs:
        if any(abs(r - num_val(c)) < 1e-5 for c in out): continue
        ri = round(r); out.append(Int(int(ri)) if abs(r - ri) < 1e-7 else Flt(r))
    return out

def solve_system(eqs, var_list, angle_mode='rad'):
    vns = [v.name if v.tag == 'sym' else str(v) for v in var_list]
    n, A, b = len(vns), [], []
    for eq in eqs:
        f = _ex((eq.lhs - eq.rhs) if eq.tag == 'rel' else eq)
        row, cn = [(0, 1)] * n, (0, 1)
        for t in (f.terms if f.tag == 'add' else (f,)):
            c, cr = _split_coeff(t); crr = num_as_rat(c)
            if crr is None: return None
            if cr is None: cn = _r_add(cn, crr)
            elif cr.tag == 'sym' and cr.name in vns: idx = vns.index(cr.name); row[idx] = _r_add(row[idx], crr)
            else: return None
        A.append(row); b.append((-cn[0], cn[1]))
    sol = solve_linear_rat(A, b)
    if sol == 'none': return Str('no solution')
    if sol == 'inf': return Str('infinitely many solutions')
    return Lst(tuple(Rel('=', Sym(vns[i]), _mr(*sol[i])) for i in range(n)))

def solve_ineq(rel, var_name=None, angle_mode='rad'):
    v = var_name or _pick_var(rel)
    op, f = rel.op, rel.lhs - rel.rhs; num, den = _cf(*_af(f))
    crit = []
    for z in _s1(num, v, False, angle_mode):
        zv = _en(z, {}, angle_mode=angle_mode)
        if zv is not None: crit.append((zv, z, False))
    if _hv(den, v):
        for p in _s1(den, v, False, angle_mode):
            pv = _en(p, {}, angle_mode=angle_mode)
            if pv is not None: crit.append((pv, p, True))
    crit.sort(key=lambda x: x[0])
    uniq = []
    for cv, ce, ip in crit:
        if uniq and abs(cv - uniq[-1][0]) < 1e-8:
            if ip: uniq[-1] = (cv, ce, True)
        else: uniq.append((cv, ce, ip))
    inc, pts, ivs = op in ('<=', '>='), [(-math.inf, NEG_OO, True)] + uniq + [(math.inf, OO, True)], []
    for i in range(len(pts) - 1):
        lv, le, lp = pts[i]; rv, re, rp = pts[i + 1]
        tx = 0.0 if (lv == -math.inf and rv == math.inf) else (rv - 1.0 if lv == -math.inf else (lv + 1.0 if rv == math.inf else 0.5 * (lv + rv)))
        yv = _en(f, {v: tx}, angle_mode=angle_mode)
        if yv is not None and ((op == '<' and yv < -1e-11) or (op == '<=' and yv <= 1e-11) or (op == '>' and yv > 1e-11) or (op == '>=' and yv >= -1e-11)):
            ivs.append([le, re, 1 if (inc and not lp and lv != -math.inf) else 0, 1 if (inc and not rp and rv != math.inf) else 0])
    mg = []
    for iv in ivs:
        if mg and mg[-1][1] == iv[0] and mg[-1][3] == 1 and iv[2] == 1: mg[-1][1], mg[-1][3] = iv[1], iv[3]
        else: mg.append(iv)
    if inc:
        for zv, ze, ip in uniq:
            if not ip and not any((iv[0] == ze and iv[2] == 1) or (iv[1] == ze and iv[3] == 1) or
                                  ((-math.inf if _in(iv[0]) == -1 else (_en(iv[0], {}) or 0.0)) < zv <
                                   (math.inf if _in(iv[1]) == 1 else (_en(iv[1], {}) or 0.0))) for iv in mg):
                mg.append([ze, ze, 1, 1])
    if not mg: return Str('no solution')
    res = [_c('interval', iv[0], iv[1], Int(iv[2]), Int(iv[3])) for iv in mg]
    return res[0] if len(res) == 1 else _c('union', *res)

