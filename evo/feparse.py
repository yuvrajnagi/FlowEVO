# FlowEvo parser, formatter, numeric evaluator, 2D spec builder & poly utils.
# Pure CircuitPython/MicroPython-compatible Python.

import math
import fecore as _fc
from fecore import (Expr, Int, Rat, Flt, Sym, Pow, Call, Rel, Mat, Lst, Str, ZERO, NEG_ONE, HALF, PI, OO, UNDEF, CONST_NAMES, igcd, is_num, is_exact_num, is_one, is_neg_num, is_inf, mk_rat, mk_neg, mk_pow, mk_mul, mk_add, eval_call_basic, _format_float, _num_neg, exact_sci_parts)

# ---- Lexer & Parser ----

_KF_S = (
    ' sin cos tan csc sec cot asin acos atan arcsin arccos arctan sinh cosh tanh asinh acosh atanh '
    'ln log logb log10 exp sqrt cbrt abs sign floor ceil fact factorial diff derive integrate int '
    'limit lim sum product taylor series maclaurin riemann factor expand simplify partfrac combine '
    'normal ratnormal solve csolve fsolve linsolve nsolve quo rem gcd lcm igcd ilcm ifactor '
    'complete_square csquare approx evalf exact det inv transpose trn rref trace dot cross norm '
    'proj angle grad div curl laplacian desolve ode ode2 ivp analyze area volume arclen surfarea '
    'avgval converges series_test roc ioc seq mean median stdev variance five_num linreg quadreg '
    'expreg powreg lnreg normalpdf normalcdf invnorm tcdf invt ttest tint chi2cdf binompdf '
    'binomcdf poissonpdf poissoncdf nCr nPr comb perm O interval union min max re im conj arg '
)

_KW_S = (
    ' pi oo inf infinity theta Ans ans undef nan true false left right mid midpoint trap trapezoid '
    'simpson lin quad exp pow ln rad deg and or diverges converges dne '
)

def _is_fn(w):
    return ((' ' + w + ' ') in _KF_S) or (w in _fc._EXTRA_FUNCS)

def _is_kw(w):
    return (' ' + w + ' ') in _KW_S

_NORM_CHAR = {
    '\u2212': '-', '\u2013': '-', '\u00d7': '*', '\u00b7': '*', '\u2217': '*', '\u00f7': '/',
    '\u03c0': ' pi ', '\u221e': ' oo ', '\u03b8': ' theta ', '\u221a': ' sqrt ',
    '\u2264': '<=', '\u2265': '>=', '\u2260': '!=', '\u2192': '->',
    '\u2032': "'", '\u2033': "''", '\u222b': ' integrate ', '\u2211': ' sum ',
    '\u00b2': '^2', '\u00b3': '^3', '\u2074': '^4', '\u2075': '^5',
    '\u2076': '^6', '\u2077': '^7', '\u2078': '^8', '\u2079': '^9', '\u2070': '^0', '\u00b9': '^1',
}

def register_func_name(name):
    _fc._EXTRA_FUNCS.add(name)

def _normalize_input(text):
    out = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == '\u207b' and i + 1 < n and text[i + 1] == '\u00b9':
            out.append('^(-1)'); i += 2; continue
        out.append(_NORM_CHAR.get(ch, ch))
        i += 1
    return ''.join(out)

def _parse_number_token(s):
    sl = s.lower()
    if 'e' in sl:
        idx = sl.index('e')
        mant, exp10 = sl[:idx], int(sl[idx + 1:])
        if '.' in mant:
            dot = mant.index('.')
            flen = len(mant) - dot - 1
            digs = mant[:dot] + mant[dot + 1:]
        else:
            flen, digs = 0, mant
        m_int = int(digs) if digs else 0
        ne = exp10 - flen
        if m_int == 0: return (ZERO, True)
        if abs(ne) <= 600:
            return (Int(m_int * (10 ** ne)), True) if ne >= 0 else (mk_rat(m_int, 10 ** (-ne)), True)
        return (Flt(float(s)), True)
    return (Flt(float(s)), False) if '.' in s else (Int(int(s)), False)

def _tokenize(text):
    s = _normalize_input(text)
    toks, i, n, used_sci = [], 0, len(s), False
    while i < n:
        ch = s[i]
        if ch in ' \t\r\n':
            i += 1; continue
        if ch == '"' or (ch == "'" and (not toks or toks[-1][0] in ('(', ',', 'OP', 'REL'))):
            j = i + 1
            while j < n and s[j] != ch: j += 1
            if j < n and (ch == '"' or j - i <= 2):
                toks.append(('STR', s[i + 1:j])); i = j + 1; continue
        if ch == "'":
            j = i
            while j < n and s[j] == "'": j += 1
            toks.append(('PRIME', s[i:j])); i = j; continue
        if ch.isdigit() or (ch == '.' and i + 1 < n and s[i + 1].isdigit()):
            j = i
            while j < n and s[j].isdigit(): j += 1
            if j < n and s[j] == '.':
                j += 1
                while j < n and s[j].isdigit(): j += 1
            if j < n and s[j] in ('e', 'E'):
                k = j + 1
                if k < n and s[k] in ('+', '-'): k += 1
                if k < n and s[k].isdigit():
                    while k < n and s[k].isdigit(): k += 1
                    j = k
            ne, sci = _parse_number_token(s[i:j])
            if sci: used_sci = True
            toks.append(('NUM', ne)); i = j; continue
        if i + 1 < n:
            two = s[i:i + 2]
            if two == '**': toks.append(('OP', '^')); i += 2; continue
            if two in ('<=', '>=', '!=', '=='): toks.append(('REL', '=' if two == '==' else two)); i += 2; continue
            if two == ':=': toks.append(('ASSIGN', ':=')); i += 2; continue
            if two == '->': toks.append(('STO', '->')); i += 2; continue
        if ch in '+-*/^!': toks.append(('OP', ch)); i += 1; continue
        if ch in '=<>': toks.append(('REL', ch)); i += 1; continue
        if ch in '()[],|;': toks.append((ch, ch)); i += 1; continue
        if ch.isalpha() or ch == '_':
            j = i
            while j < n and (s[j].isalnum() or s[j] == '_'): j += 1
            w = s[i:j]
            k = j
            while k < n and s[k] in ' \t': k += 1
            next_lp = (k < n and s[k] == '(')
            if w == 'd' and k < n and s[k] == '/':
                toks.append(('ID', 'd')); i = j; continue
            wl = w.lower()
            if (len(w) == 1 or _is_fn(w) or _is_fn(wl) or _is_kw(w) or _is_kw(wl)
                    or '_' in w or any(c.isdigit() for c in w)):
                toks.append(('ID', w)); i = j; continue
            if len(w) == 2 and w[0] == 'd' and len(toks) >= 2 and toks[-1] == ('OP', '/') and toks[-2] == ('ID', 'd'):
                toks.append(('ID', w)); i = j; continue
            if next_lp:
                done = False
                for p in range(1, len(w)):
                    if _is_fn(w[p:]) or _is_fn(w[p:].lower()):
                        for c in w[:p]: toks.append(('ID', c))
                        toks.append(('ID', w[p:]))
                        done = True; break
                if not done: toks.append(('ID', w))
                i = j; continue
            if len(w) <= 3 and w.isalpha() and w.islower():
                for c in w: toks.append(('ID', c))
            else:
                toks.append(('ID', w))
            i = j; continue
        raise ValueError('Unexpected character: ' + ch)
    return toks, used_sci

def _is_func_call_id(name, toks, idx):
    if _is_fn(name) or _is_fn(name.lower()): return True
    if name in ('f', 'g', 'h', 'F', 'G', 'H', 'r', 'P', 'Q', 'u', 'v'): return True
    if name == 'y':
        j, depth, inner = idx + 2, 1, []
        while j < len(toks) and depth > 0:
            if toks[j][0] == '(': depth += 1
            elif toks[j][0] == ')':
                depth -= 1
                if depth == 0: break
            inner.append(toks[j]); j += 1
        return (not any(t[0] == 'ID' and t[1] == 'y' for t in inner)) and len(inner) <= 3
    if name in ('a', 'b', 's') and idx + 3 < len(toks) and toks[idx + 3][0] == ')':
        ti = toks[idx + 2]
        return ti[0] == 'NUM' or (ti[0] == 'ID' and ti[1] in ('n', 'k', 'i', 't'))
    return len(name) > 1 and name not in ('pi', 'oo', 'inf', 'theta', 'Ans', 'ans')

class _Parser:
    __slots__ = ('toks', 'pos', 'n', 'in_abs', 'angle_mode')
    def __init__(self, toks, angle_mode='rad'):
        self.toks, self.pos, self.n, self.in_abs, self.angle_mode = toks, 0, len(toks), 0, angle_mode

    def peek(self, off=0):
        idx = self.pos + off
        return self.toks[idx] if idx < self.n else ('EOF', '')

    def next(self):
        t = self.peek(); self.pos += 1; return t

    def expect(self, kind, val=None):
        t = self.peek()
        if t[0] != kind or (val is not None and t[1] != val):
            raise ValueError('Expected ' + str(val or kind))
        self.pos += 1; return t

    def parse_top(self):
        e = self.parse_rel()
        t = self.peek()
        if t[0] == 'ASSIGN':
            self.next(); rhs = self.parse_rel()
            if e.tag != 'sym': raise ValueError('Bad assign target')
            return Call('assign', (e, rhs))
        if t[0] == 'STO':
            self.next(); tgt = self.parse_primary()
            if tgt.tag != 'sym': raise ValueError('Bad store target')
            return Call('assign', (tgt, e))
        return e

    def parse_rel(self):
        lhs = self.parse_add()
        rels = []
        while self.peek()[0] == 'REL':
            rels.append((self.next()[1], self.parse_add()))
        if not rels: return lhs
        if len(rels) == 1: return Rel(rels[0][0], lhs, rels[0][1])
        parts, cur = [], lhs
        for op, rhs in rels:
            parts.append(Rel(op, cur, rhs)); cur = rhs
        return Call('and', tuple(parts))

    def parse_add(self):
        terms = [self.parse_mul()]
        while self.peek()[0] == 'OP' and self.peek()[1] in ('+', '-'):
            op = self.next()[1]
            r = self.parse_mul()
            terms.append(r if op == '+' else mk_neg(r))
        return terms[0] if len(terms) == 1 else mk_add(terms)

    def parse_mul(self):
        facs = [self.parse_unary()]
        while True:
            t = self.peek()
            if t == ('OP', '*'): self.next(); facs.append(self.parse_unary())
            elif t == ('OP', '/'): self.next(); facs.append(mk_pow(self.parse_unary(), NEG_ONE))
            elif t[0] in ('ID', '(', '[') or (t[0] == '|' and self.in_abs == 0):
                facs.append(self.parse_pow())
            else: break
        return facs[0] if len(facs) == 1 else mk_mul(facs)

    def parse_unary(self):
        t = self.peek()
        if t == ('OP', '+'): self.next(); return self.parse_unary()
        if t == ('OP', '-'): self.next(); return mk_neg(self.parse_unary())
        return self.parse_pow()

    def parse_pow(self):
        b = self.parse_postfix()
        if self.peek() == ('OP', '^'):
            self.next(); return mk_pow(b, self.parse_unary())
        return b

    def parse_postfix(self):
        e = self.parse_primary()
        while self.peek() == ('OP', '!'):
            self.next(); e = eval_call_basic('fact', (e,), self.angle_mode)
        return e

    def _try_leibniz(self):
        sv = self.pos
        if self.peek() != ('ID', 'd'): return None
        self.next()
        order = 1
        if self.peek() == ('OP', '^'):
            self.next()
            if self.peek()[0] == 'NUM' and self.peek()[1].tag == 'int': order = self.next()[1].v
            else: self.pos = sv; return None
        if self.peek() != ('OP', '/'): self.pos = sv; return None
        self.next()
        t = self.peek()
        if t[0] == 'ID' and len(t[1]) == 2 and t[1][0] == 'd' and t[1][1].isalpha():
            var = Sym(t[1][1]); self.next()
        elif t == ('ID', 'd') and self.peek(1)[0] == 'ID' and len(self.peek(1)[1]) == 1:
            self.next(); var = Sym(self.next()[1])
        else: self.pos = sv; return None
        if order > 1:
            if self.peek() == ('OP', '^') and self.peek(1)[0] == 'NUM' and self.peek(1)[1] == Int(order):
                self.next(); self.next()
            else: self.pos = sv; return None
        if self.peek()[0] in ('(', '['):
            cl = ')' if self.next()[0] == '(' else ']'
            body = self.parse_rel(); self.expect(cl)
        else:
            body = self.parse_mul()
        return Call('diff', (body, var) if order == 1 else (body, var, Int(order)))

    def parse_primary(self):
        if self.peek() == ('ID', 'd'):
            dr = self._try_leibniz()
            if dr is not None: return dr
        t = self.peek()
        if t[0] == 'NUM': self.next(); return t[1]
        if t[0] == 'STR': self.next(); return Str(t[1])
        if t[0] == '(':
            self.next(); e = self.parse_rel(); self.expect(')'); return e
        if t[0] == '|':
            self.next(); self.in_abs += 1; e = self.parse_add(); self.in_abs -= 1; self.expect('|')
            return eval_call_basic('abs', (e,), self.angle_mode)
        if t[0] == '[':
            self.next(); items = []
            if self.peek()[0] != ']':
                items.append(self.parse_rel())
                while self.peek()[0] == ',':
                    self.next()
                    if self.peek()[0] == ']': break
                    items.append(self.parse_rel())
            self.expect(']')
            if items and all(x.tag == 'lst' for x in items):
                cols = len(items[0].items)
                if cols > 0 and all(len(x.items) == cols for x in items):
                    return Mat([x.items for x in items])
            return Lst(items)
        if t[0] == 'ID':
            idx = self.pos; name = self.next()[1]
            if self.peek()[0] == 'PRIME':
                pn = name + self.next()[1]
                return Call(pn, self._parse_args()) if self.peek()[0] == '(' else Sym(pn)
            nl = name.lower()
            if nl == 'pi': return PI
            if nl in ('oo', 'inf', 'infinity'): return OO
            if nl == 'ans': return Sym('Ans')
            if nl == 'undef': return UNDEF
            if nl in ('sin', 'cos', 'tan', 'csc', 'sec', 'cot', 'ln', 'log', 'sinh', 'cosh', 'tanh') and self.peek() == ('OP', '^'):
                sv = self.pos; self.next()
                if self.peek()[0] == '(': self.next(); pex = self.parse_add(); self.expect(')')
                elif self.peek() == ('OP', '-'): self.next(); pex = mk_neg(self.parse_primary())
                else: pex = self.parse_primary()
                if self.peek()[0] == '(':
                    args = self._parse_args()
                    if len(args) == 1 and pex == NEG_ONE and nl in ('sin', 'cos', 'tan'):
                        return eval_call_basic('a' + nl, args, self.angle_mode)
                    return mk_pow(eval_call_basic(nl, args, self.angle_mode), pex)
                self.pos = sv
            if self.peek()[0] == '(' and _is_func_call_id(name, self.toks, idx):
                return self._build_call(name, self._parse_args())
            if nl in ('sqrt', 'sin', 'cos', 'tan', 'csc', 'sec', 'cot', 'ln', 'log') and self.peek()[0] in ('NUM', 'ID'):
                return self._build_call(nl, (self.parse_pow(),))
            return Sym(name)
        raise ValueError('Unexpected token: ' + str(t))

    def _parse_args(self):
        self.expect('('); args = []
        if self.peek()[0] != ')':
            args.append(self._parse_arg())
            while self.peek()[0] == ',':
                self.next(); args.append(self._parse_arg())
        self.expect(')'); return tuple(args)

    def _parse_arg(self):
        t = self.peek()
        if t[0] == 'OP' and t[1] in ('+', '-') and self.peek(1)[0] in (')', ','):
            return Str(self.next()[1])
        e = self.parse_rel()
        if self.peek()[0] == 'STO':
            self.next(); rhs = self.parse_rel()
            if self.peek()[0] == 'OP' and self.peek()[1] in ('+', '-') and self.peek(1)[0] in (')', ','):
                return Call('lim_target', (e, rhs, Str(self.next()[1])))
            return Call('lim_target', (e, rhs))
        if self.peek()[0] == 'OP' and self.peek()[1] in ('+', '-') and self.peek(1)[0] in (')', ','):
            return Call('sided', (e, Str(self.next()[1])))
        return e

    def _build_call(self, name, args):
        nl = name.lower()
        nl = {'int': 'integrate', 'lim': 'limit', 'derive': 'diff', 'log10': 'log',
              'factorial': 'fact', 'series': 'taylor', 'trn': 'transpose'}.get(nl, nl)
        if nl == 'cbrt' and len(args) == 1: return mk_pow(args[0], Rat(1, 3))
        if name == 'O': return Call('O', args)
        if nl == 'limit': args = _normalize_limit_args(args)
        if name in ('nCr', 'nPr'): return Call(name, args)
        return eval_call_basic(nl, args, self.angle_mode)

def _norm_dir(d):
    if d.tag == 'str': return Str('+') if d.text in ('+', 'right', '1') else (Str('-') if d.text in ('-', 'left', '-1') else d)
    if d.tag == 'sym': return Str('+') if d.name in ('right', 'plus') else (Str('-') if d.name in ('left', 'minus') else d)
    if d.tag == 'int': return Str('+') if d.v > 0 else (Str('-') if d.v < 0 else d)
    return d

def _normalize_limit_args(args):
    if len(args) == 2 and args[1].tag == 'rel' and args[1].op == '=':
        a = args[1]
        if a.rhs.tag == 'call' and a.rhs.name == 'sided':
            return (args[0], a.lhs, a.rhs.args[0], a.rhs.args[1])
        return (args[0], a.lhs, a.rhs)
    if len(args) == 2 and args[1].tag == 'call' and args[1].name == 'lim_target':
        return (args[0],) + args[1].args
    if len(args) == 3 and args[1].tag == 'rel' and args[1].op == '=':
        return (args[0], args[1].lhs, args[1].rhs, _norm_dir(args[2]))
    if len(args) == 3 and args[2].tag == 'call' and args[2].name == 'sided':
        return (args[0], args[1], args[2].args[0], args[2].args[1])
    if len(args) == 4:
        return (args[0], args[1], args[2], _norm_dir(args[3]))
    return args

def parse_expr_info(text, angle_mode='rad'):
    if not text or not text.strip():
        raise ValueError('Empty expression')
    toks, used_sci = _tokenize(text)
    if not toks:
        raise ValueError('Empty expression')
    p = _Parser(toks, angle_mode)
    e = p.parse_top()
    if p.pos < p.n:
        raise ValueError('Unexpected trailing token: ' + str(p.peek()))
    return e, used_sci

def parse_expr(text, angle_mode='rad'):
    e, _ = parse_expr_info(text, angle_mode)
    return e

# ---- String Formatting: to_str(expr) ----

def _split_num_den(e):
    if e.tag == 'rat':
        return (-1, [Int(-e.p)], [Int(e.q)]) if e.p < 0 else (1, [Int(e.p)], [Int(e.q)])
    if e.tag == 'pow' and is_exact_num(e.exp) and is_neg_num(e.exp):
        pe = _num_neg(e.exp)
        return (1, [], [e.base if is_one(pe) else Pow(e.base, pe)])
    if e.tag == 'mul':
        sgn, num, den = 1, [], []
        for f in e.factors:
            ft = f.tag
            if ft == 'int':
                if f.v < 0: sgn = -sgn
                if abs(f.v) != 1: num.append(Int(abs(f.v)))
            elif ft == 'rat':
                p = f.p
                if p < 0: sgn, p = -sgn, -p
                if p != 1: num.append(Int(p))
                if f.q != 1: den.append(Int(f.q))
            elif ft == 'flt':
                if f.v < 0: sgn = -sgn
                if abs(f.v) != 1.0: num.append(Flt(abs(f.v)))
            elif ft == 'pow' and is_exact_num(f.exp) and is_neg_num(f.exp):
                pe = _num_neg(f.exp)
                den.append(f.base if is_one(pe) else Pow(f.base, pe))
            else:
                num.append(f)
        return (sgn, num, den)
    return (1, [e], [])

def _is_neg_expr(e):
    return is_neg_num(e) if is_num(e) else (e.tag == 'mul' and is_num(e.factors[0]) and is_neg_num(e.factors[0]))

def _format_mul_list(items):
    if not items: return '1'
    parts = []
    for i, f in enumerate(items):
        s = ('(' + to_str(f) + ')') if f.tag in ('add', 'rel', 'rat') else to_str(f)
        if i > 0:
            pr = items[i - 1]
            omit = ((pr.tag == 'int' and ((f.tag == 'sym' and len(f.name) == 1) or
                     (f.tag == 'pow' and f.base.tag == 'sym' and len(f.base.name) == 1)))
                    or (pr.tag in ('add', 'rel') and f.tag in ('add', 'rel'))
                    or (pr.tag == 'pow' and pr.base.tag == 'add' and (f.tag == 'add' or (f.tag == 'pow' and f.base.tag == 'add'))))
            parts.append(s if omit else '*' + s)
        else:
            parts.append(s)
    return ''.join(parts)

def to_str(e, plus_c=False):
    s = _to_str_core(e)
    return s + ' + C' if plus_c else s

def _to_str_core(e):
    t = e.tag
    if t == 'int': return str(e.v)
    if t == 'rat': return str(e.p) + '/' + str(e.q)
    if t == 'flt': return _format_float(e.v, 6) or str(e.v)
    if t == 'sym': return e.name
    if t == 'str': return e.text
    if t == 'add':
        out = [_to_str_core(e.terms[0])]
        for x in e.terms[1:]:
            out.append((' - ' + _to_str_core(mk_neg(x))) if _is_neg_expr(x) else (' + ' + _to_str_core(x)))
        return ''.join(out)
    if t == 'mul':
        sgn, num, den = _split_num_den(e)
        pre = '-' if sgn < 0 else ''
        if not den: return pre + _format_mul_list(num)
        ns = ('(' + _to_str_core(num[0]) + ')') if (len(num) == 1 and num[0].tag == 'add') else (_format_mul_list(num) if num else '1')
        if len(den) == 1:
            d0 = den[0]
            ds = ('(' + _to_str_core(d0) + ')') if d0.tag in ('add', 'mul', 'rat') else _to_str_core(d0)
        else:
            ds = '(' + _format_mul_list(den) + ')'
        return pre + ns + '/' + ds
    if t == 'pow':
        if e.exp == HALF: return 'sqrt(' + _to_str_core(e.base) + ')'
        if is_exact_num(e.exp) and is_neg_num(e.exp):
            pe = _num_neg(e.exp)
            d = e.base if is_one(pe) else Pow(e.base, pe)
            ds = _to_str_core(d)
            return '1/' + (('(' + ds + ')') if d.tag in ('add', 'mul', 'rat') else ds)
        bs = _to_str_core(e.base)
        if e.base.tag in ('add', 'mul', 'pow', 'rat') or is_neg_num(e.base): bs = '(' + bs + ')'
        es = _to_str_core(e.exp)
        if e.exp.tag in ('add', 'mul', 'pow', 'rat') or is_neg_num(e.exp): es = '(' + es + ')'
        return bs + '^' + es
    if t == 'call':
        nm, a = e.name, e.args
        if nm == 'logb' and len(a) == 2: return 'log(' + _to_str_core(a[0]) + ', ' + _to_str_core(a[1]) + ')'
        if nm == 'abs' and len(a) == 1: return '|' + _to_str_core(a[0]) + '|'
        if nm == 'fact' and len(a) == 1:
            s = _to_str_core(a[0])
            return ('(' + s + ')!') if a[0].tag in ('add', 'mul', 'pow', 'rat') else s + '!'
        if nm == 'and': return ' and '.join(_to_str_core(x) for x in a)
        if nm == 'union': return ' U '.join(_to_str_core(x) for x in a)
        if nm == 'interval' and len(a) == 4:
            lb = '[' if (a[2].tag == 'int' and a[2].v == 1) else '('
            rb = ']' if (a[3].tag == 'int' and a[3].v == 1) else ')'
            return lb + _to_str_core(a[0]) + ', ' + _to_str_core(a[1]) + rb
        if nm == 'assign' and len(a) == 2: return _to_str_core(a[0]) + ' := ' + _to_str_core(a[1])
        return nm + '(' + ', '.join(_to_str_core(x) for x in a) + ')'
    if t == 'rel': return _to_str_core(e.lhs) + ' ' + e.op + ' ' + _to_str_core(e.rhs)
    if t in ('lst', 'vec'): return '[' + ', '.join(_to_str_core(x) for x in e.items) + ']'
    if t == 'set': return '{' + ', '.join(_to_str_core(x) for x in e.items) + '}'
    if t == 'mat': return '[' + ', '.join('[' + ', '.join(_to_str_core(c) for c in r) + ']' for r in e.rows) + ']'
    return str(e)

# ---- Numeric Evaluation & approx_str ----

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
            b = eval_complex(e.base, vm, angle_mode)
            ex = eval_complex(e.exp, vm, angle_mode)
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
                v = eval_complex(args[0], vm, angle_mode)
                b = eval_complex(args[1], vm, angle_mode)
                if v is None or b is None or isinstance(v, complex) or isinstance(b, complex): return None
                return None if (v <= 0 or b <= 0 or b == 1.0) else math.log(v) / math.log(b)
        return None
    except Exception:
        return None

def approx_str(e, digits=6, angle_mode='rad'):
    if e.tag in ('rel', 'lst', 'vec', 'set', 'mat', 'str') or e == UNDEF or is_inf(e):
        return None
    if e.tag == 'int' and abs(e.v) >= 10 ** 300:
        sp = exact_sci_parts(e.v, 1)
        if sp is not None: return sp[0] + 'e' + str(sp[1])
        s = str(abs(e.v))
        m = (s[0] + '.' + s[1:digits]).rstrip('0').rstrip('.')
        return ('-' if e.v < 0 else '') + m + 'e' + str(len(s) - 1)
    v = eval_complex(e, None, angle_mode)
    if v is None: return None
    if isinstance(v, complex):
        re, im = v.real, v.imag
        if abs(im) < 1e-12 * max(1.0, abs(re)): return _format_float(re, digits)
        rs, ims = _format_float(re, digits), _format_float(abs(im), digits)
        if rs is None or ims is None: return None
        is_part = ('' if ims == '1' else ims) + 'i'
        if abs(re) < 1e-12 * max(1.0, abs(im)): return ('-' if im < 0 else '') + is_part
        return rs + (' - ' if im < 0 else ' + ') + is_part
    return _format_float(v, digits)

# ---- 2D Textbook Spec Builder: to_2d(expr) ----

_SYM_2D = {'pi': '\u03c0', 'theta': '\u03b8', 'oo': '\u221e'}
_REL_2D = {'=': '=', '<': '<', '>': '>', '<=': '\u2264', '>=': '\u2265', '!=': '\u2260'}

def _sym_2d(name):
    if name in _SYM_2D: return ('sym', _SYM_2D[name])
    if name.endswith("'"):
        base = name.rstrip("'")
        return ('row', [('sym', base), ('sym', '\u2032' * (len(name) - len(base)))])
    if '_' in name:
        p = name.split('_', 1)
        if p[0] and p[1]:
            return ('sub', ('sym', p[0]), ('num', p[1]) if p[1].isdigit() else ('sym', p[1]))
    return ('sym', name)

def _mul_list_2d(items):
    if not items: return ('num', '1')
    if len(items) == 1:
        f = items[0]
        return ('paren', to_2d(f)) if f.tag == 'add' else to_2d(f)
    row = []
    for i, f in enumerate(items):
        sp = ('paren', to_2d(f)) if f.tag in ('add', 'rel', 'rat') else to_2d(f)
        if i > 0:
            pr = items[i - 1]
            if ((is_num(pr) and is_num(f)) or (f.tag == 'pow' and is_num(f.base) and f.exp != HALF)
                    or (pr.tag == 'pow' and is_num(pr.base) and f.tag in ('int', 'flt'))
                    or (pr.tag == 'call' and f.tag == 'call')):
                row.append(('op', '\u00b7'))
        row.append(sp)
    return ('row', row)

def to_2d(e, plus_c=False):
    sp = _to_2d_core(e)
    if plus_c:
        return ('row', (list(sp[1]) if sp[0] == 'row' else [sp]) + [('op', '+'), ('sym', 'C')])
    return sp

def _to_2d_core(e):
    t = e.tag
    if t == 'int':
        return ('row', [('op', '\u2212'), ('num', str(-e.v))]) if e.v < 0 else ('num', str(e.v))
    if t == 'rat':
        fr = ('frac', ('num', str(abs(e.p))), ('num', str(e.q)))
        return ('row', [('op', '\u2212'), fr]) if e.p < 0 else fr
    if t == 'flt':
        s = _format_float(e.v, 6) or str(e.v)
        return ('row', [('op', '\u2212'), ('num', s[1:])]) if s.startswith('-') else ('num', s)
    if t == 'sym': return _sym_2d(e.name)
    if t == 'str': return ('sym', e.text)
    if t == 'add':
        row = [_to_2d_core(e.terms[0])]
        for x in e.terms[1:]:
            if _is_neg_expr(x): row.extend([('op', '\u2212'), _to_2d_core(mk_neg(x))])
            else: row.extend([('op', '+'), _to_2d_core(x)])
        return ('row', row)
    if t == 'mul':
        sgn, num, den = _split_num_den(e)
        if not den:
            body = _mul_list_2d(num)
            if sgn < 0:
                return ('row', [('op', '\u2212')] + (list(body[1]) if body[0] == 'row' else [body]))
            return body
        nsp = ('num', '1') if not num else (_to_2d_core(num[0]) if (len(num) == 1 and num[0].tag == 'add') else _mul_list_2d(num))
        dsp = _to_2d_core(den[0]) if (len(den) == 1 and den[0].tag == 'add') else _mul_list_2d(den)
        fr = ('frac', nsp, dsp)
        return ('row', [('op', '\u2212'), fr]) if sgn < 0 else fr
    if t == 'pow':
        if e.exp == HALF: return ('sqrt', _to_2d_core(e.base), None)
        if e.exp.tag == 'rat' and e.exp.p == 1 and e.exp.q >= 3:
            return ('sqrt', _to_2d_core(e.base), ('num', str(e.exp.q)))
        if is_exact_num(e.exp) and is_neg_num(e.exp):
            pe = _num_neg(e.exp)
            return ('frac', ('num', '1'), _to_2d_core(e.base if is_one(pe) else Pow(e.base, pe)))
        bs = _to_2d_core(e.base)
        if e.base.tag in ('add', 'mul', 'pow', 'rat') or is_neg_num(e.base): bs = ('paren', bs)
        return ('pow', bs, _to_2d_core(e.exp))
    if t == 'call':
        nm, a = e.name, e.args
        if nm == 'abs' and len(a) == 1: return ('abs', _to_2d_core(a[0]))
        if nm == 'logb' and len(a) == 2: return ('logb', _to_2d_core(a[1]), _to_2d_core(a[0]))
        if nm == 'integrate' and len(a) >= 2:
            return ('int', _to_2d_core(a[0]), _to_2d_core(a[1]), _to_2d_core(a[2]) if len(a) >= 4 else None, _to_2d_core(a[3]) if len(a) >= 4 else None)
        if nm == 'sum' and len(a) == 4:
            return ('sum', _to_2d_core(a[0]), _to_2d_core(a[1]), _to_2d_core(a[2]), _to_2d_core(a[3]))
        if nm == 'limit' and len(a) >= 3:
            return ('lim', _to_2d_core(a[0]), _to_2d_core(a[1]), _to_2d_core(a[2]), a[3].text if (len(a) >= 4 and a[3].tag == 'str') else None)
        if nm == 'diff' and len(a) >= 2:
            return ('deriv', _to_2d_core(a[0]), _to_2d_core(a[1]), a[2].v if (len(a) >= 3 and a[2].tag == 'int') else 1)
        if nm == 'fact' and len(a) == 1:
            asp = ('paren', _to_2d_core(a[0])) if a[0].tag in ('add', 'mul', 'pow', 'rat') else _to_2d_core(a[0])
            return ('row', [asp, ('op', '!')])
        if nm in ('and', 'union'):
            sep = ('op', ' and ') if nm == 'and' else ('op', ' \u222a ')
            row = []
            for i, x in enumerate(a):
                if i: row.append(sep)
                row.append(_to_2d_core(x))
            return ('row', row)
        if nm == 'interval' and len(a) == 4:
            lb = '[' if (a[2].tag == 'int' and a[2].v == 1) else '('
            rb = ']' if (a[3].tag == 'int' and a[3].v == 1) else ')'
            return ('row', [('op', lb), _to_2d_core(a[0]), ('op', ', '), _to_2d_core(a[1]), ('op', rb)])
        if nm == 'assign' and len(a) == 2:
            return ('row', [_to_2d_core(a[0]), ('op', ' := '), _to_2d_core(a[1])])
        ir = []
        for i, x in enumerate(a):
            if i: ir.append(('op', ', '))
            ir.append(_to_2d_core(x))
        return ('row', [('sym', nm), ('paren', ir[0] if len(ir) == 1 else ('row', ir))])
    if t == 'rel':
        return ('row', [_to_2d_core(e.lhs), ('op', _REL_2D.get(e.op, e.op)), _to_2d_core(e.rhs)])
    if t in ('lst', 'vec', 'set'):
        lb, rb = ('{', '}') if t == 'set' else ('[', ']')
        row = [('op', lb)]
        for i, x in enumerate(e.items):
            if i: row.append(('op', ', '))
            row.append(_to_2d_core(x))
        row.append(('op', rb))
        return ('row', row)
    if t == 'mat':
        return ('mat', [[_to_2d_core(c) for c in r] for r in e.rows])
    return ('sym', str(e))

# ---- Polynomial Utilities (shared by fecas & festep) ----

def _r_add(a, b):
    p, q = a[0] * b[1] + b[0] * a[1], a[1] * b[1]
    if p == 0: return (0, 1)
    g = igcd(p, q); return (p // g, q // g)

def _r_sub(a, b): return _r_add(a, (-b[0], b[1]))

def _r_mul(a, b):
    p = a[0] * b[0]
    if p == 0: return (0, 1)
    q = a[1] * b[1]; g = igcd(p, q); return (p // g, q // g)

def _r_div(a, b):
    p, q = a[0] * b[1], a[1] * b[0]
    if q < 0: p, q = -p, -q
    if p == 0: return (0, 1)
    g = igcd(p, q); return (p // g, q // g)

def poly1_add(a, b):
    out = dict(a)
    for d, c in b.items():
        nv = _r_add(out[d], c) if d in out else c
        if nv[0] == 0: out.pop(d, None)
        else: out[d] = nv
    return out

def poly1_sub(a, b):
    return poly1_add(a, {d: (-c[0], c[1]) for d, c in b.items()})

def poly1_mul(a, b):
    if not a or not b: return {}
    out = {}
    for d1, c1 in a.items():
        for d2, c2 in b.items():
            d = d1 + d2; p = _r_mul(c1, c2)
            nv = _r_add(out[d], p) if d in out else p
            if nv[0] == 0: out.pop(d, None)
            else: out[d] = nv
    return out

def poly1_deg(p): return max(p.keys()) if p else -1

def poly1_divmod(a, b):
    if not b: raise ZeroDivisionError('poly division by zero')
    rem, quot, db = dict(a), {}, poly1_deg(b)
    lb = b[db]
    while rem and poly1_deg(rem) >= db:
        dr = poly1_deg(rem); df = dr - db; c = _r_div(rem[dr], lb)
        quot[df] = c
        for k, bk in b.items():
            dk = k + df
            nv = _r_sub(rem.get(dk, (0, 1)), _r_mul(c, bk))
            if nv[0] == 0: rem.pop(dk, None)
            else: rem[dk] = nv
    return quot, rem

def poly1_gcd(a, b):
    while b:
        _, r = poly1_divmod(a, b)
        a, b = b, r
    if not a: return {}
    la = a[poly1_deg(a)]
    return {d: _r_div(c, la) for d, c in a.items()}

def expr_to_poly_1var(e, var_name):
    t = e.tag
    if t == 'int': return {0: (e.v, 1)} if e.v else {}
    if t == 'rat': return {0: (e.p, e.q)} if e.p else {}
    if t == 'sym': return {1: (1, 1)} if e.name == var_name else None
    if t == 'add':
        acc = {}
        for x in e.terms:
            pt = expr_to_poly_1var(x, var_name)
            if pt is None: return None
            acc = poly1_add(acc, pt)
        return acc
    if t == 'mul':
        acc = {0: (1, 1)}
        for f in e.factors:
            pf = expr_to_poly_1var(f, var_name)
            if pf is None: return None
            acc = poly1_mul(acc, pf)
        return acc
    if t == 'pow' and e.exp.tag == 'int' and 0 <= e.exp.v <= 40:
        pb = expr_to_poly_1var(e.base, var_name)
        if pb is None: return None
        acc, cur, k = {0: (1, 1)}, pb, e.exp.v
        while k:
            if k & 1: acc = poly1_mul(acc, cur)
            k >>= 1
            if k: cur = poly1_mul(cur, cur)
        return acc
    return None

def poly1_to_expr(p, var_name):
    if not p: return ZERO
    x = Sym(var_name)
    terms = []
    for d in sorted(p.keys(), reverse=True):
        c = mk_rat(*p[d])
        if d == 0: terms.append(c)
        elif d == 1: terms.append(x if is_one(c) else mk_mul((c, x)))
        else:
            xp = Pow(x, Int(d))
            terms.append(xp if is_one(c) else mk_mul((c, xp)))
    return terms[0] if len(terms) == 1 else mk_add(terms)

def _monom_mul(m1, m2):
    d = dict(m1)
    for k, v in m2: d[k] = d.get(k, 0) + v
    return tuple(sorted((k, v) for k, v in d.items() if v))

def mpoly_add(a, b):
    out = dict(a)
    for m, c in b.items():
        nv = _r_add(out[m], c) if m in out else c
        if nv[0] == 0: out.pop(m, None)
        else: out[m] = nv
    return out

def mpoly_mul(a, b):
    if not a or not b: return {}
    out = {}
    for m1, c1 in a.items():
        for m2, c2 in b.items():
            m = _monom_mul(m1, m2); p = _r_mul(c1, c2)
            nv = _r_add(out[m], p) if m in out else p
            if nv[0] == 0: out.pop(m, None)
            else: out[m] = nv
    return out

def expr_to_mpoly(e):
    t = e.tag
    if t == 'int': return {(): (e.v, 1)} if e.v else {}
    if t == 'rat': return {(): (e.p, e.q)} if e.p else {}
    if t == 'sym': return None if e.name in CONST_NAMES else {((e.name, 1),): (1, 1)}
    if t == 'add':
        acc = {}
        for x in e.terms:
            pt = expr_to_mpoly(x)
            if pt is None: return None
            acc = mpoly_add(acc, pt)
        return acc
    if t == 'mul':
        acc = {(): (1, 1)}
        for f in e.factors:
            pf = expr_to_mpoly(f)
            if pf is None: return None
            acc = mpoly_mul(acc, pf)
        return acc
    if t == 'pow' and e.exp.tag == 'int' and 0 <= e.exp.v <= 20:
        pb = expr_to_mpoly(e.base)
        if pb is None: return None
        acc, cur, k = {(): (1, 1)}, pb, e.exp.v
        while k:
            if k & 1: acc = mpoly_mul(acc, cur)
            k >>= 1
            if k: cur = mpoly_mul(cur, cur)
        return acc
    return None

def mpoly_to_expr(mp):
    if not mp: return ZERO
    terms = []
    for m, pq in sorted(mp.items(), key=lambda it: (-sum(e for _, e in it[0]), tuple((v, -e) for v, e in it[0]))):
        c = mk_rat(*pq)
        facs = [] if (is_one(c) and m) else [c]
        for v, e in m: facs.append(Sym(v) if e == 1 else Pow(Sym(v), Int(e)))
        terms.append(facs[0] if len(facs) == 1 else mk_mul(facs))
    return terms[0] if len(terms) == 1 else mk_add(terms)


def eval_num_ast(expr_or_text, var_map=None, env=None, angle_mode="rad"):
    if isinstance(expr_or_text, (int, float)):
        v = float(expr_or_text)
        return None if (math.isnan(v) or math.isinf(v)) else v
    if isinstance(expr_or_text, str):
        try:
            e = parse_expr(expr_or_text, angle_mode)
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
                    ev = eval_complex(parse_expr(val, angle_mode), vm, angle_mode)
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
