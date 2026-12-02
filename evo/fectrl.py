# fectrl.py - Cold-path FlowEvo controller & Calculus Applications evaluator (no top-level feui)
import gc
import math
import sys

try:
    import ti_system as _ts
except ImportError:
    _ts = None

MAX_HISTORY = 16


def _safe_spec2d(x):
    if isinstance(x, tuple) and x:
        return x
    s = str(x or "")
    if not s:
        return ("sym", "")
    fp = sys.modules.get("feparse")
    fm = sys.modules.get("fefmt")
    if fp is not None and fm is not None:
        try:
            sp = fm.to_2d(fp.parse_expr(s))
            if sp:
                return sp
        except Exception:
            pass
    return ("sym", s)


def _has_plus_c_in_spec(spec):
    if not isinstance(spec, tuple):
        return False
    if len(spec) >= 2 and isinstance(spec[1], str) and ("+ C" in spec[1] or "+C" in spec[1]):
        return True
    for part in spec[1:]:
        if isinstance(part, tuple) and _has_plus_c_in_spec(part):
            return True
        if isinstance(part, list) and any(_has_plus_c_in_spec(el) for el in part):
            return True
    return False


def _strip_outer_call(text, names):
    s = text.strip()
    low = s.lower()
    for nm in names:
        pref = nm + "("
        if low.startswith(pref) and s.endswith(")"):
            return s[len(pref):-1].strip()
    return None


def _is_graph_command(text):
    s = text.strip().lower()
    return s.endswith(")") and any(s.startswith(p) for p in ("graph(", "plot(", "plotpolar(", "plotparam(", "plotfield("))


def _likely_has_steps(expr_str):
    low = expr_str.strip().lower()
    if "=" in low or "<" in low or ">" in low:
        return True
    return any(p in low for p in (
        "integrate(", "int(", "diff(", "d/dx", "limit(", "lim(", "sum(", "taylor(",
        "series(", "factor(", "solve(", "csolve(", "partfrac(", "quo(", "rem(",
        "desolve(", "converges(", "ioc(", "dot(", "cross(", "proj(", "grad(",
    ))


def set_theme(app, name):
    import feui
    if name in feui.THEMES:
        app.theme_name = name
        app.theme = dict(feui.THEMES[name])
        save_session(app)


def load_session(app):
    if _ts is None:
        return
    import feui
    try:
        if hasattr(_ts, "recall_value"):
            tidx = _ts.recall_value("FE_THM")
            if tidx is not None and int(tidx) >= 1:
                i = int(tidx) - 1
                if 0 <= i < len(feui.THEME_NAMES):
                    app.theme_name = feui.THEME_NAMES[i]
                    app.theme = dict(feui.THEMES[app.theme_name])
            ang = _ts.recall_value("FE_ANG")
            if ang is not None and int(ang) in (1, 2):
                app.angle_mode = "deg" if int(ang) == 2 else "rad"
            smp = _ts.recall_value("FE_SMP")
            if smp is not None and int(smp) in (1, 2):
                app.simplify_on = (int(smp) == 1)
        if hasattr(_ts, "recall_list"):
            l1, l2 = _ts.recall_list("L1"), _ts.recall_list("L2")
            if l1:
                app.stats_x = [float(v) for v in l1]
            if l2:
                app.stats_y = [float(v) for v in l2]
    except Exception:
        pass


def save_session(app):
    if _ts is None:
        return
    try:
        if hasattr(_ts, "store_value"):
            try:
                import feui
                tidx = feui.THEME_NAMES.index(app.theme_name) + 1
            except Exception:
                tidx = 1
            _ts.store_value("FE_THM", tidx)
            _ts.store_value("FE_ANG", 2 if app.angle_mode == "deg" else 1)
            _ts.store_value("FE_SMP", 1 if app.simplify_on else 2)
        if hasattr(_ts, "store_list"):
            if app.stats_x:
                _ts.store_list("L1", app.stats_x)
            if app.stats_y:
                _ts.store_list("L2", app.stats_y)
    except Exception:
        pass


def preprocess_eval(app, s):
    app.status_msg = ""
    app.action_row_active = False
    app.action_sel = 0
    an_arg = _strip_outer_call(s, ("analyze",))
    if an_arg is not None:
        if app.editor is not None:
            app.editor.reset()
        else:
            app._saved_ed = ""
        app._open_appc_screen("AnalyzeScreen", app, an_arg or app._current_expr_for_tool())
        return True
    if _is_graph_command(s):
        if app.editor is not None:
            app.editor.reset()
        else:
            app._saved_ed = ""
        app._open_graph(s)
        return True
    app.input_history.append(s)
    if len(app.input_history) > MAX_HISTORY:
        app.input_history.pop(0)
    return False


def record_eval_result(app, s, res, in_spec):
    if in_spec is None:
        in_spec = ("sym", s)
    if res and res.get("ok"):
        exact, approx = res.get("exact") or "", res.get("approx")
        if approx is not None and str(approx).strip() == str(exact).strip():
            approx = None
        spec2d = res.get("spec2d") or ("sym", exact)
        is_anti = bool(res.get("is_antideriv", False))
        if is_anti and not _has_plus_c_in_spec(spec2d) and "+ C" not in exact:
            spec2d = ("row", [spec2d, ("op", "+"), ("sym", "C")])
        forms = list(res.get("forms") or [])
        if not forms:
            forms = [("exact", exact, spec2d)]
        elif forms[0][1] != exact:
            forms.insert(0, ("exact", exact, spec2d))
        if approx and not any(f[0] == "decimal" for f in forms):
            forms.append(("decimal", str(approx), ("num", str(approx))))
        if exact:
            app.env["Ans"] = exact
        entry = {
            "ok": True, "in_str": s, "in_spec": in_spec, "exact": exact,
            "approx": approx, "spec2d": spec2d, "forms": forms, "form_idx": 0,
            "is_antideriv": is_anti, "steps_data": None, "error": None,
            "steps_hint": _likely_has_steps(s),
        }
    else:
        err = (res.get("error") if res else None) or "Error"
        entry = {
            "ok": False, "in_str": s, "in_spec": in_spec, "exact": err,
            "approx": None, "spec2d": ("sym", err), "forms": [], "form_idx": 0,
            "is_antideriv": False, "steps_data": None, "steps_hint": False, "error": err,
        }
    app.history.append(entry)
    app._prune_history(keep_full=3, max_len=MAX_HISTORY)
    if app.editor is not None:
        app.editor.reset()
    else:
        app._saved_ed = ""
    app.answer_focused = True
    app.action_row_active = False
    app.action_sel = 0
    gc.collect()


def add_app_result(app, payload):
    exact, approx = payload.get("exact") or "", payload.get("approx")
    spec2d = payload.get("spec2d") or _safe_spec2d(exact)
    forms = list(payload.get("forms") or [])
    if not forms:
        forms = [("exact", exact, spec2d)]
    elif forms[0][1] != exact:
        forms.insert(0, ("exact", exact, spec2d))
    if approx and not any(f[0] == "decimal" for f in forms):
        forms.append(("decimal", str(approx), ("num", str(approx))))
    if exact:
        app.env["Ans"] = exact
    app.history.append({
        "ok": True, "in_str": payload.get("in_str", ""), "in_spec": payload.get("in_spec"),
        "exact": exact, "approx": approx, "spec2d": spec2d, "forms": forms, "form_idx": 0,
        "is_antideriv": False, "steps_data": payload.get("steps_data"), "steps_hint": True, "error": None,
    })
    app._prune_history(keep_full=3, max_len=MAX_HISTORY)
    if app.editor is not None:
        app.editor.reset()
    else:
        app._saved_ed = ""
    app.answer_focused = True
    app.action_row_active = False


def handle_screen_key(app, key):
    try:
        res = app.screen.step_key(key)
    except MemoryError:
        app._close_screen()
        app._prune_history(keep_full=1, max_len=4)
        app._evict_heavy()
        app.status_msg = "Out of memory"
        return True
    except Exception as e:
        app._close_screen()
        app.status_msg = str(e)[:28]
        return True
    if res == "back":
        app._close_screen()
    elif isinstance(res, str) and res.startswith("analyze:"):
        app._open_appc_screen("AnalyzeScreen", app, res[8:])
    elif isinstance(res, tuple):
        act, payload = res
        if act == "back":
            app._close_screen()
        elif act == "quit":
            app.quit_flag = True
            return False
        elif act == "paste":
            app._close_screen()
            if payload:
                app._ensure_editor().set_from_str(payload)
                app.answer_focused = False
        elif act == "insert":
            app._close_screen()
            ed = app._ensure_editor()
            if payload:
                if payload.endswith("(") and len(payload) > 1:
                    ed.wrap_with_func(payload[:-1], fallback_ans=False)
                elif hasattr(ed, "insert_text"):
                    ed.insert_text(payload)
                else:
                    ed.set_from_str(payload if ed.is_empty() else (ed.to_expr_str() + payload))
                app.answer_focused = False
        elif act == "open_form":
            ed = app._ensure_editor()
            pref = "" if ed.is_empty() else ed.to_expr_str()
            app._open_appc_screen("AppsFormScreen", app, payload, prefill_f=pref)
        elif act == "run_app":
            app._close_screen()
            app._run_application(payload[0], payload[1])
        elif act == "app_result":
            app._close_screen()
            add_app_result(app, payload)
        elif act == "graph":
            app._open_graph(payload)
        elif act == "graph_fit":
            xs, ys, fit_expr = payload
            pts = [(xs[i], ys[i]) for i in range(min(len(xs), len(ys)))]
            app._open_graph(fit_expr or "0", mode="func", points=pts)
            if not fit_expr and app.screen is not None:
                app.screen.set_points(xs, ys, fit_expr=None)
    return not app.quit_flag


def _fmt_short(v, sig=5):
    if v is None:
        return "none"
    try:
        if math.isnan(v) or math.isinf(v):
            return "undef"
    except Exception:
        return str(v)
    if abs(v) < 1e-11:
        return "0"
    a = abs(v)
    if a >= 1e6 or a < 1e-4:
        return ("{0:." + str(max(1, sig - 1)) + "e}").format(v).replace("e+0", "e").replace("e+", "e").replace("e-0", "e-")
    dec = max(0, min(5, sig - 1 - int(math.floor(math.log10(a)))))
    s = ("{0:." + str(dec) + "f}").format(v)
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def _app_spec2d(x):
    if isinstance(x, tuple) and x:
        return x
    s = str(x or "")
    if not s:
        return ("sym", "")
    hw = getattr(gc, "mem_free", None) is not None
    try:
        import feparse
        a = feparse.parse_expr(s)
        if hw:
            sys.modules.pop("feparse", None)
            sys.modules.pop("febase", None)
            gc.collect()
        import fefmt
        sp = fefmt.to_2d(a)
        if hw:
            for m in ("fefmt", "febase", "fecore"):
                sys.modules.pop(m, None)
            gc.collect()
        if sp:
            return sp
    except Exception:
        pass
    return ("sym", s)


_CAS_EV = ("fecas", "fesimp", "fefac", "fealg", "fediff", "fecalc", "felim", "fefmt", "feparse", "febase", "fecore")


def _evict_hw(names):
    if getattr(gc, "mem_free", None) is not None:
        freed = False
        for m in names:
            if m in sys.modules:
                del sys.modules[m]
                freed = True
        if freed:
            gc.collect()


def _find_intersections(f_s, g_s, env, ang, solve_exact=None):
    diff = "(" + f_s + ")-(" + g_s + ")"
    roots = []
    raw_parts = []
    ex_s = solve_exact
    if ex_s is None:
        _evict_hw(("fenum",))
        try:
            import fecas
            r = fecas.eval_cas("solve(" + diff + "=0,x)", env=env, simplify=True, angle_mode=ang, want_forms=False)
            if r.get("ok") and r.get("exact"):
                ex_s = r["exact"]
        except Exception:
            pass
        _evict_hw(_CAS_EV)
    if ex_s:
        cl = ex_s.replace("[", "").replace("]", "").replace("{", "").replace("}", "")
        for p in cl.split(","):
            p = p.split("=")[-1].strip()
            if p and not ("i" in p and "pi" not in p):
                raw_parts.append(p)
    import fenum
    for p in raw_parts:
        v = fenum.eval_float(p, None, env=env, angle_mode=ang)
        if v is not None:
            roots.append((v, p))
    if len(roots) < 2:
        try:
            cf = fenum.compile_float(diff)
            px, py = -12.0, fenum.eval_float(cf, {"x": -12.0}, env=env, angle_mode=ang)
            for i in range(1, 121):
                x = -12.0 + 0.2 * i
                y = fenum.eval_float(cf, {"x": x}, env=env, angle_mode=ang)
                if py is not None and y is not None:
                    if abs(y) < 1e-7:
                        roots.append((x, _fmt_short(x, 5)))
                    elif py * y < 0:
                        lo, hi, flo = px, x, py
                        for _ in range(22):
                            m = 0.5 * (lo + hi)
                            fm = fenum.eval_float(cf, {"x": m}, env=env, angle_mode=ang)
                            if fm is None:
                                break
                            if flo * fm <= 0:
                                hi = m
                            else:
                                lo, flo = m, fm
                        rv = 0.5 * (lo + hi)
                        if abs(rv - round(rv)) < 1e-4:
                            rv = float(round(rv))
                        roots.append((rv, _fmt_short(rv, 5)))
                px, py = x, y
        except Exception:
            pass
    roots.sort(key=lambda t: t[0])
    out = []
    for v, s in roots:
        if not out or abs(v - out[-1][0]) > 1e-3:
            out.append((v, s))
    return out


def _simpson_expr(expr, a, b, env, ang):
    import fenum
    cf = fenum.compile_float(expr)
    if cf is None:
        return None
    n, h, tot = 64, (b - a) / 64.0, 0.0
    for i in range(n + 1):
        v = fenum.eval_float(cf, {"x": a + i * h}, env=env, angle_mode=ang)
        if v is None:
            return None
        tot += (1.0 if i in (0, n) else (4.0 if (i & 1) else 2.0)) * v
    return tot * h / 3.0


def prepare_application(aid, vals, env, ang, solve_exact=None, allow_defer=False):
    f = (vals.get("f") or "").strip()
    g = (vals.get("g") or "").strip() or "0"
    a_s, b_s = (vals.get("a") or "").strip(), (vals.get("b") or "").strip()
    ax_s = (vals.get("axis") or "").strip() or "0"
    if not f:
        return {"ok": False, "error": "Enter a curve f(x) first"}
    pre_steps = []
    if aid in ("area", "washers", "shells") and not a_s and not b_s:
        if allow_defer and solve_exact is None:
            return {"ok": False, "need_solve": "solve((" + f + ")-(" + g + ")=0,x)"}
        pts = _find_intersections(f, g, env, ang, solve_exact=solve_exact)
        if len(pts) < 2:
            return {"ok": False, "error": "Curves need 2 intersections or bounds"}
        a_v, a_s = pts[0]
        b_v, b_s = pts[-1]
        pre_steps.append(("Find intersections", "Solve f(x) = g(x) for bounds.", f + "=" + g, "x=" + a_s + ", x=" + b_s, "x=" + a_s + "," + b_s))
    else:
        if not a_s or not b_s:
            return {"ok": False, "error": "Enter both bounds a and b"}
        import fenum
        a_v = fenum.eval_float(a_s, None, env=env, angle_mode=ang)
        b_v = fenum.eval_float(b_s, None, env=env, angle_mode=ang)
        if a_v is None or b_v is None:
            return {"ok": False, "error": "Invalid bounds"}
        if a_v > b_v:
            a_v, b_v, a_s, b_s = b_v, a_v, b_s, a_s

    import fenum
    mid = 0.5 * (a_v + b_v)
    fm = fenum.eval_float(f, {"x": mid}, env=env, angle_mode=ang) or 0.0
    gm = fenum.eval_float(g, {"x": mid}, env=env, angle_mode=ang) or 0.0
    top, bot = (g, f) if gm > fm else (f, g)
    cv = fenum.eval_float(ax_s, None, env=env, angle_mode=ang) or 0.0 if aid in ("washers", "shells") else 0.0
    _evict_hw(("fenum",))

    if aid == "area":
        ig = "(" + top + ")" if bot == "0" else "(" + top + ")-(" + bot + ")"
        cmd = "integrate(" + ig + ",x," + a_s + "," + b_s + ")"
        title, note = "Area between curves", "Area = \u222b (top - bottom) dx"
    elif aid == "washers":
        R, r = (("(" + g + ")-(" + ax_s + ")", "(" + f + ")-(" + ax_s + ")") if abs(gm - cv) > abs(fm - cv) else ("(" + f + ")-(" + ax_s + ")", "(" + g + ")-(" + ax_s + ")"))
        if ax_s == "0":
            R, r = "(" + (g if abs(gm) > abs(fm) else f) + ")", "(" + (f if abs(gm) > abs(fm) else g) + ")"
        ig = "pi*(" + R + "^2-" + r + "^2)" if (g != "0" or ax_s != "0") else "pi*" + R + "^2"
        cmd = "integrate(" + ig + ",x," + a_s + "," + b_s + ")"
        title, note = "Volume (Washers)", "V = \u03c0 \u222b (R\u00b2 - r\u00b2) dx"
    elif aid == "shells":
        rad = "x" if (ax_s == "0" and mid >= 0) else ("(-x)" if ax_s == "0" else ("(x-(" + ax_s + "))" if mid >= cv else "((" + ax_s + ")-x)"))
        ig = "2*pi*" + rad + "*((" + top + ")-(" + bot + "))"
        cmd = "integrate(" + ig + ",x," + a_s + "," + b_s + ")"
        title, note = "Volume (Shells)", "V = 2\u03c0 \u222b r(x) h(x) dx"
    elif aid == "arclength":
        import fecas
        df = fecas.eval_cas("diff(" + f + ",x)", env=env, simplify=True, angle_mode=ang, want_forms=False).get("exact") or "diff(" + f + ",x)"
        _evict_hw(_CAS_EV)
        pre_steps.append(("Derivative", "Compute dy/dx.", "diff(" + f + ",x)", df, df))
        ig = "sqrt(1+(" + df + ")^2)"
        cmd = "integrate(" + ig + ",x," + a_s + "," + b_s + ")"
        title, note = "Arc length", "L = \u222b \u221a(1 + (dy/dx)\u00b2) dx"
    elif aid == "surface":
        import fecas
        df = fecas.eval_cas("diff(" + f + ",x)", env=env, simplify=True, angle_mode=ang, want_forms=False).get("exact") or "diff(" + f + ",x)"
        _evict_hw(_CAS_EV)
        rad = "(" + f + ")" if ax_s == "0" else "abs((" + f + ")-(" + ax_s + "))"
        ig = "2*pi*" + rad + "*sqrt(1+(" + df + ")^2)"
        cmd = "integrate(" + ig + ",x," + a_s + "," + b_s + ")"
        title, note = "Surface area", "S = 2\u03c0 \u222b r \u221a(1 + (dy/dx)\u00b2) dx"
    else:
        ig = f
        cmd = "(1/((" + b_s + ")-(" + a_s + ")))*integrate(" + f + ",x," + a_s + "," + b_s + ")"
        title, note = "Average value", "f_avg = 1/(b-a) \u222b f(x) dx"

    return {"ok": True, "aid": aid, "title": title, "note": note, "cmd": cmd, "ig": ig, "a_v": a_v, "b_v": b_v, "pre_steps": pre_steps}


def finish_application(prep, res, sr, env, ang):
    aid, title, note, cmd, ig, a_v, b_v = prep["aid"], prep["title"], prep["note"], prep["cmd"], prep["ig"], prep["a_v"], prep["b_v"]
    steps = []
    for rl, tx, bef, aft, es in prep.get("pre_steps") or ():
        steps.append({"rule": rl, "text": tx, "before_2d": _app_spec2d(bef) if bef is not None else None, "after_2d": _app_spec2d(aft), "expr_str": es, "substeps": []})
    setup_2d = (res.get("in_spec") if res else None) or _app_spec2d(cmd)
    steps.append({"rule": "Set up integral", "text": note, "before_2d": None, "after_2d": setup_2d, "expr_str": cmd, "substeps": []})
    exact = res.get("exact") if (res and res.get("ok")) else None
    approx = res.get("approx") if (res and res.get("ok")) else None
    ans_2d = res.get("spec2d") if (res and res.get("ok")) else None
    if not exact or "integrate(" in str(exact):
        nv = _simpson_expr(ig, a_v, b_v, env, ang)
        _evict_hw(("fenum",))
        if nv is not None:
            if aid == "average" and b_v != a_v:
                nv /= (b_v - a_v)
            approx = _fmt_short(nv, 6)
            exact, ans_2d = approx, ("num", approx)
    if sr and sr.get("has_steps"):
        steps.extend(sr.get("steps") or [])
    if not exact:
        return {"ok": False, "error": (res.get("error") if res else None) or "Evaluation failed"}
    ans_2d = ans_2d or _app_spec2d(exact)
    return {
        "ok": True, "title": title, "in_str": cmd, "in_spec": setup_2d, "exact": exact,
        "approx": approx, "spec2d": ans_2d, "forms": res.get("forms") if (res and res.get("ok")) else [],
        "steps_data": {"has_steps": True, "title": title, "problem_2d": setup_2d, "answer_2d": ans_2d, "answer_str": exact, "steps": steps, "methods": [title], "method_idx": 0},
    }


def evaluate_application(aid, vals, env, ang, run_steps=True):
    prep = prepare_application(aid, vals, env, ang)
    if not prep.get("ok"):
        return prep
    import fecas
    res = fecas.eval_cas(prep["cmd"], env=env, simplify=True, angle_mode=ang)
    _evict_hw(_CAS_EV)
    sr = None
    if run_steps:
        try:
            import festep
            sr = festep.explain_steps(prep["cmd"], env=env, method_idx=0, angle_mode=ang, known_ans=res.get("exact") if res.get("ok") else None)
        except Exception:
            sr = None
    return finish_application(prep, res, sr, env, ang)
