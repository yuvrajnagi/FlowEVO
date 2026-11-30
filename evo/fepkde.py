# fepkde.py - FlowEvo Differential Equations Pack
# CircuitPython / TI-Python compatible (stdlib: math only)

import math
import sys

_PI = math.pi
_E = math.e
_SLOPE_CACHE = {}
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
    fecore, _ = _get_cas()
    if fecore is not None:
        try:
            return fecore.to_2d(fecore.parse_expr(text))
        except Exception:
            pass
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
    # Exact small fraction snap
    for q in range(2, 25):
        p = round(v * q)
        if abs(v - p / q) < 1e-8:
            g = _gcd(abs(int(p)), q)
            pn, qn = int(p) // g, q // g
            if qn == 1:
                return str(pn)
            return '%d/%d' % (pn, qn)
    s = ('%.' + str(sig) + 'g') % v
    if 'e' not in s and 'E' not in s and '.' in s:
        s = s.rstrip('0').rstrip('.')
    return '0' if s == '-0' else s


def _fmt_coeff(c, term, first=False):
    if abs(c) < 1e-10:
        return ''
    neg = c < 0
    ac = abs(c)
    cs = _fmt_num(ac)
    if not term:
        body = cs
    else:
        body = term if cs == '1' else (cs + '*' + term)
    if first:
        return ('-' + body) if neg else body
    return (' - ' + body) if neg else (' + ' + body)


def _norm_ode_text(s):
    """Normalize unicode primes, minus signs, dy/dx, d^2y/dx^2 into y'' and y'."""
    s = str(s).strip()
    s = s.replace('\u2212', '-').replace('\u2033', "''").replace('\u2032', "'")
    s = s.replace('\u00b7', '*').replace('\u00d7', '*').replace('\u03c0', 'pi')
    s = s.replace('d^2y/dx^2', "y''").replace('d2y/dx2', "y''")
    s = s.replace('dy/dx', "y'").replace('y(x)', 'y')
    return s


def _insert_mul(s):
    """Insert explicit * for implicit multiplication in ODE strings."""
    out = []
    n = len(s)
    i = 0
    while i < n:
        ch = s[i]
        out.append(ch)
        if i + 1 < n:
            nxt = s[i + 1]
            # 2x, 2y, 2(, )x, )(, )2
            if (ch.isdigit() or ch == ')') and (nxt.isalpha() or nxt == '('):
                if not (ch.isdigit() and nxt in ('e', 'E') and i + 2 < n and (s[i + 2].isdigit() or s[i + 2] in '+-')):
                    out.append('*')
            elif ch == ')' and nxt.isdigit():
                out.append('*')
            elif ch in ('x', 'y') and nxt == '(':
                if i == 0 or not s[i - 1].isalpha():
                    out.append('*')
            elif ch == 'x' and nxt == 'y':
                if i == 0 or not s[i - 1].isalpha():
                    out.append('*')
            elif ch == 'y' and nxt == 'x':
                if i == 0 or not s[i - 1].isalpha():
                    out.append('*')
        i += 1
    return ''.join(out)


def _to_py_expr(expr_str):
    s = _norm_ode_text(expr_str)
    s = s.replace("y''", '_Y2_').replace("y'", '_Y1_')
    s = _insert_mul(s)
    s = s.replace('^', '**')
    return s


def _make_ode_eval(expr_str, angle_mode='rad'):
    code_str = _to_py_expr(expr_str)
    try:
        code_obj = compile(code_str, '<ode>', 'eval')
    except Exception:
        return None
    scale = (_PI / 180.0) if angle_mode == 'deg' else 1.0
    ns = {
        '__builtins__': {},
        'pi': _PI, 'e': _E,
        'sin': lambda u: math.sin(u * scale),
        'cos': lambda u: math.cos(u * scale),
        'tan': lambda u: math.tan(u * scale),
        'sec': lambda u: 1.0 / math.cos(u * scale),
        'csc': lambda u: 1.0 / math.sin(u * scale),
        'cot': lambda u: math.cos(u * scale) / math.sin(u * scale),
        'asin': math.asin, 'acos': math.acos, 'atan': math.atan,
        'arcsin': math.asin, 'arccos': math.acos, 'arctan': math.atan,
        'sqrt': math.sqrt, 'abs': abs, 'exp': math.exp,
        'ln': math.log, 'log': lambda u, b=10.0: math.log(u) / math.log(b),
    }

    def ev(xv, yv=0.0, y1=0.0, y2=0.0):
        ns['x'] = float(xv)
        ns['y'] = float(yv)
        ns['_Y1_'] = float(y1)
        ns['_Y2_'] = float(y2)
        try:
            v = eval(code_obj, ns, {})
            if isinstance(v, complex):
                if abs(v.imag) < 1e-9:
                    v = v.real
                else:
                    return None
            v = float(v)
            if math.isnan(v) or math.isinf(v):
                return None
            return v
        except Exception:
            return None

    return ev


def _split_top(s, sep):
    parts = []
    depth = 0
    last = 0
    for i, ch in enumerate(s):
        if ch in '([{':
            depth += 1
        elif ch in ')]}':
            depth -= 1
        elif depth == 0 and ch == sep:
            parts.append(s[last:i].strip())
            last = i + 1
    parts.append(s[last:].strip())
    return parts


# =========================================================================
# 1. SLOPE FIELD HELPER (for fegrph.py)
# =========================================================================

def slope_at(ode_str, x, y, angle_mode='rad'):
    """Evaluate dy/dx at (x, y) for slope field rendering."""
    key = (str(ode_str), angle_mode)
    entry = _SLOPE_CACHE.get(key)
    if entry is None:
        if len(_SLOPE_CACHE) > 24:
            _SLOPE_CACHE.clear()
        s = _norm_ode_text(ode_str)
        eqs = _split_top(s, '=')
        if len(eqs) == 2:
            lhs, rhs = eqs[0], eqs[1]
            if lhs.replace(' ', '') == "y'":
                fn = _make_ode_eval(rhs, angle_mode)
                entry = ('direct', fn)
            elif rhs.replace(' ', '') == "y'":
                fn = _make_ode_eval(lhs, angle_mode)
                entry = ('direct', fn)
            else:
                fn = _make_ode_eval('(' + lhs + ')-(' + rhs + ')', angle_mode)
                entry = ('implicit', fn)
        else:
            fn = _make_ode_eval(s, angle_mode)
            entry = ('direct', fn)
        _SLOPE_CACHE[key] = entry

    kind, fn = entry
    if fn is None:
        return None
    if kind == 'direct':
        return fn(x, y, 0.0, 0.0)
    # Linear in y': F(x, y, y') = c0 + c1 * y' = 0 -> y' = -c0 / c1
    c0 = fn(x, y, 0.0, 0.0)
    c1 = fn(x, y, 1.0, 0.0)
    if c0 is None or c1 is None:
        return None
    denom = c1 - c0
    if abs(denom) < 1e-12:
        return None
    return -c0 / denom


# =========================================================================
# 2. SYMBOLIC / ANALYTIC INTEGRATION HELPERS FOR ODEs
# =========================================================================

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


def _cas_integrate(expr_str, var='x', angle_mode='rad'):
    res = _cas_eval('integrate(%s, %s)' % (expr_str, var), angle_mode)
    if res is not None:
        # Strip trailing "+ C"
        r = res.strip()
        if r.endswith('+ C'):
            r = r[:-3].strip()
        elif r.endswith('+C'):
            r = r[:-2].strip()
        if 'integrate(' not in r and 'int(' not in r:
            return r
    return _basic_integrate(expr_str, var)


def _basic_integrate(expr_str, var='x'):
    """Fallback elementary integrator for common ODE pieces."""
    s = expr_str.replace(' ', '').replace('\u2212', '-')
    # Constant
    try:
        c = float(s)
        if abs(c) < 1e-12:
            return '0'
        cs = _fmt_num(c)
        return var if cs == '1' else ('-' + var if cs == '-1' else cs + '*' + var)
    except Exception:
        pass
    if s == var:
        return '%s^2/2' % var
    if s == '-' + var:
        return '-%s^2/2' % var
    if s == '1/' + var:
        return 'ln(abs(%s))' % var
    if s == '-1/' + var:
        return '-ln(abs(%s))' % var
    if s == '1/' + var + '^2':
        return '-1/' + var
    if s == '-1/' + var + '^2':
        return '1/' + var
    if s == '1/(1+' + var + '^2)' or s == '1/(' + var + '^2+1)':
        return 'arctan(%s)' % var
    if s == 'sin(' + var + ')':
        return '-cos(%s)' % var
    if s == 'cos(' + var + ')':
        return 'sin(%s)' % var
    if s == 'e^' + var or s == 'exp(' + var + ')':
        return 'e^' + var
    if s == 'e^(-' + var + ')' or s == 'exp(-' + var + ')':
        return '-e^(-%s)' % var
    # k*var^n
    if s.startswith(var + '^'):
        try:
            n = float(s[len(var) + 1:])
            if abs(n + 1.0) < 1e-9:
                return 'ln(abs(%s))' % var
            np1 = _fmt_num(n + 1.0)
            return '%s^%s/%s' % (var, np1, np1)
        except Exception:
            pass
    # c*x
    if s.endswith('*' + var):
        try:
            c = float(s[:-len(var) - 1])
            return _fmt_coeff(c / 2.0, var + '^2', first=True)
        except Exception:
            pass
    # c/x
    if s.endswith('/' + var):
        try:
            c = float(s[:-len(var) - 1])
            return _fmt_coeff(c, 'ln(abs(%s))' % var, first=True)
        except Exception:
            pass
    # e^(k*x)
    if s.startswith('e^(') and s.endswith(')'):
        inner = s[3:-1]
        if inner.endswith('*' + var):
            try:
                k = float(inner[:-len(var) - 1])
                if abs(k) > 1e-12:
                    return _fmt_coeff(1.0 / k, 'e^(%s*%s)' % (_fmt_num(k), var), first=True)
            except Exception:
                pass
    return None


def _simp_str(expr_str, angle_mode='rad'):
    r = _cas_eval('simplify(%s)' % expr_str, angle_mode)
    return r if r is not None else expr_str


def _step(rule, text, before_str, after_str, substeps=None):
    return {
        'rule': rule,
        'text': text,
        'before_2d': _spec2d(before_str) if before_str is not None else None,
        'after_2d': _spec2d(after_str),
        'expr_str': after_str,
        'substeps': substeps if substeps else [],
    }


# =========================================================================
# 3. PARSE ODE INPUT & INITIAL CONDITIONS
# =========================================================================

def _parse_ode_request(text):
    """Extract (ode_eq_str, ivps) where ivps = {'y': (x0, y0), 'yp': (x0, yp0)}."""
    s = _norm_ode_text(text)
    for prefix in ('dsolve(', 'desolve(', 'ode('):
        if s.lower().startswith(prefix) and s.endswith(')'):
            s = s[len(prefix):-1].strip()
            break
    # Split on ';' or top-level ','
    raw_parts = []
    for chunk in _split_top(s, ';'):
        raw_parts.extend(_split_top(chunk, ','))
    ode_eq = None
    ivps = {}
    for p in raw_parts:
        ps = p.strip()
        if not ps:
            continue
        if ps in ('x', 'y', 't'):
            continue
        # Check IVP y(x0) = y0 or y'(x0) = y0'
        ps_ns = ps.replace(' ', '')
        if ps_ns.startswith("y'(") and '=' in ps_ns:
            idx_close = ps_ns.find(')')
            idx_eq = ps_ns.find('=')
            if 0 < idx_close < idx_eq:
                x0_s = ps_ns[3:idx_close]
                v0_s = ps_ns[idx_eq + 1:]
                ev_x = _make_ode_eval(x0_s)
                ev_v = _make_ode_eval(v0_s)
                if ev_x and ev_v:
                    xv, vv = ev_x(0), ev_v(0)
                    if xv is not None and vv is not None:
                        ivps['yp'] = (xv, vv, x0_s, v0_s)
                        continue
        if ps_ns.startswith('y(') and '=' in ps_ns:
            idx_close = ps_ns.find(')')
            idx_eq = ps_ns.find('=')
            if 0 < idx_close < idx_eq:
                x0_s = ps_ns[2:idx_close]
                v0_s = ps_ns[idx_eq + 1:]
                ev_x = _make_ode_eval(x0_s)
                ev_v = _make_ode_eval(v0_s)
                if ev_x and ev_v:
                    xv, vv = ev_x(0), ev_v(0)
                    if xv is not None and vv is not None:
                        ivps['y'] = (xv, vv, x0_s, v0_s)
                        continue
        if ode_eq is None:
            ode_eq = ps
    return ode_eq, ivps


# =========================================================================
# 4. 2ND-ORDER CONSTANT-COEFFICIENT ODE: a*y'' + b*y' + c*y = g(x)
# =========================================================================

def _detect_2nd_order_const(F):
    """Test if F(x, y, y', y'') = a*y'' + b*y' + c*y - g(x) with constant a, b, c."""
    pts = (0.3, 1.1, -0.7, 2.0)
    a_vals, b_vals, c_vals = [], [], []
    for xv in pts:
        f0 = F(xv, 0.0, 0.0, 0.0)
        fy = F(xv, 1.0, 0.0, 0.0)
        fy1 = F(xv, 0.0, 1.0, 0.0)
        fy2 = F(xv, 0.0, 0.0, 1.0)
        fchk = F(xv, 2.0, -1.5, 0.5)
        if None in (f0, fy, fy1, fy2, fchk):
            return None
        ci = fy - f0
        bi = fy1 - f0
        ai = fy2 - f0
        # Verify linearity in y, y', y''
        pred = f0 + 2.0 * ci - 1.5 * bi + 0.5 * ai
        if abs(fchk - pred) > 1e-6 * (1.0 + abs(pred)):
            return None
        a_vals.append(ai)
        b_vals.append(bi)
        c_vals.append(ci)
    if abs(a_vals[0]) < 1e-10:
        return None
    for vals in (a_vals, b_vals, c_vals):
        v0 = vals[0]
        for v in vals[1:]:
            if abs(v - v0) > 1e-6 * (1.0 + abs(v0)):
                return None
    a, b, c = a_vals[0], b_vals[0], c_vals[0]
    if a < 0:
        a, b, c = -a, -b, -c
        g_fn = lambda xv: F(xv, 0.0, 0.0, 0.0)
    else:
        g_fn = lambda xv: -F(xv, 0.0, 0.0, 0.0)
    return (a, b, c, g_fn)


def _identify_forcing(g_fn):
    """Identify forcing g(x): zero, polynomial (deg<=2), exponential k*e^(m*x), or A*cos(w*x)+B*sin(w*x)."""
    xs = (0.0, 0.5, 1.0, -0.5, 1.7, 2.3)
    ys = [g_fn(x) for x in xs]
    if any(y is None for y in ys):
        return None
    if all(abs(y) < 1e-9 for y in ys):
        return ('zero',)

    # 1) Polynomial of degree <= 2: p0 + p1*x + p2*x^2
    # Fit from x = 0, 1, -1
    y0 = g_fn(0.0)
    y1 = g_fn(1.0)
    ym1 = g_fn(-1.0)
    if None not in (y0, y1, ym1):
        p0 = y0
        p2 = 0.5 * (y1 + ym1) - y0
        p1 = 0.5 * (y1 - ym1)
        ok = True
        for x, y in zip(xs, ys):
            if abs((p0 + p1 * x + p2 * x * x) - y) > 1e-6 * (1.0 + abs(y)):
                ok = False
                break
        if ok:
            deg = 2 if abs(p2) > 1e-8 else (1 if abs(p1) > 1e-8 else 0)
            return ('poly', [p0, p1, p2][:deg + 1])

    # 2) Exponential k * e^(m*x)
    if abs(y0) > 1e-9 and y0 * y1 > 0:
        m = math.log(y1 / y0)
        k = y0
        ok = True
        for x, y in zip(xs, ys):
            pred = k * math.exp(m * x)
            if abs(pred - y) > 1e-5 * (1.0 + abs(y)):
                ok = False
                break
        if ok:
            return ('exp', k, m)

    # 3) Sinusoid A*cos(w*x) + B*sin(w*x) for common frequencies w
    for w in (1.0, 2.0, 3.0, 4.0, 0.5, _PI, 2.0 * _PI):
        # Solve from x = 0 and x = pi/(2*w)
        A = g_fn(0.0)
        B = g_fn(_PI / (2.0 * w))
        if A is None or B is None:
            continue
        ok = True
        for x, y in zip(xs, ys):
            pred = A * math.cos(w * x) + B * math.sin(w * x)
            if abs(pred - y) > 1e-5 * (1.0 + abs(y)):
                ok = False
                break
        if ok:
            return ('trig', A, B, w)

    return None


def _eval_basis(term_spec, x):
    """Evaluate (val, deriv) of a basis function at x."""
    kind = term_spec[0]
    if kind == 'exp':
        r = term_spec[1]
        v = math.exp(r * x)
        return (v, r * v)
    if kind == 'xexp':
        r = term_spec[1]
        e = math.exp(r * x)
        return (x * e, (1.0 + r * x) * e)
    if kind == 'ecos':
        al, be = term_spec[1], term_spec[2]
        e = math.exp(al * x)
        c, s = math.cos(be * x), math.sin(be * x)
        return (e * c, e * (al * c - be * s))
    if kind == 'esin':
        al, be = term_spec[1], term_spec[2]
        e = math.exp(al * x)
        c, s = math.cos(be * x), math.sin(be * x)
        return (e * s, e * (al * s + be * c))
    return (0.0, 0.0)


def _term_str_2nd(term_spec):
    kind = term_spec[0]
    if kind == 'exp':
        r = term_spec[1]
        if abs(r) < 1e-10:
            return '1'
        rs = _fmt_num(r)
        if rs == '1':
            return 'e^x'
        if rs == '-1':
            return 'e^(-x)'
        return 'e^(%s*x)' % rs
    if kind == 'xexp':
        r = term_spec[1]
        if abs(r) < 1e-10:
            return 'x'
        rs = _fmt_num(r)
        if rs == '1':
            return 'x*e^x'
        if rs == '-1':
            return 'x*e^(-x)'
        return 'x*e^(%s*x)' % rs
    if kind in ('ecos', 'esin'):
        al, be = term_spec[1], term_spec[2]
        fn = 'cos' if kind == 'ecos' else 'sin'
        bs = _fmt_num(be)
        arg = 'x' if bs == '1' else (bs + '*x')
        trig = '%s(%s)' % (fn, arg)
        if abs(al) < 1e-10:
            return trig
        als = _fmt_num(al)
        ep = 'e^x' if als == '1' else ('e^(-x)' if als == '-1' else 'e^(%s*x)' % als)
        return ep + '*' + trig
    return '0'


def _solve_2nd_const(ode_eq, a, b, c, g_fn, ivps, angle_mode='rad'):
    forcing = _identify_forcing(g_fn)
    if forcing is None:
        return None
    steps = []
    # Characteristic equation
    char_lhs = _fmt_coeff(a, 'r^2', True) + _fmt_coeff(b, 'r', False) + _fmt_coeff(c, '', False)
    char_eq = char_lhs + ' = 0'
    steps.append(_step('Characteristic equation', 'Replace y\'\', y\', y with r^2, r, 1', ode_eq, char_eq))

    disc = b * b - 4.0 * a * c
    disc_s = _fmt_num(disc)
    if disc > 1e-9:
        sd = math.sqrt(disc)
        r1 = (-b + sd) / (2.0 * a)
        r2 = (-b - sd) / (2.0 * a)
        r1s, r2s = _fmt_num(r1), _fmt_num(r2)
        steps.append(_step('Solve characteristic equation', 'Discriminant = %s > 0 (two distinct real roots)' % disc_s, char_eq, 'r = %s, %s' % (r1s, r2s)))
        b1, b2 = ('exp', r1), ('exp', r2)
        roots = [r1, r2]
    elif abs(disc) <= 1e-9:
        r = -b / (2.0 * a)
        rs = _fmt_num(r)
        steps.append(_step('Solve characteristic equation', 'Discriminant = 0 (repeated real root)', char_eq, 'r = %s' % rs))
        b1, b2 = ('exp', r), ('xexp', r)
        roots = [r, r]
    else:
        al = -b / (2.0 * a)
        be = math.sqrt(-disc) / (2.0 * a)
        als, bes = _fmt_num(al), _fmt_num(be)
        if abs(al) < 1e-10:
            root_s = 'r = +-%s*i' % bes
        else:
            root_s = 'r = %s +- %s*i' % (als, bes)
        steps.append(_step('Solve characteristic equation', 'Discriminant = %s < 0 (complex conjugate roots)' % disc_s, char_eq, root_s))
        b1, b2 = ('ecos', al, be), ('esin', al, be)
        roots = []

    t1s, t2s = _term_str_2nd(b1), _term_str_2nd(b2)
    yh_str = ('C1' if t1s == '1' else 'C1*' + t1s) + ' + ' + ('C2' if t2s == '1' else 'C2*' + t2s)
    if disc < -1e-9 and abs(-b / (2.0 * a)) > 1e-10:
        al = -b / (2.0 * a)
        be = math.sqrt(-disc) / (2.0 * a)
        als, bes = _fmt_num(al), _fmt_num(be)
        ep = 'e^x' if als == '1' else ('e^(-x)' if als == '-1' else 'e^(%s*x)' % als)
        arg = 'x' if bes == '1' else bes + '*x'
        yh_str = '%s*(C1*cos(%s) + C2*sin(%s))' % (ep, arg, arg)
    elif abs(disc) <= 1e-9 and abs(-b / (2.0 * a)) > 1e-10:
        r = -b / (2.0 * a)
        rs = _fmt_num(r)
        ep = 'e^x' if rs == '1' else ('e^(-x)' if rs == '-1' else 'e^(%s*x)' % rs)
        yh_str = '(C1 + C2*x)*' + ep

    steps.append(_step('Homogeneous solution', 'Write the complementary solution y_h', None, 'y_h = ' + yh_str))

    # Particular solution y_p
    yp_fn = lambda x: (0.0, 0.0)
    yp_str = ''
    if forcing[0] == 'poly':
        coeffs = forcing[1]  # [p0, p1, p2]
        deg = len(coeffs) - 1
        # Check resonance at r = 0
        mult = 0
        if abs(c) < 1e-10:
            mult = 2 if abs(b) < 1e-10 else 1
        # Trial y_p = sum_{j=0..deg} A_j * x^(j + mult)
        # Solve linear system matching coefficients of x^0 .. x^deg in a*yp'' + b*yp' + c*yp = sum p_k x^k
        sz = deg + 1
        M = [[0.0] * (sz + 1) for _ in range(sz)]
        for k in range(sz):
            M[k][sz] = coeffs[k]
        for j in range(sz):
            p = j + mult
            # c * x^p -> contributes c to row p (only if p <= deg)
            if p <= deg:
                M[p][j] += c
            # b * p * x^(p-1)
            if p - 1 >= 0 and p - 1 <= deg:
                M[p - 1][j] += b * p
            # a * p * (p-1) * x^(p-2)
            if p - 2 >= 0 and p - 2 <= deg:
                M[p - 2][j] += a * p * (p - 1)
        # Gaussian elimination
        sol = _solve_small_sys(M, sz)
        if sol is None:
            return None
        parts = []
        for j in range(sz - 1, -1, -1):
            p = j + mult
            tm = '' if p == 0 else ('x' if p == 1 else 'x^%d' % p)
            piece = _fmt_coeff(sol[j], tm, first=(len(parts) == 0))
            if piece:
                parts.append(piece)
        yp_str = ''.join(parts) if parts else '0'
        steps.append(_step('Particular solution (undetermined coefficients)', 'Match polynomial coefficients in a*y_p\'\' + b*y_p\' + c*y_p = g(x)', None, 'y_p = ' + yp_str))
        def _yp_poly(x, _sol=sol, _m=mult):
            v, dv = 0.0, 0.0
            for j, aj in enumerate(_sol):
                p = j + _m
                v += aj * (x ** p)
                if p > 0:
                    dv += aj * p * (x ** (p - 1))
            return (v, dv)
        yp_fn = _yp_poly

    elif forcing[0] == 'exp':
        k, m = forcing[1], forcing[2]
        # Multiplicity of m as a characteristic root
        P_m = a * m * m + b * m + c
        Pp_m = 2.0 * a * m + b
        if abs(P_m) > 1e-8:
            A = k / P_m
            s_pow = 0
        elif abs(Pp_m) > 1e-8:
            A = k / Pp_m
            s_pow = 1
        else:
            A = k / (2.0 * a)
            s_pow = 2
        ms = _fmt_num(m)
        ep = 'e^x' if ms == '1' else ('e^(-x)' if ms == '-1' else 'e^(%s*x)' % ms)
        xp = '' if s_pow == 0 else ('x*' if s_pow == 1 else 'x^2*')
        yp_str = _fmt_coeff(A, xp + ep, first=True)
        note = 'Try y_p = A*%s%s' % (xp, ep) + (' (resonance)' if s_pow > 0 else '')
        steps.append(_step('Particular solution (undetermined coefficients)', note, None, 'y_p = ' + yp_str))
        def _yp_exp(x, _A=A, _m=m, _sp=s_pow):
            e = math.exp(_m * x)
            if _sp == 0:
                return (_A * e, _A * _m * e)
            if _sp == 1:
                return (_A * x * e, _A * (1.0 + _m * x) * e)
            return (_A * x * x * e, _A * (2.0 * x + _m * x * x) * e)
        yp_fn = _yp_exp

    elif forcing[0] == 'trig':
        A0, B0, w = forcing[1], forcing[2], forcing[3]
        # Check resonance: a*(-w^2) + c == 0 and b*w == 0
        d1 = c - a * w * w
        d2 = b * w
        ws = _fmt_num(w)
        arg = 'x' if ws == '1' else (ws + '*x')
        if abs(d1) > 1e-8 or abs(d2) > 1e-8:
            # Solve: d1*C + d2*S = A0, -d2*C + d1*S = B0
            det = d1 * d1 + d2 * d2
            C_c = (d1 * A0 - d2 * B0) / det
            S_c = (d2 * A0 + d1 * B0) / det
            parts = []
            pc = _fmt_coeff(C_c, 'cos(%s)' % arg, True)
            if pc:
                parts.append(pc)
            ps = _fmt_coeff(S_c, 'sin(%s)' % arg, first=(len(parts) == 0))
            if ps:
                parts.append(ps)
            yp_str = ''.join(parts) if parts else '0'
            steps.append(_step('Particular solution (undetermined coefficients)', 'Try y_p = A*cos(%s) + B*sin(%s)' % (arg, arg), None, 'y_p = ' + yp_str))
            def _yp_trig(x, _C=C_c, _S=S_c, _w=w):
                cs, sn = math.cos(_w * x), math.sin(_w * x)
                return (_C * cs + _S * sn, -_C * _w * sn + _S * _w * cs)
            yp_fn = _yp_trig
        else:
            # Resonance: y_p = x*(C*cos(wx) + S*sin(wx))
            # a*y_p'' + c*y_p = 2*a*w*(-C*sin(wx) + S*cos(wx)) = A0*cos(wx) + B0*sin(wx)
            S_c = A0 / (2.0 * a * w)
            C_c = -B0 / (2.0 * a * w)
            parts = []
            pc = _fmt_coeff(C_c, 'x*cos(%s)' % arg, True)
            if pc:
                parts.append(pc)
            ps = _fmt_coeff(S_c, 'x*sin(%s)' % arg, first=(len(parts) == 0))
            if ps:
                parts.append(ps)
            yp_str = ''.join(parts) if parts else '0'
            steps.append(_step('Particular solution (resonance)', 'Try y_p = x*(A*cos(%s) + B*sin(%s))' % (arg, arg), None, 'y_p = ' + yp_str))
            def _yp_res(x, _C=C_c, _S=S_c, _w=w):
                cs, sn = math.cos(_w * x), math.sin(_w * x)
                v = x * (_C * cs + _S * sn)
                dv = (_C * cs + _S * sn) + x * (-_C * _w * sn + _S * _w * cs)
                return (v, dv)
            yp_fn = _yp_res

    if yp_str and yp_str != '0':
        if yp_str.startswith('-'):
            gen_str = 'y = ' + yh_str + ' - ' + yp_str[1:].lstrip()
        else:
            gen_str = 'y = ' + yh_str + ' + ' + yp_str
        steps.append(_step('General solution', 'Combine y = y_h + y_p', None, gen_str))
    else:
        gen_str = 'y = ' + yh_str

    ans_str = gen_str
    # Apply initial conditions y(x0)=y0, y'(x0)=yp0 if both given
    if 'y' in ivps and 'yp' in ivps:
        x0, y0, x0s, y0s = ivps['y']
        x1, yp0, x1s, yp0s = ivps['yp']
        v1, dv1 = _eval_basis(b1, x0)
        v2, dv2 = _eval_basis(b2, x0)
        vp0, _ = yp_fn(x0)
        _, dv1_p = _eval_basis(b1, x1)
        _, dv2_p = _eval_basis(b2, x1)
        _, dvp1 = yp_fn(x1)
        # Solve v1*C1 + v2*C2 = y0 - vp0, dv1_p*C1 + dv2_p*C2 = yp0 - dvp1
        det = v1 * dv2_p - v2 * dv1_p
        if abs(det) > 1e-10:
            rhs1 = y0 - vp0
            rhs2 = yp0 - dvp1
            C1 = (rhs1 * dv2_p - v2 * rhs2) / det
            C2 = (v1 * rhs2 - rhs1 * dv1_p) / det
            steps.append(_step(
                'Apply initial conditions',
                'Substitute y(%s) = %s and y\'(%s) = %s to find C1, C2' % (x0s, y0s, x1s, yp0s),
                gen_str,
                'C1 = %s, C2 = %s' % (_fmt_num(C1), _fmt_num(C2)),
            ))
            parts = []
            p1 = _fmt_coeff(C1, t1s, True)
            if p1:
                parts.append(p1)
            p2 = _fmt_coeff(C2, t2s, first=(len(parts) == 0))
            if p2:
                parts.append(p2)
            if yp_str and yp_str != '0':
                if not parts:
                    parts.append(yp_str)
                elif yp_str.startswith('-'):
                    parts.append(' - ' + yp_str[1:].lstrip())
                else:
                    parts.append(' + ' + yp_str)
            ans_str = 'y = ' + (''.join(parts) if parts else '0')
            steps.append(_step('Particular IVP solution', 'Substitute C1 and C2 into the general solution', None, ans_str))

    return {
        'has_steps': True,
        'ok': True,
        'title': 'Differential Equation (2nd-Order Linear)',
        'problem_2d': _spec2d(ode_eq),
        'answer_2d': _spec2d(ans_str),
        'answer_str': ans_str,
        'steps': steps,
        'methods': ['Characteristic Equation'],
        'method_idx': 0,
    }


def _solve_small_sys(M, k):
    M = [list(row) for row in M]
    for col in range(k):
        piv = col
        best = abs(M[col][col])
        for r in range(col + 1, k):
            if abs(M[r][col]) > best:
                best = abs(M[r][col])
                piv = r
        if best < 1e-12:
            return None
        M[col], M[piv] = M[piv], M[col]
        pv = M[col][col]
        for j in range(col, k + 1):
            M[col][j] /= pv
        for r in range(k):
            if r != col:
                f = M[r][col]
                for j in range(col, k + 1):
                    M[r][j] -= f * M[col][j]
    return [M[i][k] for i in range(k)]


# =========================================================================
# 5. 1ST-ORDER LINEAR ODE: y' + P(x)*y = Q(x)
# =========================================================================

def _split_1st_linear_symbolic(ode_eq):
    """Try extracting P(x), Q(x) cleanly for y' + P(x)*y = Q(x)."""
    s = _norm_ode_text(ode_eq)
    eqs = _split_top(s, '=')
    if len(eqs) != 2:
        return None
    lhs, rhs = eqs[0].strip(), eqs[1].strip()
    F = _make_ode_eval('(' + lhs + ')-(' + rhs + ')')
    if F is None:
        return None
    # Verify linearity in y' and y at several test points
    a_list, b_list, c_list = [], [], []
    test_xs = (0.37, 1.23, 2.17, -0.81)
    for xv in test_xs:
        f0 = F(xv, 0.0, 0.0, 0.0)
        fy = F(xv, 1.0, 0.0, 0.0)
        fy1 = F(xv, 0.0, 1.0, 0.0)
        fchk = F(xv, 2.3, -1.7, 0.0)
        if None in (f0, fy, fy1, fchk):
            return None
        ai = fy1 - f0
        bi = fy - f0
        pred = f0 + 2.3 * bi - 1.7 * ai
        if abs(fchk - pred) > 1e-5 * (1.0 + abs(pred)):
            return None
        if abs(ai) < 1e-10:
            return None
        a_list.append(ai)
        b_list.append(bi / ai)
        c_list.append(-f0 / ai)

    # Check if P(x) = b/a is constant, k/x, or k*x
    P_fn = lambda xv: (F(xv, 1.0, 0.0, 0.0) - F(xv, 0.0, 0.0, 0.0)) / (F(xv, 0.0, 1.0, 0.0) - F(xv, 0.0, 0.0, 0.0))
    Q_fn = lambda xv: -F(xv, 0.0, 0.0, 0.0) / (F(xv, 0.0, 1.0, 0.0) - F(xv, 0.0, 0.0, 0.0))

    # Identify P(x)
    p_info = None
    # Constant P(x) = p0
    if all(abs(v - b_list[0]) < 1e-6 * (1.0 + abs(b_list[0])) for v in b_list[1:]):
        p0 = b_list[0]
        if abs(p0) < 1e-10:
            p_info = ('zero', 0.0, '0', '1')
        else:
            p0s = _fmt_num(p0)
            mu_s = 'e^x' if p0s == '1' else ('e^(-x)' if p0s == '-1' else 'e^(%s*x)' % p0s)
            p_info = ('const', p0, p0s, mu_s)
    # P(x) = k / x
    if p_info is None:
        ks = [test_xs[i] * b_list[i] for i in range(len(test_xs))]
        if all(abs(v - ks[0]) < 1e-5 * (1.0 + abs(ks[0])) for v in ks[1:]):
            k = ks[0]
            ks_str = _fmt_num(k)
            p_str = ('1/x' if ks_str == '1' else ('-1/x' if ks_str == '-1' else ks_str + '/x'))
            mu_s = 'x' if ks_str == '1' else ('1/x' if ks_str == '-1' else 'x^' + ks_str)
            p_info = ('invx', k, p_str, mu_s)
    # P(x) = k * x
    if p_info is None:
        ks = [b_list[i] / test_xs[i] for i in range(len(test_xs))]
        if all(abs(v - ks[0]) < 1e-5 * (1.0 + abs(ks[0])) for v in ks[1:]):
            k = ks[0]
            p_str = _fmt_coeff(k, 'x', True)
            h = k / 2.0
            hs = _fmt_num(h)
            mu_s = 'e^(x^2)' if hs == '1' else ('e^(-x^2)' if hs == '-1' else 'e^(%s*x^2)' % hs)
            p_info = ('linx', k, p_str, mu_s)

    if p_info is None:
        return None
    return (p_info, P_fn, Q_fn, lhs, rhs)


def _solve_1st_linear(ode_eq, info, ivps, angle_mode='rad'):
    p_info, P_fn, Q_fn, lhs, rhs = info
    p_kind, p_param, P_str, mu_str = p_info
    steps = []

    # Direct integration y' = Q(x)
    if p_kind == 'zero':
        q_expr = rhs if lhs.replace(' ', '') == "y'" else None
        if q_expr is None:
            q_id = _identify_forcing(Q_fn)
            if q_id and q_id[0] == 'poly':
                q_expr = _poly_str_asc(q_id[1])
            elif q_id and q_id[0] == 'exp':
                q_expr = _fmt_coeff(q_id[1], 'e^(%s*x)' % _fmt_num(q_id[2]), True)
        if not q_expr:
            return None
        ant = _cas_integrate(q_expr, 'x', angle_mode)
        if not ant:
            return None
        steps.append(_step('Direct integration', 'Integrate both sides with respect to x', ode_eq, 'y = integrate(%s, x) + C' % q_expr))
        gen_str = 'y = %s + C' % ant
        steps.append(_step('General solution', 'Evaluate the antiderivative', None, gen_str))
        ans_str = gen_str
        if 'y' in ivps:
            x0, y0, x0s, y0s = ivps['y']
            ev_ant = _make_ode_eval(ant, angle_mode)
            if ev_ant is not None:
                a0 = ev_ant(x0)
                if a0 is not None:
                    C_val = y0 - a0
                    steps.append(_step('Apply initial condition', 'Substitute y(%s) = %s' % (x0s, y0s), gen_str, 'C = ' + _fmt_num(C_val)))
                    c_part = _fmt_coeff(C_val, '', first=False)
                    ans_str = 'y = ' + ant + c_part
                    steps.append(_step('Particular IVP solution', 'Substitute C into the general solution', None, ans_str))
        return {
            'has_steps': True, 'ok': True, 'title': 'Differential Equation (Direct Integration)',
            'problem_2d': _spec2d(ode_eq), 'answer_2d': _spec2d(ans_str), 'answer_str': ans_str,
            'steps': steps, 'methods': ['Direct Integration'], 'method_idx': 0,
        }

    # Identify Q(x)
    q_id = _identify_forcing(Q_fn)
    if q_id is None:
        # Try direct RHS if lhs is y' + P*y
        q_str = rhs if ("y'" in lhs and 'y' not in rhs) else None
    else:
        q_str = _forcing_to_str(q_id)
    if q_str is None:
        return None

    # Standard form
    std_eq = "y' + (%s)*y = %s" % (P_str, q_str)
    if not P_str.startswith('-'):
        std_eq = "y' + %s*y = %s" % (P_str, q_str)
    else:
        std_eq = "y' - %s*y = %s" % (P_str[1:], q_str)
    steps.append(_step('Standard linear form', 'Write in the form y\' + P(x)*y = Q(x)', ode_eq, std_eq))
    steps.append(_step('Integrating factor', 'Compute mu(x) = e^(integrate(P(x), x))', 'P(x) = ' + P_str, 'mu(x) = ' + mu_str))

    # Build product mu(x) * Q(x) and integrate
    prod_str = '(%s)*(%s)' % (mu_str, q_str)
    steps.append(_step('Multiply by integrating factor', 'Left side becomes d/dx[mu(x)*y]', None, 'd/dx[(%s)*y] = %s' % (mu_str, prod_str)))

    # Compute exact integral of mu(x)*Q(x)
    int_str = None
    if q_id is not None and q_id[0] == 'zero':
        int_str = '0'
    elif p_kind == 'const' and q_id is not None:
        p0 = p_param
        if q_id[0] == 'poly':
            # Integrate (p0_c + p1_c*x + p2_c*x^2) * e^(p0*x)
            # = e^(p0*x) * (c0 + c1*x + c2*x^2) where:
            # p0*c2 = p2_c -> c2 = p2_c/p0
            # p0*c1 + 2*c2 = p1_c -> c1 = (p1_c - 2*c2)/p0
            # p0*c0 + c1 = p0_c -> c0 = (p0_c - c1)/p0
            pc = list(q_id[1]) + [0.0, 0.0]
            c2 = pc[2] / p0
            c1 = (pc[1] - 2.0 * c2) / p0
            c0 = (pc[0] - c1) / p0
            # y(x) = (c0 + c1*x + c2*x^2) + C * e^(-p0*x)
            yp_part = _poly_str_asc([c0, c1, c2])
            int_str = '(%s)*(%s)' % (yp_part, mu_str)
            inv_mu = 'e^(-x)' if _fmt_num(p0) == '1' else ('e^x' if _fmt_num(p0) == '-1' else 'e^(%s*x)' % _fmt_num(-p0))
            steps.append(_step('Integrate both sides', 'Integrate mu(x)*Q(x) with respect to x', None, '(%s)*y = %s + C' % (mu_str, int_str)))
            gen_rhs = yp_part + ' + C*' + inv_mu if yp_part != '0' else 'C*' + inv_mu
            gen_str = 'y = ' + gen_rhs
            steps.append(_step('Solve for y', 'Divide both sides by mu(x) = ' + mu_str, None, gen_str))
            ans_str = gen_str
            if 'y' in ivps:
                x0, y0, x0s, y0s = ivps['y']
                yp0 = c0 + c1 * x0 + c2 * x0 * x0
                C_val = (y0 - yp0) * math.exp(p0 * x0)
                steps.append(_step('Apply initial condition', 'Substitute y(%s) = %s' % (x0s, y0s), gen_str, 'C = ' + _fmt_num(C_val)))
                c_term = _fmt_coeff(C_val, inv_mu, first=(yp_part == '0'))
                ans_str = 'y = ' + (yp_part if yp_part != '0' else '') + c_term
                steps.append(_step('Particular IVP solution', 'Substitute C into the general solution', None, ans_str))
            return {
                'has_steps': True, 'ok': True, 'title': 'Differential Equation (1st-Order Linear)',
                'problem_2d': _spec2d(ode_eq), 'answer_2d': _spec2d(ans_str), 'answer_str': ans_str,
                'steps': steps, 'methods': ['Integrating Factor'], 'method_idx': 0,
            }
        elif q_id[0] == 'exp':
            k, m = q_id[1], q_id[2]
            s_exp = p0 + m
            inv_mu = 'e^(-x)' if _fmt_num(p0) == '1' else ('e^x' if _fmt_num(p0) == '-1' else 'e^(%s*x)' % _fmt_num(-p0))
            if abs(s_exp) < 1e-9:
                # mu*Q = k -> integral = k*x -> y = (k*x + C)*e^(-p0*x)
                int_str = _fmt_coeff(k, 'x', True)
                yp_part = _fmt_coeff(k, 'x*' + inv_mu, True)
                yp_fn_val = lambda x: k * x * math.exp(-p0 * x)
            else:
                A = k / s_exp
                ms = _fmt_num(m)
                ep_m = 'e^x' if ms == '1' else ('e^(-x)' if ms == '-1' else 'e^(%s*x)' % ms)
                ss = _fmt_num(s_exp)
                ep_s = 'e^x' if ss == '1' else ('e^(-x)' if ss == '-1' else 'e^(%s*x)' % ss)
                int_str = _fmt_coeff(A, ep_s, True)
                yp_part = _fmt_coeff(A, ep_m, True)
                yp_fn_val = lambda x: A * math.exp(m * x)
            steps.append(_step('Integrate both sides', 'Integrate mu(x)*Q(x) with respect to x', None, '(%s)*y = %s + C' % (mu_str, int_str)))
            gen_str = 'y = %s + C*%s' % (yp_part, inv_mu)
            steps.append(_step('Solve for y', 'Divide both sides by mu(x) = ' + mu_str, None, gen_str))
            ans_str = gen_str
            if 'y' in ivps:
                x0, y0, x0s, y0s = ivps['y']
                C_val = (y0 - yp_fn_val(x0)) * math.exp(p0 * x0)
                steps.append(_step('Apply initial condition', 'Substitute y(%s) = %s' % (x0s, y0s), gen_str, 'C = ' + _fmt_num(C_val)))
                c_term = _fmt_coeff(C_val, inv_mu, first=False)
                ans_str = 'y = ' + yp_part + c_term
                steps.append(_step('Particular IVP solution', 'Substitute C into the general solution', None, ans_str))
            return {
                'has_steps': True, 'ok': True, 'title': 'Differential Equation (1st-Order Linear)',
                'problem_2d': _spec2d(ode_eq), 'answer_2d': _spec2d(ans_str), 'answer_str': ans_str,
                'steps': steps, 'methods': ['Integrating Factor'], 'method_idx': 0,
            }

    # General CAS fallback for integrate(mu*Q, x)
    if int_str is None:
        int_str = _cas_integrate(prod_str, 'x', angle_mode)
    if int_str is None:
        return None
    steps.append(_step('Integrate both sides', 'Integrate mu(x)*Q(x) with respect to x', None, '(%s)*y = %s + C' % (mu_str, int_str)))
    gen_rhs = _simp_str('(%s + C)/(%s)' % (int_str, mu_str), angle_mode)
    gen_str = 'y = ' + gen_rhs
    steps.append(_step('Solve for y', 'Divide both sides by mu(x) = ' + mu_str, None, gen_str))
    ans_str = gen_str
    if 'y' in ivps:
        x0, y0, x0s, y0s = ivps['y']
        ev_mu = _make_ode_eval(mu_str, angle_mode)
        ev_int = _make_ode_eval(int_str, angle_mode)
        if ev_mu and ev_int:
            m0, i0 = ev_mu(x0), ev_int(x0)
            if m0 is not None and i0 is not None:
                C_val = m0 * y0 - i0
                cs = _fmt_num(C_val)
                steps.append(_step('Apply initial condition', 'Substitute y(%s) = %s' % (x0s, y0s), gen_str, 'C = ' + cs))
                ans_rhs = _simp_str('(%s + (%s))/(%s)' % (int_str, cs, mu_str), angle_mode)
                ans_str = 'y = ' + ans_rhs
                steps.append(_step('Particular IVP solution', 'Substitute C into the general solution', None, ans_str))
    return {
        'has_steps': True, 'ok': True, 'title': 'Differential Equation (1st-Order Linear)',
        'problem_2d': _spec2d(ode_eq), 'answer_2d': _spec2d(ans_str), 'answer_str': ans_str,
        'steps': steps, 'methods': ['Integrating Factor'], 'method_idx': 0,
    }


def _poly_str_asc(coeffs):
    parts = []
    for p in range(len(coeffs) - 1, -1, -1):
        c = coeffs[p]
        tm = '' if p == 0 else ('x' if p == 1 else 'x^%d' % p)
        piece = _fmt_coeff(c, tm, first=(len(parts) == 0))
        if piece:
            parts.append(piece)
    return ''.join(parts) if parts else '0'


def _forcing_to_str(fid):
    if fid[0] == 'zero':
        return '0'
    if fid[0] == 'poly':
        return _poly_str_asc(fid[1])
    if fid[0] == 'exp':
        k, m = fid[1], fid[2]
        ms = _fmt_num(m)
        ep = 'e^x' if ms == '1' else ('e^(-x)' if ms == '-1' else 'e^(%s*x)' % ms)
        return _fmt_coeff(k, ep, True)
    if fid[0] == 'trig':
        A, B, w = fid[1], fid[2], fid[3]
        ws = _fmt_num(w)
        arg = 'x' if ws == '1' else (ws + '*x')
        parts = []
        pc = _fmt_coeff(A, 'cos(%s)' % arg, True)
        if pc:
            parts.append(pc)
        ps = _fmt_coeff(B, 'sin(%s)' % arg, first=(len(parts) == 0))
        if ps:
            parts.append(ps)
        return ''.join(parts) if parts else '0'
    return None


# =========================================================================
# 6. 1ST-ORDER SEPARABLE ODE: y' = g(x) * h(y)
# =========================================================================

def _identify_1var(fn, var='x'):
    """Identify simple 1-variable function: constant, polynomial, k*var^p, k*e^(m*var), trig."""
    xs = (0.5, 1.0, 1.5, 2.0, -0.5)
    ys = [fn(x) for x in xs]
    if any(y is None for y in ys):
        return None
    # Constant
    if all(abs(y - ys[0]) < 1e-6 * (1.0 + abs(ys[0])) for y in ys[1:]):
        return ('const', ys[0], _fmt_num(ys[0]))
    # Monomial k * var^p for p in (-2, -1, 1, 2, 3)
    for p in (1, 2, -1, -2, 3):
        ks = [ys[i] / (xs[i] ** p) for i in range(len(xs))]
        if all(abs(k - ks[0]) < 1e-6 * (1.0 + abs(ks[0])) for k in ks[1:]):
            k = ks[0]
            if p == 1:
                s = _fmt_coeff(k, var, True)
            elif p > 1:
                s = _fmt_coeff(k, '%s^%d' % (var, p), True)
            elif p == -1:
                s = '%s/%s' % (_fmt_num(k), var)
            else:
                s = '%s/%s^%d' % (_fmt_num(k), var, -p)
            return ('pow', k, p, s)
    # Quadratic polynomial p0 + p1*v + p2*v^2
    y0, y1, ym1 = fn(0.0), fn(1.0), fn(-1.0)
    if None not in (y0, y1, ym1):
        p0 = y0
        p2 = 0.5 * (y1 + ym1) - y0
        p1 = 0.5 * (y1 - ym1)
        if all(abs((p0 + p1 * x + p2 * x * x) - y) < 1e-6 * (1.0 + abs(y)) for x, y in zip(xs, ys)):
            parts = []
            for pw, cf in ((2, p2), (1, p1), (0, p0)):
                tm = '' if pw == 0 else (var if pw == 1 else '%s^%d' % (var, pw))
                pc = _fmt_coeff(cf, tm, first=(len(parts) == 0))
                if pc:
                    parts.append(pc)
            return ('poly', (p0, p1, p2), ''.join(parts) if parts else '0')
    # Exponential k * e^(m*v)
    if y0 is not None and y1 is not None and abs(y0) > 1e-9 and y0 * y1 > 0:
        m = math.log(y1 / y0)
        k = y0
        if all(abs(k * math.exp(m * x) - y) < 1e-5 * (1.0 + abs(y)) for x, y in zip(xs, ys)):
            ms = _fmt_num(m)
            ep = ('e^' + var) if ms == '1' else (('e^(-%s)' % var) if ms == '-1' else 'e^(%s*%s)' % (ms, var))
            return ('exp', k, m, _fmt_coeff(k, ep, True))
    # sin / cos
    for nm, f_tr in (('sin', math.sin), ('cos', math.cos)):
        k = fn(1.0) / f_tr(1.0) if abs(f_tr(1.0)) > 1e-5 else None
        if k is not None and all(abs(k * f_tr(x) - y) < 1e-5 * (1.0 + abs(y)) for x, y in zip(xs, ys)):
            return (nm, k, _fmt_coeff(k, '%s(%s)' % (nm, var), True))
    return None


def _solve_separable(ode_eq, ivps, angle_mode='rad'):
    """Detect and solve separable ODEs dy/dx = g(x)*h(y) with textbook steps."""
    # Test separability via slope_at: f(x,y)*f(x0,y0) == f(x,y0)*f(x0,y)
    x0_t, y0_t = 1.3, 1.7
    f00 = slope_at(ode_eq, x0_t, y0_t, angle_mode)
    if f00 is None or abs(f00) < 1e-11:
        x0_t, y0_t = 2.1, 0.9
        f00 = slope_at(ode_eq, x0_t, y0_t, angle_mode)
    if f00 is None or abs(f00) < 1e-11:
        return None
    for tx, ty in ((0.7, 2.3), (-0.6, 1.1), (2.4, -0.8), (1.9, 2.5)):
        fxy = slope_at(ode_eq, tx, ty, angle_mode)
        fx0 = slope_at(ode_eq, tx, y0_t, angle_mode)
        f0y = slope_at(ode_eq, x0_t, ty, angle_mode)
        if None in (fxy, fx0, f0y):
            return None
        if abs(fxy * f00 - fx0 * f0y) > 1e-5 * (1.0 + abs(fxy * f00)):
            return None

    # Normalized split: h(y) = f(x0, y) / f(x0, y0) normalized so h(1) = 1 (or coeff moved into g(x))
    h_raw = lambda yv: slope_at(ode_eq, x0_t, yv, angle_mode)
    h1 = h_raw(1.0)
    if h1 is None or abs(h1) < 1e-10:
        h1 = h_raw(2.0)
    if h1 is None or abs(h1) < 1e-10:
        return None
    h_fn = lambda yv: h_raw(yv) / h1 if h_raw(yv) is not None else None
    g_fn = lambda xv: slope_at(ode_eq, xv, y0_t, angle_mode) * (h1 / f00) if slope_at(ode_eq, xv, y0_t, angle_mode) is not None else None

    h_id = _identify_1var(h_fn, 'y')
    g_id = _identify_1var(g_fn, 'x')
    if h_id is None or g_id is None:
        return None

    # Move any leading constant from h(y) into g(x)
    h_kind = h_id[0]
    g_str = g_id[-1]
    if h_kind == 'const':
        # Direct integration handled elsewhere, or integrate directly
        return None

    # Build 1/h(y) and its antiderivative H(y)
    inv_h_str = None
    H_y_str = None
    solve_y = None  # ('exp', ...) | ('sq', ...) | ('inv', ...) | ('tan', ...)

    if h_kind == 'pow':
        k_h, p_h = h_id[1], h_id[2]
        # Rescale g_fn by k_h
        if abs(k_h - 1.0) > 1e-9:
            g_id2 = _identify_1var(lambda xv: g_fn(xv) * k_h if g_fn(xv) is not None else None, 'x')
            if g_id2 is None:
                return None
            g_id = g_id2
            g_str = g_id[-1]
        if p_h == 1:
            inv_h_str = '1/y'
            H_y_str = 'ln(abs(y))'
            solve_y = 'exp'
        elif p_h == -1:
            inv_h_str = 'y'
            H_y_str = 'y^2/2'
            solve_y = 'sq'
        elif p_h == 2:
            inv_h_str = '1/y^2'
            H_y_str = '-1/y'
            solve_y = 'inv'
        elif p_h == -2:
            inv_h_str = 'y^2'
            H_y_str = 'y^3/3'
            solve_y = 'cube'
        else:
            return None
    elif h_kind == 'poly':
        p0, p1, p2 = h_id[1]
        # Handle 1 + y^2 -> arctan(y)
        if abs(p1) < 1e-9 and abs(p0 - p2) < 1e-9 and abs(p0) > 1e-9:
            if abs(p0 - 1.0) > 1e-9:
                g_id2 = _identify_1var(lambda xv: g_fn(xv) * p0 if g_fn(xv) is not None else None, 'x')
                if g_id2 is None:
                    return None
                g_id = g_id2
                g_str = g_id[-1]
            inv_h_str = '1/(1 + y^2)'
            H_y_str = 'arctan(y)'
            solve_y = 'tan'
        else:
            return None
    else:
        return None

    # Integrate g(x)
    G_x_str = _cas_integrate(g_str, 'x', angle_mode)
    if not G_x_str:
        return None
    steps = []
    steps.append(_step(
        'Separate variables',
        'Move all y terms with dy and all x terms with dx',
        ode_eq,
        '(%s)*dy = (%s)*dx' % (inv_h_str, g_str),
    ))
    steps.append(_step(
        'Integrate both sides',
        'Take the antiderivative of each side',
        None,
        'integrate(%s, y) = integrate(%s, x) + C' % (inv_h_str, g_str),
    ))
    steps.append(_step(
        'Evaluate integrals',
        'Compute both antiderivatives',
        None,
        '%s = %s + C' % (H_y_str, G_x_str),
    ))

    ev_G = _make_ode_eval(G_x_str, angle_mode)
    if solve_y == 'exp':
        gen_str = 'y = C*e^(%s)' % G_x_str
        steps.append(_step('Solve for y', 'Exponentiate both sides (absorb +-e^C into C)', None, gen_str))
        ans_str = gen_str
        if 'y' in ivps and ev_G:
            x0, y0, x0s, y0s = ivps['y']
            gx0 = ev_G(x0)
            if gx0 is not None:
                C_val = y0 * math.exp(-gx0)
                cs = _fmt_num(C_val)
                steps.append(_step('Apply initial condition', 'Substitute y(%s) = %s' % (x0s, y0s), gen_str, 'C = ' + cs))
                ans_str = 'y = ' + _fmt_coeff(C_val, 'e^(%s)' % G_x_str, True)
                steps.append(_step('Particular IVP solution', 'Substitute C into the general solution', None, ans_str))
    elif solve_y == 'sq':
        rhs2 = _simp_str('2*(%s)' % G_x_str, angle_mode)
        gen_str = 'y^2 = %s + C' % rhs2
        steps.append(_step('Multiply by 2', 'Isolate y^2 (absorb 2C into C)', None, gen_str))
        ans_str = gen_str
        if 'y' in ivps and ev_G:
            x0, y0, x0s, y0s = ivps['y']
            gx0 = ev_G(x0)
            if gx0 is not None:
                C_val = y0 * y0 - 2.0 * gx0
                cs = _fmt_num(C_val)
                steps.append(_step('Apply initial condition', 'Substitute y(%s) = %s' % (x0s, y0s), gen_str, 'C = ' + cs))
                sgn = '-' if y0 < 0 else ''
                c_part = _fmt_coeff(C_val, '', False)
                ans_str = 'y = %ssqrt(%s%s)' % (sgn, rhs2, c_part)
                steps.append(_step('Particular IVP solution', 'Take the branch matching y(%s) = %s' % (x0s, y0s), None, ans_str))
    elif solve_y == 'inv':
        gen_str = 'y = -1/(%s + C)' % G_x_str
        steps.append(_step('Solve for y', 'Take the negative reciprocal of both sides', None, gen_str))
        ans_str = gen_str
        if 'y' in ivps and ev_G:
            x0, y0, x0s, y0s = ivps['y']
            gx0 = ev_G(x0)
            if gx0 is not None and abs(y0) > 1e-10:
                C_val = -1.0 / y0 - gx0
                cs = _fmt_num(C_val)
                steps.append(_step('Apply initial condition', 'Substitute y(%s) = %s' % (x0s, y0s), gen_str, 'C = ' + cs))
                c_part = _fmt_coeff(C_val, '', False)
                ans_str = 'y = -1/(%s%s)' % (G_x_str, c_part)
                steps.append(_step('Particular IVP solution', 'Substitute C into the general solution', None, ans_str))
    elif solve_y == 'cube':
        rhs3 = _simp_str('3*(%s)' % G_x_str, angle_mode)
        gen_str = 'y = (%s + C)^(1/3)' % rhs3
        steps.append(_step('Solve for y', 'Multiply by 3 and take the cube root', None, gen_str))
        ans_str = gen_str
        if 'y' in ivps and ev_G:
            x0, y0, x0s, y0s = ivps['y']
            gx0 = ev_G(x0)
            if gx0 is not None:
                C_val = y0 ** 3 - 3.0 * gx0
                steps.append(_step('Apply initial condition', 'Substitute y(%s) = %s' % (x0s, y0s), gen_str, 'C = ' + _fmt_num(C_val)))
                ans_str = 'y = (%s%s)^(1/3)' % (rhs3, _fmt_coeff(C_val, '', False))
                steps.append(_step('Particular IVP solution', 'Substitute C into the general solution', None, ans_str))
    elif solve_y == 'tan':
        gen_str = 'y = tan(%s + C)' % G_x_str
        steps.append(_step('Solve for y', 'Take tangent of both sides', None, gen_str))
        ans_str = gen_str
        if 'y' in ivps and ev_G:
            x0, y0, x0s, y0s = ivps['y']
            gx0 = ev_G(x0)
            if gx0 is not None:
                C_val = math.atan(y0) - gx0
                steps.append(_step('Apply initial condition', 'Substitute y(%s) = %s' % (x0s, y0s), gen_str, 'C = ' + _fmt_num(C_val)))
                ans_str = 'y = tan(%s%s)' % (G_x_str, _fmt_coeff(C_val, '', False))
                steps.append(_step('Particular IVP solution', 'Substitute C into the general solution', None, ans_str))
    else:
        ans_str = '%s = %s + C' % (H_y_str, G_x_str)

    return {
        'has_steps': True,
        'ok': True,
        'title': 'Differential Equation (Separable)',
        'problem_2d': _spec2d(ode_eq),
        'answer_2d': _spec2d(ans_str),
        'answer_str': ans_str,
        'steps': steps,
        'methods': ['Separation of Variables'],
        'method_idx': 0,
    }


# =========================================================================
# 7. PUBLIC ENTRY POINTS & PACK REGISTRATION
# =========================================================================

def ode_steps(text, env=None, angle_mode='rad'):
    """Solve an ODE (with optional IVP) and return textbook step-by-step dict."""
    ode_eq, ivps = _parse_ode_request(text)
    if not ode_eq:
        return {'has_steps': False, 'ok': False, 'error': 'Invalid ODE', 'steps': []}
    eqs = _split_top(ode_eq, '=')
    if len(eqs) != 2:
        return {'has_steps': False, 'ok': False, 'error': 'ODE must contain =', 'steps': []}
    lhs, rhs = eqs[0], eqs[1]
    F = _make_ode_eval('(' + lhs + ')-(' + rhs + ')', angle_mode)
    if F is None:
        return {'has_steps': False, 'ok': False, 'error': 'Could not parse ODE', 'steps': []}

    # 1) 2nd-order constant-coefficient ODE
    if "y''" in ode_eq:
        c2 = _detect_2nd_order_const(F)
        if c2 is not None:
            res = _solve_2nd_const(ode_eq, c2[0], c2[1], c2[2], c2[3], ivps, angle_mode)
            if res is not None:
                return res
        return {'has_steps': False, 'ok': False, 'error': 'Unsupported 2nd-order ODE', 'steps': []}

    # 2) 1st-order ODE: try separable first when pure product (e.g. y'=x*y, y'=-x/y),
    #    or 1st-order linear with integrating factor when inhomogeneous y' + P(x)y = Q(x).
    if "y'" in ode_eq:
        lin_info = _split_1st_linear_symbolic(ode_eq)
        if lin_info is not None:
            p_info, P_fn, Q_fn, _, _ = lin_info
            # Check if Q(x) is non-zero -> prefer 1st-order linear integrating factor!
            q_id = _identify_forcing(Q_fn)
            is_homog = (q_id is not None and q_id[0] == 'zero')
            if p_info[0] == 'zero':
                res = _solve_1st_linear(ode_eq, lin_info, ivps, angle_mode)
                if res is not None:
                    return res
            elif not is_homog:
                res = _solve_1st_linear(ode_eq, lin_info, ivps, angle_mode)
                if res is not None:
                    return res
            else:
                # Homogeneous linear like y' = 2*x*y or y' = 3*y: separable is super clean!
                res = _solve_separable(ode_eq, ivps, angle_mode)
                if res is not None:
                    return res
                res = _solve_1st_linear(ode_eq, lin_info, ivps, angle_mode)
                if res is not None:
                    return res
        res = _solve_separable(ode_eq, ivps, angle_mode)
        if res is not None:
            return res

    return {'has_steps': False, 'ok': False, 'error': 'No ODE method matched', 'steps': []}


def solve_ode(text, env=None, angle_mode='rad'):
    """Alias for ode_steps returning the solution & step breakdown."""
    return ode_steps(text, env=env, angle_mode=angle_mode)


def _register_cmds():
    _, fecas = _get_cas()
    if fecas is not None and hasattr(fecas, 'register_pack_cmd'):
        def _cmd_dsolve(args, env=None, angle_mode='rad'):
            txt = ', '.join(str(a) for a in args) if isinstance(args, (list, tuple)) else str(args)
            res = ode_steps(txt, env=env, angle_mode=angle_mode)
            if not res.get('ok'):
                return {'ok': False, 'error': res.get('error', 'Could not solve ODE')}
            return {
                'ok': True, 'exact': res['answer_str'], 'approx': None,
                'spec2d': res['answer_2d'], 'steps_res': res,
            }
        for nm in ('dsolve', 'desolve'):
            try:
                fecas.register_pack_cmd(nm, _cmd_dsolve)
            except Exception:
                pass


_register_cmds()
