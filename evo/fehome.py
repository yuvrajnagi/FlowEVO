# fehome.py - FlowEvo Home Screen renderer, key handlers & popover actions (lazy-loaded)
import feui as _ui_mod

SCREEN_W = 320
HEADER_H = 16
SOFTKEY_Y = 222


def context_actions_for(entry):
    exact = (entry.get("exact") or "").strip()
    in_str = (entry.get("in_str") or "").strip().lower()
    ans_has_x = "x" in exact
    in_has_x = "x" in in_str
    actions = []
    if ans_has_x and "=" not in exact and "does not exist" not in exact.lower() and "diverges" not in exact.lower():
        if not in_str.startswith("factor("):
            actions.append(("Factor", "factor"))
        actions.extend([
            ("Solve = 0", "solve0"), ("Graph", "graph"), ("Derivative", "diff"),
            ("Integrate", "integrate"), ("Steps", "steps"), ("Analyze", "analyze"),
        ])
    else:
        actions.append(("Steps", "steps"))
        if in_has_x:
            actions.extend([("Graph", "graph"), ("Analyze", "analyze")])
        actions.extend([("Factor", "factor"), ("Derivative", "diff"), ("Integrate", "integrate")])
    return actions


_context_actions_for = context_actions_for


def execute_what_next(app, act_code):
    if not app.history:
        return
    ent = app.history[-1]
    target = ent.get("exact") or ent.get("in_str") or ""
    if act_code == "steps":
        app._open_steps_for_latest()
    elif act_code == "graph":
        app._open_graph(target)
    elif act_code == "analyze":
        app._open_appc_screen("AnalyzeScreen", app, target)
    elif act_code == "factor":
        app.evaluate_input("factor(" + target + ")")
    elif act_code == "solve0":
        app.evaluate_input("solve(" + target + "=0, x)")
    elif act_code == "diff":
        app.evaluate_input("diff(" + target + ", x)")
    elif act_code == "integrate":
        app.evaluate_input("integrate(" + target + ", x)")


def apply_popover_action(app, action):
    kind, val = action
    app.popover = None
    ed = app._ensure_editor()
    has_ans = bool(app.last_ans_str())
    if kind == "wrap":
        ed.wrap_with_func(val, fallback_ans=has_ans)
        app.answer_focused = False
    elif kind == "wrap_x":
        if not ed.is_empty():
            ed.wrap_with_func(val, fallback_ans=False)
        elif has_ans:
            ed.set_from_str(val + "(Ans, x)")
        else:
            ed.wrap_with_func(val, fallback_ans=False)
        app.answer_focused = False
    elif kind == "wrap_or_fn":
        ed.wrap_with_func(val, fallback_ans=False)
        app.answer_focused = False
    elif kind == "tpl":
        ed.insert_template(val, wrap_existing=True)
        app.answer_focused = False
    elif kind == "sym":
        if hasattr(ed, "insert_text"):
            ed.insert_text(val)
        else:
            for ch in val:
                ed.handle_key(_ui_mod.normalize_key(ch), last_ans_str=app.last_ans_str(), history_inputs=app.input_history)
        app.answer_focused = False
    elif kind == "insert":
        ed.set_from_str(val if ed.is_empty() else (ed.to_expr_str() + val))
        app.answer_focused = False
    elif kind == "analyze_or_wrap":
        if not ed.is_empty():
            expr = ed.to_expr_str()
            ed.reset()
            app._open_appc_screen("AnalyzeScreen", app, expr)
        elif app.last_ans_str():
            app._open_appc_screen("AnalyzeScreen", app, app._current_expr_for_tool())
        else:
            ed.wrap_with_func("analyze", fallback_ans=False)
            app.answer_focused = False
    elif kind == "screen":
        if val == "graph":
            app._open_graph(app._current_expr_for_tool())
        elif val == "themes":
            app._open_apps_screen("ThemesScreen", app)
        elif val == "stats":
            app._open_appp_screen("StatsScreen")
        elif val == "prob":
            app._open_appp_screen("ProbScreen")
        elif val == "analyze":
            app._open_appc_screen("AnalyzeScreen", app, app._current_expr_for_tool())
        elif val == "catalog":
            app._open_apps_screen("CatalogScreen", app)
        elif val == "packs":
            app._open_apps_screen("ModeScreen", app, start_sub="packs_direct")
        elif val == "apps_chooser":
            app._open_appc_screen("AppsChooserScreen", app)
    elif kind == "cmd":
        if val == "clear_history":
            app.history = []
            app.input_history = []
            app.env = {}
            app.answer_focused = False
            app.action_row_active = False
            app.status_msg = "History cleared"
            app._evict_heavy()
        elif val == "quit":
            app.quit_flag = True


def step_home_key(app, key):
    ed = app._ensure_editor()
    app.status_msg = ""
    if key == "quit":
        app.quit_flag = True
        return False
    if key == "mode":
        app._open_apps_screen("ModeScreen", app)
        return True
    if key == "math":
        app._open_popover("math")
        return True
    if key in ("f1", "f2", "f3", "f5"):
        app._open_popover(key)
        return True
    if key == "f4":
        if ed.is_empty() and app.answer_focused and app.history:
            ent = app.history[-1]
            forms = ent.get("forms") or []
            if len(forms) > 1:
                ent["form_idx"] = (ent.get("form_idx", 0) + 1) % len(forms)
                app.status_msg = "Form: " + forms[ent["form_idx"]][0]
                return True
        app._open_popover("f4")
        return True

    if app.action_row_active and app.history:
        acts = context_actions_for(app.history[-1])
        if key == "right":
            app.action_sel = (app.action_sel + 1) % len(acts)
            return True
        if key == "left":
            if app.action_sel > 0:
                app.action_sel -= 1
            else:
                app.action_row_active = False
            return True
        if key == "enter":
            act_code = acts[app.action_sel][1]
            app.action_row_active = False
            execute_what_next(app, act_code)
            return True
        if key == "clear":
            app.action_row_active = False
            return True
        app.action_row_active = False

    if key == "right" and ed.is_empty() and app.answer_focused and app.history:
        app.action_row_active = True
        app.action_sel = 0
        return True

    if key == "enter":
        if ed.is_empty():
            if app.answer_focused and app.history:
                app._open_steps_for_latest()
            return True
        app.evaluate_input(ed.to_expr_str(), pre_spec=ed.to_2d_spec(show_caret=False))
        return True

    if key == "clear":
        if not ed.is_empty():
            ed.reset()
        elif app.answer_focused:
            app.answer_focused = False
            app.action_row_active = False
        return True

    ed_res = ed.handle_key(key, last_ans_str=app.last_ans_str(), history_inputs=app.input_history)
    if ed_res == "open_history":
        app._open_apps_screen("HistoryScreen", app)
        return True
    if ed_res == "open_search":
        app._open_apps_screen("CatalogScreen", app)
        return True
    if ed_res == "clear_ans":
        app.answer_focused = False
        app.action_row_active = False
        return True
    if ed_res in ("submit", "eval"):
        if not ed.is_empty():
            app.evaluate_input(ed.to_expr_str(), pre_spec=ed.to_2d_spec(show_caret=False))
        return True
    if ed_res == "enter_empty":
        if app.answer_focused and app.history:
            app._open_steps_for_latest()
        return True
    if ed_res == "action_row":
        if app.answer_focused and app.history:
            app.action_row_active = True
            app.action_sel = 0
        return True

    if not ed.is_empty():
        app.answer_focused = False
        app.action_row_active = False
    elif key == "up":
        app._open_apps_screen("HistoryScreen", app)
    elif key == "down":
        app._open_apps_screen("CatalogScreen", app)
    return not app.quit_flag


def render_home(app):
    ui = _ui_mod
    ed = app._ensure_editor() if (app.editor is not None or app._saved_ed) else None
    ed_empty = True if ed is None else ed.is_empty()
    th = app.theme
    ui.clear(th["bg"])

    ang = "DEG" if app.angle_mode == "deg" else "RAD"
    mode_s = "EXACT" if app.simplify_on else "RAW"
    left_hdr = app.status_msg if app.status_msg else (ang + "  " + mode_s)
    right_hdr = "2nd" if app.second_mod else ("ALPHA" if app.alpha_mod else "FlowEvo")
    ui.draw_chrome_header(left_hdr, right_hdr, th)

    f4_lbl = "Sym"
    if ed_empty and app.answer_focused and app.history:
        if len(app.history[-1].get("forms") or []) > 1:
            f4_lbl = "forms"
    active_tab = {"f1": 0, "f2": 1, "f3": 2, "f4": 3, "f5": 4}.get(app.popover.menu_id, -1) if app.popover else -1
    ui.draw_softkeys(["Alg", "Calc", "Trig", f4_lbl, "more"], active_tab, th)

    hint = None
    if not ed_empty:
        if hasattr(ed, "active_hint"):
            try:
                hint = ed.active_hint()
            except Exception:
                hint = None
        if not hint:
            import feedit
            hint = feedit.lookup_hint(ed.to_expr_str())

    hint_h = 13 if hint else 0
    if ed_empty:
        ed_spec, ed_w, ed_h = None, 0, 14
        input_h = 22 if (app.answer_focused and app.history) else 28
    else:
        ed_spec = ed.to_2d_spec(show_caret=(app.popover is None and not app.action_row_active))
        _, _, ed_w, ed_h = ui.fit_layout_2d(ed_spec, SCREEN_W - 24, "md")
        input_h = max(28, min(68, ed_h + 12))
    input_y = SOFTKEY_Y - hint_h - input_h - 3
    stage_top, stage_bot = HEADER_H + 2, input_y - 3

    if not app.history:
        _render_welcome_stage(stage_top, stage_bot, th)
    elif app.answer_focused and ed_empty:
        _render_answer_focus_stage(app, stage_top, stage_bot, th)
    else:
        _render_history_stage(app, stage_top, stage_bot, th)

    ui.fill_rrect(6, input_y, SCREEN_W - 12, input_h, 5, th["card_bg"])
    ui.draw_rrect(6, input_y, SCREEN_W - 12, input_h, 5, th["accent"] if (not ed_empty or not app.answer_focused) else th["border"])
    if ed_empty:
        if not app.action_row_active:
            ui.fill_rect(14, input_y + 4, 2, input_h - 8, th["accent"])
        ph = "enter: steps   \u25b6: actions   or type..." if (app.answer_focused and app.history) else "Type math, or press F1-F5 / math"
        ui.draw_text(21, input_y + (input_h - ui.line_height("sm")) // 2, ph, th["muted"], "sm")
    else:
        ui.set_clip(9, input_y + 1, SCREEN_W - 18, input_h - 2)
        ey = input_y + max(3, (input_h - ed_h) // 2)
        ex = (SCREEN_W - 12 - ed_w) if ed_w > SCREEN_W - 24 else 12
        ui.draw_spec2d_top(ed_spec, ex, ey, max(ed_w, SCREEN_W - 24), th["fg"], th, pref_size="md", align="left")
        ui.clear_clip()
    if hint:
        ui.draw_text(8, SOFTKEY_Y - hint_h, hint[:52], th["muted"], "sm", max_w=SCREEN_W - 16)


def _render_welcome_stage(y0, y1, th):
    ui = _ui_mod
    mid = (y0 + y1) // 2
    ui.draw_text(SCREEN_W // 2, mid - 26, "FlowEvo", th["accent"], "lg", bold=True, align="center")
    ui.draw_text(SCREEN_W // 2, mid - 6, "Type math as it looks.", th["fg"], "md", align="center")
    ui.draw_text(SCREEN_W // 2, mid + 12, "Exact answers & textbook steps.", th["muted"], "sm", align="center")
    ui.draw_text(SCREEN_W // 2, mid + 28, "\u25b2 history   \u25bc search   math templates", th["muted"], "sm", align="center")


def _render_answer_focus_stage(app, y0, y1, th):
    ui = _ui_mod
    ent = app.history[-1]
    cur_y = y0 + 2
    if len(app.history) >= 2 and (y1 - y0) > 155:
        prev = app.history[-2]
        peek_h = 26
        p_in = prev.get("in_spec") or ("sym", prev["in_str"])
        p_out = prev.get("spec2d") or ("sym", prev.get("exact", ""))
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

    bottom_band_y = y1 - 38
    in_spec = ent.get("in_spec") or ("sym", ent["in_str"])
    _, _, _, ih = ui.fit_layout_2d(in_spec, SCREEN_W - 24, "md")
    ih_draw = min(ih, 36)
    ui.set_clip(8, cur_y, SCREEN_W - 16, ih_draw + 4)
    ui.draw_spec2d_top(in_spec, 12, cur_y, SCREEN_W - 24, th["muted"], th, pref_size="md", align="center")
    ui.clear_clip()
    cur_y += ih_draw + 4

    forms = ent.get("forms") or []
    fidx = ent.get("form_idx", 0)
    if forms and 0 <= fidx < len(forms):
        form_lbl, disp_txt, disp_spec = forms[fidx]
    else:
        form_lbl, disp_txt = "exact", ent.get("exact", "")
        disp_spec = ent.get("spec2d") or ("sym", disp_txt)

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
        box, _ = ui.layout_2d_fit(disp_spec, SCREEN_W - 24, max(20, ans_room), preferred="lg")
        ay = cur_y + max(0, (ans_room - box.h) // 2)
        ax = max(10, (SCREEN_W - box.w) // 2)
        ui.set_clip(6, cur_y, SCREEN_W - 12, ans_room + 4)
        ui.draw_2d_top(ax, ay, box, th["fg"], th)
        ui.clear_clip()
        if approx and fidx == 0:
            ui.draw_text(SCREEN_W // 2, ay + box.h + 3, "\u2248 " + str(approx), th["muted"], "sm", align="center")

    if ent.get("ok"):
        cy = bottom_band_y
        chips = []
        if len(forms) > 1:
            chips.append((form_lbl, "F4", False))
        if ent.get("steps_hint") or ent.get("steps_data") is not None:
            chips.append(("steps", "enter", True))
        if chips:
            widths = [ui.draw_chip(-1, cy, c[0], c[1], th, active=c[2]) for c in chips]
            cx = (SCREEN_W - (sum(widths) + 8 * (len(chips) - 1))) // 2
            for i, (cl, ck, cact) in enumerate(chips):
                ui.draw_chip(cx, cy, cl, ck, th, active=cact)
                cx += widths[i] + 8

        ry = bottom_band_y + 18
        acts = context_actions_for(ent)
        ui.draw_text(10, ry + 3, "\u25b6", th["accent"] if app.action_row_active else th["muted"], "sm")
        rx = 22
        start_i = (app.action_sel - 2) if (app.action_row_active and app.action_sel >= 3) else 0
        for i in range(start_i, len(acts)):
            lbl = acts[i][0]
            pw = ui.text_width(lbl, "sm", bold=True) + 12
            if rx + pw > SCREEN_W - 8:
                break
            is_sel = app.action_row_active and (i == app.action_sel)
            ui.fill_rrect(rx, ry, pw, 15, 6, th["accent"] if is_sel else th.get("tile_bg", th["card_bg"]))
            if not is_sel:
                ui.draw_rrect(rx, ry, pw, 15, 6, th["border"])
            ui.draw_text(rx + 6, ry + 3, lbl, th["sel_fg"] if is_sel else th["fg"], "sm", bold=True)
            rx += pw + 5


def _render_history_stage(app, y0, y1, th):
    ui = _ui_mod
    if y1 - y0 < 24:
        return
    y_cursor = y1 - 2
    for ent in reversed(app.history[-6:]):
        in_box, _ = ui.layout_2d_fit(ent.get("in_spec") or ("sym", ent["in_str"]), SCREEN_W - 24, 30, preferred="sm")
        out_box, _ = ui.layout_2d_fit(ent.get("spec2d") or ("sym", ent.get("exact", "")), SCREEN_W - 24, 38, preferred="md")
        approx = ent.get("approx")
        ent_h = in_box.h + out_box.h + (26 if approx else 14)
        if y_cursor - ent_h < y0:
            if y_cursor == y1 - 2:
                ent_h = y_cursor - y0
            else:
                break
        top = y_cursor - ent_h
        ui.set_clip(6, max(y0, top), SCREEN_W - 12, min(ent_h, y_cursor - max(y0, top)))
        ui.draw_2d_top(10, top + 2, in_box, th["muted"], th)
        ans_y = top + 5 + in_box.h
        ui.draw_2d_top(max(10, SCREEN_W - 12 - out_box.w), ans_y, out_box, th["fg"] if ent.get("ok") else th["error"], th)
        if approx:
            ui.draw_text(SCREEN_W - 12, ans_y + out_box.h + 1, "\u2248 " + str(approx), th["muted"], "sm", align="right")
        ui.clear_clip()
        ui.draw_line(10, y_cursor - 1, SCREEN_W - 10, y_cursor - 1, th["border"])
        y_cursor = top - 2
