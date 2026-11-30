# fepkvc.py - FlowEvo Vectors, Lines & Curves (Calc 3) Pack
# CircuitPython / TI-Python compatible (stdlib: math only)

import math
import sys

_PI = math.pi
_E = math.e
_CAS_MISS = False


def _get_cas():
    global _CAS_MISS
    if 'fecas' in sys.modules:
        return sys.modules.get('fecore'), sys.modules.get('fecas')
    if _CAS_MISS:
        return sys.modules.get('fecore'), None
    try:
        import fecore
    except ImportError:
        fecore = None
    try:
        import fecas
    except ImportError:
        fecas = None
        _CAS_MISS = True
    return fecore, fecas


def _spec2d(text):
    try:
        import fecore
        return fecore.to_2d(fecore.parse_expr(text))
    except Exception:
        return ('sym', str(text))


def _gcd(a, b):
    a, b = abs(int(a)), abs(int(b))
    while b:
        a, b = b, a % b
    return a if a else 1


def _fmt_num(v, sig=6):
    if v is None:
        return '0'
    if isinstance(v, int):
        return str(v)
    if abs(v) < 1e-11:
        return '0'
    iv = round(v)
    if abs(v - iv) < 1e-9 and abs(iv) < 1000000000:
        return str(int(iv))
    for q in range(2, 25):
        p = round(v * q)
        if abs(v - p / q) < 1e-8:
            g = _gcd(abs(int(p)), q)
            pn, qn = int(p) // g, q // g
            return str(pn) if qn == 1 else '%d/%d' % (pn, qn)
    s = ('%.' + str(sig) + 'g') % v
    if 'e' not in s and 'E' not in s and '.' in s:
        s = s.rstrip('0').rstrip('.')
    return '0' if s == '-0' else s


def _split_top(s, sep=','):
    parts, depth, last = [], 0, 0
    for i, ch in enumerate(s):
        if ch in '([{<':
            depth += 1
        elif ch in ')]}>':
            depth -= 1
        elif depth == 0 and ch == sep:
            parts.append(s[last:i].strip())
            last = i + 1
    parts.append(s[last:].strip())
    return parts


def _parse_vec(v):
    """Parse vector from list/tuple or string '[a,b,c]' / '<a,b,c>' -> list of component strings."""
    if isinstance(v, (list, tuple)):
        return [str(x).strip() for x in v]
    s = str(v).strip()
    if (s.startswith('[') and s.endswith(']')) or (s.startswith('<') and s.endswith('>')) or (s.startswith('(') and s.endswith(')')):
        s = s[1:-1].strip()
    return [c.strip() for c in _split_top(s, ',') if c.strip()]


def _to_float(s):
    if isinstance(s, (int, float)):
        return float(s)
    st = str(s).strip().replace('\u2212', '-').replace('\u03c0', 'pi').replace('^', '**')
    ns = {'__builtins__': {}, 'pi': _PI, 'e': _E, 'sqrt': math.sqrt, 'sin': math.sin, 'cos': math.cos, 'tan': math.tan, 'ln': math.log, 'exp': math.exp, 'abs': abs}
    try:
        v = eval(st, ns, {})
        if isinstance(v, (int, float)) and not (math.isnan(v) or math.isinf(v)):
            return float(v)
    except Exception:
        pass
    return None


def _is_num_vec(v):
    return all(_to_float(c) is not None for c in v)


def _cas_eval(expr_str, angle_mode='rad'):
    _, fecas = _get_cas()
    if fecas is not None:
        try:
            r = fecas.eval_cas(expr_str, simplify=True, angle_mode=angle_mode)
            if r.get('ok') and r.get('exact'):
                return r['exact']
        except Exception:
            pass
    return None


def _simp(expr_str):
    v = _to_float(expr_str)
    if v is not None:
        return _fmt_num(v)
    r = _cas_eval('simplify(%s)' % expr_str)
    if r is not None:
        return r
    return _light_simp(expr_str)


def _light_simp(s):
    """Fast local algebraic simplification when fecas isn't loaded."""
    t = s.replace(' ', '')
    if t.startswith('0+'):
        t = t[2:]
    if t.endswith('+0'):
        t = t[:-2]
    if t.startswith('1*'):
        t = t[2:]
    if t.endswith('*1'):
        t = t[:-2]
    if t.startswith('0*') or t.endswith('*0'):
        return '0'
    return t if t else '0'


def _mul_s(a, b):
    fa, fb = _to_float(a), _to_float(b)
    if fa is not None and fb is not None:
        return _fmt_num(fa * fb)
    if fa is not None:
        if abs(fa) < 1e-11:
            return '0'
        if abs(fa - 1.0) < 1e-11:
            return b
        if abs(fa + 1.0) < 1e-11:
            return '-(' + b + ')' if ('+' in b or '-' in b[1:]) else ('-' + b)
    if fb is not None:
        if abs(fb) < 1e-11:
            return '0'
        if abs(fb - 1.0) < 1e-11:
            return a
        if abs(fb + 1.0) < 1e-11:
            return '-(' + a + ')' if ('+' in a or '-' in a[1:]) else ('-' + a)
    return _simp('(%s)*(%s)' % (a, b))


def _add_s(a, b):
    fa, fb = _to_float(a), _to_float(b)
    if fa is not None and fb is not None:
        return _fmt_num(fa + fb)
    if fa is not None and abs(fa) < 1e-11:
        return b
    if fb is not None and abs(fb) < 1e-11:
        return a
    return _simp('(%s)+(%s)' % (a, b))


def _sub_s(a, b):
    fa, fb = _to_float(a), _to_float(b)
    if fa is not None and fb is not None:
        return _fmt_num(fa - fb)
    if fb is not None and abs(fb) < 1e-11:
        return a
    if fa is not None and abs(fa) < 1e-11:
        return _mul_s('-1', b)
    return _simp('(%s)-(%s)' % (a, b))


def _div_s(a, b):
    fa, fb = _to_float(a), _to_float(b)
    if fa is not None and fb is not None and abs(fb) > 1e-12:
        return _fmt_num(fa / fb)
    if fa is not None and abs(fa) < 1e-11:
        return '0'
    if fb is not None and abs(fb - 1.0) < 1e-11:
        return a
    return _simp('(%s)/(%s)' % (a, b))


def _sq_s(a):
    fa = _to_float(a)
    if fa is not None:
        return _fmt_num(fa * fa)
    return _simp('(%s)^2' % a)


def _sqrt_exact_str(val_s):
    fv = _to_float(val_s)
    if fv is not None:
        if fv < -1e-11:
            return 'sqrt(%s)' % val_s
        if abs(fv) < 1e-11:
            return '0'
        iv = round(fv)
        if abs(fv - iv) < 1e-9 and iv >= 0:
            n = int(iv)
            r = int(round(math.sqrt(n)))
            if r * r == n:
                return str(r)
            # Extract largest square factor
            out = 1
            rem = n
            d = 2
            while d * d <= rem:
                while rem % (d * d) == 0:
                    out *= d
                    rem //= d * d
                d += 1
            if out > 1:
                return '%d*sqrt(%d)' % (out, rem)
            return 'sqrt(%d)' % n
        # Check exact rational square p/q
        for q in range(2, 25):
            p = round(fv * q)
            if abs(fv - p / q) < 1e-8 and p > 0:
                sp = _sqrt_exact_str(str(int(p)))
                sq = _sqrt_exact_str(str(q))
                if 'sqrt' not in sq:
                    return '%s/%s' % (sp, sq)
        return _fmt_num(math.sqrt(fv))
    return _simp('sqrt(%s)' % val_s)


def _vec_str(comps):
    return '[' + ', '.join(str(c) for c in comps) + ']'


def _step(rule, text, before_str, after_str, substeps=None):
    return {
        'rule': rule,
        'text': text,
        'before_2d': _spec2d(before_str) if before_str is not None else None,
        'after_2d': _spec2d(after_str),
        'expr_str': after_str,
        'substeps': substeps if substeps else [],
    }


def _eval_expr_at(expr_str, var_map):
    _, fecas = _get_cas()
    if fecas is not None:
        try:
            v = fecas.eval_num(expr_str, var_map)
            if v is not None and not (math.isnan(v) or math.isinf(v)):
                return float(v)
        except Exception:
            pass
    s = str(expr_str).replace('^', '**').replace('\u2212', '-').replace('\u03c0', 'pi')
    # Insert implicit multiplication
    out = []
    n = len(s)
    for i, ch in enumerate(s):
        out.append(ch)
        if i + 1 < n:
            nxt = s[i + 1]
            if (ch.isdigit() or ch == ')') and (nxt.isalpha() or nxt == '('):
                if not (ch.isdigit() and nxt in ('e', 'E') and i + 2 < n and (s[i + 2].isdigit() or s[i + 2] in '+-')):
                    out.append('*')
    ns = {
        '__builtins__': {}, 'pi': _PI, 'e': _E,
        'sin': math.sin, 'cos': math.cos, 'tan': math.tan,
        'asin': math.asin, 'acos': math.acos, 'atan': math.atan,
        'arcsin': math.asin, 'arccos': math.acos, 'arctan': math.atan,
        'sqrt': math.sqrt, 'abs': abs, 'exp': math.exp, 'ln': math.log,
        'log': lambda u, b=10.0: math.log(u) / math.log(b),
    }
    for k, v in var_map.items():
        ns[k] = float(v)
    try:
        val = eval(''.join(out), ns, {})
        if isinstance(val, (int, float)) and not (math.isnan(val) or math.isinf(val)):
            return float(val)
    except Exception:
        pass
    return None


def _diff_1(expr_str, var='t'):
    """Differentiate expr_str wrt var (uses fecas when available + clean fallback)."""
    res = _cas_eval('diff(%s, %s)' % (expr_str, var))
    if res is not None and 'diff(' not in res:
        return res
    return _fallback_diff(expr_str, var)


def _fallback_diff(expr_str, var='t'):
    """Clean recursive symbolic differentiator for polynomial/trig/exp/log expressions."""
    s = str(expr_str).strip().replace(' ', '').replace('\u2212', '-')
    if not s:
        return '0'
    # Strip outer balanced parens
    while s.startswith('(') and s.endswith(')'):
        d, ok = 0, True
        for i, c in enumerate(s):
            d += (c == '(') - (c == ')')
            if d == 0 and i < len(s) - 1:
                ok = False
                break
        if ok:
            s = s[1:-1]
        else:
            break
    if var not in s:
        return '0'
    if s == var:
        return '1'
    if s == '-' + var:
        return '-1'
    # Split top-level + and -
    terms = []
    depth, last = 0, 0
    for i, c in enumerate(s):
        if c in '([':
            depth += 1
        elif c in ')]':
            depth -= 1
        elif depth == 0 and i > 0 and c in '+-' and s[i - 1] not in '*/^(eE':
            terms.append(s[last:i])
            last = i
    terms.append(s[last:])
    if len(terms) > 1:
        dparts = []
        for tm in terms:
            sgn = -1 if tm.startswith('-') else 1
            body = tm[1:] if tm[0] in '+-' else tm
            dt = _fallback_diff(body, var)
            if dt == '0':
                continue
            if sgn < 0:
                dt = dt[1:] if dt.startswith('-') else ('-' + dt)
            if not dparts:
                dparts.append(dt)
            elif dt.startswith('-'):
                dparts.append(' - ' + dt[1:])
            else:
                dparts.append(' + ' + dt)
        return ''.join(dparts) if dparts else '0'

    # Leading unary minus
    if s.startswith('-'):
        dt = _fallback_diff(s[1:], var)
        if dt == '0':
            return '0'
        return dt[1:] if dt.startswith('-') else ('-' + dt)

    # Top-level * or /
    depth = 0
    for i in range(len(s) - 1, -1, -1):
        c = s[i]
        if c in ')]':
            depth += 1
        elif c in '([':
            depth -= 1
        elif depth == 0 and c == '*':
            u, v = s[:i], s[i + 1:]
            du, dv = _fallback_diff(u, var), _fallback_diff(v, var)
            if du == '0':
                return _mul_s(u, dv)
            if dv == '0':
                return _mul_s(du, v)
            return _add_s(_mul_s(du, v), _mul_s(u, dv))
        elif depth == 0 and c == '/':
            u, v = s[:i], s[i + 1:]
            du, dv = _fallback_diff(u, var), _fallback_diff(v, var)
            if dv == '0':
                return _div_s(du, v)
            if du == '0':
                return _div_s(_mul_s(_mul_s('-1', u), dv), '(%s)^2' % v)
            return '((%s)*(%s) - (%s)*(%s))/(%s)^2' % (du, v, u, dv, v)

    # Implicit multiplication like 3t, 2t^2, 4sin(t), x*y
    for i in range(1, len(s)):
        if s[i - 1].isdigit() and (s[i].isalpha() or s[i] == '('):
            u, v = s[:i], s[i:]
            return _mul_s(u, _fallback_diff(v, var))

    # Top-level ^
    depth = 0
    for i, c in enumerate(s):
        if c in '([':
            depth += 1
        elif c in ')]':
            depth -= 1
        elif depth == 0 and c == '^':
            base, exp = s[:i], s[i + 1:]
            if var not in exp:
                fe = _to_float(exp)
                db = _fallback_diff(base, var)
                if fe is not None:
                    nm1 = _fmt_num(fe - 1.0)
                    pw = '1' if nm1 == '0' else (base if nm1 == '1' else '%s^%s' % (base, nm1))
                    return _mul_s(_mul_s(_fmt_num(fe), pw), db)
                return '%s*%s^(%s-1)*(%s)' % (exp, base, exp, db)
            if base == 'e':
                de = _fallback_diff(exp, var)
                return _mul_s(de, s)
            return '%s*ln(%s)*(%s)' % (s, base, _fallback_diff(exp, var))

    # Function calls
    for fn, deriv_fn in (
        ('sin', lambda u: 'cos(%s)' % u),
        ('cos', lambda u: '-sin(%s)' % u),
        ('tan', lambda u: 'sec(%s)^2' % u),
        ('exp', lambda u: 'exp(%s)' % u),
        ('ln', lambda u: '1/(%s)' % u),
        ('sqrt', lambda u: '1/(2*sqrt(%s))' % u),
        ('arctan', lambda u: '1/(1+(%s)^2)' % u),
        ('atan', lambda u: '1/(1+(%s)^2)' % u),
    ):
        if s.startswith(fn + '(') and s.endswith(')'):
            u = s[len(fn) + 1:-1]
            du = _fallback_diff(u, var)
            return _mul_s(deriv_fn(u), du)
    return '0'


def _simp_speed_sq(comps, t='t'):
    """Simplify |r'(t)|^2, recognizing constant speed (e.g. a^2*sin^2 + a^2*cos^2 + b^2)."""
    sq_terms = [_sq_s(c) for c in comps]
    raw = ' + '.join(sq_terms)
    # Test if speed^2 is constant over t (handles helices & circles cleanly!)
    vals = []
    for tv in (0.13, 0.77, 1.49, 2.31, -0.63):
        tot = 0.0
        ok = True
        for c in comps:
            cv = _eval_expr_at(c, {t: tv})
            if cv is None:
                ok = False
                break
            tot += cv * cv
        if not ok:
            vals = []
            break
        vals.append(tot)
    if vals and all(abs(v - vals[0]) < 1e-6 * (1.0 + abs(vals[0])) for v in vals[1:]):
        return _fmt_num(vals[0]), True
    # Try CAS simplify
    cs = _cas_eval('simplify(%s)' % raw)
    return (cs if cs is not None else raw), False


# =========================================================================
# 1. VECTOR OPERATIONS
# =========================================================================

def dot_product(u, v):
    """Compute u . v with textbook steps."""
    a, b = _parse_vec(u), _parse_vec(v)
    if len(a) != len(b) or not a:
        return {'has_steps': False, 'ok': False, 'error': 'Vectors must have the same length'}
    prob = '%s * %s' % (_vec_str(a), _vec_str(b))
    prods_expr = ' + '.join('(%s)*(%s)' % (x, y) for x, y in zip(a, b))
    prods = [_mul_s(x, y) for x, y in zip(a, b)]
    sum_terms = ' + '.join(prods).replace('+ -', '- ')
    total = '0'
    for p in prods:
        total = _add_s(total, p)
    steps = [
        _step('Dot product formula', 'Multiply corresponding components and add', prob, prods_expr),
        _step('Evaluate products', 'Simplify each component product', prods_expr, sum_terms),
        _step('Sum terms', 'Combine into a single scalar', sum_terms, total),
    ]
    ft = _to_float(total)
    if ft is not None and abs(ft) < 1e-10:
        steps.append(_step('Orthogonality check', 'u . v = 0, so the vectors are orthogonal', None, 'orthogonal'))
    return {
        'has_steps': True, 'ok': True, 'title': 'Dot Product',
        'problem_2d': _spec2d(prob), 'answer_2d': _spec2d(total), 'answer_str': total,
        'value': ft, 'steps': steps, 'methods': ['Component Formula'], 'method_idx': 0,
    }


dot = dot_product


def cross_product(u, v):
    """Compute u x v (3D; pads 2D with z=0) with 3x3 determinant steps."""
    a, b = _parse_vec(u), _parse_vec(v)
    if len(a) == 2:
        a = a + ['0']
    if len(b) == 2:
        b = b + ['0']
    if len(a) != 3 or len(b) != 3:
        return {'has_steps': False, 'ok': False, 'error': 'Cross product requires 2D or 3D vectors'}
    prob = 'cross(%s, %s)' % (_vec_str(a), _vec_str(b))
    m_i = '(%s)*(%s) - (%s)*(%s)' % (a[1], b[2], a[2], b[1])
    m_j = '(%s)*(%s) - (%s)*(%s)' % (a[0], b[2], a[2], b[0])
    m_k = '(%s)*(%s) - (%s)*(%s)' % (a[0], b[1], a[1], b[0])
    ci = _sub_s(_mul_s(a[1], b[2]), _mul_s(a[2], b[1]))
    cj = _sub_s(_mul_s(a[2], b[0]), _mul_s(a[0], b[2]))
    ck = _sub_s(_mul_s(a[0], b[1]), _mul_s(a[1], b[0]))
    res_vec = [ci, cj, ck]
    ans = _vec_str(res_vec)
    det_2d = ('mat', [
        [('sym', 'i'), ('sym', 'j'), ('sym', 'k')],
        [_spec2d(x) for x in a],
        [_spec2d(x) for x in b],
    ])
    steps = [
        {
            'rule': 'Cross product determinant',
            'text': 'Set up the 3x3 determinant with i, j, k',
            'before_2d': _spec2d(prob),
            'after_2d': det_2d,
            'expr_str': 'det([[i,j,k], %s, %s])' % (_vec_str(a), _vec_str(b)),
            'substeps': [],
        },
        _step('Expand along first row', 'Expand the three 2x2 minors (with -j)', None, 'i*(%s) - j*(%s) + k*(%s)' % (m_i, m_j, m_k)),
        _step('Simplify components', 'Evaluate each determinant', None, ans),
    ]
    if all((_to_float(c) is not None and abs(_to_float(c)) < 1e-10) for c in res_vec):
        steps.append(_step('Parallel check', 'u x v = [0, 0, 0], so the vectors are parallel', None, 'parallel'))
    return {
        'has_steps': True, 'ok': True, 'title': 'Cross Product',
        'problem_2d': _spec2d(prob), 'answer_2d': _spec2d(ans), 'answer_str': ans,
        'vector': res_vec, 'steps': steps, 'methods': ['3x3 Determinant'], 'method_idx': 0,
    }


cross = cross_product


def vec_norm(u):
    """Compute magnitude |u| = sqrt(sum u_i^2) with steps."""
    a = _parse_vec(u)
    if not a:
        return {'has_steps': False, 'ok': False, 'error': 'Empty vector'}
    prob = 'norm(%s)' % _vec_str(a)
    sq_expr = ' + '.join('(%s)^2' % x for x in a)
    sq_vals = [_sq_s(x) for x in a]
    tot = '0'
    for sq in sq_vals:
        tot = _add_s(tot, sq)
    ans = _sqrt_exact_str(tot)
    steps = [
        _step('Magnitude formula', 'Take the square root of the sum of squared components', prob, 'sqrt(%s)' % sq_expr),
        _step('Sum of squares', 'Evaluate and add the squares', None, 'sqrt(%s)' % tot),
    ]
    if ans != 'sqrt(%s)' % tot:
        steps.append(_step('Simplify radical', 'Reduce the square root', 'sqrt(%s)' % tot, ans))
    return {
        'has_steps': True, 'ok': True, 'title': 'Vector Magnitude',
        'problem_2d': _spec2d(prob), 'answer_2d': _spec2d(ans), 'answer_str': ans,
        'value': _to_float(ans), 'steps': steps, 'methods': ['Euclidean Norm'], 'method_idx': 0,
    }


norm = vec_norm


def vec_proj(u, v):
    """Compute vector projection proj_v(u) = ((u.v)/(v.v))*v and scalar component."""
    a, b = _parse_vec(u), _parse_vec(v)
    if len(a) != len(b) or not a:
        return {'has_steps': False, 'ok': False, 'error': 'Vectors must have the same length'}
    prob = 'proj(%s, %s)' % (_vec_str(a), _vec_str(b))
    duv = dot_product(a, b)
    dvv = dot_product(b, b)
    fvv = _to_float(dvv['answer_str'])
    if fvv is not None and abs(fvv) < 1e-12:
        return {'has_steps': False, 'ok': False, 'error': 'Cannot project onto zero vector'}
    scale = _div_s(duv['answer_str'], dvv['answer_str'])
    res_vec = [_mul_s(scale, bi) for bi in b]
    ans = _vec_str(res_vec)
    v_len = _sqrt_exact_str(dvv['answer_str'])
    comp_s = _div_s(duv['answer_str'], v_len)
    steps = [
        _step('Projection formula', 'proj_v(u) = ((u . v) / (v . v)) * v', prob, '((u . v)/(v . v))*v'),
        _step('Compute u . v', 'Dot product of u and v', None, 'u . v = ' + duv['answer_str'], substeps=duv['steps']),
        _step('Compute v . v', 'Squared magnitude of v', None, 'v . v = ' + dvv['answer_str']),
        _step('Scale v', 'Multiply v by (u . v)/(v . v) = ' + scale, '(%s)*%s' % (scale, _vec_str(b)), ans),
        _step('Scalar projection', 'comp_v(u) = (u . v)/|v|', None, 'comp_v(u) = ' + comp_s),
    ]
    return {
        'has_steps': True, 'ok': True, 'title': 'Vector Projection',
        'problem_2d': _spec2d(prob), 'answer_2d': _spec2d(ans), 'answer_str': ans,
        'vector': res_vec, 'scalar_proj': comp_s,
        'steps': steps, 'methods': ['Dot Product Projection'], 'method_idx': 0,
    }


proj = vec_proj


def vec_angle(u, v, angle_mode='rad'):
    """Compute angle between vectors u and v via cos(theta) = (u.v)/(|u||v|)."""
    a, b = _parse_vec(u), _parse_vec(v)
    if len(a) != len(b) or not a:
        return {'has_steps': False, 'ok': False, 'error': 'Vectors must have the same length'}
    prob = 'angle(%s, %s)' % (_vec_str(a), _vec_str(b))
    duv = dot_product(a, b)
    nu = vec_norm(a)
    nv = vec_norm(b)
    fu, fv, fd = nu['value'], nv['value'], duv['value']
    if fu is None or fv is None or fd is None or fu < 1e-12 or fv < 1e-12:
        return {'has_steps': False, 'ok': False, 'error': 'Need nonzero numeric vectors for angle'}
    cos_t = max(-1.0, min(1.0, fd / (fu * fv)))
    rad = math.acos(cos_t)
    deg = rad * 180.0 / _PI
    # Snap exact special angles
    exact_rad = None
    for k, q, nm in (
        (0, 1, '0'), (1, 6, 'pi/6'), (1, 4, 'pi/4'), (1, 3, 'pi/3'),
        (1, 2, 'pi/2'), (2, 3, '2*pi/3'), (3, 4, '3*pi/4'), (5, 6, '5*pi/6'), (1, 1, 'pi'),
    ):
        if abs(rad - k * _PI / q) < 1e-6:
            exact_rad = nm
            break
    if angle_mode == 'deg':
        ans = _fmt_num(deg, 5) + ' deg'
    else:
        ans = exact_rad if exact_rad is not None else _fmt_num(rad, 6)
    steps = [
        _step('Angle formula', 'cos(theta) = (u . v) / (|u| * |v|)', prob, 'cos(theta) = (u . v)/(|u|*|v|)'),
        _step('Dot product & norms', 'u . v = %s, |u| = %s, |v| = %s' % (duv['answer_str'], nu['answer_str'], nv['answer_str']), None, 'cos(theta) = (%s)/((%s)*(%s))' % (duv['answer_str'], nu['answer_str'], nv['answer_str'])),
        _step('Inverse cosine', 'Evaluate arccos(cos(theta)) (%.4g rad, %.4g deg)' % (rad, deg), None, 'theta = ' + ans),
    ]
    return {
        'has_steps': True, 'ok': True, 'title': 'Angle Between Vectors',
        'problem_2d': _spec2d(prob), 'answer_2d': _spec2d(ans), 'answer_str': ans,
        'radians': rad, 'degrees': deg,
        'steps': steps, 'methods': ['Dot Product Formula'], 'method_idx': 0,
    }


angle = vec_angle


# =========================================================================
# 2. 3D LINES & PLANES
# =========================================================================

def line_3d(P, Q, t='t'):
    """Line through two points P and Q: r(t) = P + t*(Q - P)."""
    p, q = _parse_vec(P), _parse_vec(Q)
    if len(p) != len(q) or len(p) not in (2, 3):
        return {'has_steps': False, 'ok': False, 'error': 'Points must be 2D or 3D'}
    v = [_sub_s(q[i], p[i]) for i in range(len(p))]
    line_comps = [_add_s(p[i], _mul_s(v[i], t)) for i in range(len(p))]
    ans = _vec_str(line_comps)
    steps = [
        _step('Direction vector', 'Compute v = Q - P', '%s - %s' % (_vec_str(q), _vec_str(p)), 'v = ' + _vec_str(v)),
        _step('Vector equation of line', 'Use r(%s) = P + %s*v' % (t, t), None, 'r(%s) = %s + %s*%s' % (t, _vec_str(p), t, _vec_str(v))),
        _step('Parametric form', 'Combine components', None, 'r(%s) = %s' % (t, ans)),
    ]
    return {
        'has_steps': True, 'ok': True, 'title': 'Line Through Two Points',
        'problem_2d': _spec2d('line2p(%s, %s)' % (_vec_str(p), _vec_str(q))),
        'answer_2d': _spec2d(ans), 'answer_str': ans,
        'direction': v, 'line': line_comps,
        'steps': steps, 'methods': ['Point-Direction Form'], 'method_idx': 0,
    }


line2p = line_3d


def _detect_param(comps, default='t'):
    for cand in ('t', 'T', 's', 'u', 'v', 'k'):
        for c in comps:
            for i, ch in enumerate(c):
                if ch == cand:
                    l_ok = (i == 0) or (not c[i - 1].isalpha())
                    r_ok = (i + 1 == len(c)) or (not c[i + 1].isalpha())
                    if l_ok and r_ok:
                        return cand
    return default


def lines_intersect(l1, l2, t='t'):
    """Classify two 3D/2D parametric lines l1(t), l2(T) as same, parallel, intersecting, or skew."""
    c1, c2 = _parse_vec(l1), _parse_vec(l2)
    n = len(c1)
    if n != len(c2) or n not in (2, 3):
        return {'has_steps': False, 'ok': False, 'error': 'Lines must be 2D or 3D'}
    t1 = _detect_param(c1, t)
    t2 = _detect_param(c2, t)
    p1 = [_eval_expr_at(c, {t1: 0.0}) for c in c1]
    q1 = [_eval_expr_at(c, {t1: 1.0}) for c in c1]
    p2 = [_eval_expr_at(c, {t2: 0.0}) for c in c2]
    q2 = [_eval_expr_at(c, {t2: 1.0}) for c in c2]
    if any(x is None for x in p1 + q1 + p2 + q2):
        return {'has_steps': False, 'ok': False, 'error': 'Could not evaluate line parameters'}
    v1 = [q1[i] - p1[i] for i in range(n)]
    v2 = [q2[i] - p2[i] for i in range(n)]

    v1s = [_fmt_num(x) for x in v1]
    v2s = [_fmt_num(x) for x in v2]
    steps = [
        _step('Direction vectors', 'Extract direction vectors from coefficients of parameter', None, 'v1 = %s, v2 = %s' % (_vec_str(v1s), _vec_str(v2s))),
    ]
    # Check parallel: all 2x2 cross ratios zero
    parallel = True
    for i in range(n):
        for j in range(i + 1, n):
            if abs(v1[i] * v2[j] - v1[j] * v2[i]) > 1e-7:
                parallel = False
    if parallel:
        # Check if P1 lies on l2: P1 - P2 parallel to v2
        diff = [p1[i] - p2[i] for i in range(n)]
        same = True
        for i in range(n):
            for j in range(i + 1, n):
                if abs(diff[i] * v2[j] - diff[j] * v2[i]) > 1e-7:
                    same = False
        verdict = 'same line' if same else 'parallel (no intersection)'
        steps.append(_step('Parallel check', 'Direction vectors are proportional', None, verdict))
        return {
            'has_steps': True, 'ok': True, 'title': 'Intersection of Lines',
            'problem_2d': _spec2d('lines(%s, %s)' % (_vec_str(c1), _vec_str(c2))),
            'answer_2d': ('sym', verdict), 'answer_str': verdict,
            'relation': 'same' if same else 'parallel', 'point': None,
            'steps': steps, 'methods': ['Parametric System'], 'method_idx': 0,
        }

    # Not parallel: solve 2x2 system p1[i] + t*v1[i] = p2[i] + T*v2[i]
    t0 = T0 = None
    used = None
    for i in range(n):
        for j in range(i + 1, n):
            det = v1[i] * (-v2[j]) - (-v2[i]) * v1[j]
            if abs(det) > 1e-8:
                r1, r2 = p2[i] - p1[i], p2[j] - p1[j]
                t0 = (r1 * (-v2[j]) - (-v2[i]) * r2) / det
                T0 = (v1[i] * r2 - r1 * v1[j]) / det
                used = (i, j)
                break
        if used is not None:
            break
    steps.append(_step('Solve parameter system', 'Set components equal and solve for t and T', None, 't = %s, T = %s' % (_fmt_num(t0), _fmt_num(T0))))
    # Check remaining coordinate if 3D
    meet = True
    if n == 3:
        k = 3 - used[0] - used[1]
        z1 = p1[k] + t0 * v1[k]
        z2 = p2[k] + T0 * v2[k]
        meet = abs(z1 - z2) < 1e-6
        steps.append(_step('Check 3rd coordinate', 'Verify remaining equation', None, '%s = %s' % (_fmt_num(z1), _fmt_num(z2)) if meet else '%s != %s (skew)' % (_fmt_num(z1), _fmt_num(z2))))
    if not meet:
        verdict = 'skew (no intersection)'
        return {
            'has_steps': True, 'ok': True, 'title': 'Intersection of Lines',
            'problem_2d': _spec2d('lines(%s, %s)' % (_vec_str(c1), _vec_str(c2))),
            'answer_2d': ('sym', verdict), 'answer_str': verdict,
            'relation': 'skew', 'point': None,
            'steps': steps, 'methods': ['Parametric System'], 'method_idx': 0,
        }
    pt = [_fmt_num(p1[i] + t0 * v1[i]) for i in range(n)]
    pt_s = '(' + ', '.join(pt) + ')'
    steps.append(_step('Intersection point', 'Substitute t = %s into l1(t)' % _fmt_num(t0), None, pt_s))
    return {
        'has_steps': True, 'ok': True, 'title': 'Intersection of Lines',
        'problem_2d': _spec2d('lines(%s, %s)' % (_vec_str(c1), _vec_str(c2))),
        'answer_2d': _spec2d(pt_s), 'answer_str': pt_s,
        'relation': 'intersect', 'point': pt, 't': t0, 'T': T0,
        'steps': steps, 'methods': ['Parametric System'], 'method_idx': 0,
    }


def plane_eq(P, n_vec):
    """Equation of plane through point P with normal vector n."""
    p, n = _parse_vec(P), _parse_vec(n_vec)
    if len(p) != 3 or len(n) != 3:
        return {'has_steps': False, 'ok': False, 'error': 'Plane requires 3D point and normal vector'}
    pn_form = '(%s)*(x - (%s)) + (%s)*(y - (%s)) + (%s)*(z - (%s)) = 0' % (n[0], p[0], n[1], p[1], n[2], p[2])
    d_rhs = dot_product(n, p)['answer_str']
    vars3 = ('x', 'y', 'z')
    lhs_parts = []
    for i in range(3):
        fn = _to_float(n[i])
        if fn is not None and abs(fn) < 1e-11:
            continue
        if fn is not None:
            neg = fn < 0
            an = _fmt_num(abs(fn))
            tm = vars3[i] if an == '1' else an + '*' + vars3[i]
            if not lhs_parts:
                lhs_parts.append(('-' + tm) if neg else tm)
            else:
                lhs_parts.append((' - ' + tm) if neg else (' + ' + tm))
        else:
            lhs_parts.append((' + ' if lhs_parts else '') + '(%s)*%s' % (n[i], vars3[i]))
    eq_str = (''.join(lhs_parts) if lhs_parts else '0') + ' = ' + d_rhs
    steps = [
        _step('Point-normal form', 'n1*(x-x0) + n2*(y-y0) + n3*(z-z0) = 0', None, pn_form),
        _step('Expand and simplify', 'Move constants to right side (n . P = %s)' % d_rhs, pn_form, eq_str),
    ]
    return {
        'has_steps': True, 'ok': True, 'title': 'Equation of a Plane',
        'problem_2d': _spec2d('plane(%s, %s)' % (_vec_str(p), _vec_str(n))),
        'answer_2d': _spec2d(eq_str), 'answer_str': eq_str,
        'normal': n, 'steps': steps, 'methods': ['Point-Normal Form'], 'method_idx': 0,
    }


def plane_3pts(P, Q, R):
    """Equation of plane through 3 points P, Q, R."""
    p, q, r = _parse_vec(P), _parse_vec(Q), _parse_vec(R)
    if len(p) != 3 or len(q) != 3 or len(r) != 3:
        return {'has_steps': False, 'ok': False, 'error': 'Plane requires three 3D points'}
    pq = [_sub_s(q[i], p[i]) for i in range(3)]
    pr = [_sub_s(r[i], p[i]) for i in range(3)]
    cr = cross_product(pq, pr)
    n_vec = cr['vector']
    res = plane_eq(p, n_vec)
    pre = [
        _step('Two vectors in plane', 'Compute PQ = Q - P and PR = R - P', None, 'PQ = %s, PR = %s' % (_vec_str(pq), _vec_str(pr))),
        _step('Normal vector', 'Take cross product n = PQ x PR', None, 'n = ' + _vec_str(n_vec), substeps=cr['steps']),
    ]
    res['steps'] = pre + res['steps']
    res['title'] = 'Plane Through Three Points'
    return res


# =========================================================================
# 3. SPACE CURVES r(t)
# =========================================================================

def curve_velocity(r, t='t'):
    """Velocity r'(t) and speed |r'(t)| of a space curve r(t)."""
    comps = _parse_vec(r)
    vel = [_diff_1(c, t) for c in comps]
    sp_sq, is_const = _simp_speed_sq(vel, t)
    speed = _sqrt_exact_str(sp_sq) if is_const else ('sqrt(%s)' % sp_sq)
    vel_s = _vec_str(vel)
    steps = [
        _step('Differentiate components', 'Take d/d%s of each component of r(%s)' % (t, t), 'r(%s) = %s' % (t, _vec_str(comps)), "r'(%s) = %s" % (t, vel_s)),
        _step('Speed |r\'(t)|', 'Compute magnitude of velocity vector', None, "|r'(%s)| = %s" % (t, speed)),
    ]
    return {
        'has_steps': True, 'ok': True, 'title': 'Space Curve Velocity & Speed',
        'problem_2d': _spec2d('r(%s) = %s' % (t, _vec_str(comps))),
        'answer_2d': _spec2d(vel_s), 'answer_str': vel_s,
        'velocity': vel, 'speed_str': speed, 'speed_is_const': is_const,
        'steps': steps, 'methods': ['Componentwise Derivative'], 'method_idx': 0,
    }


def unit_tangent(r, t='t', t0=None):
    """Unit tangent vector T(t) = r'(t) / |r'(t)| (optionally at t0)."""
    cv = curve_velocity(r, t)
    vel, speed = cv['velocity'], cv['speed_str']
    steps = list(cv['steps'])
    if t0 is not None:
        t0f = _to_float(t0)
        if t0f is None:
            return {'has_steps': False, 'ok': False, 'error': 'Invalid t0'}
        v0 = [_fmt_num(_eval_expr_at(c, {t: t0f})) for c in vel]
        n0 = vec_norm(v0)
        T0 = [_div_s(c, n0['answer_str']) for c in v0]
        ans = _vec_str(T0)
        steps.append(_step('Evaluate at t = ' + str(t0), "Compute r'(%s) and |r'(%s)|" % (t0, t0), None, "r'(%s) = %s, |r'(%s)| = %s" % (t0, _vec_str(v0), t0, n0['answer_str'])))
        steps.append(_step('Unit tangent vector', 'Divide r\'(t0) by |r\'(t0)|', None, 'T(%s) = %s' % (t0, ans)))
    else:
        T = [_div_s(c, speed) for c in vel]
        ans = _vec_str(T)
        steps.append(_step('Unit tangent vector', "T(%s) = r'(%s) / |r'(%s)|" % (t, t, t), None, 'T(%s) = %s' % (t, ans)))
    return {
        'has_steps': True, 'ok': True, 'title': 'Unit Tangent Vector',
        'problem_2d': cv['problem_2d'], 'answer_2d': _spec2d(ans), 'answer_str': ans,
        'steps': steps, 'methods': ['Unit Tangent Formula'], 'method_idx': 0,
    }


def tangent_line(r, at, t='t'):
    """Tangent line to space curve r(t) at parameter value t0."""
    comps = _parse_vec(r)
    cv = curve_velocity(comps, t)
    t0f = _to_float(at)
    if t0f is None:
        return {'has_steps': False, 'ok': False, 'error': 'Parameter t0 must be numeric'}
    p0 = [_fmt_num(_eval_expr_at(c, {t: t0f})) for c in comps]
    v0 = [_fmt_num(_eval_expr_at(c, {t: t0f})) for c in cv['velocity']]
    line_c = [_add_s(p0[i], _mul_s(v0[i], t)) for i in range(len(comps))]
    ans = _vec_str(line_c)
    steps = [
        _step('Point on curve', 'Evaluate P0 = r(%s)' % at, None, 'P0 = ' + _vec_str(p0)),
        _step('Tangent vector', "Differentiate r(%s) and evaluate at %s" % (t, at), "r'(%s) = %s" % (t, _vec_str(cv['velocity'])), "v = r'(%s) = %s" % (at, _vec_str(v0))),
        _step('Tangent line equation', 'L(%s) = P0 + %s*v' % (t, t), None, 'L(%s) = %s' % (t, ans)),
    ]
    return {
        'has_steps': True, 'ok': True, 'title': 'Tangent Line to Space Curve',
        'problem_2d': _spec2d('tanline(%s, %s)' % (_vec_str(comps), at)),
        'answer_2d': _spec2d(ans), 'answer_str': ans,
        'steps': steps, 'methods': ['Derivative Tangent'], 'method_idx': 0,
    }


def arc_length(r, a, b, t='t'):
    """Arc length L = int_a^b |r'(t)| dt of a space curve."""
    comps = _parse_vec(r)
    cv = curve_velocity(comps, t)
    vel, speed, is_const = cv['velocity'], cv['speed_str'], cv['speed_is_const']
    fa, fb = _to_float(a), _to_float(b)
    if fa is None or fb is None:
        return {'has_steps': False, 'ok': False, 'error': 'Bounds must be numeric'}
    if fa > fb:
        fa, fb, a, b = fb, fa, b, a
    steps = list(cv['steps'])
    int_expr = 'integrate(%s, %s, %s, %s)' % (speed, t, a, b)
    steps.append(_step('Arc length integral', 'Set up L = integrate(|r\'(t)|, t, a, b)', None, 'L = ' + int_expr))

    exact = None
    if is_const:
        # Exact constant speed * (b - a)
        diff_ba = _sub_s(str(b), str(a))
        exact = _mul_s(speed, diff_ba)
    else:
        exact = _cas_eval(int_expr)
        if exact is not None and ('integrate(' in exact or 'int(' in exact):
            exact = None

    # Composite Simpson numeric integration (n=64)
    N = 64
    h = (fb - fa) / N
    def sp_fn(tv):
        tot = 0.0
        for c in vel:
            v = _eval_expr_at(c, {t: tv})
            if v is None:
                return 0.0
            tot += v * v
        return math.sqrt(tot)
    s_acc = sp_fn(fa) + sp_fn(fb)
    for i in range(1, N):
        s_acc += (4.0 if (i & 1) else 2.0) * sp_fn(fa + i * h)
    num_val = s_acc * h / 3.0

    ans = exact if exact is not None else _fmt_num(num_val, 6)
    if exact is not None:
        steps.append(_step('Evaluate integral', 'Exact arc length (approx %s)' % _fmt_num(num_val, 6), int_expr, 'L = ' + exact))
    else:
        steps.append(_step('Numerical evaluation', 'Evaluate definite integral via Simpson rule', int_expr, 'L = ' + ans))
    return {
        'has_steps': True, 'ok': True, 'title': 'Arc Length of Space Curve',
        'problem_2d': _spec2d('arclen(%s, %s, %s)' % (_vec_str(comps), a, b)),
        'answer_2d': _spec2d(ans), 'answer_str': ans,
        'value': num_val, 'steps': steps, 'methods': ['Speed Integral'], 'method_idx': 0,
    }


def curvature(r, t='t', t0=None):
    """Curvature kappa = |r'(t) x r''(t)| / |r'(t)|^3."""
    comps = _parse_vec(r)
    if len(comps) == 2:
        comps = comps + ['0']
    vel = [_diff_1(c, t) for c in comps]
    acc = [_diff_1(c, t) for c in vel]
    steps = [
        _step('Velocity & acceleration', "Compute r'(%s) and r''(%s)" % (t, t), None, "r' = %s, r'' = %s" % (_vec_str(vel), _vec_str(acc))),
    ]
    if t0 is not None:
        t0f = _to_float(t0)
        if t0f is None:
            return {'has_steps': False, 'ok': False, 'error': 'Invalid t0'}
        v0 = [_fmt_num(_eval_expr_at(c, {t: t0f})) for c in vel]
        a0 = [_fmt_num(_eval_expr_at(c, {t: t0f})) for c in acc]
        cr = cross_product(v0, a0)
        ncr = vec_norm(cr['vector'])
        nv = vec_norm(v0)
        if nv['value'] is None or nv['value'] < 1e-12:
            return {'has_steps': False, 'ok': False, 'error': 'Zero speed at t0'}
        kval = ncr['value'] / (nv['value'] ** 3)
        ans = _fmt_num(kval, 6)
        steps.append(_step('Cross product at t0', "Compute r'(%s) x r''(%s)" % (t0, t0), None, cr['answer_str']))
        steps.append(_step('Curvature formula', 'kappa = |r\' x r\'\'| / |r\'|^3', None, 'kappa = (%s)/(%s)^3 = %s' % (ncr['answer_str'], nv['answer_str'], ans)))
        return {
            'has_steps': True, 'ok': True, 'title': 'Curvature',
            'problem_2d': _spec2d('curvature(%s, %s)' % (_vec_str(comps), t0)),
            'answer_2d': _spec2d(ans), 'answer_str': ans,
            'value': kval, 'steps': steps, 'methods': ['Cross-Product Formula'], 'method_idx': 0,
        }
    # Check if curvature is constant (circle / helix!)
    kvals = []
    for tv in (0.17, 0.89, 1.73, 2.51):
        v_n = [_eval_expr_at(c, {t: tv}) for c in vel]
        a_n = [_eval_expr_at(c, {t: tv}) for c in acc]
        if any(x is None for x in v_n + a_n):
            kvals = []
            break
        cx = v_n[1] * a_n[2] - v_n[2] * a_n[1]
        cy = v_n[2] * a_n[0] - v_n[0] * a_n[2]
        cz = v_n[0] * a_n[1] - v_n[1] * a_n[0]
        sp = math.sqrt(v_n[0] ** 2 + v_n[1] ** 2 + v_n[2] ** 2)
        if sp < 1e-10:
            kvals = []
            break
        kvals.append(math.sqrt(cx * cx + cy * cy + cz * cz) / (sp ** 3))
    if kvals and all(abs(k - kvals[0]) < 1e-6 * (1.0 + abs(kvals[0])) for k in kvals[1:]):
        ans = _fmt_num(kvals[0], 6)
        steps.append(_step('Curvature formula', 'kappa = |r\' x r\'\'| / |r\'|^3 simplifies to a constant', None, 'kappa = ' + ans))
        return {
            'has_steps': True, 'ok': True, 'title': 'Curvature',
            'problem_2d': _spec2d('curvature(%s)' % _vec_str(comps)),
            'answer_2d': _spec2d(ans), 'answer_str': ans,
            'value': kvals[0], 'steps': steps, 'methods': ['Cross-Product Formula'], 'method_idx': 0,
        }
    cr = cross_product(vel, acc)
    sp_sq, _ = _simp_speed_sq(vel, t)
    cr_sq, _ = _simp_speed_sq(cr['vector'], t)
    ans = 'sqrt(%s)/(%s)^(3/2)' % (cr_sq, sp_sq)
    steps.append(_step('Cross product', "Compute r'(t) x r''(t)", None, cr['answer_str']))
    steps.append(_step('Curvature formula', 'kappa = |r\' x r\'\'| / |r\'|^3', None, 'kappa = ' + ans))
    return {
        'has_steps': True, 'ok': True, 'title': 'Curvature',
        'problem_2d': _spec2d('curvature(%s)' % _vec_str(comps)),
        'answer_2d': _spec2d(ans), 'answer_str': ans,
        'steps': steps, 'methods': ['Cross-Product Formula'], 'method_idx': 0,
    }


# =========================================================================
# 4. PARTIAL DERIVATIVES, GRADIENT & MULTIPLE INTEGRALS
# =========================================================================

def partial_deriv(expr_str, var):
    """Partial derivative df/d(var) treating other variables as constants."""
    d = _diff_1(expr_str, var)
    steps = [
        _step('Partial differentiation', 'Treat all variables other than %s as constants' % var, 'd/d%s(%s)' % (var, expr_str), d),
    ]
    return {
        'has_steps': True, 'ok': True, 'title': 'Partial Derivative',
        'problem_2d': _spec2d('diff(%s, %s)' % (expr_str, var)),
        'answer_2d': _spec2d(d), 'answer_str': d,
        'steps': steps, 'methods': ['Partial Differentiation'], 'method_idx': 0,
    }


def gradient(expr_str, vars_list=None):
    """Gradient vector grad(f) = [df/dx, df/dy, ...]."""
    if vars_list is None:
        vs = []
        for v in ('x', 'y', 'z'):
            # Check standalone variable occurrence
            s = str(expr_str)
            found = False
            for i, ch in enumerate(s):
                if ch == v:
                    l_ok = (i == 0) or (not s[i - 1].isalpha())
                    r_ok = (i + 1 == len(s)) or (not s[i + 1].isalpha())
                    if l_ok and r_ok:
                        found = True
                        break
            if found:
                vs.append(v)
        if not vs:
            vs = ['x', 'y']
    else:
        vs = list(vars_list)
    partials = []
    steps = []
    for v in vs:
        dv = _diff_1(expr_str, v)
        partials.append(dv)
        steps.append(_step('Partial wrt ' + v, 'Differentiate treating other variables as constants', 'd/d%s(%s)' % (v, expr_str), 'df/d%s = %s' % (v, dv)))
    ans = _vec_str(partials)
    steps.append(_step('Assemble gradient', 'Combine partial derivatives into gradient vector', None, 'grad(f) = ' + ans))
    return {
        'has_steps': True, 'ok': True, 'title': 'Gradient Vector',
        'problem_2d': _spec2d('grad(%s)' % expr_str),
        'answer_2d': _spec2d(ans), 'answer_str': ans,
        'vector': partials, 'vars': vs,
        'steps': steps, 'methods': ['Partial Derivatives'], 'method_idx': 0,
    }


grad = gradient


def multi_integral(expr_str, bounds):
    """Iterated double/triple integral: bounds = [(var1, lo1, hi1), (var2, lo2, hi2), ...], inner first."""
    cur = str(expr_str).strip()
    steps = []
    all_num = True
    for (v, lo, hi) in bounds:
        q = 'integrate(%s, %s, %s, %s)' % (cur, v, lo, hi)
        nxt = _cas_eval(q)
        if nxt is None or 'integrate(' in nxt or 'int(' in nxt:
            all_num = False
            break
        steps.append(_step('Integrate wrt ' + v, 'Evaluate inner integral from %s to %s' % (lo, hi), q, nxt))
        cur = nxt

    if all_num and steps:
        return {
            'has_steps': True, 'ok': True, 'title': 'Multiple Integral',
            'problem_2d': _spec2d('integrate(%s)' % expr_str),
            'answer_2d': _spec2d(cur), 'answer_str': cur,
            'value': _to_float(cur), 'steps': steps, 'methods': ['Iterated Integration'], 'method_idx': 0,
        }

    # Numeric 2D Simpson fallback for constant/expression bounds [(y, y1, y2), (x, x1, x2)]
    if len(bounds) == 2:
        (vy, ylo_s, yhi_s), (vx, xlo_s, xhi_s) = bounds
        fx0, fx1 = _to_float(xlo_s), _to_float(xhi_s)
        if fx0 is not None and fx1 is not None:
            nx, ny = 24, 24
            hx = (fx1 - fx0) / nx
            tot_x = 0.0
            for ix in range(nx + 1):
                wx = 1.0 if (ix == 0 or ix == nx) else (4.0 if (ix & 1) else 2.0)
                xv = fx0 + ix * hx
                fy0 = _eval_expr_at(str(ylo_s), {vx: xv})
                fy1 = _eval_expr_at(str(yhi_s), {vx: xv})
                if fy0 is None or fy1 is None:
                    return {'has_steps': False, 'ok': False, 'error': 'Invalid integral bounds'}
                hy = (fy1 - fy0) / ny
                tot_y = 0.0
                for iy in range(ny + 1):
                    wy = 1.0 if (iy == 0 or iy == ny) else (4.0 if (iy & 1) else 2.0)
                    yv = fy0 + iy * hy
                    fv = _eval_expr_at(expr_str, {vx: xv, vy: yv})
                    tot_y += wy * (fv if fv is not None else 0.0)
                tot_x += wx * (tot_y * hy / 3.0)
            val = tot_x * hx / 3.0
            ans = _fmt_num(val, 6)
            steps = [
                _step('Set up iterated integral', 'Integrate wrt %s in [%s, %s], then %s in [%s, %s]' % (vy, ylo_s, yhi_s, vx, xlo_s, xhi_s), None, 'int_%s^%s int_%s^%s (%s) d%s d%s' % (xlo_s, xhi_s, ylo_s, yhi_s, expr_str, vy, vx)),
                _step('Evaluate double integral', 'Exact/numerical iterated value', None, ans),
            ]
            return {
                'has_steps': True, 'ok': True, 'title': 'Double Integral',
                'problem_2d': _spec2d(expr_str), 'answer_2d': _spec2d(ans), 'answer_str': ans,
                'value': val, 'steps': steps, 'methods': ['Iterated Integration'], 'method_idx': 0,
            }
    return {'has_steps': False, 'ok': False, 'error': 'Could not evaluate multiple integral'}


# =========================================================================
# 5. UNIFIED DISPATCHER & PACK REGISTRATION
# =========================================================================

def vector_steps(text, env=None, angle_mode='rad'):
    """Parse and solve Calc 3 / vector command strings with textbook steps."""
    s = str(text).strip()
    if '(' not in s or not s.endswith(')'):
        return {'has_steps': False, 'ok': False, 'steps': []}
    idx = s.find('(')
    cmd = s[:idx].strip().lower()
    args = _split_top(s[idx + 1:-1], ',')
    if cmd in ('dot', 'dotp') and len(args) == 2:
        return dot_product(args[0], args[1])
    if cmd in ('cross', 'crossp') and len(args) == 2:
        return cross_product(args[0], args[1])
    if cmd in ('norm', 'mag', 'length') and len(args) == 1:
        return vec_norm(args[0])
    if cmd in ('proj', 'project') and len(args) == 2:
        return vec_proj(args[0], args[1])
    if cmd == 'angle' and len(args) == 2:
        return vec_angle(args[0], args[1], angle_mode=angle_mode)
    if cmd in ('line2p', 'line3d') and len(args) == 2:
        return line_3d(args[0], args[1])
    if cmd == 'lines' and len(args) == 2:
        return lines_intersect(args[0], args[1])
    if cmd == 'plane':
        if len(args) == 2:
            return plane_eq(args[0], args[1])
        if len(args) == 3:
            return plane_3pts(args[0], args[1], args[2])
    if cmd in ('vel', 'velocity') and len(args) >= 1:
        return curve_velocity(args[0], args[1] if len(args) > 1 else 't')
    if cmd in ('utangent', 'unittan', 'unit_tangent'):
        if len(args) == 1:
            return unit_tangent(args[0])
        if len(args) == 2:
            return unit_tangent(args[0], t0=args[1])
        if len(args) == 3:
            return unit_tangent(args[0], t=args[1], t0=args[2])
    if cmd == 'tanline' and len(args) >= 2:
        return tangent_line(args[0], args[1], args[2] if len(args) > 2 else 't')
    if cmd in ('arclen', 'arclength') and len(args) >= 3:
        return arc_length(args[0], args[1], args[2], args[3] if len(args) > 3 else 't')
    if cmd in ('curvature', 'kappa'):
        if len(args) == 1:
            return curvature(args[0])
        if len(args) == 2:
            return curvature(args[0], t0=args[1])
        return curvature(args[0], t=args[1], t0=args[2])
    if cmd in ('grad', 'gradient'):
        if len(args) == 1:
            return gradient(args[0])
        return gradient(args[0], _parse_vec(args[1]))
    if cmd == 'partial' and len(args) == 2:
        return partial_deriv(args[0], args[1])
    if cmd in ('dblint', 'int2') and len(args) == 7:
        return multi_integral(args[0], [(args[1], args[2], args[3]), (args[4], args[5], args[6])])
    return {'has_steps': False, 'ok': False, 'steps': []}


def _register_cmds():
    _, fecas = _get_cas()
    if fecas is None or not hasattr(fecas, 'register_pack_cmd'):
        return
    def _wrap(name):
        def _fn(args, env=None, angle_mode='rad'):
            arg_s = ', '.join(str(a) for a in args) if isinstance(args, (list, tuple)) else str(args)
            res = vector_steps('%s(%s)' % (name, arg_s), env=env, angle_mode=angle_mode)
            if not res.get('ok'):
                return {'ok': False, 'error': res.get('error', name + ' failed')}
            return {
                'ok': True, 'exact': res['answer_str'],
                'approx': _fmt_num(res['value'], 6) if res.get('value') is not None else None,
                'spec2d': res['answer_2d'], 'steps_res': res,
            }
        return _fn
    for nm in ('dot', 'cross', 'norm', 'proj', 'angle', 'grad', 'line2p', 'lines', 'plane', 'tanline', 'arclen', 'curvature', 'dblint'):
        try:
            fecas.register_pack_cmd(nm, _wrap(nm))
        except Exception:
            pass


_register_cmds()
