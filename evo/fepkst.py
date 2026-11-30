# fepkst.py - FlowEvo Statistics, Probability & analyze(f) Pack
# CircuitPython / TI-Python compatible (stdlib: math, sys only)

import math
import sys

_PI = math.pi
_E = math.e
_SQRT2PI = math.sqrt(2.0 * _PI)
_INF = float('inf')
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


def _fmt_num(v, sig=6):
    if v is None:
        return 'none'
    if isinstance(v, (int,)):
        return str(v)
    if math.isnan(v) or math.isinf(v):
        return 'oo' if v > 0 else '-oo' if v < 0 else 'undef'
    if abs(v) < 1e-12:
        return '0'
    iv = round(v)
    if abs(v - iv) < 1e-9 and abs(iv) < 1000000000:
        return str(int(iv))
    s = ('%.' + str(sig) + 'g') % v
    if 'e' not in s and 'E' not in s and '.' in s:
        s = s.rstrip('0').rstrip('.')
    if s == '-0':
        s = '0'
    return s


def _snap_exact(v):
    if v is None or math.isnan(v) or math.isinf(v):
        return None
    if abs(v) < 1e-9:
        return '0'
    iv = round(v)
    if abs(v - iv) < 1e-7 and abs(iv) <= 1000000:
        return str(int(iv))
    # Check simple fractions p/q with q <= 24
    for q in range(2, 25):
        p = round(v * q)
        if abs(v - p / q) < 1e-7:
            g = _gcd(abs(int(p)), q)
            pn = int(p) // g
            qn = q // g
            if qn == 1:
                return str(pn)
            return '%d/%d' % (pn, qn)
    # Check k*pi/12
    kpi = v * 12.0 / _PI
    k = round(kpi)
    if abs(kpi - k) < 1e-5 and k != 0 and abs(k) <= 48:
        g = _gcd(abs(int(k)), 12)
        kn = int(k) // g
        qd = 12 // g
        sgn = '-' if kn < 0 else ''
        ak = abs(kn)
        num = 'pi' if ak == 1 else '%d*pi' % ak
        if qd == 1:
            return sgn + num
        return sgn + num + '/' + str(qd)
    # Check +-sqrt(m)/q for small m
    sgn = '-' if v < 0 else ''
    av = abs(v)
    sq = av * av
    m = round(sq)
    if m > 1 and m <= 60 and abs(sq - m) < 1e-6:
        r = int(round(math.sqrt(m)))
        if r * r != m:
            return sgn + 'sqrt(%d)' % m
    return _fmt_num(v, 5)


def _gcd(a, b):
    a = abs(int(a))
    b = abs(int(b))
    while b:
        a, b = b, a % b
    return a if a else 1


# =========================================================================
# 1. FIVE-NUMBER SUMMARY & 1-VAR STATISTICS
# =========================================================================

def _median_slice(s, lo, hi):
    m = hi - lo
    if m <= 0:
        return None
    mid = lo + m // 2
    if m & 1:
        return s[mid]
    return 0.5 * (s[mid - 1] + s[mid])


def five_num_summary(xs):
    """Compute 1-variable statistics and TI-84/FlowCE five-number summary."""
    vals = []
    for v in xs:
        try:
            fv = float(v)
            if not (math.isnan(fv) or math.isinf(fv)):
                vals.append(fv)
        except Exception:
            pass
    n = len(vals)
    if n == 0:
        return {
            'ok': False, 'error': 'No numeric data', 'n': 0,
            'min': None, 'Q1': None, 'med': None, 'Q3': None, 'max': None,
            'mean': None, 'sx': None, 'sigma_x': None, 'sum': 0.0, 'iqr': None,
        }
    s = sorted(vals)
    total = 0.0
    for x in s:
        total += x
    mean = total / n
    ss = 0.0
    for x in s:
        d = x - mean
        ss += d * d
    var_p = ss / n
    sigma_x = math.sqrt(var_p)
    if n > 1:
        var_s = ss / (n - 1)
        sx = math.sqrt(var_s)
    else:
        var_s = None
        sx = None
    med = _median_slice(s, 0, n)
    if n == 1:
        q1 = s[0]
        q3 = s[0]
    else:
        q1 = _median_slice(s, 0, n // 2)
        q3 = _median_slice(s, (n + 1) // 2, n)
    return {
        'ok': True,
        'n': n,
        'sum': total,
        'mean': mean,
        'sx': sx,
        'sigma_x': sigma_x,
        'var_s': var_s,
        'var_p': var_p,
        'min': s[0],
        'Q1': q1,
        'med': med,
        'Q3': q3,
        'max': s[-1],
        'iqr': q3 - q1,
    }


# =========================================================================
# 2. REGRESSION MODELS
# =========================================================================

def _solve_linear_sys(A, b):
    """Gaussian elimination with partial pivoting for small k x k systems."""
    k = len(b)
    M = [list(A[i]) + [b[i]] for i in range(k)]
    for col in range(k):
        piv = col
        best = abs(M[col][col])
        for r in range(col + 1, k):
            av = abs(M[r][col])
            if av > best:
                best = av
                piv = r
        if best < 1e-14:
            return None
        if piv != col:
            M[col], M[piv] = M[piv], M[col]
        pv = M[col][col]
        for j in range(col, k + 1):
            M[col][j] /= pv
        for r in range(k):
            if r != col:
                f = M[r][col]
                if f != 0.0:
                    for j in range(col, k + 1):
                        M[r][j] -= f * M[col][j]
    return [M[i][k] for i in range(k)]


def _poly_fit(xs, ys, deg):
    k = deg + 1
    sums = [0.0] * (2 * deg + 1)
    for x in xs:
        p = 1.0
        for j in range(2 * deg + 1):
            sums[j] += p
            p *= x
    A = [[sums[i + j] for j in range(k)] for i in range(k)]
    b = [0.0] * k
    for x, y in zip(xs, ys):
        p = 1.0
        for i in range(k):
            b[i] += y * p
            p *= x
    # returns [c0, c1, ..., c_deg] ascending
    return _solve_linear_sys(A, b)


def _pearson_r(xs, ys):
    n = len(xs)
    if n < 2:
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = 0.0
    syy = 0.0
    sxy = 0.0
    for x, y in zip(xs, ys):
        dx = x - mx
        dy = y - my
        sxx += dx * dx
        syy += dy * dy
        sxy += dx * dy
    if sxx <= 1e-24 or syy <= 1e-24:
        return 1.0 if sxx > 1e-24 else None
    r = sxy / math.sqrt(sxx * syy)
    if r > 1.0:
        r = 1.0
    elif r < -1.0:
        r = -1.0
    return r


def _r2_score(ys, preds):
    n = len(ys)
    if n == 0:
        return 0.0
    my = sum(ys) / n
    ss_res = 0.0
    ss_tot = 0.0
    for y, yh in zip(ys, preds):
        ss_res += (y - yh) * (y - yh)
        ss_tot += (y - my) * (y - my)
    if ss_tot < 1e-24:
        return 1.0 if ss_res < 1e-18 else 0.0
    return 1.0 - ss_res / ss_tot


def _poly_rhs_str(coeffs_desc):
    """Format descending polynomial coefficients into clean textbook string."""
    deg = len(coeffs_desc) - 1
    parts = []
    for idx, c in enumerate(coeffs_desc):
        p = deg - idx
        if abs(c) < 1e-8:
            continue
        neg = c < 0
        ac = abs(c)
        cs = _fmt_num(ac, 5)
        if cs == '0':
            continue
        if p == 0:
            term = cs
        elif p == 1:
            term = 'x' if cs == '1' else cs + '*x'
        else:
            term = ('x^%d' % p) if cs == '1' else ('%s*x^%d' % (cs, p))
        if not parts:
            parts.append(('-' + term) if neg else term)
        else:
            parts.append((' - ' + term) if neg else (' + ' + term))
    return ''.join(parts) if parts else '0'


def fit_regression(xs, ys, kind='lin'):
    """Fit regression model: lin, quad, cubic, exp, pow, ln."""
    k = str(kind).strip().lower()
    aliases = {
        'linear': 'lin', 'lin': 'lin',
        'quadratic': 'quad', 'quad': 'quad',
        'cubic': 'cubic', 'cub': 'cubic',
        'exponential': 'exp', 'exp': 'exp',
        'power': 'pow', 'pow': 'pow',
        'logarithmic': 'ln', 'log': 'ln', 'ln': 'ln',
    }
    k = aliases.get(k, k)
    n = min(len(xs), len(ys))
    X = [float(xs[i]) for i in range(n)]
    Y = [float(ys[i]) for i in range(n)]

    min_pts = {'lin': 2, 'quad': 3, 'cubic': 4, 'exp': 2, 'pow': 2, 'ln': 2}.get(k, 2)
    if n < min_pts:
        return {'ok': False, 'error': 'Need at least %d points' % min_pts}

    r_val = None
    if k == 'lin':
        sol = _poly_fit(X, Y, 1)
        if sol is None:
            return {'ok': False, 'error': 'Degenerate x values'}
        b, a = sol[0], sol[1]
        fn = lambda x, _a=a, _b=b: _a * x + _b
        rhs = _poly_rhs_str([a, b])
        eq = 'y = ' + rhs
        r_val = _pearson_r(X, Y)
        params = {'a': a, 'b': b}
        name, form = 'Linear', 'a*x + b'
    elif k == 'quad':
        sol = _poly_fit(X, Y, 2)
        if sol is None:
            return {'ok': False, 'error': 'Singular system for quadratic fit'}
        c, b, a = sol[0], sol[1], sol[2]
        fn = lambda x, _a=a, _b=b, _c=c: (_a * x + _b) * x + _c
        rhs = _poly_rhs_str([a, b, c])
        eq = 'y = ' + rhs
        params = {'a': a, 'b': b, 'c': c}
        name, form = 'Quadratic', 'a*x^2 + b*x + c'
    elif k == 'cubic':
        sol = _poly_fit(X, Y, 3)
        if sol is None:
            return {'ok': False, 'error': 'Singular system for cubic fit'}
        d, c, b, a = sol[0], sol[1], sol[2], sol[3]
        fn = lambda x, _a=a, _b=b, _c=c, _d=d: ((_a * x + _b) * x + _c) * x + _d
        rhs = _poly_rhs_str([a, b, c, d])
        eq = 'y = ' + rhs
        params = {'a': a, 'b': b, 'c': c, 'd': d}
        name, form = 'Cubic', 'a*x^3 + b*x^2 + c*x + d'
    elif k == 'exp':
        for y in Y:
            if y <= 0.0:
                return {'ok': False, 'error': 'Exponential fit requires y > 0'}
        LY = [math.log(y) for y in Y]
        sol = _poly_fit(X, LY, 1)
        if sol is None:
            return {'ok': False, 'error': 'Degenerate x values'}
        a = math.exp(sol[0])
        b = math.exp(sol[1])
        fn = lambda x, _a=a, _b=b: _a * (_b ** x)
        rhs = '%s*%s^x' % (_fmt_num(a, 5), _fmt_num(b, 5))
        eq = 'y = ' + rhs
        r_val = _pearson_r(X, LY)
        params = {'a': a, 'b': b}
        name, form = 'Exponential', 'a*b^x'
    elif k == 'pow':
        for x, y in zip(X, Y):
            if x <= 0.0 or y <= 0.0:
                return {'ok': False, 'error': 'Power fit requires x > 0 and y > 0'}
        LX = [math.log(x) for x in X]
        LY = [math.log(y) for y in Y]
        sol = _poly_fit(LX, LY, 1)
        if sol is None:
            return {'ok': False, 'error': 'Degenerate x values'}
        a = math.exp(sol[0])
        b = sol[1]
        fn = lambda x, _a=a, _b=b: _a * (x ** _b) if x > 0 else float('nan')
        rhs = '%s*x^%s' % (_fmt_num(a, 5), _fmt_num(b, 5))
        eq = 'y = ' + rhs
        r_val = _pearson_r(LX, LY)
        params = {'a': a, 'b': b}
        name, form = 'Power', 'a*x^b'
    elif k == 'ln':
        for x in X:
            if x <= 0.0:
                return {'ok': False, 'error': 'Logarithmic fit requires x > 0'}
        LX = [math.log(x) for x in X]
        sol = _poly_fit(LX, Y, 1)
        if sol is None:
            return {'ok': False, 'error': 'Degenerate x values'}
        a, b = sol[0], sol[1]
        fn = lambda x, _a=a, _b=b: _a + _b * math.log(x) if x > 0 else float('nan')
        sign = ' - ' if b < 0 else ' + '
        bs = _fmt_num(abs(b), 5)
        term = 'ln(x)' if bs == '1' else bs + '*ln(x)'
        if abs(a) < 1e-11:
            rhs = ('-' + term) if b < 0 else term
        else:
            rhs = _fmt_num(a, 5) + sign + term
        eq = 'y = ' + rhs
        r_val = _pearson_r(LX, Y)
        params = {'a': a, 'b': b}
        name, form = 'Logarithmic', 'a + b*ln(x)'
    else:
        return {'ok': False, 'error': 'Unknown regression kind: ' + str(kind)}

    preds = [fn(x) for x in X]
    r2 = _r2_score(Y, preds)
    return {
        'ok': True,
        'kind': k,
        'name': name,
        'form': form,
        'eq': eq,
        'expr_str': rhs,
        'spec2d': _spec2d(eq),
        'r2': r2,
        'r': r_val,
        'fn': fn,
        'params': params,
        'n': n,
    }


# =========================================================================
# 3. PROBABILITY DISTRIBUTIONS & TESTS (ported from FlowCE src/prob_math.h)
# =========================================================================

_LANCZOS = (
    76.18009172947146,
    -86.50532032941677,
    24.01409824083091,
    -1.231739572450155,
    0.1208650973866179e-2,
    -0.5395239384953e-5,
)


def _lgam(x):
    y = x
    t = x + 5.5
    s = 1.000000000190015
    t -= (x + 0.5) * math.log(t)
    for c in _LANCZOS:
        y += 1.0
        s += c / y
    return -t + math.log(2.5066282746310005 * s / x)


def _tiny(d):
    return 1e-30 if abs(d) < 1e-30 else d


def _stirlerr(n):
    if n > 15.0:
        n2 = n * n
        return (0.08333333333333333 - (0.002777777777777778 - 0.0007936507936507937 / n2) / n2) / n
    return _lgam(n + 1.0) - (n + 0.5) * math.log(n) + n - 0.9189385332046727


def _bd0(x, m):
    if abs(x - m) < 0.1 * (x + m):
        v = (x - m) / (x + m)
        s = (x - m) * v
        ej = 2.0 * x * v
        v2 = v * v
        for j in range(1, 50):
            ej *= v2
            s1 = s + ej / (2 * j + 1)
            if s1 == s:
                break
            s = s1
        return s
    return x * math.log(x / m) + m - x


def _dbin(k, n, p):
    if k < 0 or k > n:
        return 0.0
    if p <= 0.0:
        return 1.0 if k == 0 else 0.0
    if p >= 1.0:
        return 1.0 if k == n else 0.0
    if k == 0:
        return math.exp(n * math.log(1.0 - p))
    if k == n:
        return math.exp(n * math.log(p))
    return (
        math.exp(
            _stirlerr(n) - _stirlerr(k) - _stirlerr(n - k)
            - _bd0(k, n * p) - _bd0(n - k, n * (1.0 - p))
        )
        * math.sqrt(n / (2.0 * _PI * k * (n - k)))
    )


def _dpois(k, lam):
    if k < 0:
        return 0.0
    if lam <= 0.0:
        return 1.0 if k == 0 else 0.0
    if k == 0:
        return math.exp(-lam)
    return math.exp(-_stirlerr(k) - _bd0(k, lam)) / math.sqrt(2.0 * _PI * k)


def _gammp(a, x, f=0.0, up=False):
    if x <= 0.0:
        return 1.0 if up else 0.0
    if f == 0.0:
        f = math.exp(-x + a * math.log(x) - _lgam(a))
    if x < a + 1.0:
        ap = a
        delta = 1.0 / a
        total = delta
        for _ in range(400):
            ap += 1.0
            delta *= x / ap
            total += delta
            if abs(delta) < abs(total) * 1e-13:
                break
        res = total * f
        return (1.0 - res) if up else res
    b = x + 1.0 - a
    c = 1e30
    d = 1.0 / b
    h = d
    for i in range(1, 400):
        an = -i * (i - a)
        b += 2.0
        d = 1.0 / _tiny(an * d + b)
        c = _tiny(b + an / c)
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-13:
            break
    q = f * h
    return q if up else (1.0 - q)


def _betacf(a, b, x):
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 / _tiny(1.0 - qab * x / qap)
    h = d
    for m in range(1, 400):
        m2 = 2.0 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 / _tiny(1.0 + aa * d)
        c = _tiny(1.0 + aa / c)
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 / _tiny(1.0 + aa * d)
        c = _tiny(1.0 + aa / c)
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-13:
            break
    return h


def _betai(a, b, x, bt=0.0):
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    if bt == 0.0:
        bt = math.exp(_lgam(a + b) - _lgam(a) - _lgam(b) + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def _norm_pdf(x, mu=0.0, sigma=1.0):
    z = (x - mu) / sigma
    return math.exp(-0.5 * z * z) / (_SQRT2PI * sigma)


def _norm_cdf(x, mu=0.0, sigma=1.0):
    z = (x - mu) / sigma
    g = 0.5 * _gammp(0.5, 0.5 * z * z, 0.0, True)
    return g if z < 0.0 else (1.0 - g)


def _t_pdf(x, df):
    return math.exp(
        _lgam(0.5 * (df + 1.0)) - _lgam(0.5 * df)
        - 0.5 * math.log(df * _PI)
        - 0.5 * (df + 1.0) * math.log(1.0 + (x * x) / df)
    )


def _t_cdf(x, df):
    b = 0.5 * _betai(0.5 * df, 0.5, df / (df + x * x))
    return b if x < 0.0 else (1.0 - b)


def _chi2_pdf(x, df):
    if x <= 0.0:
        if df < 2.0:
            return 1e9
        return 0.5 if df == 2.0 else 0.0
    k = 0.5 * df
    return math.exp((k - 1.0) * math.log(x) - 0.5 * x - k * math.log(2.0) - _lgam(k))


def _chi2_cdf(x, df):
    if x <= 0.0:
        return 0.0
    return _gammp(0.5 * df, 0.5 * x, 0.0, False)


def _binom_cdf(k, n, p):
    kf = math.floor(k + 1e-9)
    if kf < 0:
        return 0.0
    if kf >= n:
        return 1.0
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 0.0
    return _betai(n - kf, kf + 1.0, 1.0 - p, _dbin(kf, n, p) * (n - kf) * p)


def _pois_cdf(k, lam):
    kf = math.floor(k + 1e-9)
    if kf < 0:
        return 0.0
    return _gammp(kf + 1.0, lam, _dpois(kf, lam) * lam, True)


def _bisect_inv(cdf_fn, target, lo, hi, nonneg=False):
    # Expand bracket if needed
    step = hi - lo
    while cdf_fn(lo) > target:
        if nonneg and lo <= 0.0:
            lo = 0.0
            break
        hi = lo
        lo = 0.0 if (nonneg and lo - step < 0.0) else (lo - step)
        step *= 2.0
        if step > 1e12:
            break
    step = hi - lo
    while cdf_fn(hi) < target:
        lo = hi
        hi += step
        step *= 2.0
        if step > 1e12:
            break
    for _ in range(80):
        m = 0.5 * (lo + hi)
        if cdf_fn(m) < target:
            lo = m
        else:
            hi = m
    return 0.5 * (lo + hi)


def _make_cont_curve(pdf_fn, xmin, xmax, shade_fn, npts=64):
    pts = []
    if xmax <= xmin:
        xmax = xmin + 1.0
    dx = (xmax - xmin) / npts
    for i in range(npts + 1):
        x = xmin + i * dx
        y = pdf_fn(x)
        if math.isnan(y) or math.isinf(y) or y > 1e6:
            y = 0.0
        pts.append((x, y, bool(shade_fn(x))))
    return pts


def _make_disc_curve(pmf_fn, kmin, kmax, shade_fn):
    pts = []
    kmin = max(0, int(kmin))
    kmax = max(kmin, int(kmax))
    if kmax - kmin > 60:
        # Subsample window around shaded/mean region
        step = max(1, (kmax - kmin) // 60)
    else:
        step = 1
    k = kmin
    while k <= kmax:
        pts.append((float(k), pmf_fn(k), bool(shade_fn(k))))
        k += step
    return pts


def dist_calc(dist, mode, params=None):
    """Unified Probability distribution & hypothesis test engine."""
    p = dict(params) if params else {}
    d = str(dist).strip().lower().replace('-', '').replace('_', '').replace(' ', '')
    m = str(mode).strip().lower().replace('-', '').replace('_', '').replace(' ', '')

    if d in ('norm', 'normal', 'z', 'gaussian'):
        d = 'normal'
    elif d in ('t', 'student', 'studentt'):
        d = 't'
    elif d in ('chi2', 'chisq', 'chisquare', 'chi'):
        d = 'chi2'
    elif d in ('bin', 'binom', 'binomial'):
        d = 'binomial'
    elif d in ('pois', 'poisson'):
        d = 'poisson'
    else:
        return {'ok': False, 'error': 'Unknown distribution: ' + str(dist)}

    # --- NORMAL ---
    if d == 'normal':
        mu = float(p.get('mu', p.get('mean', 0.0)))
        sigma = float(p.get('sigma', p.get('sd', p.get('std', 1.0))))
        if sigma <= 0.0:
            return {'ok': False, 'error': 'sigma must be > 0'}
        xmin, xmax = mu - 4.0 * sigma, mu + 4.0 * sigma
        pdf_fn = lambda x: _norm_pdf(x, mu, sigma)
        cdf_fn = lambda x: _norm_cdf(x, mu, sigma)

        if m == 'pdf':
            x = float(p.get('x', mu))
            res = pdf_fn(x)
            curve = _make_cont_curve(pdf_fn, min(xmin, x - sigma), max(xmax, x + sigma), lambda t: False)
            return {
                'ok': True, 'dist': 'Normal', 'mode': 'pdf', 'result': res,
                'result_str': _fmt_num(res, 6),
                'details': [('mu', _fmt_num(mu)), ('sigma', _fmt_num(sigma)), ('x', _fmt_num(x)), ('f(x)', _fmt_num(res, 6))],
                'curve': curve, 'x_range': (xmin, xmax), 'discrete': False,
            }
        if m == 'cdf':
            a = p.get('a', p.get('lo', p.get('lower', None)))
            b = p.get('b', p.get('hi', p.get('upper', None)))
            tail = str(p.get('tail', 'left')).lower()
            if a is not None and b is not None:
                a, b = float(a), float(b)
                if a > b:
                    a, b = b, a
                res = max(0.0, cdf_fn(b) - cdf_fn(a))
                shade = lambda t: a <= t <= b
                if a <= -1e6:
                    label = 'P(X <= %s)' % _fmt_num(b)
                elif b >= 1e6:
                    label = 'P(X >= %s)' % _fmt_num(a)
                else:
                    label = 'P(%s <= X <= %s)' % (_fmt_num(a), _fmt_num(b))
                if abs(a) < 1e6:
                    xmin = min(xmin, a - sigma)
                if abs(b) < 1e6:
                    xmax = max(xmax, b + sigma)
            else:
                x = float(p.get('x', b if b is not None else (a if a is not None else mu)))
                if tail in ('right', 'upper', '>'):
                    res = 1.0 - cdf_fn(x)
                    shade = lambda t: t >= x
                    label = 'P(X >= %s)' % _fmt_num(x)
                else:
                    res = cdf_fn(x)
                    shade = lambda t: t <= x
                    label = 'P(X <= %s)' % _fmt_num(x)
                xmin = min(xmin, x - sigma)
                xmax = max(xmax, x + sigma)
            curve = _make_cont_curve(pdf_fn, xmin, xmax, shade)
            return {
                'ok': True, 'dist': 'Normal', 'mode': 'cdf', 'result': res,
                'result_str': _fmt_num(res, 6),
                'details': [('mu', _fmt_num(mu)), ('sigma', _fmt_num(sigma)), (label, _fmt_num(res, 6))],
                'curve': curve, 'x_range': (xmin, xmax), 'discrete': False,
            }
        if m in ('inv', 'invnorm', 'quantile'):
            area = float(p.get('p', p.get('area', 0.95)))
            if not (0.0 < area < 1.0):
                return {'ok': False, 'error': 'Area/p must be in (0, 1)'}
            tail = str(p.get('tail', 'left')).lower()
            if tail in ('center', 'centre', 'two', 'middle'):
                lo_x = _bisect_inv(cdf_fn, 0.5 * (1.0 - area), mu - 6.0 * sigma, mu + 6.0 * sigma)
                hi_x = _bisect_inv(cdf_fn, 0.5 * (1.0 + area), mu - 6.0 * sigma, mu + 6.0 * sigma)
                res = (lo_x, hi_x)
                res_str = '[%s, %s]' % (_fmt_num(lo_x, 5), _fmt_num(hi_x, 5))
                curve = _make_cont_curve(pdf_fn, min(xmin, lo_x - sigma), max(xmax, hi_x + sigma), lambda t: lo_x <= t <= hi_x)
                details = [('mu', _fmt_num(mu)), ('sigma', _fmt_num(sigma)), ('center area', _fmt_num(area)), ('bounds', res_str)]
            elif tail in ('right', 'upper'):
                x = _bisect_inv(cdf_fn, 1.0 - area, mu - 6.0 * sigma, mu + 6.0 * sigma)
                res = x
                res_str = _fmt_num(x, 6)
                curve = _make_cont_curve(pdf_fn, min(xmin, x - sigma), max(xmax, x + sigma), lambda t: t >= x)
                details = [('mu', _fmt_num(mu)), ('sigma', _fmt_num(sigma)), ('right area', _fmt_num(area)), ('x', res_str)]
            else:
                x = _bisect_inv(cdf_fn, area, mu - 6.0 * sigma, mu + 6.0 * sigma)
                res = x
                res_str = _fmt_num(x, 6)
                curve = _make_cont_curve(pdf_fn, min(xmin, x - sigma), max(xmax, x + sigma), lambda t: t <= x)
                details = [('mu', _fmt_num(mu)), ('sigma', _fmt_num(sigma)), ('left area', _fmt_num(area)), ('x', res_str)]
            return {
                'ok': True, 'dist': 'Normal', 'mode': 'inv', 'result': res,
                'result_str': res_str, 'details': details,
                'curve': curve, 'x_range': (xmin, xmax), 'discrete': False,
            }
        return {'ok': False, 'error': 'Unsupported Normal mode: ' + str(mode)}

    # --- STUDENT-T ---
    if d == 't':
        if m == 'ttest':
            xs = p.get('xs', p.get('data', None))
            if xs is not None:
                s1 = five_num_summary(xs)
                if not s1.get('ok') or s1['n'] < 2:
                    return {'ok': False, 'error': 't-test requires at least 2 data values'}
                xbar, sx, n = s1['mean'], s1['sx'], s1['n']
            else:
                xbar = float(p.get('xbar', p.get('mean', 0.0)))
                sx = float(p.get('sx', p.get('s', 1.0)))
                n = int(p.get('n', 10))
                if n < 2 or sx <= 0.0:
                    return {'ok': False, 'error': 'Invalid n or sx for t-test'}
            mu0 = float(p.get('mu0', 0.0))
            df = n - 1
            se = sx / math.sqrt(n)
            t_stat = (xbar - mu0) / se
            alt = str(p.get('alt', p.get('tail', '!='))).strip().lower()
            if alt in ('<', 'left', 'less'):
                pval = _t_cdf(t_stat, df)
                shade = lambda u: u <= t_stat
                ha_str = 'mu < ' + _fmt_num(mu0)
            elif alt in ('>', 'right', 'greater'):
                pval = 1.0 - _t_cdf(t_stat, df)
                shade = lambda u: u >= t_stat
                ha_str = 'mu > ' + _fmt_num(mu0)
            else:
                pval = 2.0 * (1.0 - _t_cdf(abs(t_stat), df))
                shade = lambda u: abs(u) >= abs(t_stat)
                ha_str = 'mu != ' + _fmt_num(mu0)
            lim = max(4.0, abs(t_stat) + 1.0)
            curve = _make_cont_curve(lambda u: _t_pdf(u, df), -lim, lim, shade)
            return {
                'ok': True, 'dist': 'Student-t', 'mode': 'ttest',
                'result': pval, 'p_value': pval, 't_stat': t_stat, 'df': df, 'se': se,
                'result_str': 't = %s, p = %s' % (_fmt_num(t_stat, 5), _fmt_num(pval, 5)),
                'details': [
                    ('Ha', ha_str),
                    ('t', _fmt_num(t_stat, 5)),
                    ('p-value', _fmt_num(pval, 5)),
                    ('df', str(df)),
                    ('xbar', _fmt_num(xbar, 5)),
                    ('SE', _fmt_num(se, 5)),
                ],
                'curve': curve, 'x_range': (-lim, lim), 'discrete': False,
            }
        if m == 'tint':
            xs = p.get('xs', p.get('data', None))
            if xs is not None:
                s1 = five_num_summary(xs)
                if not s1.get('ok') or s1['n'] < 2:
                    return {'ok': False, 'error': 't-interval requires at least 2 data values'}
                xbar, sx, n = s1['mean'], s1['sx'], s1['n']
            else:
                xbar = float(p.get('xbar', p.get('mean', 0.0)))
                sx = float(p.get('sx', p.get('s', 1.0)))
                n = int(p.get('n', 10))
                if n < 2 or sx <= 0.0:
                    return {'ok': False, 'error': 'Invalid n or sx for t-interval'}
            conf = float(p.get('conf', p.get('level', 0.95)))
            if not (0.0 < conf < 1.0):
                return {'ok': False, 'error': 'Confidence level must be in (0, 1)'}
            df = n - 1
            se = sx / math.sqrt(n)
            t_star = _bisect_inv(lambda u: _t_cdf(u, df), 0.5 * (1.0 + conf), 0.0, 20.0)
            me = t_star * se
            lo_ci, hi_ci = xbar - me, xbar + me
            lim = max(4.0, t_star + 1.0)
            curve = _make_cont_curve(lambda u: _t_pdf(u, df), -lim, lim, lambda u: abs(u) <= t_star)
            res_str = '(%s, %s)' % (_fmt_num(lo_ci, 5), _fmt_num(hi_ci, 5))
            return {
                'ok': True, 'dist': 'Student-t', 'mode': 'tint',
                'result': (lo_ci, hi_ci), 'lo': lo_ci, 'hi': hi_ci,
                't_star': t_star, 'me': me, 'df': df, 'se': se,
                'result_str': res_str,
                'details': [
                    ('Confidence', _fmt_num(conf * 100.0, 4) + '%'),
                    ('Interval', res_str),
                    ('df', str(df)),
                    ('t*', _fmt_num(t_star, 5)),
                    ('ME', _fmt_num(me, 5)),
                ],
                'curve': curve, 'x_range': (-lim, lim), 'discrete': False,
            }

        df = float(p.get('df', p.get('v', 10.0)))
        if df <= 0.0:
            return {'ok': False, 'error': 'df must be > 0'}
        pdf_fn = lambda x: _t_pdf(x, df)
        cdf_fn = lambda x: _t_cdf(x, df)
        xmin, xmax = -4.5, 4.5
        if m == 'pdf':
            x = float(p.get('x', 0.0))
            res = pdf_fn(x)
            curve = _make_cont_curve(pdf_fn, min(xmin, x - 1), max(xmax, x + 1), lambda t: False)
            return {
                'ok': True, 'dist': 'Student-t', 'mode': 'pdf', 'result': res,
                'result_str': _fmt_num(res, 6),
                'details': [('df', _fmt_num(df)), ('x', _fmt_num(x)), ('f(x)', _fmt_num(res, 6))],
                'curve': curve, 'x_range': (xmin, xmax), 'discrete': False,
            }
        if m == 'cdf':
            a = p.get('a', p.get('lo', p.get('lower', None)))
            b = p.get('b', p.get('hi', p.get('upper', None)))
            tail = str(p.get('tail', 'left')).lower()
            if a is not None and b is not None:
                a, b = float(a), float(b)
                if a > b:
                    a, b = b, a
                res = max(0.0, cdf_fn(b) - cdf_fn(a))
                shade = lambda u: a <= u <= b
                if a <= -1e6:
                    label = 'P(T <= %s)' % _fmt_num(b)
                elif b >= 1e6:
                    label = 'P(T >= %s)' % _fmt_num(a)
                else:
                    label = 'P(%s <= T <= %s)' % (_fmt_num(a), _fmt_num(b))
                if abs(a) < 1e6:
                    xmin = min(xmin, a - 1)
                if abs(b) < 1e6:
                    xmax = max(xmax, b + 1)
            else:
                x = float(p.get('x', b if b is not None else (a if a is not None else 0.0)))
                if tail in ('right', 'upper', '>'):
                    res = 1.0 - cdf_fn(x)
                    shade = lambda u: u >= x
                    label = 'P(T >= %s)' % _fmt_num(x)
                else:
                    res = cdf_fn(x)
                    shade = lambda u: u <= x
                    label = 'P(T <= %s)' % _fmt_num(x)
                xmin, xmax = min(xmin, x - 1), max(xmax, x + 1)
            curve = _make_cont_curve(pdf_fn, xmin, xmax, shade)
            return {
                'ok': True, 'dist': 'Student-t', 'mode': 'cdf', 'result': res,
                'result_str': _fmt_num(res, 6),
                'details': [('df', _fmt_num(df)), (label, _fmt_num(res, 6))],
                'curve': curve, 'x_range': (xmin, xmax), 'discrete': False,
            }
        if m in ('inv', 'invt', 'quantile'):
            area = float(p.get('p', p.get('area', 0.95)))
            if not (0.0 < area < 1.0):
                return {'ok': False, 'error': 'Area/p must be in (0, 1)'}
            tail = str(p.get('tail', 'left')).lower()
            if tail in ('center', 'centre', 'two'):
                hi_x = _bisect_inv(cdf_fn, 0.5 * (1.0 + area), 0.0, 20.0)
                lo_x = -hi_x
                res = (lo_x, hi_x)
                res_str = '[%s, %s]' % (_fmt_num(lo_x, 5), _fmt_num(hi_x, 5))
                curve = _make_cont_curve(pdf_fn, min(xmin, lo_x - 1), max(xmax, hi_x + 1), lambda u: lo_x <= u <= hi_x)
                details = [('df', _fmt_num(df)), ('center area', _fmt_num(area)), ('bounds', res_str)]
            elif tail in ('right', 'upper'):
                x = _bisect_inv(cdf_fn, 1.0 - area, -20.0, 20.0)
                res = x
                res_str = _fmt_num(x, 6)
                curve = _make_cont_curve(pdf_fn, min(xmin, x - 1), max(xmax, x + 1), lambda u: u >= x)
                details = [('df', _fmt_num(df)), ('right area', _fmt_num(area)), ('t', res_str)]
            else:
                x = _bisect_inv(cdf_fn, area, -20.0, 20.0)
                res = x
                res_str = _fmt_num(x, 6)
                curve = _make_cont_curve(pdf_fn, min(xmin, x - 1), max(xmax, x + 1), lambda u: u <= x)
                details = [('df', _fmt_num(df)), ('left area', _fmt_num(area)), ('t', res_str)]
            return {
                'ok': True, 'dist': 'Student-t', 'mode': 'inv', 'result': res,
                'result_str': res_str, 'details': details,
                'curve': curve, 'x_range': (xmin, xmax), 'discrete': False,
            }
        return {'ok': False, 'error': 'Unsupported Student-t mode: ' + str(mode)}

    # --- CHI-SQUARE ---
    if d == 'chi2':
        if m == 'gof':
            obs = [float(v) for v in p.get('obs', p.get('observed', []))]
            if len(obs) < 2:
                return {'ok': False, 'error': 'Chi-square GOF needs >= 2 categories'}
            exp_in = p.get('exp', p.get('expected', None))
            if exp_in is None:
                tot = sum(obs)
                exp_v = [tot / len(obs)] * len(obs)
            else:
                exp_v = [float(v) for v in exp_in]
                if len(exp_v) != len(obs):
                    return {'ok': False, 'error': 'Observed and expected lengths differ'}
            chi2_stat = 0.0
            contribs = []
            for o, e in zip(obs, exp_v):
                if e <= 0.0:
                    return {'ok': False, 'error': 'Expected counts must be > 0'}
                c = (o - e) * (o - e) / e
                contribs.append(c)
                chi2_stat += c
            df = len(obs) - 1
            pval = 1.0 - _chi2_cdf(chi2_stat, df)
            xmax = max(df + 4.0 * math.sqrt(2.0 * df), chi2_stat * 1.25, 10.0)
            curve = _make_cont_curve(lambda u: _chi2_pdf(u, df), 0.0, xmax, lambda u: u >= chi2_stat)
            return {
                'ok': True, 'dist': 'Chi-square', 'mode': 'gof',
                'result': pval, 'chi2': chi2_stat, 'p_value': pval, 'df': df,
                'contribs': contribs,
                'result_str': 'chi2 = %s, p = %s' % (_fmt_num(chi2_stat, 5), _fmt_num(pval, 5)),
                'details': [
                    ('chi2', _fmt_num(chi2_stat, 5)),
                    ('p-value', _fmt_num(pval, 5)),
                    ('df', str(df)),
                ],
                'curve': curve, 'x_range': (0.0, xmax), 'discrete': False,
            }

        df = float(p.get('df', p.get('v', 5.0)))
        if df <= 0.0:
            return {'ok': False, 'error': 'df must be > 0'}
        pdf_fn = lambda x: _chi2_pdf(x, df)
        cdf_fn = lambda x: _chi2_cdf(x, df)
        xmax = max(df + 4.0 * math.sqrt(2.0 * df), 8.0)
        if m == 'pdf':
            x = float(p.get('x', df))
            res = pdf_fn(x)
            curve = _make_cont_curve(pdf_fn, 0.0, max(xmax, x * 1.2), lambda u: False)
            return {
                'ok': True, 'dist': 'Chi-square', 'mode': 'pdf', 'result': res,
                'result_str': _fmt_num(res, 6),
                'details': [('df', _fmt_num(df)), ('x', _fmt_num(x)), ('f(x)', _fmt_num(res, 6))],
                'curve': curve, 'x_range': (0.0, xmax), 'discrete': False,
            }
        if m == 'cdf':
            a = p.get('a', p.get('lo', p.get('lower', None)))
            b = p.get('b', p.get('hi', p.get('upper', None)))
            tail = str(p.get('tail', 'left')).lower()
            if a is not None and b is not None:
                a, b = max(0.0, float(a)), max(0.0, float(b))
                if a > b:
                    a, b = b, a
                res = max(0.0, cdf_fn(b) - cdf_fn(a))
                shade = lambda u: a <= u <= b
                if a <= 0.0 and b < 1e6:
                    label = 'P(X <= %s)' % _fmt_num(b)
                elif b >= 1e6:
                    label = 'P(X >= %s)' % _fmt_num(a)
                else:
                    label = 'P(%s <= X <= %s)' % (_fmt_num(a), _fmt_num(b))
                if b < 1e6:
                    xmax = max(xmax, b * 1.2)
                elif a < 1e6:
                    xmax = max(xmax, a * 1.25)
            else:
                x = float(p.get('x', b if b is not None else (a if a is not None else df)))
                if tail in ('right', 'upper', '>'):
                    res = 1.0 - cdf_fn(x)
                    shade = lambda u: u >= x
                    label = 'P(X >= %s)' % _fmt_num(x)
                else:
                    res = cdf_fn(x)
                    shade = lambda u: u <= x
                    label = 'P(X <= %s)' % _fmt_num(x)
                xmax = max(xmax, x * 1.2)
            curve = _make_cont_curve(pdf_fn, 0.0, xmax, shade)
            return {
                'ok': True, 'dist': 'Chi-square', 'mode': 'cdf', 'result': res,
                'result_str': _fmt_num(res, 6),
                'details': [('df', _fmt_num(df)), (label, _fmt_num(res, 6))],
                'curve': curve, 'x_range': (0.0, xmax), 'discrete': False,
            }
        if m in ('inv', 'quantile'):
            area = float(p.get('p', p.get('area', 0.95)))
            if not (0.0 < area < 1.0):
                return {'ok': False, 'error': 'Area/p must be in (0, 1)'}
            tail = str(p.get('tail', 'left')).lower()
            target = (1.0 - area) if tail in ('right', 'upper') else area
            x = _bisect_inv(cdf_fn, target, 0.0, xmax, nonneg=True)
            shade = (lambda u: u >= x) if tail in ('right', 'upper') else (lambda u: u <= x)
            xmax = max(xmax, x * 1.25)
            curve = _make_cont_curve(pdf_fn, 0.0, xmax, shade)
            return {
                'ok': True, 'dist': 'Chi-square', 'mode': 'inv', 'result': x,
                'result_str': _fmt_num(x, 6),
                'details': [('df', _fmt_num(df)), ('area', _fmt_num(area)), ('x', _fmt_num(x, 6))],
                'curve': curve, 'x_range': (0.0, xmax), 'discrete': False,
            }
        return {'ok': False, 'error': 'Unsupported Chi-square mode: ' + str(mode)}

    # --- BINOMIAL ---
    if d == 'binomial':
        n = int(round(float(p.get('n', 10))))
        prob = float(p.get('p', p.get('prob', 0.5)))
        if n < 0 or prob < 0.0 or prob > 1.0:
            return {'ok': False, 'error': 'Binomial requires n >= 0 and 0 <= p <= 1'}
        pmf_fn = lambda k: _dbin(k, n, prob)
        mu = n * prob
        sd = math.sqrt(n * prob * (1.0 - prob))
        kmin = max(0, int(math.floor(mu - 4.0 * max(sd, 1.0)))) if n > 40 else 0
        kmax = min(n, int(math.ceil(mu + 4.0 * max(sd, 1.0)))) if n > 40 else n
        if m in ('pmf', 'pdf'):
            k = int(round(float(p.get('k', p.get('x', 0)))))
            res = pmf_fn(k)
            curve = _make_disc_curve(pmf_fn, min(kmin, k), max(kmax, k), lambda t: t == k)
            return {
                'ok': True, 'dist': 'Binomial', 'mode': 'pmf', 'result': res,
                'result_str': _fmt_num(res, 6),
                'details': [('n', str(n)), ('p', _fmt_num(prob)), ('P(X = %d)' % k, _fmt_num(res, 6)), ('mean', _fmt_num(mu)), ('sd', _fmt_num(sd, 5))],
                'curve': curve, 'x_range': (float(kmin), float(kmax)), 'discrete': True,
            }
        if m == 'cdf':
            a = p.get('a', p.get('lo', p.get('lower', None)))
            b = p.get('b', p.get('hi', p.get('upper', None)))
            tail = str(p.get('tail', 'left')).lower()
            if a is not None and b is not None:
                a_i, b_i = int(math.ceil(float(a))), int(math.floor(float(b)))
                res = max(0.0, _binom_cdf(b_i, n, prob) - _binom_cdf(a_i - 1, n, prob))
                shade = lambda t: a_i <= t <= b_i
                label = 'P(%d <= X <= %d)' % (a_i, b_i)
            else:
                k = int(math.floor(float(p.get('k', p.get('x', b if b is not None else (a if a is not None else 0))))))
                if tail in ('right', 'upper', '>'):
                    res = 1.0 - _binom_cdf(k - 1, n, prob)
                    shade = lambda t: t >= k
                    label = 'P(X >= %d)' % k
                else:
                    res = _binom_cdf(k, n, prob)
                    shade = lambda t: t <= k
                    label = 'P(X <= %d)' % k
            curve = _make_disc_curve(pmf_fn, kmin, kmax, shade)
            return {
                'ok': True, 'dist': 'Binomial', 'mode': 'cdf', 'result': res,
                'result_str': _fmt_num(res, 6),
                'details': [('n', str(n)), ('p', _fmt_num(prob)), (label, _fmt_num(res, 6)), ('mean', _fmt_num(mu)), ('sd', _fmt_num(sd, 5))],
                'curve': curve, 'x_range': (float(kmin), float(kmax)), 'discrete': True,
            }
        return {'ok': False, 'error': 'Unsupported Binomial mode: ' + str(mode)}

    # --- POISSON ---
    if d == 'poisson':
        lam = float(p.get('lam', p.get('lambda', p.get('l', p.get('mu', 1.0)))))
        if lam < 0.0:
            return {'ok': False, 'error': 'Poisson lambda must be >= 0'}
        pmf_fn = lambda k: _dpois(k, lam)
        sd = math.sqrt(lam)
        kmin = max(0, int(math.floor(lam - 4.0 * max(sd, 1.0)))) if lam > 25.0 else 0
        kmax = max(10, int(math.ceil(lam + 4.0 * max(sd, 1.0))))
        if m in ('pmf', 'pdf'):
            k = int(round(float(p.get('k', p.get('x', 0)))))
            res = pmf_fn(k)
            curve = _make_disc_curve(pmf_fn, min(kmin, max(0, k)), max(kmax, k), lambda t: t == k)
            return {
                'ok': True, 'dist': 'Poisson', 'mode': 'pmf', 'result': res,
                'result_str': _fmt_num(res, 6),
                'details': [('lambda', _fmt_num(lam)), ('P(X = %d)' % k, _fmt_num(res, 6)), ('sd', _fmt_num(sd, 5))],
                'curve': curve, 'x_range': (float(kmin), float(kmax)), 'discrete': True,
            }
        if m == 'cdf':
            a = p.get('a', p.get('lo', p.get('lower', None)))
            b = p.get('b', p.get('hi', p.get('upper', None)))
            tail = str(p.get('tail', 'left')).lower()
            if a is not None and b is not None:
                a_i, b_i = int(math.ceil(float(a))), int(math.floor(float(b)))
                res = max(0.0, _pois_cdf(b_i, lam) - _pois_cdf(a_i - 1, lam))
                shade = lambda t: a_i <= t <= b_i
                label = 'P(%d <= X <= %d)' % (a_i, b_i)
            else:
                k = int(math.floor(float(p.get('k', p.get('x', b if b is not None else (a if a is not None else 0))))))
                if tail in ('right', 'upper', '>'):
                    res = 1.0 - _pois_cdf(k - 1, lam)
                    shade = lambda t: t >= k
                    label = 'P(X >= %d)' % k
                else:
                    res = _pois_cdf(k, lam)
                    shade = lambda t: t <= k
                    label = 'P(X <= %d)' % k
            curve = _make_disc_curve(pmf_fn, kmin, max(kmax, k if 'k' in locals() else kmax), shade)
            return {
                'ok': True, 'dist': 'Poisson', 'mode': 'cdf', 'result': res,
                'result_str': _fmt_num(res, 6),
                'details': [('lambda', _fmt_num(lam)), (label, _fmt_num(res, 6)), ('sd', _fmt_num(sd, 5))],
                'curve': curve, 'x_range': (float(kmin), float(kmax)), 'discrete': True,
            }
        return {'ok': False, 'error': 'Unsupported Poisson mode: ' + str(mode)}

    return {'ok': False, 'error': 'Unhandled distribution'}


# =========================================================================
# 4. FUNCTION ANALYSIS: analyze_func(text, var='x', angle_mode='rad')
# =========================================================================

def _strip_lhs(text):
    s = text.strip()
    if s.startswith('analyze(') and s.endswith(')'):
        s = s[8:-1].strip()
    # Strip y = ... or f(x) = ...
    depth = 0
    for i, ch in enumerate(s):
        if ch in '([':
            depth += 1
        elif ch in ')]':
            depth -= 1
        elif ch == '=' and depth == 0:
            lhs = s[:i].strip()
            if lhs in ('y', 'f(x)', 'g(x)', 'h(x)') or (len(lhs) >= 4 and lhs.endswith(')') and '(' in lhs):
                return s[i + 1:].strip()
    return s


def _compile_fallback(expr_str, var='x', angle_mode='rad'):
    """Compile expression once for fast pure-Python numeric evaluation."""
    s = expr_str.replace('^', '**').replace('\u2212', '-').replace('\u03c0', 'pi')
    out = []
    n = len(s)
    for i, ch in enumerate(s):
        out.append(ch)
        if i + 1 < n:
            nxt = s[i + 1]
            if (ch.isdigit() or ch == ')') and (nxt.isalpha() or nxt == '('):
                if not (ch.isdigit() and nxt in ('e', 'E') and i + 2 < n and (s[i + 2].isdigit() or s[i + 2] in '+-')):
                    out.append('*')
            elif ch == var and nxt == '(':
                if i == 0 or not s[i - 1].isalpha():
                    out.append('*')
    code_str = ''.join(out)
    try:
        code_obj = compile(code_str, '<f>', 'eval')
    except Exception:
        return lambda xv: None
    scale = (_PI / 180.0) if angle_mode == 'deg' else 1.0
    inv_scale = (180.0 / _PI) if angle_mode == 'deg' else 1.0
    ns = {
        '__builtins__': {},
        'pi': _PI, 'e': _E,
        'sin': lambda u: math.sin(u * scale),
        'cos': lambda u: math.cos(u * scale),
        'tan': lambda u: math.tan(u * scale),
        'sec': lambda u: 1.0 / math.cos(u * scale),
        'csc': lambda u: 1.0 / math.sin(u * scale),
        'cot': lambda u: math.cos(u * scale) / math.sin(u * scale),
        'asin': lambda u: math.asin(u) * inv_scale,
        'acos': lambda u: math.acos(u) * inv_scale,
        'atan': lambda u: math.atan(u) * inv_scale,
        'arcsin': lambda u: math.asin(u) * inv_scale,
        'arccos': lambda u: math.acos(u) * inv_scale,
        'arctan': lambda u: math.atan(u) * inv_scale,
        'sqrt': lambda u: math.sqrt(u) if u >= 0 else float('nan'),
        'abs': abs,
        'ln': lambda u: math.log(u) if u > 0 else float('nan'),
        'log': lambda u, b=10.0: (math.log(u) / math.log(b)) if (u > 0 and b > 0 and b != 1) else float('nan'),
        'exp': math.exp,
    }

    def ev(xv):
        ns[var] = float(xv)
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


def _make_evaluator(expr_str, var='x', angle_mode='rad'):
    fecore, fecas = _get_cas()
    parsed = None
    if fecore is not None and fecas is not None:
        try:
            parsed = fecore.parse_expr(expr_str)
        except Exception:
            parsed = None
    if parsed is not None and fecas is not None:
        def ev_cas(xv):
            try:
                v = fecas.eval_num(parsed, {var: float(xv)}, angle_mode=angle_mode)
                if v is not None and not (math.isnan(v) or math.isinf(v)):
                    return float(v)
                return None
            except Exception:
                return None
        return ev_cas
    return _compile_fallback(expr_str, var, angle_mode)


def _cas_diff(expr_str, var='x', order=1, angle_mode='rad'):
    _, fecas = _get_cas()
    if fecas is not None:
        try:
            q = 'diff(%s, %s)' % (expr_str, var) if order == 1 else 'diff(%s, %s, %d)' % (expr_str, var, order)
            r = fecas.eval_cas(q, simplify=True, angle_mode=angle_mode)
            if r.get('ok') and r.get('exact'):
                return r['exact']
        except Exception:
            pass
    return None


def _cas_solve_roots(expr_str, var='x', angle_mode='rad'):
    _, fecas = _get_cas()
    roots = []
    if fecas is not None:
        try:
            r = fecas.eval_cas('solve(%s = 0, %s)' % (expr_str, var), simplify=True, angle_mode=angle_mode)
            if r.get('ok') and r.get('exact'):
                ex = r['exact']
                # Parse comma-separated x = val entries
                for part in ex.replace('[', '').replace(']', '').split(','):
                    part = part.strip()
                    if '=' in part:
                        part = part.split('=', 1)[1].strip()
                    if not part or 'i' in part.replace('pi', '') or 'no ' in part.lower():
                        continue
                    v = fecas.eval_num(part, {}, angle_mode=angle_mode)
                    if v is not None and not (math.isnan(v) or math.isinf(v)):
                        roots.append((float(v), part))
        except Exception:
            pass
    return roots


def _merge_pts(pts, tol=1e-4):
    """Deduplicate sorted [(float, exact_str)] points."""
    pts = sorted(pts, key=lambda item: item[0])
    out = []
    for v, s in pts:
        if not out or abs(v - out[-1][0]) > tol * (1.0 + abs(v)):
            if abs(v) < 1e-8:
                v, s = 0.0, '0'
            out.append((v, s if s else _snap_exact(v)))
        else:
            # Prefer exact symbolic string over decimal
            if len(s) < len(out[-1][1]) or ('pi' in s and 'pi' not in out[-1][1]):
                out[-1] = (out[-1][0], s)
    return out


def _num_derivative(fn, x, order=1):
    h = 1e-5 * (1.0 + abs(x))
    if order == 1:
        y1 = fn(x + h)
        y0 = fn(x - h)
        if y1 is None or y0 is None:
            return None
        return (y1 - y0) / (2.0 * h)
    h2 = 1e-4 * (1.0 + abs(x))
    yp = fn(x + h2)
    y0 = fn(x)
    ym = fn(x - h2)
    if yp is None or y0 is None or ym is None:
        return None
    return (yp - 2.0 * y0 + ym) / (h2 * h2)


def _scan_roots(fn, lo, hi, nsteps=240):
    """Find real roots (sign changes and tangent touches) on [lo, hi]."""
    xs = [lo + (hi - lo) * i / nsteps for i in range(nsteps + 1)]
    ys = [fn(x) for x in xs]
    roots = []
    # Scale for near-zero detection
    scale = 0.0
    for y in ys:
        if y is not None and abs(y) < 1e6 and abs(y) > scale:
            scale = abs(y)
    if scale == 0.0:
        scale = 1.0
    for i in range(nsteps + 1):
        yi = ys[i]
        if yi is not None and abs(yi) < 1e-7 * (1.0 + scale):
            roots.append((xs[i], _snap_exact(xs[i])))
            continue
        if i > 0 and ys[i - 1] is not None and yi is not None:
            if (ys[i - 1] < 0.0) != (yi < 0.0):
                # Reject vertical asymptote sign flips
                if abs(ys[i - 1]) > 1e4 and abs(yi) > 1e4:
                    continue
                a, b = xs[i - 1], xs[i]
                ya = ys[i - 1]
                for _ in range(44):
                    m = 0.5 * (a + b)
                    ym = fn(m)
                    if ym is None:
                        break
                    if (ym < 0.0) == (ya < 0.0):
                        a, ya = m, ym
                    else:
                        b = m
                r = 0.5 * (a + b)
                yr = fn(r)
                if yr is not None and abs(yr) < 1e-3 * (1.0 + scale):
                    roots.append((r, _snap_exact(r)))
        if 0 < i < nsteps and ys[i - 1] is not None and yi is not None and ys[i + 1] is not None:
            if abs(yi) < abs(ys[i - 1]) and abs(yi) <= abs(ys[i + 1]) and (ys[i - 1] < 0) == (ys[i + 1] < 0):
                if abs(yi) < 0.05 * scale:
                    a, b = xs[i - 1], xs[i + 1]
                    for _ in range(36):
                        m1 = a + (b - a) / 3.0
                        m2 = b - (b - a) / 3.0
                        y1, y2 = fn(m1), fn(m2)
                        if y1 is None or y2 is None:
                            break
                        if abs(y1) < abs(y2):
                            b = m2
                        else:
                            a = m1
                    r = 0.5 * (a + b)
                    yr = fn(r)
                    if yr is not None and abs(yr) < 1e-4 * (1.0 + scale):
                        roots.append((r, _snap_exact(r)))
    return roots


def _scan_domain_edges(fn, lo, hi, nsteps=240):
    """Find domain boundaries and vertical poles numerically on [lo, hi]."""
    xs = [lo + (hi - lo) * i / nsteps for i in range(nsteps + 1)]
    ys = [fn(x) for x in xs]
    edges = []
    for i in range(nsteps + 1):
        if ys[i] is None:
            # Check if isolated or boundary
            if i > 0 and ys[i - 1] is not None:
                a, b = xs[i - 1], xs[i]
                for _ in range(40):
                    m = 0.5 * (a + b)
                    if fn(m) is None:
                        b = m
                    else:
                        a = m
                edges.append((b, _snap_exact(b)))
            if i + 1 <= nsteps and ys[i + 1] is not None:
                a, b = xs[i], xs[i + 1]
                for _ in range(40):
                    m = 0.5 * (a + b)
                    if fn(m) is None:
                        a = m
                    else:
                        b = m
                edges.append((a, _snap_exact(a)))
        elif i > 0 and ys[i - 1] is not None:
            # Detect huge jump / pole sign flip
            y0, y1 = ys[i - 1], ys[i]
            if ((y0 > 0) != (y1 > 0)) and (abs(y0) > 25.0 or abs(y1) > 25.0):
                # Refine pole by maximizing |f|
                a, b = xs[i - 1], xs[i]
                for _ in range(40):
                    m = 0.5 * (a + b)
                    ym = fn(m)
                    if ym is None:
                        a = b = m
                        break
                    if (ym > 0) == (y0 > 0):
                        a, y0 = m, ym
                    else:
                        b, y1 = m, ym
                p = 0.5 * (a + b)
                yp = fn(p)
                if yp is None or abs(yp) > 1e4:
                    edges.append((p, _snap_exact(p)))
    # Also check exact integer / half-integer holes (like (x^2-1)/(x-1) at x=1)
    for k in range(-20, 21):
        for denom in (1, 2):
            v = k / float(denom)
            if lo <= v <= hi:
                if fn(v) is None:
                    yl = fn(v - 1e-4)
                    yr = fn(v + 1e-4)
                    if yl is not None or yr is not None:
                        edges.append((v, _snap_exact(v)))
    return edges


def _detect_periodic(fn, expr_str):
    has_trig = False
    low = expr_str.lower()
    for t in ('sin', 'cos', 'tan', 'sec', 'csc', 'cot'):
        if t in low:
            has_trig = True
            break
    if not has_trig:
        return False, None
    # Check candidate periods
    cands = [
        (_PI / 2.0, 'pi/2'),
        (_PI, 'pi'),
        (2.0 * _PI, '2*pi'),
        (4.0 * _PI, '4*pi'),
    ]
    pts = (0.37, 1.29, -2.13, 2.71)
    for pval, pstr in cands:
        ok = True
        checked = 0
        for x0 in pts:
            a = fn(x0)
            b = fn(x0 + pval)
            if (a is None) != (b is None):
                ok = False
                break
            if a is not None:
                checked += 1
                if abs(a - b) > 1e-5 * (1.0 + abs(a)):
                    ok = False
                    break
        if ok and checked >= 2:
            return True, (pval, pstr)
    return True, None


def _format_intervals(pts, signs, def_at, target_sign, var='x', closed=False, win=None):
    """Build textbook inequality interval string from sign chart."""
    k = len(pts)
    runs = []
    j = 0
    while j <= k:
        if signs[j] != target_sign:
            j += 1
            continue
        e = j
        while e < k and def_at[e] and signs[e + 1] == target_sign:
            e += 1
        left = (j > 0) or (win is not None)
        right = (e < k) or (win is not None)
        a_str = pts[j - 1][1] if j > 0 else (win[0] if win else None)
        b_str = pts[e][1] if e < k else (win[1] if win else None)
        ca = closed and (j > 0) and def_at[j - 1]
        cb = closed and (e < k) and def_at[e]
        if not left and not right:
            runs.append('all real numbers')
        elif not left:
            runs.append('%s %s %s' % (var, '<=' if cb else '<', b_str))
        elif not right:
            runs.append('%s %s %s' % (var, '>=' if ca else '>', a_str))
        else:
            runs.append('%s %s %s %s %s' % (a_str, '<=' if ca else '<', var, '<=' if cb else '<', b_str))
        j = e + 1
    if not runs:
        return 'none'
    return ' or '.join(runs)


def _extract_guard_roots(expr_str, var='x', angle_mode='rad'):
    """Heuristically extract denominator/radicand/log guard roots from text."""
    pts = []
    # Check '/' denominators at simple level
    n = len(expr_str)
    i = 0
    while i < n:
        if expr_str[i] == '/':
            j = i + 1
            while j < n and expr_str[j] == ' ':
                j += 1
            if j < n and expr_str[j] == '(':
                depth = 1
                k = j + 1
                while k < n and depth > 0:
                    if expr_str[k] == '(':
                        depth += 1
                    elif expr_str[k] == ')':
                        depth -= 1
                    k += 1
                sub = expr_str[j + 1:k - 1]
                pts.extend(_cas_solve_roots(sub, var, angle_mode))
            else:
                k = j
                while k < n and (expr_str[k].isalnum() or expr_str[k] in '._^'):
                    k += 1
                sub = expr_str[j:k]
                if var in sub:
                    pts.extend(_cas_solve_roots(sub, var, angle_mode))
        for fn_name in ('sqrt(', 'ln(', 'log('):
            if expr_str.startswith(fn_name, i):
                j = i + len(fn_name)
                depth = 1
                k = j
                while k < n and depth > 0:
                    if expr_str[k] == '(':
                        depth += 1
                    elif expr_str[k] == ')':
                        depth -= 1
                    k += 1
                sub = expr_str[j:k - 1]
                if ',' in sub:
                    sub = sub.split(',', 1)[0]
                pts.extend(_cas_solve_roots(sub, var, angle_mode))
        i += 1
    return pts


def analyze_func(text, var='x', angle_mode='rad'):
    """Complete textbook function analysis (domain, intercepts, asymptotes, monotonicity, extrema, concavity, inflections)."""
    expr_str = _strip_lhs(str(text))
    if not expr_str:
        return {'ok': False, 'error': 'Empty expression', 'rows': []}

    f = _make_evaluator(expr_str, var, angle_mode)
    is_trig, per_info = _detect_periodic(f, expr_str)
    if is_trig:
        if per_info is not None:
            wlo, whi = 0.0, per_info[0]
            win_str = ('0', per_info[1])
        else:
            wlo, whi = -2.0 * _PI, 2.0 * _PI
            win_str = ('-2*pi', '2*pi')
        scan_lo, scan_hi = wlo, whi
    else:
        wlo, whi = -12.0, 12.0
        win_str = None
        scan_lo, scan_hi = -12.0, 12.0

    # --- Domain edges ---
    raw_edges = _extract_guard_roots(expr_str, var, angle_mode)
    raw_edges.extend(_scan_domain_edges(f, scan_lo, scan_hi))
    if is_trig:
        raw_edges = [(v, s) for (v, s) in raw_edges if scan_lo - 1e-4 <= v <= scan_hi + 1e-4]
    B = _merge_pts(raw_edges, tol=1e-3)

    def _test_pt(pts_list, j):
        k = len(pts_list)
        if win_str is not None:
            a = pts_list[j - 1][0] if j > 0 else scan_lo
            b = pts_list[j][0] if j < k else scan_hi
            return a + 0.47 * (b - a)
        if k == 0:
            return 0.37
        if j == 0:
            return pts_list[0][0] - 1.0 - 0.5 * abs(pts_list[0][0])
        if j == k:
            return pts_list[-1][0] + 1.0 + 0.5 * abs(pts_list[-1][0])
        return pts_list[j - 1][0] + 0.47 * (pts_list[j][0] - pts_list[j - 1][0])

    # Domain chart: 1 = defined, 0 = undefined
    sd = []
    for j in range(len(B) + 1):
        t = _test_pt(B, j)
        sd.append(1 if f(t) is not None else 0)
    dp = [f(p[0]) is not None for p in B]

    if not any(sd):
        return {'ok': False, 'error': 'No real values', 'rows': []}

    all_defined = all(sd) and all(dp)
    only_holes = all(sd) and any(not d for d in dp)
    if all_defined:
        domain_str = 'all real numbers'
    elif only_holes and win_str is None:
        holes_s = [var + ' != ' + B[i][1] for i in range(len(B)) if not dp[i]]
        domain_str = ', '.join(holes_s)
    else:
        domain_str = _format_intervals(B, sd, dp, 1, var=var, closed=True, win=win_str)

    # --- Intercepts ---
    key_points = []
    yint_val = f(0.0) if (win_str is None or (scan_lo <= 0.0 <= scan_hi)) else None
    if yint_val is not None:
        ys_str = _snap_exact(yint_val)
        yint_str = '(0, %s)' % ys_str
        key_points.append({'kind': 'yint', 'x': 0.0, 'y': yint_val, 'x_str': '0', 'y_str': ys_str})
    else:
        yint_str = 'none'

    raw_zeros = _cas_solve_roots(expr_str, var, angle_mode)
    raw_zeros.extend(_scan_roots(f, scan_lo, scan_hi))
    if is_trig:
        raw_zeros = [(v, s) for (v, s) in raw_zeros if scan_lo - 1e-4 <= v <= scan_hi + 1e-4]
    Z = _merge_pts(raw_zeros, tol=1e-3)
    xints = []
    for zv, zs in Z:
        yz = f(zv)
        if yz is not None and abs(yz) < 1e-2:
            xints.append('(%s, 0)' % zs)
            key_points.append({'kind': 'zero', 'x': zv, 'y': 0.0, 'x_str': zs, 'y_str': '0'})

    # --- Symmetry ---
    ev_flag, od_flag, both_cnt = True, True, 0
    for ts in (0.37, 1.29, 2.13, 0.61, 3.7):
        a, b = f(ts), f(-ts)
        if (a is None) != (b is None):
            ev_flag = od_flag = False
            both_cnt = 1
            break
        if a is None:
            continue
        both_cnt += 1
        tol = 1e-4 * (1.0 + abs(a))
        if abs(a - b) > tol:
            ev_flag = False
        if abs(a + b) > tol:
            od_flag = False
    if both_cnt == 0:
        sym_str = 'Neither'
    elif ev_flag:
        sym_str = 'Even (symmetric about y-axis)'
    elif od_flag:
        sym_str = 'Odd (symmetric about origin)'
    else:
        sym_str = 'Neither even nor odd'

    # --- Asymptotes & Holes ---
    va_list = []
    hole_list = []
    for i, (bv, bs) in enumerate(B):
        if dp[i]:
            continue
        l_def = sd[i] == 1
        r_def = sd[i + 1] == 1
        if not l_def and not r_def:
            continue
        eps = 1e-5
        yl1 = f(bv - eps) if l_def else None
        yl2 = f(bv - eps * 0.1) if l_def else None
        yr1 = f(bv + eps) if r_def else None
        yr2 = f(bv + eps * 0.1) if r_def else None
        is_va = False
        if yl1 is not None and yl2 is not None and abs(yl2) > 50.0 and abs(yl2) > 2.0 * abs(yl1):
            is_va = True
        if yr1 is not None and yr2 is not None and abs(yr2) > 50.0 and abs(yr2) > 2.0 * abs(yr1):
            is_va = True
        if is_va:
            va_list.append('%s = %s' % (var, bs))
        elif yl2 is not None and yr2 is not None and abs(yl2 - yr2) < 1e-2 * (1.0 + abs(yl2)):
            hv = 0.5 * (yl2 + yr2)
            hole_list.append('(%s, %s)' % (bs, _snap_exact(hv)))

    ha_list = []
    slant_list = []
    if win_str is None:
        for sgn, tag in ((1.0, 'x -> oo'), (-1.0, 'x -> -oo')):
            if (sgn > 0 and sd[-1] == 0) or (sgn < 0 and sd[0] == 0):
                continue
            y1 = f(sgn * 1e4)
            y2 = f(sgn * 1e5)
            y3 = f(sgn * 1e6)
            if y1 is not None and y2 is not None and y3 is not None:
                if abs(y3 - y2) < 1e-3 * (1.0 + abs(y3)) and abs(y2 - y1) < 1e-2 * (1.0 + abs(y2)) and abs(y3) < 1e7:
                    eq_s = 'y = ' + _snap_exact(y3)
                    if eq_s not in ha_list:
                        ha_list.append(eq_s)
                    continue
                # Slant asymptote y = m*x + b
                m1 = y1 / (sgn * 1e4)
                m2 = y2 / (sgn * 1e5)
                m3 = y3 / (sgn * 1e6)
                if abs(m3) > 1e-4 and abs(m3 - m2) < 1e-3 * (1.0 + abs(m3)) and abs(m2 - m1) < 1e-2 * (1.0 + abs(m2)):
                    b2 = y2 - m3 * (sgn * 1e5)
                    b3 = y3 - m3 * (sgn * 1e6)
                    if abs(b3 - b2) < 1e-2 * (1.0 + abs(b3)) and abs(b3) < 1e6:
                        # Exclude functions that are already linear themselves
                        r1 = f(sgn * 37.3)
                        r2 = f(sgn * 91.7)
                        if r1 is not None and r2 is not None:
                            if abs(r1 - (m3 * sgn * 37.3 + b3)) > 1e-4 or abs(r2 - (m3 * sgn * 91.7 + b3)) > 1e-4:
                                eq_s = 'y = ' + _poly_rhs_str([m3, b3])
                                if eq_s not in slant_list:
                                    slant_list.append(eq_s)

    # --- 1st Derivative: Critical Numbers, Monotonicity, Extrema ---
    d1_str = _cas_diff(expr_str, var, 1, angle_mode)
    if d1_str is not None:
        d1_fn = _make_evaluator(d1_str, var, angle_mode)
        raw_crit = _cas_solve_roots(d1_str, var, angle_mode)
    else:
        d1_fn = lambda xv: _num_derivative(f, xv, 1)
        raw_crit = []
    raw_crit.extend(_scan_roots(d1_fn, scan_lo, scan_hi))
    if is_trig:
        raw_crit = [(v, s) for (v, s) in raw_crit if scan_lo - 1e-4 <= v <= scan_hi + 1e-4]
    crit_all = _merge_pts(raw_crit, tol=1e-3)
    # Keep only critical points strictly inside domain
    crit_pts = []
    for cv, cs in crit_all:
        if f(cv) is not None and f(cv - 1e-4) is not None and f(cv + 1e-4) is not None:
            crit_pts.append((cv, cs))

    Q1 = _merge_pts(list(B) + list(crit_pts), tol=1e-3)
    s1 = []
    for j in range(len(Q1) + 1):
        t = _test_pt(Q1, j)
        if f(t) is None:
            s1.append(2)
        else:
            dv = d1_fn(t)
            if dv is None:
                s1.append(2)
            elif dv > 1e-7:
                s1.append(1)
            elif dv < -1e-7:
                s1.append(-1)
            else:
                s1.append(0)
    qp1 = [f(p[0]) is not None for p in Q1]
    inc_str = _format_intervals(Q1, s1, qp1, 1, var=var, closed=False, win=win_str)
    dec_str = _format_intervals(Q1, s1, qp1, -1, var=var, closed=False, win=win_str)

    local_max = []
    local_min = []
    for i, (qv, qs) in enumerate(Q1):
        if not qp1[i]:
            continue
        if is_trig and per_info is not None and qv >= whi - 1e-3:
            continue
        sl = s1[i]
        sr = s1[i + 1]
        if sl == 1 and sr == -1:
            yv = f(qv)
            ys = _snap_exact(yv)
            local_max.append('(%s, %s)' % (qs, ys))
            key_points.append({'kind': 'max', 'x': qv, 'y': yv, 'x_str': qs, 'y_str': ys})
        elif sl == -1 and sr == 1:
            yv = f(qv)
            ys = _snap_exact(yv)
            local_min.append('(%s, %s)' % (qs, ys))
            key_points.append({'kind': 'min', 'x': qv, 'y': yv, 'x_str': qs, 'y_str': ys})

    # --- 2nd Derivative: Concavity & Inflection Points ---
    d2_str = _cas_diff(expr_str, var, 2, angle_mode)
    if d2_str is not None:
        d2_fn = _make_evaluator(d2_str, var, angle_mode)
        raw_inf = _cas_solve_roots(d2_str, var, angle_mode)
    else:
        d2_fn = lambda xv: _num_derivative(f, xv, 2)
        raw_inf = []
    raw_inf.extend(_scan_roots(d2_fn, scan_lo, scan_hi))
    if is_trig:
        raw_inf = [(v, s) for (v, s) in raw_inf if scan_lo - 1e-4 <= v <= scan_hi + 1e-4]
    inf_all = _merge_pts(raw_inf, tol=1e-3)
    inf_cands = []
    for iv, is_ in inf_all:
        if f(iv) is not None and f(iv - 1e-4) is not None and f(iv + 1e-4) is not None:
            inf_cands.append((iv, is_))

    Q2 = _merge_pts(list(B) + list(inf_cands), tol=1e-3)
    s2 = []
    for j in range(len(Q2) + 1):
        t = _test_pt(Q2, j)
        if f(t) is None:
            s2.append(2)
        else:
            dv2 = d2_fn(t)
            if dv2 is None:
                s2.append(2)
            elif dv2 > 1e-6:
                s2.append(1)
            elif dv2 < -1e-6:
                s2.append(-1)
            else:
                s2.append(0)
    qp2 = [f(p[0]) is not None and d1_fn(p[0]) is not None for p in Q2]
    cup_str = _format_intervals(Q2, s2, qp2, 1, var=var, closed=False, win=win_str)
    cdown_str = _format_intervals(Q2, s2, qp2, -1, var=var, closed=False, win=win_str)

    inflections = []
    for i, (qv, qs) in enumerate(Q2):
        if f(qv) is None:
            continue
        if is_trig and per_info is not None and qv >= whi - 1e-3:
            continue
        sl, sr = s2[i], s2[i + 1]
        if (sl == 1 and sr == -1) or (sl == -1 and sr == 1):
            yv = f(qv)
            ys = _snap_exact(yv)
            inflections.append('(%s, %s)' % (qs, ys))
            key_points.append({'kind': 'inflection', 'x': qv, 'y': yv, 'x_str': qs, 'y_str': ys})

    # --- Assemble rows: [(label, val_str, val_2d), ...] ---
    rows = []
    def _add_row(label, val_str, as_math=True):
        rows.append((label, val_str, _spec2d(val_str) if as_math else ('sym', val_str)))

    _add_row('Function', 'f(%s) = %s' % (var, expr_str), True)
    if per_info is not None:
        _add_row('Period', per_info[1], True)
    _add_row('Domain', domain_str, domain_str != 'all real numbers')
    _add_row('Symmetry', sym_str, False)
    _add_row('y-intercept', yint_str, yint_str != 'none')
    xint_str = ', '.join(xints) if xints else 'none'
    _add_row('x-intercepts', xint_str, bool(xints))

    asym_parts = []
    if va_list:
        _add_row('Vertical asymptote', ', '.join(va_list), True)
        asym_parts.extend(va_list)
    if ha_list:
        _add_row('Horizontal asymptote', ', '.join(ha_list), True)
        asym_parts.extend(ha_list)
    if slant_list:
        _add_row('Slant asymptote', ', '.join(slant_list), True)
        asym_parts.extend(slant_list)
    if hole_list:
        _add_row('Hole', ', '.join(hole_list), True)
        asym_parts.extend(hole_list)
    if not asym_parts:
        _add_row('Asymptotes', 'none', False)

    if d1_str is not None:
        _add_row("f'(%s)" % var, d1_str, True)
    crit_str = ', '.join([var + ' = ' + c[1] for c in crit_pts]) if crit_pts else 'none'
    _add_row('Critical numbers', crit_str, bool(crit_pts))
    _add_row('Increasing', inc_str, inc_str not in ('none', 'all real numbers'))
    _add_row('Decreasing', dec_str, dec_str not in ('none', 'all real numbers'))
    _add_row('Local max', ', '.join(local_max) if local_max else 'none', bool(local_max))
    _add_row('Local min', ', '.join(local_min) if local_min else 'none', bool(local_min))
    if d2_str is not None:
        _add_row("f''(%s)" % var, d2_str, True)
    _add_row('Concave up', cup_str, cup_str not in ('none', 'all real numbers'))
    _add_row('Concave down', cdown_str, cdown_str not in ('none', 'all real numbers'))
    _add_row('Inflection points', ', '.join(inflections) if inflections else 'none', bool(inflections))

    return {
        'ok': True,
        'expr_str': expr_str,
        'var': var,
        'domain': domain_str,
        'symmetry': sym_str,
        'intercepts': {'x': xints, 'y': None if yint_str == 'none' else yint_str},
        'asymptotes': {
            'vertical': va_list,
            'horizontal': ha_list,
            'slant': slant_list,
            'holes': hole_list,
        },
        'deriv1': d1_str,
        'critical': [c[1] for c in crit_pts],
        'monotonicity': {'increasing': inc_str, 'decreasing': dec_str},
        'extrema': {'max': local_max, 'min': local_min},
        'deriv2': d2_str,
        'concavity': {'up': cup_str, 'down': cdown_str},
        'inflections': inflections,
        'key_points': key_points,
        'rows': rows,
    }


def _register_cmds():
    _, fecas = _get_cas()
    if fecas is not None and hasattr(fecas, 'register_pack_cmd'):
        def _cmd_analyze(args, env=None, angle_mode='rad'):
            txt = args[0] if isinstance(args, (list, tuple)) and args else str(args)
            res = analyze_func(txt, angle_mode=angle_mode)
            if not res.get('ok'):
                return {'ok': False, 'error': res.get('error', 'analyze failed')}
            summary = 'Domain: %s | Max: %s | Min: %s' % (
                res['domain'],
                ', '.join(res['extrema']['max']) or 'none',
                ', '.join(res['extrema']['min']) or 'none',
            )
            return {'ok': True, 'exact': summary, 'approx': None, 'spec2d': ('sym', summary), 'analyze': res}
        try:
            fecas.register_pack_cmd('analyze', _cmd_analyze)
        except Exception:
            pass


_register_cmds()
