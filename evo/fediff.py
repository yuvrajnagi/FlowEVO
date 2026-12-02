# fediff.py - Symbolic Differentiation Engine (tiny standalone module for fecas/fecalc/felim)
from fecore import (Int, Sym, Call, ZERO, ONE, HALF, E, is_zero, mk_mul, mk_add, has_sym, free_vars, eval_call_basic)
from fesimp import _S

def _c(n, *a): return Call(n, a)


def diff_expr(e, var_name, order=1):
    if order <= 0: return e
    if e.tag == 'rel' and e.op == '=':
        F = e.lhs - e.rhs; vs = free_vars(F) - {var_name}
        dep = 'y' if 'y' in vs else (sorted(vs)[0] if vs else None)
        return _S(-diff_expr(F, var_name, 1) / diff_expr(F, dep, 1)) if dep else diff_expr(F, var_name, order)
    cur = e
    for _ in range(order): cur = _S(_d1(cur, var_name))
    return cur


def _d1(e, x):
    t = e.tag
    if t in ('int', 'rat', 'flt', 'str'): return ZERO
    if t == 'sym': return ONE if e.name == x else ZERO
    if not has_sym(e, x): return ZERO
    if t == 'add': return mk_add([_d1(y, x) for y in e.terms])
    if t == 'mul':
        fs = e.factors
        out = [mk_mul(list(fs[:i]) + [df] + list(fs[i + 1:])) for i, f in enumerate(fs) for df in (_d1(f, x),) if not is_zero(df)]
        return mk_add(out) if out else ZERO
    if t == 'pow':
        b, ex = e.base, e.exp; hb, he = has_sym(b, x), has_sym(ex, x)
        if hb and not he: return ex * (b ** (ex - 1)) * _d1(b, x)
        if not hb and he: return e * (ONE if b == E else eval_call_basic('ln', (b,))) * _d1(ex, x)
        return e * (_d1(ex, x) * eval_call_basic('ln', (b,)) + ex * _d1(b, x) / b)
    if t == 'call':
        nm, a = e.name, e.args
        if len(a) == 1:
            u = a[0]; du = _d1(u, x)
            if is_zero(du): return ZERO
            if nm == 'sin': return _c('cos', u) * du
            if nm == 'cos': return -_c('sin', u) * du
            if nm == 'tan': return (_c('sec', u) ** 2) * du
            if nm == 'cot': return -(_c('csc', u) ** 2) * du
            if nm == 'sec': return _c('sec', u) * _c('tan', u) * du
            if nm == 'csc': return -_c('csc', u) * _c('cot', u) * du
            if nm == 'asin': return du / ((1 - u ** 2) ** HALF)
            if nm == 'acos': return -du / ((1 - u ** 2) ** HALF)
            if nm == 'atan': return du / (1 + u ** 2)
            if nm == 'sinh': return _c('cosh', u) * du
            if nm == 'cosh': return _c('sinh', u) * du
            if nm == 'tanh': return du / (_c('cosh', u) ** 2)
            if nm == 'ln': return du / u
            if nm == 'log': return du / (u * _c('ln', Int(10)))
            if nm == 'abs': return u * du / _c('abs', u)
        if nm == 'logb' and len(a) == 2:
            u, b = a
            return _d1(u, x) / (u * eval_call_basic('ln', (b,))) if not has_sym(b, x) else _d1(_c('ln', u) / _c('ln', b), x)
        return _c('diff', e, Sym(x))
    return ZERO
