# fesimp.py - Polynomial rings, expansion, rational combination & exact simplifier (lazy-loaded)
from fecore import (
    Int, Sym, Pow, Call, Rel, Vec, Mat, Lst, ZERO, ONE, NEG_ONE, TWO, HALF, UNDEF, CONST_NAMES,
    igcd, ilcm, is_num, is_exact_num, is_zero, is_one, is_neg_num,
    mk_rat, mk_mul, mk_add, free_vars, expr_size, eval_call_basic, _split_coeff,
)

def _c(n, *a): return Call(n, a)
_ec = eval_call_basic
_fv = free_vars
_z = is_zero
_o = is_one
_nm = is_num
_em = is_exact_num
_ng = is_neg_num
_ma = mk_add
_mm = mk_mul

# ---- Rational & Polynomial Ring Utilities ----

def _r_add(a, b):
    p, q = a[0] * b[1] + b[0] * a[1], a[1] * b[1]
    if p == 0: return (0, 1)
    g = igcd(p, q); return (p // g, q // g)

def _r_sub(a, b): return _r_add(a, (-b[0], b[1]))

def _r_mul(a, b):
    p = a[0] * b[0]
    if p == 0: return (0, 1)
    q = a[1] * b[1]; g = igcd(p, q); return (p // g, q // g)

def _r_div(a, b):
    p, q = a[0] * b[1], a[1] * b[0]
    if q < 0: p, q = -p, -q
    if p == 0: return (0, 1)
    g = igcd(p, q); return (p // g, q // g)

def poly1_add(a, b):
    out = dict(a)
    for d, c in b.items():
        nv = _r_add(out[d], c) if d in out else c
        if nv[0] == 0: out.pop(d, None)
        else: out[d] = nv
    return out

def poly1_sub(a, b):
    return poly1_add(a, {d: (-c[0], c[1]) for d, c in b.items()})

def poly1_mul(a, b):
    if not a or not b: return {}
    out = {}
    for d1, c1 in a.items():
        for d2, c2 in b.items():
            d = d1 + d2; p = _r_mul(c1, c2)
            nv = _r_add(out[d], p) if d in out else p
            if nv[0] == 0: out.pop(d, None)
            else: out[d] = nv
    return out

def poly1_deg(p): return max(p.keys()) if p else -1

def poly1_divmod(a, b):
    if not b: raise ZeroDivisionError('poly division by zero')
    rem, quot, db = dict(a), {}, poly1_deg(b)
    lb = b[db]
    while rem and poly1_deg(rem) >= db:
        dr = poly1_deg(rem); df = dr - db; c = _r_div(rem[dr], lb)
        quot[df] = c
        for k, bk in b.items():
            dk = k + df
            nv = _r_sub(rem.get(dk, (0, 1)), _r_mul(c, bk))
            if nv[0] == 0: rem.pop(dk, None)
            else: rem[dk] = nv
    return quot, rem

def poly1_gcd(a, b):
    while b:
        _, r = poly1_divmod(a, b)
        a, b = b, r
    if not a: return {}
    la = a[poly1_deg(a)]
    return {d: _r_div(c, la) for d, c in a.items()}

def expr_to_poly_1var(e, var_name):
    t = e.tag
    if t == 'int': return {0: (e.v, 1)} if e.v else {}
    if t == 'rat': return {0: (e.p, e.q)} if e.p else {}
    if t == 'sym': return {1: (1, 1)} if e.name == var_name else None
    if t == 'add':
        acc = {}
        for x in e.terms:
            pt = expr_to_poly_1var(x, var_name)
            if pt is None: return None
            acc = poly1_add(acc, pt)
        return acc
    if t == 'mul':
        acc = {0: (1, 1)}
        for f in e.factors:
            pf = expr_to_poly_1var(f, var_name)
            if pf is None: return None
            acc = poly1_mul(acc, pf)
        return acc
    if t == 'pow' and e.exp.tag == 'int' and 0 <= e.exp.v <= 40:
        pb = expr_to_poly_1var(e.base, var_name)
        if pb is None: return None
        acc, cur, k = {0: (1, 1)}, pb, e.exp.v
        while k:
            if k & 1: acc = poly1_mul(acc, cur)
            k >>= 1
            if k: cur = poly1_mul(cur, cur)
        return acc
    return None

def poly1_to_expr(p, var_name):
    if not p: return ZERO
    x = Sym(var_name)
    terms = []
    for d in sorted(p.keys(), reverse=True):
        c = mk_rat(*p[d])
        if d == 0: terms.append(c)
        elif d == 1: terms.append(x if _o(c) else _mm((c, x)))
        else:
            xp = Pow(x, Int(d))
            terms.append(xp if _o(c) else _mm((c, xp)))
    return terms[0] if len(terms) == 1 else _ma(terms)

def _monom_mul(m1, m2):
    d = dict(m1)
    for k, v in m2: d[k] = d.get(k, 0) + v
    return tuple(sorted((k, v) for k, v in d.items() if v))

def mpoly_add(a, b):
    out = dict(a)
    for m, c in b.items():
        nv = _r_add(out[m], c) if m in out else c
        if nv[0] == 0: out.pop(m, None)
        else: out[m] = nv
    return out

def mpoly_mul(a, b):
    if not a or not b: return {}
    out = {}
    for m1, c1 in a.items():
        for m2, c2 in b.items():
            m = _monom_mul(m1, m2); p = _r_mul(c1, c2)
            nv = _r_add(out[m], p) if m in out else p
            if nv[0] == 0: out.pop(m, None)
            else: out[m] = nv
    return out

def expr_to_mpoly(e):
    t = e.tag
    if t == 'int': return {(): (e.v, 1)} if e.v else {}
    if t == 'rat': return {(): (e.p, e.q)} if e.p else {}
    if t == 'sym': return None if e.name in CONST_NAMES else {((e.name, 1),): (1, 1)}
    if t == 'add':
        acc = {}
        for x in e.terms:
            pt = expr_to_mpoly(x)
            if pt is None: return None
            acc = mpoly_add(acc, pt)
        return acc
    if t == 'mul':
        acc = {(): (1, 1)}
        for f in e.factors:
            pf = expr_to_mpoly(f)
            if pf is None: return None
            acc = mpoly_mul(acc, pf)
        return acc
    if t == 'pow' and e.exp.tag == 'int' and 0 <= e.exp.v <= 20:
        pb = expr_to_mpoly(e.base)
        if pb is None: return None
        acc, cur, k = {(): (1, 1)}, pb, e.exp.v
        while k:
            if k & 1: acc = mpoly_mul(acc, cur)
            k >>= 1
            if k: cur = mpoly_mul(cur, cur)
        return acc
    return None

def mpoly_to_expr(mp):
    if not mp: return ZERO
    terms = []
    for m, pq in sorted(mp.items(), key=lambda it: (-sum(e for _, e in it[0]), tuple((v, -e) for v, e in it[0]))):
        c = mk_rat(*pq)
        facs = [] if (_o(c) and m) else [c]
        for v, e in m: facs.append(Sym(v) if e == 1 else Pow(Sym(v), Int(e)))
        terms.append(facs[0] if len(facs) == 1 else _mm(facs))
    return terms[0] if len(terms) == 1 else _ma(terms)

# ---- Expansion, Rational Combination & AST Helpers ----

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
        pn, pd = expr_to_poly_1var(num, v), expr_to_poly_1var(den, v)
        if pn is not None and pd:
            g = poly1_gcd(pn, pd)
            if poly1_deg(g) >= 1: pn, _ = poly1_divmod(pn, g); pd, _ = poly1_divmod(pd, g)
            ld = 1
            for c in list(pn.values()) + list(pd.values()): ld = ilcm(ld, c[1])
            inp = {d: c[0] * (ld // c[1]) for d, c in pn.items()}
            idp = {d: c[0] * (ld // c[1]) for d, c in pd.items()}
            gc_v = 0
            for c in list(inp.values()) + list(idp.values()): gc_v = igcd(gc_v, c)
            if gc_v > 1:
                inp = {d: c // gc_v for d, c in inp.items()}
                idp = {d: c // gc_v for d, c in idp.items()}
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
