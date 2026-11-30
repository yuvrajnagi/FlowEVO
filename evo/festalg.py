# festalg.py - FlowEvo Factoring, Polynomial Division, Equation & Inequality Steps (lazy-loaded)
import math
from festep import (
    _PI, _MPoly, _ceval, _eval_num_str, _find_vars, _fnum, _gcd, _icbrt,
    _isqrt, _lcm, _mgcd, _mmul, _mstr, _no, _norm, _ok, _pcall, _ppoly,
    _qa, _qd, _qm, _qn, _qneg, _qs, _qstr, _split, _srad, _st, _unpar,
)

# =========================================================================
# 2. FACTORING ENGINE (FlowCE 3.0 Rules + Exact Equivalence Check)
# =========================================================================

def _gcf(p):
    if p.is_zero():
        return (1, 1), (), p
    mg = _mgcd(list(p.terms))
    gn = ld = None
    for q in p.terms.values():
        gn = abs(q[0]) if gn is None else _gcd(gn, abs(q[0]))
        ld = q[1] if ld is None else _lcm(ld, q[1])
    qg = _qn(gn, ld)
    if p.lc()[0] < 0:
        qg = _qneg(qg)
    return qg, mg, p.dmon(qg, mg)


def _mfstr(q, m):
    ms = _mstr(m)
    if not ms:
        return _qstr(q)
    if q == (1, 1):
        return ms
    if q == (-1, 1):
        return '-' + ms
    return ('%d*%s' % (q[0], ms)) if q[1] == 1 else ('(%s)*%s' % (_qstr(q), ms))


def _fprod(sq, mg, facs):
    grp = []
    for f in facs:
        for i, (fp, c) in enumerate(grp):
            if fp.eq(f):
                grp[i] = (fp, c + 1)
                break
        else:
            grp.append((f, 1))
    parts = []
    neg = sq[0] < 0
    aq = (-sq[0], sq[1]) if neg else sq
    if mg:
        ms = _mfstr(aq, mg)
        parts.append(('-' + ms) if neg else ms)
    elif aq != (1, 1):
        qs = _qstr(aq)
        parts.append(('-' + qs) if neg else qs)
    elif neg:
        parts.append('-')
    for fp, c in grp:
        fs = fp.to_str()
        pc = '(%s)' % fs if (len(fp.terms) > 1 or fs.startswith('-')) else fs
        if c > 1:
            pc = '%s^%d' % (pc, c)
        if parts and parts[-1] == '-':
            parts[-1] = '-' + pc
        else:
            parts.append(pc)
    return '*'.join(parts) if parts else '1'


def _vprod(orig, sq, mg, facs):
    pr = _MPoly({mg: sq})
    for f in facs:
        pr = pr.mul(f)
    return pr.eq(orig)


def _try_binom(p, steps):
    if len(p.terms) != 2:
        return None
    m1, m2 = p.ckeys()
    c1, c2 = p.terms[m1], p.terms[m2]
    if c1[0] < 0 and c2[0] > 0:
        m1, m2, c1, c2 = m2, m1, c2, c1

    def rt(c, m, k):
        if k == 2:
            if c[0] < 0:
                return None
            rn, rd = _isqrt(c[0]), _isqrt(c[1])
            if rn < 0 or rd < 0:
                return None
        else:
            rn, rd = _icbrt(c[0]), _icbrt(c[1])
            if rn is None or rd is None:
                return None
        rm = []
        for v, e in m:
            if e % k != 0:
                return None
            rm.append((v, e // k))
        return _MPoly({tuple(rm): _qn(rn, rd)})

    if c1[0] > 0 and c2[0] < 0:
        A, B = rt(c1, m1, 2), rt(_qneg(c2), m2, 2)
        if A is not None and B is not None:
            f1, f2 = A.sub(B), A.add(B)
            steps.append(_st('Difference of squares', 'a^2 - b^2 = (a - b)*(a + b) with a=%s, b=%s' % (A.to_str(), B.to_str()), p.to_str(), '(%s)*(%s)' % (f1.to_str(), f2.to_str())))
            return [f1, f2]
    if c1[0] > 0:
        is_s = c2[0] > 0
        A, B = rt(c1, m1, 3), rt(c2 if is_s else _qneg(c2), m2, 3)
        if A is not None and B is not None:
            A2, AB, B2 = A.mul(A), A.mul(B), B.mul(B)
            if is_s:
                f1, f2 = A.add(B), A2.sub(AB).add(B2)
                rl, ds = 'Sum of cubes', 'a^3 + b^3 = (a + b)*(a^2 - ab + b^2) (SOAP: +, -, +)'
            else:
                f1, f2 = A.sub(B), A2.add(AB).add(B2)
                rl, ds = 'Difference of cubes', 'a^3 - b^3 = (a - b)*(a^2 + ab + b^2) (SOAP: -, +, +)'
            steps.append(_st(rl, ds, p.to_str(), '(%s)*(%s)' % (f1.to_str(), f2.to_str())))
            return [f1, f2]
    return None


def _try_trinom(p, steps):
    if len(p.terms) != 3 or any(q[1] != 1 for q in p.terms.values()):
        return None
    ks = list(p.terms)
    ck = p.ckeys()
    tr = None
    for i in range(3):
        for j in range(i + 1, 3):
            k = 3 - i - j
            if _mmul(ks[k], ks[k]) == _mmul(ks[i], ks[j]):
                mA, mC, mB = ks[i], ks[j], ks[k]
                if ck.index(mA) > ck.index(mC):
                    mA, mC = mC, mA
                tr = (mA, mB, mC)
                break
        if tr:
            break
    if not tr:
        return None
    mA, mB, mC = tr
    if any(e % 2 for _, e in mA) or any(e % 2 for _, e in mC):
        return None
    U = _MPoly({tuple((v, e // 2) for v, e in mA): (1, 1)})
    V = _MPoly({tuple((v, e // 2) for v, e in mC): (1, 1)})
    a, b, c = p.terms[mA][0], p.terms[mB][0], p.terms[mC][0]
    if a < 0:
        return None
    if a > 0 and c > 0:
        sa, sc = _isqrt(a), _isqrt(c)
        if sa > 0 and sc > 0 and abs(b) == 2 * sa * sc:
            sg = 1 if b > 0 else -1
            f = U.scale((sa, 1)).add(V.scale((sg * sc, 1)))
            ch = '+' if sg > 0 else '-'
            steps.append(_st('Perfect square trinomial', 'a^2 %s 2ab + b^2 = (a %s b)^2' % (ch, ch), p.to_str(), '(%s)^2' % f.to_str()))
            return [f, f]
    ac = a * c
    disc = b * b - 4 * ac
    sd = _isqrt(disc)
    if sd < 0 or (b + sd) % 2 != 0:
        return None
    r, sv = (b + sd) // 2, (b - sd) // 2
    if r * sv != ac or r + sv != b:
        return None
    if a == 1:
        f1, f2 = U.add(V.scale((r, 1))), U.add(V.scale((sv, 1)))
        steps.append(_st('Factor trinomial', 'Product %d, sum %d: %d and %d' % (c, b, r, sv), p.to_str(), '(%s)*(%s)' % (f1.to_str(), f2.to_str())))
        return [f1, f2]
    g1 = _gcd(a, abs(r))
    p1, q1 = a // g1, r // g1
    g2 = sv // p1 if (p1 and sv % p1 == 0) else _gcd(abs(sv), abs(c))
    f1 = U.scale((g1, 1)).add(V.scale((g2, 1)))
    f2 = U.scale((p1, 1)).add(V.scale((q1, 1)))
    if not f1.mul(f2).eq(p):
        f1 = U.scale((g1, 1)).sub(V.scale((g2, 1)))
        if not f1.mul(f2).eq(p):
            return None
    sp_s = ('%s + %s + %s + %s' % (_MPoly({mA: (a, 1)}).to_str(), _MPoly({mB: (r, 1)}).to_str(), _MPoly({mB: (sv, 1)}).to_str(), _MPoly({mC: (c, 1)}).to_str())).replace('+ -', '- ')
    steps.append(_st('Split the middle term (ac method)', 'a*c=%d: %d*%d=%d and %d+%d=%d' % (ac, r, sv, ac, r, sv, b), p.to_str(), sp_s))
    steps.append(_st('Factor by grouping', 'Pull common factor (%s)' % f2.to_str(), sp_s, '(%s)*(%s)' % (f1.to_str(), f2.to_str())))
    return [f1, f2]


def _try_group4(p, steps, keep_ord=True):
    if len(p.terms) != 4:
        return None
    ks = [m for m in p.order if m in p.terms] if keep_ord else p.ckeys()
    if len(ks) != 4:
        return None
    ts = [_MPoly({m: p.terms[m]}, [m]) for m in ks]
    for (i1, i2), (j1, j2), rearr in (((0, 1), (2, 3), False), ((0, 2), (1, 3), True), ((0, 3), (1, 2), True)):
        g1, g2 = ts[i1].add(ts[i2]), ts[j1].add(ts[j2])
        q1, m1, r1 = _gcf(g1)
        q2, m2, r2 = _gcf(g2)
        if r1.eq(r2.neg()):
            q2, r2 = _qneg(q2), r1
        elif not r1.eq(r2):
            continue
        f1, f2 = _MPoly({m1: q1}).add(_MPoly({m2: q2})), r1
        if f1.is_const() or f2.is_const() or not f1.mul(f2).eq(p):
            continue
        os = p.to_str(keep_ord)
        if rearr:
            rs = '%s + %s' % (g1.to_str(True), g2.to_str(True))
            steps.append(_st('Rearrange the terms', 'Reorder terms so pairs share a common factor', os, rs))
        pair_s = '(%s) + (%s)' % (g1.to_str(True), g2.to_str(True))
        mid_s = ('%s*(%s) + %s*(%s)' % (_mfstr(q1, m1), f2.to_str(), _mfstr(q2, m2), f2.to_str())).replace('+ -', '- ')
        steps.append(_st('Factor by grouping', 'Factor out common binomial (%s)' % f2.to_str(), pair_s, '(%s)*(%s)' % (f1.to_str(), f2.to_str()), [_st('Factor each pair', 'Pull GCF from each pair', pair_s, mid_s)]))
        return [f1, f2]
    return None


def _try_rroot(p, steps):
    vs = p.vars()
    if len(vs) != 1 or any(q[1] != 1 for q in p.terms.values()):
        return None
    v = vs[0]
    deg = p.deg(v)
    if deg < 3 or deg > 8:
        return None
    cs = [0] * (deg + 1)
    for m, q in p.terms.items():
        cs[deg - (m[0][1] if m else 0)] = q[0]
    an, a0 = abs(cs[0]), abs(cs[-1])
    if a0 == 0 or an == 0 or a0 > 2000 or an > 200:
        return None

    def divs(n):
        ds, d = [], 1
        while d * d <= n:
            if n % d == 0:
                ds.append(d)
                if d * d != n:
                    ds.append(n // d)
            d += 1
        return sorted(ds)

    for pn in divs(a0):
        for qd in divs(an):
            if _gcd(pn, qd) != 1:
                continue
            for sg in (1, -1):
                rv = (sg * pn, qd)
                val = (0, 1)
                for cf in cs:
                    val = _qa(_qm(val, rv), (cf, 1))
                if val[0] == 0:
                    qc, rem = [], (0, 1)
                    for cf in cs[:-1]:
                        rem = _qa(_qm(rem, rv), (cf, 1))
                        qc.append(rem)
                    qi = []
                    for x in qc:
                        qq = _qd(x, (qd, 1))
                        if qq[1] != 1:
                            qi = None
                            break
                        qi.append(qq[0])
                    if qi is None:
                        continue
                    f1 = _MPoly({((v, 1),): (qd, 1), (): (-sg * pn, 1)})
                    t2 = {(((v, deg - 1 - i),) if deg - 1 - i > 0 else ()): (cf, 1) for i, cf in enumerate(qi) if cf != 0}
                    f2 = _MPoly(t2)
                    if not f1.mul(f2).eq(p):
                        continue
                    steps.append(_st('Rational Root Theorem', 'P(%s) = 0, so (%s) is a factor' % (_qstr(rv), f1.to_str()), p.to_str(), '(%s)*(%s)' % (f1.to_str(), f2.to_str())))
                    return [f1, f2]
    return None


def factor_steps(expr_str):
    orig = _ppoly(expr_str)
    prob = 'factor(%s)' % expr_str
    if orig is None or orig.is_zero() or orig.is_const():
        return _no('Factoring', prob)
    steps = []
    if any(q[1] != 1 for q in orig.terms.values()) and len(orig.terms) == 2:
        st0 = []
        r0 = _try_binom(orig, st0)
        if r0 is not None and _vprod(orig, (1, 1), (), r0):
            return _ok('Factoring', prob, _fprod((1, 1), (), r0), st0, ['Special Pattern'])
    qg, mg, rem = _gcf(orig)
    did_g = (qg != (1, 1) or mg != ())
    if did_g:
        steps.append(_st('Factor out the greatest common factor', 'Pull out GCF = ' + _mfstr(qg, mg), orig.to_str(True), _fprod(qg, mg, [rem])))
    q, facs, first = [rem], [], True
    while q:
        cur = q.pop(0)
        if cur.is_const():
            qg = _qm(qg, cur.cval())
            continue
        if cur.lc()[0] < 0:
            qg, cur = _qneg(qg), cur.neg()
        sub = None
        nt = len(cur.terms)
        if nt == 2:
            sub = _try_binom(cur, steps)
        elif nt == 3:
            sub = _try_trinom(cur, steps)
        elif nt == 4:
            sub = _try_group4(cur, steps, first and not did_g)
        if sub is None and len(cur.vars()) == 1 and cur.tdeg() >= 3:
            sub = _try_rroot(cur, steps)
        first = False
        if sub is not None:
            for ch in sub:
                cq, cm, cr = _gcf(ch)
                qg, mg = _qm(qg, cq), _mmul(mg, cm)
                if not cr.is_const():
                    q.append(cr)
        else:
            facs.append(cur)
    if not _vprod(orig, qg, mg, facs):
        return _no('Factoring', prob)
    if not did_g and len(facs) == 1:
        os = orig.to_str()
        steps.append(_st('Does not factor further', 'Irreducible over the rationals', os, os))
        return _ok('Factoring', prob, os, steps, ['Irreducibility Check'])
    ans = _fprod(qg, mg, facs)
    if len(steps) > 1 or (did_g and len(facs) > 1):
        steps.append(_st('Complete factorization', 'Combine all factors', None, ans))
    steps.append(_st('Check: multiply the factors', 'Expanding gives original polynomial', ans, orig.to_str()))
    return _ok('Factoring', prob, ans, steps, ['Factoring'])


# =========================================================================
# 3. POLYNOMIAL DIVISION (Long Division & Synthetic Division)
# =========================================================================

def _dense1(p, v):
    d = p.deg(v)
    c = [(0, 1)] * (d + 1)
    for m, q in p.terms.items():
        c[d - (m[0][1] if m else 0)] = q
    return c


def _from_dense(cs, v):
    d = len(cs) - 1
    return _MPoly({(((v, d - i),) if d - i > 0 else ()): q for i, q in enumerate(cs) if q[0] != 0})


def poly_div_steps(ns, ds, var=None, mi=0):
    P, D = _ppoly(ns), _ppoly(ds)
    prob = '(%s)/(%s)' % (ns, ds)
    if P is None or D is None or D.is_zero():
        return _no('Polynomial Division', prob)
    vs = sorted(set(P.vars()) | set(D.vars()))
    if len(vs) != 1:
        return _no('Polynomial Division', prob)
    v = var or vs[0]
    pc, dc = _dense1(P, v), _dense1(D, v)
    dp, dd = len(pc) - 1, len(dc) - 1
    if dd < 1 or dp < dd:
        return _no('Polynomial Division', prob)
    methods = ['Long Division', 'Synthetic Division'] if dd == 1 else ['Long Division']
    mi %= len(methods)
    prob = '(%s)/(%s)' % (P.to_str(), D.to_str())
    steps = []
    if mi == 1 and dd == 1:
        ad, bd = dc[0], dc[1]
        cr = _qd(_qneg(bd), ad)
        steps.append(_st('Find divisor root', 'Set %s = 0' % D.to_str(), D.to_str() + ' = 0', '%s = %s' % (v, _qstr(cr))))
        steps.append(_st('Dividend coefficients', 'Descending powers with 0 placeholders', P.to_str(), '[' + ', '.join(_qstr(x) for x in pc) + ']'))
        out = [pc[0]]
        for i in range(1, len(pc)):
            out.append(_qa(pc[i], _qm(out[-1], cr)))
        steps.append(_st('Synthetic division row', 'Bring down, multiply by %s, add down' % _qstr(cr), None, '[' + ', '.join(_qstr(x) for x in out) + ']'))
        rq = out[-1]
        qc = [_qd(x, ad) for x in out[:-1]] if ad != (1, 1) else out[:-1]
        Q, R = _from_dense(qc, v), (_MPoly({(): rq}) if rq[0] != 0 else _MPoly())
    else:
        rem, qc = list(pc), [(0, 1)] * (dp - dd + 1)
        for i in range(dp - dd + 1):
            if rem[i][0] == 0:
                continue
            lq = _qd(rem[i], dc[0])
            qc[i] = lq
            pw = dp - dd - i
            qt = _MPoly({((v, pw),) if pw > 0 else (): lq})
            sp = qt.mul(D)
            rb = _from_dense(rem[i:], v)
            for j in range(dd + 1):
                rem[i + j] = _qs(rem[i + j], _qm(lq, dc[j]))
            ra = _from_dense(rem[i + 1:], v)
            steps.append(_st('Divide leading terms', 'Quotient term %s; multiply and subtract' % qt.to_str(), rb.to_str(), '(%s) - (%s) = %s' % (rb.to_str(), sp.to_str(), ra.to_str())))
        Q, R = _from_dense(qc, v), _from_dense(rem[dp - dd + 1:], v)
    ans = Q.to_str() if R.is_zero() else '%s + (%s)/(%s)' % (Q.to_str(), R.to_str(), D.to_str())
    steps.append(_st('Quotient and remainder', 'Q(%s) + R(%s)/D(%s)' % (v, v, v), None, ans))
    return _ok('Polynomial Division', prob, ans, steps, methods, mi)


# =========================================================================
# 4. ALGEBRA: EQUATIONS, 2x2 SYSTEMS & INEQUALITIES
# =========================================================================

def _quad_steps(eq_s, v, a, b, c, mi=0):
    methods = ['Quadratic Formula', 'Factoring', 'Completing the Square']
    mi %= 3
    sp = _from_dense([a, b, c], v)
    se = sp.to_str() + ' = 0'
    steps = [_st('Standard form', 'Write as a*%s^2 + b*%s + c = 0' % (v, v), eq_s, se)]
    ld = _lcm(_lcm(a[1], b[1]), c[1])
    A, B, C = a[0] * (ld // a[1]), b[0] * (ld // b[1]), c[0] * (ld // c[1])
    if A < 0:
        A, B, C = -A, -B, -C
    D = B * B - 4 * A * C
    if D == 0:
        ans = '%s = %s' % (v, _qstr(_qn(-B, 2 * A)))
    elif D > 0:
        sd = _isqrt(D)
        if sd >= 0:
            ans = '%s = %s, %s = %s' % (v, _qstr(_qn(-B + sd, 2 * A)), v, _qstr(_qn(-B - sd, 2 * A)))
        else:
            o, r = _srad(D)
            g = _gcd(_gcd(abs(B), o), 2 * A)
            bn, on, dn = -B // g, o // g, (2 * A) // g
            rad = ('sqrt(%d)' % r) if on == 1 else ('%d*sqrt(%d)' % (on, r))
            if dn == 1:
                ans = ('%s = %d + %s, %s = %d - %s' % (v, bn, rad, v, bn, rad)) if bn else ('%s = %s, %s = -%s' % (v, rad, v, rad))
            else:
                ans = ('%s = (%d + %s)/%d, %s = (%d - %s)/%d' % (v, bn, rad, dn, v, bn, rad, dn)) if bn else ('%s = %s/%d, %s = -%s/%d' % (v, rad, dn, v, rad, dn))
    else:
        o, r = _srad(-D)
        g = _gcd(_gcd(abs(B), o), 2 * A)
        bn, on, dn = -B // g, o // g, (2 * A) // g
        im = ('i' if on == 1 else '%d*i' % on) if r == 1 else (('sqrt(%d)*i' % r) if on == 1 else '%d*sqrt(%d)*i' % (on, r))
        if dn == 1:
            ans = ('%s = %d + %s, %s = %d - %s' % (v, bn, im, v, bn, im)) if bn else ('%s = %s, %s = -%s' % (v, im, v, im))
        else:
            ans = ('%s = (%d + %s)/%d, %s = (%d - %s)/%d' % (v, bn, im, dn, v, bn, im, dn)) if bn else ('%s = %s/%d, %s = -%s/%d' % (v, im, dn, v, im, dn))
    if mi == 1:
        fr = factor_steps(sp.to_str())
        if fr['has_steps'] and 'Does not factor' not in fr['steps'][-1]['rule']:
            steps.extend(fr['steps'][:-1])
            steps.append(_st('Zero product property', 'Set each factor equal to 0', fr['answer_str'] + ' = 0', ans))
            return _ok('Quadratic Equation', eq_s, ans, steps, methods, mi)
        steps.append(_st('Factoring check', 'Irreducible over Q; using Quadratic Formula', se, 'D = %d' % D))
    if mi == 2:
        b1, c1 = _qn(B, A), _qn(C, A)
        if A != 1:
            steps.append(_st('Divide by leading coeff', 'Divide by %d' % A, se, '%s^2 + (%s)*%s + (%s) = 0' % (v, _qstr(b1), v, _qstr(c1))))
        hb = _qd(b1, (2, 1))
        rhs1 = _qa(_qneg(c1), _qm(hb, hb))
        steps.append(_st('Complete the square', 'Move constant and add (b/2)^2 = %s' % _qstr(_qm(hb, hb)), None, '(%s + %s)^2 = %s' % (v, _qstr(hb), _qstr(rhs1))))
        steps.append(_st('Take square root and solve', 'Isolate ' + v, None, ans))
        return _ok('Quadratic Equation', eq_s, ans, steps, methods, mi)
    steps.append(_st('Identify coefficients', 'a=%d, b=%d, c=%d' % (A, B, C), se, 'D = b^2 - 4ac = %d' % D))
    steps.append(_st('Quadratic formula', '%s = (-b +- sqrt(D)) / (2a)' % v, None, '(%d +- sqrt(%d))/(%d)' % (-B, D, 2 * A)))
    steps.append(_st('Simplify solutions', 'Reduce radical and fraction', None, ans))
    return _ok('Quadratic Equation', eq_s, ans, steps, methods, 0)


def _sys2_steps(e1, e2, mi=0):
    p1, p2 = _split(e1, '='), _split(e2, '=')
    if len(p1) != 2 or len(p2) != 2:
        return None
    L1, R1, L2, R2 = _ppoly(p1[0]), _ppoly(p1[1]), _ppoly(p2[0]), _ppoly(p2[1])
    if None in (L1, R1, L2, R2):
        return None
    E1, E2 = L1.sub(R1), L2.sub(R2)
    vs = sorted(set(E1.vars()) | set(E2.vars()))
    if len(vs) != 2 or E1.tdeg() > 1 or E2.tdeg() > 1:
        return None
    vx, vy = vs
    a1, b1, c1 = E1.terms.get(((vx, 1),), (0, 1)), E1.terms.get(((vy, 1),), (0, 1)), _qneg(E1.terms.get((), (0, 1)))
    a2, b2, c2 = E2.terms.get(((vx, 1),), (0, 1)), E2.terms.get(((vy, 1),), (0, 1)), _qneg(E2.terms.get((), (0, 1)))
    prob, methods = '%s, %s' % (e1, e2), ['Elimination', 'Substitution']
    mi %= 2
    det = _qs(_qm(a1, b2), _qm(a2, b1))
    steps = [_st('Standard form', 'Align both equations in %s, %s' % (vx, vy), prob, '%s*%s + %s*%s = %s, %s*%s + %s*%s = %s' % (_qstr(a1), vx, _qstr(b1), vy, _qstr(c1), _qstr(a2), vx, _qstr(b2), vy, _qstr(c2)))]
    if det[0] == 0:
        same = _qs(_qm(a1, c2), _qm(a2, c1))[0] == 0 and _qs(_qm(b1, c2), _qm(b2, c1))[0] == 0
        ans = 'infinitely many solutions' if same else 'no solution'
        steps.append(_st('Dependent' if same else 'Inconsistent', 'Same line' if same else 'Parallel lines', None, ans))
        return _ok('2x2 Linear System', prob, ans, steps, methods, mi)
    xv, yv = _qd(_qs(_qm(c1, b2), _qm(c2, b1)), det), _qd(_qs(_qm(a1, c2), _qm(a2, c1)), det)
    ans = '%s = %s, %s = %s' % (vx, _qstr(xv), vy, _qstr(yv))
    if mi == 0 and b1[0] != 0 and b2[0] != 0:
        m1, m2 = b2, _qneg(b1)
        nx, nc = _qa(_qm(m1, a1), _qm(m2, a2)), _qa(_qm(m1, c1), _qm(m2, c2))
        steps.append(_st('Eliminate ' + vy, 'Scale equations and add to cancel ' + vy, None, '%s*%s = %s' % (_qstr(nx), vx, _qstr(nc))))
        steps.append(_st('Solve for ' + vx, 'Divide by ' + _qstr(nx), None, '%s = %s' % (vx, _qstr(xv))))
        steps.append(_st('Back-substitute', 'Substitute into eq 1 to find ' + vy, e1, '%s = %s' % (vy, _qstr(yv))))
    else:
        if a1[0] != 0:
            steps.append(_st('Isolate ' + vx, 'Solve eq 1 for ' + vx, e1, '%s = (%s - (%s)*%s)/(%s)' % (vx, _qstr(c1), _qstr(b1), vy, _qstr(a1))))
            steps.append(_st('Substitute into eq 2', 'Solve for ' + vy, e2, '%s = %s' % (vy, _qstr(yv))))
            steps.append(_st('Back-substitute', 'Find ' + vx, None, '%s = %s' % (vx, _qstr(xv))))
        else:
            steps.append(_st('Solve directly', 'Use eq 1 then eq 2', e1, ans))
    steps.append(_st('Solution', 'Ordered solution', None, ans))
    return _ok('2x2 Linear System', prob, ans, steps, methods, mi)


def _eq_steps(eq_s, var=None, mi=0, am='rad'):
    s = _norm(eq_s)
    ps = _split(s, '=')
    if len(ps) != 2:
        return None
    L, R = ps[0].strip(), ps[1].strip()
    vs = _find_vars(s)
    v = var or (vs[0] if vs else 'x')

    # 1) Polynomial equation
    Lp, Rp = _ppoly(L), _ppoly(R)
    if Lp is not None and Rp is not None and len(set(Lp.vars()) | set(Rp.vars())) <= 1:
        P = Lp.sub(Rp)
        deg = P.tdeg()
        if deg <= 0:
            ans = 'all real numbers' if P.is_zero() else 'no solution'
            return _ok('Linear Equation', s, ans, [_st('Identity' if P.is_zero() else 'Contradiction', ans, s, ans)], ['Linear Isolation'])
        if deg == 1:
            a, b = P.terms.get(((v, 1),), (0, 1)), P.terms.get((), (0, 1))
            rv = _qneg(b)
            sol = _qd(rv, a)
            return _ok('Linear Equation', s, '%s = %s' % (v, _qstr(sol)), [
                _st('Isolate variable term', 'Collect %s terms on left, constants on right' % v, s, '%s*%s = %s' % (_qstr(a), v, _qstr(rv))),
                _st('Divide both sides', 'Divide by ' + _qstr(a), None, '%s = %s' % (v, _qstr(sol))),
            ], ['Linear Isolation'])
        if deg == 2:
            return _quad_steps(s, v, P.terms.get(((v, 2),), (0, 1)), P.terms.get(((v, 1),), (0, 1)), P.terms.get((), (0, 1)), mi)
        fr = factor_steps(P.to_str())
        if fr['has_steps'] and 'Does not factor' not in fr['steps'][-1]['rule']:
            ans = _ceval('solve(%s, %s)' % (s, v), am) or (fr['answer_str'] + ' = 0')
            st = [_st('Move terms to one side', 'Set equal to 0', s, P.to_str() + ' = 0')] + fr['steps'][:-1] + [_st('Zero product property', 'Set each factor to 0', fr['answer_str'] + ' = 0', ans)]
            return _ok('Polynomial Equation', s, ans, st, ['Factoring'])

    # 2) Absolute value equation
    if 'abs(' in s or '|' in s:
        sa = s
        if '|' in sa:
            p1, p2 = sa.find('|'), sa.find('|', sa.find('|') + 1)
            if p1 >= 0 and p2 > p1:
                sa = sa[:p1] + 'abs(' + sa[p1 + 1:p2] + ')' + sa[p2 + 1:]
        pa = _split(sa, '=')
        if len(pa) == 2 and pa[0].strip().startswith('abs(') and pa[0].strip().endswith(')'):
            u = pa[0].strip()[4:-1]
            cv = _eval_num_str(pa[1], am=am)
            if cv is not None:
                cs = _fnum(cv)
                if cv < -1e-11:
                    return _ok('Absolute Value Equation', s, 'no solution', [_st('Sign check', 'Absolute value cannot be negative', s, 'no solution')], ['Case Split'])
                if abs(cv) < 1e-11:
                    r1 = _eq_steps(u + ' = 0', v, 0, am)
                    if r1:
                        return _ok('Absolute Value Equation', s, r1['answer_str'], [_st('Zero absolute value', '|u|=0 => u=0', s, u + ' = 0')] + r1['steps'], ['Case Split'])
                r1, r2 = _eq_steps('%s = %s' % (u, cs), v, 0, am), _eq_steps('%s = -(%s)' % (u, cs), v, 0, am)
                if r1 and r2:
                    ans = r1['answer_str'] + ', ' + r2['answer_str']
                    return _ok('Absolute Value Equation', s, ans, [
                        _st('Split into two cases', '|u| = c => u = c or u = -c', s, '%s = %s or %s = -%s' % (u, cs, u, cs)),
                        _st('Case 1', 'Solve %s = %s' % (u, cs), None, r1['answer_str'], r1['steps']),
                        _st('Case 2', 'Solve %s = -%s' % (u, cs), None, r2['answer_str'], r2['steps']),
                    ], ['Case Split'])

    # 3) Radical equation
    if 'sqrt(' in L or 'sqrt(' in R:
        rs, os = (L, R) if 'sqrt(' in L else (R, L)
        idx = rs.find('sqrt(')
        d, j = 1, idx + 5
        while j < len(rs) and d > 0:
            d += (rs[j] == '(') - (rs[j] == ')')
            j += 1
        rcall, rinn, rest = rs[idx:j], rs[idx + 5:j - 1], (rs[:idx] + rs[j:]).strip()
        iso = os if rest in ('', '+') else (('(%s)-(%s)' % (os, rest[1:])) if rest.startswith('+') else (('(%s)+(%s)' % (os, rest[1:])) if rest.startswith('-') else None))
        if iso is not None:
            sq = '%s = (%s)^2' % (rinn, iso)
            sub = _eq_steps(sq, v, mi, am)
            if sub:
                st = [_st('Isolate radical', 'Keep sqrt alone on one side', s, '%s = %s' % (rcall, iso)), _st('Square both sides', 'Remove square root', None, sq)] + sub['steps']
                ok_r, bad_r = [], []
                for p in sub['answer_str'].split(','):
                    vs_ = p.split('=', 1)[1].strip() if '=' in p else p.strip()
                    fv = _eval_num_str(vs_, am=am)
                    if fv is None:
                        continue
                    lv, rv = _eval_num_str(L, {v: fv}, am), _eval_num_str(R, {v: fv}, am)
                    if lv is not None and rv is not None and abs(lv - rv) < 1e-4 * (1 + abs(lv)):
                        ok_r.append('%s = %s' % (v, vs_))
                    else:
                        bad_r.append(vs_)
                ans = ', '.join(ok_r) if (ok_r or bad_r) else sub['answer_str']
                ans = ans or 'no solution'
                st.append(_st('Check extraneous roots', ('Rejected: ' + ', '.join(bad_r)) if bad_r else 'All roots satisfy original equation', None, ans))
                return _ok('Radical Equation', s, ans, st, ['Isolate & Square'])

    # 4) Logarithmic equation (any base)
    if 'ln(' in L or 'log(' in L:
        fn, fa = _pcall(L)
        cv = _eval_num_str(R, am=am)
        if fn in ('ln', 'log') and fa and cv is not None:
            u = fa[0]
            if fn == 'ln':
                bs, rexp = 'e', ('e' if R == '1' else 'e^(%s)' % R)
            elif len(fa) == 2:
                bs = fa[1]
                bv = _eval_num_str(bs)
                rexp = _fnum(bv ** cv) if (bv is not None and bv > 0) else '(%s)^(%s)' % (bs, R)
            else:
                bs, rexp = '10', _fnum(10.0 ** cv)
            st = [_st('Exponential form', 'log_b(u) = c <=> u = b^c (base %s)' % bs, s, '%s = %s' % (u, rexp))]
            sub = _eq_steps('%s = %s' % (u, rexp), v, 0, am)
            if sub:
                st.extend(sub['steps'])
                ans = sub['answer_str']
            else:
                ans = _ceval('solve(%s = %s, %s)' % (u, rexp, v), am) or '%s = %s' % (u, rexp)
                if ans != '%s = %s' % (u, rexp):
                    st.append(_st('Solve for ' + v, 'Isolate ' + v, '%s = %s' % (u, rexp), ans))
            st.append(_st('Domain check', 'Verify log argument %s > 0' % u, None, ans))
            return _ok('Logarithmic Equation', s, ans, st, ['Exponential Form'])

    # 5) Exponential equation
    if '^' in L and v in L and v not in R:
        i = L.find('^')
        bs, es = _unpar(L[:i]), _unpar(L[i + 1:])
        bv, rv = _eval_num_str(bs), _eval_num_str(R)
        if bv is not None and rv is not None and bv > 0 and bv != 1:
            if rv <= 0:
                return _ok('Exponential Equation', s, 'no real solution', [_st('Range check', 'Positive base power is always > 0', s, 'no real solution')], ['Logarithms'])
            rat = math.log(rv) / math.log(bv)
            ep = None
            for q in range(1, 13):
                p = round(rat * q)
                if abs(rat - p / q) < 1e-8:
                    ep = _qstr(_qn(int(p), q))
                    break
            if ep is not None:
                st = [_st('Same base', 'Write %s = %s^(%s)' % (R, bs, ep), s, '%s^(%s) = %s^(%s)' % (bs, es, bs, ep)), _st('Equate exponents', 'Same base => equal exponents', None, '%s = %s' % (es, ep))]
                sub = _eq_steps('%s = %s' % (es, ep), v, 0, am)
                ans = sub['answer_str'] if sub else '%s = %s' % (es, ep)
                if sub and es != v:
                    st.extend(sub['steps'])
            else:
                rl = 'ln(%s)' % R if bs == 'e' else 'ln(%s)/ln(%s)' % (R, bs)
                st = [_st('Take log of both sides', 'Use ln(a^u) = u*ln(a)', s, '(%s)*ln(%s) = ln(%s)' % (es, bs, R)), _st('Isolate exponent', 'Divide by ln(%s)' % bs, None, '%s = %s' % (es, rl))]
                ans = ('%s = %s' % (v, rl)) if es == v else (_ceval('solve(%s, %s)' % (s, v), am) or '%s = %s' % (es, rl))
                if es != v:
                    st.append(_st('Solve for ' + v, 'Isolate ' + v, None, ans))
            return _ok('Exponential Equation', s, ans, st, ['Logarithms'])

    # 6) Rational equation
    if '/' in s and not any(fn in s for fn in ('sin(', 'cos(', 'tan(', 'ln(', 'log(', 'sqrt(')):
        spL, spR = _split(L, '/'), _split(R, '/')
        excl = []
        for sp in (spL, spR):
            if len(sp) == 2:
                dp = _ppoly(sp[1])
                if dp is not None and dp.tdeg() == 1:
                    r = _qd(_qneg(dp.terms.get((), (0, 1))), dp.terms.get(((v, 1),), (0, 1)))
                    if r not in excl:
                        excl.append(r)
        cl = ('(%s) = (%s)*(%s)' % (spL[0], spR[0], spL[1])) if (len(spL) == 2 and len(spR) == 1) else (('(%s)*(%s) = (%s)*(%s)' % (spL[0], spR[1], spR[0], spL[1])) if (len(spL) == 2 and len(spR) == 2) else None)
        if cl and excl:
            sub = _eq_steps(cl, v, mi, am)
            if sub:
                es = ', '.join('%s != %s' % (v, _qstr(r)) for r in excl)
                st = [_st('Excluded values', 'Denominators != 0', s, es), _st('Multiply by LCD', 'Clear denominators', s, cl)] + sub['steps']
                ok_r, bad_r = [], []
                for p in sub['answer_str'].split(','):
                    vs_ = p.split('=', 1)[1].strip() if '=' in p else p.strip()
                    fv = _eval_num_str(vs_)
                    if fv is not None and any(abs(fv - r[0] / r[1]) < 1e-7 for r in excl):
                        bad_r.append(vs_)
                    else:
                        ok_r.append('%s = %s' % (v, vs_))
                ans = ', '.join(ok_r) if ok_r else 'no solution'
                st.append(_st('Check excluded values', ('Rejected: ' + ', '.join(bad_r)) if bad_r else 'No extraneous roots', None, ans))
                return _ok('Rational Equation', s, ans, st, ['Clear LCD'])

    # 7) Trig equations
    for fn in ('sin', 'cos', 'tan'):
        if fn + '(' in s:
            fc, fa = _pcall(L)
            rv = _eval_num_str(R)
            if fc == fn and fa and len(fa) == 1 and rv is not None:
                u = fa[0]
                if fn in ('sin', 'cos') and abs(rv) > 1.0 + 1e-9:
                    return _ok('Trigonometric Equation', s, 'no real solution', [_st('Range check', '%s is in [-1, 1]' % fn, s, 'no real solution')], ['Unit Circle'])
                if fn == 'sin':
                    a0 = math.asin(max(-1.0, min(1.0, rv)))
                    sols, qn = [a0 % (2 * _PI), (_PI - a0) % (2 * _PI)], 'Q I & II' if rv >= 0 else 'Q III & IV'
                elif fn == 'cos':
                    a0 = math.acos(max(-1.0, min(1.0, rv)))
                    sols, qn = [a0 % (2 * _PI), (2 * _PI - a0) % (2 * _PI)], 'Q I & IV' if rv >= 0 else 'Q II & III'
                else:
                    a0 = math.atan(rv)
                    sols, qn = [a0 % _PI, (a0 % _PI) + _PI], 'Q I & III' if rv >= 0 else 'Q II & IV'
                uq = []
                for ag in sorted(sols):
                    if not uq or abs(ag - uq[-1]) > 1e-6:
                        uq.append(ag)

                def angs(rad):
                    if am == 'deg':
                        return _fnum(rad * 180.0 / _PI, 5) + ' deg'
                    k = round(rad * 12.0 / _PI)
                    if abs(rad - k * _PI / 12.0) < 1e-6:
                        if k == 0:
                            return '0'
                        g = _gcd(k, 12)
                        kn, qd = k // g, 12 // g
                        nm = 'pi' if kn == 1 else '%d*pi' % kn
                        return nm if qd == 1 else '%s/%d' % (nm, qd)
                    return _fnum(rad, 5)

                ans = ', '.join('%s = %s' % (u, angs(a)) for a in uq)
                return _ok('Trigonometric Equation', s, ans, [
                    _st('Reference angle', 'Use unit circle (%s)' % qn, s, ans),
                    _st('Solutions in [0, 2*pi)', 'Add %s*k for all solutions' % ('pi' if fn == 'tan' else '2*pi'), None, ans),
                ], ['Unit Circle'])
            cr = _ceval('solve(%s, %s)' % (s, v), am)
            if cr:
                return _ok('Trigonometric Equation', s, cr, [_st('Solve trig equation', 'Isolate ' + fn, s, cr)], ['Unit Circle'])
    return None


def _ineq_steps(is_, am='rad'):
    s = _norm(is_)
    op, idx = None, -1
    for c in ('<=', '>=', '<', '>'):
        d = 0
        for i in range(len(s) - len(c) + 1):
            d += (s[i] in '([') - (s[i] in ')]')
            if d == 0 and s[i:i + len(c)] == c:
                op, idx = c, i
                break
        if op:
            break
    if op is None:
        return None
    L, R = s[:idx].strip(), s[idx + len(op):].strip()
    vs = _find_vars(s)
    v = vs[0] if vs else 'x'
    strict, wpos = op in ('<', '>'), op in ('>', '>=')
    Lp, Rp = _ppoly(L), _ppoly(R)
    if Lp is not None and Rp is not None and len(set(Lp.vars()) | set(Rp.vars())) <= 1:
        P = Lp.sub(Rp)
        if P.tdeg() == 1:
            a, b = P.terms.get(((v, 1),), (0, 1)), P.terms.get((), (0, 1))
            rv = _qneg(b)
            bd = _qd(rv, a)
            oop = {'<': '>', '<=': '>=', '>': '<', '>=': '<='}[op] if a[0] < 0 else op
            ans = '%s %s %s' % (v, oop, _qstr(bd))
            return _ok('Linear Inequality', s, ans, [
                _st('Isolate variable term', 'Collect terms', s, '%s*%s %s %s' % (_qstr(a), v, op, _qstr(rv))),
                _st('Divide by ' + _qstr(a), 'Flip sign (negative divisor)' if a[0] < 0 else 'Divide both sides', None, ans),
            ], ['Linear Isolation'])

    ex = '(%s)-(%s)' % (L, R) if R != '0' else L
    steps = [_st('Move terms to one side', 'Compare against 0', s, '%s %s 0' % (ex, op))]
    sp = _split(L, '/')
    Np, Dp = (_ppoly(sp[0]), _ppoly(sp[1])) if (R == '0' and len(sp) == 2) else (_ppoly(ex), None)
    if Np is not None and Np.tdeg() >= 2:
        fr = factor_steps(Np.to_str())
        if fr['has_steps'] and 'Does not factor' not in fr['steps'][-1]['rule']:
            steps.append(_st('Factor expression', 'Locate zeros', Np.to_str(), fr['answer_str']))

    def proots(p):
        if p is None or len(p.vars()) != 1:
            return []
        d = p.tdeg()
        if d == 1:
            r = _qd(_qneg(p.terms.get((), (0, 1))), p.terms.get(((v, 1),), (0, 1)))
            return [(r[0] / r[1], _qstr(r))]
        if d == 2:
            a, b, c = p.terms.get(((v, 2),), (0, 1)), p.terms.get(((v, 1),), (0, 1)), p.terms.get((), (0, 1))
            fa, fb, fc = a[0] / a[1], b[0] / b[1], c[0] / c[1]
            D = fb * fb - 4 * fa * fc
            if D < -1e-9:
                return []
            if abs(D) < 1e-9:
                r = -fb / (2 * fa)
                return [(r, _fnum(r))]
            sd = math.sqrt(D)
            r1, r2 = (-fb - sd) / (2 * fa), (-fb + sd) / (2 * fa)
            return [(r1, _fnum(r1)), (r2, _fnum(r2))]
        return []

    crit = [(rv, rs, False) for rv, rs in proots(Np)] + [(rv, rs, True) for rv, rs in proots(Dp)]
    crit.sort(key=lambda t: t[0])
    uq = []
    for cv, cs, ip in crit:
        if not uq or abs(cv - uq[-1][0]) > 1e-4:
            uq.append((cv, cs, ip))
    steps.append(_st('Critical points', 'Zeros and undefined points', None, ', '.join('%s=%s%s' % (v, cs, '(undef)' if ip else '') for _, cs, ip in uq) or 'none'))
    ivs, tlines, k = [], [], len(uq)
    for j in range(k + 1):
        if k == 0:
            tp, lo, hi, cl, ch = 0.0, '-oo', 'oo', False, False
        elif j == 0:
            tp, lo, hi, cl, ch = uq[0][0] - 1.0, '-oo', uq[0][1], False, (not strict and not uq[0][2])
        elif j == k:
            tp, lo, hi, cl, ch = uq[-1][0] + 1.0, uq[-1][1], 'oo', (not strict and not uq[-1][2]), False
        else:
            tp, lo, hi = 0.5 * (uq[j - 1][0] + uq[j][0]), uq[j - 1][1], uq[j][1]
            cl, ch = (not strict and not uq[j - 1][2]), (not strict and not uq[j][2])
        yv = _eval_num_str(ex, {v: tp}, am)
        if yv is None:
            continue
        tlines.append('(%s,%s)@%s:%s' % (lo, hi, _fnum(tp, 3), '+' if yv > 0 else '-'))
        if (yv > 0) == wpos:
            ivs.append('%s%s, %s%s' % ('[' if cl else '(', lo, hi, ']' if ch else ')'))
    steps.append(_st('Test point table', '; '.join(tlines), None, 'keep ' + ('+' if wpos else '-') + ' intervals'))
    ans = ' U '.join(ivs) if ivs else 'no solution'
    steps.append(_st('Interval notation', 'Combine satisfying intervals', None, ans))
    return _ok('Inequality', s, ans, steps, ['Sign Chart'])


