# FlowEvo symbolic AST, exact arithmetic, parser, textbook formatter, and 2D spec builder.
# Pure CircuitPython-compatible Python (imports only math).

import math

# ---- Integer & Rational Helpers ----

def igcd(a, b):
    a, b = abs(a), abs(b)
    while b:
        a, b = b, a % b
    return a

def ilcm(a, b):
    return 0 if (a == 0 or b == 0) else abs(a // igcd(a, b) * b)

def isqrt_floor(n):
    if n < 0:
        return -1
    if n < 2:
        return n
    x = 1 << ((n.bit_length() + 1) >> 1)
    while True:
        y = (x + n // x) >> 1
        if y >= x:
            return x
        x = y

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

def _format_float(val, digits=6):
    if math.isnan(val) or math.isinf(val):
        return None
    if val == 0.0:
        return '0'
    av = abs(val)
    s = ('{:.' + str(digits) + 'g}').format(val)
    if av >= 1e10 or av < 1e-4:
        return s.replace('e+0', 'e').replace('e+', 'e').replace('e-0', 'e-')
    if 'e' not in s and '.' in s:
        s = s.rstrip('0').rstrip('.')
    return '0' if s == '-0' else s

def exact_sci_parts(num, den=1):
    if num == 0:
        return ('0', 0)
    neg = (num < 0) ^ (den < 0)
    num, den = abs(num), abs(den)
    g = igcd(num, den)
    num //= g
    den //= g
    c2 = c5 = 0
    while (den & 1) == 0:
        den >>= 1
        c2 += 1
    while den % 5 == 0:
        den //= 5
        c5 += 1
    if den != 1:
        return None
    k = c2 if c2 > c5 else c5
    if k > c2:
        num *= 1 << (k - c2)
    elif k > c5:
        num *= 5 ** (k - c5)
    s = str(num)
    e10 = len(s) - 1 - k
    st = s.rstrip('0')
    if len(st) > 12:
        return None
    m = st if len(st) == 1 else st[0] + '.' + st[1:]
    return (('-' + m) if neg else m, e10)

# ---- Symbolic AST Classes ----

class Expr:
    __slots__ = ()
    tag = 'expr'
    def __add__(self, o): return mk_add((self, _coerce(o)))
    def __radd__(self, o): return mk_add((_coerce(o), self))
    def __sub__(self, o): return mk_add((self, mk_neg(_coerce(o))))
    def __rsub__(self, o): return mk_add((_coerce(o), mk_neg(self)))
    def __mul__(self, o): return mk_mul((self, _coerce(o)))
    def __rmul__(self, o): return mk_mul((_coerce(o), self))
    def __truediv__(self, o): return mk_div(self, _coerce(o))
    def __rtruediv__(self, o): return mk_div(_coerce(o), self)
    def __pow__(self, o): return mk_pow(self, _coerce(o))
    def __rpow__(self, o): return mk_pow(_coerce(o), self)
    def __neg__(self): return mk_neg(self)
    def __pos__(self): return self
    def __repr__(self): return to_str(self)

class Int(Expr):
    __slots__ = ('v',)
    tag = 'int'
    def __init__(self, v): self.v = int(v)
    def __eq__(self, o): return isinstance(o, Int) and self.v == o.v
    def __hash__(self): return hash(('i', self.v))

class Rat(Expr):
    __slots__ = ('p', 'q')
    tag = 'rat'
    def __init__(self, p, q):
        if q == 0: raise ZeroDivisionError('division by zero')
        if q < 0: p, q = -p, -q
        g = igcd(p, q)
        self.p, self.q = p // g, q // g
    def __eq__(self, o): return isinstance(o, Rat) and self.p == o.p and self.q == o.q
    def __hash__(self): return hash(('r', self.p, self.q))

class Flt(Expr):
    __slots__ = ('v',)
    tag = 'flt'
    def __init__(self, v): self.v = float(v)
    def __eq__(self, o): return isinstance(o, Flt) and self.v == o.v
    def __hash__(self): return hash(('f', self.v))

class Sym(Expr):
    __slots__ = ('name',)
    tag = 'sym'
    def __init__(self, name): self.name = name
    def __eq__(self, o): return isinstance(o, Sym) and self.name == o.name
    def __hash__(self): return hash(('s', self.name))

class Add(Expr):
    __slots__ = ('terms', '_h')
    tag = 'add'
    def __init__(self, terms):
        self.terms = tuple(terms)
        self._h = hash(('+', self.terms))
    def __eq__(self, o): return isinstance(o, Add) and self._h == o._h and self.terms == o.terms
    def __hash__(self): return self._h

class Mul(Expr):
    __slots__ = ('factors', '_h')
    tag = 'mul'
    def __init__(self, factors):
        self.factors = tuple(factors)
        self._h = hash(('*', self.factors))
    def __eq__(self, o): return isinstance(o, Mul) and self._h == o._h and self.factors == o.factors
    def __hash__(self): return self._h

class Pow(Expr):
    __slots__ = ('base', 'exp', '_h')
    tag = 'pow'
    def __init__(self, base, exp):
        self.base, self.exp = base, exp
        self._h = hash(('^', base, exp))
    def __eq__(self, o): return isinstance(o, Pow) and self._h == o._h and self.base == o.base and self.exp == o.exp
    def __hash__(self): return self._h

class Call(Expr):
    __slots__ = ('name', 'args', '_h')
    tag = 'call'
    def __init__(self, name, args):
        self.name, self.args = name, tuple(args)
        self._h = hash(('c', name, self.args))
    def __eq__(self, o): return isinstance(o, Call) and self._h == o._h and self.name == o.name and self.args == o.args
    def __hash__(self): return self._h

class Rel(Expr):
    __slots__ = ('op', 'lhs', 'rhs', '_h')
    tag = 'rel'
    def __init__(self, op, lhs, rhs):
        self.op, self.lhs, self.rhs = op, lhs, rhs
        self._h = hash(('=', op, lhs, rhs))
    def __eq__(self, o): return isinstance(o, Rel) and self._h == o._h and self.op == o.op and self.lhs == o.lhs and self.rhs == o.rhs
    def __hash__(self): return self._h

def Eq(lhs, rhs): return Rel('=', lhs, rhs)
def Ineq(op, lhs, rhs): return Rel(op, lhs, rhs)

class Vec(Expr):
    __slots__ = ('items', '_h')
    tag = 'vec'
    def __init__(self, items):
        self.items = tuple(items)
        self._h = hash(('v', self.items))
    def __eq__(self, o): return isinstance(o, Vec) and self._h == o._h and self.items == o.items
    def __hash__(self): return self._h

class Mat(Expr):
    __slots__ = ('rows', '_h')
    tag = 'mat'
    def __init__(self, rows):
        self.rows = tuple(tuple(r) for r in rows)
        self._h = hash(('m', self.rows))
    def __eq__(self, o): return isinstance(o, Mat) and self._h == o._h and self.rows == o.rows
    def __hash__(self): return self._h

class Lst(Expr):
    __slots__ = ('items', '_h')
    tag = 'lst'
    def __init__(self, items):
        self.items = tuple(items)
        self._h = hash(('l', self.items))
    def __eq__(self, o): return isinstance(o, Lst) and self._h == o._h and self.items == o.items
    def __hash__(self): return self._h

List = Lst

class Set(Expr):
    __slots__ = ('items', '_h')
    tag = 'set'
    def __init__(self, items):
        self.items = tuple(items)
        self._h = hash(('S', self.items))
    def __eq__(self, o): return isinstance(o, Set) and self._h == o._h and self.items == o.items
    def __hash__(self): return self._h

class Str(Expr):
    __slots__ = ('text',)
    tag = 'str'
    def __init__(self, text): self.text = str(text)
    def __eq__(self, o): return isinstance(o, Str) and self.text == o.text
    def __hash__(self): return hash(('T', self.text))

ZERO = Int(0)
ONE = Int(1)
NEG_ONE = Int(-1)
TWO = Int(2)
HALF = Rat(1, 2)
NEG_HALF = Rat(-1, 2)
PI = Sym('pi')
E = Sym('e')
I = Sym('i')
OO = Sym('oo')
NEG_OO = Mul((NEG_ONE, OO))
UNDEF = Sym('undef')
CONST_NAMES = {'pi', 'e', 'i', 'oo', 'undef'}

def _coerce(x):
    if isinstance(x, Expr): return x
    if isinstance(x, int): return Int(x)
    if isinstance(x, float): return Flt(x)
    if isinstance(x, str): return Sym(x)
    raise TypeError('Bad expr')

def is_num(e): return e.tag in ('int', 'rat', 'flt')
def is_exact_num(e): return e.tag in ('int', 'rat')
def is_zero(e): return (e.tag == 'int' and e.v == 0) or (e.tag == 'flt' and e.v == 0.0)
def is_one(e): return (e.tag == 'int' and e.v == 1) or (e.tag == 'flt' and e.v == 1.0)
def is_neg_one(e): return (e.tag == 'int' and e.v == -1) or (e.tag == 'flt' and e.v == -1.0)
def num_as_rat(e): return (e.v, 1) if e.tag == 'int' else ((e.p, e.q) if e.tag == 'rat' else None)
def num_val(e): return float(e.v) if e.tag == 'int' else (e.p / e.q if e.tag == 'rat' else (e.v if e.tag == 'flt' else None))
def is_neg_num(e): return (e.tag == 'int' and e.v < 0) or (e.tag == 'rat' and e.p < 0) or (e.tag == 'flt' and e.v < 0.0)
def is_inf(e):
    if e == OO: return 1
    if e.tag == 'mul' and len(e.factors) == 2 and e.factors[0] == NEG_ONE and e.factors[1] == OO: return -1
    return 0

def mk_rat(p, q=1):
    if q == 0: return UNDEF
    if p == 0: return ZERO
    if q < 0: p, q = -p, -q
    g = igcd(p, q)
    p //= g
    q //= g
    return Int(p) if q == 1 else Rat(p, q)

def _num_add(a, b):
    if a.tag == 'flt' or b.tag == 'flt':
        return Flt(num_val(a) + num_val(b))
    p1, q1 = num_as_rat(a)
    p2, q2 = num_as_rat(b)
    return mk_rat(p1 * q2 + p2 * q1, q1 * q2)

def _num_mul(a, b):
    if a.tag == 'flt' or b.tag == 'flt':
        return Flt(num_val(a) * num_val(b))
    p1, q1 = num_as_rat(a)
    p2, q2 = num_as_rat(b)
    return mk_rat(p1 * p2, q1 * q2)

def _num_neg(a):
    if a.tag == 'int': return Int(-a.v)
    if a.tag == 'rat': return Rat(-a.p, a.q)
    if a.tag == 'flt': return Flt(-a.v)
    return mk_mul((NEG_ONE, a))

def _num_inv(a):
    if is_zero(a): return UNDEF
    if a.tag == 'int': return mk_rat(1, a.v)
    if a.tag == 'rat': return mk_rat(a.q, a.p)
    if a.tag == 'flt': return Flt(1.0 / a.v)
    return mk_pow(a, NEG_ONE)

def _as_complex_pair(e):
    if is_num(e): return (e, ZERO)
    if e == I: return (ZERO, ONE)
    if e.tag == 'mul' and len(e.factors) == 2 and is_num(e.factors[0]) and e.factors[1] == I:
        return (ZERO, e.factors[0])
    if e.tag == 'add' and len(e.terms) == 2:
        t0, t1 = e.terms
        for a, b in ((t0, t1), (t1, t0)):
            if is_num(a):
                if b == I: return (a, ONE)
                if b.tag == 'mul' and len(b.factors) == 2 and is_num(b.factors[0]) and b.factors[1] == I:
                    return (a, b.factors[0])
    return None

def _mk_complex(re, im):
    if is_zero(im): return re
    imp = I if is_one(im) else Mul((im, I))
    return imp if is_zero(re) else Add((re, imp))

def has_sym(e, name):
    t = e.tag
    if t == 'sym': return e.name == name
    if t == 'add': return any(has_sym(x, name) for x in e.terms)
    if t == 'mul': return any(has_sym(x, name) for x in e.factors)
    if t == 'pow': return has_sym(e.base, name) or has_sym(e.exp, name)
    if t == 'call': return any(has_sym(x, name) for x in e.args)
    if t == 'rel': return has_sym(e.lhs, name) or has_sym(e.rhs, name)
    if t in ('lst', 'vec', 'set'): return any(has_sym(x, name) for x in e.items)
    if t == 'mat': return any(has_sym(c, name) for r in e.rows for c in r)
    return False

def free_vars(e, out=None):
    if out is None: out = set()
    t = e.tag
    if t == 'sym':
        if e.name not in CONST_NAMES and e.name != 'C':
            out.add(e.name)
    elif t == 'add':
        for x in e.terms: free_vars(x, out)
    elif t == 'mul':
        for x in e.factors: free_vars(x, out)
    elif t == 'pow':
        free_vars(e.base, out); free_vars(e.exp, out)
    elif t == 'call':
        if e.name in ('integrate', 'sum', 'limit', 'riemann') and len(e.args) >= 2 and e.args[1].tag == 'sym':
            sub = free_vars(e.args[0])
            sub.discard(e.args[1].name)
            out.update(sub)
            for a in e.args[2:]: free_vars(a, out)
        else:
            for a in e.args: free_vars(a, out)
    elif t == 'rel':
        free_vars(e.lhs, out); free_vars(e.rhs, out)
    elif t in ('lst', 'vec', 'set'):
        for x in e.items: free_vars(x, out)
    elif t == 'mat':
        for r in e.rows:
            for c in r: free_vars(c, out)
    return out

def subst(e, var_name, val):
    t = e.tag
    if t == 'sym': return val if e.name == var_name else e
    if t in ('int', 'rat', 'flt', 'str'): return e
    if t == 'add': return mk_add([subst(x, var_name, val) for x in e.terms])
    if t == 'mul': return mk_mul([subst(x, var_name, val) for x in e.factors])
    if t == 'pow': return mk_pow(subst(e.base, var_name, val), subst(e.exp, var_name, val))
    if t == 'call':
        if e.name in ('integrate', 'sum', 'limit') and len(e.args) >= 2 and e.args[1].tag == 'sym' and e.args[1].name == var_name:
            return Call(e.name, (e.args[0], e.args[1]) + tuple(subst(a, var_name, val) for a in e.args[2:]))
        return eval_call_basic(e.name, tuple(subst(a, var_name, val) for a in e.args))
    if t == 'rel': return Rel(e.op, subst(e.lhs, var_name, val), subst(e.rhs, var_name, val))
    if t == 'lst': return Lst(tuple(subst(x, var_name, val) for x in e.items))
    if t == 'vec': return Vec(tuple(subst(x, var_name, val) for x in e.items))
    if t == 'set': return Set(tuple(subst(x, var_name, val) for x in e.items))
    if t == 'mat': return Mat(tuple(tuple(subst(c, var_name, val) for c in r) for r in e.rows))
    return e

def expr_size(e):
    t = e.tag
    if t in ('int', 'rat', 'flt', 'sym', 'str'): return 1
    if t == 'add': return 1 + sum(expr_size(x) for x in e.terms)
    if t == 'mul': return 1 + sum(expr_size(x) for x in e.factors)
    if t == 'pow': return 1 + expr_size(e.base) + expr_size(e.exp)
    if t == 'call': return 1 + sum(expr_size(x) for x in e.args)
    if t == 'rel': return 1 + expr_size(e.lhs) + expr_size(e.rhs)
    if t in ('lst', 'vec', 'set'): return 1 + sum(expr_size(x) for x in e.items)
    if t == 'mat': return 1 + sum(expr_size(c) for r in e.rows for c in r)
    return 1

# ---- Canonical Constructors ----

def mk_neg(e):
    if is_num(e): return _num_neg(e)
    if e == UNDEF: return UNDEF
    if e.tag == 'mul':
        if is_num(e.factors[0]):
            c = _num_neg(e.factors[0])
            if is_one(c): return e.factors[1] if len(e.factors) == 2 else Mul(e.factors[1:])
            return Mul((c,) + e.factors[1:])
        return Mul((NEG_ONE,) + e.factors)
    if e.tag == 'add': return mk_add([mk_neg(x) for x in e.terms])
    return Mul((NEG_ONE, e))

def mk_sub(a, b): return mk_add((a, mk_neg(b)))

def mk_div(a, b):
    if is_zero(b): return UNDEF
    if is_zero(a): return ZERO
    if is_one(b): return a
    if is_neg_one(b): return mk_neg(a)
    if is_num(a) and is_num(b): return _num_mul(a, _num_inv(b))
    ca, cb = _as_complex_pair(a), _as_complex_pair(b)
    if ca is not None and cb is not None and not is_zero(cb[1]):
        ar, ai = ca
        br, bi = cb
        den = _num_add(_num_mul(br, br), _num_mul(bi, bi))
        re = _num_mul(_num_add(_num_mul(ar, br), _num_mul(ai, bi)), _num_inv(den))
        im = _num_mul(_num_add(_num_mul(ai, br), _num_neg(_num_mul(ar, bi))), _num_inv(den))
        return _mk_complex(re, im)
    return mk_mul((a, mk_pow(b, NEG_ONE)))

def _pow_exact_int(p, q, n):
    if n == 0: return ONE
    if n < 0:
        if p == 0: return UNDEF
        p, q, n = q, p, -n
        if q < 0: p, q = -p, -q
    if p == 0: return ZERO
    if q == 1 and abs(p) == 1: return ONE if (p == 1 or (n & 1) == 0) else NEG_ONE
    if max(abs(p).bit_length(), q.bit_length()) * n > 6000: return None
    return mk_rat(p ** n, q ** n)

def _pow_exact_rat(p, q, a, b):
    if p == 0: return ZERO if a > 0 else UNDEF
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
        if r is not None: return r
    if rem * max(p.bit_length(), q.bit_length()) < 200 and (b - rem) * q.bit_length() < 200:
        rad_n = (p ** rem) * (q ** (b - rem))
        out_r, rem_r = simplify_radical_int(rad_n, b)
        pref = _pow_exact_int(p, q, whole)
        if pref is None: return None
        coeff = _num_mul(pref, mk_rat(out_r, q))
        if rem_r == 1: return coeff
        rad = Pow(Int(rem_r), Rat(1, b))
        return rad if is_one(coeff) else Mul((coeff, rad))
    return None

def mk_pow(base, exp):
    if base == UNDEF or exp == UNDEF: return UNDEF
    if is_zero(exp): return UNDEF if (is_zero(base) or is_inf(base)) else ONE
    if is_one(exp): return base
    if is_one(base) and not is_inf(exp): return ONE
    if is_zero(base):
        if is_num(exp): return ZERO if not is_neg_num(exp) else UNDEF
    ib = is_inf(base)
    if ib and is_num(exp):
        ev = num_val(exp)
        if ev < 0: return ZERO
        if ev > 0:
            if ib > 0: return OO
            if exp.tag == 'int': return OO if (exp.v & 1) == 0 else NEG_OO
    if base == I and exp.tag == 'int':
        return (ONE, I, NEG_ONE, Mul((NEG_ONE, I)))[exp.v & 3]
    if base == E:
        if exp.tag == 'call' and exp.name == 'ln' and len(exp.args) == 1:
            return exp.args[0]
        if exp.tag == 'mul' and len(exp.factors) == 2 and is_exact_num(exp.factors[0]):
            f1 = exp.factors[1]
            if f1.tag == 'call' and f1.name == 'ln' and len(f1.args) == 1:
                return mk_pow(f1.args[0], exp.factors[0])
        ie = is_inf(exp)
        if ie == 1: return OO
        if ie == -1: return ZERO
    if is_exact_num(base) and exp.tag == 'int':
        r = _pow_exact_int(*num_as_rat(base), exp.v)
        if r is not None: return r
    if is_exact_num(base) and exp.tag == 'rat':
        r = _pow_exact_rat(*num_as_rat(base), exp.p, exp.q)
        if r is not None: return r
    if is_num(base) and is_num(exp) and (base.tag == 'flt' or exp.tag == 'flt'):
        bv, ev = num_val(base), num_val(exp)
        if bv < 0:
            if exp.tag == 'int': return Flt(bv ** exp.v)
            if exp.tag == 'rat' and (exp.q & 1):
                r = abs(bv) ** (exp.p / exp.q)
                return Flt(-r if (exp.p & 1) else r)
            if abs(ev - 0.5) < 1e-12: return mk_mul((Flt(math.sqrt(-bv)), I))
            return UNDEF
        if bv == 0.0 and ev < 0: return UNDEF
        try: return Flt(bv ** ev)
        except Exception: return UNDEF
    if exp.tag == 'int' and abs(exp.v) <= 12:
        cp = _as_complex_pair(base)
        if cp is not None and not is_zero(cp[1]):
            if exp.v < 0: return mk_div(ONE, mk_pow(base, Int(-exp.v)))
            acc, cur, k = ONE, base, exp.v
            while k:
                if k & 1: acc = mk_mul((acc, cur))
                k >>= 1
                if k: cur = mk_mul((cur, cur))
            return acc
    if base.tag == 'pow':
        if exp.tag == 'int' or base.base == E:
            return mk_pow(base.base, mk_mul((base.exp, exp)))
        if is_exact_num(base.base) and not is_neg_num(base.base) and is_exact_num(base.exp) and is_exact_num(exp):
            return mk_pow(base.base, _num_mul(base.exp, exp))
    if base.tag == 'mul' and exp.tag == 'int':
        return mk_mul([mk_pow(f, exp) for f in base.factors])
    if base.tag == 'mul' and exp.tag == 'rat' and is_exact_num(base.factors[0]):
        c = base.factors[0]
        if not is_neg_num(c) and not is_one(c):
            rest = base.factors[1] if len(base.factors) == 2 else Mul(base.factors[1:])
            return mk_mul((mk_pow(c, exp), Pow(rest, exp)))
    return Pow(base, exp)

_TRIG_ORD = {'sin': 1, 'cos': 2, 'sec': 3, 'csc': 4, 'tan': 5, 'cot': 6}

def _factor_sort_key(e):
    t = e.tag
    if t in ('int', 'rat', 'flt'): return (0, 0, '')
    if e == PI: return (1, 0, 'pi')
    if e == I: return (1, 1, 'i')
    if t == 'sym': return (2, 0, e.name)
    if t == 'pow':
        bt = e.base.tag
        if e.base == PI: return (1, 0, 'pi')
        if e.base == E: return (3, 0, to_str(e.exp))
        if bt == 'sym': return (2, 0, e.base.name)
        if is_exact_num(e.base): return (4, 0, to_str(e))
        if bt == 'call': return (4, _TRIG_ORD.get(e.base.name, 10), to_str(e))
        if bt == 'add': return (5, expr_size(e.base), to_str(e))
    if t == 'call': return (4, _TRIG_ORD.get(e.name, 10), to_str(e))
    if t == 'add': return (5, expr_size(e), to_str(e))
    return (6, 0, to_str(e))

def mk_mul(factors):
    flat = []
    for f in factors:
        if f == UNDEF: return UNDEF
        if f.tag == 'mul': flat.extend(f.factors)
        else: flat.append(f)
    if not flat: return ONE
    coeff, inf_s, other = ONE, 0, []
    for f in flat:
        if is_zero(f):
            if inf_s or any(r == UNDEF or is_inf(r) for r in flat): return UNDEF
            return ZERO
        if f == OO: inf_s = 1
        elif is_num(f): coeff = _num_mul(coeff, f)
        else: other.append(f)
    if inf_s:
        if is_zero(coeff): return UNDEF
        if not other: return NEG_OO if is_neg_num(coeff) else OO
    # Pure complex product (at least two complex factors)
    if len(other) >= 2:
        ca, rest_nc, cnt = None, [], 0
        for f in other:
            cp = _as_complex_pair(f)
            if cp is not None:
                cnt += 1
                if ca is None:
                    ca = cp
                else:
                    ar, ai = ca
                    br, bi = cp
                    ca = (_num_add(_num_mul(ar, br), _num_neg(_num_mul(ai, bi))),
                          _num_add(_num_mul(ar, bi), _num_mul(ai, br)))
            else:
                rest_nc.append(f)
        if cnt >= 2:
            return mk_mul([coeff, _mk_complex(ca[0], ca[1])] + rest_nc)
    pow_map, pow_ord, rads = {}, [], []
    for f in other:
        b, ex = (f.base, f.exp) if f.tag == 'pow' else (f, ONE)
        if b.tag == 'int' and b.v > 1 and ex == HALF:
            rads.append(b.v)
            continue
        if b in pow_map:
            pow_map[b] = mk_add((pow_map[b], ex))
        else:
            pow_map[b] = ex
            pow_ord.append(b)
    res_f = []
    if rads:
        pr = 1
        for v in rads: pr *= v
        outr, remr = simplify_radical_int(pr, 2)
        if outr != 1: coeff = _num_mul(coeff, Int(outr))
        if remr != 1:
            rb = Int(remr)
            if rb in pow_map: pow_map[rb] = mk_add((pow_map[rb], HALF))
            else: res_f.append(Pow(rb, HALF))
    for b in pow_ord:
        ex = pow_map[b]
        if is_zero(ex): continue
        p = mk_pow(b, ex)
        if is_num(p): coeff = _num_mul(coeff, p)
        elif p.tag == 'mul':
            for sf in p.factors:
                if is_num(sf): coeff = _num_mul(coeff, sf)
                else: res_f.append(sf)
        else: res_f.append(p)
    if is_zero(coeff): return ZERO
    # Distribute scalar over pure complex sum (a + b*i), NOT over bare I!
    if len(res_f) == 1 and res_f[0].tag == 'add' and not is_one(coeff):
        cp = _as_complex_pair(res_f[0])
        if cp is not None:
            return _mk_complex(_num_mul(coeff, cp[0]), _num_mul(coeff, cp[1]))
    res_f.sort(key=_factor_sort_key)
    if inf_s: res_f.append(OO)
    if not res_f: return coeff
    if not is_one(coeff): res_f.insert(0, coeff)
    return res_f[0] if len(res_f) == 1 else Mul(res_f)

def _split_coeff(term):
    if is_num(term): return (term, None)
    if term.tag == 'mul' and is_num(term.factors[0]):
        rest = term.factors[1] if len(term.factors) == 2 else Mul(term.factors[1:])
        return (term.factors[0], rest)
    return (ONE, term)

def _term_poly_deg(e):
    _, core = _split_coeff(e)
    if core is None: return (1, 0, '~', 0, 0, '')
    if core == I or (has_sym(core, 'i') and not free_vars(core)):
        return (2, 0, '~i', 0, 1, to_str(core))
    ct = core.tag
    if ct == 'sym':
        if core.name in CONST_NAMES: return (1, -1, core.name, 0, 0, core.name)
        primes = core.name.count("'")
        return (0, -100 - primes * 50, core.name.rstrip("'"), -100 - primes * 50, 0, core.name)
    if ct == 'pow' and core.base.tag == 'sym' and core.base.name not in CONST_NAMES:
        dv = num_val(core.exp)
        if dv is not None:
            iv = int(dv * 100)
            return (0, -iv, core.base.name, -iv, 0, core.base.name)
    if ct == 'mul':
        tot, pvar, pdeg, hv = 0, None, 0, False
        for f in core.factors:
            if f.tag == 'sym' and f.name not in CONST_NAMES:
                hv = True; tot += 100
                if pvar is None or f.name < pvar: pvar, pdeg = f.name, 100
            elif f.tag == 'pow' and f.base.tag == 'sym' and f.base.name not in CONST_NAMES:
                dv = num_val(f.exp)
                if dv is not None:
                    hv = True; iv = int(dv * 100); tot += iv
                    if pvar is None or f.base.name < pvar: pvar, pdeg = f.base.name, iv
        if hv: return (0, -tot, pvar or 'z', -pdeg, 0, to_str(core))
    if ct == 'call' and core.name == 'O': return (3, 0, '~O', 0, 0, to_str(core))
    return (0, 0, '~', 0, 0, to_str(core))

def mk_add(terms):
    flat = []
    for t in terms:
        if t == UNDEF: return UNDEF
        if t.tag == 'add': flat.extend(t.terms)
        else: flat.append(t)
    if not flat: return ZERO
    num_acc, has_n, ip, ineg = ZERO, False, False, False
    buckets, order = {}, []
    for t in flat:
        it = is_inf(t)
        if it == 1: ip = True; continue
        if it == -1: ineg = True; continue
        c, core = _split_coeff(t)
        if core is None:
            num_acc = _num_add(num_acc, c) if has_n else c
            has_n = True
        elif core in buckets:
            buckets[core] = _num_add(buckets[core], c)
        else:
            buckets[core] = c
            order.append(core)
    if ip and ineg: return UNDEF
    if ip: return OO
    if ineg: return NEG_OO
    res = []
    for core in order:
        c = buckets[core]
        if not is_zero(c):
            res.append(core if is_one(c) else mk_mul((c, core)))
    if has_n and not is_zero(num_acc):
        res.append(num_acc)
    if not res: return ZERO
    if len(res) == 1: return res[0]
    res.sort(key=_term_poly_deg)
    # Textbook 2-term rule (positive first for non-complex binomials: 1 - x, 9 - x^2, sin(x) - x*cos(x))
    if len(res) == 2:
        k0, k1 = _term_poly_deg(res[0]), _term_poly_deg(res[1])
        c0, _ = _split_coeff(res[0])
        c1, _ = _split_coeff(res[1])
        if k0[4] == 0 and k1[4] == 0 and is_neg_num(c0) and not is_neg_num(c1):
            res[0], res[1] = res[1], res[0]
    return Add(res)

# ---- Exact Trig, Log & Built-in Call Simplification ----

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
    elif (p, q) == (1, 4): val = HALF * Pow(TWO, HALF)
    elif (p, q) == (1, 3): val = HALF * Pow(Int(3), HALF)
    elif (p, q) == (1, 12): val = Rat(1, 4) * (Pow(Int(6), HALF) - Pow(TWO, HALF))
    elif (p, q) == (5, 12): val = Rat(1, 4) * (Pow(Int(6), HALF) + Pow(TWO, HALF))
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
    s2 = HALF * Pow(TWO, HALF)
    s3h = HALF * Pow(Int(3), HALF)
    s3t = Rat(1, 3) * Pow(Int(3), HALF)
    s3 = Pow(Int(3), HALF)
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
            if name in ('sin', 'cos', 'tan'):
                return Flt(getattr(math, name)(rad))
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


# ---- Lazy Delegators to feparse (keeps fecore < 28 KB & reduces compile peak) ----

_EXTRA_FUNCS = set()

def register_func_name(name):
    _EXTRA_FUNCS.add(name)

def parse_expr(text, angle_mode="rad"):
    import feparse
    return feparse.parse_expr(text, angle_mode)

def parse_expr_info(text, angle_mode="rad"):
    import feparse
    return feparse.parse_expr_info(text, angle_mode)

def to_str(expr, is_antideriv=False):
    import feparse
    return feparse.to_str(expr, is_antideriv)

def eval_complex(expr, var_map=None, angle_mode="rad"):
    import feparse
    return feparse.eval_complex(expr, var_map, angle_mode)

def approx_str(expr, digits=6, angle_mode="rad"):
    import feparse
    return feparse.approx_str(expr, digits, angle_mode)

def to_2d(expr, is_antideriv=False):
    import feparse
    return feparse.to_2d(expr, is_antideriv)

def _r_add(a, b):
    import feparse
    return feparse._r_add(a, b)

def _r_sub(a, b):
    import feparse
    return feparse._r_sub(a, b)

def _r_mul(a, b):
    import feparse
    return feparse._r_mul(a, b)

def _r_div(a, b):
    import feparse
    return feparse._r_div(a, b)

def poly1_add(a, b):
    import feparse
    return feparse.poly1_add(a, b)

def poly1_mul(a, b):
    import feparse
    return feparse.poly1_mul(a, b)

def poly1_deg(p):
    import feparse
    return feparse.poly1_deg(p)

def poly1_divmod(a, b):
    import feparse
    return feparse.poly1_divmod(a, b)

def poly1_gcd(a, b):
    import feparse
    return feparse.poly1_gcd(a, b)

def expr_to_poly_1var(e, v):
    import feparse
    return feparse.expr_to_poly_1var(e, v)

def poly1_to_expr(p, v):
    import feparse
    return feparse.poly1_to_expr(p, v)

def _monom_mul(m1, m2):
    import feparse
    return feparse._monom_mul(m1, m2)

def expr_to_mpoly(e):
    import feparse
    return feparse.expr_to_mpoly(e)

def mpoly_to_expr(mp):
    import feparse
    return feparse.mpoly_to_expr(mp)

def eval_num_ast(expr_or_text, var_map=None, env=None, angle_mode="rad"):
    import feparse
    return feparse.eval_num_ast(expr_or_text, var_map, env, angle_mode)
