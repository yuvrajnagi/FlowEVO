# FlowEvo CAS Algebra Engine (factoring, equations, systems, inequalities, matrices)
import math
from fecore import (Int, Rat, Flt, Sym, Pow, Call, Rel, Mat, Lst, Str, ZERO, ONE, NEG_ONE, TWO, HALF, PI, E, I, OO, NEG_OO, UNDEF, igcd, ilcm, isqrt_floor, iroot_exact, is_num, is_exact_num, is_zero, is_one, is_neg_one, is_neg_num, is_inf, num_as_rat, num_val, mk_rat, mk_mul, mk_add, has_sym, free_vars, expr_size, subst, eval_call_basic, eval_complex, eval_num_ast as eval_num, _split_coeff, _skey)
from fesimp import (expr_to_poly_1var, poly1_mul, poly1_deg, poly1_divmod, poly1_gcd, poly1_to_expr, expr_to_mpoly, mpoly_to_expr, _r_add, _r_sub, _r_mul, _r_div, _monom_mul, expand_expr, _ex, _af, _cf, combine_fraction, _fnode, _rsub, simplify_expr, _S, solve_linear_rat)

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

# ---- Matrix Helpers ----

def mat_det(M):
    rs, n = M.rows, len(M.rows)
    if not n or any(len(r) != n for r in rs): return UNDEF
    if n == 1: return rs[0][0]
    if n == 2: return _S(rs[0][0] * rs[1][1] - rs[0][1] * rs[1][0])
    return _S(_ma([Int(-1 if (j & 1) else 1) * rs[0][j] * mat_det(Mat(tuple(r[:j] + r[j + 1:] for r in rs[1:]))) for j in range(n)]))

def mat_inv(M):
    rs, n = M.rows, len(M.rows)
    if not n or any(len(r) != n for r in rs): return UNDEF
    aug = [list(rs[i]) + [ONE if i == j else ZERO for j in range(n)] for i in range(n)]
    for col in range(n):
        piv = next((r for r in range(col, n) if not _z(aug[r][col])), -1)
        if piv < 0: return Str('singular matrix')
        aug[col], aug[piv] = aug[piv], aug[col]; pv = aug[col][col]
        for j in range(2 * n): aug[col][j] = _S(aug[col][j] / pv)
        for r in range(n):
            if r != col and not _z(aug[r][col]):
                fac = aug[r][col]
                for j in range(2 * n): aug[r][j] = _S(aug[r][j] - fac * aug[col][j])
    return Mat(tuple(tuple(aug[i][n:]) for i in range(n)))

def mat_mul(fs):
    acc = fs[0]
    for f in fs[1:]:
        if acc.tag == 'mat' and f.tag == 'mat':
            r1, c1, r2, c2 = len(acc.rows), len(acc.rows[0]), len(f.rows), len(f.rows[0])
            if c1 != r2: return UNDEF
            acc = Mat(tuple(tuple(_S(_ma([acc.rows[i][k] * f.rows[k][j] for k in range(c1)])) for j in range(c2)) for i in range(r1)))
        elif acc.tag == 'mat': acc = Mat(tuple(tuple(_S(c * f) for c in r) for r in acc.rows))
        elif f.tag == 'mat': acc = Mat(tuple(tuple(_S(acc * c) for c in r) for r in f.rows))
        else: acc = acc * f
    return acc

def mat_pow(M, n):
    sz = len(M.rows)
    if not sz or any(len(r) != sz for r in M.rows): return UNDEF
    eye = Mat(tuple(tuple(ONE if i == j else ZERO for j in range(sz)) for i in range(sz)))
    if n == 0: return eye
    if n < 0: im = mat_inv(M); return im if im.tag != 'mat' else mat_pow(im, -n)
    acc, cur, k = eye, M, n
    while k:
        if k & 1: acc = mat_mul([acc, cur])
        k >>= 1
        if k: cur = mat_mul([cur, cur])
    return acc

# ---- Lazy Delegators to fefac ----

def factor_poly_list(e): import fefac; return fefac.factor_poly_list(e)
def factor_expr(e): import fefac; return fefac.factor_expr(e)
def poly_quo_rem(pe, qe, var_name=None): import fefac; return fefac.poly_quo_rem(pe, qe, var_name)
def complete_square(e, var_name=None): import fefac; return fefac.complete_square(e, var_name)
def partfrac_expr(e, var_name=None): import fefac; return fefac.partfrac_expr(e, var_name)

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

