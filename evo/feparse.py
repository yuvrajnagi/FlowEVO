# FlowEvo math expression lexer & recursive-descent parser (lazy-loaded)

import fecore as _fc
from fecore import (Int, Rat, Flt, Sym, Call, Rel, Mat, Lst, Str, ZERO, NEG_ONE, HALF, PI, E, OO, UNDEF, mk_rat, mk_neg, mk_pow, mk_mul, mk_add, eval_call_basic)

# ---- Lexer & Parser ----

_KF_S = (
    ' sin cos tan csc sec cot asin acos atan arcsin arccos arctan sinh cosh tanh asinh acosh atanh '
    'ln log logb log10 exp sqrt cbrt abs sign floor ceil fact factorial diff derive integrate int '
    'limit lim sum product taylor series maclaurin riemann factor expand simplify partfrac combine '
    'normal ratnormal solve csolve fsolve linsolve nsolve quo rem gcd lcm igcd ilcm ifactor '
    'complete_square csquare approx evalf exact det inv transpose trn rref trace dot cross norm '
    'proj angle grad div curl laplacian desolve dsolve ode ode2 ivp analyze area volume arclen '
    'surfarea avgval converges conv taylor_sigma series_test roc ioc seq line2p lines plane tanline '
    'curvature dblint mean median stdev variance five_num linreg quadreg expreg powreg lnreg '
    'normalpdf normalcdf invnorm tcdf invt ttest tint chi2cdf binompdf binomcdf poissonpdf '
    'poissoncdf nCr nPr comb perm O interval union min max re im conj arg '
)

_ELEM_S = ' ln log logb abs fact floor ceil sin cos tan csc sec cot asin acos atan arcsin arccos arctan sinh cosh tanh '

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
        if nl == 'exp' and len(args) == 1: return mk_pow(E, args[0])
        if nl == 'sqrt' and len(args) == 1: return mk_pow(args[0], HALF)
        if nl == 'cbrt' and len(args) == 1: return mk_pow(args[0], Rat(1, 3))
        if name == 'O': return Call('O', args)
        if nl == 'limit': args = _normalize_limit_args(args)
        if name in ('nCr', 'nPr'): return Call(name, args)
        if (' ' + nl + ' ') not in _ELEM_S: return Call(nl, args)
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

# ---- Backward-Compatible Lazy Delegators ----

def to_str(e, plus_c=False): import fefmt; return fefmt.to_str(e, plus_c)
def approx_str(e, digits=6, angle_mode='rad'): import fefmt; return fefmt.approx_str(e, digits, angle_mode)
def to_2d(e, plus_c=False): import fefmt; return fefmt.to_2d(e, plus_c)
def exact_sci_parts(num, den=1): import fefmt; return fefmt.exact_sci_parts(num, den)
def eval_complex(e, var_map=None, angle_mode='rad'): import febase; return febase.eval_complex(e, var_map, angle_mode)
def eval_num_ast(expr_or_text, var_map=None, env=None, angle_mode='rad'): import febase; return febase.eval_num_ast(expr_or_text, var_map, env, angle_mode)
def expr_to_poly_1var(e, v): import fesimp; return fesimp.expr_to_poly_1var(e, v)
def poly1_deg(p): import fesimp; return fesimp.poly1_deg(p)
def poly1_divmod(a, b): import fesimp; return fesimp.poly1_divmod(a, b)
def poly1_gcd(a, b): import fesimp; return fesimp.poly1_gcd(a, b)
def poly1_to_expr(p, v): import fesimp; return fesimp.poly1_to_expr(p, v)
