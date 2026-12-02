# festep.py - FlowEvo Textbook Step-by-Step Solver (CircuitPython / TI-Python)
import gc
import math
import sys

_PI = math.pi
_E = math.e
_CAS_MISS = False
_DEFER_2D = False
_STEP_DEPTH = 0
_KNOWN_PROB = None
_KNOWN_ANS = None


def _evict_step_mods(names):
    freed = False
    for m in names:
        if sys.modules.get(m) is not None:
            del sys.modules[m]
            freed = True
    if freed:
        gc.collect()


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


def _s2d(t):
    if _DEFER_2D:
        return ('__s2d__', str(t))
    try:
        import feparse
        import fefmt
        return fefmt.to_2d(feparse.parse_expr(str(t)))
    except Exception:
        return ('sym', str(t))


def _ceval(s, am='rad'):
    if _KNOWN_ANS and _KNOWN_PROB and _norm(s).replace(' ', '') == _KNOWN_PROB:
        return _KNOWN_ANS
    hw = getattr(gc, 'mem_free', None) is not None
    if hw:
        _evict_step_mods(('festfac', 'festalg', 'festcal', 'festlim', 'fenum'))
    _, fc = _get_cas()
    ans = None
    if fc is not None:
        try:
            r = fc.eval_cas(s, simplify=True, angle_mode=am, want_forms=False)
            if r.get('ok') and r.get('exact'):
                ans = r['exact']
        except Exception:
            pass
    if hw:
        _evict_step_mods(('fecas', 'fesimp', 'fefac', 'fealg', 'fediff', 'fecalc', 'felim', 'fefmt', 'feparse', 'febase', 'fecore'))
    return ans


def _st(rule, text, bef, aft, sub=None):
    return {
        'rule': rule, 'text': text,
        'before_2d': _s2d(bef) if bef is not None else None,
        'after_2d': _s2d(aft), 'expr_str': str(aft),
        'substeps': sub if sub else [],
    }


def _no(title='', prob='', msg='No steps for this one'):
    return {
        'has_steps': False, 'title': title,
        'problem_2d': _s2d(prob) if prob else ('sym', ''),
        'answer_2d': ('sym', msg), 'answer_str': '',
        'steps': [], 'methods': [], 'method_idx': 0,
    }


def _ok(title, prob, ans, steps, methods=None, mi=0):
    return {
        'has_steps': True, 'title': title,
        'problem_2d': _s2d(prob), 'answer_2d': _s2d(ans), 'answer_str': str(ans),
        'steps': steps, 'methods': methods if methods else [title], 'method_idx': mi,
    }


# ---- Exact Arithmetic & Text Utilities ----

def _gcd(a, b):
    a, b = abs(int(a)), abs(int(b))
    while b:
        a, b = b, a % b
    return a


def _lcm(a, b):
    a, b = abs(int(a)), abs(int(b))
    return 0 if (a == 0 or b == 0) else (a // _gcd(a, b)) * b


def _isqrt(n):
    if n < 0:
        return -1
    if n < 2:
        return n
    x = 1 << ((n.bit_length() + 1) >> 1)
    while True:
        y = (x + n // x) >> 1
        if y >= x:
            return x if x * x == n else -1
        x = y


def _icbrt(n):
    if n == 0:
        return 0
    neg = n < 0
    a = -n if neg else n
    lo, hi = 1, a
    while lo <= hi:
        m = (lo + hi) >> 1
        c = m * m * m
        if c == a:
            return -m if neg else m
        if c < a:
            lo = m + 1
        else:
            hi = m - 1
    return None


def _srad(n):
    out, rem, d = 1, abs(int(n)), 2
    while d * d <= rem and d <= 2000:
        while rem % (d * d) == 0:
            out *= d
            rem //= d * d
        d += 1
    return out, rem


def _qn(n, d=1):
    if d == 0:
        raise ZeroDivisionError()
    if d < 0:
        n, d = -n, -d
    if n == 0:
        return (0, 1)
    g = _gcd(n, d)
    return (n // g, d // g)


def _qa(a, b):
    return _qn(a[0] * b[1] + b[0] * a[1], a[1] * b[1])


def _qs(a, b):
    return _qn(a[0] * b[1] - b[0] * a[1], a[1] * b[1])


def _qm(a, b):
    return _qn(a[0] * b[0], a[1] * b[1])


def _qd(a, b):
    return _qn(a[0] * b[1], a[1] * b[0])


def _qneg(a):
    return (-a[0], a[1])


def _qstr(q):
    return str(q[0]) if q[1] == 1 else '%d/%d' % q


def _fnum(v, sig=6):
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


def _split(s, sep=','):
    out, d, last, n = [], 0, 0, len(s)
    for i, c in enumerate(s):
        if c in '([{':
            d += 1
        elif c in ')]}':
            d -= 1
        elif d == 0 and c == sep:
            if sep == '=' and ((i > 0 and s[i - 1] in '<>!=:') or (i + 1 < n and s[i + 1] == '=')):
                continue
            out.append(s[last:i].strip())
            last = i + 1
    out.append(s[last:].strip())
    return out


def _unpar(s):
    s = s.strip()
    while s.startswith('(') and s.endswith(')'):
        d, ok = 0, True
        for i, c in enumerate(s):
            d += (c == '(') - (c == ')')
            if d == 0 and i < len(s) - 1:
                ok = False
                break
        if ok:
            s = s[1:-1].strip()
        else:
            break
    return s


def _norm(t):
    s = str(t).strip()
    for a, b in (('\u2212', '-'), ('\u00d7', '*'), ('\u00b7', '*'), ('\u03c0', 'pi'),
                 ('\u221e', 'oo'), ('\u221a', 'sqrt'), ('\u2264', '<='), ('\u2265', '>='),
                 ('\u2260', '!='), ('\u2033', "''"), ('\u2032', "'"), ('\u00b2', '^2'), ('\u00b3', '^3')):
        s = s.replace(a, b)
    return s


def _pcall(s):
    s = _unpar(s)
    i = s.find('(')
    if i <= 0 or not s.endswith(')'):
        return None, None
    nm = s[:i].strip()
    if not all(c.isalnum() or c in '_/' for c in nm):
        return None, None
    d = 0
    for k in range(i, len(s)):
        d += (s[k] == '(') - (s[k] == ')')
        if d == 0 and k < len(s) - 1:
            return None, None
    return (nm.lower(), _split(s[i + 1:-1], ',')) if d == 0 else (None, None)


def _eval_num_str(expr, vm=None, am='rad'):
    import fenum
    v = fenum.eval_float(str(expr), vm, angle_mode=am)
    if v is not None:
        return v
    fc = sys.modules.get('fecas')
    if fc is not None:
        try:
            r = fc.eval_num(expr, vm or {}, angle_mode=am)
            if r is not None and not (math.isnan(r) or math.isinf(r)):
                return float(r)
        except Exception:
            pass
    return None


def _subv(s, var, repl):
    s = str(s)
    out, i, n, vl = [], 0, len(s), len(var)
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


_FUNCS = ('sin', 'cos', 'tan', 'csc', 'sec', 'cot', 'asin', 'acos', 'atan',
          'arcsin', 'arccos', 'arctan', 'sqrt', 'abs', 'ln', 'log', 'exp',
          'pi', 'e', 'i', 'oo', 'inf', 'factor', 'solve', 'diff', 'int', 'integrate', 'lim', 'limit', 'sum', 'quo', 'rem')


def _find_vars(s):
    s = _norm(s)
    vs, i, n = [], 0, len(s)
    while i < n:
        if s[i].isalpha():
            j = i + 1
            while j < n and (s[j].isalnum() or s[j] == '_'):
                j += 1
            w = s[i:j]
            if w not in _FUNCS and not (j < n and s[j] == '(') and w not in vs:
                vs.append(w)
            i = j
        else:
            i += 1
    return vs


# =========================================================================
# 1. EXACT MULTIVARIATE RATIONAL POLYNOMIAL ENGINE
# =========================================================================

def _mmul(m1, m2):
    d = {}
    for v, e in m1:
        d[v] = d.get(v, 0) + e
    for v, e in m2:
        d[v] = d.get(v, 0) + e
    return tuple((v, d[v]) for v in sorted(d) if d[v] > 0)


def _mdiv(m1, m2):
    d = dict(m1)
    for v, e in m2:
        if d.get(v, 0) < e:
            return None
        d[v] -= e
    return tuple((v, d[v]) for v in sorted(d) if d[v] > 0)


def _mgcd(ms):
    if not ms:
        return ()
    c = dict(ms[0])
    for m in ms[1:]:
        dm = dict(m)
        for v in list(c):
            if v not in dm:
                del c[v]
            elif dm[v] < c[v]:
                c[v] = dm[v]
    return tuple((v, c[v]) for v in sorted(c) if c[v] > 0)


def _mstr(m):
    return '*'.join(v if e == 1 else '%s^%d' % (v, e) for v, e in m)


class _MPoly:
    __slots__ = ('terms', 'order')

    def __init__(self, terms=None, order=None):
        self.terms = {}
        self.order = []
        if terms:
            keys = order if order is not None else list(terms)
            for m in keys:
                if m in terms and terms[m][0] != 0:
                    q = _qn(terms[m][0], terms[m][1])
                    if q[0] != 0:
                        self.terms[m] = q
                        if m not in self.order:
                            self.order.append(m)
            for m, q in terms.items():
                if m not in self.terms and q[0] != 0:
                    qn = _qn(q[0], q[1])
                    if qn[0] != 0:
                        self.terms[m] = qn
                        self.order.append(m)

    def is_zero(self):
        return not self.terms

    def is_const(self):
        return not self.terms or (len(self.terms) == 1 and () in self.terms)

    def cval(self):
        return self.terms.get((), (0, 1))

    def vars(self):
        s = set()
        for m in self.terms:
            for v, _ in m:
                s.add(v)
        return sorted(s)

    def tdeg(self):
        return -1 if not self.terms else max(sum(e for _, e in m) for m in self.terms)

    def deg(self, v):
        d = 0
        for m in self.terms:
            for vv, e in m:
                if vv == v and e > d:
                    d = e
        return d

    def ckeys(self):
        return sorted(self.terms, key=lambda m: (-sum(e for _, e in m), tuple((v, -e) for v, e in m)))

    def lc(self):
        ks = self.ckeys()
        return self.terms[ks[0]] if ks else (0, 1)

    def add(self, o):
        t, ol = dict(self.terms), list(self.order)
        for m in o.order:
            q = o.terms[m]
            if m in t:
                s = _qa(t[m], q)
                if s[0] == 0:
                    del t[m]
                else:
                    t[m] = s
            else:
                t[m] = q
                ol.append(m)
        return _MPoly(t, [m for m in ol if m in t])

    def neg(self):
        return _MPoly({m: _qneg(q) for m, q in self.terms.items()}, list(self.order))

    def sub(self, o):
        return self.add(o.neg())

    def scale(self, q):
        return _MPoly() if q[0] == 0 else _MPoly({m: _qm(c, q) for m, c in self.terms.items()}, list(self.order))

    def mul(self, o):
        t = {}
        for m1, q1 in self.terms.items():
            for m2, q2 in o.terms.items():
                m, p = _mmul(m1, m2), _qm(q1, q2)
                if m in t:
                    s = _qa(t[m], p)
                    if s[0] == 0:
                        del t[m]
                    else:
                        t[m] = s
                else:
                    t[m] = p
        return _MPoly(t)

    def pow(self, n):
        r, b, k = _MPoly({(): (1, 1)}), self, int(n)
        while k > 0:
            if k & 1:
                r = r.mul(b)
            b = b.mul(b)
            k >>= 1
        return r

    def eq(self, o):
        return self.terms == o.terms

    def dmon(self, q, mon):
        t, ol = {}, []
        for m in self.order:
            dm = _mdiv(m, mon)
            if dm is None:
                return None
            t[dm] = _qd(self.terms[m], q)
            ol.append(dm)
        return _MPoly(t, ol)

    def to_str(self, keep_ord=False):
        if not self.terms:
            return '0'
        keys = [m for m in self.order if m in self.terms] if keep_ord else self.ckeys()
        out = []
        for m in keys:
            c = self.terms[m]
            neg = c[0] < 0
            ac = (-c[0], c[1]) if neg else c
            ms = _mstr(m)
            if not ms:
                bd = _qstr(ac)
            elif ac == (1, 1):
                bd = ms
            elif ac[1] == 1:
                bd = '%d*%s' % (ac[0], ms)
            else:
                bd = '(%d/%d)*%s' % (ac[0], ac[1], ms)
            if not out:
                out.append(('-' + bd) if neg else bd)
            else:
                out.append((' - ' + bd) if neg else (' + ' + bd))
        return ''.join(out)


def _ppoly(text):
    s = _norm(text).strip()
    if not s:
        return None
    toks, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if c.isspace():
            i += 1
        elif c.isdigit():
            j = i + 1
            while j < n and s[j].isdigit():
                j += 1
            if j < n and s[j] == '.':
                return None
            toks.append(('N', int(s[i:j])))
            i = j
        elif c.isalpha():
            j = i + 1
            while j < n and (s[j].isalnum() or s[j] == '_'):
                j += 1
            if j < n and s[j] == '(':
                return None
            toks.append(('V', s[i:j]))
            i = j
        elif c in '+-*/^()':
            toks.append((c, c))
            i += 1
        else:
            return None
    ft = []
    for k, tk in enumerate(toks):
        ft.append(tk)
        if k + 1 < len(toks):
            a, b = tk[0], toks[k + 1][0]
            if (a in ('N', 'V', ')') and b in ('V', '(')) or (a == ')' and b == 'N'):
                ft.append(('*', '*'))
    pos, L = [0], len(ft)
    pk = lambda: ft[pos[0]] if pos[0] < L else ('EOF', None)

    def eat(t=None):
        tk = pk()
        if t is not None and tk[0] != t:
            raise ValueError()
        pos[0] += 1
        return tk

    def pe():
        p = pt()
        while pk()[0] in '+-':
            op = eat()[0]
            r = pt()
            p = p.add(r) if op == '+' else p.sub(r)
        return p

    def pt():
        p = pu()
        while pk()[0] in '*/':
            op = eat()[0]
            r = pu()
            if op == '*':
                p = p.mul(r)
            else:
                if not r.is_const() or r.cval()[0] == 0:
                    raise ValueError()
                p = p.scale(_qd((1, 1), r.cval()))
        return p

    def pu():
        if pk()[0] == '-':
            eat('-')
            return pu().neg()
        if pk()[0] == '+':
            eat('+')
            return pu()
        return pp()

    def pp():
        b = pa()
        if pk()[0] == '^':
            eat('^')
            ep = pu()
            if not ep.is_const():
                raise ValueError()
            eq = ep.cval()
            if eq[1] != 1 or eq[0] < 0 or eq[0] > 16:
                raise ValueError()
            return b.pow(eq[0])
        return b

    def pa():
        tk = pk()
        if tk[0] == 'N':
            eat('N')
            return _MPoly({(): (tk[1], 1)})
        if tk[0] == 'V':
            eat('V')
            return _MPoly({((tk[1], 1),): (1, 1)})
        if tk[0] == '(':
            eat('(')
            p = pe()
            eat(')')
            return p
        raise ValueError()

    try:
        r = pe()
        return r if pos[0] == L else None
    except Exception:
        return None



# ---- Lazy Sub-Module Delegators ----

def _fac():
    import festfac
    return festfac

def _alg():
    import festalg
    return festalg

def _cal():
    import festcal
    return festcal

def _lim():
    import festlim
    return festlim

def factor_steps(expr_str):
    return _fac().factor_steps(expr_str)

def poly_div_steps(ns, ds, var=None, mi=0):
    return _fac().poly_div_steps(ns, ds, var, mi)

def _eq_steps(eq_s, var=None, mi=0, am="rad"):
    return _alg()._eq_steps(eq_s, var, mi, am)

def _ineq_steps(is_, am="rad"):
    return _alg()._ineq_steps(is_, am)

def _sys2_steps(e1, e2, mi=0):
    return _alg()._sys2_steps(e1, e2, mi)

def deriv_steps(ex, v="x", order=1, am="rad"):
    return _cal().deriv_steps(ex, v, order, am)

def integral_steps(ex, v="x", lo=None, hi=None, am="rad"):
    return _cal().integral_steps(ex, v, lo, hi, am)

def limit_steps(ex, v="x", tgt="0", direc=None, am="rad"):
    return _lim().limit_steps(ex, v, tgt, direc, am)

def _fb_sum(ts, v, lo, hi):
    return _lim()._fb_sum(ts, v, lo, hi)

def _fb_taylor(ex, v="x", ctr="0", ord_s="4", am="rad"):
    return _lim()._fb_taylor(ex, v, ctr, ord_s, am)

# =========================================================================
# 7. MAIN ENTRY POINT WITH GRACEFUL OPTIONAL PACK LOADING & STAGED 2D RESOLUTION
# =========================================================================

def _try_pack(nm):
    if nm in sys.modules:
        return sys.modules[nm]
    try:
        return __import__(nm)
    except ImportError:
        return None


def _resolve_deferred_2d(res, hw):
    if not isinstance(res, dict):
        return res
    uniq = {}

    def collect(obj):
        if isinstance(obj, tuple) and len(obj) == 2 and obj[0] == '__s2d__':
            uniq[obj[1]] = None
            return
        if isinstance(obj, dict):
            for k in ('problem_2d', 'answer_2d', 'before_2d', 'after_2d'):
                v = obj.get(k)
                if isinstance(v, tuple) and len(v) == 2 and v[0] == '__s2d__':
                    uniq[v[1]] = None
            for k in ('steps', 'substeps'):
                lst = obj.get(k)
                if lst:
                    for it in lst:
                        collect(it)

    collect(res)
    if not uniq:
        return res

    # Phase A: Parse unique strings into ASTs via feparse, then evict feparse
    asts = {}
    try:
        import feparse
        for txt in uniq:
            try:
                asts[txt] = feparse.parse_expr(txt)
            except Exception:
                asts[txt] = None
    except Exception:
        pass
    if hw:
        _evict_step_mods(('feparse', 'febase'))

    # Phase B: Format ASTs into 2D specs via fefmt, then evict fefmt + fecore
    specs = {}
    try:
        import fefmt
        for txt in uniq:
            a = asts.get(txt)
            try:
                specs[txt] = fefmt.to_2d(a) if a is not None else ('sym', txt)
            except Exception:
                specs[txt] = ('sym', txt)
    except Exception:
        for txt in uniq:
            specs[txt] = ('sym', txt)
    asts = None
    if hw:
        _evict_step_mods(('fefmt', 'febase', 'fecore'))

    def replace(obj):
        if isinstance(obj, dict):
            for k in ('problem_2d', 'answer_2d', 'before_2d', 'after_2d'):
                v = obj.get(k)
                if isinstance(v, tuple) and len(v) == 2 and v[0] == '__s2d__':
                    obj[k] = specs.get(v[1], ('sym', v[1]))
            for k in ('steps', 'substeps'):
                lst = obj.get(k)
                if lst:
                    for it in lst:
                        replace(it)

    replace(res)
    return res


def _explain_dispatch(text, env, method_idx, angle_mode):
    s = _norm(text).strip()
    if not s:
        return _no()
    cmd, args = _pcall(s)
    if cmd == 'factor' and args:
        return factor_steps(args[0])
    if cmd in ('quo', 'rem', 'div', 'polydiv') and args and len(args) >= 2:
        return poly_div_steps(args[0], args[1], args[2] if len(args) >= 3 else None, method_idx)
    if cmd in ('diff', 'deriv', 'd/dx') and args:
        return deriv_steps(args[0], args[1] if len(args) >= 2 else 'x', int(float(args[2])) if len(args) >= 3 else 1, angle_mode)
    if cmd in ('integrate', 'int') and args:
        v = args[1] if len(args) >= 2 else 'x'
        return integral_steps(args[0], v, args[2] if len(args) >= 4 else None, args[3] if len(args) >= 4 else None, angle_mode)
    if cmd in ('limit', 'lim') and args and len(args) >= 3:
        return limit_steps(args[0], args[1], args[2], args[3] if len(args) >= 4 else None, angle_mode)
    if cmd in ('sum', 'sigma', 'conv', 'ioc', 'taylor', 'series', 'taylor_sigma', 'seq'):
        pk = _try_pack('fepksr')
        if pk is not None and hasattr(pk, 'series_steps'):
            r = pk.series_steps(s, env=env, angle_mode=angle_mode)
            if r and r.get('has_steps'):
                return r
        if cmd in ('sum', 'sigma') and args and len(args) == 4:
            return _fb_sum(args[0], args[1], args[2], args[3])
        if cmd in ('taylor', 'series') and args:
            return _fb_taylor(args[0], args[1] if len(args) >= 2 else 'x', args[2] if len(args) >= 3 else '0', args[3] if len(args) >= 4 else '4', angle_mode)
        return _no('Series', s)
    if cmd in ('dot', 'cross', 'norm', 'proj', 'angle', 'line2p', 'lines', 'plane', 'vel', 'utangent', 'tanline', 'arclen', 'curvature', 'grad', 'gradient', 'partial', 'dblint'):
        pk = _try_pack('fepkvc')
        if pk is not None and hasattr(pk, 'vector_steps'):
            r = pk.vector_steps(s, env=env, angle_mode=angle_mode)
            if r and r.get('has_steps'):
                return r
        return _no('Vectors', s)
    if cmd in ('dsolve', 'desolve', 'ode') or "y'" in s or 'dy/dx' in s:
        pk = _try_pack('fepkde')
        if pk is not None and hasattr(pk, 'ode_steps'):
            r = pk.ode_steps(s, env=env, angle_mode=angle_mode)
            if r and r.get('has_steps'):
                return r
        return _no('Differential Equation', s)
    if cmd == 'analyze' and args:
        pk = _try_pack('fepkst')
        if pk is not None and hasattr(pk, 'analyze_func'):
            an = pk.analyze_func(args[0], angle_mode=angle_mode)
            if an and an.get('ok'):
                return _ok('Function Analysis', s, 'Domain: ' + an['domain'], [_st(l, vs, None, vs) for l, vs, _ in an['rows']], ['Function Analysis'])
        return _no('Analyze', s)
    if cmd in ('solve', 'csolve') and args:
        a0 = args[0].strip()
        if a0.startswith('[') and a0.endswith(']'):
            eqs = _split(a0[1:-1], ',')
            if len(eqs) == 2:
                r = _sys2_steps(eqs[0], eqs[1], method_idx)
                if r:
                    return r
        if len(args) >= 2 and '=' in args[0] and '=' in args[1]:
            r = _sys2_steps(args[0], args[1], method_idx)
            if r:
                return r
        v = args[1].strip() if len(args) >= 2 and not any(c in args[1] for c in '=<>') else None
        if any(o in a0 for o in ('<=', '>=', '<', '>')):
            r = _ineq_steps(a0, angle_mode)
            if r:
                return r
        r = _eq_steps(a0 if '=' in a0 else a0 + ' = 0', v, method_idx, angle_mode)
        if r:
            return r
    for sep in (';', ','):
        if sep in s:
            sp = _split(s, sep)
            if len(sp) == 2 and '=' in sp[0] and '=' in sp[1]:
                r = _sys2_steps(sp[0], sp[1], method_idx)
                if r:
                    return r
    if any(o in s for o in ('<=', '>=', '<', '>')):
        r = _ineq_steps(s, angle_mode)
        if r:
            return r
    if '=' in s:
        r = _eq_steps(s, None, method_idx, angle_mode)
        if r:
            return r
    sp = _split(s, '/')
    if len(sp) == 2:
        r = poly_div_steps(sp[0], sp[1], None, method_idx)
        if r and r.get('has_steps'):
            return r
    return _no('', s)


def explain_steps(text, env=None, method_idx=0, angle_mode='rad', known_ans=None):
    global _DEFER_2D, _STEP_DEPTH, _KNOWN_PROB, _KNOWN_ANS
    _STEP_DEPTH += 1
    top = (_STEP_DEPTH == 1)
    hw = top and (getattr(gc, 'mem_free', None) is not None)
    if top:
        _DEFER_2D = True
        _KNOWN_PROB = _norm(text).replace(' ', '') if known_ans else None
        _KNOWN_ANS = str(known_ans) if known_ans else None
    try:
        res = _explain_dispatch(text, env, method_idx, angle_mode)
    finally:
        _STEP_DEPTH -= 1
        if top:
            _DEFER_2D = False
            _KNOWN_PROB = None
            _KNOWN_ANS = None
    if top:
        if hw:
            _evict_step_mods(('festfac', 'festalg', 'festcal', 'festlim', 'fepksr', 'fepkvc', 'fepkde', 'fepkst', 'fenum'))
        res = _resolve_deferred_2d(res, hw)
    return res
