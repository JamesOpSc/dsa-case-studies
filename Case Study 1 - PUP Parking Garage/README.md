# Case Study 1 (Machine Problem): PUP Parking Garage

**Course:** `CMPE 201` / `CMPE 20045` — Data Structures and Algorithms  
**Section:** PUP BSCPE 2-7 (1st Semester, AY 2026–2027)  
**Instructor:** Engr. Julian Lorico Jr.  
**Student:** Hernz James R. Peñaflor  
**Status:** *Draft — Core Stack Backend Complete; Tkinter UI In Progress*

---

## 1. How the App Works (Overview)

This module simulates a **single-lane, single-gate PUP Parking Garage** with a strict capacity of **10 cars**, built around an encapsulated **Stack (LIFO — Last-In, First-Out)** data structure.

Because there is only **one shared entrance/exit gate** at the top of the lane and a closed dead-end wall at the bottom:

```text
      SINGLE GATE:  ↓ PUSH (Arrival)   ↑ POP (Departure)
      +------------------------------------------------+
      | Slot 10 | [ EMPTY ]                            |  <-- Gate / TOP end
      | ...     | ...                                  |
      | Slot 04 | C4  (Arrived: 1, Departed: 0)        |  <-- TOP (last in)
      | Slot 03 | C3                                   |
      | Slot 02 | C2                                   |
      | Slot 01 | C1  (Deepest slot at dead-end wall)  |  <-- BOTTOM (first in)
      +------------------------------------------------+
                    (Closed Dead-End Wall)
```

### Core Behavior
1. **Arrival (`'a'`) — Stack `PUSH`:**
   - Accepts a car plate number and action `'a'`.
   - Rejects blank/whitespace plates, duplicate arrivals of cars already parked inside, and attempts to enter when all 10 slots are occupied (`"THE PARKING GARAGE IS FULL! No empty space available"`).
   - Otherwise pushes the car onto the **TOP** of `ArrayStack`, increments its **Arrival** counter (`+1`), and reports remaining available slots out of `10`.
2. **Departure (`'d'`) — LIFO Blocking-Car Maneuver:**
   - Pre-validates that the garage is non-empty and that the target car is currently parked inside before popping any car (preventing false counter inflation on missing plates).
   - Cars blocking the target car (parked above it toward the gate) temporarily `POP` out onto an auxiliary `temp_stack` — each temporary exit increments that blocking car's **Departure** counter (`+1`).
   - The target car `POP`s out permanently (`+1` **Departure**).
   - Blocking cars `POP` from `temp_stack` and `PUSH` back into the garage in their original relative order — each re-entry increments that car's **Arrival** counter (`+1`).

---

## 2. How Backend & Frontend Work Together

The application separates **algorithm logic**, **plugin hosting**, and **Tkinter UI** so teammates can work independently without breaking core Stack behavior:

| Layer | Location | Responsibility |
| :--- | :--- | :--- |
| **Host Shell & Registry** | `../case_study_app.py`, `../core/` | Registers `CaseStudyModule` plugins (`ParkingGarageModule` today, future Case Study 2+ modules next) and runs either the Tkinter desktop window or the CLI (`--cli` / `--demo`). |
| **Case Study 1 Backend** | `../case_studies/case_study_1_parking_garage.py`, `../core/structures/array_stack.py` | Implements `ArrayStack` (`MAX = 10`), `PUPParkingGarage`, `CarRecord`, and `TransactionResult` DTOs with zero `tkinter` imports. |
| **Tkinter Frontend** *(In Progress)* | `../ui/` (`main_window.py`, `views/parking_garage_view.py`) | Displays the left sidebar module switcher and the Case Study 1 workspace (10-slot LIFO bay, Arrive/Depart controls, maneuver trace console, and counter table) by calling `service.process_transaction(plate, action)` and rendering the returned result. |

When **Case Study 2** (e.g., Queue — FIFO) is added later, it plugs into `case_study_app.py` as its own module without modifying Case Study 1.

---

## 3. Folder Contents

| File | Description |
| :--- | :--- |
| `pup_parking_garage.py` | **Compatibility Entry Shim** — Re-exports Case Study 1 symbols from `core/` and `case_studies/` and forwards CLI/GUI launches to `case_study_app.py`. |
| `test_parking_garage.py` | **Legacy Unit & Edge-Case Tests** — Verifies `ArrayStack` bounds, Engr. Lorico's `C1–C6` (`C3` departs) and `C1–C11` (overflow + `C1` bottom departure) traces, and edge cases. |
| `Case Study 1 - PUP Parking Garage Report.docx` | **Editable Word Report** — Engineering report with IPO table, pseudocode, tracing tables, and verified outputs. |

---

## 4. Quick Start & Verification

From the **repository root** (`Case Study/`):

```powershell
# Launch the starter Tkinter GUI (UI in progress)
python case_study_app.py

# Launch the interactive CLI menu
python case_study_app.py --cli

# Run Engr. Lorico's automated lecture walkthrough
python case_study_app.py --demo

# Run modular unit & Tkinter smoke tests
python -m unittest discover -s tests -v
```

Or from **inside this folder** (`Case Study 1 - PUP Parking Garage/`):

```powershell
python pup_parking_garage.py          # Interactive CLI menu
python pup_parking_garage.py --gui    # Starter Tkinter GUI
python pup_parking_garage.py --demo   # Automated lecture walkthrough
python -m unittest test_parking_garage.py -v
```
