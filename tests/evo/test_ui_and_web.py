"""
FlowEvo UI, Simulator, Visual Screenshot, and WebUSB Installer Verification Suite.

Run with:
    python -B tests/evo/test_ui_and_web.py
    python -B tests/evo/test_ui_and_web.py --screenshots-dir <dir>
"""

import html.parser
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SIM_DIR = os.path.join(REPO_ROOT, "sim")
EVO_DIR = os.path.join(REPO_ROOT, "evo")
SITE_DIR = os.path.join(REPO_ROOT, "site_evo")
DIST_DIR = os.path.join(REPO_ROOT, "dist", "evo")
FLOWEVO_MD = os.path.join(REPO_ROOT, "FLOWEVO.md")

for _d in (SIM_DIR, EVO_DIR, REPO_ROOT):
    if _d not in sys.path:
        sys.path.insert(0, _d)

SCREENSHOT_DIR = os.environ.get("FLOWEVO_SCREENSHOT_DIR", "")
SCREENSHOT_SCALE = 2  # Consistent 640x480 (2x of 320x240) full-screen calculator frames

EXPECTED_THEMES = [
    "Paper", "Night", "Sand", "Mint", "Arctic", "Ember", "Rose", "Grape", "Forest"
]
REQUIRED_THEME_KEYS = (
    "bg", "fg", "muted", "accent", "accent_bg", "bar_bg", "bar_fg",
    "card_bg", "border", "sel_bg", "sel_fg", "error", "ok",
    "grid", "curve1", "curve2", "curve3",
)


def _rel_luminance(rgb):
    def _lin(c):
        v = c / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def _contrast_ratio(rgb1, rgb2):
    l1 = _rel_luminance(rgb1)
    l2 = _rel_luminance(rgb2)
    hi, lo = (l1, l2) if l1 >= l2 else (l2, l1)
    return (hi + 0.05) / (lo + 0.05)


def _image_stats(img):
    """Return (distinct_colors, non_dominant_ratio, dominant_rgb, dom_luma) for a PIL RGB image."""
    rgb = img.convert("RGB")
    total = rgb.width * rgb.height
    colors = rgb.getcolors(maxcolors=total + 1)
    if colors is None:
        raw = rgb.tobytes()
        counts = {}
        for i in range(0, len(raw), 3):
            p = (raw[i], raw[i + 1], raw[i + 2])
            counts[p] = counts.get(p, 0) + 1
        dominant_rgb, dominant_count = max(counts.items(), key=lambda kv: kv[1])
        n_colors = len(counts)
    else:
        dominant_count, dominant_rgb = max(colors, key=lambda kv: kv[0])
        n_colors = len(colors)
    non_dom_ratio = (total - dominant_count) / float(total) if total else 0.0
    dom_luma = 0.2126 * dominant_rgb[0] + 0.7152 * dominant_rgb[1] + 0.0722 * dominant_rgb[2]
    return n_colors, non_dom_ratio, dominant_rgb, dom_luma


def _region_has_detail(img, box):
    """Return True if cropped box (x0, y0, x1, y1) has at least 2 distinct colors."""
    crop = img.convert("RGB").crop(box)
    colors = crop.getcolors(maxcolors=256)
    if colors is None:
        return True  # More than 256 colors
    return len(colors) >= 2


def _frame_diff_ratio(img_a, img_b):
    """Fraction of pixels differing between two same-sized PIL RGB images."""
    from PIL import ImageChops
    a = img_a.convert("RGB")
    b = img_b.convert("RGB")
    if a.size != b.size:
        return 1.0
    diff_img = ImageChops.difference(a, b)
    total = a.width * a.height
    if not total:
        return 1.0
    colors = diff_img.getcolors(maxcolors=total + 1)
    if colors is not None:
        same = 0
        for cnt, col in colors:
            if col == (0, 0, 0):
                same = cnt
                break
        return (total - same) / float(total)
    raw = diff_img.tobytes()
    diff = sum(1 for i in range(0, len(raw), 3) if raw[i] or raw[i + 1] or raw[i + 2])
    return diff / float(total)


def _save_milestone_png(evo_sim_mod, filename):
    """Save a consistent 640x480 PNG if SCREENSHOT_DIR is set, else verify into temp file."""
    from PIL import Image

    if SCREENSHOT_DIR:
        os.makedirs(SCREENSHOT_DIR, exist_ok=True)
        out_path = os.path.join(SCREENSHOT_DIR, filename)
        evo_sim_mod.save_screenshot(out_path, scale=SCREENSHOT_SCALE)
        with Image.open(out_path) as im:
            assert im.size == (320 * SCREENSHOT_SCALE, 240 * SCREENSHOT_SCALE), (
                f"Expected {(320 * SCREENSHOT_SCALE, 240 * SCREENSHOT_SCALE)}, got {im.size}"
            )
        return out_path

    with tempfile.TemporaryDirectory() as tmpdir:
        out_path = os.path.join(tmpdir, filename)
        evo_sim_mod.save_screenshot(out_path, scale=SCREENSHOT_SCALE)
        with Image.open(out_path) as im:
            assert im.size == (320 * SCREENSHOT_SCALE, 240 * SCREENSHOT_SCALE), (
                f"Expected {(320 * SCREENSHOT_SCALE, 240 * SCREENSHOT_SCALE)}, got {im.size}"
            )
    return None


class _HTMLInspector(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.scripts = []
        self.links = []
        self.imgs = []
        self.anchors = []
        self.tags = []

    def handle_starttag(self, tag, attrs):
        ad = dict(attrs)
        self.tags.append(tag.lower())
        if "id" in ad and ad["id"]:
            self.ids.add(ad["id"])
        if tag.lower() == "script" and ad.get("src"):
            self.scripts.append(ad["src"])
        if tag.lower() == "link" and ad.get("href"):
            self.links.append(ad["href"])
        if tag.lower() == "img" and ad.get("src"):
            self.imgs.append(ad["src"])
        if tag.lower() == "a" and ad.get("href"):
            self.anchors.append(ad["href"])


class TestSimHarness(unittest.TestCase):
    """Verify Desktop TI-84 Evo simulator modules (sim/)."""

    def test_sim_modules_exist_and_import(self):
        for fname in ("ti_draw.py", "ti_system.py", "ti_plotlib.py", "evo_sim.py"):
            path = os.path.join(SIM_DIR, fname)
            self.assertTrue(os.path.isfile(path), f"Missing simulator file: {path}")

        import ti_draw
        import ti_system
        import ti_plotlib
        import evo_sim

        self.assertEqual(ti_draw.get_screen_dim(), (320, 240))
        self.assertTrue(callable(evo_sim.reset_sim))
        self.assertTrue(callable(evo_sim.push_keys))
        self.assertTrue(callable(evo_sim.save_screenshot))
        self.assertTrue(callable(evo_sim.get_framebuffer_image))
        self.assertTrue(callable(ti_plotlib.cls))
        self.assertTrue(callable(ti_system.wait_key))

    def test_sim_framebuffer_drawing_and_png(self):
        import ti_draw
        import ti_system
        import evo_sim

        evo_sim.reset_sim()
        ti_draw.use_buffer()
        ti_draw.set_color(247, 248, 250)
        ti_draw.fill_rect(0, 0, 320, 240)
        ti_draw.set_color(36, 92, 204)
        ti_draw.fill_rect(10, 10, 100, 40)
        ti_draw.draw_line(0, 200, 319, 200)
        ti_draw.draw_circle(160, 120, 30)
        ti_draw.draw_text(20, 30, "FlowEvo")
        ti_draw.paint_buffer()

        img = evo_sim.get_framebuffer_image()
        self.assertEqual(img.size, (320, 240))
        n_colors, non_dom, _, _ = _image_stats(img)
        self.assertGreaterEqual(n_colors, 2, "Framebuffer should contain drawn pixels")
        self.assertGreater(non_dom, 0.01, "Drawn shapes should cover >1% of pixels")

        evo_sim.push_keys(["f1", "enter"])
        self.assertEqual(ti_system.wait_key(), "f1")
        self.assertEqual(ti_system.wait_key(), "enter")

        with tempfile.TemporaryDirectory() as tmpdir:
            p = os.path.join(tmpdir, "sim_check.png")
            evo_sim.save_screenshot(p, scale=2)
            self.assertTrue(os.path.isfile(p))
            from PIL import Image
            with Image.open(p) as saved:
                self.assertEqual(saved.size, (640, 480))


class TestUIEngineAndEditor(unittest.TestCase):
    """Verify feui.py (themes, 2D math renderer, chrome) and feedit.py (2D live editor)."""

    def setUp(self):
        import evo_sim
        evo_sim.reset_sim()

    def test_themes_palette_completeness_and_contrast(self):
        import feui

        self.assertEqual(feui.SCREEN_W, 320)
        self.assertEqual(feui.SCREEN_H, 240)
        self.assertEqual(list(feui.THEME_NAMES), EXPECTED_THEMES)

        seen_bgs = set()
        for name in EXPECTED_THEMES:
            self.assertIn(name, feui.THEMES, f"Missing theme {name}")
            th = feui.THEMES[name]
            for k in REQUIRED_THEME_KEYS:
                self.assertIn(k, th, f"Theme {name} missing key '{k}'")
                rgb = th[k]
                self.assertEqual(len(rgb), 3, f"Theme {name}.{k} not RGB 3-tuple")
                for c in rgb:
                    self.assertTrue(0 <= c <= 255, f"Theme {name}.{k} channel out of range: {rgb}")
            seen_bgs.add(tuple(th["bg"]))
            cr = _contrast_ratio(th["fg"], th["bg"])
            self.assertGreaterEqual(
                cr, 4.5,
                f"Theme {name} fg/bg contrast ratio too low ({cr:.2f}): fg={th['fg']} bg={th['bg']}",
            )
            cr_sel = _contrast_ratio(th["sel_fg"], th["sel_bg"])
            self.assertGreaterEqual(
                cr_sel, 3.0,
                f"Theme {name} sel_fg/sel_bg contrast ratio too low ({cr_sel:.2f})",
            )

        self.assertEqual(len(seen_bgs), 9, "All 9 FlowCE themes must have distinct backgrounds")

    def test_2d_math_layout_and_render_all_nodes(self):
        import feui
        import evo_sim

        theme = feui.THEMES["Paper"]
        specs = [
            ("sym", "x"),
            ("num", "42"),
            ("op", "+"),
            ("frac", ("pow", ("sym", "x"), ("num", "2")), ("row", [("sym", "x"), ("op", "-"), ("num", "2")])),
            ("sqrt", ("row", [("sym", "x"), ("op", "+"), ("num", "1")]), None),
            ("sqrt", ("sym", "x"), ("num", "3")),
            ("abs", ("row", [("sym", "x"), ("op", "-"), ("num", "5")])),
            ("paren", ("frac", ("num", "1"), ("num", "2"))),
            ("int", ("row", [("sym", "x"), ("sym", "sin"), ("paren", ("sym", "x"))]), ("sym", "x"), None, None),
            ("int", ("pow", ("sym", "x"), ("num", "2")), ("sym", "x"), ("num", "0"), ("num", "1")),
            ("sum", ("frac", ("num", "1"), ("pow", ("sym", "n"), ("num", "2"))), ("sym", "n"), ("num", "1"), ("sym", "oo")),
            ("lim", ("frac", ("row", [("sym", "sin"), ("paren", ("sym", "x"))]), ("sym", "x")), ("sym", "x"), ("num", "0"), "+"),
            ("deriv", ("pow", ("sym", "x"), ("num", "3")), ("sym", "x"), 1),
            ("logb", ("num", "2"), ("num", "8")),
            ("mat", [[("num", "1"), ("num", "2")], [("num", "3"), ("num", "4")]]),
            ("box", "expr", ("row", [("sym", "x"), ("caret",)]), True),
        ]

        feui.clear(theme["bg"])
        feui.draw_chrome_header("FlowEvo", "RAD", theme)
        feui.draw_softkeys(["algebra", "calculus", "trig", "symbols", "more"], 0, theme)

        y = 26
        x = 8
        row_h = 0
        for sp in specs:
            box = feui.layout_2d(sp, size="md")
            w = box["w"] if isinstance(box, dict) else box.w
            h = box["h"] if isinstance(box, dict) else box.h
            self.assertGreater(w, 0, f"Zero width for spec {sp}")
            self.assertGreater(h, 0, f"Zero height for spec {sp}")
            if x + w > 312:
                x = 8
                y += row_h + 6
                row_h = 0
            if y + h < 220:
                if hasattr(feui, "draw_2d_top"):
                    feui.draw_2d_top(x, y, box, theme["fg"], theme)
                else:
                    ascent = box["ascent"] if isinstance(box, dict) else box.ascent
                    feui.draw_2d(x, y + ascent, box, theme["fg"], theme)
            x += w + 10
            row_h = max(row_h, h)

        feui.flush()
        img = evo_sim.get_framebuffer_image()
        n_colors, non_dom, _, _ = _image_stats(img)
        self.assertGreaterEqual(n_colors, 4)
        self.assertGreater(non_dom, 0.03)
        self.assertTrue(_region_has_detail(img, (0, 0, 320, 20)), "Header bar appears blank")
        self.assertTrue(_region_has_detail(img, (0, 220, 320, 240)), "Softkey bar appears blank")

    def test_math_editor_2d_behaviors(self):
        import feedit

        ed = feedit.MathEditor()
        self.assertTrue(ed.is_empty())

        # Type x^2 + 1 then '/' wraps into fraction numerator and moves caret to denominator
        for k in ("var_x", "^", "2", "right", "+", "1", "/", "var_x", "-", "2"):
            ed.handle_key(k)
        expr = ed.to_expr_str().replace(" ", "")
        self.assertIn("/", expr, f"Expected fraction in expr, got: {expr}")
        self.assertIn("x^2", expr, f"Expected x^2 in expr, got: {expr}")
        spec = ed.to_2d_spec(show_caret=True)
        self.assertIsInstance(spec, tuple)

        # Wrap existing expression with function (F1/F2 action after typing)
        ed.reset()
        for k in ("var_x", "^", "2", "right", "-", "1"):
            ed.handle_key(k)
        ed.wrap_with_func("factor")
        self.assertTrue(
            ed.to_expr_str().replace(" ", "").startswith("factor("),
            f"Expected factor(...) wrap, got: {ed.to_expr_str()}",
        )

        # Operator on empty line prepends Ans
        ed.reset()
        ed.handle_key("*", last_ans_str="pi^2/6")
        ed.handle_key("2")
        self.assertIn("Ans", ed.to_expr_str(), f"Expected Ans prefix, got: {ed.to_expr_str()}")

        # Clear twice: first clears line, second emits clear_ans
        res1 = ed.handle_key("clear")
        self.assertTrue(ed.is_empty())
        self.assertNotEqual(res1, "clear_ans")
        res2 = ed.handle_key("clear")
        self.assertEqual(res2, "clear_ans")

        # Entry recalls previous input
        ed.handle_key("entry", history_inputs=["sin(x)", "x^3-3*x"])
        self.assertFalse(ed.is_empty())

        # Templates produce valid specs and expr strings
        for kind in ("frac", "sqrt", "nthroot", "int", "defint", "deriv", "limit", "sum", "logb", "abs"):
            ed.reset()
            ed.insert_template(kind)
            sp = ed.to_2d_spec(show_caret=True)
            self.assertIsInstance(sp, tuple, f"Template {kind} returned non-tuple spec")
            self.assertIsInstance(ed.to_expr_str(), str)

    def test_feui_ti_plotlib_fallback_renders_cleanly(self):
        import importlib
        import evo_sim
        import feui

        saved_td = sys.modules.get("ti_draw")
        try:
            # First capture reference frame using ti_draw backend
            evo_sim.reset_sim()
            import flowevo
            app_ref = flowevo.FlowEvoApp()
            app_ref.editor.set_from_str("sum(1/n^2, n, 1, oo)")
            app_ref.step_key("enter")
            app_ref.render()
            img_ref = evo_sim.get_framebuffer_image()

            # Now hide ti_draw and reload feui so it activates ti_plotlib fallback
            sys.modules["ti_draw"] = None
            importlib.reload(feui)
            self.assertEqual(feui.get_backend(), "ti_plotlib")

            evo_sim.reset_sim()
            app_fb = flowevo.FlowEvoApp()
            app_fb.editor.set_from_str("sum(1/n^2, n, 1, oo)")
            app_fb.step_key("enter")
            app_fb.render()
            img_fb = evo_sim.get_framebuffer_image()
            _save_milestone_png(evo_sim, "22_plotlib_fallback_home.png")

            n_colors, non_dom, _, _ = _image_stats(img_fb)
            self.assertGreaterEqual(n_colors, 4)
            self.assertGreater(non_dom, 0.02)
            diff = _frame_diff_ratio(img_ref, img_fb)
            self.assertLess(diff, 0.01, f"ti_plotlib fallback diverged from ti_draw render: diff={diff:.4f}")
        finally:
            if saved_td is not None:
                sys.modules["ti_draw"] = saved_td
            else:
                sys.modules.pop("ti_draw", None)
            importlib.reload(feui)
            self.assertEqual(feui.get_backend(), "ti_draw")


class TestFlowEvoScreensAndScreenshots(unittest.TestCase):
    """End-to-end UI journeys via headless FlowEvoApp + sim framebuffer & PNG capture."""

    def _make_app(self):
        import evo_sim
        import flowevo

        evo_sim.reset_sim()
        app = flowevo.FlowEvoApp()
        app.render()
        return app, evo_sim

    def _drive(self, app, keys):
        for k in keys:
            app.step_key(k)
        app.render()

    def _assert_good_frame(self, evo_sim, label, expect_header=True, expect_softkeys=True):
        img = evo_sim.get_framebuffer_image()
        self.assertEqual(img.size, (320, 240), f"{label}: unexpected size {img.size}")
        n_colors, non_dom, _, _ = _image_stats(img)
        self.assertGreaterEqual(n_colors, 3, f"{label}: too few colors ({n_colors})")
        self.assertGreater(non_dom, 0.015, f"{label}: screen nearly blank ({non_dom:.4f})")
        if expect_header:
            self.assertTrue(_region_has_detail(img, (0, 0, 320, 22)), f"{label}: header region blank")
        if expect_softkeys:
            self.assertTrue(_region_has_detail(img, (0, 218, 320, 240)), f"{label}: softkey bar blank")
        return img

    def test_01_home_typing_eval_and_action_row(self):
        app, evo_sim = self._make_app()
        # Type 2D expression with fraction & exponent
        self._drive(app, ["var_x", "^", "2", "right", "+", "1", "/", "var_x", "-", "2"])
        img_typing = self._assert_good_frame(evo_sim, "home_typing_2d")
        _save_milestone_png(evo_sim, "01_home_typing_2d.png")

        # Evaluate integrate(x*sin(x), x) and sum(1/n^2, n, 1, oo)
        self._drive(app, ["clear"])
        app.editor.set_from_str("integrate(x*sin(x), x)")
        self._drive(app, ["enter"])
        img_int = self._assert_good_frame(evo_sim, "home_eval_integral")
        self.assertGreater(_frame_diff_ratio(img_typing, img_int), 0.01)
        self.assertTrue(app.history, "Expected history entry after integral evaluation")
        int_exact = app.history[-1].get("exact", "")
        self.assertIn("sin(x)", int_exact)
        self.assertIn("cos(x)", int_exact)

        # Press F4 on focused answer to cycle alternate forms (e.g., derivative check)
        self._drive(app, ["f4"])
        self._assert_good_frame(evo_sim, "home_f4_alt_form")

        app.editor.set_from_str("sum(1/n^2, n, 1, oo)")
        self._drive(app, ["enter"])
        img_sum = self._assert_good_frame(evo_sim, "home_eval_basel")
        self.assertGreater(_frame_diff_ratio(img_int, img_sum), 0.005)
        sum_entry = app.history[-1]
        self.assertIn("pi^2/6", sum_entry.get("exact", "").replace(" ", ""))
        self.assertTrue(sum_entry.get("approx", "").startswith("1.644"), f"Unexpected approx: {sum_entry.get('approx')}")

        # Open '>' action row under answer
        self._drive(app, ["right"])
        img_action = self._assert_good_frame(evo_sim, "home_action_row")
        _save_milestone_png(evo_sim, "02_home_eval_action.png")
        self.assertGreater(_frame_diff_ratio(img_sum, img_action), 0.001)

    def test_02_steps_integral_and_factoring_alt_method(self):
        app, evo_sim = self._make_app()
        app.editor.set_from_str("integrate(x*sin(x), x)")
        self._drive(app, ["enter"])
        # Press enter on empty line to open Steps screen
        self._drive(app, ["enter"])
        img_step1 = self._assert_good_frame(evo_sim, "steps_integral_1", expect_softkeys=False)
        _save_milestone_png(evo_sim, "03_steps_integral.png")
        # Scroll down a step
        self._drive(app, ["down"])
        self._assert_good_frame(evo_sim, "steps_integral_scrolled", expect_softkeys=False)
        # Exit steps back to Home
        self._drive(app, ["clear"])

        # Factoring steps
        app.editor.set_from_str("factor(x^3 - x)")
        self._drive(app, ["enter", "enter"])
        self._assert_good_frame(evo_sim, "steps_factor", expect_softkeys=False)
        _save_milestone_png(evo_sim, "04_steps_factor.png")
        self._drive(app, ["clear"])

        # Quadratic equation with F4 alternate method
        app.editor.set_from_str("solve(x^2 - 5*x + 6 = 0, x)")
        self._drive(app, ["enter", "enter"])
        img_m1 = self._assert_good_frame(evo_sim, "steps_quad_m1", expect_softkeys=False)
        self._drive(app, ["f4"])
        img_m2 = self._assert_good_frame(evo_sim, "steps_quad_m2", expect_softkeys=False)
        _save_milestone_png(evo_sim, "05_steps_quad_alt.png")
        self.assertGreater(_frame_diff_ratio(img_m1, img_m2), 0.001, "F4 should switch method on steps screen")

    def test_03_menus_math_templates_and_search_catalog(self):
        app, evo_sim = self._make_app()
        img_home = evo_sim.get_framebuffer_image()

        # F1 Algebra menu
        self._drive(app, ["f1"])
        img_f1 = self._assert_good_frame(evo_sim, "menu_f1_algebra")
        _save_milestone_png(evo_sim, "05b_menu_algebra.png")
        self.assertGreater(_frame_diff_ratio(img_home, img_f1), 0.05)

        # F2 Calculus menu
        self._drive(app, ["clear", "f2"])
        img_f2 = self._assert_good_frame(evo_sim, "menu_f2_calculus")
        _save_milestone_png(evo_sim, "06_menu_calculus.png")
        self.assertGreater(_frame_diff_ratio(img_f1, img_f2), 0.02)

        # math template picker
        self._drive(app, ["clear", "math"])
        img_math = self._assert_good_frame(evo_sim, "menu_math_templates")
        _save_milestone_png(evo_sim, "07_math_templates.png")
        self.assertGreater(_frame_diff_ratio(img_home, img_math), 0.05)

        # down -> searchable command catalog + filter
        self._drive(app, ["clear", "down"])
        img_cat = self._assert_good_frame(evo_sim, "search_catalog")
        self._drive(app, ["i", "n", "t"])
        img_cat_filt = self._assert_good_frame(evo_sim, "search_catalog_filtered")
        _save_milestone_png(evo_sim, "08_search_catalog.png")
        self.assertGreater(_frame_diff_ratio(img_cat, img_cat_filt), 0.005)

    def test_04_calculus_applications_area_between_curves(self):
        app, evo_sim = self._make_app()
        # Open F2 Calculus -> 0: Applications -> Area between curves
        self._drive(app, ["f2", "0"])
        img_apps_list = self._assert_good_frame(evo_sim, "calc_apps_list", expect_softkeys=False)
        self._drive(app, ["enter"])
        # Fill y1 = x+2, enter -> y2 = x^2, enter -> leave bounds blank ("where they meet")
        self._drive(app, ["var_x", "+", "2", "enter", "var_x", "^", "2", "right", "enter"])
        img_form = self._assert_good_frame(evo_sim, "calc_apps_area_form", expect_softkeys=False)
        _save_milestone_png(evo_sim, "09_apps_area_form.png")
        self.assertGreater(_frame_diff_ratio(img_apps_list, img_form), 0.02)
        # Press enter on field 2 (from) -> field 3 (to) -> submit!
        self._drive(app, ["enter", "enter"])
        img_res = self._assert_good_frame(evo_sim, "calc_apps_area_result")
        self.assertGreater(_frame_diff_ratio(img_form, img_res), 0.02)
        self.assertTrue(app.history, "Expected Area result in history")
        self.assertEqual(app.history[-1].get("exact", "").replace(" ", ""), "9/2")
        # Press enter on the Home answer to view full Area steps!
        self._drive(app, ["enter"])
        img_steps = self._assert_good_frame(evo_sim, "calc_apps_area_steps", expect_softkeys=False)
        _save_milestone_png(evo_sim, "10_apps_area_steps.png")
        self.assertGreater(_frame_diff_ratio(img_res, img_steps), 0.02)

    def test_05_graph_keypoints_trace_tangent_and_modes(self):
        app, evo_sim = self._make_app()
        app.editor.set_from_str("x^3 - 3*x")
        # Open Graph screen (more -> Graph: f5 then enter)
        self._drive(app, ["f5", "enter"])
        img_kp = self._assert_good_frame(evo_sim, "graph_keypoints")
        _save_milestone_png(evo_sim, "11_graph_keypoints.png")

        # Trace (F1) + step right along curve + enable Tangent, Normal, Osculating circle (F3 -> 1, F3 -> 2, F3 -> 3)
        self._drive(app, ["f1", "right", "right", "f3", "1", "f3", "2", "f3", "3"])
        img_tan = self._assert_good_frame(evo_sim, "graph_trace_tangent_normal_osc")
        _save_milestone_png(evo_sim, "12_graph_tangent_circle.png")
        self.assertGreater(_frame_diff_ratio(img_kp, img_tan), 0.005)

        # Verify Polar, Implicit/Conic, and Slope field modes render cleanly with distinct plots
        import fegrph
        gs = fegrph.GraphScreen(app, "x^3 - 3*x")
        prev_img = img_kp
        for mode_name, expr, png_name in (
            ("polar", "2*cos(3*theta)", "13_graph_polar.png"),
            ("implicit", "x^2/9 + y^2/4 - 1", "14_graph_conic.png"),
            ("field", "x - y", "15_graph_slope_field.png"),
        ):
            evo_sim.reset_sim()
            gs.set_expr(expr, mode=mode_name)
            gs.render()
            img_m = self._assert_good_frame(evo_sim, f"graph_mode_{mode_name}")
            self.assertGreater(_frame_diff_ratio(prev_img, img_m), 0.005)
            _save_milestone_png(evo_sim, png_name)
            prev_img = img_m

    def test_06_analyze_and_stats_probability(self):
        app, evo_sim = self._make_app()
        app.editor.set_from_str("analyze((x^2 - 1)/(x - 2))")
        self._drive(app, ["enter"])
        self._assert_good_frame(evo_sim, "analyze_view", expect_softkeys=False)
        _save_milestone_png(evo_sim, "16_analyze_view.png")
        self._drive(app, ["clear"])

        # Open Statistics via F5 more -> 3 (Statistics), load example data (F5 -> enter)
        self._drive(app, ["f5", "3"])
        self._assert_good_frame(evo_sim, "stats_data")
        self._drive(app, ["f5", "enter"])
        # Box plot + 5-number summary (F1)
        self._drive(app, ["f1"])
        img_box = self._assert_good_frame(evo_sim, "stats_boxplot")
        _save_milestone_png(evo_sim, "17_stats_boxplot.png")
        # Back to data, then Fit Linear Regression (F3 -> enter)
        self._drive(app, ["clear", "f3", "enter"])
        img_fit = self._assert_good_frame(evo_sim, "stats_regression_fit")
        _save_milestone_png(evo_sim, "18_stats_fit.png")
        self.assertGreater(_frame_diff_ratio(img_box, img_fit), 0.02)
        self._drive(app, ["clear", "clear"])

        # Open Probability via F5 more -> 4 (Probability) -> Normal curve shading
        self._drive(app, ["f5", "4"])
        self._assert_good_frame(evo_sim, "prob_normal")
        _save_milestone_png(evo_sim, "19_prob_normal.png")

    def test_07_themes_grid_and_night_theme(self):
        app, evo_sim = self._make_app()
        img_paper = evo_sim.get_framebuffer_image()
        _, _, _, luma_paper = _image_stats(img_paper)
        self.assertGreater(luma_paper, 170, f"Paper theme should have light bg, got luma={luma_paper:.1f}")

        # Open more -> Themes (F5 -> 2 or down+enter)
        self._drive(app, ["f5", "down", "enter"])
        img_grid = self._assert_good_frame(evo_sim, "themes_3x3_grid")
        _save_milestone_png(evo_sim, "20_themes_grid.png")
        self.assertGreater(_frame_diff_ratio(img_paper, img_grid), 0.10)

        # Move right from Paper (index 0) to Night (index 1), press enter
        self._drive(app, ["right", "enter"])
        # Evaluate a 2D math expression in Night theme to verify dark-mode math contrast
        app.editor.set_from_str("sum(1/n^2, n, 1, oo)")
        self._drive(app, ["enter"])
        img_night = self._assert_good_frame(evo_sim, "home_night_theme")
        _save_milestone_png(evo_sim, "21_home_night_theme.png")
        _, _, _, luma_night = _image_stats(img_night)
        self.assertLess(luma_night, 60, f"Night theme should have dark bg, got luma={luma_night:.1f}")

    def test_08_graceful_missing_optional_packs(self):
        import evo_sim
        import importlib

        pack_names = ("fepksr", "fepkvc", "fepkde", "fepkst")
        saved = {name: sys.modules.get(name) for name in pack_names}
        try:
            for name in pack_names:
                sys.modules[name] = None
            import feapps
            import flowevo
            importlib.reload(feapps)
            importlib.reload(flowevo)
            evo_sim.reset_sim()
            app = flowevo.FlowEvoApp()
            app.render()
            app.editor.set_from_str("integrate(x^2, x)")
            self._drive(app, ["enter"])
            self._assert_good_frame(evo_sim, "missing_packs_home")
            # Trying analyze / stats / prob without fepkst should show clean pack-missing notice, not crash
            app.editor.set_from_str("analyze(x^2 - 1)")
            self._drive(app, ["enter"])
            self._assert_good_frame(evo_sim, "missing_packs_analyze", expect_softkeys=False)
            self._drive(app, ["clear", "f5", "3"])
            self._assert_good_frame(evo_sim, "missing_packs_stats", expect_softkeys=False)
        finally:
            for name, mod in saved.items():
                if mod is None:
                    sys.modules.pop(name, None)
                else:
                    sys.modules[name] = mod
            import feapps
            import flowevo
            importlib.reload(feapps)
            importlib.reload(flowevo)


class TestWebUSBInstallerAndDocs(unittest.TestCase):
    """Verify site_evo/ TI-84 Evo WebSerial+Kermit installer, file:// offline buttons,
    classic non-module JS, .8xpy2/minified .py parity, headless Chrome DOM, serve_site, and FLOWEVO.md."""

    def test_required_site_and_doc_files_exist(self):
        required = [
            os.path.join(SITE_DIR, "index.html"),
            os.path.join(SITE_DIR, "style.css"),
            os.path.join(SITE_DIR, "dusb_evo.js"),
            os.path.join(SITE_DIR, "installer_evo.js"),
            os.path.join(SITE_DIR, "icon.svg"),
            os.path.join(SITE_DIR, "files", "manifest.json"),
            os.path.join(SITE_DIR, "files", "embedded_bundle.js"),
            os.path.join(REPO_ROOT, "serve_site.bat"),
            os.path.join(REPO_ROOT, "tools", "evo", "serve_site.py"),
            os.path.join(REPO_ROOT, "tools", "evo", "EVO_FORMAT_SPEC.md"),
            os.path.join(REPO_ROOT, "site", "index.html"),
            FLOWEVO_MD,
        ]
        for path in required:
            self.assertTrue(os.path.isfile(path), f"Required file missing: {path}")
            self.assertGreater(os.path.getsize(path), 0, f"File is empty: {path}")

        # Legacy CE 8xv/ and .b84 files must NOT remain in dist/evo or site_evo/files
        for base in (DIST_DIR, os.path.join(SITE_DIR, "files")):
            self.assertFalse(os.path.exists(os.path.join(base, "8xv")), f"Legacy 8xv/ dir still present in {base}")
            for entry in os.listdir(base):
                self.assertFalse(entry.endswith(".b84"), f"Legacy .b84 bundle still present: {base}/{entry}")
                self.assertFalse(entry.endswith(".8xv"), f"Legacy .8xv file still present: {base}/{entry}")

    def test_classic_js_no_esm_and_no_module_script_tags(self):
        index_path = os.path.join(SITE_DIR, "index.html")
        with open(index_path, "r", encoding="utf-8") as f:
            html_src = f.read()

        # ZERO <script type="module"> tags (blocked by browser CORS on file://)
        self.assertIsNone(
            re.search(r"""<script\b[^>]*\btype\s*=\s*["']?module\b""", html_src, re.IGNORECASE),
            "site_evo/index.html must NOT use <script type=\"module\"> (breaks file://)",
        )

        # Classic scripts loaded in exact order: embedded_bundle.js -> dusb_evo.js -> installer_evo.js
        insp = _HTMLInspector()
        insp.feed(html_src)
        self.assertEqual(
            insp.scripts,
            ["files/embedded_bundle.js", "dusb_evo.js", "installer_evo.js"],
            f"Unexpected classic script load order in site_evo/index.html: {insp.scripts}",
        )

        node = shutil.which("node")
        for rel in ("dusb_evo.js", "installer_evo.js", os.path.join("files", "embedded_bundle.js")):
            fpath = os.path.join(SITE_DIR, rel)
            with open(fpath, "r", encoding="utf-8") as f:
                src = f.read()
            # ZERO ESM import/export statements
            self.assertIsNone(
                re.search(r"^\s*(?:import|export)\s+(?:default\b|\{|\*|const\b|let\b|var\b|function\b|async\b|class\b|from\b|['\"])", src, re.MULTILINE),
                f"ESM import/export syntax found in classic script {rel}",
            )
            if node:
                # Must pass CLASSIC `node --check` (NOT --input-type=module)
                proc = subprocess.run([node, "--check", fpath], text=True, capture_output=True)
                self.assertEqual(
                    proc.returncode, 0,
                    f"Classic node --check failed on {rel}:\n{proc.stderr}\n{proc.stdout}",
                )

    def test_html_assets_dom_ids_and_legacy_site_banner(self):
        index_path = os.path.join(SITE_DIR, "index.html")
        installer_path = os.path.join(SITE_DIR, "installer_evo.js")

        with open(index_path, "r", encoding="utf-8") as f:
            html_src = f.read()
        with open(installer_path, "r", encoding="utf-8") as f:
            js_src = f.read()

        insp = _HTMLInspector()
        insp.feed(html_src)

        # Verify all local linked assets exist
        for asset in insp.scripts + insp.links + insp.imgs:
            if asset.startswith(("http://", "https://", "data:", "#")):
                continue
            clean = asset.split("?")[0].split("#")[0]
            full = os.path.normpath(os.path.join(SITE_DIR, clean))
            self.assertTrue(os.path.isfile(full), f"index.html references missing local asset: {asset} -> {full}")

        # Collect DOM IDs created dynamically inside installer_evo.js (id="foo" / .id = 'foo')
        dynamic_ids = set(re.findall(r"""\bid\s*=\s*["']([A-Za-z0-9_-]+)["']""", js_src))
        dynamic_ids.update(re.findall(r"""\.id\s*=\s*["']([A-Za-z0-9_-]+)["']""", js_src))
        known_ids = insp.ids | dynamic_ids

        # Find all DOM ID lookups in installer_evo.js
        queried_ids = set()
        queried_ids.update(re.findall(r"""getElementById\(\s*["']([A-Za-z0-9_-]+)["']\s*\)""", js_src))
        queried_ids.update(re.findall(r"""querySelector\(\s*["']#([A-Za-z0-9_-]+)["']\s*\)""", js_src))
        for m in re.finditer(r"""\$\(\s*["']#?([A-Za-z0-9_-]+)["']\s*\)""", js_src):
            queried_ids.add(m.group(1))

        self.assertGreater(len(queried_ids), 0, "Expected installer_evo.js to reference DOM IDs")
        missing = sorted(qid for qid in queried_ids if qid not in known_ids)
        self.assertEqual(
            missing, [],
            f"installer_evo.js references DOM IDs not found in index.html: {missing}",
        )

        # Default #opt-archive checkbox should be unchecked (memtarget=0 RAM default matching connectevo.ti.com)
        m_arch = re.search(r"""<input\b[^>]*\bid\s*=\s*["']opt-archive["'][^>]*>""", html_src)
        self.assertIsNotNone(m_arch, "Missing #opt-archive checkbox")
        self.assertNotIn("checked", m_arch.group(0).lower(), "#opt-archive should default unchecked (memtarget=0 RAM)")

        # Verify legacy site/index.html has non-intrusive top banner linking to ../site_evo/index.html
        legacy_index = os.path.join(REPO_ROOT, "site", "index.html")
        with open(legacy_index, "r", encoding="utf-8") as f:
            legacy_html = f.read()
        self.assertIn("../site_evo/index.html", legacy_html, "site/index.html missing banner link to ../site_evo/index.html")
        self.assertIn("FlowEvo", legacy_html)

        # Verify serve_site.bat invokes tools\evo\serve_site.py with python -B
        with open(os.path.join(REPO_ROOT, "serve_site.bat"), "r", encoding="utf-8") as f:
            bat = f.read()
        self.assertIn("python -B", bat)
        self.assertIn("serve_site.py", bat)

    def test_webserial_kermit_protocol_and_zero_legacy_ce(self):
        dusb_path = os.path.join(SITE_DIR, "dusb_evo.js")
        installer_path = os.path.join(SITE_DIR, "installer_evo.js")
        index_path = os.path.join(SITE_DIR, "index.html")
        with open(dusb_path, "r", encoding="utf-8") as f:
            dusb_src = f.read()
        with open(installer_path, "r", encoding="utf-8") as f:
            inst_src = f.read()
        with open(index_path, "r", encoding="utf-8") as f:
            html_src = f.read()

        # WebSerial TI-84 Evo VID 0x0451 / PID 0xE018 + 115200 8N1
        self.assertIn("navigator.serial", dusb_src, "dusb_evo.js must use WebSerial (navigator.serial)")
        self.assertRegex(dusb_src, r"0x0451", "dusb_evo.js must filter TI VID 0x0451")
        self.assertRegex(dusb_src, r"0x[eE]018", "dusb_evo.js must filter TI-84 Evo PID 0xE018")
        self.assertIn("115200", dusb_src, "dusb_evo.js must configure 115200 baud")
        # Kermit framing + hh01/xfr/var?name=...&type=15&memtarget=
        self.assertIn("hh01/xfr/var?name=", dusb_src, "dusb_evo.js missing Kermit hh01/xfr/var URI")
        self.assertIn("&type=15&memtarget=", dusb_src, "dusb_evo.js missing type=15&memtarget= query")
        self.assertIn("0x7e, 0x30, 0x20, 0x40", dusb_src, "dusb_evo.js missing S_INIT Kermit handshake")

        # Must NOT contain legacy CE jailbreak/wipe or legacy .8xv/PYCD/TI Connect CE in JS code
        code_only = re.sub(r"//.*", "", dusb_src + "\n" + inst_src)
        code_only = re.sub(r"/\*.*?\*/", "", code_only, flags=re.DOTALL)
        for forbidden in (
            "arTIfiCE", "AsmHook", "Inequalz", "INST.8xp", "resetMem",
            "**TI83F*", "PYCD", ".8xv", ".b84", "TI Connect CE",
        ):
            self.assertNotIn(
                forbidden, code_only,
                f"Legacy CE reference '{forbidden}' found in Evo JS code",
            )

        # index.html must point to connectevo.ti.com and FlowEvo-*-py.zip (no active .8xv/.b84 links)
        self.assertIn("https://connectevo.ti.com/", html_src)
        self.assertIn("FlowEvo-Full-py.zip", html_src)
        self.assertIn("FlowEvo-Core-py.zip", html_src)
        self.assertNotIn(".b84", html_src)

    def test_site_manifest_matches_dist_and_evo_containers(self):
        import ast

        site_manifest_path = os.path.join(SITE_DIR, "files", "manifest.json")
        dist_manifest_path = os.path.join(DIST_DIR, "manifest.json")
        self.assertTrue(os.path.isfile(site_manifest_path), f"Missing {site_manifest_path}")
        self.assertTrue(os.path.isfile(dist_manifest_path), f"Missing {dist_manifest_path}")

        with open(site_manifest_path, "r", encoding="utf-8") as f:
            site_m = json.load(f)
        with open(dist_manifest_path, "r", encoding="utf-8") as f:
            dist_m = json.load(f)
        self.assertEqual(site_m, dist_m, "site_evo/files/manifest.json differs from dist/evo/manifest.json")

        self.assertEqual(site_m.get("format"), "8xpy2+py")
        self.assertEqual(site_m.get("evo_type"), 15)
        self.assertEqual(site_m.get("max_payload_bytes"), 65535)
        tr = site_m.get("transport", {})
        self.assertEqual(tr.get("protocol"), "webserial-kermit")
        self.assertEqual(str(tr.get("usb_vendor_id")).lower(), "0x0451")
        self.assertEqual(str(tr.get("usb_product_id")).lower(), "0xe018")

        # embedded_bundle.js byte parity
        s_emb = os.path.join(SITE_DIR, "files", "embedded_bundle.js")
        d_emb = os.path.join(DIST_DIR, "embedded_bundle.js")
        self.assertTrue(os.path.isfile(s_emb) and os.path.isfile(d_emb))
        with open(s_emb, "rb") as f1, open(d_emb, "rb") as f2:
            self.assertEqual(f1.read(), f2.read(), "embedded_bundle.js differs between site_evo/files and dist/evo")

        # Verify all 12 core + pack .8xpy2 and minified .py files
        entries = list(site_m.get("core", [])) + list(site_m.get("packs", []))
        self.assertEqual(len(entries), 21, f"Expected 21 modules in manifest, got {len(entries)}")
        for entry in entries:
            varname = entry["varname"]
            # Check .8xpy2
            rel_evo = entry["file"]
            s_evo = os.path.join(SITE_DIR, "files", rel_evo)
            d_evo = os.path.join(DIST_DIR, rel_evo)
            self.assertTrue(os.path.isfile(s_evo), f"Missing {s_evo}")
            self.assertTrue(os.path.isfile(d_evo), f"Missing {d_evo}")
            with open(s_evo, "rb") as f1, open(d_evo, "rb") as f2:
                b1, b2 = f1.read(), f2.read()
            self.assertEqual(b1, b2, f"site vs dist mismatch for {rel_evo}")
            self.assertEqual(len(b1), entry["size_8xpy2"])
            self.assertEqual(b1[0], 0xBF, f"{rel_evo} must begin with CBOR indefinite map 0xBF")
            self.assertNotIn(b"PYCD\x00", b1, f"{rel_evo} must NOT contain legacy PYCD header")

            # Check minified .py (must fit 18 + len(varname) + len(src) <= 65535 Connect Evo limit)
            rel_py = entry["py_file"]
            s_py = os.path.join(SITE_DIR, "files", rel_py)
            d_py = os.path.join(DIST_DIR, rel_py)
            self.assertTrue(os.path.isfile(s_py), f"Missing {s_py}")
            self.assertTrue(os.path.isfile(d_py), f"Missing {d_py}")
            with open(s_py, "rb") as f1, open(d_py, "rb") as f2:
                p1, p2 = f1.read(), f2.read()
            self.assertEqual(p1, p2, f"site vs dist mismatch for {rel_py}")
            self.assertEqual(len(p1), entry["size_py"])
            self.assertLessEqual(
                18 + len(varname) + len(p1), 65535,
                f"Minified {rel_py} exceeds TI Connect Evo 65,535 B payload limit!",
            )
            ast.parse(p1.decode("utf-8"), filename=rel_py)

        # Verify all 4 preset ZIP bundles exist and match byte-for-byte
        for bname in ("FlowEvo-Core-py.zip", "FlowEvo-Full-py.zip", "FlowEvo-Core-8xpy2.zip", "FlowEvo-Full-8xpy2.zip"):
            s_z = os.path.join(SITE_DIR, "files", bname)
            d_z = os.path.join(DIST_DIR, bname)
            self.assertTrue(os.path.isfile(s_z), f"Missing {s_z}")
            self.assertTrue(os.path.isfile(d_z), f"Missing {d_z}")
            with open(s_z, "rb") as f1, open(d_z, "rb") as f2:
                self.assertEqual(f1.read(), f2.read(), f"ZIP bundle mismatch: {bname}")

    def test_node_cbor_checksum_and_file_protocol_button_clicks(self):
        import ast
        import zipfile

        node = shutil.which("node")
        if not node:
            self.skipTest("node not installed")

        with tempfile.TemporaryDirectory() as tmpdir:
            py_zip_out = os.path.join(tmpdir, "clicked_py.zip").replace("\\", "/")
            evo_zip_out = os.path.join(tmpdir, "clicked_evo.zip").replace("\\", "/")
            site_dir_js = SITE_DIR.replace("\\", "/")
            js_script = f"""
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const siteDir = '{site_dir_js}';
const embSrc = fs.readFileSync(path.join(siteDir, 'files', 'embedded_bundle.js'), 'utf8');
const dusbSrc = fs.readFileSync(path.join(siteDir, 'dusb_evo.js'), 'utf8');
const instSrc = fs.readFileSync(path.join(siteDir, 'installer_evo.js'), 'utf8');

// Build faithful DOM mock covering every element & button in site_evo/index.html
const elementsById = new Map();
const allElements = [];

class FakeClassList {{
  constructor(el) {{ this.el = el; this.set = new Set(); }}
  add(...cs) {{ cs.forEach(c => this.set.add(c)); }}
  remove(...cs) {{ cs.forEach(c => this.set.delete(c)); }}
  toggle(c, force) {{
    if (force === undefined) {{
      if (this.set.has(c)) {{ this.set.delete(c); return false; }}
      this.set.add(c); return true;
    }}
    if (force) this.set.add(c); else this.set.delete(c);
    return !!force;
  }}
  contains(c) {{ return this.set.has(c); }}
}}

class FakeEl {{
  constructor(tag, id = '', classes = [], dataset = {{}}) {{
    this.tagName = tag.toUpperCase();
    this.id = id;
    this.dataset = Object.assign({{}}, dataset);
    this.attrs = {{}};
    this.style = {{}};
    this.hidden = false;
    this.disabled = false;
    this.checked = false;
    this.href = '';
    this.download = '';
    this.textContent = '';
    this.innerHTML = '';
    this.listeners = {{}};
    this.children = [];
    this.classList = new FakeClassList(this);
    classes.forEach(c => this.classList.add(c));
    if (id) elementsById.set(id, this);
    allElements.push(this);
  }}
  addEventListener(ev, fn) {{
    (this.listeners[ev] = this.listeners[ev] || []).push(fn);
  }}
  setAttribute(k, v) {{ this.attrs[k] = String(v); }}
  getAttribute(k) {{ return this.attrs[k]; }}
  querySelector(sel) {{
    if (sel === '.num') return this._numEl || null;
    if (sel === '.evo-scr-bar span:last-child') return this._barSpan || null;
    return null;
  }}
  click() {{
    if (this.disabled) throw new Error('Attempted to click disabled element #' + this.id);
    if (this.tagName === 'A' && this.href && this.download) {{
      downloadedFiles[this.download] = blobRegistry.get(this.href);
    }}
    const fns = this.listeners.click || [];
    for (const fn of fns) fn({{ target: this, preventDefault() {{}} }});
  }}
  appendChild(ch) {{ this.children.push(ch); return ch; }}
  remove() {{}}
}}

const ids = [
  'version-tag', 'hero-theme-toggle', 'hero-screen', 'packs', 'pk-state',
  'pk-select-all', 'pk-core-only', 'manifest-source', 'core-list', 'pack-grid',
  'archive-used-label', 'archive-pct', 'archive-bar', 'ram-used-label', 'ram-pct',
  'ram-bar', 'selected-summary', 'installer', 'no-usb', 'win-note',
  'btn-connect', 'btn-disconnect', 'st-connect', 'opt-archive', 'btn-install',
  'progress', 'bar', 'st-install', 'file-progress-list', 'btn-finished',
  'st-finish', 'download-panel', 'btn-dl-py-zip', 'btn-dl-evo-zip',
  'st-download', 'dl-full', 'dl-core',
];
ids.forEach(id => new FakeEl(id.startsWith('btn-') || id.startsWith('pk-') ? 'button' : 'div', id));
elementsById.get('hero-screen')._barSpan = new FakeEl('span');
elementsById.get('no-usb').hidden = true;
elementsById.get('win-note').hidden = true;
elementsById.get('btn-finished').hidden = false;

const packButtons = ['series', 'vectors', 'diffeq', 'stats'].map(pk => {{
  const b = new FakeEl('button', '', ['addon'], {{ pack: pk }});
  b.setAttribute('aria-pressed', 'true');
  return b;
}});
const packMeta = {{}};
['series', 'vectors', 'diffeq', 'stats'].forEach(pk => {{
  packMeta[pk] = new FakeEl('span', '', ['addon-meta'], {{ packMeta: pk }});
}});
const stepEls = ['connect', 'install', 'finish'].map((name, i) => {{
  const li = new FakeEl('li', '', ['step'], {{ step: name, n: String(i + 1) }});
  li._numEl = new FakeEl('span', '', ['num']);
  return li;
}});

const blobRegistry = new Map();
const downloadedFiles = {{}};
let blobSeq = 0;
let fetchCalls = 0;

class FakeBlob {{
  constructor(parts, opts) {{
    this.bytes = Buffer.concat(parts.map(p => Buffer.from(p)));
    this.type = (opts && opts.type) || '';
  }}
}}

const ctx = {{
  console,
  Uint8Array, Uint16Array, Uint32Array, Int32Array, DataView, ArrayBuffer,
  TextEncoder, TextDecoder, Buffer, Promise, Set, Map, Math, Date, JSON,
  Error, TypeError, Number, String, Boolean, Array, Object, RegExp,
  setTimeout, clearTimeout,
  atob: s => Buffer.from(s, 'base64').toString('binary'),
  btoa: s => Buffer.from(s, 'binary').toString('base64'),
  Blob: FakeBlob,
  URL: {{
    createObjectURL(blob) {{ const u = 'blob:fake/' + (++blobSeq); blobRegistry.set(u, blob.bytes); return u; }},
    revokeObjectURL() {{}},
  }},
  // Simulate REAL Chrome opening site_evo/index.html over file://
  location: {{ protocol: 'file:', href: 'file:///Z:/flow-evo/site_evo/index.html' }},
  isSecureContext: false,
  navigator: {{ userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0.0.0' }},
  fetch: async () => {{ fetchCalls++; throw new TypeError('Failed to fetch (file:// CORS)'); }},
  addEventListener() {{}},
  document: {{
    body: new FakeEl('body'),
    getElementById: id => elementsById.get(id) || null,
    createElement: tag => new FakeEl(tag),
    querySelector: sel => {{
      let m = sel.match(/^\\.step\\[data-step="([^"]+)"\\]$/);
      if (m) return stepEls.find(e => e.dataset.step === m[1]) || null;
      m = sel.match(/^\\[data-pack-meta="([^"]+)"\\]$/);
      if (m) return packMeta[m[1]] || null;
      return null;
    }},
    querySelectorAll: sel => {{
      if (sel === '#pack-grid .addon') return packButtons;
      if (sel === '.step') return stepEls;
      return [];
    }},
  }},
}};
ctx.window = ctx;
ctx.globalThis = ctx;
vm.createContext(ctx);

// Execute in exact <script> order from site_evo/index.html
vm.runInContext(embSrc, ctx, {{ filename: 'embedded_bundle.js' }});
vm.runInContext(dusbSrc, ctx, {{ filename: 'dusb_evo.js' }});
vm.runInContext(instSrc, ctx, {{ filename: 'installer_evo.js' }});

(async () => {{
  await new Promise(r => setTimeout(r, 20));
  const usb = ctx.FlowEvoUsb;

  // 1. Verify EVO_FORMAT_SPEC Section 6.1 109-byte pyscript CBOR vector + checksum + Kermit round-trip
  const vec = usb.buildEvoPythonFile('PYSCRIPT', 'print(42)\\n');
  if (vec.length !== 111) throw new Error('Expected 111 B for pyscript .8xpy2, got ' + vec.length);
  if (!usb.verifyEvoChecksum(vec)) throw new Error('pyscript checksum failed');
  const urlTok = usb.urlEncodeEvoName(usb.encodeEvoName('PYSCRIPT', {{ nullTerminate: false }}));
  if (urlTok !== '%EE%A0%8F%EE%A0%98%EE%A0%92%EE%A0%82%EE%A0%91%EE%A0%88%EE%A0%8F%EE%A0%93') {{
    throw new Error('Unexpected PYSCRIPT URL token encoding: ' + urlTok);
  }}
  const sample256 = new Uint8Array(256);
  for (let i = 0; i < 256; i++) sample256[i] = i;
  const sess = usb.defaultSession();
  const encChunks = usb.kermitEncodeChunks(sample256, sess);
  const decParts = encChunks.map(ch => usb.kermitDecodeData(ch.encoded, sess));
  const decAll = Buffer.concat(decParts.map(p => Buffer.from(p)));
  if (!decAll.equals(Buffer.from(sample256))) throw new Error('Kermit 256-byte encode/decode round-trip failed');
  const kp = usb.buildKermitPacket(3, 'D', encChunks[0].encoded, sess.checkType);
  const kparsed = usb.parseKermitPacket(kp, sess.checkType);
  if (!kparsed || kparsed.type !== 'D' || kparsed.seq !== 3) throw new Error('Kermit packet build/parse mismatch');

  // 2. Parse ALL 12 real site_evo/files/8xpy2/*.8xpy2 containers and match minified py/*.py
  const manifest = ctx.FLOWEVO_BUNDLE_DATA.manifest;
  const mods = [...manifest.core, ...manifest.packs];
  if (mods.length !== 21) throw new Error('Expected 21 modules in FLOWEVO_BUNDLE_DATA.manifest');
  for (const mod of mods) {{
    const evoBytes = fs.readFileSync(path.join(siteDir, 'files', mod.file));
    const pyBytes = fs.readFileSync(path.join(siteDir, 'files', mod.py_file));
    const parsed = usb.parseEvoFile(evoBytes);
    if (parsed.type !== 15) throw new Error(mod.varname + ': expected type 15, got ' + parsed.type);
    if (parsed.name !== mod.varname) throw new Error(mod.varname + ': name mismatch ' + parsed.name);
    if (typeof parsed.source !== 'string' || !Buffer.from(parsed.source, 'utf8').equals(pyBytes)) {{
      throw new Error(mod.varname + ': .8xpy2 parsed.source != py/*.py');
    }}
  }}

  // 3. Click #hero-theme-toggle
  const heroToggle = elementsById.get('hero-theme-toggle');
  const heroScreen = elementsById.get('hero-screen');
  heroToggle.click();
  if (!heroScreen.classList.contains('night')) throw new Error('Preview Night toggle failed');
  heroToggle.click();
  if (heroScreen.classList.contains('night')) throw new Error('Preview Paper toggle failed');

  // 4. Toggle all 4 pack buttons, then #pk-core-only, then #pk-select-all
  for (const btn of packButtons) {{
    btn.click();
    if (btn.getAttribute('aria-pressed') !== 'false') throw new Error('Pack toggle off failed: ' + btn.dataset.pack);
    btn.click();
    if (btn.getAttribute('aria-pressed') !== 'true') throw new Error('Pack toggle on failed: ' + btn.dataset.pack);
  }}
  elementsById.get('pk-core-only').click();
  if (!elementsById.get('selected-summary').textContent.includes('17')) {{
    throw new Error('Core only failed: ' + elementsById.get('selected-summary').textContent);
  }}
  elementsById.get('pk-select-all').click();
  if (!elementsById.get('selected-summary').textContent.includes('21')) {{
    throw new Error('Select all failed: ' + elementsById.get('selected-summary').textContent);
  }}

  // 5. Click #btn-connect on file:// — MUST NOT be disabled, MUST give actionable localhost/connectevo message
  const btnConnect = elementsById.get('btn-connect');
  if (btnConnect.disabled) throw new Error('#btn-connect must NOT be disabled on file://');
  btnConnect.click();
  await new Promise(r => setTimeout(r, 20));
  const stConnect = elementsById.get('st-connect').innerHTML;
  if (!stConnect.includes('serve_site.bat') && !stConnect.includes('127.0.0.1')) {{
    throw new Error('#btn-connect on file:// gave unhelpful message: ' + stConnect);
  }}
  if (stConnect.includes('Firefox and Safari do not implement')) {{
    throw new Error('#btn-connect on file:// falsely blamed Firefox/Safari: ' + stConnect);
  }}

  // 6. Click BOTH offline Download buttons on file:// (ZERO fetch() calls!)
  elementsById.get('btn-dl-py-zip').click();
  await new Promise(r => setTimeout(r, 60));
  elementsById.get('btn-dl-evo-zip').click();
  await new Promise(r => setTimeout(r, 60));

  if (fetchCalls !== 0) throw new Error('Expected 0 fetch() calls on file://, saw ' + fetchCalls);
  const pyKey = Object.keys(downloadedFiles).find(k => k.endsWith('-py.zip'));
  const evoKey = Object.keys(downloadedFiles).find(k => k.endsWith('-8xpy2.zip'));
  if (!pyKey || !downloadedFiles[pyKey]) throw new Error('btn-dl-py-zip did not generate ZIP: ' + Object.keys(downloadedFiles));
  if (!evoKey || !downloadedFiles[evoKey]) throw new Error('btn-dl-evo-zip did not generate ZIP: ' + Object.keys(downloadedFiles));
  fs.writeFileSync('{py_zip_out}', downloadedFiles[pyKey]);
  fs.writeFileSync('{evo_zip_out}', downloadedFiles[evoKey]);

  // 7. Click #btn-finished
  elementsById.get('btn-finished').click();
  if (!elementsById.get('st-finish').innerHTML.includes('FlowEvo')) {{
    throw new Error('#btn-finished did not update #st-finish');
  }}

  console.log('FILE_VM_OK:' + pyKey + ':' + evoKey);
}})().catch(err => {{ console.error(err); process.exit(1); }});
"""
            proc = subprocess.run([node, "-e", js_script], text=True, capture_output=True)
            self.assertEqual(
                proc.returncode, 0,
                f"Node file:// button-click & CBOR test failed:\n{proc.stderr}\n{proc.stdout}",
            )
            self.assertIn("FILE_VM_OK:", proc.stdout)

            # Verify BOTH offline browser-built ZIPs with Python's zipfile + ast.parse
            with zipfile.ZipFile(py_zip_out, "r") as zf:
                names = zf.namelist()
                self.assertEqual(len(names), 21, f"Expected 21 .py files in clicked ZIP, got {names}")
                for nm in names:
                    self.assertTrue(nm.endswith(".py"))
                    src = zf.read(nm).decode("utf-8")
                    ast.parse(src, filename=nm)
                    self.assertLessEqual(18 + len(nm[:-3]) + len(src.encode("utf-8")), 65535)

            with zipfile.ZipFile(evo_zip_out, "r") as zf:
                names = zf.namelist()
                self.assertEqual(len(names), 21, f"Expected 21 .8xpy2 files in clicked ZIP, got {names}")
                for nm in names:
                    self.assertTrue(nm.endswith(".8xpy2"))
                    raw = zf.read(nm)
                    self.assertEqual(raw[0], 0xBF)

    def test_serve_site_http_and_real_headless_browser_dom(self):
        import threading
        import urllib.request

        tools_evo_dir = os.path.join(REPO_ROOT, "tools", "evo")
        if tools_evo_dir not in sys.path:
            sys.path.insert(0, tools_evo_dir)
        import serve_site

        server = serve_site.create_server(site_dir=SITE_DIR, host="127.0.0.1", port=0, quiet=True)
        port = server.server_address[1]
        th = threading.Thread(target=server.serve_forever, daemon=True)
        th.start()
        try:
            # Verify localhost HTTP serving of every critical site_evo asset
            for rel, needle in (
                ("/", b"FlowEvo"),
                ("/dusb_evo.js", b"FlowEvoUsb"),
                ("/installer_evo.js", b"FlowEvoInstaller"),
                ("/files/manifest.json", b"webserial-kermit"),
                ("/files/embedded_bundle.js", b"FLOWEVO_BUNDLE_DATA"),
            ):
                with urllib.request.urlopen(f"http://127.0.0.1:{port}{rel}", timeout=5) as resp:
                    self.assertEqual(resp.status, 200)
                    body = resp.read()
                    self.assertIn(needle, body, f"Missing expected content in {rel}")

            # Run real headless Chrome/Edge DOM check on BOTH file:// and http://127.0.0.1
            browser = None
            for cand in (
                os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Google", "Chrome", "Application", "chrome.exe"),
                os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), "Microsoft", "Edge", "Application", "msedge.exe"),
                shutil.which("chrome"),
                shutil.which("msedge"),
                shutil.which("chromium"),
            ):
                if cand and os.path.isfile(cand):
                    browser = cand
                    break

            if browser:
                file_url = "file:///" + os.path.join(SITE_DIR, "index.html").replace("\\", "/")
                http_url = f"http://127.0.0.1:{port}/index.html"
                for label, url in (("file://", file_url), ("localhost", http_url)):
                    proc = subprocess.run(
                        [
                            browser, "--headless=new", "--disable-gpu", "--no-sandbox",
                            "--virtual-time-budget=2500", "--dump-dom", url,
                        ],
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        capture_output=True,
                        timeout=25,
                    )
                    self.assertEqual(
                        proc.returncode, 0,
                        f"Headless browser failed on {label} ({url}): {proc.stderr[:400]}",
                    )
                    dom = proc.stdout
                    # Live JS must have executed and populated sizes & button states!
                    self.assertIn("KB</span>", dom, f"{label}: JS did not render module sizes into #core-list")
                    self.assertIn("21 modules selected", dom, f"{label}: JS did not update #selected-summary")
                    self.assertNotIn('id="archive-used-label">&mdash;<', dom, f"{label}: archive label not populated")
                    # #btn-connect MUST remain enabled even on file://
                    m_btn = re.search(r"""<button\b[^>]*\bid="btn-connect"[^>]*>""", dom)
                    self.assertIsNotNone(m_btn, f"{label}: missing #btn-connect in dumped DOM")
                    self.assertNotIn("disabled", m_btn.group(0), f"{label}: #btn-connect was disabled!")
        finally:
            server.shutdown()
            server.server_close()

    def test_flowevo_documentation(self):
        with open(FLOWEVO_MD, "r", encoding="utf-8") as f:
            doc = f.read()

        self.assertGreater(len(doc), 1000, "FLOWEVO.md seems unexpectedly short")
        for expected in (
            "TI-84 Evo",
            "connectevo.ti.com",
            "8xpy2",
            "65,535",
            "WebSerial",
            "Kermit",
            "serve_site.bat",
            "tools/evo/serve_site.py",
            "ti_plotlib",
            "sim/evo_sim.py",
            "tools/evo/build_evo.py",
            "site_evo",
            "test_cas_and_steps.py",
            "test_ui_and_web.py",
        ):
            self.assertIn(expected, doc, f"FLOWEVO.md should document '{expected}'")


def _parse_args(argv):
    global SCREENSHOT_DIR
    kept = [argv[0]]
    i = 1
    while i < len(argv):
        if argv[i] == "--screenshots-dir" and i + 1 < len(argv):
            SCREENSHOT_DIR = argv[i + 1]
            i += 2
        elif argv[i].startswith("--screenshots-dir="):
            SCREENSHOT_DIR = argv[i].split("=", 1)[1]
            i += 1
        else:
            kept.append(argv[i])
            i += 1
    return kept


if __name__ == "__main__":
    sys.argv = _parse_args(sys.argv)
    unittest.main(verbosity=2)
