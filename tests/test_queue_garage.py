#!/usr/bin/env python3
"""
Modular Unit, CLI, Plugin & Tkinter UI Tests for Case Study 2 (Queue - FIFO).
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

from case_study_app import create_default_app
from case_studies.case_study_2_queue import PUPQueueGarage, QueueModule
from core.structures.array_queue import (
    ArrayQueue,
    QueueOverflowError,
    QueueUnderflowError,
)
from core.structures.array_stack import MAX_CAPACITY


class TestArrayQueueADT(unittest.TestCase):
    def test_fifo_enqueue_dequeue_bounds_and_circular_wraparound(self) -> None:
        queue = ArrayQueue(3)
        self.assertTrue(queue.is_empty())
        self.assertFalse(queue.is_full())
        self.assertEqual(queue.front_index, -1)
        self.assertEqual(queue.rear_index, -1)
        self.assertEqual(queue.available_slots(), 3)

        with self.assertRaises(QueueUnderflowError):
            queue.dequeue()
        with self.assertRaises(QueueUnderflowError):
            queue.peek_front()
        with self.assertRaises(QueueUnderflowError):
            queue.peek_rear()

        queue.enqueue("C1")
        self.assertEqual(queue.front_index, 0)
        self.assertEqual(queue.rear_index, 0)
        self.assertEqual(queue.peek_front(), "C1")
        self.assertEqual(queue.peek_rear(), "C1")

        queue.enqueue("C2")
        queue.enqueue("C3")
        self.assertTrue(queue.is_full())
        self.assertEqual(queue.size(), 3)
        self.assertEqual(queue.available_slots(), 0)
        self.assertEqual(queue.peek_front(), "C1")
        self.assertEqual(queue.peek_rear(), "C3")
        self.assertEqual(queue.snapshot_front_to_rear(), ["C1", "C2", "C3"])

        with self.assertRaises(QueueOverflowError):
            queue.enqueue("C4")

        # Dequeue two and enqueue two to force circular wrap-around
        self.assertEqual(queue.dequeue(), "C1")
        self.assertEqual(queue.dequeue(), "C2")
        self.assertEqual(queue.front_index, 2)
        queue.enqueue("C4")
        queue.enqueue("C5")
        self.assertTrue(queue.is_full())
        self.assertEqual(queue.snapshot_front_to_rear(), ["C3", "C4", "C5"])
        self.assertEqual(queue.rear_index, 1)

        self.assertEqual(queue.dequeue(), "C3")
        self.assertEqual(queue.dequeue(), "C4")
        self.assertEqual(queue.dequeue(), "C5")
        self.assertTrue(queue.is_empty())
        self.assertEqual(queue.front_index, -1)
        self.assertEqual(queue.rear_index, -1)

        queue.enqueue("X1")
        queue.clear()
        self.assertTrue(queue.is_empty())
        self.assertEqual(queue.snapshot_front_to_rear(), [])


class TestPUPQueueGarageScenarios(unittest.TestCase):
    def _assert_conservation(self, garage: PUPQueueGarage) -> None:
        total_arrivals = sum(r.arrivals for r in garage.records.values())
        total_departures = sum(r.departures for r in garage.records.values())
        self.assertEqual(total_arrivals - total_departures, garage.garage_queue.size())
        for plate, rec in garage.records.items():
            expected_diff = 1 if rec.currently_parked else 0
            self.assertEqual(rec.arrivals - rec.departures, expected_diff, msg=f"Mismatch for {plate}")

    def test_front_departure_is_o1_with_zero_blockers(self) -> None:
        g = PUPQueueGarage(MAX_CAPACITY)
        results = g.load_lecture_sample()
        self.assertEqual(len(results), 6)
        self.assertEqual(g.garage_queue.snapshot_front_to_rear(), ["C1", "C2", "C3", "C4", "C5", "C6"])

        res_c1 = g.process_transaction("C1", "d")
        self.assertTrue(res_c1.success)
        self.assertEqual(g.garage_queue.size(), 5)
        self.assertEqual(g.garage_queue.snapshot_front_to_rear(), ["C2", "C3", "C4", "C5", "C6"])
        self.assertEqual([ev.kind for ev in res_c1.maneuver_events], ["depart"])
        self.assertEqual(g.records["C1"].arrivals, 1)
        self.assertEqual(g.records["C1"].departures, 1)
        self.assertFalse(g.records["C1"].currently_parked)
        self._assert_conservation(g)

    def test_middle_car_c3_departure_loops_front_cars_to_rear(self) -> None:
        g = PUPQueueGarage(MAX_CAPACITY)
        g.load_lecture_sample()

        res_c3 = g.process_transaction("C3", "d")
        self.assertTrue(res_c3.success)
        self.assertEqual(g.garage_queue.size(), 5)
        self.assertEqual(g.garage_queue.available_slots(), 5)
        self.assertEqual(
            g.garage_queue.snapshot_front_to_rear(),
            ["C4", "C5", "C6", "C1", "C2"],
        )

        # Structured ManeuverEvents: C1 temp_exit, C2 temp_exit, C3 depart, C1 return, C2 return
        self.assertEqual(
            [(ev.kind, ev.plate_number) for ev in res_c3.maneuver_events],
            [
                ("temp_exit", "C1"),
                ("temp_exit", "C2"),
                ("depart", "C3"),
                ("return", "C1"),
                ("return", "C2"),
            ],
        )

        # Counters & slot helpers
        self.assertEqual((g.records["C1"].arrivals, g.records["C1"].departures), (2, 1))
        self.assertEqual((g.records["C2"].arrivals, g.records["C2"].departures), (2, 1))
        self.assertEqual((g.records["C3"].arrivals, g.records["C3"].departures), (1, 1))
        self.assertFalse(g.records["C3"].currently_parked)
        self.assertEqual((g.records["C4"].arrivals, g.records["C4"].departures), (1, 0))

        slots_rear_first = g.get_queue_slots(rear_first=True)
        self.assertEqual(len(slots_rear_first), 10)
        self.assertEqual(slots_rear_first[0][0], 10)
        self.assertIsNone(slots_rear_first[0][1])
        self.assertEqual(slots_rear_first[5][1], "C2")
        self.assertEqual(slots_rear_first[9][1], "C4")
        self._assert_conservation(g)

    def test_full_10_overflow_and_rear_worst_case_departure(self) -> None:
        g = PUPQueueGarage(MAX_CAPACITY)
        for i in range(1, 11):
            self.assertTrue(g.process_transaction(f"C{i}", "a").success)

        r_overflow = g.process_transaction("C11", "a")
        self.assertFalse(r_overflow.success)
        self.assertIn("FULL", r_overflow.headline.upper())
        self.assertNotIn("C11", g.records)

        # Departing REAR car C10 forces all 9 front cars (C1..C9) to exit FRONT and loop to REAR
        r_c10 = g.process_transaction("C10", "d")
        self.assertTrue(r_c10.success)
        self.assertEqual(g.garage_queue.size(), 9)
        self.assertEqual(g.garage_queue.available_slots(), 1)
        self.assertEqual(
            g.garage_queue.snapshot_front_to_rear(),
            [f"C{i}" for i in range(1, 10)],
        )
        for i in range(1, 10):
            self.assertEqual(g.records[f"C{i}"].arrivals, 2)
            self.assertEqual(g.records[f"C{i}"].departures, 1)

        r_c11 = g.process_transaction("C11", "a")
        self.assertTrue(r_c11.success)
        self.assertEqual(g.garage_queue.peek_rear(), "C11")
        self._assert_conservation(g)

    def test_edge_cases_and_historical_reentry(self) -> None:
        g = PUPQueueGarage(MAX_CAPACITY)
        self.assertFalse(g.process_transaction("ABC-123", "d").success)
        self.assertFalse(g.process_transaction("   ", "a").success)
        self.assertFalse(g.process_transaction("ABC-123", "x").success)

        # Single car: FRONT == REAR departure
        self.assertTrue(g.process_transaction(" [q1] ", "a").success)
        self.assertFalse(g.process_transaction("[Q1]", "a").success)
        self.assertTrue(g.process_transaction("[Q1]", "d").success)
        self.assertTrue(g.garage_queue.is_empty())

        # Historical re-arrival preserves cumulative counts
        self.assertTrue(g.process_transaction("[Q1]", "a").success)
        self.assertEqual(g.records["[Q1]"].arrivals, 2)
        self.assertEqual(g.records["[Q1]"].departures, 1)

        # Unknown plate departure must NOT rotate the queue or mutate counters
        g.process_transaction("Q2", "a")
        before = g.garage_queue.snapshot_front_to_rear()
        r_missing = g.process_transaction("MISSING", "d")
        self.assertFalse(r_missing.success)
        self.assertEqual(g.garage_queue.snapshot_front_to_rear(), before)
        self.assertEqual(g.records["[Q1]"].departures, 1)
        self._assert_conservation(g)


class TestQueueModuleAndCLI(unittest.TestCase):
    def test_default_app_registers_case_study_2(self) -> None:
        app = create_default_app()
        ids = [m.module_id for m in app.registry.get_all()]
        self.assertEqual(ids, ["cs1_parking_garage", "cs2_queue_garage"])
        self.assertIsInstance(app.registry.get("cs2_queue_garage").get_service(), PUPQueueGarage)

    def test_demo_commands_run_cleanly(self) -> None:
        for cmd in (
            [sys.executable, "case_study_app.py", "--demo", "--module", "cs2_queue_garage"],
            [sys.executable, "case_studies/case_study_2_queue.py", "--demo"],
        ):
            proc = subprocess.run(
                cmd,
                cwd=str(_REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)
            self.assertIn("QUEUE FIFO PARKING GARAGE", proc.stdout.upper())
            self.assertIn("REAR ENTRANCE GATE", proc.stdout)
            self.assertIn("FRONT EXIT GATE", proc.stdout)

    def test_backend_never_imports_tkinter(self) -> None:
        code = (
            "import sys; "
            "import core.structures.array_queue, case_studies.case_study_2_queue; "
            "assert 'tkinter' not in sys.modules, 'tkinter leaked into Case Study 2 backend!'; "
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


class TestQueueTkinterUI(unittest.TestCase):
    """Verifies MainAppWindow switching and QueueView testing UI behavior."""

    def _create_window(self, initial_module_id: str | None = "cs2_queue_garage") -> Any:
        import tkinter as tk
        from ui.main_window import MainAppWindow

        try:
            app = create_default_app()
            window = MainAppWindow(
                registry=app.registry,
                title="Test CaseStudyApp CS2",
                initial_module_id=initial_module_id,
            )
            window.withdraw()
            window.update_idletasks()
            return window
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")

    def test_sidebar_switches_between_cs1_and_cs2_cleanly(self) -> None:
        from ui.views.parking_garage_view import ParkingGarageView
        from ui.views.queue_view import QueueView

        window = self._create_window(initial_module_id="cs1_parking_garage")
        try:
            self.assertEqual(window.active_module_id, "cs1_parking_garage")
            self.assertIsInstance(window.active_frame, ParkingGarageView)

            window.select_module("cs2_queue_garage")
            window.update_idletasks()
            self.assertEqual(window.active_module_id, "cs2_queue_garage")
            self.assertIsInstance(window.active_frame, QueueView)

            # Mutate CS2 state, switch to CS1 and back to confirm state preservation
            view2 = window.active_frame
            assert isinstance(view2, QueueView)
            view2.animate_var.set(False)
            view2.plate_var.set("Q1")
            view2.on_arrive()
            self.assertEqual(view2.occupied_badge.cget("text"), "Occupied: 1/10")

            window.select_module("cs1_parking_garage")
            window.update_idletasks()
            self.assertIsInstance(window.active_frame, ParkingGarageView)

            window.select_module("cs2_queue_garage")
            window.update_idletasks()
            view2_again = window.active_frame
            assert isinstance(view2_again, QueueView)
            self.assertEqual(view2_again.occupied_badge.cget("text"), "Occupied: 1/10")
        finally:
            window.destroy()

    def test_queue_view_visual_qa_checklist_and_animations(self) -> None:
        from ui.views.queue_view import QueueView

        window = self._create_window(initial_module_id="cs2_queue_garage")
        try:
            view = window.active_frame
            self.assertIsInstance(view, QueueView)
            assert isinstance(view, QueueView)

            # 1. Empty queue departure -> feedback, no crash
            view.plate_var.set("ABC-123")
            view.on_depart()
            self.assertIn("EMPTY", view.headline_label.cget("text").upper())

            # 2. Blank input -> validation error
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

            # 4. C1..C6 then C3 departs (animated) -> C1,C2 loop to REAR -> [C4, C5, C6, C1, C2]
            view.on_load_sample()
            self.assertEqual(view.endpoints_badge.cget("text"), "F: C1 • R: C6")
            view.plate_var.set("C3")
            view.on_depart()
            self.assertTrue(view._animating)
            self.assertEqual(view.status_tag_label.cget("text"), "ANIMATING")
            view._step_animation()
            view._step_animation()
            self.assertGreater(len(view._display_temp), 0)
            view.skip_animation()
            self.assertFalse(view._animating)
            self.assertEqual(view._display_temp, [])
            self.assertEqual(view.status_tag_label.cget("text"), "OK")
            self.assertEqual(view.occupied_badge.cget("text"), "Occupied: 5/10")
            self.assertEqual(view.available_badge.cget("text"), "Available: 5")
            self.assertEqual(view.endpoints_badge.cget("text"), "F: C4 • R: C2")

            rows = {
                view.counters_tree.item(iid, "values")[0]: view.counters_tree.item(iid, "values")
                for iid in view.counters_tree.get_children()
            }
            self.assertEqual(rows["C3"][3], "Departed Garage")
            self.assertEqual(int(rows["C1"][1]), 2)
            self.assertEqual(int(rows["C1"][2]), 1)

            # Table click auto-fills plate input
            first_iid = view.counters_tree.get_children()[0]
            view.counters_tree.selection_set(first_iid)
            view._on_table_select(None)  # type: ignore[arg-type]
            self.assertEqual(view.plate_var.get(), str(view.counters_tree.item(first_iid, "values")[0]))

            # 5. 10/10 full queue overflow -> rejected, no counter row added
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

            # 6. REAR car C10 departs when full -> 9/10 occupied, 1 available
            view.plate_var.set("C10")
            view.on_depart()
            self.assertEqual(view.occupied_badge.cget("text"), "Occupied: 9/10")
            self.assertEqual(view.available_badge.cget("text"), "Available: 1")

            # Reset clears table and badges
            view.on_reset()
            self.assertEqual(view.occupied_badge.cget("text"), "Occupied: 0/10")
            self.assertEqual(view.endpoints_badge.cget("text"), "FRONT/REAR: EMPTY")
            self.assertEqual(len(view.counters_tree.get_children()), 0)

            # Bracketed plate [Q1] animates cleanly via ManeuverEvent
            view.animate_var.set(True)
            view.plate_var.set("[Q1]")
            view.on_arrive()
            self.assertTrue(view._animating)
            view.skip_animation()
            self.assertEqual(view.endpoints_badge.cget("text"), "F/R: [Q1]")
            view.plate_var.set("[Q1]")
            view.on_depart()
            self.assertTrue(view._animating)
            view.skip_animation()
            self.assertEqual(view.occupied_badge.cget("text"), "Occupied: 0/10")
        finally:
            window.destroy()

    def test_buttons_and_badges_fit_within_min_and_default_windows(self) -> None:
        from ui.views.queue_view import QueueView

        window = self._create_window(initial_module_id="cs2_queue_garage")
        try:
            view = window.active_frame
            assert isinstance(view, QueueView)
            view.on_load_sample()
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
                for badge in (view.occupied_badge, view.available_badge, view.endpoints_badge):
                    self.assertGreaterEqual(badge.winfo_width(), badge.winfo_reqwidth())

                # Verify Loop Street sign box stays inside road shoulders with >= 8px inner padding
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

            # Verify pure-shape cars & street render cleanly onto QueueView canvas with text items
            text_vals = [
                view.canvas.itemcget(item, "text")
                for item in view.canvas.find_all()
                if view.canvas.type(item) == "text"
            ]
            self.assertTrue(any("LOOP STREET" in t for t in text_vals))
            self.assertTrue(any("C1" in t for t in text_vals))
            self.assertTrue(any("C6" in t for t in text_vals))
        finally:
            window.destroy()


if __name__ == "__main__":
    unittest.main(verbosity=2)
