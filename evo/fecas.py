# FlowEvo Symbolic CAS Router (lazy-loads fealg, fecalc, and optional fepk* packs on demand)
# Pure CircuitPython/MicroPython-compatible Python.

import math
import sys
import fecore as fc
from fecore import (Expr, Int, Flt, Sym, Call, Rel, Vec, Mat, Lst, Str, ZERO, ONE, HALF, I, UNDEF, igcd, ilcm, is_exact_num, is_zero, is_one, is_inf, num_as_rat, mk_add, mk_mul, has_sym, free_vars, subst, eval_call_basic)
from feparse import (eval_complex, eval_num_ast as eval_num, parse_expr, parse_expr_info, to_str, approx_str, to_2d, exact_sci_parts, expr_to_poly_1var, poly1_deg, poly1_divmod, poly1_gcd, poly1_to_expr)

def _c(n, *a): return Call(n, a)
_ec = eval_call_basic
_hv = has_sym
_fv = free_vars
_sb = subst
_p1 = expr_to_poly_1var
_z = is_zero
_o = is_one
_in = is_inf
_em = is_exact_num
_ma = mk_add
_mm = mk_mul
_en = eval_num

# ---- Lazy Sub-Engine Accessors ----

def _alg():
    import fealg
    return fealg

def _calc():
    import fecalc
    return fecalc

def _S(e, am='rad', keep_rat=True):
    if e.tag in ('int', 'rat', 'flt', 'sym', 'str'):
        return e
    return _alg().simplify_expr(e, am, keep_rat)

def _ex(e): return _alg().expand_expr(e)
def _af(e): return _alg()._af(e)
def _s1(eq, v, ac=False, am='rad'): return _alg().solve_1var(eq, v, ac, am)
def _df(e, v, order=1): return _calc().diff_expr(e, v, order)
def _ii(e, v): return _calc().indef_integrate(e, v)

def expand_expr(e): return _alg().expand_expr(e)
def combine_fraction(e): return _alg().combine_fraction(e)
def simplify_expr(e, angle_mode='rad', keep_rat=True): return _alg().simplify_expr(e, angle_mode, keep_rat)
def factor_expr(e): return _alg().factor_expr(e)
def partfrac_expr(e, v=None): return _alg().partfrac_expr(e, v)
def poly_quo_rem(a, b, v=None): return _alg().poly_quo_rem(a, b, v)
def complete_square(e, v=None): return _alg().complete_square(e, v)
def solve_1var(eq, v, allow_complex=False, angle_mode='rad', depth=0): return _alg().solve_1var(eq, v, allow_complex, angle_mode, depth)
def solve_system(eqs, var_list, angle_mode='rad'): return _alg().solve_system(eqs, var_list, angle_mode)
def solve_ineq(rel, v, angle_mode='rad'): return _alg().solve_ineq(rel, v, angle_mode)
def diff_expr(e, var_name, order=1): return _calc().diff_expr(e, var_name, order)
def indef_integrate(e, v, depth=0): return _calc().indef_integrate(e, v, depth)
integrate_indef = indef_integrate
def def_integrate(e, v, lo, hi, angle_mode='rad'): return _calc().def_integrate(e, v, lo, hi, angle_mode)
def limit_expr(e, v, target, direc=None, angle_mode='rad'): return _calc().limit_expr(e, v, target, direc, angle_mode)
def sum_expr(e, v, lo, hi, angle_mode='rad'): return _calc().sum_expr(e, v, lo, hi, angle_mode)
def taylor_expr(e, v, center=ZERO, order=5, angle_mode='rad'): return _calc().taylor_expr(e, v, center, order, angle_mode)
def riemann_expr(e, v, lo, hi, n, method=Str('left'), angle_mode='rad'): return _calc().riemann_expr(e, v, lo, hi, n, method, angle_mode)

# ---- Dynamic Per-Command Optional Pack Registry (Zero Eager Pack Loading!) ----

_PACK_CMDS = {}
_CMD_TO_PACK = {
    'dsolve': 'fepkde', 'desolve': 'fepkde',
    'conv': 'fepksr', 'ioc': 'fepksr', 'taylor_sigma': 'fepksr', 'seq': 'fepksr',
    'analyze': 'fepkst',
    'dot': 'fepkvc', 'cross': 'fepkvc', 'norm': 'fepkvc', 'proj': 'fepkvc',
    'angle': 'fepkvc', 'grad': 'fepkvc', 'line2p': 'fepkvc', 'lines': 'fepkvc',
    'plane': 'fepkvc', 'tanline': 'fepkvc', 'arclen': 'fepkvc', 'curvature': 'fepkvc',
    'dblint': 'fepkvc',
}
_PACKS_TRIED = set()

def register_pack_cmd(name, fn, pack=None):
    nl = name.lower()
    _PACK_CMDS[nl] = (fn, pack or _CMD_TO_PACK.get(nl))
    fc.register_func_name(nl)
    if name != nl: fc.register_func_name(name)

def _ensure_pack(mn):
    if not mn: return
    if mn in sys.modules:
        if sys.modules[mn] is not None:
            return
        return
    if mn in _PACKS_TRIED: return
    _PACKS_TRIED.add(mn)
    try: __import__(mn)
    except Exception: pass

def _pack_ok(pm):
    return True if (pm is None or pm not in sys.modules) else (sys.modules[pm] is not None)

def _pick_var(e, default='x'):
    vs = _fv(e)
    if not vs or default in vs: return default
    for c in ('x', 't', 'y', 'n', 'u', 'theta'):
        if c in vs: return c
    return sorted(vs)[0]

# ---- Matrix & Vector Helpers ----

def _mdet(M):
    rs, n = M.rows, len(M.rows)
    if not n or any(len(r) != n for r in rs): return UNDEF
    if n == 1: return rs[0][0]
    if n == 2: return _S(rs[0][0] * rs[1][1] - rs[0][1] * rs[1][0])
    return _S(_ma([Int(-1 if (j & 1) else 1) * rs[0][j] * _mdet(Mat(tuple(r[:j] + r[j + 1:] for r in rs[1:]))) for j in range(n)]))

def _minv(M):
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

def _mmul(fs):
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

def _mpow(M, n):
    sz = len(M.rows)
    if not sz or any(len(r) != sz for r in M.rows): return UNDEF
    eye = Mat(tuple(tuple(ONE if i == j else ZERO for j in range(sz)) for i in range(sz)))
    if n == 0: return eye
    if n < 0: im = _minv(M); return im if im.tag != 'mat' else _mpow(im, -n)
    acc, cur, k = eye, M, n
    while k:
        if k & 1: acc = _mmul([acc, cur])
        k >>= 1
        if k: cur = _mmul([cur, cur])
    return acc

# ---- F4 Alternate Forms ----

def _forms(expr, primary, is_anti, ivar, ig, am='rad'):
    forms, seen = [], {primary}
    def _add(lbl, ev):
        if ev is None or ev == UNDEF or ev.tag == 'str': return
        s = to_str(ev)
        if s not in seen: seen.add(s); forms.append((lbl, s, to_2d(ev)))
    if expr.tag in ('str', 'rel', 'lst', 'vec', 'set', 'mat') or expr == UNDEF or _in(expr): return forms
    if is_anti and ivar and ig is not None:
        d = _S(_df(expr, ivar, 1), am)
        if d != UNDEF:
            same = (d == ig) or _z(_S(d - ig, am))
            if not same:
                same = sum(1 for tx in (0.37, 0.83, 1.41)
                           for v1, v2 in ((_en(d, {ivar: tx}, angle_mode=am), _en(ig, {ivar: tx}, angle_mode=am)),)
                           if v1 is not None and v2 is not None and abs(v1 - v2) <= 1e-5 * max(1.0, abs(v2))) >= 2
            sh = ig if same else d
            forms.append(('d/dx: matches the integrand' if same else 'd/dx of the answer', to_str(sh), to_2d(sh)))
    fvs = _fv(expr)
    if fvs or expr.tag not in ('int', 'rat', 'flt', 'sym'):
        try: _add('simplified', _S(expr, am))
        except (Exception, MemoryError): pass
    if expr.tag == 'add':
        try: _add('one fraction', combine_fraction(expr))
        except (Exception, MemoryError): pass
    if fvs:
        try:
            fe = factor_expr(expr)
            if fe.tag in ('mul', 'pow'): _add('factored', fe)
        except (Exception, MemoryError): pass
        try:
            ee = _ex(expr)
            if ee.tag == 'add': _add('expanded', ee)
        except (Exception, MemoryError): pass
        if len(fvs) == 1:
            v1 = next(iter(fvs))
            try: _add('completed square', complete_square(expr, v1))
            except (Exception, MemoryError): pass
            try:
                n, d = _af(expr)
                if not _o(d):
                    pn, pd = _p1(n, v1), _p1(d, v1)
                    if pn is not None and pd and poly1_deg(pd) >= 1 and poly1_deg(pn) >= poly1_deg(pd):
                        qd, rd = poly1_divmod(pn, pd); qe, re = poly1_to_expr(qd, v1), poly1_to_expr(rd, v1)
                        _add('long division', qe if _z(re) else qe + re / d)
            except (Exception, MemoryError): pass
    if expr.tag == 'rat' and abs(expr.p) > expr.q:
        sgn, (w, r) = (-1 if expr.p < 0 else 1), divmod(abs(expr.p), expr.q)
        ms = ('-' if sgn < 0 else '') + str(w) + ' ' + str(r) + '/' + str(expr.q)
        if ms not in seen:
            seen.add(ms); forms.append(('mixed number', ms, ('row', [('num', str(sgn * w)), ('frac', ('num', str(r)), ('num', str(expr.q)))])))
    dec = approx_str(expr, 6, am)
    if dec is not None and dec not in seen: seen.add(dec); forms.append(('decimal', dec, ('num', dec)))
    return forms

# ---- Top-Level Command Evaluator & eval_cas ----

def _sub_env(e, env, skip=None):
    if not env: return e
    sk = set(skip) if skip else set()
    for k, val in env.items():
        if k in sk or not _hv(e, k): continue
        if isinstance(val, Expr): ev = val
        elif isinstance(val, int): ev = Int(val)
        elif isinstance(val, float): ev = Flt(val)
        elif isinstance(val, str):
            try: ev = parse_expr(val)
            except Exception: continue
        else: continue
        e = _sb(e, k, ev)
    return e

def _fsci(e, us):
    if not us or not _em(e): return None
    sp = exact_sci_parts(*num_as_rat(e))
    if sp is None or abs(sp[1]) < 15: return None
    m, e10 = sp; es = str(e10) if e10 >= 0 else '(' + str(e10) + ')'
    if m == '1': return ('10^' + es, ('pow', ('num', '10'), ('num', str(e10))))
    if m == '-1': return ('-10^' + es, ('row', [('op', '\u2212'), ('pow', ('num', '10'), ('num', str(e10)))]))
    msp = ('row', [('op', '\u2212'), ('num', m[1:])]) if m.startswith('-') else ('num', m)
    return (m + '*10^' + es, ('row', [msp, ('op', '\u00d7'), ('pow', ('num', '10'), ('num', str(e10)))]))

def _fsols(sols, v):
    if not sols: return Str('no solution')
    eqs = [Rel('=', Sym(v), s) for s in sols]
    return eqs[0] if len(eqs) == 1 else Lst(tuple(eqs))

def _cpack(fn, args, env, am):
    try: r = fn(args, env, am)
    except TypeError: r = fn(args)
    if isinstance(r, Expr): return r
    if isinstance(r, dict):
        if isinstance(r.get('expr'), Expr): return r['expr']
        if 'exact' in r: return Str(str(r['exact']))
    return Str(str(r))

def _gv(a, i, default):
    return a[i].name if (len(a) > i and a[i].tag == 'sym') else default

def _eval_ast(e, env, simp, am, ctx):
    ev = lambda x, s=True: _eval_ast(x, env, s, am, {})
    if e.tag == 'call' and e.name == 'assign' and len(e.args) == 2 and e.args[0].tag == 'sym':
        val = _eval_ast(e.args[1], env, simp, am, ctx)
        if env is not None: env[e.args[0].name] = val
        return val
    if e.tag == 'rel':
        if _hv(e, "y'") or _hv(e, "y''"):
            _ensure_pack('fepkde')
        if (_hv(e, "y'") or _hv(e, "y''")) and 'desolve' in _PACK_CMDS and _pack_ok(_PACK_CMDS['desolve'][1]):
            return _cpack(_PACK_CMDS['desolve'][0], (e,), env, am)
        fvs = _fv(e); sk = set(fvs) if (env and len(fvs) == 1 and not (fvs - set(env.keys()))) else set()
        es = _sub_env(e, env, sk); v = _pick_var(es)
        if es.op == '=': return _fsols(_s1(es, v, False, am) or _s1(es, v, True, am), v)
        return solve_ineq(es, v, am) if es.op in ('<', '<=', '>', '>=') else es
    if e.tag == 'call':
        nm, a = e.name, e.args
        nl = nm.lower()
        if nl not in _PACK_CMDS and nl in _CMD_TO_PACK:
            _ensure_pack(_CMD_TO_PACK[nl])
        if nl in _PACK_CMDS:
            fn, pm = _PACK_CMDS[nl]
            if _pack_ok(pm):
                return _cpack(fn, a, env, am)
            if nl not in ('dot', 'cross', 'norm'):
                return Str('pack not installed: ' + str(pm))
        if nm == 'factor' and a: return factor_expr(ev(a[0], False))
        if nm == 'expand' and a: return _ex(ev(a[0], False))
        if nm in ('simplify', 'normal', 'ratnormal') and a: return _S(ev(a[0], False), am, False)
        if nm == 'combine' and a: return combine_fraction(ev(a[0], False))
        if nm == 'partfrac' and a:
            v = _gv(a, 1, None)
            return partfrac_expr(_sub_env(a[0], env, {v} if v else _fv(a[0]) - {'Ans'}), v)
        if nm in ('quo', 'rem') and len(a) >= 2:
            v = _gv(a, 2, None); sk = {v} if v else (_fv(a[0]) | _fv(a[1])) - {'Ans'}
            qr = poly_quo_rem(_sub_env(a[0], env, sk), _sub_env(a[1], env, sk), v)
            return UNDEF if qr is None else qr[0 if nm == 'quo' else 1]
        if nm in ('complete_square', 'csquare') and a:
            v = _gv(a, 1, None); a0 = _sub_env(a[0], env, {v} if v else _fv(a[0]) - {'Ans'})
            return complete_square(a0, v) or a0
        if nm in ('solve', 'csolve', 'fsolve', 'linsolve') and a:
            if a[0].tag == 'lst':
                vl = list(a[1].items) if (len(a) >= 2 and a[1].tag == 'lst') else [Sym(v) for v in sorted(set().union(*[_fv(x) for x in a[0].items]))]
                return solve_system(a[0].items, vl, am) or Str('no solution')
            v = _gv(a, 1, _pick_var(a[0])); es = _sub_env(a[0], env, {v})
            if es.tag == 'rel' and es.op in ('<', '<=', '>', '>='): return solve_ineq(es, v, am)
            sols = _s1(es, v, nm == 'csolve', am)
            if not sols and nm == 'solve': sols = _s1(es, v, True, am)
            return _fsols(sols, v)
        if nm == 'diff' and a:
            v = _gv(a, 1, _pick_var(a[0]))
            return _df(_sub_env(a[0], env, {v, 'y'}), v, a[2].v if (len(a) >= 3 and a[2].tag == 'int') else 1)
        if nm == 'integrate' and a:
            v = _gv(a, 1, _pick_var(a[0])); f0 = _sub_env(a[0], env, {v})
            if len(a) >= 4: return def_integrate(f0, v, ev(a[2]), ev(a[3]), am)
            F = _ii(f0, v)
            if F is None: return _c('integrate', f0, Sym(v))
            ctx['is_antideriv'], ctx['ivar'], ctx['integrand'] = True, v, _S(f0, am)
            return F
        if nm == 'limit' and len(a) >= 3:
            v = _gv(a, 1, _pick_var(a[0]))
            return limit_expr(_sub_env(a[0], env, {v}), v, ev(a[2]), a[3].text if (len(a) >= 4 and a[3].tag == 'str') else None, am)
        if nm == 'sum' and len(a) == 4:
            v = _gv(a, 1, 'n')
            return sum_expr(_sub_env(a[0], env, {v}), v, ev(a[2]), ev(a[3]), am)
        if nm in ('taylor', 'maclaurin') and a:
            f0 = a[0]
            if len(a) == 1: v, ct, od = _pick_var(f0), ZERO, 5
            elif len(a) == 2: v, ct, od = (a[1].name, ZERO, 5) if a[1].tag == 'sym' else (_pick_var(f0), ZERO, a[1])
            elif len(a) == 3: v, ct, od = _gv(a, 1, _pick_var(f0)), ZERO, a[2]
            else: v, ct, od = _gv(a, 1, _pick_var(f0)), ev(a[2]), ev(a[3])
            return taylor_expr(_sub_env(f0, env, {v}), v, ct, od, am)
        if nm == 'riemann' and len(a) >= 5:
            v = _gv(a, 1, 'x')
            return riemann_expr(_sub_env(a[0], env, {v}), v, ev(a[2]), ev(a[3]), ev(a[4]), a[5] if len(a) >= 6 else Str('left'), am)
        if nm in ('approx', 'evalf') and a:
            a0 = ev(a[0]); v = eval_complex(a0, None, am)
            if v is None: return a0
            return (Flt(v.real) if abs(v.imag) < 1e-12 else Flt(v.real) + Flt(v.imag) * I) if isinstance(v, complex) else Flt(v)
        if nm in ('gcd', 'lcm', 'nCr', 'comb', 'nPr', 'perm') and len(a) == 2:
            a0, a1 = ev(a[0]), ev(a[1])
            if a0.tag == 'int' and a1.tag == 'int':
                if nm == 'gcd': return Int(igcd(a0.v, a1.v))
                if nm == 'lcm': return Int(ilcm(a0.v, a1.v))
                if 0 <= a1.v <= a0.v:
                    r = 1
                    if nm in ('nCr', 'comb'):
                        for i in range(min(a1.v, a0.v - a1.v)): r = r * (a0.v - i) // (i + 1)
                    else:
                        for i in range(a1.v): r *= (a0.v - i)
                    return Int(r)
            if nm == 'gcd':
                v = _pick_var(a0 + a1); p0, p1 = _p1(a0, v), _p1(a1, v)
                if p0 is not None and p1 is not None: return poly1_to_expr(poly1_gcd(p0, p1), v)
        if nm in ('det', 'inv', 'transpose') and len(a) == 1:
            a0 = ev(a[0])
            if a0.tag == 'mat':
                if nm == 'det': return _mdet(a0)
                if nm == 'inv': return _minv(a0)
                return Mat(tuple(tuple(a0.rows[r][c] for r in range(len(a0.rows))) for c in range(len(a0.rows[0])))) if a0.rows else a0
        if nm in ('dot', 'cross') and len(a) == 2:
            a0, a1 = ev(a[0]), ev(a[1])
            if a0.tag in ('lst', 'vec') and a1.tag in ('lst', 'vec'):
                if nm == 'dot' and len(a0.items) == len(a1.items): return _S(_ma([x * y for x, y in zip(a0.items, a1.items)]), am)
                if nm == 'cross' and len(a0.items) == 3 and len(a1.items) == 3:
                    u, w = a0.items, a1.items
                    return Lst((_S(u[1] * w[2] - u[2] * w[1], am), _S(u[2] * w[0] - u[0] * w[2], am), _S(u[0] * w[1] - u[1] * w[0], am)))
        if nm == 'norm' and len(a) == 1:
            a0 = ev(a[0])
            if a0.tag in ('lst', 'vec'): return _S(_ma([x ** 2 for x in a0.items]) ** HALF, am)
        res = _ec(nm, tuple(ev(x, simp) for x in a), am)
        return _S(res, am, True) if simp else res
    e = _sub_env(e, env); t = e.tag
    if t == 'add':
        ts = [ev(x, simp) for x in e.terms]
        if len(ts) >= 2 and all(x.tag == 'mat' for x in ts):
            r0, c0 = len(ts[0].rows), len(ts[0].rows[0])
            return UNDEF if any(len(m.rows) != r0 or len(m.rows[0]) != c0 for m in ts[1:]) else Mat(tuple(tuple(_S(_ma([m.rows[i][j] for m in ts])) for j in range(c0)) for i in range(r0)))
        if len(ts) >= 2 and all(x.tag in ('lst', 'vec') for x in ts):
            n = len(ts[0].items)
            return UNDEF if any(len(v.items) != n for v in ts[1:]) else Lst(tuple(_S(_ma([v.items[i] for v in ts])) for i in range(n)))
        res = _ma(ts)
        return _S(res, am, True) if simp else res
    if t == 'mul':
        fs = [ev(x, simp) for x in e.factors]
        if any(f.tag == 'mat' for f in fs): return _mmul(fs)
        if any(f.tag in ('lst', 'vec') for f in fs):
            vs = [f for f in fs if f.tag in ('lst', 'vec')]
            if len(vs) != 1: return UNDEF
            sc = _mm([f for f in fs if f not in vs])
            return Lst(tuple(_S(sc * x) for x in vs[0].items))
        res = _mm(fs)
        return _S(res, am, True) if simp else res
    if t == 'pow':
        b, ex = ev(e.base, simp), ev(e.exp, simp)
        if b.tag == 'mat' and ex.tag == 'int': return _mpow(b, ex.v)
        res = b ** ex
        return _S(res, am, True) if simp else res
    if t in ('lst', 'vec'): return (Lst if t == 'lst' else Vec)(tuple(ev(x, simp) for x in e.items))
    if t == 'mat': return Mat(tuple(tuple(ev(c, simp) for c in r) for r in e.rows))
    return e

def _err(msg, exact=''):
    return {'ok': False, 'expr': None, 'exact': exact, 'approx': None, 'spec2d': ('sym', exact), 'forms': [], 'is_antideriv': False, 'error': msg}

def eval_cas(text, env=None, simplify=True, angle_mode='rad'):
    try:
        ast, us = (text, False) if isinstance(text, Expr) else parse_expr_info(str(text), angle_mode)
    except Exception as ex:
        return _err('Syntax error: ' + str(ex))
    ctx = {'is_antideriv': False, 'ivar': None, 'integrand': None}
    try:
        res = _eval_ast(ast, env, simplify, angle_mode, ctx)
    except ZeroDivisionError:
        return _err('undefined (division by 0)', 'undefined')
    except Exception as ex:
        return _err(str(ex))
    if res == UNDEF: return _err('undefined', 'undefined')
    is_anti = bool(ctx['is_antideriv'])
    sf = _fsci(res, us)
    if sf is not None: exact_s, sp2d = sf
    elif res.tag == 'lst' and res.items and all(x.tag == 'rel' and x.op == '=' for x in res.items):
        exact_s = ', '.join(to_str(x) for x in res.items)
        row = []
        for i, x in enumerate(res.items):
            if i: row.append(('op', ', '))
            row.append(to_2d(x))
        sp2d = ('row', row)
    else:
        exact_s, sp2d = to_str(res, is_anti), to_2d(res, is_anti)
    apx = approx_str(res, 6, angle_mode) if not is_anti else None
    if apx == exact_s: apx = None
    return {'ok': True, 'expr': res, 'exact': exact_s, 'approx': apx, 'spec2d': sp2d,
            'forms': _forms(res, exact_s, is_anti, ctx['ivar'], ctx['integrand'], angle_mode),
            'is_antideriv': is_anti, 'error': None}
