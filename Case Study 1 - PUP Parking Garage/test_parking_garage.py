#!/usr/bin/env python3
"""
Comprehensive Unit & Edge-Case Test Suite for Case Study 1: PUP Parking Garage.
Verifies all PDF & Lecture Audio (2026-09-14) specifications and boundary traps.
"""

import unittest

from pup_parking_garage import (
    MAX_CAPACITY,
    ArrayStack,
    PUPParkingGarage,
    StackOverflowError,
    StackUnderflowError,
    normalize_plate,
)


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
        """
        Verifies Engr. Lorico's exact audio trace (59:30 - 61:50):
        1. C1..C6 arrive -> each has arrivals=1, departures=0; 4 available slots.
        2. C3 departs -> C6, C5, C4 temporarily exit (departures=1) and re-enter
           (arrivals=2); C3 leaves permanently (arrivals=1, departures=1);
           final stack bottom->top is [C1, C2, C4, C5, C6] (5 available slots).
        """
        g = PUPParkingGarage(MAX_CAPACITY)
        for i in range(1, 7):
            res = g.process_transaction(f"C{i}", "a")
            self.assertTrue(res.success)

        self.assertEqual(g.garage_stack.size(), 6)
        self.assertEqual(g.garage_stack.available_slots(), 4)
        self.assertEqual(
            g.garage_stack.snapshot_bottom_to_top(),
            ["C1", "C2", "C3", "C4", "C5", "C6"],
        )

        res_dep = g.process_transaction("C3", "d")
        self.assertTrue(res_dep.success)
        self.assertEqual(g.garage_stack.size(), 5)
        self.assertEqual(g.garage_stack.available_slots(), 5)
        self.assertEqual(
            g.garage_stack.snapshot_bottom_to_top(),
            ["C1", "C2", "C4", "C5", "C6"],
        )

        # Unmoved bottom cars
        for p in ("C1", "C2"):
            self.assertEqual(g.records[p].arrivals, 1)
            self.assertEqual(g.records[p].departures, 0)
            self.assertTrue(g.records[p].currently_parked)

        # Permanently departed target car
        self.assertEqual(g.records["C3"].arrivals, 1)
        self.assertEqual(g.records["C3"].departures, 1)
        self.assertFalse(g.records["C3"].currently_parked)

        # Blocking cars that temporarily departed and re-arrived
        for p in ("C4", "C5", "C6"):
            self.assertEqual(g.records[p].arrivals, 2)
            self.assertEqual(g.records[p].departures, 1)
            self.assertTrue(g.records[p].currently_parked)

    def test_lecture_scenario_2_full_10_cars_overflow_and_bottom_departure(self) -> None:
        """
        Verifies Engr. Lorico's exact audio trace (63:10 - 64:50):
        1. C1..C10 fill all 10 slots -> C11 rejected ("full").
        2. Bottom-most car C1 departs -> C10..C2 exit (+1 depart) and return
           (+1 arrive), shifting C2 to bottom-most slot 0.
        3. C11 now arrives at topmost slot 9 (10/10 occupied).
        """
        g = PUPParkingGarage(MAX_CAPACITY)
        for i in range(1, 11):
            r = g.process_transaction(f"C{i}", "a")
            self.assertTrue(r.success)

        self.assertTrue(g.garage_stack.is_full())
        self.assertEqual(g.garage_stack.available_slots(), 0)

        # 11th car C11 rejected when full
        r_overflow = g.process_transaction("C11", "a")
        self.assertFalse(r_overflow.success)
        self.assertIn("FULL", r_overflow.headline.upper())
        self.assertNotIn("C11", g.records)

        # C1 departs from the very bottom
        r_c1 = g.process_transaction("C1", "d")
        self.assertTrue(r_c1.success)
        self.assertEqual(g.garage_stack.size(), 9)
        self.assertEqual(g.garage_stack.available_slots(), 1)
        self.assertEqual(g.records["C1"].arrivals, 1)
        self.assertEqual(g.records["C1"].departures, 1)
        self.assertFalse(g.records["C1"].currently_parked)

        for i in range(2, 11):
            rec = g.records[f"C{i}"]
            self.assertEqual(rec.arrivals, 2)
            self.assertEqual(rec.departures, 1)
            self.assertTrue(rec.currently_parked)

        # C11 arrives at TOP
        r_c11 = g.process_transaction("C11", "a")
        self.assertTrue(r_c11.success)
        self.assertEqual(g.garage_stack.peek(), "C11")
        self.assertEqual(
            g.garage_stack.snapshot_bottom_to_top(),
            ["C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9", "C10", "C11"],
        )

    def test_edge_cases_and_loopholes(self) -> None:
        g = PUPParkingGarage(MAX_CAPACITY)

        # 1. Empty garage departure
        r_empty = g.process_transaction("ABC-123", "d")
        self.assertFalse(r_empty.success)
        self.assertIn("EMPTY", r_empty.headline.upper())

        # 2. Blank / whitespace plate number
        r_blank = g.process_transaction("   ", "a")
        self.assertFalse(r_blank.success)

        # 3. Invalid action code
        r_bad_act = g.process_transaction("ABC-123", "x")
        self.assertFalse(r_bad_act.success)

        # 4. Normalization & duplicate arrival while already parked
        self.assertEqual(normalize_plate("  abc   1234 "), "ABC 1234")
        self.assertTrue(g.process_transaction("abc-123", "A").success)
        self.assertTrue(g.process_transaction("XYZ-999", "a").success)
        r_dup = g.process_transaction("  ABC-123 ", "a")
        self.assertFalse(r_dup.success)
        self.assertEqual(g.records["ABC-123"].arrivals, 1)

        # 5. Departing non-existent car MUST NOT move or inflate parked cars' counters
        r_ghost = g.process_transaction("GHOST-01", "d")
        self.assertFalse(r_ghost.success)
        self.assertEqual(g.records["ABC-123"].arrivals, 1)
        self.assertEqual(g.records["ABC-123"].departures, 0)
        self.assertEqual(g.records["XYZ-999"].arrivals, 1)
        self.assertEqual(g.records["XYZ-999"].departures, 0)

        # 6. Topmost car departs -> 0 blocking cars moved
        r_top = g.process_transaction("xyz-999", "D")
        self.assertTrue(r_top.success)
        self.assertEqual(g.records["XYZ-999"].arrivals, 1)
        self.assertEqual(g.records["XYZ-999"].departures, 1)
        self.assertEqual(g.records["ABC-123"].arrivals, 1)
        self.assertEqual(g.records["ABC-123"].departures, 0)

        # 7. Returning car after prior departure preserves cumulative history
        r_return = g.process_transaction("XYZ-999", "a")
        self.assertTrue(r_return.success)
        self.assertEqual(g.records["XYZ-999"].arrivals, 2)
        self.assertEqual(g.records["XYZ-999"].departures, 1)
        self.assertTrue(g.records["XYZ-999"].currently_parked)


if __name__ == "__main__":
    unittest.main(verbosity=2)

