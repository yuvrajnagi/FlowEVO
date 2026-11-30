# fepksr.py - FlowEvo Series & Sequences Pack
# CircuitPython / TI-Python compatible (stdlib: math, sys only)

import math
import sys

_PI = math.pi
_E = math.e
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
    except Exception:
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


def _fact(n):
    n = int(round(n))
    if n < 0:
        return float('nan')
    if n > 170:
        return _INF
    r = 1.0
    for i in range(2, n + 1):
        r *= i
    return r


def _fmt_num(v, sig=6):
    if v is None:
        return 'undef'
    if isinstance(v, int):
        return str(v)
    if math.isnan(v):
        return 'undef'
    if math.isinf(v):
        return 'oo' if v > 0 else '-oo'
    if abs(v) < 1e-11:
        return '0'
    iv = round(v)
    if abs(v - iv) < 1e-9 and abs(iv) < 1000000000:
        return str(int(iv))
    for q in range(2, 37):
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
        if ch in '([{':
            depth += 1
        elif ch in ')]}':
            depth -= 1
        elif depth == 0 and ch == sep:
            parts.append(s[last:i].strip())
            last = i + 1
    parts.append(s[last:].strip())
    return parts


def _preprocess_expr(expr_str):
    """Convert factorial '!' and '^' and implicit multiplication into Python eval syntax."""
    s = str(expr_str).strip()
    s = s.replace('\u2212', '-').replace('\u03c0', 'pi').replace('\u221e', 'oo')
    # Convert postfix '!' into _F(...)
    while '!' in s:
        idx = s.find('!')
        if idx == 0:
            break
        if s[idx - 1] == ')':
            d = 1
            j = idx - 2
            while j >= 0 and d > 0:
                if s[j] == ')':
                    d += 1
                elif s[j] == '(':
                    d -= 1
                j -= 1
            start = j + 1
            arg = s[start:idx]
            s = s[:start] + '_F' + arg + s[idx + 1:]
        else:
            j = idx - 1
            while j >= 0 and (s[j].isalnum() or s[j] == '_'):
                j -= 1
            start = j + 1
            arg = s[start:idx]
            s = s[:start] + '_F(' + arg + ')' + s[idx + 1:]
    # Insert implicit multiplication
    out = []
    n = len(s)
    for i, ch in enumerate(s):
        out.append(ch)
        if i + 1 < n:
            nxt = s[i + 1]
            if (ch.isdigit() or ch == ')') and (nxt.isalpha() or nxt == '(' or nxt == '_'):
                if not (ch.isdigit() and nxt in ('e', 'E') and i + 2 < n and (s[i + 2].isdigit() or s[i + 2] in '+-')):
                    out.append('*')
            elif ch == ')' and nxt.isdigit():
                out.append('*')
    return ''.join(out).replace('^', '**')


def _compile_seq_fn(expr_str, vars_names=('n',)):
    code_str = _preprocess_expr(expr_str)
    try:
        code_obj = compile(code_str, '<ser>', 'eval')
    except Exception:
        return None
    ns = {
        '__builtins__': {},
        'pi': _PI, 'e': _E, '_F': _fact, 'factorial': _fact,
        'sin': math.sin, 'cos': math.cos, 'tan': math.tan,
        'asin': math.asin, 'acos': math.acos, 'atan': math.atan,
        'arcsin': math.asin, 'arccos': math.acos, 'arctan': math.atan,
        'sqrt': math.sqrt, 'abs': abs, 'exp': math.exp,
        'ln': math.log, 'log': lambda u, b=10.0: math.log(u) / math.log(b),
    }

    def ev(val_map):
        for k, v in val_map.items():
            if isinstance(v, int) or (isinstance(v, float) and v == int(v) and abs(v) < 1e12):
                ns[k] = int(v)
            else:
                ns[k] = float(v)
        try:
            r = eval(code_obj, ns, {})
            if isinstance(r, complex):
                if abs(r.imag) < 1e-9:
                    r = r.real
                else:
                    return None
            r = float(r)
            if math.isnan(r):
                return None
            return r
        except OverflowError:
            return _INF
        except Exception:
            return None

    return ev


def _step(rule, text, before_str, after_str, substeps=None):
    return {
        'rule': rule,
        'text': text,
        'before_2d': _spec2d(before_str) if before_str is not None else None,
        'after_2d': _spec2d(after_str),
        'expr_str': after_str,
        'substeps': substeps if substeps else [],
    }


def _sub_var(expr_str, var, repl):
    """Safely replace standalone identifier `var` with `repl`."""
    s = str(expr_str)
    out = []
    i = 0
    n = len(s)
    vl = len(var)
    while i < n:
        if s.startswith(var, i):
            l_ok = (i == 0) or not (s[i - 1].isalnum() or s[i - 1] == '_')
            r_ok = (i + vl == n) or not (s[i + vl].isalnum() or s[i + vl] == '_')
            if l_ok and r_ok:
                out.append('(' + str(repl) + ')')
                i += vl
                continue
        out.append(s[i])
        i += 1
    return ''.join(out)


def _lim_inf_num(fn, var='n', start=1):
    """Estimate lim_{n->oo} f(n): returns ('finite', val), ('inf', +1/-1), or ('dne', None)."""
    ns = (20, 40, 80, 160, 400, 1000)
    vals = []
    for k in ns:
        v = fn({var: max(start, k)})
        if v is None:
            continue
        if math.isinf(v):
            return ('inf', 1 if v > 0 else -1)
        vals.append(v)
    if len(vals) < 3:
        # Try smaller n (e.g. n! overflows past n=170)
        vals2 = []
        for k in (5, 10, 15, 25, 40, 60, 100):
            v = fn({var: max(start, k)})
            if v is not None and not math.isinf(v):
                vals2.append(v)
        vals = vals2
    if len(vals) < 3:
        return ('inf', 1)
    # Check rapid decay to 0
    if abs(vals[-1]) < 1e-10 and abs(vals[-2]) < 1e-8:
        return ('finite', 0.0)
    # Check oscillation (consecutive signs flipping without shrinking toward 0)
    v_even = fn({var: 100})
    v_odd = fn({var: 101})
    if v_even is not None and v_odd is not None and not math.isinf(v_even) and not math.isinf(v_odd):
        if abs(v_even - v_odd) > 1e-3 * (1.0 + abs(v_even) + abs(v_odd)) and abs(v_even) > 1e-4:
            # Verify whether magnitude is decaying toward 0 (e.g. (-1)^n / n, (-1)^n / ln(n))
            v_e2 = fn({var: 1000})
            v_e3 = fn({var: 10000})
            if v_e2 is not None and v_e3 is not None and not math.isinf(v_e3):
                if abs(v_e3) < abs(v_e2) < abs(v_even) and abs(v_e3) < 0.9 * abs(v_e2):
                    return ('finite', 0.0)
                if abs(v_e3) < 1e-4:
                    return ('finite', 0.0)
            return ('dne', None)
    # Check unbounded growth
    if abs(vals[-1]) > 1e8 and abs(vals[-1]) > 2.0 * abs(vals[-2]):
        return ('inf', 1 if vals[-1] > 0 else -1)
    # Check convergence to finite limit (with Richardson extrapolation for 1/n tails)
    if abs(vals[-1]) < 0.05 and abs(vals[-1]) < abs(vals[-2]) < abs(vals[-3]):
        vb1 = fn({var: 100000})
        vb2 = fn({var: 10000000})
        if vb1 is not None and vb2 is not None and not math.isinf(vb2):
            if abs(vb2) < 0.8 * abs(vb1) and abs(vb2) < 0.15:
                return ('finite', 0.0)
            if abs(vb2 - vb1) < 1e-5 * (1.0 + abs(vb2)):
                return ('finite', 0.0 if abs(vb2) < 1e-6 else vb2)
    if abs(vals[-1] - vals[-2]) < 1e-2 * (1.0 + abs(vals[-1])):
        # Try very large n for cleaner limit if safe
        vbig = fn({var: 1000000})
        if vbig is not None and not math.isinf(vbig) and abs(vbig - vals[-1]) < 0.05 * (1.0 + abs(vbig)):
            ext = vbig
        else:
            v1 = fn({var: 400})
            v2 = fn({var: 1000})
            if v1 is not None and v2 is not None and not math.isinf(v1) and not math.isinf(v2):
                ext = (1000.0 * v2 - 400.0 * v1) / 600.0
            else:
                ext = vals[-1]
        if abs(ext) < 1e-5:
            return ('finite', 0.0)
        for q in range(1, 25):
            p = round(ext * q)
            if abs(ext - p / q) < 1e-4 * (1.0 + abs(ext)):
                return ('finite', p / q)
        return ('finite', ext)
    if abs(vals[-1]) > abs(vals[-2]) > abs(vals[-3]) and abs(vals[-1]) > 10.0:
        return ('inf', 1 if vals[-1] > 0 else -1)
    return ('dne', None)


# =========================================================================
# 1. CONVERGENCE TESTS
# =========================================================================

def convergence_test(term_expr, var='n', start=1, end=None):
    """Run FlowCE 3.0 textbook convergence tests on sum(term_expr, var, start, oo)."""
    t_str = str(term_expr).strip()
    start_i = int(round(float(start)))
    # Finite sum shortcut
    if end is not None and str(end).strip().lower() not in ('oo', 'inf', '+oo', 'infinity', '\u221e'):
        end_i = int(round(float(end)))
        fn = _compile_seq_fn(t_str, (var,))
        if fn is None:
            return {'ok': False, 'has_steps': False, 'error': 'Invalid term'}
        if end_i - start_i <= 200:
            tot = 0.0
            preview = []
            for k in range(start_i, end_i + 1):
                vk = fn({var: k})
                if vk is None:
                    return {'ok': False, 'has_steps': False, 'error': 'Undefined term at %s=%d' % (var, k)}
                tot += vk
                if len(preview) < 4:
                    preview.append(_fmt_num(vk))
            ans = _fmt_num(tot)
            dots = ' + ...' if (end_i - start_i + 1) > 4 else ''
            prob = 'sum(%s, %s, %d, %d)' % (t_str, var, start_i, end_i)
            steps = [
                _step('Expand finite sum', 'Substitute %s = %d..%d' % (var, start_i, end_i), prob, ' + '.join(preview) + dots),
                _step('Add terms', 'Compute exact sum', None, ans),
            ]
            return {
                'ok': True, 'has_steps': True, 'converges': True, 'verdict': 'converges',
                'test': 'Finite Sum', 'sum_str': ans, 'title': 'Finite Sum',
                'problem_2d': _spec2d(prob), 'answer_2d': _spec2d(ans), 'answer_str': ans,
                'steps': steps, 'methods': ['Direct Summation'], 'method_idx': 0,
            }

    prob = 'sum(%s, %s, %d, oo)' % (t_str, var, start_i)
    steps = []
    # Normalize cos(n*pi) -> (-1)^n
    norm_t = t_str
    if 'cos(' in norm_t and 'pi' in norm_t:
        for pat in ('cos(%s*pi)' % var, 'cos(pi*%s)' % var, 'cos(%spi)' % var):
            if pat in norm_t.replace(' ', ''):
                norm_t = norm_t.replace(' ', '').replace(pat, '(-1)^%s' % var)
                steps.append(_step('Rewrite alternating trig factor', 'cos(%s*pi) = (-1)^%s' % (var, var), t_str, norm_t))
                break

    fn = _compile_seq_fn(norm_t, (var,))
    if fn is None:
        return {'ok': False, 'has_steps': False, 'error': 'Could not parse series term', 'steps': []}

    # --- 1) GEOMETRIC SERIES TEST ---
    ratios = []
    for k in range(max(start_i, 1), max(start_i, 1) + 6):
        ak = fn({var: k})
        ak1 = fn({var: k + 1})
        if ak is None or ak1 is None or abs(ak) < 1e-15 or math.isinf(ak) or math.isinf(ak1):
            ratios = []
            break
        ratios.append(ak1 / ak)
    if len(ratios) >= 5 and all(abs(r - ratios[0]) < 1e-7 * (1.0 + abs(ratios[0])) for r in ratios[1:]):
        r = ratios[0]
        rs = _fmt_num(r)
        a0 = fn({var: start_i})
        a0s = _fmt_num(a0)
        steps.append(_step('Ratio of consecutive terms', 'Constant ratio r = a_(%s+1) / a_%s' % (var, var), None, 'r = ' + rs))
        if abs(r) < 1.0 - 1e-12:
            total = a0 / (1.0 - r)
            ts = _fmt_num(total)
            steps.append(_step('Geometric series converges', '|r| = %s < 1, so sum = a_%d / (1 - r)' % (_fmt_num(abs(r)), start_i), None, '(%s)/(1 - (%s)) = %s' % (a0s, rs, ts)))
            return {
                'ok': True, 'has_steps': True, 'converges': True, 'verdict': 'converges',
                'test': 'Geometric Series Test', 'sum_str': ts, 'title': 'Geometric Series',
                'problem_2d': _spec2d(prob), 'answer_2d': _spec2d(ts), 'answer_str': ts,
                'steps': steps, 'methods': ['Geometric Series'], 'method_idx': 0,
            }
        else:
            steps.append(_step('Geometric series diverges', '|r| = %s >= 1, so the series diverges' % _fmt_num(abs(r)), None, 'diverges'))
            return {
                'ok': True, 'has_steps': True, 'converges': False, 'verdict': 'diverges',
                'test': 'Geometric Series Test', 'sum_str': None, 'title': 'Geometric Series',
                'problem_2d': _spec2d(prob), 'answer_2d': ('sym', 'diverges'), 'answer_str': 'diverges',
                'steps': steps, 'methods': ['Geometric Series'], 'method_idx': 0,
            }

    # --- 2) P-SERIES TEST: c / n^p ---
    a2 = fn({var: max(start_i + 1, 2)})
    a4 = fn({var: max(start_i + 1, 2) * 2})
    if a2 is not None and a4 is not None and a2 * a4 > 0 and not math.isinf(a2):
        p_est = math.log(abs(a2 / a4)) / math.log(2.0)
        if p_est > -10.0 and p_est < 10.0:
            # Verify c = a_n * n^p is constant
            cs = []
            for k in (2, 3, 5, 7, 11):
                nk = max(start_i, k)
                ak = fn({var: nk})
                if ak is None or math.isinf(ak):
                    cs = []
                    break
                cs.append(ak * (nk ** p_est))
            if len(cs) >= 4 and all(abs(c - cs[0]) < 1e-6 * (1.0 + abs(cs[0])) for c in cs[1:]):
                c0 = cs[0]
                ps = _fmt_num(p_est)
                c0s = _fmt_num(c0)
                if p_est > 1.0 + 1e-7:
                    sum_exact = None
                    if abs(p_est - 2.0) < 1e-6:
                        # Basel problem sum_{n=1}^oo 1/n^2 = pi^2/6
                        sub_head = sum(1.0 / (j * j) for j in range(1, start_i))
                        if start_i == 1:
                            sum_exact = 'pi^2/6' if abs(c0 - 1.0) < 1e-9 else ('(%s)*pi^2/6' % c0s)
                        else:
                            sum_exact = 'pi^2/6 - %s' % _fmt_num(sub_head)
                    elif abs(p_est - 4.0) < 1e-6 and start_i == 1 and abs(c0 - 1.0) < 1e-9:
                        sum_exact = 'pi^4/90'
                    steps.append(_step('p-Series Test', 'Recognize c/%s^p with p = %s > 1' % (var, ps), prob, 'p = %s > 1 -> converges' % ps))
                    ans = sum_exact if sum_exact is not None else 'converges'
                    if sum_exact is not None:
                        steps.append(_step('Exact value (Euler/Basel)', 'Known exact zeta(%s) value' % ps, prob, sum_exact))
                    return {
                        'ok': True, 'has_steps': True, 'converges': True, 'verdict': 'converges',
                        'test': 'p-Series Test', 'sum_str': sum_exact, 'title': 'p-Series',
                        'problem_2d': _spec2d(prob), 'answer_2d': _spec2d(ans), 'answer_str': ans,
                        'steps': steps, 'methods': ['p-Series Test'], 'method_idx': 0,
                    }
                else:
                    note = ' (harmonic series)' if abs(p_est - 1.0) < 1e-6 else ''
                    steps.append(_step('p-Series Test', 'Recognize c/%s^p with p = %s <= 1%s' % (var, ps, note), prob, 'p = %s <= 1 -> diverges' % ps))
                    return {
                        'ok': True, 'has_steps': True, 'converges': False, 'verdict': 'diverges',
                        'test': 'p-Series Test', 'sum_str': None, 'title': 'p-Series',
                        'problem_2d': _spec2d(prob), 'answer_2d': ('sym', 'diverges'), 'answer_str': 'diverges',
                        'steps': steps, 'methods': ['p-Series Test'], 'method_idx': 0,
                    }

    # --- 3) DIVERGENCE TEST (nth-term test) ---
    l_kind, l_val = _lim_inf_num(fn, var, start_i)
    if l_kind == 'inf' or l_kind == 'dne' or (l_kind == 'finite' and abs(l_val) > 1e-5):
        l_str = 'oo' if (l_kind == 'inf' and l_val > 0) else ('-oo' if l_kind == 'inf' else ('DNE' if l_kind == 'dne' else _fmt_num(l_val)))
        steps.append(_step('Test for Divergence', 'Compute lim_{%s->oo} a_%s; since limit != 0, series diverges' % (var, var), 'lim(%s, %s, oo)' % (norm_t, var), l_str + ' != 0 -> diverges'))
        return {
            'ok': True, 'has_steps': True, 'converges': False, 'verdict': 'diverges',
            'test': 'Test for Divergence', 'sum_str': None, 'title': 'Test for Divergence',
            'problem_2d': _spec2d(prob), 'answer_2d': ('sym', 'diverges'), 'answer_str': 'diverges',
            'steps': steps, 'methods': ['Divergence Test'], 'method_idx': 0,
        }

    # --- 4) TELESCOPING SERIES: c / (n*(n+k)) or 1/((a*n+b)*(a*n+b+a)) ---
    for shift in (1, 2, 3):
        # Check if a_n == c * (1/n - 1/(n+shift))
        c_list = []
        for k in range(max(start_i, 1), max(start_i, 1) + 5):
            ak = fn({var: k})
            ref = 1.0 / k - 1.0 / (k + shift)
            if ak is None or abs(ref) < 1e-12:
                c_list = []
                break
            c_list.append(ak / ref)
        if len(c_list) == 5 and all(abs(c - c_list[0]) < 1e-7 * (1.0 + abs(c_list[0])) for c in c_list[1:]):
            c0 = c_list[0]
            c0s = _fmt_num(c0)
            pf = '%s*(1/%s - 1/(%s+%d))' % (c0s, var, var, shift) if c0s != '1' else '1/%s - 1/(%s+%d)' % (var, var, shift)
            head_sum = sum(1.0 / (start_i + j) for j in range(shift))
            tot = c0 * head_sum
            ts = _fmt_num(tot)
            head_terms = ' + '.join('1/%d' % (start_i + j) for j in range(shift))
            tail_terms = ' - '.join('1/(N+%d)' % (j + 1) for j in range(shift))
            sn_s = ('%s*(%s - %s)' % (c0s, head_terms, tail_terms)) if c0s != '1' else ('%s - %s' % (head_terms, tail_terms))
            steps.append(_step('Partial fractions', 'Rewrite as a telescoping difference', norm_t, pf))
            steps.append(_step('Partial sum S_N', 'Middle terms cancel', 'sum(%s, %s, %d, N)' % (pf, var, start_i), 'S_N = ' + sn_s))
            steps.append(_step('Take limit as N -> oo', 'Remaining tail terms go to 0', 'lim(S_N, N, oo)', ts))
            return {
                'ok': True, 'has_steps': True, 'converges': True, 'verdict': 'converges',
                'test': 'Telescoping Series', 'sum_str': ts, 'title': 'Telescoping Series',
                'problem_2d': _spec2d(prob), 'answer_2d': _spec2d(ts), 'answer_str': ts,
                'steps': steps, 'methods': ['Telescoping Partial Sums'], 'method_idx': 0,
            }

    # --- 5) ALTERNATING SERIES TEST ---
    signs_alt = True
    b_vals = []
    for k in range(start_i + 2, start_i + 12):
        ak = fn({var: k})
        ak1 = fn({var: k + 1})
        if ak is None or ak1 is None or ak * ak1 >= 0:
            signs_alt = False
            break
        b_vals.append(abs(ak))
    if signs_alt and len(b_vals) >= 8:
        decreasing = all(b_vals[i] > b_vals[i + 1] for i in range(len(b_vals) - 1))
        if decreasing:
            # Check absolute convergence via p-estimate or ratio
            abs_conv = _quick_abs_converges(fn, var, start_i)
            verdict_s = 'converges (absolutely)' if abs_conv else 'converges (conditionally)'
            steps.append(_step('Alternating Series Test', 'Signs alternate and b_%s = |a_%s| is decreasing' % (var, var), prob, 'b_(%s+1) < b_%s' % (var, var)))
            steps.append(_step('Limit of term magnitudes', 'lim_{%s->oo} b_%s = 0, so the series converges' % (var, var), 'lim(|%s|, %s, oo)' % (norm_t, var), '0 -> ' + verdict_s))
            return {
                'ok': True, 'has_steps': True, 'converges': True, 'verdict': 'converges',
                'absolute': abs_conv,
                'test': 'Alternating Series Test', 'sum_str': None, 'title': 'Alternating Series Test',
                'problem_2d': _spec2d(prob), 'answer_2d': ('sym', verdict_s), 'answer_str': verdict_s,
                'steps': steps, 'methods': ['Alternating Series Test'], 'method_idx': 0,
            }

    # --- 6) ROOT TEST: when ^n appears with n in base and no factorial ---
    if '!' not in norm_t and (('^' + var in norm_t.replace(' ', '')) or ('^(' + var in norm_t.replace(' ', ''))):
        # Check if |a_n|^(1/n) approaches L != 1
        r_vals = []
        for k in (10, 25, 60, 120):
            ak = fn({var: k})
            if ak is None or abs(ak) <= 0 or math.isinf(ak):
                r_vals = []
                break
            r_vals.append(abs(ak) ** (1.0 / k))
        if len(r_vals) == 4:
            # Richardson extrapolation or steady value
            L = r_vals[-1]
            if abs(r_vals[-1] - r_vals[-2]) < 0.05 * (1.0 + abs(L)) and abs(L - 1.0) > 0.02:
                # Refine at larger n if safe
                a400 = fn({var: 400})
                if a400 is not None and abs(a400) > 0 and not math.isinf(a400):
                    L = abs(a400) ** (1.0 / 400.0)
                Ls = _fmt_num(L)
                conv = L < 1.0
                ver = 'converges' if conv else 'diverges'
                steps.append(_step('Root Test', 'Compute L = lim_{%s->oo} |a_%s|^(1/%s)' % (var, var, var), 'lim(|%s|^(1/%s), %s, oo)' % (norm_t, var, var), 'L = ' + Ls))
                steps.append(_step('Root Test conclusion', 'L %s 1 -> series %s' % ('<' if conv else '>', ver), None, ver))
                return {
                    'ok': True, 'has_steps': True, 'converges': conv, 'verdict': ver,
                    'test': 'Root Test', 'sum_str': None, 'title': 'Root Test',
                    'problem_2d': _spec2d(prob), 'answer_2d': ('sym', ver), 'answer_str': ver,
                    'steps': steps, 'methods': ['Root Test'], 'method_idx': 0,
                }

    # --- 7) RATIO TEST: lim |a_{n+1}/a_n| ---
    ratio_vals = []
    for k in (10, 20, 40, 80, 120):
        ak = fn({var: k})
        ak1 = fn({var: k + 1})
        if ak is None or ak1 is None or abs(ak) < 1e-300 or math.isinf(ak) or math.isinf(ak1):
            break
        ratio_vals.append((k, abs(ak1 / ak)))
    if len(ratio_vals) >= 3:
        k1, r1 = ratio_vals[-2]
        k2, r2 = ratio_vals[-1]
        if r2 > 5.0 and r2 > 1.3 * r1:
            steps.append(_step('Ratio Test', 'Compute L = lim_{%s->oo} |a_(%s+1)/a_%s|' % (var, var, var), None, 'L = oo'))
            steps.append(_step('Ratio Test conclusion', 'L = oo > 1 -> series diverges', None, 'diverges'))
            return {
                'ok': True, 'has_steps': True, 'converges': False, 'verdict': 'diverges',
                'test': 'Ratio Test', 'sum_str': None, 'title': 'Ratio Test',
                'problem_2d': _spec2d(prob), 'answer_2d': ('sym', 'diverges'), 'answer_str': 'diverges',
                'steps': steps, 'methods': ['Ratio Test'], 'method_idx': 0,
            }
        # Extrapolate 1/k
        L_ext = (k2 * r2 - k1 * r1) / (k2 - k1)
        if abs(L_ext) < 1e-3 and r2 < 0.15 and r2 < r1:
            L_ext = 0.0
        if abs(L_ext - 1.0) > 0.03 and abs(r2 - r1) < 0.25 * (1.0 + abs(r2)):
            Ls = _fmt_num(L_ext)
            conv = L_ext < 1.0
            ver = 'converges' if conv else 'diverges'
            steps.append(_step('Ratio Test', 'Compute L = lim_{%s->oo} |a_(%s+1) / a_%s|' % (var, var, var), None, 'L = ' + Ls))
            steps.append(_step('Ratio Test conclusion', 'L %s 1 -> series %s' % ('<' if conv else '>', ver), None, ver))
            return {
                'ok': True, 'has_steps': True, 'converges': conv, 'verdict': ver,
                'test': 'Ratio Test', 'sum_str': None, 'title': 'Ratio Test',
                'problem_2d': _spec2d(prob), 'answer_2d': ('sym', ver), 'answer_str': ver,
                'steps': steps, 'methods': ['Ratio Test'], 'method_idx': 0,
            }

    # --- 8) LIMIT COMPARISON TEST WITH p-SERIES 1/n^p ---
    a100 = fn({var: 100})
    a1000 = fn({var: 1000})
    a10000 = fn({var: 10000})
    if None not in (a100, a1000, a10000) and a100 > 0 and a1000 > 0 and a10000 > 0:
        p1 = math.log(a100 / a1000) / math.log(10.0)
        p2 = math.log(a1000 / a10000) / math.log(10.0)
        if abs(p2 - p1) < 0.02:
            # Snap p to nearby rational (half-integer or integer)
            p_snap = round(p2 * 2.0) / 2.0
            if abs(p2 - p_snap) < 0.02 and p_snap > 0:
                L1 = a1000 * (1000.0 ** p_snap)
                L2 = a10000 * (10000.0 ** p_snap)
                if L2 > 1e-6 and abs(L2 - L1) < 0.03 * L2:
                    ps = _fmt_num(p_snap)
                    Ls = _fmt_num(L2, 4)
                    bn = '1/%s' % var if ps == '1' else '1/%s^%s' % (var, ps)
                    conv = p_snap > 1.0
                    ver = 'converges' if conv else 'diverges'
                    steps.append(_step('Limit Comparison Test', 'Compare with p-series b_%s = %s (p = %s)' % (var, bn, ps), None, 'lim(a_%s / b_%s, %s, oo) = %s' % (var, var, var, Ls)))
                    steps.append(_step('Compare with p-series', '0 < L < oo and p = %s %s 1 -> series %s' % (ps, '>' if conv else '<=', ver), None, ver))
                    return {
                        'ok': True, 'has_steps': True, 'converges': conv, 'verdict': ver,
                        'test': 'Limit Comparison Test', 'sum_str': None, 'title': 'Limit Comparison Test',
                        'problem_2d': _spec2d(prob), 'answer_2d': ('sym', ver), 'answer_str': ver,
                        'steps': steps, 'methods': ['Limit Comparison Test'], 'method_idx': 0,
                    }

    # --- 9) INTEGRAL TEST (e.g. 1/(n*ln(n)), 1/(n*ln(n)^2), n*e^(-n^2)) ---
    pos_dec = True
    for k in range(max(start_i, 2) + 2, max(start_i, 2) + 8):
        ak, ak1 = fn({var: k}), fn({var: k + 1})
        if ak is None or ak1 is None or not (ak > ak1 > 0):
            pos_dec = False
            break
    if pos_dec:
        # Check Cauchy condensation test numerically: 2^k * a_{2^k}
        # Sum converges iff sum 2^k * a_{2^k} converges!
        c_terms = []
        for j in (4, 6, 8, 10, 12, 14):
            n_val = 2 ** j
            av = fn({var: n_val})
            if av is None or math.isinf(av) or av <= 0:
                c_terms = []
                break
            c_terms.append((j, n_val * av))
        if len(c_terms) >= 5:
            # Check if condensed term ~ 1/j^q (e.g. 1/(n*(ln n)^q))
            j1, t1 = c_terms[-3]
            j2, t2 = c_terms[-1]
            if t1 > 0 and t2 > 0:
                q_est = math.log(t1 / t2) / math.log(float(j2) / float(j1))
                int_s = 'integrate(%s, %s, %d, oo)' % (_sub_var(norm_t, var, 'x'), 'x', max(start_i, 2))
                if q_est > 1.15:
                    steps.append(_step('Integral Test', 'f(x) is positive, continuous, and decreasing', prob, int_s))
                    steps.append(_step('Evaluate improper integral', 'The improper integral converges to a finite value', int_s, 'converges'))
                    return {
                        'ok': True, 'has_steps': True, 'converges': True, 'verdict': 'converges',
                        'test': 'Integral Test', 'sum_str': None, 'title': 'Integral Test',
                        'problem_2d': _spec2d(prob), 'answer_2d': ('sym', 'converges'), 'answer_str': 'converges',
                        'steps': steps, 'methods': ['Integral Test'], 'method_idx': 0,
                    }
                elif q_est <= 1.05:
                    steps.append(_step('Integral Test', 'f(x) is positive, continuous, and decreasing', prob, int_s))
                    steps.append(_step('Evaluate improper integral', 'The improper integral diverges to oo', int_s, 'oo -> diverges'))
                    return {
                        'ok': True, 'has_steps': True, 'converges': False, 'verdict': 'diverges',
                        'test': 'Integral Test', 'sum_str': None, 'title': 'Integral Test',
                        'problem_2d': _spec2d(prob), 'answer_2d': ('sym', 'diverges'), 'answer_str': 'diverges',
                        'steps': steps, 'methods': ['Integral Test'], 'method_idx': 0,
                    }

    return {
        'ok': False, 'has_steps': False, 'converges': None, 'verdict': 'inconclusive',
        'test': 'Inconclusive', 'sum_str': None, 'steps': steps,
    }


def _quick_abs_converges(fn, var, start_i):
    a10 = fn({var: max(start_i, 10)})
    a11 = fn({var: max(start_i, 11)})
    a40 = fn({var: max(start_i, 40)})
    a41 = fn({var: max(start_i, 41)})
    if None not in (a10, a11, a40, a41) and abs(a40) > 0:
        r = abs(a41 / a40)
        if r < 0.92:
            return True
    a100 = fn({var: 100})
    a1000 = fn({var: 1000})
    if a100 is not None and a1000 is not None and abs(a100) > 0 and abs(a1000) > 0:
        p = math.log(abs(a100 / a1000)) / math.log(10.0)
        if p > 1.05:
            return True
        if p <= 1.02:
            return False
    return False


# =========================================================================
# 2. INTERVAL OF CONVERGENCE FOR POWER SERIES
# =========================================================================

def _find_power_center(fn, var, xvar):
    """Find center a where a_n(x) = 0 for all n >= 2 (e.g. (x-2)^n -> a=2, (2x-1)^n -> a=0.5)."""
    # Quick check common centers first
    for c in (0.0, 1.0, -1.0, 2.0, -2.0, 3.0, -3.0, 0.5, -0.5, 4.0, -4.0, 5.0, -5.0):
        v3 = fn({var: 3, xvar: c})
        v4 = fn({var: 4, xvar: c})
        if v3 is not None and v4 is not None and abs(v3) < 1e-12 and abs(v4) < 1e-12:
            return c
    # Bisection search on [-10, 10] using n=3 (odd power flips sign at center!)
    xs = [-10.0 + 20.0 * i / 80.0 for i in range(81)]
    for i in range(len(xs) - 1):
        y0 = fn({var: 3, xvar: xs[i]})
        y1 = fn({var: 3, xvar: xs[i + 1]})
        if y0 is not None and y1 is not None and y0 * y1 <= 0:
            lo, hi = xs[i], xs[i + 1]
            for _ in range(40):
                m = 0.5 * (lo + hi)
                ym = fn({var: 3, xvar: m})
                if ym is None:
                    break
                if (ym < 0) == (y0 < 0):
                    lo, y0 = m, ym
                else:
                    hi = m
            c = 0.5 * (lo + hi)
            if abs(fn({var: 4, xvar: c}) or 1.0) < 1e-8:
                return c
    return 0.0


def interval_of_convergence(term_expr, var='n', xvar='x', start=1):
    """Compute radius and interval of convergence (including endpoint checks!) for a power series."""
    t_str = str(term_expr).strip()
    start_i = int(round(float(start)))
    fn = _compile_seq_fn(t_str, (var, xvar))
    if fn is None:
        return {'ok': False, 'has_steps': False, 'error': 'Could not parse power series'}

    center = _find_power_center(fn, var, xvar)
    c_str = _fmt_num(center)
    prob = 'sum(%s, %s, %d, oo)' % (t_str, var, start_i)

    # Evaluate ratio |a_{n+1}(x)/a_n(x)| at x = center + 1 and x = center + 2 to find stride k and radius R
    def ratio_limit_at(dx):
        xv = center + dx
        rvals = []
        for k in (10, 20, 40, 80):
            a0 = fn({var: k, xvar: xv})
            a1 = fn({var: k + 1, xvar: xv})
            if a0 is None or a1 is None or abs(a0) < 1e-300 or math.isinf(a0) or math.isinf(a1):
                break
            rvals.append((k, abs(a1 / a0)))
        if len(rvals) < 2:
            # Try smaller n (for n! * x^n or (2n)!)
            rvals = []
            for k in (3, 6, 10, 15, 20):
                a0 = fn({var: k, xvar: xv})
                a1 = fn({var: k + 1, xvar: xv})
                if a0 is None or a1 is None or abs(a0) < 1e-300 or math.isinf(a0) or math.isinf(a1):
                    break
                rvals.append((k, abs(a1 / a0)))
        if len(rvals) < 2:
            return None
        k1, r1 = rvals[-2]
        k2, r2 = rvals[-1]
        if r2 > 10.0 and r2 > 1.3 * r1:
            return _INF
        if r2 < 0.08 and r2 < 0.7 * r1:
            return 0.0
        ext = (k2 * r2 - k1 * r1) / (k2 - k1)
        return 0.0 if abs(ext) < 1e-5 else ext

    L1 = ratio_limit_at(1.0)
    L2 = ratio_limit_at(2.0)
    if L1 is None:
        return {'ok': False, 'has_steps': False, 'error': 'Ratio test failed on power series'}

    steps = [
        _step('Identify power series center', 'Series is centered at %s = %s' % (xvar, c_str), prob, '%s_0 = %s' % (xvar, c_str)),
    ]

    # Case 1: R = oo (L1 == 0)
    if L1 == 0.0:
        steps.append(_step('Apply Ratio Test', 'lim_{%s->oo} |a_(%s+1)/a_%s| = 0 < 1 for every %s' % (var, var, var, xvar), None, 'L = 0 < 1'))
        steps.append(_step('Radius & Interval of Convergence', 'Converges for all real numbers', None, 'R = oo, (-oo, oo)'))
        return {
            'ok': True, 'has_steps': True, 'title': 'Interval of Convergence',
            'center': c_str, 'radius': 'oo', 'radius_val': _INF,
            'interval': '(-oo, oo)', 'left_closed': False, 'right_closed': False,
            'problem_2d': _spec2d(prob), 'answer_2d': ('sym', '(-oo, oo)'), 'answer_str': '(-oo, oo)',
            'steps': steps, 'methods': ['Ratio Test'], 'method_idx': 0,
        }

    # Case 2: R = 0 (L1 == oo)
    if math.isinf(L1):
        iv = '{%s}' % c_str
        steps.append(_step('Apply Ratio Test', 'lim_{%s->oo} |a_(%s+1)/a_%s| = oo for %s != %s' % (var, var, var, xvar, c_str), None, 'L = oo'))
        steps.append(_step('Radius & Interval of Convergence', 'Converges only at the center %s = %s' % (xvar, c_str), None, 'R = 0, ' + iv))
        return {
            'ok': True, 'has_steps': True, 'title': 'Interval of Convergence',
            'center': c_str, 'radius': '0', 'radius_val': 0.0,
            'interval': iv, 'left_closed': True, 'right_closed': True,
            'problem_2d': _spec2d(prob), 'answer_2d': ('sym', iv), 'answer_str': iv,
            'steps': steps, 'methods': ['Ratio Test'], 'method_idx': 0,
        }

    # Case 3: Finite R > 0: L(dx) = L1 * |dx|^stride -> stride = log2(L2 / L1)
    stride = 1.0
    if L2 is not None and not math.isinf(L2) and L2 > 0 and L1 > 0:
        s_est = math.log(L2 / L1) / math.log(2.0)
        if abs(s_est - round(s_est)) < 0.05 and round(s_est) >= 1:
            stride = float(round(s_est))
    R = (1.0 / L1) ** (1.0 / stride)
    # Snap R to exact integer or simple rational if within 1e-3 (eliminates 1/n^3 residual)
    for q in range(1, 25):
        p = round(R * q)
        if p > 0 and abs(R - p / q) < 1e-3 * (1.0 + R):
            R = p / q
            break
    R_str = _fmt_num(R)
    lo = center - R
    hi = center + R
    lo_s = _fmt_num(lo)
    hi_s = _fmt_num(hi)

    diff_s = xvar if abs(center) < 1e-9 else ('%s - %s' % (xvar, c_str) if center > 0 else '%s + %s' % (xvar, _fmt_num(-center)))
    steps.append(_step('Apply Ratio Test', 'Require lim_{%s->oo} |a_(%s+1)/a_%s| < 1' % (var, var, var), None, '|%s| < %s' % (diff_s, R_str)))
    steps.append(_step('Open interval & radius', 'Radius of convergence R = %s' % R_str, None, '%s < %s < %s' % (lo_s, xvar, hi_s)))

    # Endpoint checks!
    left_term = _sub_var(t_str, xvar, lo_s)
    right_term = _sub_var(t_str, xvar, hi_s)
    left_res = convergence_test(left_term, var=var, start=start_i)
    right_res = convergence_test(right_term, var=var, start=start_i)
    left_closed = bool(left_res.get('converges'))
    right_closed = bool(right_res.get('converges'))

    steps.append(_step(
        'Check left endpoint ' + xvar + ' = ' + lo_s,
        '%s (%s)' % (left_res.get('verdict', 'unknown'), left_res.get('test', '')),
        'sum(%s, %s, %d, oo)' % (left_term, var, start_i),
        'included' if left_closed else 'excluded',
        substeps=left_res.get('steps', []),
    ))
    steps.append(_step(
        'Check right endpoint ' + xvar + ' = ' + hi_s,
        '%s (%s)' % (right_res.get('verdict', 'unknown'), right_res.get('test', '')),
        'sum(%s, %s, %d, oo)' % (right_term, var, start_i),
        'included' if right_closed else 'excluded',
        substeps=right_res.get('steps', []),
    ))

    iv_str = '%s%s, %s%s' % ('[' if left_closed else '(', lo_s, hi_s, ']' if right_closed else ')')
    steps.append(_step('Interval of convergence', 'Combine open interval with endpoint results', None, iv_str))

    return {
        'ok': True, 'has_steps': True, 'title': 'Interval of Convergence',
        'center': c_str, 'radius': R_str, 'radius_val': R,
        'interval': iv_str, 'left_closed': left_closed, 'right_closed': right_closed,
        'problem_2d': _spec2d(prob), 'answer_2d': ('sym', iv_str), 'answer_str': iv_str,
        'steps': steps, 'methods': ['Ratio Test + Endpoint Check'], 'method_idx': 0,
    }


# =========================================================================
# 3. TAYLOR SERIES IN SIGMA NOTATION
# =========================================================================

def taylor_sigma(expr, var='x', center=0, order=5):
    """Return closed-form sigma Taylor series (when known) + expanded Taylor polynomial with steps."""
    s = str(expr).strip()
    sc = s.replace(' ', '').replace('\u2212', '-')
    a = float(center)
    a_s = _fmt_num(a)
    steps = []

    if abs(a) < 1e-11:
        known = {
            'e^x': ('sum(x^n/n!, n, 0, oo)', 'oo', '1 + x + x^2/2 + x^3/6 + x^4/24 + x^5/120'),
            'exp(x)': ('sum(x^n/n!, n, 0, oo)', 'oo', '1 + x + x^2/2 + x^3/6 + x^4/24 + x^5/120'),
            'sin(x)': ('sum((-1)^n*x^(2*n+1)/(2*n+1)!, n, 0, oo)', 'oo', 'x - x^3/6 + x^5/120'),
            'cos(x)': ('sum((-1)^n*x^(2*n)/(2*n)!, n, 0, oo)', 'oo', '1 - x^2/2 + x^4/24'),
            '1/(1-x)': ('sum(x^n, n, 0, oo)', '1', '1 + x + x^2 + x^3 + x^4 + x^5'),
            '1/(1+x)': ('sum((-1)^n*x^n, n, 0, oo)', '1', '1 - x + x^2 - x^3 + x^4 - x^5'),
            '1/(1+x^2)': ('sum((-1)^n*x^(2*n), n, 0, oo)', '1', '1 - x^2 + x^4'),
            'ln(1+x)': ('sum((-1)^(n-1)*x^n/n, n, 1, oo)', '1', 'x - x^2/2 + x^3/3 - x^4/4 + x^5/5'),
            'ln(1-x)': ('sum(-x^n/n, n, 1, oo)', '1', '-x - x^2/2 - x^3/3 - x^4/4 - x^5/5'),
            'arctan(x)': ('sum((-1)^n*x^(2*n+1)/(2*n+1), n, 0, oo)', '1', 'x - x^3/3 + x^5/5'),
            'atan(x)': ('sum((-1)^n*x^(2*n+1)/(2*n+1), n, 0, oo)', '1', 'x - x^3/3 + x^5/5'),
        }
        key = sc.replace(var, 'x') if var != 'x' else sc
        if key in known:
            sig, rad, poly = known[key]
            if var != 'x':
                sig = _sub_var(sig, 'x', var)
                poly = _sub_var(poly, 'x', var)
            steps.append(_step('Known Maclaurin series', 'Recall standard Maclaurin sigma series (R = %s)' % rad, s, sig))
            steps.append(_step('First terms', 'Expand leading terms', sig, poly + ' + ...'))
            return {
                'ok': True, 'has_steps': True, 'title': 'Taylor Series (Sigma Form)',
                'sigma_str': sig, 'sigma_2d': _spec2d(sig), 'radius': rad, 'poly_str': poly,
                'problem_2d': _spec2d('series(%s, %s, %s, oo)' % (s, var, a_s)),
                'answer_2d': _spec2d(sig), 'answer_str': sig,
                'steps': steps, 'methods': ['Known Series'], 'method_idx': 0,
            }
        # Compositions e^(u), sin(u), cos(u), 1/(1-u)
        for prefix, base_sig, rad in (
            ('e^(', 'sum((%s)^n/n!, n, 0, oo)', 'oo'),
            ('exp(', 'sum((%s)^n/n!, n, 0, oo)', 'oo'),
            ('sin(', 'sum((-1)^n*(%s)^(2*n+1)/(2*n+1)!, n, 0, oo)', 'oo'),
            ('cos(', 'sum((-1)^n*(%s)^(2*n)/(2*n)!, n, 0, oo)', 'oo'),
            ('ln(1+', 'sum((-1)^(n-1)*(%s)^n/n, n, 1, oo)', '1'),
            ('1/(1-', 'sum((%s)^n, n, 0, oo)', '1'),
            ('1/(1+', 'sum((-1)^n*(%s)^n, n, 0, oo)', '1'),
        ):
            if sc.startswith(prefix) and sc.endswith(')'):
                u = sc[len(prefix):-1]
                if u and u != var:
                    sig = base_sig % u
                    steps.append(_step('Known Maclaurin series', 'Start from the standard Maclaurin series in u', s, base_sig % 'u'))
                    steps.append(_step('Substitute u = ' + u, 'Replace u with ' + u, None, sig))
                    return {
                        'ok': True, 'has_steps': True, 'title': 'Taylor Series (Sigma Form)',
                        'sigma_str': sig, 'sigma_2d': _spec2d(sig), 'radius': rad, 'poly_str': sig,
                        'problem_2d': _spec2d('series(%s, %s, 0, oo)' % (s, var)),
                        'answer_2d': _spec2d(sig), 'answer_str': sig,
                        'steps': steps, 'methods': ['Series Substitution'], 'method_idx': 0,
                    }

    # General Taylor polynomial around center a via CAS or numerical derivatives
    _, fecas = _get_cas()
    n_ord = max(1, min(8, int(order)))
    derivs = [s]
    vals = []
    fn0 = _compile_seq_fn(s, (var,))
    if fn0 is None:
        return {'ok': False, 'has_steps': False, 'error': 'Cannot parse function'}
    for k in range(n_ord + 1):
        if k > 0:
            dk = None
            if fecas is not None:
                try:
                    r = fecas.eval_cas('diff(%s, %s)' % (derivs[-1], var), simplify=True)
                    if r.get('ok') and r.get('exact'):
                        dk = r['exact']
                except Exception:
                    pass
            if dk is not None:
                derivs.append(dk)
                steps.append(_step('Derivative #' + str(k), 'Differentiate with respect to ' + var, 'diff(%s, %s)' % (derivs[-2], var), dk))
                fdk = _compile_seq_fn(dk, (var,))
                vk = fdk({var: a}) if fdk else None
            else:
                # Numerical k-th derivative via finite difference
                vk = _num_kth_deriv(fn0, var, a, k)
        else:
            vk = fn0({var: a})
        if vk is None:
            return {'ok': False, 'has_steps': False, 'error': 'Function undefined at center'}
        vals.append(vk)
        steps.append(_step('Evaluate at %s = %s' % (var, a_s), 'f^(%d)(%s) = %s' % (k, a_s, _fmt_num(vk)), None, 'a_%d = %s/%d!' % (k, _fmt_num(vk), k)))

    dx_s = var if abs(a) < 1e-11 else ('(%s - %s)' % (var, a_s) if a > 0 else '(%s + %s)' % (var, _fmt_num(-a)))
    terms = []
    for k, vk in enumerate(vals):
        ck = vk / _fact(k)
        if abs(ck) < 1e-10:
            continue
        neg = ck < 0
        ac = _fmt_num(abs(ck))
        if k == 0:
            tm = ac
        elif k == 1:
            tm = dx_s if ac == '1' else (ac + '*' + dx_s)
        else:
            pw = '%s^%d' % (dx_s, k)
            tm = pw if ac == '1' else (ac + '*' + pw)
        if not terms:
            terms.append(('-' + tm) if neg else tm)
        else:
            terms.append((' - ' + tm) if neg else (' + ' + tm))
    poly = ''.join(terms) if terms else '0'
    ans = poly + ' + O(%s^%d)' % (dx_s, n_ord + 1)
    steps.append(_step('Assemble Taylor polynomial', 'Sum f^(k)(a)/k! * (%s)^k' % dx_s, None, ans))
    return {
        'ok': True, 'has_steps': True, 'title': 'Taylor Polynomial',
        'sigma_str': ans, 'sigma_2d': _spec2d(ans), 'radius': None, 'poly_str': poly,
        'problem_2d': _spec2d('taylor(%s, %s, %s, %d)' % (s, var, a_s, n_ord)),
        'answer_2d': _spec2d(ans), 'answer_str': ans,
        'steps': steps, 'methods': ['Taylor Formula'], 'method_idx': 0,
    }


def _num_kth_deriv(fn, var, x0, k):
    h = 1e-2 if k >= 4 else (5e-3 if k == 3 else 1e-3)
    # Central binomial difference sum_{j=0}^k (-1)^(k-j) C(k,j) f(x0 + (j - k/2)*h) / h^k
    acc = 0.0
    comb = 1.0
    for j in range(k + 1):
        if j > 0:
            comb = comb * (k - j + 1) / j
        sgn = -1.0 if ((k - j) & 1) else 1.0
        v = fn({var: x0 + (j - 0.5 * k) * h})
        if v is None:
            return None
        acc += sgn * comb * v
    return acc / (h ** k)


# =========================================================================
# 4. SEQUENCE & RECURRENCE EVALUATOR
# =========================================================================

def eval_sequence(spec, n_vals=None):
    """Evaluate explicit sequence a_n = f(n) or recurrence a(1)=..., a(n+1)=..."""
    s = str(spec).strip().replace('\u2212', '-')
    if s.lower().startswith('seq(') and s.endswith(')'):
        s = s[4:-1].strip()
    parts = []
    for ch in _split_top(s, ';'):
        parts.extend(_split_top(ch, ','))
    parts = [p.strip() for p in parts if p.strip()]

    init = {}
    rec_lhs = None
    rec_rhs = None
    explicit = None
    for p in parts:
        pn = p.replace(' ', '')
        if '=' in pn:
            lhs, rhs = pn.split('=', 1)
            # Check initial condition a(k)=val or a_k=val
            k_str = None
            if lhs.startswith('a(') and lhs.endswith(')'):
                k_str = lhs[2:-1]
            elif lhs.startswith('a_'):
                k_str = lhs[2:]
            if k_str is not None:
                try:
                    ki = int(k_str)
                    init[ki] = float(rhs)
                    continue
                except Exception:
                    rec_lhs, rec_rhs = lhs, rhs
                    continue
        explicit = p

    steps = []
    if rec_rhs is not None and init:
        # Evaluate recurrence
        start_n = min(init.keys())
        max_n = max(n_vals) if n_vals else (start_n + 6)
        seq = dict(init)
        # Normalize a(n+1)=F(a(n),n) vs a(n)=F(a(n-1),a(n-2),n)
        shift = 1 if 'n+1' in rec_lhs else 0
        for idx in range(start_n, max_n + 1):
            if idx in seq:
                continue
            n_cur = idx - shift
            # Replace a(n), a(n-1), a(n-2), a_n, a_{n-1}
            expr = rec_rhs
            def _get(m):
                return seq.get(m, 0.0)
            expr = expr.replace('a(n-2)', str(_get(n_cur - 2))).replace('a_{n-2}', str(_get(n_cur - 2)))
            expr = expr.replace('a(n-1)', str(_get(n_cur - 1))).replace('a_{n-1}', str(_get(n_cur - 1)))
            expr = expr.replace('a(n)', str(_get(n_cur))).replace('a_n', str(_get(n_cur)))
            fn = _compile_seq_fn(expr, ('n',))
            val = fn({'n': n_cur}) if fn else None
            if val is None:
                return {'ok': False, 'has_steps': False, 'error': 'Recurrence evaluation failed at n=%d' % idx}
            seq[idx] = val
            steps.append(_step('Term a_%d' % idx, 'Substitute previous term(s) into recurrence', None, 'a_%d = %s' % (idx, _fmt_num(val))))
        req = list(n_vals) if n_vals else list(range(start_n, max_n + 1))
        terms = [seq[k] for k in req if k in seq]
        ans = '[' + ', '.join(_fmt_num(v) for v in terms) + ']'
        return {
            'ok': True, 'has_steps': True, 'title': 'Recurrence Sequence',
            'terms': terms, 'seq_map': seq, 'limit': None,
            'problem_2d': _spec2d(s), 'answer_2d': _spec2d(ans), 'answer_str': ans,
            'steps': steps, 'methods': ['Recurrence Iteration'], 'method_idx': 0,
        }

    # Explicit sequence a_n = expr
    expr_s = rec_rhs if rec_rhs is not None else (explicit if explicit is not None else s)
    fn = _compile_seq_fn(expr_s, ('n',))
    if fn is None:
        return {'ok': False, 'has_steps': False, 'error': 'Could not parse sequence formula'}
    req = list(n_vals) if n_vals else [1, 2, 3, 4, 5, 6]
    terms = []
    for k in req:
        vk = fn({'n': k})
        terms.append(vk)
    term_s = '[' + ', '.join(_fmt_num(v) for v in terms) + ']'
    steps.append(_step('Evaluate terms', 'Substitute n = ' + ', '.join(str(k) for k in req), 'a_n = ' + expr_s, term_s))
    lk, lv = _lim_inf_num(fn, 'n', 1)
    lim_s = _fmt_num(lv) if lk == 'finite' else ('oo' if (lk == 'inf' and lv > 0) else ('-oo' if lk == 'inf' else 'DNE'))
    steps.append(_step('Limit of sequence', 'Check lim_{n->oo} a_n', 'lim(%s, n, oo)' % expr_s, lim_s))
    return {
        'ok': True, 'has_steps': True, 'title': 'Sequence Evaluation',
        'terms': terms, 'limit': lim_s,
        'problem_2d': _spec2d('a_n = ' + expr_s), 'answer_2d': _spec2d(term_s), 'answer_str': term_s,
        'steps': steps, 'methods': ['Explicit Formula'], 'method_idx': 0,
    }


# =========================================================================
# 5. UNIFIED DISPATCHER & PACK REGISTRATION
# =========================================================================

def series_steps(text, env=None, angle_mode='rad'):
    """Dispatch sum(...), conv(...), ioc(...), taylor(...), series(...), seq(...) to pack solvers."""
    s = str(text).strip()
    if '(' in s and s.endswith(')'):
        idx = s.find('(')
        cmd = s[:idx].strip().lower()
        args = _split_top(s[idx + 1:-1], ',')
        if cmd in ('sum', 'sigma'):
            if len(args) == 4:
                term, var, lo, hi = args
                # Check if power series in x with infinite upper bound
                hi_l = hi.strip().lower()
                if hi_l in ('oo', 'inf', '+oo', 'infinity', '\u221e'):
                    if 'x' in term and var != 'x':
                        return interval_of_convergence(term, var=var, xvar='x', start=lo)
                    return convergence_test(term, var=var, start=lo)
                return convergence_test(term, var=var, start=lo, end=hi)
            if len(args) == 1:
                return convergence_test(args[0])
        if cmd in ('conv', 'converge', 'test'):
            if len(args) == 1:
                return convergence_test(args[0])
            if len(args) == 2:
                return convergence_test(args[0], var=args[1])
            if len(args) >= 3:
                return convergence_test(args[0], var=args[1], start=args[2])
        if cmd in ('ioc', 'interval', 'radius'):
            if len(args) == 1:
                return interval_of_convergence(args[0])
            if len(args) == 2:
                return interval_of_convergence(args[0], var=args[1])
            if len(args) == 3:
                return interval_of_convergence(args[0], var=args[1], xvar=args[2])
            if len(args) >= 4:
                return interval_of_convergence(args[0], var=args[1], xvar=args[2], start=args[3])
        if cmd in ('taylor', 'series', 'taylor_sigma', 'maclaurin'):
            if len(args) == 1:
                return taylor_sigma(args[0])
            if len(args) == 2:
                return taylor_sigma(args[0], var=args[1])
            if len(args) == 3:
                return taylor_sigma(args[0], var=args[1], center=args[2])
            if len(args) >= 4:
                ord_s = args[3].strip().lower()
                if ord_s in ('oo', 'inf', 'infinity', '\u221e'):
                    return taylor_sigma(args[0], var=args[1], center=args[2])
                return taylor_sigma(args[0], var=args[1], center=args[2], order=int(float(args[3])))
        if cmd in ('seq', 'sequence'):
            return eval_sequence(s)
    if 'a(' in s or 'a_' in s:
        return eval_sequence(s)
    return {'has_steps': False, 'ok': False, 'steps': []}


def _register_cmds():
    _, fecas = _get_cas()
    if fecas is None or not hasattr(fecas, 'register_pack_cmd'):
        return
    def _wrap(name):
        def _fn(args, env=None, angle_mode='rad'):
            arg_s = ', '.join(str(a) for a in args) if isinstance(args, (list, tuple)) else str(args)
            res = series_steps('%s(%s)' % (name, arg_s), env=env, angle_mode=angle_mode)
            if not res.get('ok'):
                return {'ok': False, 'error': res.get('error', name + ' failed')}
            return {
                'ok': True, 'exact': res['answer_str'], 'approx': None,
                'spec2d': res['answer_2d'], 'steps_res': res,
            }
        return _fn
    for nm in ('conv', 'ioc', 'taylor_sigma', 'seq'):
        try:
            fecas.register_pack_cmd(nm, _wrap(nm))
        except Exception:
            pass


_register_cmds()
