# FlowEvo Staged Symbolic CAS Router (lazy-loads & evicts parser, solver, and formatter)
import gc
import sys
import fecore as fc
from fecore import (
    Expr, Int, Flt, Sym, Call, Rel, Vec, Mat, Lst, Str, ZERO, ONE, HALF, I, UNDEF,
    igcd, ilcm, is_zero, is_one, is_inf, mk_add, mk_mul, has_sym, free_vars, subst,
    eval_call_basic, eval_complex, eval_num_ast as eval_num,
)

def _c(n, *a): return Call(n, a)
_ec = eval_call_basic
_hv = has_sym
_fv = free_vars
_sb = subst
_z = is_zero
_o = is_one
_in = is_inf
_ma = mk_add
_mm = mk_mul
_en = eval_num

_EVAL_DEPTH = 0


def _evict_mods(names):
    freed = False
    for m in names:
        if sys.modules.get(m) is not None:
            del sys.modules[m]
            freed = True
    if freed:
        gc.collect()


# ---- Lazy Sub-Engine Accessors & Public Delegators ----

def _simp():
    import fesimp
    return fesimp

def _fac():
    import fefac
    return fefac

def _alg():
    import fealg
    return fealg

def _diff():
    import fediff
    return fediff

def _calc():
    import fecalc
    return fecalc

def _lim():
    import felim
    return felim

def _S(e, am='rad', keep_rat=True):
    if e.tag in ('int', 'rat', 'flt', 'sym', 'str'):
        return e
    return _simp().simplify_expr(e, am, keep_rat)

def _ex(e): return _simp().expand_expr(e)
def _af(e): return _simp()._af(e)
def _s1(eq, v, ac=False, am='rad'): return _alg().solve_1var(eq, v, ac, am)
def _df(e, v, order=1): return _diff().diff_expr(e, v, order)
def _ii(e, v): return _calc().indef_integrate(e, v)

def expand_expr(e): return _simp().expand_expr(e)
def combine_fraction(e): return _simp().combine_fraction(e)
def simplify_expr(e, angle_mode='rad', keep_rat=True): return _simp().simplify_expr(e, angle_mode, keep_rat)
def factor_expr(e): return _fac().factor_expr(e)
def partfrac_expr(e, v=None): return _fac().partfrac_expr(e, v)
def poly_quo_rem(a, b, v=None): return _fac().poly_quo_rem(a, b, v)
def complete_square(e, v=None): return _fac().complete_square(e, v)
def solve_1var(eq, v, allow_complex=False, angle_mode='rad', depth=0): return _alg().solve_1var(eq, v, allow_complex, angle_mode, depth)
def solve_system(eqs, var_list, angle_mode='rad'): return _alg().solve_system(eqs, var_list, angle_mode)
def solve_ineq(rel, v, angle_mode='rad'): return _alg().solve_ineq(rel, v, angle_mode)
def diff_expr(e, var_name, order=1): return _diff().diff_expr(e, var_name, order)
def indef_integrate(e, v, depth=0): return _calc().indef_integrate(e, v, depth)
integrate_indef = indef_integrate
def def_integrate(e, v, lo, hi, angle_mode='rad'): return _calc().def_integrate(e, v, lo, hi, angle_mode)
def limit_expr(e, v, target, direc=None, angle_mode='rad'): return _lim().limit_expr(e, v, target, direc, angle_mode)
def sum_expr(e, v, lo, hi, angle_mode='rad'): return _lim().sum_expr(e, v, lo, hi, angle_mode)
def taylor_expr(e, v, center=ZERO, order=5, angle_mode='rad'): return _lim().taylor_expr(e, v, center, order, angle_mode)
def riemann_expr(e, v, lo, hi, n, method=Str('left'), angle_mode='rad'): return _lim().riemann_expr(e, v, lo, hi, n, method, angle_mode)
def parse_expr(t, angle_mode='rad'): import feparse; return feparse.parse_expr(t, angle_mode)
def to_str(e, plus_c=False): import fefmt; return fefmt.to_str(e, plus_c)
def to_2d(e, plus_c=False): import fefmt; return fefmt.to_2d(e, plus_c)
def approx_str(e, digits=6, angle_mode='rad'): import fefmt; return fefmt.approx_str(e, digits, angle_mode)

# ---- Dynamic Per-Command Optional Pack Registry ----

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
    if not mn or mn in sys.modules or mn in _PACKS_TRIED:
        return
    _PACKS_TRIED.add(mn)
    try:
        __import__(mn)
    except Exception:
        pass


def _pack_ok(pm):
    return True if (pm is None or pm not in sys.modules) else (sys.modules[pm] is not None)


def _pick_var(e, default='x'):
    vs = _fv(e)
    if not vs or default in vs: return default
    for c in ('x', 't', 'y', 'n', 'u', 'theta'):
        if c in vs: return c
    return sorted(vs)[0]


# ---- Phase 2 Candidate Alternate Forms (AST-only, formatted in Phase 3) ----

def _collect_forms(expr, is_anti, ivar, ig, am='rad', hw=False):
    cands = []
    if expr.tag in ('str', 'rel', 'lst', 'vec', 'set', 'mat') or expr == UNDEF or _in(expr):
        return cands
    if is_anti and ivar and ig is not None:
        try:
            d = _S(_df(expr, ivar, 1), am)
            if d != UNDEF:
                same = (d == ig) or _z(_S(d - ig, am))
                if not same:
                    same = sum(1 for tx in (0.37, 0.83, 1.41)
                               for v1, v2 in ((_en(d, {ivar: tx}, angle_mode=am), _en(ig, {ivar: tx}, angle_mode=am)),)
                               if v1 is not None and v2 is not None and abs(v1 - v2) <= 1e-5 * max(1.0, abs(v2))) >= 2
                cands.append(('d/dx: matches the integrand' if same else 'd/dx of the answer', ig if same else d, True))
        except (Exception, MemoryError):
            pass
    fvs = _fv(expr)
    if fvs or expr.tag not in ('int', 'rat', 'flt', 'sym'):
        try: cands.append(('simplified', _S(expr, am), False))
        except (Exception, MemoryError): pass
    if expr.tag == 'add':
        try: cands.append(('one fraction', combine_fraction(expr), False))
        except (Exception, MemoryError): pass
    low_m = hw and gc.mem_free() < 38000
    if fvs and not low_m:
        try:
            fe = factor_expr(expr)
            if fe.tag in ('mul', 'pow'): cands.append(('factored', fe, False))
        except (Exception, MemoryError): pass
        try:
            ee = _ex(expr)
            if ee.tag == 'add': cands.append(('expanded', ee, False))
        except (Exception, MemoryError): pass
        if len(fvs) == 1 and not (hw and gc.mem_free() < 38000):
            v1 = next(iter(fvs))
            try:
                cs = complete_square(expr, v1)
                if cs is not None: cands.append(('completed square', cs, False))
            except (Exception, MemoryError): pass
            try:
                sm = _simp()
                n, d = sm._af(expr)
                if not _o(d):
                    pn, pd = sm.expr_to_poly_1var(n, v1), sm.expr_to_poly_1var(d, v1)
                    if pn is not None and pd and sm.poly1_deg(pd) >= 1 and sm.poly1_deg(pn) >= sm.poly1_deg(pd):
                        qd, rd = sm.poly1_divmod(pn, pd)
                        qe, re = sm.poly1_to_expr(qd, v1), sm.poly1_to_expr(rd, v1)
                        cands.append(('long division', qe if _z(re) else qe + re / d, False))
            except (Exception, MemoryError): pass
    return cands


# ---- Top-Level Command Evaluator & Staged eval_cas ----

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
            if _pack_ok(pm): return _cpack(fn, a, env, am)
            if nl not in ('dot', 'cross', 'norm'): return Str('pack not installed: ' + str(pm))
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
                sm = _simp(); v = _pick_var(a0 + a1)
                p0, p1 = sm.expr_to_poly_1var(a0, v), sm.expr_to_poly_1var(a1, v)
                if p0 is not None and p1 is not None: return sm.poly1_to_expr(sm.poly1_gcd(p0, p1), v)
        if nm in ('det', 'inv', 'transpose') and len(a) == 1:
            a0 = ev(a[0])
            if a0.tag == 'mat':
                if nm == 'det': return _alg().mat_det(a0)
                if nm == 'inv': return _alg().mat_inv(a0)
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
        if any(f.tag == 'mat' for f in fs): return _alg().mat_mul(fs)
        if any(f.tag in ('lst', 'vec') for f in fs):
            vs = [f for f in fs if f.tag in ('lst', 'vec')]
            if len(vs) != 1: return UNDEF
            sc = _mm([f for f in fs if f not in vs])
            return Lst(tuple(_S(sc * x) for x in vs[0].items))
        res = _mm(fs)
        return _S(res, am, True) if simp else res
    if t == 'pow':
        b, ex = ev(e.base, simp), ev(e.exp, simp)
        if b.tag == 'mat' and ex.tag == 'int': return _alg().mat_pow(b, ex.v)
        res = b ** ex
        return _S(res, am, True) if simp else res
    if t in ('lst', 'vec'): return (Lst if t == 'lst' else Vec)(tuple(ev(x, simp) for x in e.items))
    if t == 'mat': return Mat(tuple(tuple(ev(c, simp) for c in r) for r in e.rows))
    return e


def _err(msg, exact=''):
    return {'ok': False, 'expr': None, 'exact': exact, 'approx': None, 'spec2d': ('sym', exact), 'forms': [], 'is_antideriv': False, 'error': msg}


def eval_cas(text, env=None, simplify=True, angle_mode='rad', want_forms=True):
    global _EVAL_DEPTH
    _EVAL_DEPTH += 1
    hw = (_EVAL_DEPTH == 1) and (getattr(gc, 'mem_free', None) is not None)
    try:
        # ---- Phase 1: Parse input & relevant env strings, then evict feparse ----
        try:
            if isinstance(text, Expr):
                ast, us = text, False
            else:
                import feparse
                ast, us = feparse.parse_expr_info(str(text), angle_mode)
            work_env = env
            if env:
                need = _fv(ast)
                if any(isinstance(env.get(k), str) for k in need):
                    import feparse
                    work_env = dict(env)
                    for k in need:
                        v = work_env.get(k)
                        if isinstance(v, str):
                            try: work_env[k] = feparse.parse_expr(v, angle_mode)
                            except Exception: pass
        except Exception as ex:
            return _err('Syntax error: ' + str(ex))
        if hw:
            _evict_mods(('feparse', 'febase'))

        # ---- Phase 2: Evaluate AST & collect raw alternate forms, then evict solvers ----
        ctx = {'is_antideriv': False, 'ivar': None, 'integrand': None}
        try:
            res = _eval_ast(ast, work_env, simplify, angle_mode, ctx)
            if env is not None and work_env is not env:
                for k, v in work_env.items():
                    if k not in env or env[k] != v:
                        if not isinstance(env.get(k), str) or not isinstance(v, Expr):
                            env[k] = v
                if ast.tag == 'call' and ast.name == 'assign' and len(ast.args) == 2 and ast.args[0].tag == 'sym':
                    env[ast.args[0].name] = work_env[ast.args[0].name]
        except ZeroDivisionError:
            return _err('undefined (division by 0)', 'undefined')
        except Exception as ex:
            return _err(str(ex))
        if res == UNDEF:
            return _err('undefined', 'undefined')
        is_anti = bool(ctx['is_antideriv'])
        if hw:
            _evict_mods(('fecalc', 'felim', 'fealg'))
        raw_forms = _collect_forms(res, is_anti, ctx['ivar'], ctx['integrand'], angle_mode, hw) if want_forms else []
        if hw:
            _evict_mods(('fecalc', 'fediff', 'felim', 'fefac', 'fealg', 'fesimp', 'febase'))

        # ---- Phase 3: Format strings, 2D specs, approx & forms via fefmt ----
        import fefmt
        sf = fefmt.fsci(res, us)
        if sf is not None:
            exact_s, sp2d = sf
        elif res.tag == 'lst' and res.items and all(x.tag == 'rel' and x.op == '=' for x in res.items):
            exact_s = ', '.join(fefmt.to_str(x) for x in res.items)
            if want_forms:
                row = []
                for i, x in enumerate(res.items):
                    if i: row.append(('op', ', '))
                    row.append(fefmt.to_2d(x))
                sp2d = ('row', row)
            else:
                sp2d = ('sym', exact_s)
        else:
            exact_s = fefmt.to_str(res, is_anti)
            sp2d = fefmt.to_2d(res, is_anti) if want_forms else ('sym', exact_s)

        apx = None if is_anti else fefmt.approx_str(res, 6, angle_mode)
        in_spec = fefmt.to_2d(ast) if want_forms else None
        forms = []
        if want_forms:
            seen = {exact_s}
            for lbl, ev, force in raw_forms:
                if ev is None or ev == UNDEF or ev.tag == 'str':
                    continue
                s = fefmt.to_str(ev)
                if force or s not in seen:
                    seen.add(s)
                    forms.append((lbl, s, fefmt.to_2d(ev)))
            if res.tag == 'rat' and abs(res.p) > res.q:
                sgn, (w, r) = (-1 if res.p < 0 else 1), divmod(abs(res.p), res.q)
                ms = ('-' if sgn < 0 else '') + str(w) + ' ' + str(r) + '/' + str(res.q)
                if ms not in seen:
                    seen.add(ms)
                    forms.append(('mixed number', ms, ('row', [('num', str(sgn * w)), ('frac', ('num', str(r)), ('num', str(res.q)))])))
            if apx is not None and apx not in seen:
                seen.add(apx)
                forms.append(('decimal', apx, ('num', apx)))
        if hw:
            _evict_mods(('fefmt', 'febase'))
        return {
            'ok': True, 'expr': res, 'exact': exact_s, 'approx': apx,
            'spec2d': sp2d, 'in_spec': in_spec, 'forms': forms,
            'is_antideriv': is_anti, 'error': None,
        }
    finally:
        _EVAL_DEPTH -= 1
