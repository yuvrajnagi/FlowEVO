import gc
import math
import sys

try:
    import ti_system as _ts
except ImportError:
    _ts = None

SCREEN_W = 320
SCREEN_H = 240
HEADER_H = 16
SOFTKEY_Y = 222
MAX_HISTORY = 16

_CAS_MODS = ("fecas", "fealg", "fecalc")
_CORE_MODS = ("feparse", "fecore")
_STEP_MODS = ("festep", "festalg", "festcal")
_GRPH_MODS = ("fegrph", "fegrx")
_APPS_MODS = ("feapps", "feappc", "feappp")
_PACK_MODS = ("fepksr", "fepkvc", "fepkde", "fepkst")
_UI_SWAP_MODS = ("fe2d", "feedit", "feui")
_ALL_HEAVY = _CAS_MODS + _CORE_MODS + _STEP_MODS + _GRPH_MODS + _APPS_MODS + _PACK_MODS
_LOW_MEM_THRESH = 58000


def _ui():
    import feui
    return feui


def _edmod():
    import feedit
    return feedit


def _mem_free():
    fn = getattr(gc, "mem_free", None)
    if fn is None:
        return -1
    try:
        return int(fn())
    except Exception:
        return -1


def _evict(names, keep=()):
    freed = False
    for m in names:
        if m in keep:
            continue
        if sys.modules.get(m) is not None:
            del sys.modules[m]
            freed = True
    if freed:
        gc.collect()
    return freed


def _safe_spec2d(x):
    if isinstance(x, tuple) and x:
        return x
    s = str(x or "")
    if not s:
        return ("sym", "")
    fp = sys.modules.get("feparse")
    if fp is not None:
        try:
            sp = fp.to_2d(fp.parse_expr(s))
            if sp:
                return sp
        except Exception:
            pass
    return ("sym", s)


def _normalize_key_token(key):
    if key is None:
        return ""
    ui = _ui()
    if hasattr(ui, "normalize_key"):
        try:
            k = ui.normalize_key(key)
            if k:
                return k
        except Exception:
            pass
    s = str(key)
    aliases = {
        "esc": "clear",
        "escape": "clear",
        "backspace": "del",
        "bksp": "del",
        "return": "enter",
        "(": "lparen",
        ")": "rparen",
        ",": "comma",
        "\n": "enter",
        "\r": "enter",
    }
    return aliases.get(s.lower(), s)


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
    for p in ("graph(", "plot(", "plotpolar(", "plotparam(", "plotfield("):
        if s.startswith(p) and s.endswith(")"):
            return True
    return False


def _context_actions_for(entry):
    """Build FlowCE 'What next?' action pills tailored to the latest answer."""
    exact = (entry.get("exact") or "").strip()
    in_str = (entry.get("in_str") or "").strip().lower()
    ans_has_x = "x" in exact
    in_has_x = "x" in in_str
    actions = []
    if ans_has_x and "=" not in exact and "does not exist" not in exact.lower() and "diverges" not in exact.lower():
        if not in_str.startswith("factor("):
            actions.append(("Factor", "factor"))
        actions.append(("Solve = 0", "solve0"))
        actions.append(("Graph", "graph"))
        actions.append(("Derivative", "diff"))
        actions.append(("Integrate", "integrate"))
        actions.append(("Steps", "steps"))
        actions.append(("Analyze", "analyze"))
    else:
        actions.append(("Steps", "steps"))
        if in_has_x:
            actions.append(("Graph", "graph"))
            actions.append(("Analyze", "analyze"))
        actions.append(("Factor", "factor"))
        actions.append(("Derivative", "diff"))
        actions.append(("Integrate", "integrate"))
    return actions


def _has_plus_c_in_spec(spec):
    if not isinstance(spec, tuple):
        return False
    if len(spec) >= 2 and isinstance(spec[1], str) and ("+ C" in spec[1] or "+C" in spec[1]):
        return True
    for part in spec[1:]:
        if isinstance(part, tuple) and _has_plus_c_in_spec(part):
            return True
        if isinstance(part, list):
            for el in part:
                if _has_plus_c_in_spec(el):
                    return True
    return False


class FlowEvoApp:
    """Complete FlowEvo application controller (Strict FlowCE 320x240 UX, low-RAM overlay architecture)."""

    def __init__(self):
        ui = _ui()
        self.theme_name = ui.THEME_NAMES[0]
        self.theme = dict(ui.THEMES[self.theme_name])
        self.angle_mode = "rad"
        self.simplify_on = True
        self.env = {}  # stores plain strings/numbers so fecore AST nodes never pin RAM
        self.history = []  # list of entry dicts
        self.input_history = []  # raw input strings for ENTRY cycling
        self.stats_x = []
        self.stats_y = []

        self.editor = _edmod().MathEditor()
        self._saved_ed = ""
        self.quit_flag = False
        self.status_msg = ""
        self.second_mod = False
        self.alpha_mod = False

        # Home answer focus & 'What next?' action row
        self.answer_focused = False
        self.action_row_active = False
        self.action_sel = 0
        self.hist_scroll = 0

        # Active full screen or popover overlay
        self.screen = None   # full screen object (GraphScreen, StepsScreen, etc.)
        self.popover = None  # PopoverMenu overlay drawn over Home

        self.load_session()

    # ---- Overlay Memory Management ----
    def _ensure_editor(self):
        if self.editor is None:
            self.editor = _edmod().MathEditor()
            if self._saved_ed:
                self.editor.set_from_str(self._saved_ed)
                self._saved_ed = ""
        return self.editor

    def _stash_editor_if_low_mem(self):
        if _mem_free() >= 0:
            if self.editor is not None:
                self._saved_ed = "" if self.editor.is_empty() else self.editor.to_expr_str()
                self.editor = None
            _evict(("feedit",))

    def _prune_history(self, keep_full=3, max_len=None):
        if max_len is not None and len(self.history) > max_len:
            self.history = self.history[-max_len:]
        n = len(self.history)
        cut = max(0, n - keep_full)
        for i in range(n):
            ent = self.history[i]
            if i < n - 1 and ent.get("steps_data") is not None:
                ent["steps_data"] = None
            if i < cut:
                forms = ent.get("forms")
                if forms and len(forms) > 1:
                    ent["forms"] = forms[:1]
                    ent["form_idx"] = 0
                if keep_full <= 2:
                    ent["in_spec"] = None

    def _normalize_env(self):
        if not self.env:
            return
        fp = sys.modules.get("feparse")
        for k in list(self.env.keys()):
            v = self.env[k]
            if v is None or isinstance(v, (str, int, float)):
                continue
            try:
                self.env[k] = fp.to_str(v) if fp is not None else str(v)
            except Exception:
                self.env[k] = str(v)

    def _close_screen(self):
        self.screen = None
        _evict(_GRPH_MODS + ("feappc", "feappp") + _STEP_MODS + _PACK_MODS)
        if _mem_free() >= 0:
            _evict(_CAS_MODS + _CORE_MODS + ("feapps",))

    def _open_popover(self, menu_id):
        _evict(_GRPH_MODS + _STEP_MODS + _CAS_MODS + ("feappc", "feappp") + _PACK_MODS)
        import feapps
        self.popover = feapps.PopoverMenu(self, menu_id)

    def _open_graph(self, expr_str, mode=None, points=None):
        self.screen = None
        self.popover = None
        self._prune_history(keep_full=2)
        self._stash_editor_if_low_mem()
        _evict(_STEP_MODS + _CAS_MODS + _APPS_MODS + _PACK_MODS + ("fe2d",))
        import fegrph
        if mode is None and points is None:
            self.screen = fegrph.GraphScreen(self, expr_str)
        else:
            self.screen = fegrph.GraphScreen(self, expr_str, mode=mode, points=points)

    def _open_appc_screen(self, cls_name, *args, **kwargs):
        self.screen = None
        self.popover = None
        if cls_name != "AppsFormScreen":
            self._stash_editor_if_low_mem()
        _evict(_GRPH_MODS + ("feapps", "feappp") + _PACK_MODS)
        import feappc
        self.screen = getattr(feappc, cls_name)(*args, **kwargs)

    def _open_appp_screen(self, cls_name):
        self.screen = None
        self.popover = None
        self._stash_editor_if_low_mem()
        _evict(_GRPH_MODS + _STEP_MODS + _CAS_MODS + ("feapps", "feappc", "fe2d"))
        import feappp
        self.screen = getattr(feappp, cls_name)(self)

    def _open_apps_screen(self, cls_name, *args, **kwargs):
        self.screen = None
        self.popover = None
        self._stash_editor_if_low_mem()
        _evict(_GRPH_MODS + _STEP_MODS + _CAS_MODS + ("feappc", "feappp") + _PACK_MODS)
        import feapps
        self.screen = getattr(feapps, cls_name)(*args, **kwargs)

    def _prepare_math_mem(self, keep=(), swap_ui=False):
        self._prune_history(keep_full=2 if swap_ui else 3)
        _evict(_ALL_HEAVY, keep=keep)
        mf = _mem_free()
        if swap_ui or (0 <= mf < _LOW_MEM_THRESH):
            _evict(("fe2d",))
            mf = _mem_free()
            if swap_ui or (0 <= mf < _LOW_MEM_THRESH):
                saved_ed = self.editor.to_expr_str() if (self.editor is not None and not self.editor.is_empty()) else ""
                self.editor = None
                _evict(("feedit",))
                mf = _mem_free()
                if swap_ui or (0 <= mf < _LOW_MEM_THRESH):
                    _evict(("feui",))
                return True, saved_ed
        return False, ""

    def _finish_math_mem(self, swapped_ui, restore_ed_str=""):
        self._normalize_env()
        if swapped_ui or _mem_free() >= 0:
            _evict(_CAS_MODS + _CORE_MODS + _STEP_MODS + _PACK_MODS)
        if swapped_ui:
            ed = self._ensure_editor()
            if restore_ed_str:
                ed.set_from_str(restore_ed_str)

    def _compute_steps(self, expr_str, method_idx=0):
        """Run festep.explain_steps with overlay eviction & automatic MemoryError retry."""
        swapped = False
        saved_ed = ""
        for attempt in range(2):
            sw, se = self._prepare_math_mem(keep=(), swap_ui=(attempt == 1))
            if sw:
                swapped = True
                if not saved_ed:
                    saved_ed = se
            try:
                import festep
                data = festep.explain_steps(
                    expr_str, env=self.env, method_idx=method_idx, angle_mode=self.angle_mode
                )
                self._finish_math_mem(swapped, restore_ed_str=saved_ed)
                # Always release step solver right after computing steps_data!
                _evict(_STEP_MODS + _CAS_MODS + _CORE_MODS + _PACK_MODS)
                return data
            except MemoryError:
                _evict(_ALL_HEAVY + _UI_SWAP_MODS)
                self._prune_history(keep_full=1, max_len=4)
                gc.collect()
                if attempt == 1:
                    self._finish_math_mem(True, restore_ed_str=saved_ed)
                    return {"has_steps": False, "error": "Out of memory", "steps": [], "methods": []}
            except Exception as e:
                self._finish_math_mem(swapped, restore_ed_str=saved_ed)
                return {"has_steps": False, "error": str(e), "steps": [], "methods": []}
        return {"has_steps": False, "error": "Out of memory", "steps": [], "methods": []}

    # ---- Theme & Session Persistence ----
    def set_theme(self, name):
        ui = _ui()
        if name in ui.THEMES:
            self.theme_name = name
            self.theme = dict(ui.THEMES[name])
            self.save_session()

    def load_session(self):
        if _ts is None:
            return
        ui = _ui()
        try:
            if hasattr(_ts, "recall_value"):
                tidx = _ts.recall_value("FE_THM")
                if tidx is not None and int(tidx) >= 1:
                    i = int(tidx) - 1
                    if 0 <= i < len(ui.THEME_NAMES):
                        self.theme_name = ui.THEME_NAMES[i]
                        self.theme = dict(ui.THEMES[self.theme_name])
                ang = _ts.recall_value("FE_ANG")
                if ang is not None and int(ang) in (1, 2):
                    self.angle_mode = "deg" if int(ang) == 2 else "rad"
                smp = _ts.recall_value("FE_SMP")
                if smp is not None and int(smp) in (1, 2):
                    self.simplify_on = (int(smp) == 1)
            if hasattr(_ts, "recall_list"):
                l1 = _ts.recall_list("L1")
                l2 = _ts.recall_list("L2")
                if l1:
                    self.stats_x = [float(v) for v in l1]
                if l2:
                    self.stats_y = [float(v) for v in l2]
        except Exception:
            pass

    def save_session(self):
        if _ts is None:
            return
        try:
            if hasattr(_ts, "store_value"):
                try:
                    tidx = _ui().THEME_NAMES.index(self.theme_name) + 1
                except Exception:
                    tidx = 1
                _ts.store_value("FE_THM", tidx)
                _ts.store_value("FE_ANG", 2 if self.angle_mode == "deg" else 1)
                _ts.store_value("FE_SMP", 1 if self.simplify_on else 2)
            if hasattr(_ts, "store_list"):
                if self.stats_x:
                    _ts.store_list("L1", self.stats_x)
                if self.stats_y:
                    _ts.store_list("L2", self.stats_y)
        except Exception:
            pass

    def last_ans_str(self):
        if self.history:
            e = self.history[-1]
            if e.get("ok") and e.get("exact"):
                return e["exact"]
        return None

    def _current_expr_for_tool(self):
        ed = self._ensure_editor()
        if not ed.is_empty():
            return ed.to_expr_str()
        if self.history:
            e = self.history[-1]
            if e.get("ok") and e.get("exact") and "x" in e["exact"]:
                return e["exact"]
            if e.get("in_str"):
                return e["in_str"]
        return "x^3 - 3*x"

    # ---- Evaluation Engine ----
    def evaluate_input(self, expr_str, pre_spec=None):
        s = (expr_str or "").strip()
        if not s:
            return
        self.status_msg = ""
        self.action_row_active = False
        self.action_sel = 0

        # Direct screen-launching commands
        an_arg = _strip_outer_call(s, ("analyze",))
        if an_arg is not None:
            self._ensure_editor().reset()
            self._open_appc_screen("AnalyzeScreen", self, an_arg or self._current_expr_for_tool())
            return

        if _is_graph_command(s):
            self._ensure_editor().reset()
            self._open_graph(s)
            return

        self.input_history.append(s)
        if len(self.input_history) > MAX_HISTORY:
            self.input_history.pop(0)

        res = None
        in_spec = pre_spec
        swapped = False
        for attempt in range(2):
            sw, _ = self._prepare_math_mem(keep=_CAS_MODS + _CORE_MODS if attempt == 0 else (), swap_ui=(attempt == 1))
            if sw:
                swapped = True
            try:
                import fecas
                res = fecas.eval_cas(
                    s,
                    env=self.env,
                    simplify=self.simplify_on,
                    angle_mode=self.angle_mode,
                )
                if in_spec is None:
                    in_spec = _safe_spec2d(s)
                if res.get("ok") and res.get("spec2d") is None:
                    res["spec2d"] = _safe_spec2d(res.get("exact") or "")
                # Drop live AST reference immediately so fecore can be reclaimed cleanly
                res["expr"] = None
                break
            except MemoryError:
                _evict(_ALL_HEAVY + _UI_SWAP_MODS)
                self._prune_history(keep_full=1, max_len=4)
                gc.collect()
                if attempt == 1:
                    swapped = True
                    res = {"ok": False, "error": "Out of memory — cleared old history"}
            except KeyboardInterrupt:
                res = {"ok": False, "error": "Calculation stopped"}
                break
            except Exception as e:
                res = {"ok": False, "error": str(e) or "Evaluation error"}
                break

        if in_spec is None:
            in_spec = ("sym", s)
        self._finish_math_mem(swapped)

        if res.get("ok"):
            exact = res.get("exact") or ""
            approx = res.get("approx")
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

            # Store plain string Ans (zero fecore AST retention!)
            if exact:
                self.env["Ans"] = exact

            entry = {
                "ok": True,
                "in_str": s,
                "in_spec": in_spec,
                "exact": exact,
                "approx": approx,
                "spec2d": spec2d,
                "forms": forms,
                "form_idx": 0,
                "is_antideriv": is_anti,
                "steps_data": None,
                "error": None,
            }
            entry["steps_hint"] = self._likely_has_steps(s)
        else:
            err = res.get("error") or "Error"
            entry = {
                "ok": False,
                "in_str": s,
                "in_spec": in_spec,
                "exact": err,
                "approx": None,
                "spec2d": ("sym", err),
                "forms": [],
                "form_idx": 0,
                "is_antideriv": False,
                "steps_data": None,
                "steps_hint": False,
                "error": err,
            }

        self.history.append(entry)
        self._prune_history(keep_full=3, max_len=MAX_HISTORY)
        self._ensure_editor().reset()
        self.answer_focused = True
        self.action_row_active = False
        self.action_sel = 0
        gc.collect()

    def _likely_has_steps(self, expr_str):
        low = expr_str.strip().lower()
        for pref in (
            "integrate(", "int(", "diff(", "d/dx", "limit(", "lim(", "sum(",
            "taylor(", "series(", "factor(", "solve(", "csolve(", "partfrac(",
            "quo(", "rem(", "desolve(", "converges(", "ioc(", "dot(", "cross(",
            "proj(", "grad(",
        ):
            if pref in low:
                return True
        if "=" in low or "<" in low or ">" in low:
            return True
        return False

    def _execute_what_next(self, act_code):
        if not self.history:
            return
        ent = self.history[-1]
        target = ent.get("exact") or ent.get("in_str") or ""
        if act_code == "steps":
            self._open_steps_for_latest()
            return
        if act_code == "graph":
            self._open_graph(target)
            return
        if act_code == "analyze":
            self._open_appc_screen("AnalyzeScreen", self, target)
            return
        if act_code == "factor":
            self.evaluate_input("factor(" + target + ")")
        elif act_code == "solve0":
            self.evaluate_input("solve(" + target + "=0, x)")
        elif act_code == "diff":
            self.evaluate_input("diff(" + target + ", x)")
        elif act_code == "integrate":
            self.evaluate_input("integrate(" + target + ", x)")

    def _open_steps_for_latest(self):
        if not self.history:
            self.status_msg = "No calculation for steps"
            return
        ent = self.history[-1]
        if ent.get("steps_data") is not None:
            self._open_appc_screen("StepsScreen", self, ent["in_str"], custom_result=ent["steps_data"])
        else:
            self._open_appc_screen("StepsScreen", self, ent["in_str"])

    # ---- Popover Action Dispatcher ----
    def _apply_popover_action(self, action):
        kind, val = action
        self.popover = None
        ed = self._ensure_editor()
        has_ans = bool(self.last_ans_str())
        if kind == "wrap":
            ed.wrap_with_func(val, fallback_ans=has_ans)
            self.answer_focused = False
        elif kind == "wrap_x":
            if not ed.is_empty():
                ed.wrap_with_func(val, fallback_ans=False)
            elif has_ans:
                ed.set_from_str(val + "(Ans, x)")
            else:
                ed.wrap_with_func(val, fallback_ans=False)
            self.answer_focused = False
        elif kind == "wrap_or_fn":
            ed.wrap_with_func(val, fallback_ans=False)
            self.answer_focused = False
        elif kind == "tpl":
            ed.insert_template(val, wrap_existing=True)
            self.answer_focused = False
        elif kind == "sym":
            if hasattr(ed, "insert_text"):
                ed.insert_text(val)
            else:
                for ch in val:
                    ed.handle_key(_normalize_key_token(ch), last_ans_str=self.last_ans_str(), history_inputs=self.input_history)
            self.answer_focused = False
        elif kind == "insert":
            if ed.is_empty():
                ed.set_from_str(val)
            else:
                ed.set_from_str(ed.to_expr_str() + val)
            self.answer_focused = False
        elif kind == "analyze_or_wrap":
            if not ed.is_empty():
                expr = ed.to_expr_str()
                ed.reset()
                self._open_appc_screen("AnalyzeScreen", self, expr)
            elif self.last_ans_str():
                self._open_appc_screen("AnalyzeScreen", self, self._current_expr_for_tool())
            else:
                ed.wrap_with_func("analyze", fallback_ans=False)
                self.answer_focused = False
        elif kind == "screen":
            if val == "graph":
                self._open_graph(self._current_expr_for_tool())
            elif val == "themes":
                self._open_apps_screen("ThemesScreen", self)
            elif val == "stats":
                self._open_appp_screen("StatsScreen")
            elif val == "prob":
                self._open_appp_screen("ProbScreen")
            elif val == "analyze":
                self._open_appc_screen("AnalyzeScreen", self, self._current_expr_for_tool())
            elif val == "catalog":
                self._open_apps_screen("CatalogScreen", self)
            elif val == "packs":
                self._open_apps_screen("ModeScreen", self, start_sub="packs_direct")
            elif val == "apps_chooser":
                self._open_appc_screen("AppsChooserScreen", self)
        elif kind == "cmd":
            if val == "clear_history":
                self.history = []
                self.input_history = []
                self.env = {}
                self.answer_focused = False
                self.action_row_active = False
                self.status_msg = "History cleared"
                _evict(_ALL_HEAVY)
            elif val == "quit":
                self.quit_flag = True

    # ---- Master Key Dispatcher (non-blocking for deterministic testing!) ----
    def step_key(self, raw_key):
        key = _normalize_key_token(raw_key)
        if not key:
            return not self.quit_flag

        # Track 2nd / alpha modifiers on Home
        if self.screen is None and self.popover is None:
            if key == "2nd":
                self.second_mod = not self.second_mod
                self.alpha_mod = False
                return True
            if key == "alpha":
                self.alpha_mod = not self.alpha_mod
                self.second_mod = False
                return True
            if self.second_mod:
                self.second_mod = False
                if key in ("mode", "quit"):
                    self.quit_flag = True
                    return False
                if key == "neg":
                    key = "ans"
                elif key == "enter":
                    key = "entry"
                elif key == "sq":
                    key = "sqrt"
                elif key == "f4":
                    self._open_popover("f4")
                    return True

        # 1. Active Full Screen
        if self.screen is not None:
            try:
                res = self.screen.step_key(key)
            except MemoryError:
                self._close_screen()
                self._prune_history(keep_full=1, max_len=4)
                _evict(_ALL_HEAVY)
                self.status_msg = "Out of memory"
                return True
            except Exception as e:
                self._close_screen()
                self.status_msg = str(e)[:28]
                return True

            if res == "back":
                self._close_screen()
                return True
            if isinstance(res, str) and res.startswith("analyze:"):
                self._open_appc_screen("AnalyzeScreen", self, res[8:])
                return True
            if isinstance(res, tuple):
                act, payload = res
                if act == "back":
                    self._close_screen()
                elif act == "quit":
                    self.quit_flag = True
                    return False
                elif act == "paste":
                    self._close_screen()
                    if payload:
                        self._ensure_editor().set_from_str(payload)
                        self.answer_focused = False
                elif act == "insert":
                    self._close_screen()
                    ed = self._ensure_editor()
                    if payload:
                        if payload.endswith("(") and len(payload) > 1:
                            ed.wrap_with_func(payload[:-1], fallback_ans=False)
                        elif hasattr(ed, "insert_text"):
                            ed.insert_text(payload)
                        elif ed.is_empty():
                            ed.set_from_str(payload)
                        else:
                            ed.set_from_str(ed.to_expr_str() + payload)
                        self.answer_focused = False
                elif act == "open_form":
                    ed = self._ensure_editor()
                    pref = ed.to_expr_str() if not ed.is_empty() else ""
                    self._open_appc_screen("AppsFormScreen", self, payload, prefill_f=pref)
                elif act == "app_result":
                    self._close_screen()
                    self._add_app_result(payload)
                elif act == "graph":
                    self._open_graph(payload)
                elif act == "graph_fit":
                    xs, ys, fit_expr = payload
                    pts = [(xs[i], ys[i]) for i in range(min(len(xs), len(ys)))]
                    self._open_graph(fit_expr or "0", mode="func", points=pts)
                    if not fit_expr and self.screen is not None:
                        self.screen.set_points(xs, ys, fit_expr=None)
            return not self.quit_flag

        # 2. Active Popover Menu over Home
        if self.popover is not None:
            res = self.popover.step_key(key)
            if res is not None:
                act, payload = res
                if act == "close":
                    self.popover = None
                    if _mem_free() >= 0:
                        _evict(("feapps",))
                elif act == "switch_menu":
                    self._open_popover(payload)
                elif act == "pick":
                    self._apply_popover_action(payload)
            return not self.quit_flag

        # 3. Home Screen Handling
        ed = self._ensure_editor()
        self.status_msg = ""
        if key == "quit":
            self.quit_flag = True
            return False
        if key == "mode":
            self._open_apps_screen("ModeScreen", self)
            return True
        if key == "math":
            self._open_popover("math")
            return True
        if key in ("f1", "f2", "f3", "f5"):
            self._open_popover(key)
            return True
        if key == "f4":
            # FlowCE F4: on focused answer with alternate forms -> cycle forms! Otherwise open Symbols!
            if ed.is_empty() and self.answer_focused and self.history:
                ent = self.history[-1]
                forms = ent.get("forms") or []
                if len(forms) > 1:
                    ent["form_idx"] = (ent.get("form_idx", 0) + 1) % len(forms)
                    lbl, txt, sp = forms[ent["form_idx"]]
                    self.status_msg = "Form: " + lbl
                    return True
            self._open_popover("f4")
            return True

        # Action row navigation when focused
        if self.action_row_active and self.history:
            acts = _context_actions_for(self.history[-1])
            if key == "right":
                self.action_sel = (self.action_sel + 1) % len(acts)
                return True
            if key == "left":
                if self.action_sel > 0:
                    self.action_sel -= 1
                else:
                    self.action_row_active = False
                return True
            if key == "enter":
                act_code = acts[self.action_sel][1]
                self.action_row_active = False
                self._execute_what_next(act_code)
                return True
            if key == "clear":
                self.action_row_active = False
                return True
            if key in ("up", "down"):
                self.action_row_active = False
            else:
                self.action_row_active = False

        # Right arrow on empty line after answer opens 'What next?' action row!
        if key == "right" and ed.is_empty() and self.answer_focused and self.history:
            self.action_row_active = True
            self.action_sel = 0
            return True

        # Enter key on Home
        if key == "enter":
            if ed.is_empty():
                if self.answer_focused and self.history:
                    self._open_steps_for_latest()
                return True
            expr_str = ed.to_expr_str()
            pre_spec = ed.to_2d_spec(show_caret=False)
            self.evaluate_input(expr_str, pre_spec=pre_spec)
            return True

        # Clear key on Home
        if key == "clear":
            if not ed.is_empty():
                ed.reset()
                return True
            if self.answer_focused:
                self.answer_focused = False
                self.action_row_active = False
                return True
            return True

        # Delegate editing & navigation keys to MathEditor
        ed_res = ed.handle_key(
            key,
            last_ans_str=self.last_ans_str(),
            history_inputs=self.input_history,
        )
        if ed_res == "open_history":
            self._open_apps_screen("HistoryScreen", self)
            return True
        if ed_res == "open_search":
            self._open_apps_screen("CatalogScreen", self)
            return True
        if ed_res == "clear_ans":
            self.answer_focused = False
            self.action_row_active = False
            return True
        if ed_res in ("submit", "eval"):
            if not ed.is_empty():
                self.evaluate_input(ed.to_expr_str(), pre_spec=ed.to_2d_spec(show_caret=False))
            return True
        if ed_res == "enter_empty":
            if self.answer_focused and self.history:
                self._open_steps_for_latest()
            return True
        if ed_res == "action_row":
            if self.answer_focused and self.history:
                self.action_row_active = True
                self.action_sel = 0
            return True

        # If user started typing, unfocus hero answer so input area gets prominent focus
        if not ed.is_empty():
            self.answer_focused = False
            self.action_row_active = False
        elif key == "up":
            self._open_apps_screen("HistoryScreen", self)
        elif key == "down":
            self._open_apps_screen("CatalogScreen", self)

        return not self.quit_flag

    def _add_app_result(self, payload):
        exact = payload.get("exact") or ""
        approx = payload.get("approx")
        spec2d = payload.get("spec2d") or _safe_spec2d(exact)
        forms = list(payload.get("forms") or [])
        if not forms:
            forms = [("exact", exact, spec2d)]
        elif forms[0][1] != exact:
            forms.insert(0, ("exact", exact, spec2d))
        if approx and not any(f[0] == "decimal" for f in forms):
            forms.append(("decimal", str(approx), ("num", str(approx))))
        if exact:
            self.env["Ans"] = exact
        entry = {
            "ok": True,
            "in_str": payload.get("in_str", ""),
            "in_spec": payload.get("in_spec"),
            "exact": exact,
            "approx": approx,
            "spec2d": spec2d,
            "forms": forms,
            "form_idx": 0,
            "is_antideriv": False,
            "steps_data": payload.get("steps_data"),
            "steps_hint": True,
            "error": None,
        }
        self.history.append(entry)
        self._prune_history(keep_full=3, max_len=MAX_HISTORY)
        self._ensure_editor().reset()
        self.answer_focused = True
        self.action_row_active = False

    # ---- Rendering ----
    def render(self):
        ui = _ui()
        if self.screen is not None:
            try:
                self.screen.render()
            except Exception as e:
                th = self.theme
                ui.clear(th["bg"])
                ui.draw_chrome_header("ERROR", "FlowEvo", th)
                ui.draw_text(12, 80, str(e)[:42], th["error"], "sm")
                ui.draw_softkeys(["", "", "", "", "back"], -1, th)
                ui.flush()
            return

        self._render_home()
        if self.popover is not None:
            self.popover.render_over()
        ui.flush()

    def _render_home(self):
        ui = _ui()
        ed = self._ensure_editor()
        th = self.theme
        ui.clear(th["bg"])

        # Top slim status bar (FlowCE chrome)
        ang = "DEG" if self.angle_mode == "deg" else "RAD"
        mode_s = "EXACT" if self.simplify_on else "RAW"
        left_hdr = self.status_msg if self.status_msg else (ang + "  " + mode_s)
        right_hdr = "2nd" if self.second_mod else ("ALPHA" if self.alpha_mod else "FlowEvo")
        ui.draw_chrome_header(left_hdr, right_hdr, th)

        # Determine softkey labels: F4 shows 'forms' on focused answer with alt forms, else 'Sym'
        f4_lbl = "Sym"
        if ed.is_empty() and self.answer_focused and self.history:
            forms = self.history[-1].get("forms") or []
            if len(forms) > 1:
                f4_lbl = "forms"
        active_tab = -1
        if self.popover is not None:
            tmap = {"f1": 0, "f2": 1, "f3": 2, "f4": 3, "f5": 4}
            active_tab = tmap.get(self.popover.menu_id, -1)
        ui.draw_softkeys(["Alg", "Calc", "Trig", f4_lbl, "more"], active_tab, th)

        # Contextual hint bar if typing a command/template (NO feapps import!)
        hint = None
        if not ed.is_empty():
            if hasattr(ed, "active_hint"):
                try:
                    hint = ed.active_hint()
                except Exception:
                    hint = None
            if not hint:
                hint = _edmod().lookup_hint(ed.to_expr_str())

        # Input box geometry at bottom above softkey bar
        hint_h = 13 if hint else 0
        if ed.is_empty():
            ed_spec = None
            ed_w = 0
            ed_h = 14
            input_h = 22 if (self.answer_focused and self.history) else 28
        else:
            ed_spec = ed.to_2d_spec(show_caret=(self.popover is None and not self.action_row_active))
            _, _, ed_w, ed_h = ui.fit_layout_2d(ed_spec, SCREEN_W - 24, "md")
            input_h = max(28, min(68, ed_h + 12))
        input_y = SOFTKEY_Y - hint_h - input_h - 3
        stage_top = HEADER_H + 2
        stage_bot = input_y - 3

        # Render Stage: History & Focused Answer
        if not self.history:
            self._render_welcome_stage(stage_top, stage_bot, th)
        elif self.answer_focused and ed.is_empty():
            self._render_answer_focus_stage(stage_top, stage_bot, th)
        else:
            self._render_history_stage(stage_top, stage_bot, th)

        # Live 2D MathEditor Input Box
        ui.fill_rrect(6, input_y, SCREEN_W - 12, input_h, 5, th["card_bg"])
        bcol = th["accent"] if (not ed.is_empty() or not self.answer_focused) else th["border"]
        ui.draw_rrect(6, input_y, SCREEN_W - 12, input_h, 5, bcol)
        if ed.is_empty():
            if not self.action_row_active:
                ui.fill_rect(14, input_y + 4, 2, input_h - 8, th["accent"])
            ph = "Type math, or press F1-F5 / math"
            if self.answer_focused and self.history:
                ph = "enter: steps   \u25b6: actions   or type..."
            ui.draw_text(21, input_y + (input_h - ui.line_height("sm")) // 2, ph, th["muted"], "sm")
        else:
            ui.set_clip(9, input_y + 1, SCREEN_W - 18, input_h - 2)
            ey = input_y + max(3, (input_h - ed_h) // 2)
            ex = 12
            if ed_w > SCREEN_W - 24:
                ex = SCREEN_W - 12 - ed_w
            ui.draw_spec2d_top(ed_spec, ex, ey, max(ed_w, SCREEN_W - 24), th["fg"], th, pref_size="md", align="left")
            ui.clear_clip()

        # Contextual command hint bar directly under input box
        if hint:
            hy = SOFTKEY_Y - hint_h - 1
            ui.draw_text(8, hy + 1, hint[:52], th["muted"], "sm", max_w=SCREEN_W - 16)

    def _render_welcome_stage(self, y0, y1, th):
        ui = _ui()
        mid = (y0 + y1) // 2
        ui.draw_text(SCREEN_W // 2, mid - 26, "FlowEvo", th["accent"], "lg", bold=True, align="center")
        ui.draw_text(SCREEN_W // 2, mid - 6, "Type math as it looks.", th["fg"], "md", align="center")
        ui.draw_text(SCREEN_W // 2, mid + 12, "Exact answers & textbook steps.", th["muted"], "sm", align="center")
        ui.draw_text(SCREEN_W // 2, mid + 28, "\u25b2 history   \u25bc search   math templates", th["muted"], "sm", align="center")

    def _render_answer_focus_stage(self, y0, y1, th):
        """FlowCE hero/focused answer layout with previous entry peek, exact 2D answer, decimal, chips, and ▶ What next? row."""
        ui = _ui()
        ent = self.history[-1]
        cur_y = y0 + 2

        # Compact peek of previous calculation if there are >= 2 entries and room permits
        if len(self.history) >= 2 and (y1 - y0) > 155:
            prev = self.history[-2]
            peek_h = 26
            p_in = prev.get("in_spec") or _safe_spec2d(prev["in_str"])
            p_out = prev.get("spec2d") or _safe_spec2d(prev.get("exact", ""))
            bi, _ = ui.layout_2d_fit(p_in, 145, peek_h - 4, preferred="xs")
            bo, _ = ui.layout_2d_fit(p_out, 145, peek_h - 4, preferred="xs")
            if bi.h <= peek_h - 2:
                ui.draw_2d_top(10, cur_y + (peek_h - bi.h) // 2, bi, th["muted"], th)
            else:
                ui.draw_text(10, cur_y + 8, prev["in_str"][:24], th["muted"], "sm", max_w=145)
            if bo.h <= peek_h - 2:
                ui.draw_2d_top(max(162, SCREEN_W - 10 - bo.w), cur_y + (peek_h - bo.h) // 2, bo, th["muted"], th)
            else:
                ui.draw_text(SCREEN_W - 10, cur_y + 8, (prev.get("exact") or "")[:22], th["muted"], "sm", align="right", max_w=145)
            cur_y += peek_h + 2
            ui.draw_line(10, cur_y, SCREEN_W - 10, cur_y, th["border"])
            cur_y += 4

        # Reserve space at bottom of stage for chips + 'What next?' row
        action_row_h = 18
        chips_h = 16
        bottom_band_y = y1 - action_row_h - chips_h - 4

        # Focused input (centered muted, FlowCE style!)
        in_spec = ent.get("in_spec") or _safe_spec2d(ent["in_str"])
        _, _, _, ih = ui.fit_layout_2d(in_spec, SCREEN_W - 24, "md")
        ih_draw = min(ih, 36)
        ui.set_clip(8, cur_y, SCREEN_W - 16, ih_draw + 4)
        ui.draw_spec2d_top(in_spec, 12, cur_y, SCREEN_W - 24, th["muted"], th, pref_size="md", align="center")
        ui.clear_clip()
        cur_y += ih_draw + 4

        # Active form display (exact or cycled F4 form)
        forms = ent.get("forms") or []
        fidx = ent.get("form_idx", 0)
        if forms and 0 <= fidx < len(forms):
            form_lbl, disp_txt, disp_spec = forms[fidx]
        else:
            form_lbl = "exact"
            disp_txt = ent.get("exact", "")
            disp_spec = ent.get("spec2d") or _safe_spec2d(disp_txt)

        approx = ent.get("approx")
        approx_h = 14 if (approx and fidx == 0) else 0
        ans_room = max(24, bottom_band_y - cur_y - approx_h - 4)

        if not ent.get("ok"):
            err_lines = ui.wrap_text(ent.get("error", "Error"), SCREEN_W - 32, "md")
            ey = cur_y + max(4, (ans_room - len(err_lines) * 16) // 2)
            for ln in err_lines[:3]:
                ui.draw_text(SCREEN_W // 2, ey, ln, th["error"], "md", align="center")
                ey += 16
        else:
            box, sz = ui.layout_2d_fit(disp_spec, SCREEN_W - 24, max(20, ans_room), preferred="lg")
            ay = cur_y + max(0, (ans_room - box.h) // 2)
            ax = max(10, (SCREEN_W - box.w) // 2)
            ui.set_clip(6, cur_y, SCREEN_W - 12, ans_room + 4)
            ui.draw_2d_top(ax, ay, box, th["fg"], th)
            ui.clear_clip()

            if approx and fidx == 0:
                dec_s = "\u2248 " + str(approx)
                ui.draw_text(SCREEN_W // 2, ay + box.h + 3, dec_s, th["muted"], "sm", align="center")

        # Pill chips row: [exact F4]  [steps enter]
        if ent.get("ok"):
            cy = bottom_band_y
            chips = []
            if len(forms) > 1:
                chips.append((form_lbl, "F4", False))
            if ent.get("steps_hint") or ent.get("steps_data") is not None:
                chips.append(("steps", "enter", True))
            if chips:
                widths = [ui.draw_chip(-1, cy, c[0], c[1], th, active=c[2]) for c in chips]
                tot_w = sum(widths) + 8 * (len(chips) - 1)
                cx = (SCREEN_W - tot_w) // 2
                for i, (cl, ck, cact) in enumerate(chips):
                    ui.draw_chip(cx, cy, cl, ck, th, active=cact)
                    cx += widths[i] + 8

            # ▶ "What next?" Action Row directly underneath
            ry = bottom_band_y + chips_h + 2
            acts = _context_actions_for(ent)
            ui.draw_text(10, ry + 3, "\u25b6", th["accent"] if self.action_row_active else th["muted"], "sm")
            rx = 22
            start_i = 0
            if self.action_row_active and self.action_sel >= 3:
                start_i = self.action_sel - 2
            for i in range(start_i, len(acts)):
                lbl, _ = acts[i]
                pw = ui.text_width(lbl, "sm", bold=True) + 12
                if rx + pw > SCREEN_W - 8:
                    break
                is_sel = self.action_row_active and (i == self.action_sel)
                bg = th["accent"] if is_sel else th.get("tile_bg", th["card_bg"])
                fg = th["sel_fg"] if is_sel else th["fg"]
                ui.fill_rrect(rx, ry, pw, 15, 6, bg)
                if not is_sel:
                    ui.draw_rrect(rx, ry, pw, 15, 6, th["border"])
                ui.draw_text(rx + 6, ry + 3, lbl, fg, "sm", bold=True)
                rx += pw + 5

    def _render_history_stage(self, y0, y1, th):
        """Scrollable history list above active typing editor."""
        ui = _ui()
        avail = y1 - y0
        if avail < 24:
            return
        y_cursor = y1 - 2
        for ent in reversed(self.history[-6:]):
            in_spec = ent.get("in_spec") or _safe_spec2d(ent["in_str"])
            out_spec = ent.get("spec2d") or _safe_spec2d(ent.get("exact", ""))
            in_box, _ = ui.layout_2d_fit(in_spec, SCREEN_W - 24, 30, preferred="sm")
            out_box, _ = ui.layout_2d_fit(out_spec, SCREEN_W - 24, 38, preferred="md")
            approx = ent.get("approx")
            dec_h = 12 if approx else 0
            ent_h = in_box.h + 4 + out_box.h + dec_h + 10
            if y_cursor - ent_h < y0:
                if y_cursor == y1 - 2:
                    ent_h = y_cursor - y0
                else:
                    break
            top = y_cursor - ent_h
            ui.set_clip(6, max(y0, top), SCREEN_W - 12, min(ent_h, y_cursor - max(y0, top)))
            ui.draw_2d_top(10, top + 2, in_box, th["muted"], th)
            ans_y = top + 2 + in_box.h + 3
            ans_col = th["fg"] if ent.get("ok") else th["error"]
            ax = max(10, SCREEN_W - 12 - out_box.w)
            ui.draw_2d_top(ax, ans_y, out_box, ans_col, th)
            if approx:
                dec_s = "\u2248 " + str(approx)
                ui.draw_text(SCREEN_W - 12, ans_y + out_box.h + 1, dec_s, th["muted"], "sm", align="right")
            ui.clear_clip()
            ui.draw_line(10, y_cursor - 1, SCREEN_W - 10, y_cursor - 1, th["border"])
            y_cursor = top - 2

    def run(self):
        self.render()
        while not self.quit_flag:
            try:
                key = _ui().read_key(True)
            except KeyboardInterrupt:
                break
            if not key:
                continue
            keep = self.step_key(key)
            if not keep or self.quit_flag:
                break
            self.render()


def main():
    app = FlowEvoApp()
    app.run()


if __name__ == "__main__":
    main()
