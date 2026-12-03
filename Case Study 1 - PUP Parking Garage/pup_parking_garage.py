#!/usr/bin/env python3
"""
===============================================================================
POLYTECHNIC UNIVERSITY OF THE PHILIPPINES
College of Engineering - Department of Computer Engineering
CMPE 201 / CMPE 20045: Data Structures and Algorithms
Instructor: Engr. Julian Lorico Jr.
Section: BSCPE 2-7

CASE STUDY 1 (MACHINE PROBLEM): PUP PARKING GARAGE (STACK - LIFO)
Compiled in the Menu-Driven Semester Project Architecture
===============================================================================

Specification Summary (from CASE STUDY 1.pdf & Lecture Audio 2026-09-14):
1. Single-gate parking garage (one entrance/exit at the TOP of the stack).
2. Maximum capacity of strictly 10 cars using the Stack algorithm (LIFO).
3. Prompts user for:
   - Car plate number
   - Arrival or Departure ('a' for arrival, 'd' for departure)
4. Arrival ('a'):
   - Rejects empty plate numbers or cars already parked inside.
   - If 10 cars are already inside, displays "The parking garage is full! No
     empty space available."
   - Otherwise pushes car onto the TOP of the stack, increments its arrival
     counter (+1), and displays remaining available slots.
5. Departure ('d'):
   - Rejects if garage is empty or if plate number is not currently parked.
   - Any cars blocking the target car (above it toward the gate) must POP out
     first onto a temporary holding stack; each temporary exit increments that
     blocking car's departure counter (+1).
   - Target car POPs out permanently (+1 departure counter).
   - Blocking cars POP from the temporary holding stack and PUSH back into the
     garage in their original relative order; each re-entry increments that
     car's arrival counter (+1).
6. Displays visual 10-slot vertical LIFO stack diagram, available slots, and
   the number of times each car arrived and/or departed.
===============================================================================
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

MAX_CAPACITY: int = 10


class StackOverflowError(Exception):
    """Raised when attempting to PUSH onto a full fixed-capacity stack."""


class StackUnderflowError(Exception):
    """Raised when attempting to POP or PEEK from an empty stack."""


class ArrayStack:
    """
    Explicit fixed-capacity Array-Based Stack Abstract Data Type (ADT).

    Strictly enforces LIFO (Last-In, First-Out) access exclusively at `top`:
      - Empty state: top == -1
      - Full state:  top == capacity - 1
      - Active size: top + 1

    No middle-of-array insertions, deletions, or slicing are permitted.
    """

    def __init__(self, capacity: int = MAX_CAPACITY) -> None:
        if capacity <= 0:
            raise ValueError("Stack capacity must be a positive integer.")
        self._capacity: int = capacity
        self._data: List[Optional[str]] = [None] * capacity
        self._top: int = -1

    @property
    def capacity(self) -> int:
        return self._capacity

    @property
    def top_index(self) -> int:
        return self._top

    def is_empty(self) -> bool:
        """Returns True if the stack contains 0 elements (top == -1)."""
        return self._top == -1

    def is_full(self) -> bool:
        """Returns True if the stack has reached maximum capacity."""
        return self._top == self._capacity - 1

    def size(self) -> int:
        """Returns current number of elements in the stack."""
        return self._top + 1

    def available_slots(self) -> int:
        """Returns remaining unoccupied slots in the fixed-size stack."""
        return self._capacity - self.size()

    def push(self, item: str) -> None:
        """Pushes an item onto the TOP of the stack in O(1) time."""
        if self.is_full():
            raise StackOverflowError(
                f"Stack Overflow: Garage capacity ({self._capacity}) reached."
            )
        self._top += 1
        self._data[self._top] = item

    def pop(self) -> str:
        """Removes and returns the item at the TOP of the stack in O(1) time."""
        if self.is_empty():
            raise StackUnderflowError("Stack Underflow: Stack is empty.")
        item = self._data[self._top]
        self._data[self._top] = None
        self._top -= 1
        assert item is not None
        return item

    def peek(self) -> str:
        """Inspects the item at the TOP without modifying the stack pointer."""
        if self.is_empty():
            raise StackUnderflowError("Stack Underflow: Stack is empty.")
        item = self._data[self._top]
        assert item is not None
        return item

    def clear(self) -> None:
        """Resets stack to empty state (CLEARSTACK)."""
        for i in range(self._top + 1):
            self._data[i] = None
        self._top = -1

    def snapshot_bottom_to_top(self) -> List[str]:
        """
        Read-only traversal snapshot from bottom (index 0) to top (index top)
        strictly for UI visualization and reporting without mutating stack state.
        """
        return [self._data[i] for i in range(self._top + 1) if self._data[i] is not None]


@dataclass
class CarRecord:
    """Tracks cumulative arrival and departure counts for a unique plate number."""

    plate_number: str
    arrivals: int = 0
    departures: int = 0
    currently_parked: bool = False


@dataclass
class TransactionResult:
    """Structured result of an arrival or departure operation."""

    success: bool
    action: str
    plate_number: str
    headline: str
    maneuver_steps: List[str]
    occupied_slots: int
    available_slots: int
    car_record: Optional[CarRecord] = None


def normalize_plate(raw_plate: str) -> str:
    """
    Normalizes a car plate number by trimming outer whitespace, collapsing
    internal whitespace runs to a single space, and uppercasing letters.
    """
    cleaned = re.sub(r"\s+", " ", raw_plate.strip()).upper()
    return cleaned


class PUPParkingGarage:
    """
    PUP Parking Garage Simulator (Case Study 1).

    Models a single-lane, single-gate 10-car garage using `ArrayStack` (LIFO)
    and an auxiliary `ArrayStack` (`temp_stack`) representing temporary street
    holding when blocking cars give way for an inner car's departure.
    """

    def __init__(self, capacity: int = MAX_CAPACITY) -> None:
        self.garage_stack: ArrayStack = ArrayStack(capacity)
        self.records: Dict[str, CarRecord] = {}
        self.transaction_log: List[str] = []

    @property
    def capacity(self) -> int:
        return self.garage_stack.capacity

    def reset(self) -> None:
        """Clears the garage stack, car counters, and transaction history."""
        self.garage_stack.clear()
        self.records.clear()
        self.transaction_log.clear()

    def process_transaction(self, raw_plate: str, raw_action: str) -> TransactionResult:
        """
        Dispatches a single user transaction ('a' for arrival, 'd' for departure).
        Validates plate number and action code thoroughly against edge cases.
        """
        plate = normalize_plate(raw_plate)
        if not plate:
            return TransactionResult(
                success=False,
                action=raw_action,
                plate_number="",
                headline="ERROR: Plate number cannot be empty or whitespace only.",
                maneuver_steps=[],
                occupied_slots=self.garage_stack.size(),
                available_slots=self.garage_stack.available_slots(),
            )

        action = raw_action.strip().lower()
        if action == "a":
            return self.arrive(plate)
        if action == "d":
            return self.depart(plate)

        return TransactionResult(
            success=False,
            action=raw_action,
            plate_number=plate,
            headline=(
                f"ERROR: Invalid action '{raw_action}'. "
                "Please enter 'a' for arrival or 'd' for departure."
            ),
            maneuver_steps=[],
            occupied_slots=self.garage_stack.size(),
            available_slots=self.garage_stack.available_slots(),
        )

    def arrive(self, raw_plate: str) -> TransactionResult:
        """
        Processes car arrival ('a') via Stack PUSH.
        - Rejects duplicate plate if car is already parked inside.
        - Rejects if garage is full (10/10 cars).
        - Increments car arrival counter (+1) and reports available slots.
        """
        plate = normalize_plate(raw_plate)
        if not plate:
            return TransactionResult(
                success=False,
                action="a",
                plate_number="",
                headline="ERROR: Plate number cannot be empty.",
                maneuver_steps=[],
                occupied_slots=self.garage_stack.size(),
                available_slots=self.garage_stack.available_slots(),
            )

        existing = self.records.get(plate)
        if existing is not None and existing.currently_parked:
            slots = self.garage_stack.snapshot_bottom_to_top()
            slot_num = slots.index(plate) + 1
            return TransactionResult(
                success=False,
                action="a",
                plate_number=plate,
                headline=(
                    f"REJECTED: Car [{plate}] is ALREADY parked inside the garage "
                    f"(Slot #{slot_num}). Cannot arrive twice without departing first."
                ),
                maneuver_steps=[],
                occupied_slots=self.garage_stack.size(),
                available_slots=self.garage_stack.available_slots(),
                car_record=existing,
            )

        if self.garage_stack.is_full():
            msg = (
                f"THE PARKING GARAGE IS FULL! No empty space available "
                f"({self.capacity}/{self.capacity} cars occupied). "
                f"Car [{plate}] cannot enter until another car departs."
            )
            self.transaction_log.append(f"[FULL-REJECT] Car [{plate}] denied entry (10/10 full).")
            return TransactionResult(
                success=False,
                action="a",
                plate_number=plate,
                headline=msg,
                maneuver_steps=[],
                occupied_slots=self.garage_stack.size(),
                available_slots=0,
                car_record=existing,
            )

        # Perform O(1) Stack PUSH
        self.garage_stack.push(plate)
        record = self.records.get(plate)
        if record is None:
            record = CarRecord(plate_number=plate)
            self.records[plate] = record

        record.arrivals += 1
        record.currently_parked = True

        occ = self.garage_stack.size()
        avail = self.garage_stack.available_slots()
        slot_msg = (
            f"{avail} available slot(s) remaining out of {self.capacity}."
            if avail > 0
            else f"0 available slots remaining — The parking garage is now FULL ({occ}/{self.capacity})."
        )
        steps = [
            f"PUSH(Garage, {plate}) -> Parked at Slot #{occ} (TOP). "
            f"[Arrivals: {record.arrivals}, Departures: {record.departures}]",
            f"Availability Status: {slot_msg}",
        ]
        headline = f"ARRIVAL ACCEPTED: Car [{plate}] entered the PUP Parking Garage."
        self.transaction_log.append(
            f"[ARRIVAL   ] Car [{plate}] parked at Slot #{occ} "
            f"(A:{record.arrivals}, D:{record.departures} | Avail:{avail})."
        )

        return TransactionResult(
            success=True,
            action="a",
            plate_number=plate,
            headline=headline,
            maneuver_steps=steps,
            occupied_slots=occ,
            available_slots=avail,
            car_record=record,
        )

    def depart(self, raw_plate: str) -> TransactionResult:
        """
        Processes car departure ('d') strictly using LIFO Stack POP/PUSH:
        1. Validates garage is non-empty and target car is currently inside.
        2. POPs blocking cars above target onto `temp_stack`, incrementing each
           blocking car's departure counter (+1).
        3. POPs target car permanently, incrementing its departure counter (+1).
        4. POPs blocking cars from `temp_stack` and PUSHes them back into
           `garage_stack`, incrementing each returning car's arrival counter (+1).
        """
        plate = normalize_plate(raw_plate)
        if not plate:
            return TransactionResult(
                success=False,
                action="d",
                plate_number="",
                headline="ERROR: Plate number cannot be empty.",
                maneuver_steps=[],
                occupied_slots=self.garage_stack.size(),
                available_slots=self.garage_stack.available_slots(),
            )

        if self.garage_stack.is_empty():
            return TransactionResult(
                success=False,
                action="d",
                plate_number=plate,
                headline=(
                    "THE PARKING GARAGE IS EMPTY! No cars are currently inside "
                    f"to process departure for [{plate}]."
                ),
                maneuver_steps=[],
                occupied_slots=0,
                available_slots=self.capacity,
            )

        target_record = self.records.get(plate)
        if target_record is None or not target_record.currently_parked:
            note = ""
            if target_record is not None:
                note = (
                    f" (Historical record: arrived {target_record.arrivals}x, "
                    f"departed {target_record.departures}x; already left earlier.)"
                )
            return TransactionResult(
                success=False,
                action="d",
                plate_number=plate,
                headline=(
                    f"NOT FOUND: Car [{plate}] is NOT currently parked in the garage.{note}"
                ),
                maneuver_steps=[],
                occupied_slots=self.garage_stack.size(),
                available_slots=self.garage_stack.available_slots(),
                car_record=target_record,
            )

        # Temporary holding stack representing the driveway/street outside the single gate
        temp_stack = ArrayStack(self.capacity)
        steps: List[str] = []
        blocking_count = 0

        # Phase 1: POP blocking cars onto temp_stack (each counts as a departure)
        while not self.garage_stack.is_empty() and self.garage_stack.peek() != plate:
            blocker_plate = self.garage_stack.pop()
            blocker_rec = self.records[blocker_plate]
            blocker_rec.departures += 1
            blocker_rec.currently_parked = False
            temp_stack.push(blocker_plate)
            blocking_count += 1
            steps.append(
                f"POP(Garage)  -> Car [{blocker_plate}] temporarily exited to give way "
                f"(Arrivals: {blocker_rec.arrivals}, Departures: {blocker_rec.departures})"
            )

        # Phase 2: POP the target car permanently
        departed_plate = self.garage_stack.pop()
        assert departed_plate == plate
        target_record.departures += 1
        target_record.currently_parked = False
        steps.append(
            f"POP(Garage)  -> Car [{departed_plate}] PERMANENTLY DEPARTED the garage "
            f"(Arrivals: {target_record.arrivals}, Departures: {target_record.departures})"
        )

        # Phase 3: Restore blocking cars from temp_stack back into garage_stack (each counts as an arrival)
        while not temp_stack.is_empty():
            returning_plate = temp_stack.pop()
            self.garage_stack.push(returning_plate)
            returning_rec = self.records[returning_plate]
            returning_rec.arrivals += 1
            returning_rec.currently_parked = True
            steps.append(
                f"PUSH(Garage) -> Car [{returning_plate}] returned into garage at Slot #{self.garage_stack.size()} "
                f"(Arrivals: {returning_rec.arrivals}, Departures: {returning_rec.departures})"
            )

        occ = self.garage_stack.size()
        avail = self.garage_stack.available_slots()
        steps.append(
            f"Availability Status: {avail} available slot(s) remaining out of {self.capacity}."
        )
        headline = (
            f"DEPARTURE COMPLETED: Car [{plate}] left the garage "
            f"({blocking_count} blocking car(s) temporarily moved out and returned)."
        )
        self.transaction_log.append(
            f"[DEPARTURE ] Car [{plate}] departed ({blocking_count} car(s) gave way | "
            f"A:{target_record.arrivals}, D:{target_record.departures} | Avail:{avail})."
        )

        return TransactionResult(
            success=True,
            action="d",
            plate_number=plate,
            headline=headline,
            maneuver_steps=steps,
            occupied_slots=occ,
            available_slots=avail,
            car_record=target_record,
        )

    def render_garage_diagram(self) -> str:
        """
        Renders the vertical 10-slot LIFO Stack diagram matching CASE STUDY 1.pdf,
        showing the single entrance/exit gate at the TOP (Slot 10) down to the
        deepest slot at the BOTTOM (Slot 1).
        """
        cars = self.garage_stack.snapshot_bottom_to_top()
        occ = len(cars)
        avail = self.capacity - occ

        lines: List[str] = [
            "      SINGLE GATE:  v PUSH (Arrival)   ^ POP (Departure)",
            "      +------------------------------------------------+",
        ]
        for slot_idx in range(self.capacity - 1, -1, -1):
            slot_no = slot_idx + 1
            if slot_idx < occ:
                plate = cars[slot_idx]
                rec = self.records[plate]
                tag = " <-- TOP" if slot_idx == occ - 1 else (" <-- BOTTOM" if slot_idx == 0 else "")
                cell = f"Slot {slot_no:2d} | {plate:<12} (Arrive: {rec.arrivals:2d}, Depart: {rec.departures:2d})"
                lines.append(f"      | {cell:<46} |{tag}")
            else:
                cell = f"Slot {slot_no:2d} | [ EMPTY ]"
                lines.append(f"      | {cell:<46} |")
            lines.append("      +------------------------------------------------+")

        lines.append(
            f"      Occupancy: {occ}/{self.capacity} cars  |  Available Slots: {avail}/{self.capacity}"
        )
        return "\n".join(lines)

    def render_counters_table(self) -> str:
        """
        Renders a formatted summary table displaying the number of times every
        car has arrived and/or departed, plus its current parking status.
        """
        if not self.records:
            return "      (No cars have arrived or departed yet.)"

        active_plates = self.garage_stack.snapshot_bottom_to_top()
        slot_lookup = {plate: idx + 1 for idx, plate in enumerate(active_plates)}

        lines: List[str] = [
            "      +----------------+------------+--------------+----------------------+",
            "      | PLATE NUMBER   |  ARRIVALS  |  DEPARTURES  | CURRENT STATUS       |",
            "      +----------------+------------+--------------+----------------------+",
        ]
        for plate, rec in self.records.items():
            if rec.currently_parked:
                status = f"Parked (Slot #{slot_lookup[plate]})"
            else:
                status = "Departed Garage"
            lines.append(
                f"      | {plate:<14} | {rec.arrivals:^10d} | {rec.departures:^12d} | {status:<20} |"
            )
        lines.append(
            "      +----------------+------------+--------------+----------------------+"
        )
        return "\n".join(lines)


def print_banner(title: str) -> None:
    print("\n" + "=" * 78)
    print(f"  {title}")
    print("=" * 78)


def print_transaction_report(garage: PUPParkingGarage, res: TransactionResult) -> None:
    """Prints transaction feedback, maneuver trace, stack diagram, and counters."""
    status_tag = "[OK]" if res.success else "[!!]"
    print(f"\n  {status_tag} {res.headline}")
    if res.maneuver_steps:
        print("  Maneuver Trace:")
        for idx, step in enumerate(res.maneuver_steps, start=1):
            print(f"    {idx:2d}. {step}")

    if res.car_record is not None:
        rec = res.car_record
        print(
            f"\n  >> Car [{rec.plate_number}] Summary: "
            f"Arrived = {rec.arrivals} time(s)  |  Departed = {rec.departures} time(s)"
        )

    print("\n  Current Garage Stack State (LIFO - Top is Single Entrance/Exit Gate):")
    print(garage.render_garage_diagram())
    print("\n  All Cars Arrival & Departure Counter Summary:")
    print(garage.render_counters_table())


def run_interactive_stack_garage(garage: PUPParkingGarage) -> None:
    """
    Interactive console loop for Case Study 1: PUP Parking Garage (Stack - LIFO).
    Strictly asks user for:
      1) Plate number
      2) Arrival or departure ('a' for arrival and 'd' for departure)
    """
    print_banner("CASE STUDY 1: PUP PARKING GARAGE (STACK ALGORITHM - LIFO, MAX 10 CARS)")
    print("  Commands at Plate Number prompt:")
    print("    - Enter any plate number (e.g., C1, ABC-1234, NBC 2026) to transact")
    print("    - 'status' : Display current 10-slot stack diagram & car counters")
    print("    - 'log'    : Display chronological transaction history")
    print("    - 'reset'  : Clear garage and reset all counters")
    print("    - 'menu'   : Return to Main Compilation Menu (or '0')")
    print("\n" + garage.render_garage_diagram())

    while True:
        try:
            raw_plate = input(
                "\n  Enter car plate number (or 'status' / 'log' / 'reset' / 'menu'): "
            ).strip()
        except (EOFError, KeyboardInterrupt):
            print("\n  Returning to Main Menu...")
            break

        cmd = raw_plate.lower()
        if cmd in {"menu", "0", "exit", "quit", "back"}:
            print("  Returning to Main Menu...")
            break
        if cmd == "status":
            print("\n  Current Garage Stack State (LIFO):")
            print(garage.render_garage_diagram())
            print("\n  All Cars Arrival & Departure Counter Summary:")
            print(garage.render_counters_table())
            continue
        if cmd == "log":
            print("\n  Chronological Transaction Log:")
            if not garage.transaction_log:
                print("    (No transactions recorded yet.)")
            else:
                for i, entry in enumerate(garage.transaction_log, start=1):
                    print(f"    {i:2d}. {entry}")
            continue
        if cmd == "reset":
            garage.reset()
            print("  [OK] Garage cleared and all arrival/departure counters reset.")
            print(garage.render_garage_diagram())
            continue

        plate = normalize_plate(raw_plate)
        if not plate:
            print("  [!!] Invalid input: Plate number cannot be empty. Please try again.")
            continue

        # Ask for arrival ('a') or departure ('d') with strict validation
        while True:
            try:
                raw_action = input(
                    f"  Arrival or Departure for [{plate}] ('a' = arrival, 'd' = departure, 'c' = cancel): "
                ).strip().lower()
            except (EOFError, KeyboardInterrupt):
                raw_action = "c"

            if raw_action == "c":
                print(f"  Transaction for [{plate}] cancelled.")
                break
            if raw_action in {"a", "d"}:
                result = garage.process_transaction(plate, raw_action)
                print_transaction_report(garage, result)
                break
            print("  [!!] Invalid choice. Please enter 'a' for arrival, 'd' for departure, or 'c' to cancel.")


def run_lecture_walkthrough_demo() -> None:
    """
    Executes and displays the two exact walkthrough scenarios discussed by
    Engr. Julian Lorico Jr. in the September 14, 2026 lecture recording:
      Scenario A: Cars C1..C6 arrive (4 slots left), then C3 departs.
      Scenario B: Cars C7..C11 fill garage to 10/10, C12 is rejected (full),
                  bottom-most car C1 departs, and C12 enters at the TOP.
    """
    demo_garage = PUPParkingGarage(MAX_CAPACITY)

    print_banner("AUTOMATED LECTURE WALKTHROUGH (ENGR. LORICO'S AUDIO SCENARIOS)")
    print("  >> SCENARIO 1: Cars C1 through C6 arrive in the 10-car single-gate garage.")
    for i in range(1, 7):
        res = demo_garage.process_transaction(f"C{i}", "a")
        print(f"     - {res.headline} (Occupied: {res.occupied_slots}/10, Available: {res.available_slots})")

    print("\n  Garage State After C1..C6 Arrive (4 Available Slots Remaining):")
    print(demo_garage.render_garage_diagram())

    print("\n  >> SCENARIO 2: Car C3 requests DEPARTURE ('d').")
    print("     Blocking cars C6, C5, C4 must temporarily exit (+1 Departure each),")
    print("     C3 leaves permanently (+1 Departure), and C4, C5, C6 re-enter (+1 Arrival each):")
    res_c3 = demo_garage.process_transaction("C3", "d")
    print_transaction_report(demo_garage, res_c3)

    print("\n  >> SCENARIO 3: Fill remaining 5 slots (C7, C8, C9, C10, C11) to reach 10/10 capacity,")
    print("     then test Stack Overflow rejection with C12:")
    for plate in ["C7", "C8", "C9", "C10", "C11"]:
        r = demo_garage.process_transaction(plate, "a")
        print(f"     - {r.headline} (Occupied: {r.occupied_slots}/10, Available: {r.available_slots})")

    res_full = demo_garage.process_transaction("C12", "a")
    print(f"\n  [OVERFLOW TEST] Attempting arrival of C12 when 10/10 full:")
    print(f"     -> {res_full.headline}")

    print("\n  >> SCENARIO 4: Bottom-most car C1 departs from a full 10-car garage,")
    print("     followed by C12 arriving into the newly freed top slot:")
    res_c1 = demo_garage.process_transaction("C1", "d")
    print_transaction_report(demo_garage, res_c1)

    res_c12 = demo_garage.process_transaction("C12", "a")
    print_transaction_report(demo_garage, res_c12)


def show_card2_queue_reference() -> None:
    """
    Displays the Card 2 Queue Definition & Diagram reference included in
    CASE STUDY 1.pdf and reserves Menu Slot 2 for the upcoming Queue Machine
    Problem in the semester-end menu-driven compilation.
    """
    print_banner("CARD 2 REFERENCE: QUEUE DEFINITION & DIAGRAM (FIFO ARCHITECTURE)")
    print(
        """
  QUEUE Definition (from CASE STUDY 1.pdf - Card 2):
    "QUEUE - an ordered list in which ALL insertions are made at one end
     called the REAR, and ALL deletions are made at the other end called
     the FRONT. Also known as FIRST-IN-FIRST-OUT (FIFO) algorithm."

  Vertical Data Structure Comparison (Stack LIFO vs. Queue FIFO):

      STACK GARAGE (Case Study 1 - LIFO)        QUEUE GARAGE (Upcoming MP 2 - FIFO)
         v PUSH (Arrive)  ^ POP (Depart)               v ENQUEUE (Insert at REAR)
         +-----------------------------+               +-----------------------------+
         |            [EMPTY]          |               |            [EMPTY]          |
         +-----------------------------+               +-----------------------------+
         |  C6  (Last In, First Out)   | <-- TOP       |  C6  (Newest - REAR)        | <-- REAR
         +-----------------------------+               +-----------------------------+
         |  C5                         |               |  C5                         |
         +-----------------------------+               +-----------------------------+
         |  C4                         |               |  C4                         |
         +-----------------------------+               +-----------------------------+
         |  C3                         |               |  C3                         |
         +-----------------------------+               +-----------------------------+
         |  C2                         |               |  C2                         |
         +-----------------------------+               +-----------------------------+
         |  C1  (Blocked at Dead-End)  | <-- BOTTOM    |  C1  (Oldest - FRONT)       | <-- FRONT
         +-----------------------------+               +-----------------------------+
            (Closed Dead-End Wall)                        ^ DEQUEUE (Exit at FRONT)

  Note: Per Engr. Lorico's instruction, this menu-driven shell is structured
  so upcoming Machine Problems (Queue, Linked List, Trees, etc.) plug directly
  into this unified semester compilation menu.
"""
    )


def main_menu() -> None:
    """
    Unified Menu-Driven Compilation Shell (per Engr. Lorico's semester project
    specification: Menu 1 = Stack Parking Garage, Menu 2 = Queue / Next Topic, etc.).
    """
    garage = PUPParkingGarage(MAX_CAPACITY)

    while True:
        print_banner("CMPE 201 DATA STRUCTURES & ALGORITHMS - MACHINE PROBLEM COMPILATION")
        print("  Student / Section : Hernz James R. Penaflor | PUP BSCPE 2-7")
        print("  Instructor        : Engr. Julian Lorico Jr.")
        print("-" * 78)
        print("  [1] Case Study 1: PUP Parking Garage (Stack Algorithm - LIFO, 10 Cars)")
        print("  [2] Run Lecture Walkthrough Simulation (Engr. Lorico's C1-C6 & Full-Garage Trace)")
        print("  [3] Card 2 Reference: Queue Definition & FIFO Diagram (Reserved for Case Study 2)")
        print("  [0] Exit Program")
        print("-" * 78)

        try:
            choice = input("  Select menu option [0-3]: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n  Exiting program. Goodbye!")
            break

        if choice == "1":
            run_interactive_stack_garage(garage)
        elif choice == "2":
            run_lecture_walkthrough_demo()
        elif choice == "3":
            show_card2_queue_reference()
        elif choice == "0":
            print("\n  Thank you for using the PUP Parking Garage System. Goodbye!")
            break
        else:
            print(f"  [!!] Invalid menu option '{choice}'. Please enter 1, 2, 3, or 0.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Case Study 1: PUP Parking Garage (10-Car LIFO Stack Machine Problem)"
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run Engr. Lorico's complete lecture walkthrough non-interactively and exit.",
    )
    args = parser.parse_args()

    if args.demo:
        run_lecture_walkthrough_demo()
    else:
        main_menu()


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()

