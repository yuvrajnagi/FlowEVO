# feedit.py - Strict FlowCE live 2D textbook MathEditor (tree-based editable slots)
# CircuitPython / TI-84 Evo stock TI-Python compatible (zero forbidden stdlib imports).

# Packed command hints (newline-delimited 'key|text' to avoid a large dict in MicroPython RAM)
_HINTS_DATA = (
    "int|integrate(f, x) - Antiderivative  e.g. int(x*sin(x), x)\n"
    "defint|integrate(f, x, a, b) - Definite integral  e.g. int(x^2, x, 0, 3)\n"
    "integrate|integrate(f, x[, a, b]) - Integral  e.g. integrate(x*sin(x), x)\n"
    "deriv|diff(f, x) - Derivative w.r.t. x  e.g. diff(sin(x^2), x)\n"
    "diff|diff(f, x[, n]) - Derivative  e.g. diff(x^3, x)\n"
    "limit|limit(f, x, a) - Limit as x->a  e.g. limit(sin(x)/x, x, 0)\n"
    "lim|limit(f, x, a) - Limit as x->a  e.g. limit(sin(x)/x, x, 0)\n"
    "sum|sum(f, n, a, b) - Summation  e.g. sum(1/n^2, n, 1, oo)\n"
    "logb|log(x, b) - Log base b  e.g. log(8, 2) = 3\n"
    "log|log(x[, b]) - Base-10 or base-b log  e.g. log(100) = 2\n"
    "ln|ln(x) - Natural logarithm  e.g. ln(e^3) = 3\n"
    "sqrt|sqrt(x) - Square root  e.g. sqrt(x^2+1)\n"
    "nthroot|nth root of x  e.g. cube root of 8 = 2\n"
    "abs|abs(x) - Absolute value  e.g. abs(x-3)\n"
    "frac|a/b - Fraction  (up/down moves between num & den)\n"
    "pow|a^b - Power  (right exits exponent)\n"
    "mat2|2x2 Matrix  (arrows move between cells)\n"
    "factor|factor(expr) - Factor polynomial  e.g. factor(x^2-5x+6)\n"
    "expand|expand(expr) - Expand product  e.g. expand((x+1)^3)\n"
    "simplify|simplify(expr) - Simplify expression\n"
    "solve|solve(eq, x) - Solve equation  e.g. solve(x^2-4=0, x)\n"
    "csolve|csolve(eq, x) - Complex solutions  e.g. csolve(x^2+9=0, x)\n"
    "partfrac|partfrac(expr, x) - Partial fractions  e.g. partfrac(1/(x^2-1), x)\n"
    "quo|quo(p, q, x) - Polynomial quotient  e.g. quo(x^3-1, x-1, x)\n"
    "rem|rem(p, q, x) - Polynomial remainder  e.g. rem(x^3+2, x-1, x)\n"
    "taylor|taylor(f, x, a, n) - Taylor polynomial  e.g. taylor(sin(x), x, 0, 5)\n"
    "series|series(f, x, a, n) - Power series with O(x^n)\n"
    "riemann|riemann(f, x, a, b, n) - Riemann sum\n"
    "analyze|analyze(f) - Full curve analysis  e.g. analyze(x^3-3x)\n"
    "desolve|desolve(ode, x, y) - Diff. equation  e.g. desolve(y''+4y=0, x, y)\n"
    "sin|sin(x) - Sine  e.g. sin(pi/6) = 1/2\n"
    "cos|cos(x) - Cosine  e.g. cos(pi/3) = 1/2\n"
    "tan|tan(x) - Tangent  e.g. tan(pi/4) = 1\n"
    "arcsin|arcsin(x) - Inverse sine  e.g. arcsin(1/2) = pi/6\n"
    "arccos|arccos(x) - Inverse cosine  e.g. arccos(0.5)\n"
    "arctan|arctan(x) - Inverse tangent  e.g. arctan(1) = pi/4\n"
    "asin|asin(x) - Inverse sine\n"
    "acos|acos(x) - Inverse cosine\n"
    "atan|atan(x) - Inverse tangent\n"
    "csc|csc(x) - Cosecant 1/sin(x)\n"
    "sec|sec(x) - Secant 1/cos(x)\n"
    "cot|cot(x) - Cotangent 1/tan(x)\n"
    "exp|exp(x) - Exponential e^x\n"
    "grad|grad(f, [x,y]) - Gradient vector\n"
    "dot|dot(u, v) - Dot product\n"
    "cross|cross(u, v) - Cross product\n"
    "complete_square|complete_square(expr, x) - Complete the square\n"
)


def _get_hint(key, prefix=False):
    if not key:
        return None
    k = str(key).lower()
    pos = _HINTS_DATA.find("\n" + k + "|")
    if pos >= 0:
        s = pos + len(k) + 2
        e = _HINTS_DATA.find("\n", s)
        return _HINTS_DATA[s:e] if e >= 0 else _HINTS_DATA[s:]
    if _HINTS_DATA.startswith(k + "|"):
        s = len(k) + 1
        e = _HINTS_DATA.find("\n", s)
        return _HINTS_DATA[s:e] if e >= 0 else _HINTS_DATA[s:]
    if prefix and len(k) >= 2:
        p = 0
        n = len(_HINTS_DATA)
        while p < n:
            e = _HINTS_DATA.find("\n", p)
            if e < 0:
                e = n
            bar = _HINTS_DATA.find("|", p, e)
            if bar > p and _HINTS_DATA[p:bar].startswith(k):
                return _HINTS_DATA[bar + 1:e]
            p = e + 1
    return None


def lookup_hint(text):
    s = str(text or "").strip()
    if not s:
        return None
    d, cand = 0, None
    for j in range(len(s) - 1, -1, -1):
        c = s[j]
        if c == ")":
            d += 1
        elif c == "(":
            if d > 0:
                d -= 1
            else:
                k = j - 1
                while k >= 0 and (s[k].isalnum() or s[k] == "_"):
                    k -= 1
                cand = s[k + 1:j].lower()
                break
    if not cand:
        k = len(s) - 1
        while k >= 0 and (s[k].isalnum() or s[k] == "_"):
            k -= 1
        cand = s[k + 1:].lower()
    if not cand or len(cand) < 2:
        return None
    return _get_hint(cand, prefix=True)


_MULTI_TPL = {
    'factor': (('expr',), None),
    'expand': (('expr',), None),
    'simplify': (('expr',), None),
    'analyze': (('f',), None),
    'solve': (('eq', 'var'), (None, 'x')),
    'csolve': (('eq', 'var'), (None, 'x')),
    'partfrac': (('expr', 'var'), (None, 'x')),
    'quo': (('p', 'q', 'var'), (None, None, 'x')),
    'rem': (('p', 'q', 'var'), (None, None, 'x')),
    'taylor': (('f', 'var', 'a', 'deg'), (None, 'x', '0', '5')),
    'riemann': (('f', 'var', 'a', 'b', 'n'), (None, 'x', '0', '1', '4')),
    'desolve': (('ode', 'x', 'y'), (None, 'x', 'y')),
    'complete_square': (('expr', 'x'), (None, 'x')),
    'dot': (('u', 'v'), None),
    'cross': (('u', 'v'), None),
    'grad': (('f', 'vars'), (None, '[x,y]')),
}
_SINGLE_TPL = ' sin cos tan csc sec cot arcsin arccos arctan asin acos atan sinh cosh tanh ln log exp '


def _get_func_tpl(name):
    if name in _MULTI_TPL:
        lbls, defs = _MULTI_TPL[name]
        return (name, lbls, defs)
    if name and (' ' + name + ' ') in _SINGLE_TPL:
        return (name, ('x',), None)
    return None

_WORD_TOKENS = ('pi', 'oo', 'theta', 'Ans', 'inf')
_OP_TOKENS = ('+', '-', '*', '/', '=', '<', '>', '<=', '>=', '!=', '->', '=>', ':=', ',', ';')

def _is_alpha(ch):
    return len(ch) == 1 and (('a' <= ch <= 'z') or ('A' <= ch <= 'Z'))

def _is_digit(ch):
    return len(ch) == 1 and ('0' <= ch <= '9')

def _is_simple_atom(s):
    if not s:
        return True
    if s[0] == '-' and len(s) > 1:
        return False
    d = 0
    for i in range(len(s)):
        c = s[i]
        if c in '([{':
            d += 1
        elif c in ')]}':
            d -= 1
        elif d == 0 and c in '+-*/=<> ,;':
            return False
    return True

def _is_simple_pow_base(s):
    if not s:
        return True
    if not _is_simple_atom(s):
        return False
    d = 0
    for c in s:
        if c in '([{':
            d += 1
        elif c in ')]}':
            d -= 1
        elif d == 0 and c == '^':
            return False
    return True

def _needs_star_between(prev_tok, next_tok):
    if not prev_tok or not next_tok:
        return False
    if prev_tok in _WORD_TOKENS:
        c = next_tok[0]
        if _is_alpha(c) or _is_digit(c):
            return True
    return False


class Slot:
    """Editable horizontal list of characters/tokens and nested 2D Node objects."""
    __slots__ = ('label', 'items', 'parent', 'slot_idx', 'default_val')

    def __init__(self, label='', items=None, parent=None, slot_idx=0, default_val=''):
        self.label = label
        self.items = list(items) if items else []
        self.parent = parent
        self.slot_idx = slot_idx
        self.default_val = default_val
        for it in self.items:
            if isinstance(it, Node):
                it.parent_slot = self

    def is_empty(self):
        return len(self.items) == 0

    def is_blank_or_default(self):
        if not self.items:
            return True
        if self.default_val and self.to_expr_str() == self.default_val:
            return True
        return False

    def to_expr_str(self):
        out = []
        prev_tok = None
        for it in self.items:
            if isinstance(it, Node):
                s = it.to_expr_str()
                if prev_tok and _needs_star_between(prev_tok, s):
                    out.append('*')
                out.append(s)
                prev_tok = None
            else:
                if prev_tok and _needs_star_between(prev_tok, it):
                    out.append('*')
                out.append(it)
                prev_tok = it
        return ''.join(out)

    def to_2d_spec(self, active_slot, caret_pos, show_caret):
        """Convert this slot's items into a spec2d tuple, inserting ('caret',) if active."""
        is_act = (self is active_slot)
        seq = []
        n = len(self.items)
        i = 0
        while i <= n:
            if is_act and show_caret and i == caret_pos:
                seq.append(('caret',))
            if i == n:
                break
            it = self.items[i]
            if isinstance(it, Node):
                seq.append(it.to_2d_spec(active_slot, caret_pos, show_caret))
                i += 1
            elif isinstance(it, str) and _is_digit(it):
                # Merge consecutive digits & decimal point (stopping at caret!)
                j = i
                buf = []
                while j < n and isinstance(self.items[j], str):
                    if is_act and show_caret and j == caret_pos and j > i:
                        break
                    ch = self.items[j]
                    if _is_digit(ch) or ch == '.':
                        buf.append(ch)
                        j += 1
                    else:
                        break
                seq.append(('num', ''.join(buf)))
                i = j
            elif isinstance(it, str) and it in _OP_TOKENS:
                seq.append(('op', it))
                i += 1
            elif isinstance(it, str) and it in ('(', ')', '[', ']', '{', '}'):
                seq.append(('op', it))
                i += 1
            elif isinstance(it, str) and it in _WORD_TOKENS:
                seq.append(('sym', it))
                i += 1
            elif isinstance(it, str) and _is_alpha(it):
                # Keep single letters as italic vars, or recognize known function words
                j = i
                buf = []
                while j < n and isinstance(self.items[j], str) and _is_alpha(self.items[j]):
                    if is_act and show_caret and j == caret_pos and j > i:
                        break
                    buf.append(self.items[j])
                    j += 1
                word = ''.join(buf)
                if len(word) >= 2 and _get_hint(word) is not None:
                    seq.append(('sym', word))
                    i = j
                else:
                    seq.append(('sym', it))
                    i += 1
            else:
                seq.append(('sym', str(it)))
                i += 1
        if len(seq) == 1:
            return seq[0]
        return ('row', seq)


class Node:
    """A 2D textbook construct owning an ordered list of editable child Slots."""
    __slots__ = ('kind', 'slots', 'meta', 'parent_slot')

    def __init__(self, kind, slots, meta=None, parent_slot=None):
        self.kind = kind
        self.slots = slots
        self.meta = meta if meta is not None else {}
        self.parent_slot = parent_slot
        for idx in range(len(slots)):
            slots[idx].parent = self
            slots[idx].slot_idx = idx

    def all_blank_or_default(self):
        for s in self.slots:
            if not s.is_blank_or_default():
                return False
        return True

    def _slot_box(self, idx, active_slot, caret_pos, show_caret):
        sl = self.slots[idx]
        inner = sl.to_2d_spec(active_slot, caret_pos, show_caret)
        focused = (sl is active_slot) and show_caret
        if sl.is_empty():
            return ('box', sl.label, inner, focused)
        return inner

    def to_expr_str(self):
        k = self.kind
        ss = [s.to_expr_str() for s in self.slots]
        if k == 'frac':
            n = ss[0] if _is_simple_atom(ss[0]) else '(' + ss[0] + ')'
            d = ss[1] if _is_simple_atom(ss[1]) else '(' + ss[1] + ')'
            return n + '/' + d
        if k == 'pow':
            b = ss[0] if _is_simple_pow_base(ss[0]) else '(' + ss[0] + ')'
            e = ss[1] if _is_simple_atom(ss[1]) else '(' + ss[1] + ')'
            return b + '^' + e
        if k == 'sub':
            sub = ss[1] if _is_simple_atom(ss[1]) else '(' + ss[1] + ')'
            return ss[0] + '_' + sub
        if k == 'sqrt':
            return 'sqrt(' + ss[0] + ')'
        if k == 'nthroot':
            idx_s = ss[0] or '2'
            rad_s = ss[1]
            r = rad_s if _is_simple_pow_base(rad_s) else '(' + rad_s + ')'
            i = idx_s if _is_simple_atom(idx_s) else '(' + idx_s + ')'
            return r + '^(1/' + i + ')'
        if k == 'abs':
            return 'abs(' + ss[0] + ')'
        if k == 'int':
            v = ss[1] or 'x'
            return 'integrate(' + ss[0] + ',' + v + ')'
        if k == 'defint':
            v = ss[3] or 'x'
            return 'integrate(' + ss[2] + ',' + v + ',' + ss[0] + ',' + ss[1] + ')'
        if k == 'deriv':
            v = ss[0] or 'x'
            order = self.meta.get('order', 1)
            if order and order > 1:
                return 'diff(' + ss[1] + ',' + v + ',' + str(order) + ')'
            return 'diff(' + ss[1] + ',' + v + ')'
        if k == 'limit':
            v = ss[0] or 'x'
            tgt = ss[1]
            # Support one-sided syntax like 0+ or 0-
            if len(tgt) >= 2 and tgt[-1] in ('+', '-') and tgt[:-1] not in ('', '+', '-'):
                return 'limit(' + ss[2] + ',' + v + ',' + tgt[:-1] + ',"' + tgt[-1] + '")'
            return 'limit(' + ss[2] + ',' + v + ',' + tgt + ')'
        if k == 'sum':
            v = ss[0] or 'n'
            return 'sum(' + ss[3] + ',' + v + ',' + ss[1] + ',' + ss[2] + ')'
        if k == 'logb':
            return 'log(' + ss[1] + ',' + ss[0] + ')'
        if k == 'mat2':
            return '[[' + ss[0] + ',' + ss[1] + '],[' + ss[2] + ',' + ss[3] + ']]'
        if k == 'call':
            fn = self.meta.get('name', 'f')
            return fn + '(' + ','.join(ss) + ')'
        return ''.join(ss)

    def to_2d_spec(self, active_slot, caret_pos, show_caret):
        k = self.kind
        b = lambda idx: self._slot_box(idx, active_slot, caret_pos, show_caret)
        if k == 'frac':
            return ('frac', b(0), b(1))
        if k == 'pow':
            return ('pow', b(0), b(1))
        if k == 'sub':
            return ('sub', b(0), b(1))
        if k == 'sqrt':
            return ('sqrt', b(0), None)
        if k == 'nthroot':
            return ('sqrt', b(1), b(0))
        if k == 'abs':
            return ('abs', b(0))
        if k == 'int':
            return ('int', b(0), b(1), None, None)
        if k == 'defint':
            return ('int', b(2), b(3), b(0), b(1))
        if k == 'deriv':
            return ('deriv', b(1), b(0), self.meta.get('order', 1))
        if k == 'limit':
            return ('lim', b(2), b(0), b(1), None)
        if k == 'sum':
            return ('sum', b(3), b(0), b(1), b(2))
        if k == 'logb':
            return ('logb', b(0), b(1))
        if k == 'mat2':
            return ('mat', [[b(0), b(1)], [b(2), b(3)]])
        if k == 'call':
            fn = self.meta.get('name', 'f')
            args = []
            for i in range(len(self.slots)):
                if i > 0:
                    args.append(('op', ','))
                args.append(b(i))
            inner = args[0] if len(args) == 1 else ('row', args)
            return ('row', [('sym', fn), ('paren', inner)])
        return ('row', [b(i) for i in range(len(self.slots))])


def _make_template_node(kind):
    """Create a fresh template Node and return (node, default_focus_slot_index)."""
    if kind == 'frac':
        return Node('frac', [Slot('num'), Slot('den')]), 0
    if kind == 'pow':
        return Node('pow', [Slot('base'), Slot('exp')]), 0
    if kind == 'sub':
        return Node('sub', [Slot('a'), Slot('n')]), 0
    if kind == 'sqrt':
        return Node('sqrt', [Slot('x')]), 0
    if kind == 'nthroot':
        return Node('nthroot', [Slot('n'), Slot('x')]), 0
    if kind == 'abs':
        return Node('abs', [Slot('x')]), 0
    if kind == 'int':
        return Node('int', [Slot('f'), Slot('x', ['x'], default_val='x')]), 0
    if kind == 'defint':
        return Node('defint', [
            Slot('a'), Slot('b'), Slot('f'), Slot('x', ['x'], default_val='x')
        ]), 0
    if kind == 'deriv':
        return Node('deriv', [Slot('x', ['x'], default_val='x'), Slot('f')], {'order': 1}), 1
    if kind == 'limit':
        return Node('limit', [Slot('x', ['x'], default_val='x'), Slot('a'), Slot('f')]), 2
    if kind == 'sum':
        return Node('sum', [Slot('n', ['n'], default_val='n'), Slot('a'), Slot('b'), Slot('f')]), 1
    if kind == 'logb':
        return Node('logb', [Slot('b'), Slot('x')]), 0
    if kind == 'mat2':
        return Node('mat2', [Slot('a'), Slot('b'), Slot('c'), Slot('d')]), 0
    ft = _get_func_tpl(kind)
    if ft is not None:
        fn, labels, defaults = ft
        slots = []
        for i in range(len(labels)):
            dv = defaults[i] if (defaults and defaults[i] is not None) else ''
            init_items = list(dv) if dv else []
            slots.append(Slot(labels[i], init_items, default_val=dv))
        return Node('call', slots, {'name': fn}), 0
    # Generic 1-arg call fallback
    return Node('call', [Slot('x')], {'name': str(kind)}), 0


# ---------------------------------------------------------------------------
# String -> 2D Tree Parser (for set_from_str, history recall, 2nd ENTRY)
# ---------------------------------------------------------------------------
def _split_top_args(s):
    args = []
    depth = 0
    start = 0
    for i in range(len(s)):
        c = s[i]
        if c in '([{':
            depth += 1
        elif c in ')]}':
            if depth > 0:
                depth -= 1
        elif c == ',' and depth == 0:
            args.append(s[start:i].strip())
            start = i + 1
    args.append(s[start:].strip())
    return args

def _find_match_close(s, i):
    op = s[i]
    cl = ')' if op == '(' else (']' if op == '[' else '}')
    depth = 0
    for j in range(i, len(s)):
        if s[j] == op:
            depth += 1
        elif s[j] == cl:
            depth -= 1
            if depth == 0:
                return j
    return -1

def _strip_outer_p(s):
    s = s.strip()
    while len(s) >= 2 and s[0] == '(' and _find_match_close(s, 0) == len(s) - 1:
        s = s[1:-1].strip()
    return s

def _parse_into_slot(slot, text):
    """Parse an expression string into structured 2D Slot/Node items."""
    s = text.strip()
    if not s:
        return
    # Split at top-level + / - / = / < / > / , / ; / -> / := / <= / >= / != first
    n = len(s)
    # Check 2x2 matrix literal [[a,b],[c,d]]
    if s.startswith('[[') and s.endswith(']]') and _find_match_close(s, 0) == n - 1:
        inner = s[1:-1].strip()
        row_strs = _split_top_args(inner)
        if len(row_strs) == 2 and all(r.startswith('[') and r.endswith(']') for r in row_strs):
            r0 = _split_top_args(row_strs[0][1:-1])
            r1 = _split_top_args(row_strs[1][1:-1])
            if len(r0) == 2 and len(r1) == 2:
                nd, _ = _make_template_node('mat2')
                _parse_into_slot(nd.slots[0], r0[0])
                _parse_into_slot(nd.slots[1], r0[1])
                _parse_into_slot(nd.slots[2], r1[0])
                _parse_into_slot(nd.slots[3], r1[1])
                nd.parent_slot = slot
                slot.items.append(nd)
                return

    # Scan left-to-right handling terms, fractions, powers, calls, and tokens
    i = 0
    while i < n:
        c = s[i]
        if c == ' ':
            i += 1
            continue
        # Two-char operators
        if i + 1 < n and s[i:i + 2] in ('<=', '>=', '!=', '->', '=>', ':='):
            slot.items.append(s[i:i + 2])
            i += 2
            continue
        if c == '\u2212':
            slot.items.append('-')
            i += 1
            continue
        if c == '\u03c0':
            slot.items.append('pi')
            i += 1
            continue
        if c == '\u221e':
            slot.items.append('oo')
            i += 1
            continue
        if c == '\u03b8':
            slot.items.append('theta')
            i += 1
            continue
        if c == '/':
            # Wrap preceding term in slot into numerator, parse next factor as denominator
            num_items, _ = _pop_preceding_term(slot, len(slot.items))
            j = i + 1
            while j < n and s[j] == ' ':
                j += 1
            den_str, next_i = _read_factor(s, j)
            nd = Node('frac', [Slot('num', num_items), Slot('den')], parent_slot=slot)
            _parse_into_slot(nd.slots[1], _strip_outer_p(den_str))
            slot.items.append(nd)
            i = next_i
            continue
        if c == '^':
            base_items, _ = _pop_preceding_atom(slot, len(slot.items))
            j = i + 1
            while j < n and s[j] == ' ':
                j += 1
            exp_str, next_i = _read_factor(s, j)
            nd = Node('pow', [Slot('base', base_items), Slot('exp')], parent_slot=slot)
            _parse_into_slot(nd.slots[1], _strip_outer_p(exp_str))
            slot.items.append(nd)
            i = next_i
            continue
        if _is_alpha(c):
            j = i
            while j < n and (_is_alpha(s[j]) or _is_digit(s[j]) or s[j] == '_'):
                j += 1
            word = s[i:j]
            # Check function call
            if j < n and s[j] == '(':
                end = _find_match_close(s, j)
                if end > j:
                    args = _split_top_args(s[j + 1:end])
                    nd = _build_call_node(word, args)
                    if nd is not None:
                        nd.parent_slot = slot
                        slot.items.append(nd)
                        i = end + 1
                        continue
            if word in _WORD_TOKENS:
                slot.items.append(word)
            else:
                for ch in word:
                    slot.items.append(ch)
            i = j
            continue
        slot.items.append(c)
        i += 1

def _read_factor(s, i):
    n = len(s)
    if i >= n:
        return '', i
    if s[i] == '(':
        end = _find_match_close(s, i)
        if end > i:
            return s[i:end + 1], end + 1
    j = i
    if s[j] == '-':
        j += 1
    while j < n:
        c = s[j]
        if c in '([{':
            end = _find_match_close(s, j)
            if end > j:
                j = end + 1
                continue
            break
        if c in '+-*/=<> ,;)]}':
            break
        j += 1
    return s[i:j], j

def _build_call_node(name, args):
    low = name.lower()
    if low == 'sqrt' and len(args) == 1:
        nd, _ = _make_template_node('sqrt')
        _parse_into_slot(nd.slots[0], args[0])
        return nd
    if low == 'abs' and len(args) == 1:
        nd, _ = _make_template_node('abs')
        _parse_into_slot(nd.slots[0], args[0])
        return nd
    if low in ('integrate', 'int'):
        if len(args) == 2:
            nd, _ = _make_template_node('int')
            nd.slots[1].items = []
            _parse_into_slot(nd.slots[0], args[0])
            _parse_into_slot(nd.slots[1], args[1] or 'x')
            return nd
        if len(args) == 4:
            nd, _ = _make_template_node('defint')
            nd.slots[3].items = []
            _parse_into_slot(nd.slots[2], args[0])
            _parse_into_slot(nd.slots[3], args[1] or 'x')
            _parse_into_slot(nd.slots[0], args[2])
            _parse_into_slot(nd.slots[1], args[3])
            return nd
    if low == 'diff' and len(args) in (2, 3):
        nd, _ = _make_template_node('deriv')
        nd.slots[0].items = []
        _parse_into_slot(nd.slots[1], args[0])
        _parse_into_slot(nd.slots[0], args[1] or 'x')
        if len(args) == 3 and args[2].isdigit():
            nd.meta['order'] = int(args[2])
        return nd
    if low in ('limit', 'lim') and len(args) >= 3:
        nd, _ = _make_template_node('limit')
        nd.slots[0].items = []
        _parse_into_slot(nd.slots[2], args[0])
        _parse_into_slot(nd.slots[0], args[1] or 'x')
        tgt = args[2]
        if len(args) >= 4:
            d = args[3].strip().strip('"').strip("'")
            if d in ('+', '-'):
                tgt = tgt + d
        _parse_into_slot(nd.slots[1], tgt)
        return nd
    if low == 'sum' and len(args) == 4:
        nd, _ = _make_template_node('sum')
        nd.slots[0].items = []
        _parse_into_slot(nd.slots[3], args[0])
        _parse_into_slot(nd.slots[0], args[1] or 'n')
        _parse_into_slot(nd.slots[1], args[2])
        _parse_into_slot(nd.slots[2], args[3])
        return nd
    if low in ('log', 'logb') and len(args) == 2:
        nd, _ = _make_template_node('logb')
        _parse_into_slot(nd.slots[1], args[0])
        _parse_into_slot(nd.slots[0], args[1])
        return nd
    # General call node
    ft = _get_func_tpl(low)
    labels = ft[1] if ft is not None else tuple('arg' for _ in args)
    slots = []
    for idx in range(len(args)):
        lbl = labels[idx] if idx < len(labels) else 'arg'
        sl = Slot(lbl)
        _parse_into_slot(sl, args[idx])
        slots.append(sl)
    if not slots:
        slots.append(Slot('x'))
    return Node('call', slots, {'name': name})


# ---------------------------------------------------------------------------
# Term & Atom Extraction Helpers (for '/' fraction wrapping and '^' exponent)
# ---------------------------------------------------------------------------
def _pop_preceding_term(slot, pos):
    """Pop the multiplicative term immediately before pos in slot. Returns (items, removed_count)."""
    if pos <= 0:
        return [], 0
    i = pos - 1
    while i >= 0:
        it = slot.items[i]
        if isinstance(it, Node):
            i -= 1
            continue
        if it in (')', ']', '}'):
            op = '(' if it == ')' else ('[' if it == ']' else '{')
            depth = 1
            j = i - 1
            while j >= 0 and depth > 0:
                if slot.items[j] == it:
                    depth += 1
                elif slot.items[j] == op:
                    depth -= 1
                j -= 1
            if depth == 0:
                i = j
                continue
            break
        if it in _OP_TOKENS or it in ('(', '[', '{'):
            break
        i -= 1
    start = i + 1
    if start >= pos:
        return [], 0
    taken = slot.items[start:pos]
    removed = pos - start
    del slot.items[start:pos]
    # Strip redundant single outer (...) when wrapping into numerator
    if len(taken) >= 2 and taken[0] == '(' and taken[-1] == ')':
        depth = 0
        wraps_all = True
        for k in range(len(taken) - 1):
            if taken[k] == '(':
                depth += 1
            elif taken[k] == ')':
                depth -= 1
                if depth == 0:
                    wraps_all = False
                    break
        if wraps_all:
            taken = taken[1:-1]
    return taken, removed

def _pop_preceding_atom(slot, pos):
    """Pop the single atom/operand immediately before pos in slot. Returns (items, removed_count)."""
    if pos <= 0:
        return [], 0
    last = slot.items[pos - 1]
    if isinstance(last, Node):
        return [slot.items.pop(pos - 1)], 1
    if last in (')', ']', '}'):
        op = '(' if last == ')' else ('[' if last == ']' else '{')
        depth = 1
        j = pos - 2
        while j >= 0 and depth > 0:
            if slot.items[j] == last:
                depth += 1
            elif slot.items[j] == op:
                depth -= 1
            j -= 1
        if depth == 0:
            start = j + 1
            taken = slot.items[start:pos]
            removed = pos - start
            del slot.items[start:pos]
            return taken, removed
    if last in _WORD_TOKENS:
        return [slot.items.pop(pos - 1)], 1
    if isinstance(last, str) and (_is_digit(last) or last == '.'):
        j = pos - 1
        while j > 0 and isinstance(slot.items[j - 1], str) and (
                _is_digit(slot.items[j - 1]) or slot.items[j - 1] == '.'):
            j -= 1
        taken = slot.items[j:pos]
        removed = pos - j
        del slot.items[j:pos]
        return taken, removed
    if isinstance(last, str) and _is_alpha(last):
        return [slot.items.pop(pos - 1)], 1
    return [], 0


# ---------------------------------------------------------------------------
# MathEditor Class
# ---------------------------------------------------------------------------
class MathEditor:
    """Strict FlowCE live 2D textbook math editor."""

    def __init__(self):
        self.root = Slot('')
        self.slot = self.root
        self.pos = 0
        self._entry_idx = -1
        self._second = False

    @property
    def second_active(self):
        return self._second

    def reset(self):
        self.root = Slot('')
        self.slot = self.root
        self.pos = 0
        self._entry_idx = -1
        self._second = False

    def is_empty(self):
        return self.root.is_empty()

    def set_from_str(self, s):
        self.reset()
        if s:
            _parse_into_slot(self.root, str(s))
        self.slot = self.root
        self.pos = len(self.root.items)

    def to_expr_str(self):
        return self.root.to_expr_str()

    def get_text(self):
        return self.to_expr_str()

    def to_2d_spec(self, show_caret=True):
        return self.root.to_2d_spec(self.slot, self.pos, show_caret)

    def _insert_item(self, item):
        if isinstance(item, Node):
            item.parent_slot = self.slot
        self.slot.items.insert(self.pos, item)
        self.pos += 1

    def insert_text(self, s):
        """Insert a symbol/token string (e.g. 'pi', 'oo', '<=', \"'\") at the caret."""
        self._entry_idx = -1
        s = str(s)
        if not s:
            return
        if s in _WORD_TOKENS or s in _OP_TOKENS or s in ("'", "''"):
            self._insert_item(s)
        elif s.endswith('()') and _get_func_tpl(s[:-2]) is not None:
            self.insert_template(s[:-2], wrap_existing=False)
        else:
            for ch in s:
                self._insert_item(ch)

    def insert_template(self, kind, wrap_existing=True):
        """Insert a 2D template at the caret (optionally wrapping preceding term)."""
        self._entry_idx = -1
        if kind == 'frac':
            taken, rem = _pop_preceding_term(self.slot, self.pos) if wrap_existing else ([], 0)
            self.pos -= rem
            if self.pos < 0:
                self.pos = 0
            nd = Node('frac', [Slot('num', taken), Slot('den')], parent_slot=self.slot)
            self.slot.items.insert(self.pos, nd)
            if taken:
                self.slot = nd.slots[1]
                self.pos = 0
            else:
                self.slot = nd.slots[0]
                self.pos = 0
            return

        if kind == 'pow':
            taken, rem = _pop_preceding_atom(self.slot, self.pos) if wrap_existing else ([], 0)
            self.pos -= rem
            if self.pos < 0:
                self.pos = 0
            nd = Node('pow', [Slot('base', taken), Slot('exp')], parent_slot=self.slot)
            self.slot.items.insert(self.pos, nd)
            if taken:
                self.slot = nd.slots[1]
                self.pos = 0
            else:
                self.slot = nd.slots[0]
                self.pos = 0
            return

        nd, focus_idx = _make_template_node(kind)
        if wrap_existing and self.slot is self.root and not self.root.is_empty():
            # Wrap entire top-level expression into the primary body slot of the template
            body_idx = {
                'sqrt': 0, 'nthroot': 1, 'abs': 0, 'int': 0,
                'defint': 2, 'deriv': 1, 'limit': 2, 'sum': 3,
                'logb': 1, 'call': 0,
            }.get(nd.kind)
            if body_idx is not None:
                old_items = self.root.items
                self.root.items = []
                nd.slots[body_idx].items = old_items
                for it in old_items:
                    if isinstance(it, Node):
                        it.parent_slot = nd.slots[body_idx]
                nd.parent_slot = self.root
                self.root.items.append(nd)
                # Place caret in the next unfilled slot (e.g., lo for defint/sum, target for limit, base for logb)
                if nd.kind == 'defint':
                    self.slot, self.pos = nd.slots[0], 0
                elif nd.kind == 'sum':
                    self.slot, self.pos = nd.slots[1], 0
                elif nd.kind == 'limit':
                    self.slot, self.pos = nd.slots[1], 0
                elif nd.kind == 'logb':
                    self.slot, self.pos = nd.slots[0], 0
                elif nd.kind == 'nthroot':
                    self.slot, self.pos = nd.slots[0], 0
                else:
                    self.slot, self.pos = self.root, len(self.root.items)
                return

        nd.parent_slot = self.slot
        self.slot.items.insert(self.pos, nd)
        self.slot = nd.slots[focus_idx]
        self.pos = len(self.slot.items)

    def wrap_with_func(self, fn_name, fallback_ans=False):
        """Wrap current expression (e.g. x^2-1 -> factor(x^2-1)).
        If empty and fallback_ans=True, wraps 'Ans'; else opens empty labeled box.
        """
        self._entry_idx = -1
        low = str(fn_name).lower()
        # Map calculus/math names to native 2D template nodes
        alias_2d = {
            'integrate': 'int', 'int': 'int', 'defint': 'defint',
            'diff': 'deriv', 'deriv': 'deriv',
            'limit': 'limit', 'lim': 'limit',
            'sum': 'sum', 'sqrt': 'sqrt', 'abs': 'abs', 'logb': 'logb',
        }
        if low in alias_2d:
            if self.is_empty():
                if fallback_ans:
                    self._insert_item('Ans')
                    self.insert_template(alias_2d[low], wrap_existing=True)
                else:
                    self.insert_template(alias_2d[low], wrap_existing=False)
            else:
                self.insert_template(alias_2d[low], wrap_existing=True)
            return

        nd, _ = _make_template_node(low if _get_func_tpl(low) is not None else fn_name)
        if not self.is_empty():
            old_items = self.root.items
            self.root.items = []
            nd.slots[0].items = old_items
            for it in old_items:
                if isinstance(it, Node):
                    it.parent_slot = nd.slots[0]
            nd.parent_slot = self.root
            self.root.items.append(nd)
            # If 2nd slot is empty (e.g. quo/rem), put caret there; else after call
            if len(nd.slots) > 1 and nd.slots[1].is_empty():
                self.slot, self.pos = nd.slots[1], 0
            else:
                self.slot, self.pos = self.root, len(self.root.items)
        elif fallback_ans:
            nd.slots[0].items = ['Ans']
            nd.parent_slot = self.root
            self.root.items.append(nd)
            if len(nd.slots) > 1 and nd.slots[1].is_empty():
                self.slot, self.pos = nd.slots[1], 0
            else:
                self.slot, self.pos = self.root, len(self.root.items)
        else:
            nd.parent_slot = self.slot
            self.slot.items.insert(self.pos, nd)
            self.slot, self.pos = nd.slots[0], 0

    def _move_right(self):
        if self.pos < len(self.slot.items):
            it = self.slot.items[self.pos]
            if isinstance(it, Node):
                self.slot = it.slots[0]
                self.pos = 0
            else:
                self.pos += 1
            return True
        # At end of slot: advance to next sibling slot or exit parent node
        nd = self.slot.parent
        if nd is None:
            return False
        if self.slot.slot_idx + 1 < len(nd.slots):
            self.slot = nd.slots[self.slot.slot_idx + 1]
            self.pos = 0
            return True
        ps = nd.parent_slot
        idx = ps.items.index(nd)
        self.slot = ps
        self.pos = idx + 1
        return True

    def _move_left(self):
        if self.pos > 0:
            it = self.slot.items[self.pos - 1]
            if isinstance(it, Node):
                self.slot = it.slots[-1]
                self.pos = len(self.slot.items)
            else:
                self.pos -= 1
            return True
        nd = self.slot.parent
        if nd is None:
            return False
        if self.slot.slot_idx > 0:
            self.slot = nd.slots[self.slot.slot_idx - 1]
            self.pos = len(self.slot.items)
            return True
        ps = nd.parent_slot
        idx = ps.items.index(nd)
        self.slot = ps
        self.pos = idx
        return True

    def _move_vertical(self, direction):
        """direction: 'up' or 'down'. Returns True if moved inside a 2D node."""
        cur = self.slot
        while cur is not None and cur.parent is not None:
            nd = cur.parent
            si = cur.slot_idx
            k = nd.kind
            tgt = None
            if k == 'frac':
                if direction == 'down' and si == 0:
                    tgt = 1
                elif direction == 'up' and si == 1:
                    tgt = 0
            elif k == 'pow':
                if direction == 'down' and si == 1:
                    tgt = 0
                elif direction == 'up' and si == 0:
                    tgt = 1
            elif k == 'sub':
                if direction == 'up' and si == 1:
                    tgt = 0
                elif direction == 'down' and si == 0:
                    tgt = 1
            elif k == 'defint':
                if direction == 'up' and si == 0:
                    tgt = 1
                elif direction == 'down' and si == 1:
                    tgt = 0
            elif k == 'sum':
                if direction == 'up' and si in (0, 1):
                    tgt = 2
                elif direction == 'down' and si == 2:
                    tgt = 1
            elif k == 'limit':
                if direction == 'down' and si == 2:
                    tgt = 1
                elif direction == 'up' and si in (0, 1):
                    tgt = 2
            elif k == 'logb':
                if direction == 'up' and si == 0:
                    tgt = 1
                elif direction == 'down' and si == 1:
                    tgt = 0
            elif k == 'mat2':
                if direction == 'down' and si in (0, 1):
                    tgt = si + 2
                elif direction == 'up' and si in (2, 3):
                    tgt = si - 2
            if tgt is not None:
                self.slot = nd.slots[tgt]
                self.pos = len(self.slot.items)
                return True
            cur = nd.parent_slot
        return False

    def _unwrap_node(self, nd, keep_slot_idx):
        ps = nd.parent_slot
        idx = ps.items.index(nd)
        kept = list(nd.slots[keep_slot_idx].items) if keep_slot_idx is not None else []
        for it in kept:
            if isinstance(it, Node):
                it.parent_slot = ps
        ps.items[idx:idx + 1] = kept
        self.slot = ps
        self.pos = idx + len(kept)

    def _backspace(self):
        if self.pos > 0:
            prev = self.slot.items[self.pos - 1]
            if isinstance(prev, Node):
                if prev.all_blank_or_default():
                    del self.slot.items[self.pos - 1]
                    self.pos -= 1
                else:
                    # Step into end of last slot (FlowCE / MathPrint feel)
                    self.slot = prev.slots[-1]
                    self.pos = len(self.slot.items)
                return
            # Delete matching empty parens () together
            if (prev == '(' and self.pos < len(self.slot.items) and
                    self.slot.items[self.pos] == ')'):
                del self.slot.items[self.pos - 1:self.pos + 1]
                self.pos -= 1
                return
            del self.slot.items[self.pos - 1]
            self.pos -= 1
            return

        # pos == 0 inside a nested slot
        nd = self.slot.parent
        if nd is None:
            return
        si = self.slot.slot_idx
        k = nd.kind
        if nd.all_blank_or_default():
            self._unwrap_node(nd, None)
            return
        if k == 'frac':
            if si == 1:
                if nd.slots[1].is_empty():
                    self._unwrap_node(nd, 0)
                else:
                    self.slot = nd.slots[0]
                    self.pos = len(self.slot.items)
            else:
                if nd.slots[1].is_empty():
                    self._unwrap_node(nd, 0)
                    self.pos = max(0, self.pos - len(nd.slots[0].items))
                else:
                    ps = nd.parent_slot
                    self.pos = ps.items.index(nd)
                    self.slot = ps
            return
        if k == 'pow':
            if si == 1 and nd.slots[1].is_empty():
                self._unwrap_node(nd, 0)
            else:
                self._move_left()
            return
        if k in ('sqrt', 'abs', 'call') and si == 0:
            self._unwrap_node(nd, 0)
            return
        if k in ('int', 'deriv') and si == (0 if k == 'int' else 1):
            self._unwrap_node(nd, si)
            return
        # Default: move left into previous slot / exit node
        self._move_left()

    def handle_key(self, key_token, last_ans_str=None, history_inputs=None):
        """Process one canonical key token. Returns action string or None."""
        if not key_token:
            return None
        k = str(key_token)

        # 2nd prefix handling
        if k == '2nd':
            self._second = not self._second
            return None
        if self._second:
            self._second = False
            sec_map = {
                'neg': 'ans', 'enter': 'entry', 'sq': 'sqrt',
                'mode': 'quit', '^': 'pi',
                'sin': 'arcsin', 'cos': 'arccos', 'tan': 'arctan',
                'ln': 'exp',
            }
            if k in sec_map:
                k = sec_map[k]
            elif k == 'log':
                self._insert_item('1')
                self._insert_item('0')
                self.insert_template('pow', wrap_existing=True)
                return None

        # 2nd ENTER: cycle previous inputs
        if k == 'entry':
            if history_inputs:
                n_h = len(history_inputs)
                if self._entry_idx < 0:
                    self._entry_idx = n_h - 1
                else:
                    self._entry_idx = (self._entry_idx - 1) % n_h
                saved = self._entry_idx
                self.set_from_str(history_inputs[saved])
                self._entry_idx = saved
            return None

        # Reset entry cycle on any other key
        self._entry_idx = -1

        if k == 'clear':
            if self.is_empty():
                return 'clear_ans'
            self.reset()
            return None

        if k == 'enter':
            if self.is_empty():
                return 'enter_empty'
            return 'eval'

        if k == 'del':
            self._backspace()
            return None

        if k == 'left':
            self._move_left()
            return None

        if k == 'right':
            if self.is_empty():
                return 'action_row'
            self._move_right()
            return None

        if k == 'up':
            if self._move_vertical('up'):
                return None
            return 'open_history'

        if k == 'down':
            if self._move_vertical('down'):
                return None
            return 'open_search'

        # TI-style Ans auto-prepend on empty line for binary ops, ^, sq
        if self.is_empty() and last_ans_str and k in ('+', '-', '*', '/', '^', 'sq'):
            self._insert_item('Ans')

        if k == 'neg':
            self._insert_item('-')
            return None

        if k == 'ans':
            self._insert_item('Ans')
            return None

        if k == 'sto':
            self._insert_item('->')
            return None

        if k == 'var_x':
            self._insert_item('x')
            return None

        if k == '/':
            self.insert_template('frac', wrap_existing=True)
            return None

        if k == '^':
            self.insert_template('pow', wrap_existing=True)
            return None

        if k == 'sq':
            taken, rem = _pop_preceding_atom(self.slot, self.pos)
            self.pos -= rem
            if self.pos < 0:
                self.pos = 0
            nd = Node('pow', [Slot('base', taken), Slot('exp', ['2'])], parent_slot=self.slot)
            self.slot.items.insert(self.pos, nd)
            if taken:
                self.pos += 1
            else:
                self.slot = nd.slots[0]
                self.pos = 0
            return None

        if k == 'sqrt':
            self.insert_template('sqrt', wrap_existing=False)
            return None

        if k in ('sin', 'cos', 'tan', 'ln', 'log', 'arcsin', 'arccos',
                 'arctan', 'csc', 'sec', 'cot', 'exp'):
            self.insert_template(k, wrap_existing=False)
            return None

        if k == 'lparen' or k == '(':
            self.slot.items.insert(self.pos, '(')
            self.slot.items.insert(self.pos + 1, ')')
            self.pos += 1
            return None

        if k == 'rparen' or k == ')':
            if self.pos < len(self.slot.items) and self.slot.items[self.pos] == ')':
                self.pos += 1
            else:
                # If inside a 2D call/pow/frac at end of last slot, step out cleanly
                if self.pos == len(self.slot.items) and self.slot.parent is not None:
                    self._move_right()
                else:
                    self._insert_item(')')
            return None

        if k == 'comma' or k == ',':
            # If inside a multi-slot call/template, jump to next slot!
            nd = self.slot.parent
            if nd is not None and nd.kind == 'call' and self.slot.slot_idx + 1 < len(nd.slots):
                self.slot = nd.slots[self.slot.slot_idx + 1]
                self.pos = 0
                return None
            self._insert_item(',')
            return None

        if k in _WORD_TOKENS:
            self._insert_item(k)
            return None

        # Single printable characters (digits, letters, operators, brackets)
        if len(k) == 1 and (
                _is_digit(k) or _is_alpha(k) or k in '.+-*=<>[]{}!_\' '):
            self._insert_item(k)
            return None

        return None

    def active_hint(self):
        """Return FlowCE signature + example hint string for active template/command, or None."""
        # 1. Check enclosing 2D node chain
        cur = self.slot
        while cur is not None and cur.parent is not None:
            nd = cur.parent
            if nd.kind == 'call':
                h = _get_hint(nd.meta.get('name', '').lower())
                if h is not None:
                    return h
            else:
                h = _get_hint(nd.kind)
                if h is not None:
                    return h
            cur = nd.parent_slot

        # 2. Check if user is typing a known command name immediately before the caret
        if self.pos > 0:
            buf = []
            j = self.pos - 1
            while j >= 0 and isinstance(self.slot.items[j], str) and _is_alpha(self.slot.items[j]):
                buf.append(self.slot.items[j])
                j -= 1
            if buf:
                h = _get_hint(''.join(reversed(buf)).lower())
                if h is not None:
                    return h
        return None
