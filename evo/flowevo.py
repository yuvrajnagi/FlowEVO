import gc
import sys

SCREEN_W = 320
SCREEN_H = 240
HEADER_H = 16
SOFTKEY_Y = 222
MAX_HISTORY = 16

_CAS_MODS = ("fecas", "fesimp", "fefac", "fealg", "fediff", "fecalc", "felim")
_CORE_MODS = ("fefmt", "feparse", "febase", "fecore")
_STEP_MODS = ("festep", "festfac", "festalg", "festcal", "festlim")
_GRPH_MODS = ("fegrph", "fegrx", "fegrut")
_APPS_MODS = ("fepop", "feapps", "feappc", "feappp")
_PACK_MODS = ("fepksr", "fepkvc", "fepkde", "fepkst")
_UI_SWAP_MODS = ("fectrl", "fehome", "fe2d", "feedp", "feedit", "feplt", "feui")
_ALL_HEAVY = _CAS_MODS + _CORE_MODS + _STEP_MODS + _GRPH_MODS + _APPS_MODS + _PACK_MODS + ("fenum", "fectrl")


def _ui():
    import feui
    return feui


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
        if m not in keep and sys.modules.get(m) is not None:
            del sys.modules[m]
            freed = True
    if freed:
        gc.collect()
    return freed


def _normalize_key_token(key):
    if not key:
        return ""
    ui = _ui()
    try:
        k = ui.normalize_key(key)
        if k:
            return k
    except Exception:
        pass
    return str(key)


def _context_actions_for(entry):
    import fehome
    r = fehome.context_actions_for(entry)
    _evict(("fehome",))
    return r


class FlowEvoApp:
    """FlowEvo application controller (Strict FlowCE 320x240 UX, staged low-RAM overlay architecture)."""

    def __init__(self):
        ui = _ui()
        self.theme_name = ui.THEME_NAMES[0]
        self.theme = dict(ui.THEMES[self.theme_name])
        self.angle_mode = "rad"
        self.simplify_on = True
        self.env = {}
        self.history = []
        self.input_history = []
        self.stats_x = []
        self.stats_y = []
        import feedit
        self.editor = feedit.MathEditor()
        self._saved_ed = ""
        self.quit_flag = False
        self.status_msg = ""
        self.second_mod = False
        self.alpha_mod = False
        self.answer_focused = False
        self.action_row_active = False
        self.action_sel = 0
        self.hist_scroll = 0
        self.screen = None
        self.popover = None
        self.load_session()

    def _evict_heavy(self):
        _evict(_ALL_HEAVY)

    def _ensure_editor(self):
        if self.editor is None:
            import feedit
            self.editor = feedit.MathEditor()
            if self._saved_ed:
                self.editor.set_from_str(self._saved_ed)
                self._saved_ed = ""
        return self.editor

    def _stash_editor_if_low_mem(self):
        if _mem_free() >= 0:
            if self.editor is not None:
                self._saved_ed = "" if self.editor.is_empty() else self.editor.to_expr_str()
                self.editor = None
            _evict(("feedit", "feedp"))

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
        fm = sys.modules.get("fefmt") or sys.modules.get("feparse")
        for k in list(self.env.keys()):
            v = self.env[k]
            if v is None or isinstance(v, (str, int, float)):
                continue
            try:
                self.env[k] = fm.to_str(v) if fm is not None else str(v)
            except Exception:
                self.env[k] = str(v)

    def _close_screen(self):
        self.screen = None
        _evict(_GRPH_MODS + ("feappc", "feappp") + _STEP_MODS + _PACK_MODS + ("fenum",))
        if _mem_free() >= 0:
            _evict(_CAS_MODS + _CORE_MODS + ("fepop", "feapps", "fehome", "fe2d", "feedp", "fectrl"))

    def _open_popover(self, menu_id):
        self._stash_editor_if_low_mem()
        _evict(("fehome", "fe2d", "feedp", "fectrl") + _GRPH_MODS + _STEP_MODS + _CAS_MODS + ("feapps", "feappc", "feappp") + _PACK_MODS + ("fenum",))
        import fepop
        self.popover = fepop.PopoverMenu(self, menu_id)

    def _open_graph(self, expr_str, mode=None, points=None):
        self.screen = self.popover = None
        self._prune_history(keep_full=2)
        self._stash_editor_if_low_mem()
        _evict(("fehome", "fe2d", "feedp", "fectrl") + _STEP_MODS + _CAS_MODS + _CORE_MODS + _APPS_MODS + _PACK_MODS)
        import fegrph
        self.screen = fegrph.GraphScreen(self, expr_str) if (mode is None and points is None) else fegrph.GraphScreen(self, expr_str, mode=mode, points=points)

    def _open_mod_screen(self, mod, cls_name, args, kwargs, stash=True, ev=()):
        self.screen = self.popover = None
        if stash:
            self._stash_editor_if_low_mem()
        _evict(("fehome", "fe2d", "feedp", "fectrl") + ev)
        m = __import__(mod)
        self.screen = getattr(m, cls_name)(*args, **kwargs)

    def _open_appc_screen(self, cls_name, *args, **kwargs):
        self._open_mod_screen("feappc", cls_name, args, kwargs, cls_name != "AppsFormScreen", _GRPH_MODS + ("fepop", "feapps", "feappp") + _PACK_MODS)

    def _open_appp_screen(self, cls_name):
        self._open_mod_screen("feappp", cls_name, (self,), {}, True, _GRPH_MODS + _STEP_MODS + _CAS_MODS + _CORE_MODS + ("fepop", "feapps", "feappc"))

    def _open_apps_screen(self, cls_name, *args, **kwargs):
        self._open_mod_screen("feapps", cls_name, args, kwargs, True, _GRPH_MODS + _STEP_MODS + _CAS_MODS + _CORE_MODS + ("fepop", "feappc", "feappp") + _PACK_MODS + ("fenum",))

    def _prepare_math_mem(self, keep=(), swap_ui=False):
        hw = _mem_free() >= 0
        self._prune_history(keep_full=2 if (swap_ui or hw) else 3)
        _evict(_ALL_HEAVY, keep=keep)
        if swap_ui or hw:
            saved_ed = ""
            if self.editor is not None:
                if not self.editor.is_empty():
                    saved_ed = self.editor.to_expr_str()
                self.editor = None
            self._saved_ed = saved_ed
            _evict(_UI_SWAP_MODS, keep=keep)
            return True, saved_ed
        return False, ""

    def _finish_math_mem(self, swapped_ui, restore_ed_str=""):
        self._normalize_env()
        if swapped_ui or _mem_free() >= 0:
            _evict(_CAS_MODS + _CORE_MODS + _STEP_MODS + _PACK_MODS + ("fenum", "feappc", "fectrl"))
        if restore_ed_str:
            self._ensure_editor().set_from_str(restore_ed_str)
        elif swapped_ui and _mem_free() < 0:
            self._ensure_editor()

    def _compute_steps(self, expr_str, method_idx=0, known_ans=None):
        swapped, saved_ed = False, ""
        for attempt in range(2):
            sw, se = self._prepare_math_mem(keep=(), swap_ui=(attempt == 1))
            if sw:
                swapped = True
                if not saved_ed:
                    saved_ed = se
            try:
                import festep
                data = festep.explain_steps(expr_str, env=self.env, method_idx=method_idx, angle_mode=self.angle_mode, known_ans=known_ans)
                self._finish_math_mem(swapped, restore_ed_str=saved_ed)
                _evict(_STEP_MODS + _CAS_MODS + _CORE_MODS + _PACK_MODS + ("fenum",))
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

    def _run_application(self, aid, vals):
        sw, _ = self._prepare_math_mem(keep=(), swap_ui=True)
        try:
            import fectrl
            prep = fectrl.prepare_application(aid, vals, self.env, self.angle_mode, allow_defer=True)
            _evict(("fectrl", "feappc", "fenum") + _CAS_MODS + _CORE_MODS)
            if prep.get("need_solve"):
                import fecas
                sr0 = fecas.eval_cas(prep["need_solve"], env=self.env, simplify=True, angle_mode=self.angle_mode, want_forms=False)
                sx = sr0.get("exact") if sr0.get("ok") else ""
                _evict(_CAS_MODS + _CORE_MODS)
                import fectrl
                prep = fectrl.prepare_application(aid, vals, self.env, self.angle_mode, solve_exact=sx)
                _evict(("fectrl", "fenum") + _CAS_MODS + _CORE_MODS)
            if not prep.get("ok"):
                self._finish_math_mem(sw)
                self.status_msg = prep.get("error", "Check inputs")[:28]
                return
            import fecas
            res = fecas.eval_cas(prep["cmd"], env=self.env, simplify=True, angle_mode=self.angle_mode)
            res["expr"] = None
            _evict(_CAS_MODS + _CORE_MODS)
            sr = self._compute_steps(prep["cmd"], 0, known_ans=res.get("exact") if res.get("ok") else None)
            import fectrl
            out = fectrl.finish_application(prep, res, sr, self.env, self.angle_mode)
            if out.get("ok"):
                fectrl.add_app_result(self, out)
            else:
                self.status_msg = out.get("error", "Check inputs")[:28]
            _evict(("fectrl", "fenum"))
            self._finish_math_mem(sw)
        except MemoryError:
            _evict(_ALL_HEAVY + _UI_SWAP_MODS)
            self._prune_history(keep_full=1, max_len=4)
            gc.collect()
            self._finish_math_mem(True)
            self.status_msg = "Out of memory"
        except Exception as e:
            self._finish_math_mem(sw)
            self.status_msg = str(e)[:28]

    def set_theme(self, name):
        import fectrl
        fectrl.set_theme(self, name)
        _evict(("fectrl",))

    def load_session(self):
        import fectrl
        fectrl.load_session(self)
        _evict(("fectrl",))

    def save_session(self):
        import fectrl
        fectrl.save_session(self)
        _evict(("fectrl",))

    def last_ans_str(self):
        if self.history and self.history[-1].get("ok") and self.history[-1].get("exact"):
            return self.history[-1]["exact"]
        return None

    def _current_expr_for_tool(self):
        if self.editor is not None and not self.editor.is_empty():
            return self.editor.to_expr_str()
        if self._saved_ed:
            return self._saved_ed
        if self.history:
            e = self.history[-1]
            if e.get("ok") and e.get("exact") and "x" in e["exact"]:
                return e["exact"]
            if e.get("in_str"):
                return e["in_str"]
        return "x^3 - 3*x"

    def evaluate_input(self, expr_str, pre_spec=None):
        s = (expr_str or "").strip()
        if not s:
            return
        import fectrl
        handled = fectrl.preprocess_eval(self, s)
        _evict(("fectrl",))
        if handled:
            return

        res, in_spec, swapped = None, pre_spec, False
        hw = _mem_free() >= 0
        for attempt in range(2):
            keep = ("fecas",) if (attempt == 0 and hw) else ((_CAS_MODS + _CORE_MODS) if attempt == 0 else ())
            sw, _ = self._prepare_math_mem(keep=keep, swap_ui=(attempt == 1))
            if sw:
                swapped = True
            try:
                import fecas
                res = fecas.eval_cas(s, env=self.env, simplify=self.simplify_on, angle_mode=self.angle_mode)
                if in_spec is None:
                    in_spec = res.get("in_spec") or ("sym", s)
                res["expr"] = None
                break
            except MemoryError:
                _evict(_ALL_HEAVY + _UI_SWAP_MODS)
                self._prune_history(keep_full=1, max_len=4)
                gc.collect()
                if attempt == 1:
                    swapped = True
                    res = {"ok": False, "error": "Out of memory - cleared old history"}
            except KeyboardInterrupt:
                res = {"ok": False, "error": "Calculation stopped"}
                break
            except Exception as e:
                res = {"ok": False, "error": str(e) or "Evaluation error"}
                break

        self._finish_math_mem(swapped)
        import fectrl
        fectrl.record_eval_result(self, s, res, in_spec)
        _evict(("fectrl",))

    def _open_steps_for_latest(self):
        if not self.history:
            self.status_msg = "No calculation for steps"
            return
        ent = self.history[-1]
        data = ent.get("steps_data")
        if data is None:
            ka = ent.get("exact") if ent.get("ok") else None
            data = self._compute_steps(ent["in_str"], 0, known_ans=ka)
            ent["steps_data"] = data
        self._open_appc_screen("StepsScreen", self, ent["in_str"], custom_result=data)

    def _execute_what_next(self, act_code):
        import fehome
        r = fehome.execute_what_next(self, act_code)
        _evict(("fehome",))
        return r

    def _apply_popover_action(self, action):
        import fehome
        r = fehome.apply_popover_action(self, action)
        _evict(("fehome",))
        return r

    def step_key(self, raw_key):
        key = _normalize_key_token(raw_key)
        if not key:
            return not self.quit_flag

        if self.screen is None and self.popover is None:
            if key == "2nd":
                self.second_mod, self.alpha_mod = not self.second_mod, False
                return True
            if key == "alpha":
                self.alpha_mod, self.second_mod = not self.alpha_mod, False
                return True
            if self.second_mod:
                self.second_mod = False
                if key in ("mode", "quit"):
                    self.quit_flag = True
                    return False
                if key == "f4":
                    self._open_popover("f4")
                    return True
                key = {"neg": "ans", "enter": "entry", "sq": "sqrt"}.get(key, key)

        if self.screen is not None:
            import fectrl
            r = fectrl.handle_screen_key(self, key)
            _evict(("fectrl",))
            return r

        if self.popover is not None:
            res = self.popover.step_key(key)
            if res is not None:
                act, payload = res
                if act == "close":
                    self.popover = None
                    if _mem_free() >= 0:
                        _evict(("fepop", "feapps"))
                elif act == "switch_menu":
                    self._open_popover(payload)
                elif act == "pick":
                    self._apply_popover_action(payload)
            return not self.quit_flag

        import fehome
        r = fehome.step_home_key(self, key)
        _evict(("fehome",))
        return r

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
            if _mem_free() >= 0:
                _evict(("fe2d", "feedp"))
            return
        import fehome
        fehome.render_home(self)
        if self.popover is not None:
            self.popover.render_over()
        ui.flush()
        _evict(("fehome", "fectrl", "feedp"))
        if _mem_free() >= 0:
            _evict(("fe2d",))

    def run(self):
        self.render()
        while not self.quit_flag:
            try:
                key = _ui().read_key(True)
            except KeyboardInterrupt:
                break
            if not key:
                continue
            if not self.step_key(key) or self.quit_flag:
                break
            self.render()


def main():
    FlowEvoApp().run()


if __name__ == "__main__":
    main()
