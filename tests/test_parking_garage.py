#!/usr/bin/env python3
"""
Modular Unit & Plugin Architecture Tests for CaseStudyApp.
"""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from case_study_app import CaseStudyApp, create_default_app
from case_studies.case_study_1_parking_garage import (
    PUPParkingGarage,
    ParkingGarageModule,
    normalize_plate,
)
from core.base_module import CaseStudyModule
from core.registry import ModuleRegistry
from core.structures.array_stack import (
    MAX_CAPACITY,
    ArrayStack,
    StackOverflowError,
    StackUnderflowError,
)


class _MockCaseStudy2Module(CaseStudyModule):
    """Minimal mock Case Study 2 plugin to prove plug-and-play extensibility."""

    module_id = "cs2_mock_queue"
    title = "Case Study 2: Queue (Mock)"
    short_title = "2. Queue Garage"
    topic = "Queue (FIFO) • Mock"
    description = "Mock module verifying plug-and-play module registration."

    def __init__(self) -> None:
        self.reset_called = False

    def get_service(self) -> dict:
        return {"items": []}

    def build_view(self, parent: Any) -> Any:
        return {"parent": parent, "view": "mock_queue_view"}

    def run_cli(self) -> None:
        pass

    def reset(self) -> None:
        self.reset_called = True


class TestArrayStackADT(unittest.TestCase):
    def test_lifo_push_pop_and_bounds(self) -> None:
        stack = ArrayStack(3)
        self.assertTrue(stack.is_empty())
        self.assertFalse(stack.is_full())
        self.assertEqual(stack.top_index, -1)
        self.assertEqual(stack.available_slots(), 3)

        with self.assertRaises(StackUnderflowError):
            stack.pop()
        with self.assertRaises(StackUnderflowError):
            stack.peek()

        stack.push("C1")
        stack.push("C2")
        stack.push("C3")
        self.assertTrue(stack.is_full())
        self.assertEqual(stack.size(), 3)
        self.assertEqual(stack.available_slots(), 0)
        self.assertEqual(stack.peek(), "C3")

        with self.assertRaises(StackOverflowError):
            stack.push("C4")

        self.assertEqual(stack.pop(), "C3")
        self.assertEqual(stack.pop(), "C2")
        self.assertEqual(stack.pop(), "C1")
        self.assertTrue(stack.is_empty())


class TestPUPParkingGarageScenarios(unittest.TestCase):
    def test_lecture_scenario_1_c1_to_c6_then_c3_departs(self) -> None:
        g = PUPParkingGarage(MAX_CAPACITY)
        results = g.load_lecture_sample()
        self.assertEqual(len(results), 6)
        self.assertTrue(all(r.success for r in results))
        self.assertEqual(g.garage_stack.size(), 6)
        self.assertEqual(g.garage_stack.available_slots(), 4)

        res_dep = g.process_transaction("C3", "d")
        self.assertTrue(res_dep.success)
        self.assertEqual(g.garage_stack.size(), 5)
        self.assertEqual(g.garage_stack.available_slots(), 5)
        self.assertEqual(
            g.garage_stack.snapshot_bottom_to_top(),
            ["C1", "C2", "C4", "C5", "C6"],
        )

        # Verify UI helpers reflect exact stack order & statuses
        slots_top_first = g.get_stack_slots(top_first=True)
        self.assertEqual(len(slots_top_first), 10)
        self.assertEqual(slots_top_first[0][0], 10)
        self.assertIsNone(slots_top_first[0][1])
        self.assertEqual(slots_top_first[5][0], 5)
        self.assertEqual(slots_top_first[5][1], "C6")
        self.assertEqual(slots_top_first[9][0], 1)
        self.assertEqual(slots_top_first[9][1], "C1")

        records_map = {rec.plate_number: (rec, slot) for rec, slot in g.get_all_records()}
        self.assertEqual(records_map["C3"][0].departures, 1)
        self.assertIsNone(records_map["C3"][1])
        self.assertEqual(records_map["C6"][0].arrivals, 2)
        self.assertEqual(records_map["C6"][1], 5)

    def test_lecture_scenario_2_full_10_cars_overflow_and_bottom_departure(self) -> None:
        g = PUPParkingGarage(MAX_CAPACITY)
        for i in range(1, 11):
            self.assertTrue(g.process_transaction(f"C{i}", "a").success)

        r_overflow = g.process_transaction("C11", "a")
        self.assertFalse(r_overflow.success)
        self.assertIn("FULL", r_overflow.headline.upper())
        self.assertNotIn("C11", g.records)

        r_c1 = g.process_transaction("C1", "d")
        self.assertTrue(r_c1.success)
        self.assertEqual(g.garage_stack.size(), 9)
        self.assertEqual(g.garage_stack.available_slots(), 1)

        r_c11 = g.process_transaction("C11", "a")
        self.assertTrue(r_c11.success)
        self.assertEqual(g.garage_stack.peek(), "C11")

    def test_edge_cases(self) -> None:
        g = PUPParkingGarage(MAX_CAPACITY)
        self.assertFalse(g.process_transaction("ABC-123", "d").success)
        self.assertFalse(g.process_transaction("   ", "a").success)
        self.assertFalse(g.process_transaction("ABC-123", "x").success)
        self.assertEqual(normalize_plate("  abc   1234 "), "ABC 1234")


class TestModularPluginArchitecture(unittest.TestCase):
    def test_registry_ordering_and_duplicate_guard(self) -> None:
        reg = ModuleRegistry()
        cs1 = ParkingGarageModule()
        cs2 = _MockCaseStudy2Module()

        reg.register(cs1)
        reg.register(cs2)

        self.assertEqual(len(reg), 2)
        self.assertIn("cs1_parking_garage", reg)
        self.assertEqual([m.module_id for m in reg.get_all()], ["cs1_parking_garage", "cs2_mock_queue"])
        self.assertIs(reg.get("cs2_mock_queue"), cs2)

        with self.assertRaises(ValueError):
            reg.register(ParkingGarageModule())
        with self.assertRaises(KeyError):
            reg.get("non_existent")

    def test_app_registers_multiple_modules_without_ui(self) -> None:
        app: CaseStudyApp = create_default_app()
        mock_cs2 = _MockCaseStudy2Module()
        app.register_module(mock_cs2)

        modules = app.registry.get_all()
        self.assertEqual(
            [m.module_id for m in modules],
            ["cs1_parking_garage", "cs2_queue_garage", "cs2_mock_queue"],
        )
        self.assertIsInstance(app.registry.get("cs1_parking_garage").get_service(), PUPParkingGarage)

    def test_cs1_build_view_mounts_parking_garage_view(self) -> None:
        import tkinter as tk
        from ui.views.parking_garage_view import ParkingGarageView

        try:
            root = tk.Tk()
            root.withdraw()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")

        try:
            module = ParkingGarageModule()
            view = module.build_view(root)
            self.assertIsInstance(view, ParkingGarageView)
            self.assertIsInstance(view, tk.Frame)
        finally:
            root.destroy()

    def test_backend_imports_never_pull_tkinter(self) -> None:
        code = (
            "import sys; "
            "import core.base_module, core.registry, core.structures.array_stack, "
            "core.structures.array_queue, case_studies.case_study_1_parking_garage, "
            "case_studies.case_study_2_queue; "
            "assert 'tkinter' not in sys.modules, 'tkinter leaked into backend!'; "
            "print('OK')"
        )
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(_REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)
        self.assertEqual(proc.stdout.strip(), "OK")


class TestTkinterUI(unittest.TestCase):
    """Verifies MainAppWindow and ParkingGarageView against PLAN_FOR_THE_UI.md QA checklist."""

    def _create_window(self) -> Any:
        import tkinter as tk
        from ui.main_window import MainAppWindow

        try:
            app = create_default_app()
            window = MainAppWindow(registry=app.registry, title="Test CaseStudyApp")
            window.withdraw()
            window.update_idletasks()
            return window
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")

    def test_main_window_switches_modules_and_mounts_views(self) -> None:
        import tkinter as tk
        from ui.main_window import MainAppWindow
        from ui.views.parking_garage_view import ParkingGarageView

        class _TkMockModule(CaseStudyModule):
            module_id = "cs2_tk_mock"
            title = "Case Study 2: Queue"
            short_title = "2. Queue"
            topic = "Queue (FIFO)"
            description = "Mock Queue view"

            def get_service(self) -> Any:
                return None

            def build_view(self, parent: tk.Widget) -> tk.Frame:
                return tk.Frame(parent)

            def run_cli(self) -> None:
                pass

            def reset(self) -> None:
                pass

        try:
            reg = ModuleRegistry()
            reg.register(ParkingGarageModule())
            reg.register(_TkMockModule())
            window = MainAppWindow(registry=reg)
            window.withdraw()
            window.update_idletasks()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")

        try:
            self.assertEqual(window.active_module_id, "cs1_parking_garage")
            self.assertIsInstance(window.active_frame, ParkingGarageView)

            window.select_module("cs2_tk_mock")
            window.update_idletasks()
            self.assertEqual(window.active_module_id, "cs2_tk_mock")
            self.assertIsInstance(window.active_frame, tk.Frame)
            self.assertNotIsInstance(window.active_frame, ParkingGarageView)

            window.select_module("cs1_parking_garage")
            window.update_idletasks()
            self.assertIsInstance(window.active_frame, ParkingGarageView)
        finally:
            window.destroy()

    def test_visual_qa_checklist_scenarios_in_view(self) -> None:
        import tkinter as tk
        from ui.views.parking_garage_view import ParkingGarageView

        window = self._create_window()
        try:
            view = window.active_frame
            self.assertIsInstance(view, ParkingGarageView)
            assert isinstance(view, ParkingGarageView)

            # 1. Empty garage departure -> feedback, no crash
            view.plate_var.set("ABC-123")
            view.on_depart()
            self.assertIn("EMPTY", view.headline_label.cget("text").upper())

            # 2. Blank / whitespace input -> validation error
            view.plate_var.set("   ")
            view.on_arrive()
            self.assertIn("ERROR", view.headline_label.cget("text").upper())

            # 3. Duplicate arrival -> rejected, counter stays 1
            view.plate_var.set("C1")
            view.on_arrive()
            view.plate_var.set("c1")
            view.on_arrive()
            self.assertIn("ALREADY", view.headline_label.cget("text").upper())
            self.assertEqual(view.service.records["C1"].arrivals, 1)

            # 4. C1..C6 then C3 departs -> C6,C5,C4 A=2,D=1; C3 departed; 5/10 occupied
            view.on_load_sample()
            view.plate_var.set("C3")
            view.on_depart()
            self.assertTrue(view._animating)
            self.assertEqual(view.status_tag_label.cget("text"), "ANIMATING")
            # Step halfway through departure animation to verify temp_stack holds blockers
            view._step_animation()
            view._step_animation()
            self.assertGreater(len(view._display_temp), 0)
            view.skip_animation()
            self.assertFalse(view._animating)
            self.assertEqual(view._display_temp, [])
            self.assertEqual(view.status_tag_label.cget("text"), "OK")
            self.assertEqual(view.occupied_badge.cget("text"), "Occupied: 5/10")
            self.assertEqual(view.available_badge.cget("text"), "Available: 5")

            rows = {
                view.counters_tree.item(iid, "values")[0]: view.counters_tree.item(iid, "values")
                for iid in view.counters_tree.get_children()
            }
            self.assertEqual(rows["C3"][3], "Departed Garage")
            self.assertEqual(int(rows["C6"][1]), 2)
            self.assertEqual(int(rows["C6"][2]), 1)

            # Table click auto-fills plate input
            first_iid = view.counters_tree.get_children()[0]
            view.counters_tree.selection_set(first_iid)
            view._on_table_select(None)  # type: ignore[arg-type]
            self.assertEqual(view.plate_var.get(), str(view.counters_tree.item(first_iid, "values")[0]))

            # 5. 10/10 full garage overflow -> rejected, no counter row added
            view.on_reset()
            view.animate_var.set(False)
            for i in range(1, 11):
                view.plate_var.set(f"C{i}")
                view.on_arrive()
            self.assertEqual(view.occupied_badge.cget("text"), "Occupied: 10/10")

            view.plate_var.set("C11")
            view.on_arrive()
            self.assertIn("THE PARKING GARAGE IS FULL!", view.headline_label.cget("text"))
            self.assertEqual(len(view.counters_tree.get_children()), 10)

            # 6. Bottom car C1 departs when full -> 9/10 occupied, 1 available
            view.plate_var.set("C1")
            view.on_depart()
            self.assertEqual(view.occupied_badge.cget("text"), "Occupied: 9/10")
            self.assertEqual(view.available_badge.cget("text"), "Available: 1")

            # Reset clears table and badges
            view.on_reset()
            self.assertEqual(view.occupied_badge.cget("text"), "Occupied: 0/10")
            self.assertEqual(len(view.counters_tree.get_children()), 0)

            # Verify sidebar footer lists both students
            footer_labels = [
                w.cget("text")
                for w in window.sidebar.winfo_children()
                if isinstance(w, tk.Frame)
                for w in w.winfo_children()
                if isinstance(w, tk.Label)
            ]
            self.assertTrue(any("Peñaflor & Reyes" in txt for txt in footer_labels))

            # Verify bracketed plate animates cleanly via structured ManeuverEvent
            view.on_reset()
            view.animate_var.set(True)
            view.plate_var.set("[B1]")
            view.on_arrive()
            self.assertTrue(view._animating)
            view.skip_animation()
            self.assertEqual(view.occupied_badge.cget("text"), "Occupied: 1/10")
            view.plate_var.set("[B1]")
            view.on_depart()
            self.assertTrue(view._animating)
            view.skip_animation()
            self.assertEqual(view.occupied_badge.cget("text"), "Occupied: 0/10")

            # Verify RoundedBadge reuses cached font instance across text updates
            cached_font = view.occupied_badge._tk_font
            view.occupied_badge.configure(text="Occupied: 9/10")
            self.assertIs(view.occupied_badge._tk_font, cached_font)

            # Card 2 Reference modal opens cleanly
            window._open_card2_reference()
            window.update_idletasks()
            self.assertIsNotNone(window._ref_dialog)
            self.assertTrue(window._ref_dialog.winfo_exists())
            window._ref_dialog.destroy()
        finally:
            window.destroy()

    def test_ui_never_accesses_private_stack_internals(self) -> None:
        ui_dir = _REPO_ROOT / "ui"
        for py_file in ui_dir.rglob("*.py"):
            content = py_file.read_text(encoding="utf-8")
            self.assertNotIn("._data", content, msg=f"Private _data access in {py_file}")
            self.assertNotIn("._top", content, msg=f"Private _top access in {py_file}")
            self.assertNotIn("._front", content, msg=f"Private _front access in {py_file}")
            self.assertNotIn("._rear", content, msg=f"Private _rear access in {py_file}")
            self.assertNotIn("._count", content, msg=f"Private _count access in {py_file}")

    def test_rounded_buttons_and_polygon_fallback_work(self) -> None:
        import tkinter as tk
        import ui.widgets as ui_widgets
        from ui.views.parking_garage_view import ParkingGarageView

        window = self._create_window()
        try:
            view = window.active_frame
            assert isinstance(view, ParkingGarageView)
            window.update()

            # Simulate real mouse press+release on RoundedButton widgets
            self.assertGreater(view.arrive_btn.winfo_reqwidth(), 40)
            view.plate_var.set("RND-01")
            bx = view.arrive_btn.winfo_width() // 2
            by = view.arrive_btn.winfo_height() // 2
            view.arrive_btn._on_press(tk.Event())
            release_evt = tk.Event()
            release_evt.x = bx
            release_evt.y = by
            view.arrive_btn._on_release(release_evt)
            view.skip_animation()
            self.assertEqual(view.occupied_badge.cget("text"), "Occupied: 1/10")

            # Verify pure-Tkinter polygon fallback path (without Pillow)
            orig_has_pil = ui_widgets._HAS_PIL
            try:
                ui_widgets._HAS_PIL = False
                items = ui_widgets.draw_rounded_rect(
                    view.canvas, 10, 10, 110, 50, radius=10, fill="#FFFFFF", outline="#000000", width=1
                )
                self.assertEqual(len(items), 1)
            finally:
                ui_widgets._HAS_PIL = orig_has_pil

            # Verify buttons keep full requested width and unclipped text when windowed
            window.deiconify()
            for geo in ("1360x840", "1140x680"):
                window.geometry(geo)
                window.update()
                for btn in (
                    view.arrive_btn,
                    view.depart_btn,
                    view.sample_btn,
                    view.reset_btn,
                    view.skip_anim_btn,
                ):
                    bw, bh = btn.winfo_width(), btn.winfo_height()
                    self.assertGreaterEqual(bw, btn.winfo_reqwidth())
                    self.assertGreaterEqual(bh, btn.winfo_reqheight())
                    text_items = [i for i in btn.find_all() if btn.type(i) == "text"]
                    self.assertEqual(len(text_items), 1)
                    tb = btn.bbox(text_items[0])
                    self.assertIsNotNone(tb)
                    assert tb is not None
                    self.assertGreaterEqual(tb[0], 2)
                    self.assertLessEqual(tb[2], bw - 2)

                # Verify Street Clear sign box stays inside white road shoulder lines with >= 8px inner padding
                view._redraw_canvas()
                sign_coords = view.canvas.coords("street_sign_box")
                sign_tb = view.canvas.bbox("street_sign_text")
                self.assertEqual(len(sign_coords), 4)
                self.assertIsNotNone(sign_tb)
                assert sign_tb is not None
                bx0, by0, bx1, by1 = sign_coords
                self.assertGreaterEqual(sign_tb[0] - bx0, 8)
                self.assertGreaterEqual(bx1 - sign_tb[2], 8)
                self.assertGreaterEqual(sign_tb[1] - by0, 8)
                self.assertGreaterEqual(by1 - sign_tb[3], 8)
                cw = view.canvas.winfo_width()
                garage_w = int((cw - 40) * 0.65)
                street_w = (cw - 40) - garage_w
                sx0 = 14 + garage_w + 12
                sx1 = sx0 + street_w
                curb_w = max(5.0, min(8.0, street_w * 0.06))
                shoulder_pad = curb_w + max(4.0, curb_w * 0.65)
                self.assertGreater(bx0, sx0 + shoulder_pad)
                self.assertLess(bx1, sx1 - shoulder_pad)
        finally:
            window.destroy()

    def test_reference_covers_both_cases_and_vector_car_street_have_no_images(self) -> None:
        import tkinter as tk
        from tkinter import ttk
        import ui.widgets as ui_widgets
        from case_studies.case_study_1_parking_garage import (
            CARD2_QUEUE_REFERENCE_TEXT,
            CASE_STUDIES_REFERENCE_TEXT,
        )

        # Reference contains both Case Study 1 (STACK / LIFO) and Case Study 2 (QUEUE / FIFO)
        self.assertEqual(CARD2_QUEUE_REFERENCE_TEXT, CASE_STUDIES_REFERENCE_TEXT)
        self.assertIn("CASE STUDY 1", CASE_STUDIES_REFERENCE_TEXT.upper())
        self.assertIn("STACK", CASE_STUDIES_REFERENCE_TEXT.upper())
        self.assertIn("LIFO", CASE_STUDIES_REFERENCE_TEXT.upper())
        self.assertIn("CASE STUDY 2", CASE_STUDIES_REFERENCE_TEXT.upper())
        self.assertIn("QUEUE", CASE_STUDIES_REFERENCE_TEXT.upper())
        self.assertIn("FIFO", CASE_STUDIES_REFERENCE_TEXT.upper())

        window = self._create_window()
        try:
            # Verify reference dialog opens cleanly with scrollable Text + Scrollbar
            window._open_card2_reference()
            window.update_idletasks()
            dlg = window._ref_dialog
            self.assertIsNotNone(dlg)
            assert dlg is not None
            texts = [w for w in dlg.winfo_children() for w in w.winfo_children()]
            found_text = False
            found_scroll = False
            stack_walk = [dlg]
            while stack_walk:
                node = stack_walk.pop()
                if isinstance(node, tk.Text):
                    found_text = True
                    content = node.get("1.0", "end")
                    self.assertIn("CASE STUDY 1", content.upper())
                    self.assertIn("CASE STUDY 2", content.upper())
                elif isinstance(node, ttk.Scrollbar):
                    found_scroll = True
                stack_walk.extend(node.winfo_children())
            self.assertTrue(found_text)
            self.assertTrue(found_scroll)
            dlg.destroy()

            # Verify pure Canvas vector car & street shapes produce zero "image" items
            test_canvas = tk.Canvas(window, width=420, height=520)
            for args in (
                (20, 20, 260, 56, "C1", "A:1 D:0", "right"),
                (20, 70, 260, 106, "C2", "A:1 D:0", "left"),
                (20, 120, 115, 148, "C3", "HOLD", "right"),
            ):
                items = ui_widgets.draw_car_shape(
                    test_canvas, args[0], args[1], args[2], args[3],
                    plate=args[4], meta=args[5], facing=args[6],
                )
                self.assertGreaterEqual(len(items), 8)
                self.assertFalse(any(test_canvas.type(i) == "image" for i in items))

            for mode in ("stack", "queue"):
                for road_w in (110, 145, 210):
                    test_canvas.delete("all")
                    road_items = ui_widgets.draw_street_road(
                        test_canvas, 20, 20, 20 + road_w, 460, mode=mode
                    )
                    self.assertGreaterEqual(len(road_items), 10)
                    self.assertFalse(any(test_canvas.type(i) == "image" for i in road_items))
                    cw_items = test_canvas.find_withtag("street_crosswalk")
                    self.assertGreaterEqual(len(cw_items), 2)
                    top_band_stripes = sorted(
                        (test_canvas.coords(i) for i in cw_items if test_canvas.coords(i)[1] < 60),
                        key=lambda c_box: c_box[0],
                    )
                    self.assertGreaterEqual(len(top_band_stripes), 2)
                    curb_w = max(5.0, min(8.0, road_w * 0.06))
                    left_shoulder = 20 + curb_w + max(4.0, curb_w * 0.65)
                    right_shoulder = 20 + road_w - curb_w - max(4.0, curb_w * 0.65)
                    left_gap = top_band_stripes[0][0] - left_shoulder
                    right_gap = right_shoulder - top_band_stripes[-1][2]
                    self.assertAlmostEqual(left_gap, right_gap, delta=1.5)
        finally:
            window.destroy()


if __name__ == "__main__":
    unittest.main(verbosity=2)
