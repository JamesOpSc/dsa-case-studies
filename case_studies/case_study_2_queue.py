#!/usr/bin/env python3
"""
===============================================================================
POLYTECHNIC UNIVERSITY OF THE PHILIPPINES
College of Engineering - Department of Computer Engineering
CMPE 201 / CMPE 20045: Data Structures and Algorithms
Instructor: Engr. Julian Lorico Jr.
Section: BSCPE 2-7

CASE STUDY 2 (MACHINE PROBLEM): PUP PARKING GARAGE (QUEUE - FIFO)
Pluggable Module Implementation (`QueueModule` + `PUPQueueGarage`)
===============================================================================
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

# Ensure repository root is importable when executed directly as a script
_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from case_studies.case_study_1_parking_garage import (
    CarRecord,
    ManeuverEvent,
    TransactionResult,
    normalize_plate,
    print_banner,
)
from core.base_module import CaseStudyModule
from core.structures.array_queue import (
    ArrayQueue,
    QueueOverflowError,
    QueueUnderflowError,
)
from core.structures.array_stack import MAX_CAPACITY

if TYPE_CHECKING:
    import tkinter as tk


class PUPQueueGarage:
    """
    PUP Parking Garage Simulator (Case Study 2 — Queue / FIFO).

    Models a two-gate, 10-car parking lane using an encapsulated circular
    `ArrayQueue` (First-In, First-Out):
      - All arrivals (`ENQUEUE`) enter exclusively at `REAR`.
      - All departures (`DEQUEUE`) exit exclusively at `FRONT`.
      - When a car behind `FRONT` departs, blocking cars ahead of it exit from
        `FRONT` into an auxiliary `temp_queue` (+1 Departure each), the target
        car exits permanently (+1 Departure), and the displaced cars loop back
        around to `REAR` (+1 Arrival each), preserving FIFO flow.

    Note: Zero Tkinter imports — usable identically from Tkinter UI, CLI,
    and automated `unittest` suites.
    """

    def __init__(self, capacity: int = MAX_CAPACITY) -> None:
        self.garage_queue: ArrayQueue = ArrayQueue(capacity)
        self.records: Dict[str, CarRecord] = {}
        self.transaction_log: List[str] = []

    @property
    def capacity(self) -> int:
        return self.garage_queue.capacity

    def reset(self) -> None:
        """Clears the garage queue, car counters, and transaction history."""
        self.garage_queue.clear()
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
                occupied_slots=self.garage_queue.size(),
                available_slots=self.garage_queue.available_slots(),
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
            occupied_slots=self.garage_queue.size(),
            available_slots=self.garage_queue.available_slots(),
        )

    def arrive(self, raw_plate: str) -> TransactionResult:
        """
        Processes car arrival ('a') via Queue ENQUEUE at REAR.
        - Rejects duplicate plate if car is already parked inside.
        - Rejects if queue garage is full (10/10 cars).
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
                occupied_slots=self.garage_queue.size(),
                available_slots=self.garage_queue.available_slots(),
            )

        existing = self.records.get(plate)
        if existing is not None and existing.currently_parked:
            positions = self.garage_queue.snapshot_front_to_rear()
            pos_num = positions.index(plate) + 1
            return TransactionResult(
                success=False,
                action="a",
                plate_number=plate,
                headline=(
                    f"REJECTED: Car [{plate}] is ALREADY parked inside the queue "
                    f"(Pos #{pos_num}). Cannot arrive twice without departing first."
                ),
                maneuver_steps=[],
                occupied_slots=self.garage_queue.size(),
                available_slots=self.garage_queue.available_slots(),
                car_record=existing,
            )

        if self.garage_queue.is_full():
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
                occupied_slots=self.garage_queue.size(),
                available_slots=0,
                car_record=existing,
            )

        # Perform O(1) Queue ENQUEUE at REAR
        self.garage_queue.enqueue(plate)
        record = self.records.get(plate)
        if record is None:
            record = CarRecord(plate_number=plate)
            self.records[plate] = record

        record.arrivals += 1
        record.currently_parked = True

        occ = self.garage_queue.size()
        avail = self.garage_queue.available_slots()
        slot_msg = (
            f"{avail} available slot(s) remaining out of {self.capacity}."
            if avail > 0
            else f"0 available slots remaining — The parking garage is now FULL ({occ}/{self.capacity})."
        )
        pos_tag = "FRONT & REAR" if occ == 1 else "REAR"
        steps = [
            f"ENQUEUE(Garage REAR, {plate}) -> Parked at Pos #{occ} ({pos_tag}). "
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
        headline = f"ARRIVAL ACCEPTED: Car [{plate}] enqueued at REAR (Pos #{occ})."
        self.transaction_log.append(
            f"[ENQUEUE   ] Car [{plate}] entered at Pos #{occ} ({pos_tag}) "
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
        Processes car departure ('d') strictly using FIFO Queue DEQUEUE/ENQUEUE:
        1. Validates queue is non-empty and target car is currently inside.
        2. DEQUEUEs cars ahead of target from `FRONT` into `temp_queue`,
           incrementing each displaced car's departure counter (+1).
        3. DEQUEUEs target car permanently from `FRONT`, incrementing its
           departure counter (+1).
        4. DEQUEUEs displaced cars from `temp_queue` (preserving FIFO order)
           and ENQUEUEs them back at `REAR`, incrementing each returning car's
           arrival counter (+1).
        """
        plate = normalize_plate(raw_plate)
        if not plate:
            return TransactionResult(
                success=False,
                action="d",
                plate_number="",
                headline="ERROR: Plate number cannot be empty.",
                maneuver_steps=[],
                occupied_slots=self.garage_queue.size(),
                available_slots=self.garage_queue.available_slots(),
            )

        if self.garage_queue.is_empty():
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
                occupied_slots=self.garage_queue.size(),
                available_slots=self.garage_queue.available_slots(),
                car_record=target_record,
            )

        # Auxiliary FIFO loop lane outside the exit/entrance gates
        temp_queue = ArrayQueue(self.capacity)
        steps: List[str] = []
        events: List[ManeuverEvent] = []
        blocking_count = 0

        # Phase 1: DEQUEUE blocking cars from FRONT into temp_queue (+1 Departure each)
        while not self.garage_queue.is_empty() and self.garage_queue.peek_front() != plate:
            blocker_plate = self.garage_queue.dequeue()
            blocker_rec = self.records[blocker_plate]
            blocker_rec.departures += 1
            blocker_rec.currently_parked = False
            temp_queue.enqueue(blocker_plate)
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
                f"DEQUEUE(Garage FRONT) -> Car [{blocker_plate}] exited FRONT to give way "
                f"(Arrivals: {blocker_rec.arrivals}, Departures: {blocker_rec.departures})"
            )

        # Phase 2: DEQUEUE target car permanently from FRONT (+1 Departure)
        departed_plate = self.garage_queue.dequeue()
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
            f"DEQUEUE(Garage FRONT) -> Car [{departed_plate}] PERMANENTLY DEPARTED the garage "
            f"(Arrivals: {target_record.arrivals}, Departures: {target_record.departures})"
        )

        # Phase 3: Return displaced cars from temp_queue back into REAR (+1 Arrival each)
        while not temp_queue.is_empty():
            returning_plate = temp_queue.dequeue()
            self.garage_queue.enqueue(returning_plate)
            returning_rec = self.records[returning_plate]
            returning_rec.arrivals += 1
            returning_rec.currently_parked = True
            pos_no = self.garage_queue.size()
            events.append(
                ManeuverEvent(
                    kind="return",
                    plate_number=returning_plate,
                    arrivals=returning_rec.arrivals,
                    departures=returning_rec.departures,
                    slot_number=pos_no,
                    step_index=len(steps),
                )
            )
            steps.append(
                f"ENQUEUE(Garage REAR)  -> Car [{returning_plate}] looped back to REAR at Pos #{pos_no} "
                f"(Arrivals: {returning_rec.arrivals}, Departures: {returning_rec.departures})"
            )

        occ = self.garage_queue.size()
        avail = self.garage_queue.available_slots()
        steps.append(
            f"Availability Status: {avail} available slot(s) remaining out of {self.capacity}."
        )
        if blocking_count == 0:
            headline = (
                f"DEPARTURE COMPLETED: FRONT car [{plate}] dequeued directly "
                f"(O(1), 0 blocking car(s))."
            )
        else:
            headline = (
                f"DEPARTURE COMPLETED: Car [{plate}] left via FRONT "
                f"({blocking_count} front car(s) exited FRONT and looped to REAR)."
            )
        self.transaction_log.append(
            f"[DEQUEUE   ] Car [{plate}] departed ({blocking_count} car(s) looped to REAR | "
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

    def get_queue_slots(
        self, rear_first: bool = True
    ) -> List[Tuple[int, Optional[str], Optional[CarRecord]]]:
        """
        UI helper returning all fixed queue positions (1..capacity) paired with
        the occupying plate and CarRecord (or None if empty).
        Position 1 is FRONT; topmost occupied position is REAR.
        """
        cars = self.garage_queue.snapshot_front_to_rear()
        indices = (
            range(self.capacity - 1, -1, -1)
            if rear_first
            else range(self.capacity)
        )
        slots: List[Tuple[int, Optional[str], Optional[CarRecord]]] = []
        for idx in indices:
            pos_no = idx + 1
            if idx < len(cars):
                plate = cars[idx]
                slots.append((pos_no, plate, self.records.get(plate)))
            else:
                slots.append((pos_no, None, None))
        return slots

    def get_all_records(self) -> List[Tuple[CarRecord, Optional[int]]]:
        """
        UI helper returning every CarRecord paired with its current 1-based queue
        position from FRONT (or None if the car is not currently parked).
        """
        active_plates = self.garage_queue.snapshot_front_to_rear()
        pos_lookup = {plate: idx + 1 for idx, plate in enumerate(active_plates)}
        return [
            (rec, pos_lookup.get(plate) if rec.currently_parked else None)
            for plate, rec in self.records.items()
        ]

    def load_lecture_sample(self) -> List[TransactionResult]:
        """
        Resets the queue garage and enqueues C1..C6 (Card 2 diagram order:
        C1 at FRONT, C6 at REAR) for quick UI testing and demonstration.
        """
        self.reset()
        return [self.process_transaction(f"C{i}", "a") for i in range(1, 7)]

    def render_garage_diagram(self) -> str:
        """
        Renders the vertical 10-slot FIFO Queue diagram matching CASE STUDY 1.pdf
        (Card 2), showing REAR entrance (ENQUEUE) at the top and FRONT exit
        (DEQUEUE) at the bottom.
        """
        cars = self.garage_queue.snapshot_front_to_rear()
        occ = len(cars)
        avail = self.capacity - occ

        lines: List[str] = [
            "      REAR ENTRANCE GATE:  v ENQUEUE (Arrival)",
            "      +------------------------------------------------+",
        ]
        for slot_idx in range(self.capacity - 1, -1, -1):
            pos_no = slot_idx + 1
            if slot_idx < occ:
                plate = cars[slot_idx]
                rec = self.records[plate]
                if occ == 1 and slot_idx == 0:
                    tag = " <-- FRONT & REAR"
                elif slot_idx == occ - 1:
                    tag = " <-- REAR"
                elif slot_idx == 0:
                    tag = " <-- FRONT"
                else:
                    tag = ""
                cell = f"Pos  {pos_no:2d} | {plate:<12} (Arrive: {rec.arrivals:2d}, Depart: {rec.departures:2d})"
                lines.append(f"      | {cell:<46} |{tag}")
            else:
                cell = f"Pos  {pos_no:2d} | [ EMPTY ]"
                lines.append(f"      | {cell:<46} |")
            lines.append("      +------------------------------------------------+")

        lines.append("      FRONT EXIT GATE   :  v DEQUEUE (Departure)")
        lines.append(
            f"      Occupancy: {occ}/{self.capacity} cars  |  Available Slots: {avail}/{self.capacity}"
        )
        return "\n".join(lines)

    def render_counters_table(self) -> str:
        """
        Renders a formatted summary table displaying every car's arrivals,
        departures, and current queue status.
        """
        if not self.records:
            return "      (No cars have arrived or departed yet.)"

        occ = self.garage_queue.size()
        lines: List[str] = [
            "      +----------------+------------+--------------+----------------------------+",
            "      | PLATE NUMBER   |  ARRIVALS  |  DEPARTURES  | CURRENT STATUS             |",
            "      +----------------+------------+--------------+----------------------------+",
        ]
        for rec, pos_no in self.get_all_records():
            if rec.currently_parked and pos_no is not None:
                if pos_no == 1 and occ == 1:
                    status = "Queued (Pos #1 - FRONT/REAR)"
                elif pos_no == 1:
                    status = "Queued (Pos #1 - FRONT)"
                elif pos_no == occ:
                    status = f"Queued (Pos #{pos_no} - REAR)"
                else:
                    status = f"Queued (Pos #{pos_no})"
            else:
                status = "Departed Garage"
            lines.append(
                f"      | {rec.plate_number:<14} | {rec.arrivals:^10d} | {rec.departures:^12d} | {status:<26} |"
            )
        lines.append(
            "      +----------------+------------+--------------+----------------------------+"
        )
        return "\n".join(lines)


def print_queue_transaction_report(garage: PUPQueueGarage, res: TransactionResult) -> None:
    """Prints transaction feedback, FIFO maneuver trace, queue diagram, and counters."""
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

    print("\n  Current Garage Queue State (FIFO - REAR Enqueue Top, FRONT Dequeue Bottom):")
    print(garage.render_garage_diagram())
    print("\n  All Cars Arrival & Departure Counter Summary:")
    print(garage.render_counters_table())


def run_interactive_queue_garage(garage: PUPQueueGarage) -> None:
    """
    Interactive console loop for Case Study 2: PUP Parking Garage (Queue - FIFO).
    Asks user for:
      1) Plate number
      2) Arrival or departure ('a' for arrival and 'd' for departure)
    """
    print_banner("CASE STUDY 2: PUP PARKING GARAGE (QUEUE ALGORITHM - FIFO, MAX 10 CARS)")
    print("  Commands at Plate Number prompt:")
    print("    - Enter any plate number (e.g., C1, ABC-1234) to transact")
    print("    - 'status' : Display current 10-slot queue diagram & car counters")
    print("    - 'log'    : Display chronological transaction history")
    print("    - 'reset'  : Clear queue garage and reset all counters")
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
            print("\n  Current Garage Queue State (FIFO):")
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
            print("  [OK] Queue garage cleared and all arrival/departure counters reset.")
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
                print_queue_transaction_report(garage, result)
                break
            print("  [!!] Invalid choice. Please enter 'a' for arrival, 'd' for departure, or 'c' to cancel.")


def run_queue_walkthrough_demo() -> None:
    """
    Executes and displays a complete Queue (FIFO) walkthrough covering:
      1. C1..C6 arrive (Card 2 diagram: C1 at FRONT, C6 at REAR)
      2. Middle car C3 departs (C1, C2 dequeue at FRONT and loop to REAR)
      3. FRONT car C4 departs directly in O(1) with 0 blocking cars
      4. Fill remaining slots to 10/10 capacity + test C12 overflow rejection
      5. REAR car departs (worst-case 9-blocker FIFO loop) + C12 enters at REAR
    """
    demo_queue = PUPQueueGarage(MAX_CAPACITY)

    print_banner("AUTOMATED CASE STUDY 2 WALKTHROUGH (QUEUE FIFO PARKING GARAGE)")
    print("  >> SCENARIO 1: Cars C1 through C6 arrive (ENQUEUE at REAR).")
    for i in range(1, 7):
        res = demo_queue.process_transaction(f"C{i}", "a")
        print(f"     - {res.headline} (Occupied: {res.occupied_slots}/10, Available: {res.available_slots})")

    print("\n  Queue State After C1..C6 Arrive (C1 at FRONT, C6 at REAR):")
    print(demo_queue.render_garage_diagram())

    print("\n  >> SCENARIO 2: Middle car C3 requests DEPARTURE ('d').")
    print("     Cars ahead of C3 (C1, C2) exit FRONT (+1 Departure each),")
    print("     C3 leaves permanently (+1 Departure), and C1, C2 loop to REAR (+1 Arrival each):")
    res_c3 = demo_queue.process_transaction("C3", "d")
    print_queue_transaction_report(demo_queue, res_c3)

    print("\n  >> SCENARIO 3: New FRONT car C4 departs directly (O(1), 0 blockers):")
    res_c4 = demo_queue.process_transaction("C4", "d")
    print_queue_transaction_report(demo_queue, res_c4)

    print("\n  >> SCENARIO 4: Fill remaining 6 slots (C3, C7..C11) to reach 10/10 capacity,")
    print("     then test Queue Overflow rejection with C12:")
    for plate in ["C3", "C7", "C8", "C9", "C10", "C11"]:
        r = demo_queue.process_transaction(plate, "a")
        print(f"     - {r.headline} (Occupied: {r.occupied_slots}/10, Available: {r.available_slots})")

    res_full = demo_queue.process_transaction("C12", "a")
    print("\n  [OVERFLOW TEST] Attempting arrival of C12 when 10/10 full:")
    print(f"     -> {res_full.headline}")

    print("\n  >> SCENARIO 5: REAR car C11 departs from a full 10-car queue (9-car FIFO loop),")
    print("     followed by C12 arriving into the freed REAR slot:")
    res_c11 = demo_queue.process_transaction("C11", "d")
    print_queue_transaction_report(demo_queue, res_c11)

    res_c12 = demo_queue.process_transaction("C12", "a")
    print_queue_transaction_report(demo_queue, res_c12)


class QueueModule(CaseStudyModule):
    """Pluggable Case Study 2 module wrapping `PUPQueueGarage` and its Tkinter View."""

    module_id = "cs2_queue_garage"
    title = "Case Study 2: PUP Parking Garage (Queue)"
    short_title = "2. Queue Parking Garage"
    topic = "Queue (FIFO) • Max 10 Cars"
    description = (
        "Two-gate 10-car parking garage using an encapsulated fixed-capacity "
        "Circular ArrayQueue (FIFO) with front-exit loop-around maneuvers."
    )

    def __init__(self, capacity: int = MAX_CAPACITY) -> None:
        self._service = PUPQueueGarage(capacity)

    def get_service(self) -> PUPQueueGarage:
        return self._service

    def build_view(self, parent: "tk.Widget") -> "tk.Frame":
        try:
            from ui.views.queue_view import QueueView
        except ImportError as exc:
            raise NotImplementedError(
                "UI Team: implement QueueView(parent, service) in "
                "ui/views/queue_view.py (see PLAN_FOR_THE_UI.md)."
            ) from exc

        return QueueView(parent, self._service)

    def run_cli(self) -> None:
        run_interactive_queue_garage(self._service)

    def run_demo(self) -> None:
        run_queue_walkthrough_demo()

    def reset(self) -> None:
        self._service.reset()


def main(argv: Optional[List[str]] = None) -> None:
    parser = argparse.ArgumentParser(
        description="Case Study 2: PUP Parking Garage (Queue FIFO) — Standalone or Host Launch"
    )
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Run Case Study 2 in interactive console mode.",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run the automated Queue FIFO walkthrough non-interactively and exit.",
    )
    args = parser.parse_args(argv)

    module = QueueModule(MAX_CAPACITY)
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
