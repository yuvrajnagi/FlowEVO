# feedit.py - Strict FlowCE live 2D textbook MathEditor (tree-based editable slots)
import gc
import sys

_FN_WORDS = ' int defint integrate deriv diff limit lim sum logb log ln sqrt nthroot abs frac pow mat2 factor expand simplify solve csolve partfrac quo rem taylor series riemann analyze desolve sin cos tan arcsin arccos arctan asin acos atan csc sec cot sinh cosh tanh exp grad dot cross complete_square '


def _evict_dp():
    if getattr(gc, 'mem_free', None) is not None and 'feedp' in sys.modules:
        del sys.modules['feedp']
        gc.collect()


def _get_hint(key, prefix=False):
    import feedp
    r = feedp._get_hint(key, prefix)
    _evict_dp()
    return r


def lookup_hint(text):
    import feedp
    r = feedp.lookup_hint(text)
    _evict_dp()
    return r


def _get_func_tpl(name):
    import feedp
    r = feedp._get_func_tpl(name)
    _evict_dp()
    return r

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
                if len(word) >= 2 and (' ' + word.lower() + ' ') in _FN_WORDS:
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
    import feedp
    r = feedp._make_template_node(kind)
    _evict_dp()
    return r


def _parse_into_slot(slot, text):
    import feedp
    feedp.parse_into_slot(slot, text)
    _evict_dp()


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
