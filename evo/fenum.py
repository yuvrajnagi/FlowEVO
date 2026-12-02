# fenum.py - Fast pure-float RPN expression compiler & evaluator (imports math only)
import math

_PI = math.pi
_E = math.e
_FN = (
    "sin", "cos", "tan", "csc", "sec", "cot",
    "asin", "acos", "atan", "arcsin", "arccos", "arctan",
    "sinh", "cosh", "tanh", "ln", "log", "log10",
    "sqrt", "cbrt", "abs", "exp", "floor", "ceil", "sign",
)
_REPL = (
    ("\u2212", "-"), ("\u00d7", "*"), ("\u00b7", "*"), ("\u00f7", "/"),
    ("\u03c0", " pi "), ("\u03b8", " theta "), ("\u221a", " sqrt"),
    ("\u221e", " oo "), ("\u00b2", "^2"), ("\u00b3", "^3"),
    ("\u2074", "^4"), ("\u2075", "^5"), ("\u2076", "^6"),
    ("\u2077", "^7"), ("\u2078", "^8"), ("\u2079", "^9"),
)


def _tok(s):
    for a, b in _REPL:
        if a in s:
            s = s.replace(a, b)
    s = s.replace("**", "^")
    ts, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if c <= " ":
            i += 1
        elif c.isdigit() or (c == "." and i + 1 < n and s[i + 1].isdigit()):
            j = i + 1
            while j < n and (s[j].isdigit() or s[j] == "."):
                j += 1
            if j < n and s[j] in "eE":
                k = j + 1
                if k < n and s[k] in "+-":
                    k += 1
                if k < n and s[k].isdigit():
                    j = k + 1
                    while j < n and s[j].isdigit():
                        j += 1
            ts.append((0, float(s[i:j])))
            i = j
        elif c.isalpha() or c == "_":
            j = i + 1
            while j < n and (s[j].isalnum() or s[j] == "_"):
                j += 1
            ts.append((1, s[i:j]))
            i = j
        elif c in "+-*/^(),":
            ts.append((2, c))
            i += 1
        else:
            return None
    out = []
    m = len(ts)
    for k in range(m):
        tk = ts[k]
        out.append(tk)
        if k + 1 < m:
            t1, v1 = tk
            t2, v2 = ts[k + 1]
            if (
                (t1 == 0 and (t2 == 1 or v2 == "("))
                or (t1 == 2 and v1 == ")" and (t2 in (0, 1) or v2 == "("))
                or (t1 == 1 and v1.lower() not in _FN and (t2 in (0, 1) or v2 == "("))
            ):
                out.append((2, "*"))
    return out


def compile_float(expr_str):
    if not expr_str:
        return None
    ts = _tok(str(expr_str))
    if not ts:
        return None
    L = len(ts)
    pos = [0]
    code = []

    def pk():
        return ts[pos[0]] if pos[0] < L else (-1, None)

    def eat(v=None):
        tk = pk()
        if v is not None and tk != (2, v):
            raise ValueError()
        pos[0] += 1
        return tk

    def pa():
        pm()
        while pk()[0] == 2 and pk()[1] in "+-":
            op = eat()[1]
            pm()
            code.append((2, op))

    def pm():
        pu()
        while pk()[0] == 2 and pk()[1] in "*/":
            op = eat()[1]
            pu()
            code.append((2, op))

    def pu():
        tk = pk()
        if tk == (2, "-"):
            eat()
            pu()
            code.append((2, "neg"))
        elif tk == (2, "+"):
            eat()
            pu()
        else:
            pp()

    def pp():
        pat()
        if pk() == (2, "^"):
            eat()
            pu()
            code.append((2, "^"))

    def pat():
        t, v = pk()
        if t == 0:
            eat()
            code.append((0, v))
            return
        if t == 1:
            eat()
            vl = v.lower()
            if pk() == (2, "("):
                if vl not in _FN:
                    raise ValueError()
                eat("(")
                pa()
                na = 1
                while pk() == (2, ","):
                    eat(",")
                    pa()
                    na += 1
                eat(")")
                if na == 2 and vl == "log":
                    code.append((2, "log2a"))
                elif na == 1:
                    code.append((2, vl))
                else:
                    raise ValueError()
                return
            if vl == "pi":
                code.append((0, _PI))
            elif vl == "e":
                code.append((0, _E))
            else:
                code.append((1, v))
            return
        if (t, v) == (2, "("):
            eat("(")
            pa()
            eat(")")
            return
        raise ValueError()

    try:
        pa()
        if pos[0] != L:
            return None
        return tuple(code)
    except Exception:
        return None


def eval_float(compiled_or_str, var_map=None, env=None, angle_mode="rad", _seen=None):
    if compiled_or_str is None:
        return None
    if isinstance(compiled_or_str, str):
        code = compile_float(compiled_or_str)
    elif isinstance(compiled_or_str, tuple):
        code = compiled_or_str
    else:
        return None
    if not code:
        return None
    deg = angle_mode == "deg"
    sc = (_PI / 180.0) if deg else 1.0
    isc = (180.0 / _PI) if deg else 1.0
    st = []
    try:
        for tag, val in code:
            if tag == 0:
                st.append(val)
            elif tag == 1:
                if var_map and val in var_map:
                    v = var_map[val]
                    if v is None:
                        return None
                    st.append(float(v))
                elif env and val in env:
                    ev = env[val]
                    if isinstance(ev, (int, float)):
                        st.append(float(ev))
                    elif isinstance(ev, str):
                        sn = _seen or set()
                        if val in sn or len(sn) >= 4:
                            return None
                        rv = eval_float(ev, var_map, env, angle_mode, sn | {val})
                        if rv is None:
                            return None
                        st.append(rv)
                    else:
                        return None
                else:
                    return None
            else:
                if val == "+":
                    b = st.pop()
                    st[-1] += b
                elif val == "-":
                    b = st.pop()
                    st[-1] -= b
                elif val == "*":
                    b = st.pop()
                    st[-1] *= b
                elif val == "/":
                    b = st.pop()
                    st[-1] /= b
                elif val == "^":
                    b = st.pop()
                    a = st[-1]
                    if a < 0.0:
                        rb = round(b)
                        if abs(b - rb) < 1e-12:
                            st[-1] = a ** int(rb)
                        else:
                            return None
                    else:
                        st[-1] = a ** b
                elif val == "neg":
                    st[-1] = -st[-1]
                elif val == "log2a":
                    b = st.pop()
                    st[-1] = math.log(st[-1]) / math.log(b)
                else:
                    u = st[-1]
                    if val == "sin":
                        r = math.sin(u * sc)
                    elif val == "cos":
                        r = math.cos(u * sc)
                    elif val == "tan":
                        r = math.tan(u * sc)
                    elif val == "csc":
                        r = 1.0 / math.sin(u * sc)
                    elif val == "sec":
                        r = 1.0 / math.cos(u * sc)
                    elif val == "cot":
                        r = math.cos(u * sc) / math.sin(u * sc)
                    elif val in ("asin", "arcsin"):
                        r = math.asin(u) * isc
                    elif val in ("acos", "arccos"):
                        r = math.acos(u) * isc
                    elif val in ("atan", "arctan"):
                        r = math.atan(u) * isc
                    elif val == "sinh":
                        r = math.sinh(u)
                    elif val == "cosh":
                        r = math.cosh(u)
                    elif val == "tanh":
                        r = math.tanh(u)
                    elif val == "ln":
                        r = math.log(u)
                    elif val in ("log", "log10"):
                        r = math.log10(u)
                    elif val == "sqrt":
                        r = math.sqrt(u)
                    elif val == "cbrt":
                        r = -((-u) ** (1.0 / 3.0)) if u < 0.0 else (u ** (1.0 / 3.0))
                    elif val == "abs":
                        r = abs(u)
                    elif val == "exp":
                        r = math.exp(u)
                    elif val == "floor":
                        r = float(math.floor(u))
                    elif val == "ceil":
                        r = float(math.ceil(u))
                    elif val == "sign":
                        r = 1.0 if u > 0.0 else (-1.0 if u < 0.0 else 0.0)
                    else:
                        return None
                    st[-1] = r
        if len(st) != 1:
            return None
        r = st[0]
        if isinstance(r, complex):
            return None
        r = float(r)
        return None if (math.isnan(r) or math.isinf(r)) else r
    except Exception:
        return None
