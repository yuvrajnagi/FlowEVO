# festfac.py - FlowEvo Factoring & Polynomial Division Steps (lazy-loaded)
from festep import (
    _MPoly, _gcd, _icbrt, _isqrt, _lcm, _mgcd, _mmul, _mstr, _no, _ok,
    _ppoly, _qa, _qd, _qm, _qn, _qneg, _qs, _qstr, _st,
)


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
