# feedp.py - Hints, template constructors & String -> 2D Slot/Node parser (lazy-loaded by feedit)
from feedit import (
    Slot, Node, _WORD_TOKENS, _is_alpha, _is_digit,
    _pop_preceding_term, _pop_preceding_atom,
)

_HINTS_DATA = (
    "int|integrate(f,x) - Antiderivative\n"
    "defint|integrate(f,x,a,b) - Definite integral\n"
    "integrate|integrate(f,x[,a,b]) - Integral\n"
    "deriv|diff(f,x) - Derivative\n"
    "diff|diff(f,x[,n]) - Derivative\n"
    "limit|limit(f,x,a) - Limit x->a\n"
    "lim|limit(f,x,a) - Limit x->a\n"
    "sum|sum(f,n,a,b) - Summation\n"
    "logb|log(x,b) - Log base b\n"
    "log|log(x[,b]) - Log base 10 or b\n"
    "ln|ln(x) - Natural log\n"
    "sqrt|sqrt(x) - Square root\n"
    "nthroot|nth root of x\n"
    "abs|abs(x) - Absolute value\n"
    "frac|a/b - Fraction (up/down)\n"
    "pow|a^b - Power (right exits)\n"
    "mat2|2x2 Matrix\n"
    "factor|factor(expr) - Factor poly\n"
    "expand|expand(expr) - Expand\n"
    "simplify|simplify(expr) - Simplify\n"
    "solve|solve(eq,x) - Solve equation\n"
    "csolve|csolve(eq,x) - Complex solve\n"
    "partfrac|partfrac(expr,x) - Partial fracs\n"
    "quo|quo(p,q,x) - Poly quotient\n"
    "rem|rem(p,q,x) - Poly remainder\n"
    "taylor|taylor(f,x,a,n) - Taylor poly\n"
    "series|series(f,x,a,n) - Power series\n"
    "riemann|riemann(f,x,a,b,n) - Riemann sum\n"
    "analyze|analyze(f) - Curve study\n"
    "desolve|desolve(ode,x,y) - Diff eq\n"
    "sin|sin(x) - Sine\n"
    "cos|cos(x) - Cosine\n"
    "tan|tan(x) - Tangent\n"
    "arcsin|arcsin(x) - Inverse sine\n"
    "arccos|arccos(x) - Inverse cosine\n"
    "arctan|arctan(x) - Inverse tan\n"
    "asin|asin(x) - Inverse sine\n"
    "acos|acos(x) - Inverse cosine\n"
    "atan|atan(x) - Inverse tan\n"
    "csc|csc(x) - 1/sin(x)\n"
    "sec|sec(x) - 1/cos(x)\n"
    "cot|cot(x) - 1/tan(x)\n"
    "exp|exp(x) - e^x\n"
    "grad|grad(f,[x,y]) - Gradient\n"
    "dot|dot(u,v) - Dot product\n"
    "cross|cross(u,v) - Cross product\n"
    "complete_square|complete_square(expr,x)\n"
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
        p, n = 0, len(_HINTS_DATA)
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
    'factor': (('expr',), None), 'expand': (('expr',), None),
    'simplify': (('expr',), None), 'analyze': (('f',), None),
    'solve': (('eq', 'var'), (None, 'x')), 'csolve': (('eq', 'var'), (None, 'x')),
    'partfrac': (('expr', 'var'), (None, 'x')),
    'quo': (('p', 'q', 'var'), (None, None, 'x')), 'rem': (('p', 'q', 'var'), (None, None, 'x')),
    'taylor': (('f', 'var', 'a', 'deg'), (None, 'x', '0', '5')),
    'riemann': (('f', 'var', 'a', 'b', 'n'), (None, 'x', '0', '1', '4')),
    'desolve': (('ode', 'x', 'y'), (None, 'x', 'y')),
    'complete_square': (('expr', 'x'), (None, 'x')),
    'dot': (('u', 'v'), None), 'cross': (('u', 'v'), None),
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


def _make_template_node(kind):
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
        return Node('defint', [Slot('a'), Slot('b'), Slot('f'), Slot('x', ['x'], default_val='x')]), 0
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
            slots.append(Slot(labels[i], list(dv) if dv else [], default_val=dv))
        return Node('call', slots, {'name': fn}), 0
    return Node('call', [Slot('x')], {'name': str(kind)}), 0


def _split_top_args(s):
    args, depth, start = [], 0, 0
    for i, c in enumerate(s):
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


def _read_factor(s, i):
    n = len(s)
    if i >= n:
        return '', i
    if s[i] == '(':
        end = _find_match_close(s, i)
        if end > i:
            return s[i:end + 1], end + 1
    j = i + (1 if s[i] == '-' else 0)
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
    if low in ('sqrt', 'abs') and len(args) == 1:
        nd, _ = _make_template_node(low)
        parse_into_slot(nd.slots[0], args[0])
        return nd
    if low in ('integrate', 'int'):
        if len(args) == 2:
            nd, _ = _make_template_node('int')
            nd.slots[1].items = []
            parse_into_slot(nd.slots[0], args[0])
            parse_into_slot(nd.slots[1], args[1] or 'x')
            return nd
        if len(args) == 4:
            nd, _ = _make_template_node('defint')
            nd.slots[3].items = []
            parse_into_slot(nd.slots[2], args[0])
            parse_into_slot(nd.slots[3], args[1] or 'x')
            parse_into_slot(nd.slots[0], args[2])
            parse_into_slot(nd.slots[1], args[3])
            return nd
    if low == 'diff' and len(args) in (2, 3):
        nd, _ = _make_template_node('deriv')
        nd.slots[0].items = []
        parse_into_slot(nd.slots[1], args[0])
        parse_into_slot(nd.slots[0], args[1] or 'x')
        if len(args) == 3 and args[2].isdigit():
            nd.meta['order'] = int(args[2])
        return nd
    if low in ('limit', 'lim') and len(args) >= 3:
        nd, _ = _make_template_node('limit')
        nd.slots[0].items = []
        parse_into_slot(nd.slots[2], args[0])
        parse_into_slot(nd.slots[0], args[1] or 'x')
        tgt = args[2]
        if len(args) >= 4:
            d = args[3].strip().strip('"').strip("'")
            if d in ('+', '-'):
                tgt = tgt + d
        parse_into_slot(nd.slots[1], tgt)
        return nd
    if low == 'sum' and len(args) == 4:
        nd, _ = _make_template_node('sum')
        nd.slots[0].items = []
        parse_into_slot(nd.slots[3], args[0])
        parse_into_slot(nd.slots[0], args[1] or 'n')
        parse_into_slot(nd.slots[1], args[2])
        parse_into_slot(nd.slots[2], args[3])
        return nd
    if low in ('log', 'logb') and len(args) == 2:
        nd, _ = _make_template_node('logb')
        parse_into_slot(nd.slots[1], args[0])
        parse_into_slot(nd.slots[0], args[1])
        return nd
    ft = _get_func_tpl(low)
    labels = ft[1] if ft is not None else tuple('arg' for _ in args)
    slots = []
    for idx in range(len(args)):
        sl = Slot(labels[idx] if idx < len(labels) else 'arg')
        parse_into_slot(sl, args[idx])
        slots.append(sl)
    if not slots:
        slots.append(Slot('x'))
    return Node('call', slots, {'name': name})


def parse_into_slot(slot, text):
    s = text.strip()
    if not s:
        return
    n = len(s)
    if s.startswith('[[') and s.endswith(']]') and _find_match_close(s, 0) == n - 1:
        rows = _split_top_args(s[1:-1].strip())
        if len(rows) == 2 and all(r.startswith('[') and r.endswith(']') for r in rows):
            r0, r1 = _split_top_args(rows[0][1:-1]), _split_top_args(rows[1][1:-1])
            if len(r0) == 2 and len(r1) == 2:
                nd, _ = _make_template_node('mat2')
                for k, v in enumerate((r0[0], r0[1], r1[0], r1[1])):
                    parse_into_slot(nd.slots[k], v)
                nd.parent_slot = slot
                slot.items.append(nd)
                return
    i = 0
    while i < n:
        c = s[i]
        if c == ' ':
            i += 1
            continue
        if i + 1 < n and s[i:i + 2] in ('<=', '>=', '!=', '->', '=>', ':='):
            slot.items.append(s[i:i + 2])
            i += 2
            continue
        um = {'\u2212': '-', '\u03c0': 'pi', '\u221e': 'oo', '\u03b8': 'theta'}.get(c)
        if um is not None:
            slot.items.append(um)
            i += 1
            continue
        if c == '/':
            num_items, _ = _pop_preceding_term(slot, len(slot.items))
            j = i + 1
            while j < n and s[j] == ' ':
                j += 1
            den_str, next_i = _read_factor(s, j)
            nd = Node('frac', [Slot('num', num_items), Slot('den')], parent_slot=slot)
            parse_into_slot(nd.slots[1], _strip_outer_p(den_str))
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
            parse_into_slot(nd.slots[1], _strip_outer_p(exp_str))
            slot.items.append(nd)
            i = next_i
            continue
        if _is_alpha(c):
            j = i
            while j < n and (_is_alpha(s[j]) or _is_digit(s[j]) or s[j] == '_'):
                j += 1
            word = s[i:j]
            if j < n and s[j] == '(':
                end = _find_match_close(s, j)
                if end > j:
                    nd = _build_call_node(word, _split_top_args(s[j + 1:end]))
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
