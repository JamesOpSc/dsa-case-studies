#!/usr/bin/env python3
"""
Modular Unit, Plugin Architecture, and Tkinter Smoke Tests for CaseStudyApp.
"""

from __future__ import annotations

import subprocess
import sys
import tkinter as tk
import unittest
from pathlib import Path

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
from ui.main_window import MainAppWindow
from ui.views.parking_garage_view import ParkingGarageView


class _MockCaseStudy2Module(CaseStudyModule):
    """Minimal mock Case Study 2 plugin to prove plug-and-play extensibility."""

    module_id = "cs2_mock_queue"
    title = "Case Study 2: Queue (Mock)"
    short_title = "2. Queue Garage"
    topic = "Queue (FIFO) • Mock"
    description = "Mock module verifying hot-pluggable sidebar switching."

    def __init__(self) -> None:
        self.reset_called = False

    def get_service(self) -> dict:
        return {"items": []}

    def build_view(self, parent: tk.Widget) -> tk.Frame:
        frame = tk.Frame(parent)
        tk.Label(frame, text="Mock Case Study 2 Queue View").pack()
        return frame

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

    def test_backend_imports_never_pull_tkinter(self) -> None:
        code = (
            "import sys; "
            "import core.base_module, core.registry, core.structures.array_stack, "
            "case_studies.case_study_1_parking_garage; "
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


class TestTkinterUISmoke(unittest.TestCase):
    def test_main_window_mounts_cs1_transacts_and_switches_to_mock_cs2(self) -> None:
        app: CaseStudyApp = create_default_app()
        mock_cs2 = _MockCaseStudy2Module()
        app.register_module(mock_cs2)

        window = MainAppWindow(registry=app.registry)
        try:
            window.withdraw()
            window.update_idletasks()

            self.assertEqual(window.active_module_id, "cs1_parking_garage")
            self.assertIsInstance(window.active_frame, ParkingGarageView)
            view: ParkingGarageView = window.active_frame  # type: ignore[assignment]

            # Arrive C1..C3 via UI handlers
            for plate in ("C1", "C2", "C3"):
                view.plate_var.set(plate)
                view.on_arrive()

            self.assertEqual(view.service.garage_stack.snapshot_bottom_to_top(), ["C1", "C2", "C3"])
            self.assertEqual(len(view.records_tree.get_children()), 3)

            # Depart C2 via UI handler
            view.plate_var.set("C2")
            view.on_depart()
            self.assertEqual(view.service.garage_stack.snapshot_bottom_to_top(), ["C1", "C3"])
            self.assertEqual(view.service.records["C3"].arrivals, 2)
            self.assertEqual(view.service.records["C3"].departures, 1)

            # Switch to mock Case Study 2 in sidebar
            window.switch_module("cs2_mock_queue")
            window.update_idletasks()
            self.assertEqual(window.active_module_id, "cs2_mock_queue")
            self.assertNotIsInstance(window.active_frame, ParkingGarageView)
        finally:
            window.destroy()


if __name__ == "__main__":
    unittest.main(verbosity=2)
