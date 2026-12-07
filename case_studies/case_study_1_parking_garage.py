#!/usr/bin/env python3
"""
===============================================================================
POLYTECHNIC UNIVERSITY OF THE PHILIPPINES
College of Engineering - Department of Computer Engineering
CMPE 201 / CMPE 20045: Data Structures and Algorithms
Instructor: Engr. Julian Lorico Jr.
Section: BSCPE 2-7

CASE STUDY 1 (MACHINE PROBLEM): PUP PARKING GARAGE (STACK - LIFO)
Pluggable Module Implementation (`ParkingGarageModule` + `PUPParkingGarage`)
===============================================================================
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

# Ensure repository root is importable when executed directly as a script
_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from core.base_module import CaseStudyModule
from core.structures.array_stack import (
    MAX_CAPACITY,
    ArrayStack,
    StackOverflowError,
    StackUnderflowError,
)

if TYPE_CHECKING:
    import tkinter as tk


@dataclass
class CarRecord:
    """Tracks cumulative arrival and departure counts for a unique plate number."""

    plate_number: str
    arrivals: int = 0
    departures: int = 0
    currently_parked: bool = False


@dataclass
class ManeuverEvent:
    """Structured stack maneuver step emitted for UI animation without regex parsing."""

    kind: str  # "arrive" | "temp_exit" | "depart" | "return"
    plate_number: str
    arrivals: int
    departures: int
    slot_number: Optional[int] = None
    step_index: int = 0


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
    maneuver_events: List[ManeuverEvent] = field(default_factory=list)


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

    Note: Zero Tkinter imports — usable identically from Tkinter UI, CLI,
    and automated `unittest` suites.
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
        events = [
            ManeuverEvent(
                kind="arrive",
                plate_number=plate,
                arrivals=record.arrivals,
                departures=record.departures,
                slot_number=occ,
                step_index=0,
            )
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
            maneuver_events=events,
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
        events: List[ManeuverEvent] = []
        blocking_count = 0

        # Phase 1: POP blocking cars onto temp_stack (each counts as a departure)
        while not self.garage_stack.is_empty() and self.garage_stack.peek() != plate:
            blocker_plate = self.garage_stack.pop()
            blocker_rec = self.records[blocker_plate]
            blocker_rec.departures += 1
            blocker_rec.currently_parked = False
            temp_stack.push(blocker_plate)
            blocking_count += 1
            events.append(
                ManeuverEvent(
                    kind="temp_exit",
                    plate_number=blocker_plate,
                    arrivals=blocker_rec.arrivals,
                    departures=blocker_rec.departures,
                    slot_number=None,
                    step_index=len(steps),
                )
            )
            steps.append(
                f"POP(Garage)  -> Car [{blocker_plate}] temporarily exited to give way "
                f"(Arrivals: {blocker_rec.arrivals}, Departures: {blocker_rec.departures})"
            )

        # Phase 2: POP the target car permanently
        departed_plate = self.garage_stack.pop()
        assert departed_plate == plate
        target_record.departures += 1
        target_record.currently_parked = False
        events.append(
            ManeuverEvent(
                kind="depart",
                plate_number=departed_plate,
                arrivals=target_record.arrivals,
                departures=target_record.departures,
                slot_number=None,
                step_index=len(steps),
            )
        )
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
            slot_no = self.garage_stack.size()
            events.append(
                ManeuverEvent(
                    kind="return",
                    plate_number=returning_plate,
                    arrivals=returning_rec.arrivals,
                    departures=returning_rec.departures,
                    slot_number=slot_no,
                    step_index=len(steps),
                )
            )
            steps.append(
                f"PUSH(Garage) -> Car [{returning_plate}] returned into garage at Slot #{slot_no} "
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
            maneuver_events=events,
        )

    def get_stack_slots(
        self, top_first: bool = True
    ) -> List[Tuple[int, Optional[str], Optional[CarRecord]]]:
        """
        UI helper returning all fixed slots (1..capacity) paired with the
        occupying plate and CarRecord (or None if empty).
        """
        cars = self.garage_stack.snapshot_bottom_to_top()
        indices = (
            range(self.capacity - 1, -1, -1)
            if top_first
            else range(self.capacity)
        )
        slots: List[Tuple[int, Optional[str], Optional[CarRecord]]] = []
        for idx in indices:
            slot_no = idx + 1
            if idx < len(cars):
                plate = cars[idx]
                slots.append((slot_no, plate, self.records.get(plate)))
            else:
                slots.append((slot_no, None, None))
        return slots

    def get_all_records(self) -> List[Tuple[CarRecord, Optional[int]]]:
        """
        UI helper returning every CarRecord paired with its current 1-based slot
        number (or None if the car is not currently parked).
        """
        active_plates = self.garage_stack.snapshot_bottom_to_top()
        slot_lookup = {plate: idx + 1 for idx, plate in enumerate(active_plates)}
        return [
            (rec, slot_lookup.get(plate) if rec.currently_parked else None)
            for plate, rec in self.records.items()
        ]

    def load_lecture_sample(self) -> List[TransactionResult]:
        """
        Resets the garage and parks cars C1..C6 (Engr. Lorico's initial state)
        for quick UI testing and demonstration.
        """
        self.reset()
        return [self.process_transaction(f"C{i}", "a") for i in range(1, 7)]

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

        lines: List[str] = [
            "      +----------------+------------+--------------+----------------------+",
            "      | PLATE NUMBER   |  ARRIVALS  |  DEPARTURES  | CURRENT STATUS       |",
            "      +----------------+------------+--------------+----------------------+",
        ]
        for rec, slot_no in self.get_all_records():
            if rec.currently_parked and slot_no is not None:
                status = f"Parked (Slot #{slot_no})"
            else:
                status = "Departed Garage"
            lines.append(
                f"      | {rec.plate_number:<14} | {rec.arrivals:^10d} | {rec.departures:^12d} | {status:<20} |"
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


CARD2_QUEUE_REFERENCE_TEXT: str = """
  [1] CASE STUDY 1 — STACK (LIFO) DEFINITION & GARAGE RULES (Card 1):
    "STACK - an ordered list in which ALL insertions (PUSH) and ALL deletions
     (POP) are made at ONE end called the TOP. Also known as LAST-IN,
     FIRST-OUT (LIFO) algorithm."

    * Scenario : Single-gate, single-lane PUP Parking Garage (MAX = 10 cars).
    * I/O Rule : Accepts plate number and 'a' (arrive) or 'd' (depart); tracks
                 and displays per-car cumulative arrival/departure counters.
    * Departure: Blocking cars above the target POP onto a temporary holding
                 street (temp_stack, +1 Depart each) and PUSH back (+1 Arrive).

  [2] CASE STUDY 2 — QUEUE (FIFO) DEFINITION & GARAGE RULES (Card 2):
    "QUEUE - an ordered list in which ALL insertions (ENQUEUE) are made at
     one end called the REAR, and ALL deletions (DEQUEUE) are made at the
     other end called the FRONT. Also known as FIRST-IN, FIRST-OUT (FIFO)."

    * Scenario : Two-gate PUP Parking Garage (MAX = 10, Circular ArrayQueue).
    * I/O Rule : Arrivals ENQUEUE at REAR; departures DEQUEUE from FRONT.
    * Departure: Cars ahead of the target exit FRONT into a loop street
                 (temp_queue, +1 Depart each) and loop back to REAR (+1 Arrive).

  Vertical Data Structure Comparison (Stack LIFO vs. Queue FIFO):

      STACK GARAGE (Case Study 1 - LIFO)        QUEUE GARAGE (Case Study 2 - FIFO)
         v PUSH (Arrive)  ^ POP (Departure)            v ENQUEUE (Insert at REAR)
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
            (Closed Dead-End Wall)                        v DEQUEUE (Exit at FRONT)

  Note: Per Engr. Lorico's instruction, both Machine Problems plug directly into
  this unified menu-driven compilation app (CaseStudyApp).
"""

CASE_STUDIES_REFERENCE_TEXT: str = CARD2_QUEUE_REFERENCE_TEXT


def show_card2_queue_reference() -> None:
    """
    Displays the combined Case Studies 1 & 2 (Stack LIFO & Queue FIFO)
    definitions and comparison diagrams.
    """
    print_banner("CASE STUDIES 1 & 2 REFERENCE: STACK (LIFO) & QUEUE (FIFO)")
    print(CARD2_QUEUE_REFERENCE_TEXT)


class ParkingGarageModule(CaseStudyModule):
    """Pluggable Case Study 1 module wrapping `PUPParkingGarage` and its Tkinter View."""

    module_id = "cs1_parking_garage"
    title = "Case Study 1: PUP Parking Garage"
    short_title = "1. PUP Parking Garage"
    topic = "Stack (LIFO) • Max 10 Cars"
    description = (
        "Single-gate 10-car parking garage using an encapsulated fixed-capacity "
        "ArrayStack (LIFO) with temporary blocking-car maneuvers."
    )

    def __init__(self, capacity: int = MAX_CAPACITY) -> None:
        self._service = PUPParkingGarage(capacity)

    def get_service(self) -> PUPParkingGarage:
        return self._service

    def build_view(self, parent: "tk.Widget") -> "tk.Frame":
        try:
            from ui.views.parking_garage_view import ParkingGarageView
        except ImportError as exc:
            raise NotImplementedError(
                "UI Team: implement ParkingGarageView(parent, service) in "
                "ui/views/parking_garage_view.py (see PLAN_FOR_THE_UI.md)."
            ) from exc

        return ParkingGarageView(parent, self._service)

    def run_cli(self) -> None:
        run_interactive_stack_garage(self._service)

    def run_demo(self) -> None:
        run_lecture_walkthrough_demo()

    def reset(self) -> None:
        self._service.reset()


def main(argv: Optional[List[str]] = None) -> None:
    parser = argparse.ArgumentParser(
        description="Case Study 1: PUP Parking Garage (Standalone or Host Launch)"
    )
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Run Case Study 1 in interactive console mode.",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run Engr. Lorico's complete lecture walkthrough non-interactively and exit.",
    )
    args = parser.parse_args(argv)

    module = ParkingGarageModule(MAX_CAPACITY)
    if args.demo:
        module.run_demo()
    elif args.cli:
        module.run_cli()
    else:
        from case_study_app import CaseStudyApp

        CaseStudyApp.launch_single(module, mode="gui")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
