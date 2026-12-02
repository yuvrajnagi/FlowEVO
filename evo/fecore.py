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
    import febase
    return febase.iroot_exact(n, k)

def _format_float(val, digits=6):
    if math.isnan(val) or math.isinf(val): return None
    if val == 0.0: return '0'
    av = abs(val)
    s = ('{:.' + str(digits) + 'g}').format(val)
    if av >= 1e10 or av < 1e-4: return s.replace('e+0', 'e').replace('e+', 'e').replace('e-0', 'e-')
    if 'e' not in s and '.' in s: s = s.rstrip('0').rstrip('.')
    return '0' if s == '-0' else s

def _skey(e):
    t = e.tag
    if t in ('int', 'flt'): return str(e.v)
    if t == 'rat': return '%d/%d' % (e.p, e.q)
    if t == 'sym': return e.name
    if t == 'str': return e.text
    if t == 'pow': return _skey(e.base) + '^' + _skey(e.exp)
    if t == 'mul': return '*'.join(_skey(x) for x in e.factors)
    if t == 'add': return '+'.join(_skey(x) for x in e.terms)
    if t == 'call': return e.name + '(' + ','.join(_skey(x) for x in e.args) + ')'
    return t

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

class _Seq(Expr):
    __slots__ = ('items', '_h')
    def __init__(self, items):
        self.items = tuple(items)
        self._h = hash((self.tag, self.items))
    def __eq__(self, o): return type(o) is type(self) and self._h == o._h and self.items == o.items
    def __hash__(self): return self._h

class Vec(_Seq): tag = 'vec'
class Lst(_Seq): tag = 'lst'
List = Lst
class Set(_Seq): tag = 'set'

class Mat(Expr):
    __slots__ = ('rows', '_h')
    tag = 'mat'
    def __init__(self, rows):
        self.rows = tuple(tuple(r) for r in rows)
        self._h = hash(('m', self.rows))
    def __eq__(self, o): return isinstance(o, Mat) and self._h == o._h and self.rows == o.rows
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
    if a.tag == 'flt' or b.tag == 'flt': return Flt(num_val(a) + num_val(b))
    p1, q1 = num_as_rat(a); p2, q2 = num_as_rat(b)
    return mk_rat(p1 * q2 + p2 * q1, q1 * q2)

def _num_mul(a, b):
    if a.tag == 'flt' or b.tag == 'flt': return Flt(num_val(a) * num_val(b))
    p1, q1 = num_as_rat(a); p2, q2 = num_as_rat(b)
    return mk_rat(p1 * p2, q1 * q2)

def _num_neg(a):
    t = a.tag
    return Int(-a.v) if t == 'int' else (Rat(-a.p, a.q) if t == 'rat' else (Flt(-a.v) if t == 'flt' else mk_mul((NEG_ONE, a))))

def _num_inv(a):
    if is_zero(a): return UNDEF
    t = a.tag
    return mk_rat(1, a.v) if t == 'int' else (mk_rat(a.q, a.p) if t == 'rat' else (Flt(1.0 / a.v) if t == 'flt' else mk_pow(a, NEG_ONE)))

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

def _ch(e):
    t = e.tag
    if t == 'add': return e.terms
    if t == 'mul': return e.factors
    if t == 'pow': return (e.base, e.exp)
    if t == 'call': return e.args
    if t == 'rel': return (e.lhs, e.rhs)
    if t in ('lst', 'vec', 'set'): return e.items
    if t == 'mat': return tuple(c for r in e.rows for c in r)
    return ()

def has_sym(e, name):
    return (e.name == name) if e.tag == 'sym' else any(has_sym(x, name) for x in _ch(e))

def free_vars(e, out=None):
    if out is None: out = set()
    t = e.tag
    if t == 'sym':
        if e.name not in CONST_NAMES and e.name != 'C': out.add(e.name)
    elif t == 'call' and e.name in ('integrate', 'sum', 'limit', 'riemann') and len(e.args) >= 2 and e.args[1].tag == 'sym':
        sub = free_vars(e.args[0]); sub.discard(e.args[1].name); out.update(sub)
        for a in e.args[2:]: free_vars(a, out)
    else:
        for x in _ch(e): free_vars(x, out)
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
    if t in ('lst', 'vec', 'set'): return type(e)(tuple(subst(x, var_name, val) for x in e.items))
    if t == 'mat': return Mat(tuple(tuple(subst(c, var_name, val) for c in r) for r in e.rows))
    return e

def expr_size(e):
    return 1 + sum(expr_size(x) for x in _ch(e))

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
    import febase
    return febase._pow_exact_rat(p, q, a, b)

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
        if e.base == E: return (3, 0, _skey(e.exp))
        if bt == 'sym': return (2, 0, e.base.name)
        if is_exact_num(e.base): return (4, 0, _skey(e))
        if bt == 'call': return (4, _TRIG_ORD.get(e.base.name, 10), _skey(e))
        if bt == 'add': return (5, expr_size(e.base), _skey(e))
    if t == 'call': return (4, _TRIG_ORD.get(e.name, 10), _skey(e))
    if t == 'add': return (5, expr_size(e), _skey(e))
    return (6, 0, _skey(e))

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
        return (2, 0, '~i', 0, 1, _skey(core))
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
        if hv: return (0, -tot, pvar or 'z', -pdeg, 0, _skey(core))
    if ct == 'call' and core.name == 'O': return (3, 0, '~O', 0, 0, _skey(core))
    return (0, 0, '~', 0, 0, _skey(core))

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

# ---- Lazy Delegators to febase / feparse / fefmt / fesimp ----

_EXTRA_FUNCS = set()

def register_func_name(name): _EXTRA_FUNCS.add(name)
def simplify_radical_int(n, k=2): import febase; return febase.simplify_radical_int(n, k)
def eval_call_basic(name, args, angle_mode='rad'):
    name = {'arcsin': 'asin', 'arccos': 'acos', 'arctan': 'atan'}.get(name, name)
    if len(args) == 1:
        a = args[0]
        if name == 'exp': return mk_pow(E, a)
        if name == 'sqrt': return mk_pow(a, HALF)
        if name == 'ln':
            if a == ONE: return ZERO
            if a == E: return ONE
            if a.tag == 'pow' and a.base == E: return a.exp
            if is_zero(a): return NEG_OO
            if is_inf(a) == 1: return OO
        if name in ('sin', 'cos', 'tan') and is_zero(a):
            return ONE if name == 'cos' else ZERO
        if free_vars(a):
            if name == 'abs':
                if a.tag == 'call' and a.name == 'abs': return a
                if a.tag == 'mul' and is_num(a.factors[0]) and is_neg_num(a.factors[0]): return Call('abs', (mk_neg(a),))
                return Call('abs', (a,))
            if name in ('sin', 'cos', 'tan', 'csc', 'sec', 'cot'):
                if a.tag == 'mul' and is_num(a.factors[0]) and is_neg_num(a.factors[0]):
                    pa = mk_neg(a)
                    return Call(name, (pa,)) if name in ('cos', 'sec') else mk_neg(Call(name, (pa,)))
                return Call(name, (a,))
            if name in ('ln', 'log', 'asin', 'acos', 'atan', 'sinh', 'cosh', 'tanh', 'fact', 'floor', 'ceil'):
                return Call(name, (a,))
    import febase
    return febase.eval_call_basic(name, args, angle_mode)
def eval_complex(expr, var_map=None, angle_mode='rad'): import febase; return febase.eval_complex(expr, var_map, angle_mode)
def eval_num_ast(expr_or_text, var_map=None, env=None, angle_mode='rad'):
    if isinstance(expr_or_text, Expr) and is_num(expr_or_text): return num_val(expr_or_text)
    import febase; return febase.eval_num_ast(expr_or_text, var_map, env, angle_mode)
eval_num = eval_num_ast
def parse_expr(text, angle_mode='rad'): import feparse; return feparse.parse_expr(text, angle_mode)
def parse_expr_info(text, angle_mode='rad'): import feparse; return feparse.parse_expr_info(text, angle_mode)
def to_str(expr, is_antideriv=False): import fefmt; return fefmt.to_str(expr, is_antideriv)
def approx_str(expr, digits=6, angle_mode='rad'): import fefmt; return fefmt.approx_str(expr, digits, angle_mode)
def to_2d(expr, is_antideriv=False): import fefmt; return fefmt.to_2d(expr, is_antideriv)
