# febase.py - Exact elementary math & complex/numeric AST evaluation (lazy-loaded)
import math
import fecore as _fc
from fecore import (
    Expr, Int, Rat, Flt, Pow, Mul, ZERO, ONE, NEG_ONE, TWO, HALF, NEG_HALF, PI, E, I, OO, NEG_OO, UNDEF,
    Call, igcd, isqrt_floor, is_num, is_exact_num, is_zero, is_one, is_neg_num, is_inf,
    num_as_rat, num_val, mk_rat, mk_neg, mk_div, mk_mul, mk_pow, _num_add, _num_mul, _num_neg,
    _as_complex_pair, _pow_exact_int,
)


def iroot_exact(n, k):
    if n < 0 or k <= 0:
        return -1
    if n <= 1 or k == 1:
        return n
    if k == 2:
        r = isqrt_floor(n)
        return r if r * r == n else -1
    lo, hi = 1, 1 << ((n.bit_length() + k - 1) // k + 1)
    while lo <= hi:
        mid = (lo + hi) >> 1
        p = mid ** k
        if p == n:
            return mid
        if p < n:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1


def _pow_exact_rat(p, q, a, b):
    if p == 0:
        return ZERO if a > 0 else UNDEF
    if p < 0:
        p = -p
        if (b & 1) == 1:
            pos = _pow_exact_rat(p, q, a, b)
            return None if pos is None else (mk_neg(pos) if (a & 1) else pos)
        if b == 2:
            pos = _pow_exact_rat(p, q, a, b)
            return None if pos is None else mk_mul((mk_pow(I, Int(a)), pos))
        return None
    if a < 0:
        p, q, a = q, p, -a
    whole, rem = divmod(a, b)
    ap, bp = simplify_radical_int(p, b)
    aq, bq = simplify_radical_int(q, b)
    if bp == 1 and bq == 1:
        r = _pow_exact_int(ap, aq, a)
        if r is not None:
            return r
    if rem * max(p.bit_length(), q.bit_length()) < 200 and (b - rem) * q.bit_length() < 200:
        rad_n = (p ** rem) * (q ** (b - rem))
        out_r, rem_r = simplify_radical_int(rad_n, b)
        pref = _pow_exact_int(p, q, whole)
        if pref is None:
            return None
        coeff = _num_mul(pref, mk_rat(out_r, q))
        if rem_r == 1:
            return coeff
        rad = Pow(Int(rem_r), Rat(1, b))
        return rad if is_one(coeff) else Mul((coeff, rad))
    return None


def prime_factors_int(n, limit=10000):
    if n <= 0:
        return None
    f = {}
    while (n & 1) == 0:
        f[2] = f.get(2, 0) + 1
        n >>= 1
    d = 3
    while d * d <= n and d <= limit:
        while n % d == 0:
            f[d] = f.get(d, 0) + 1
            n //= d
        d += 2
    if n > 1:
        if d > limit and n > limit * limit:
            return None
        f[n] = f.get(n, 0) + 1
    return f


def simplify_radical_int(n, k=2):
    if n <= 1:
        return (n, 1)
    r = iroot_exact(n, k)
    if r >= 0:
        return (r, 1)
    pf = prime_factors_int(n, 2000)
    if pf is None:
        return (1, n)
    out, rem = 1, 1
    for p, e in pf.items():
        q, r2 = divmod(e, k)
        if q:
            out *= p ** q
        if r2:
            rem *= p ** r2
    return (out, rem)


def exact_log_rat(p1, q1, p2, q2):
    if p1 <= 0 or q1 <= 0 or p2 <= 0 or q2 <= 0 or p2 == q2:
        return None
    if p1 == q1:
        return (0, 1)
    fs = [prime_factors_int(v) for v in (p1, q1, p2, q2)]
    if any(x is None for x in fs):
        return None
    ex, eb = {}, {}
    for p, e in fs[0].items(): ex[p] = ex.get(p, 0) + e
    for p, e in fs[1].items(): ex[p] = ex.get(p, 0) - e
    for p, e in fs[2].items(): eb[p] = eb.get(p, 0) + e
    for p, e in fs[3].items(): eb[p] = eb.get(p, 0) - e
    ex = {p: e for p, e in ex.items() if e}
    eb = {p: e for p, e in eb.items() if e}
    if not eb or set(ex.keys()) != set(eb.keys()):
        return None
    ratio = None
    for p, e1 in ex.items():
        e2 = eb[p]
        g = igcd(e1, e2)
        rn, rd = e1 // g, e2 // g
        if rd < 0:
            rn, rd = -rn, -rd
        if ratio is None:
            ratio = (rn, rd)
        elif ratio != (rn, rd):
            return None
    return ratio


def _exact_sin_pi_rat(p, q):
    p = p % (2 * q)
    if p == 0 or p == q: return ZERO
    sgn = 1
    if p > q:
        p, sgn = 2 * q - p, -1
    if 2 * p > q:
        p = q - p
    g = igcd(p, q)
    p //= g
    q //= g
    val = None
    if (p, q) == (1, 2): val = ONE
    elif (p, q) == (1, 6): val = HALF
    elif (p, q) == (1, 4): val = HALF * _fc.Pow(TWO, HALF)
    elif (p, q) == (1, 3): val = HALF * _fc.Pow(Int(3), HALF)
    elif (p, q) == (1, 12): val = Rat(1, 4) * (_fc.Pow(Int(6), HALF) - _fc.Pow(TWO, HALF))
    elif (p, q) == (5, 12): val = Rat(1, 4) * (_fc.Pow(Int(6), HALF) + _fc.Pow(TWO, HALF))
    return None if val is None else (mk_neg(val) if sgn < 0 else val)


def _extract_pi_rat(arg):
    if is_zero(arg): return (0, 1)
    if arg == PI: return (1, 1)
    if arg.tag == 'mul' and len(arg.factors) == 2 and is_exact_num(arg.factors[0]) and arg.factors[1] == PI:
        return num_as_rat(arg.factors[0])
    return None


def _exact_trig(name, arg, angle_mode='rad'):
    pr = None
    if angle_mode == 'deg' and is_exact_num(arg):
        p, q = num_as_rat(arg)
        g = igcd(p, 180 * q)
        pr = (p // g, (180 * q) // g)
    elif angle_mode == 'rad':
        pr = _extract_pi_rat(arg)
    if pr is None: return None
    p, q = pr
    s = _exact_sin_pi_rat(p, q) if name in ('sin', 'tan', 'csc', 'cot') else None
    c = _exact_sin_pi_rat(q - 2 * p, 2 * q) if name in ('cos', 'tan', 'sec', 'cot') else None
    if name == 'sin': return s
    if name == 'cos': return c
    if name == 'tan' and s is not None and c is not None: return UNDEF if is_zero(c) else mk_div(s, c)
    if name == 'cot' and s is not None and c is not None: return UNDEF if is_zero(s) else mk_div(c, s)
    if name == 'csc' and s is not None: return UNDEF if is_zero(s) else mk_div(ONE, s)
    if name == 'sec' and c is not None: return UNDEF if is_zero(c) else mk_div(ONE, c)
    return None


def _exact_inv_trig(name, arg, angle_mode='rad'):
    def _ret(p, q):
        if angle_mode == 'deg': return mk_rat(p * 180, q)
        return ZERO if p == 0 else mk_rat(p, q) * PI
    s2 = HALF * _fc.Pow(TWO, HALF)
    s3h = HALF * _fc.Pow(Int(3), HALF)
    s3t = Rat(1, 3) * _fc.Pow(Int(3), HALF)
    s3 = _fc.Pow(Int(3), HALF)
    if name == 'asin':
        for k, pq in ((ZERO, (0, 1)), (HALF, (1, 6)), (s2, (1, 4)), (s3h, (1, 3)), (ONE, (1, 2))):
            if arg == k: return _ret(*pq)
            if arg == mk_neg(k): return _ret(-pq[0], pq[1])
    elif name == 'acos':
        for k, pq in ((ONE, (0, 1)), (s3h, (1, 6)), (s2, (1, 4)), (HALF, (1, 3)), (ZERO, (1, 2)),
                      (NEG_HALF, (2, 3)), (mk_neg(s2), (3, 4)), (mk_neg(s3h), (5, 6)), (NEG_ONE, (1, 1))):
            if arg == k: return _ret(*pq)
    elif name == 'atan':
        if is_inf(arg) == 1: return _ret(1, 2)
        if is_inf(arg) == -1: return _ret(-1, 2)
        for k, pq in ((ZERO, (0, 1)), (s3t, (1, 6)), (ONE, (1, 4)), (s3, (1, 3))):
            if arg == k: return _ret(*pq)
            if arg == mk_neg(k): return _ret(-pq[0], pq[1])
    return None


_ALIAS = {'arcsin': 'asin', 'arccos': 'acos', 'arctan': 'atan'}


def eval_call_basic(name, args, angle_mode='rad'):
    name = _ALIAS.get(name, name)
    if name == 'exp' and len(args) == 1: return mk_pow(E, args[0])
    if name == 'sqrt' and len(args) == 1: return mk_pow(args[0], HALF)
    if name == 'log' and len(args) == 2: name = 'logb'
    if name == 'ln' and len(args) == 1:
        a = args[0]
        if a == ONE: return ZERO
        if a == E: return ONE
        if a.tag == 'pow' and a.base == E: return a.exp
        if is_zero(a): return NEG_OO
        if is_inf(a) == 1: return OO
        if a.tag == 'flt': return UNDEF if a.v <= 0 else Flt(math.log(a.v))
        if a.tag == 'rat' and a.p == 1 and a.q > 1: return mk_neg(Call('ln', (Int(a.q),)))
        return Call('ln', (a,))
    if name == 'log' and len(args) == 1:
        a = args[0]
        if a == ONE: return ZERO
        if a == Int(10): return ONE
        if a.tag == 'pow' and a.base == Int(10): return a.exp
        if is_exact_num(a) and not is_neg_num(a) and not is_zero(a):
            r = exact_log_rat(*num_as_rat(a), 10, 1)
            if r is not None: return mk_rat(*r)
        if a.tag == 'flt': return UNDEF if a.v <= 0 else Flt(math.log10(a.v))
        return Call('log', (a,))
    if name == 'logb' and len(args) == 2:
        x, b = args
        if x == ONE: return ZERO
        if x == b: return ONE
        if x.tag == 'pow' and x.base == b: return x.exp
        if is_exact_num(x) and is_exact_num(b):
            r = exact_log_rat(*num_as_rat(x), *num_as_rat(b))
            if r is not None: return mk_rat(*r)
        if x.tag == 'flt' or b.tag == 'flt':
            xv, bv = num_val(x), num_val(b)
            if xv is not None and bv is not None and xv > 0 and bv > 0 and bv != 1.0:
                return Flt(math.log(xv) / math.log(bv))
        if b == E: return eval_call_basic('ln', (x,), angle_mode)
        if b == Int(10): return eval_call_basic('log', (x,), angle_mode)
        return Call('logb', (x, b))
    if name == 'abs' and len(args) == 1:
        a = args[0]
        if is_num(a): return _num_neg(a) if is_neg_num(a) else a
        cp = _as_complex_pair(a)
        if cp is not None and not is_zero(cp[1]):
            return mk_pow(_num_add(_num_mul(cp[0], cp[0]), _num_mul(cp[1], cp[1])), HALF)
        if is_inf(a): return OO
        if a.tag == 'call' and a.name == 'abs': return a
        if a.tag == 'mul' and is_num(a.factors[0]) and is_neg_num(a.factors[0]):
            return Call('abs', (mk_neg(a),))
        return Call('abs', (a,))
    if name == 'fact' and len(args) == 1:
        a = args[0]
        if a.tag == 'int' and 0 <= a.v <= 200:
            r = 1
            for k in range(2, a.v + 1): r *= k
            return Int(r)
        return Call('fact', (a,))
    if name in ('floor', 'ceil') and len(args) == 1:
        a = args[0]
        if a.tag == 'int': return a
        if a.tag == 'rat': return Int(a.p // a.q if name == 'floor' else -((-a.p) // a.q))
        if a.tag == 'flt': return Int(math.floor(a.v) if name == 'floor' else math.ceil(a.v))
        return Call(name, (a,))
    if name in ('sin', 'cos', 'tan', 'csc', 'sec', 'cot') and len(args) == 1:
        a = args[0]
        ex = _exact_trig(name, a, angle_mode)
        if ex is not None: return ex
        if a.tag == 'flt':
            rad = math.radians(a.v) if angle_mode == 'deg' else a.v
            if name in ('sin', 'cos', 'tan'): return Flt(getattr(math, name)(rad))
            v = math.sin(rad) if name == 'csc' else (math.cos(rad) if name == 'sec' else math.tan(rad))
            return UNDEF if abs(v) < 1e-15 else Flt(1.0 / v)
        if a.tag == 'mul' and is_num(a.factors[0]) and is_neg_num(a.factors[0]):
            pa = mk_neg(a)
            return Call(name, (pa,)) if name in ('cos', 'sec') else mk_neg(Call(name, (pa,)))
        return Call(name, (a,))
    if name in ('asin', 'acos', 'atan') and len(args) == 1:
        a = args[0]
        ex = _exact_inv_trig(name, a, angle_mode)
        if ex is not None: return ex
        if a.tag == 'flt':
            v = a.v
            if name != 'atan':
                if abs(v) > 1.0:
                    if abs(v) < 1.0 + 1e-12: v = 1.0 if v > 0 else -1.0
                    else: return UNDEF
            r = getattr(math, name)(v)
            return Flt(math.degrees(r) if angle_mode == 'deg' else r)
        return Call(name, (a,))
    if name in ('sinh', 'cosh', 'tanh') and len(args) == 1:
        a = args[0]
        if is_zero(a): return ONE if name == 'cosh' else ZERO
        if a.tag == 'flt': return Flt(getattr(math, name)(a.v))
        return Call(name, (a,))
    return Call(name, args)


def eval_complex(e, var_map=None, angle_mode='rad'):
    vm = var_map or {}
    try:
        t = e.tag
        if t == 'int': return float(e.v)
        if t == 'rat': return e.p / e.q
        if t == 'flt': return e.v
        if t == 'sym':
            nm = e.name
            if nm == 'pi': return math.pi
            if nm == 'e': return math.e
            if nm == 'i': return 1j
            return vm.get(nm)
        if t == 'add':
            acc = 0.0
            for x in e.terms:
                v = eval_complex(x, vm, angle_mode)
                if v is None: return None
                acc += v
            return acc
        if t == 'mul':
            acc = 1.0
            for x in e.factors:
                v = eval_complex(x, vm, angle_mode)
                if v is None: return None
                acc *= v
            return acc
        if t == 'pow':
            b, ex = eval_complex(e.base, vm, angle_mode), eval_complex(e.exp, vm, angle_mode)
            if b is None or ex is None: return None
            if not isinstance(b, complex) and b < 0 and e.exp.tag == 'rat' and (e.exp.q & 1):
                r = abs(b) ** (e.exp.p / e.exp.q)
                return -r if (e.exp.p & 1) else r
            if not isinstance(b, complex) and not isinstance(ex, complex):
                if b == 0.0 and ex < 0: return None
                if b < 0 and ex != int(ex): return complex(b, 0.0) ** ex
                return b ** ex
            return complex(b) ** complex(ex)
        if t == 'call':
            nm, args = e.name, e.args
            if len(args) == 1:
                v = eval_complex(args[0], vm, angle_mode)
                if v is None: return None
                if nm == 'abs': return abs(v)
                if isinstance(v, complex): return None
                if nm == 'ln': return None if v <= 0 else math.log(v)
                if nm == 'log': return None if v <= 0 else math.log10(v)
                if nm in ('sin', 'cos', 'tan', 'csc', 'sec', 'cot'):
                    rad = math.radians(v) if angle_mode == 'deg' else v
                    if nm in ('sin', 'cos'): return getattr(math, nm)(rad)
                    if nm == 'tan':
                        c = math.cos(rad); return None if abs(c) < 1e-14 else math.sin(rad) / c
                    if nm == 'csc':
                        s = math.sin(rad); return None if abs(s) < 1e-14 else 1.0 / s
                    if nm == 'sec':
                        c = math.cos(rad); return None if abs(c) < 1e-14 else 1.0 / c
                    s = math.sin(rad); return None if abs(s) < 1e-14 else math.cos(rad) / s
                if nm in ('asin', 'acos', 'atan'):
                    if nm != 'atan':
                        if abs(v) > 1.0 + 1e-12: return None
                        v = max(-1.0, min(1.0, v))
                    r = getattr(math, nm)(v)
                    return math.degrees(r) if angle_mode == 'deg' else r
                if nm in ('sinh', 'cosh', 'tanh'): return getattr(math, nm)(v)
                if nm == 'sign': return 1.0 if v > 0 else (-1.0 if v < 0 else 0.0)
                if nm in ('floor', 'ceil'): return float(getattr(math, nm)(v))
                if nm == 'fact':
                    return None if (v < 0 or v != int(v) or v > 170) else float(math.gamma(v + 1.0))
            elif nm == 'logb' and len(args) == 2:
                v, b = eval_complex(args[0], vm, angle_mode), eval_complex(args[1], vm, angle_mode)
                if v is None or b is None or isinstance(v, complex) or isinstance(b, complex): return None
                return None if (v <= 0 or b <= 0 or b == 1.0) else math.log(v) / math.log(b)
        return None
    except Exception:
        return None


def eval_num_ast(expr_or_text, var_map=None, env=None, angle_mode='rad'):
    if isinstance(expr_or_text, (int, float)):
        v = float(expr_or_text)
        return None if (math.isnan(v) or math.isinf(v)) else v
    if isinstance(expr_or_text, str):
        try:
            import feparse
            e = feparse.parse_expr(expr_or_text, angle_mode)
        except Exception:
            return None
    elif isinstance(expr_or_text, Expr):
        e = expr_or_text
    else:
        return None
    vm = {}
    if env:
        for k, val in env.items():
            if var_map and k in var_map:
                continue
            if isinstance(val, (int, float)):
                vm[k] = float(val)
            elif isinstance(val, str):
                try:
                    import feparse
                    ev = eval_complex(feparse.parse_expr(val, angle_mode), vm, angle_mode)
                    if ev is not None:
                        vm[k] = ev
                except Exception:
                    pass
            elif isinstance(val, Expr):
                ev = eval_complex(val, vm, angle_mode)
                if ev is not None:
                    vm[k] = ev
    if var_map:
        for k, val in var_map.items():
            if isinstance(val, Expr):
                ev = eval_complex(val, vm, angle_mode)
                if ev is None:
                    return None
                vm[k] = ev
            else:
                vm[k] = float(val)
    r = eval_complex(e, vm, angle_mode)
    if r is None:
        return None
    if isinstance(r, complex):
        if abs(r.imag) > 1e-9 * max(1.0, abs(r.real)):
            return None
        r = r.real
    return None if (math.isnan(r) or math.isinf(r)) else float(r)


eval_num = eval_num_ast
