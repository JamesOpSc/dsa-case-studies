# Data Structures and Algorithms — Case Studies

**Course:** `CMPE 201` / `CMPE 20045` — Data Structures and Algorithms  
**Section:** PUP BSCPE 2-7 (1st Semester, AY 2026–2027)  
**Instructor:** Engr. Julian Lorico Jr.  
**Student:** Hernz James R. Peñaflor  
**Status:** *Draft — Core Backend & Host Shell Complete; Tkinter Frontend Reserved for UI Team*

---

## 1. How the Entire System Works (Backend + Frontend)

This project uses a **modular plug-and-play desktop architecture**. Instead of putting data structures, business rules, and UI code into one file, the system splits into three cleanly separated layers:

```text
  Student / User (Desktop Window or CLI)
         │
         ▼
  Frontend Layer (ui/)  ── Reserved for UI Team (Tkinter)
    • ui/main_window.py (MainAppWindow): Left sidebar module switcher + workspace frame
    • ui/views/*.py (e.g., ParkingGarageView): Collects input & renders returned results
         │
         │  calls service methods only (e.g., process_transaction(plate, action))
         ▼
  Host Shell & Contract (case_study_app.py + core/)
    • CaseStudyApp: Registers modules, launches Tkinter GUI (falls back to --cli if UI not built yet)
    • ModuleRegistry: Stores active CaseStudyModule plugins in order
    • CaseStudyModule(ABC): Standard interface every Case Study implements
         │
         ▼
  Backend Modules & ADTs (case_studies/ + core/structures/)
    • Pure Python algorithm & validation logic (zero tkinter imports)
    • Encapsulated Abstract Data Types (e.g., ArrayStack with MAX = 10)
    • Returns structured DTOs (TransactionResult, CarRecord) back to the UI
```

### Layer Responsibilities
1. **Host App & Plugin Registry (`case_study_app.py` + `core/`):**
   - `CaseStudyApp` acts as the central runner (`python case_study_app.py`). If `ui/main_window.py` has not been created by the UI team yet, it automatically falls back to the interactive CLI menu; once `ui/main_window.py` is added, `python case_study_app.py` launches the Tkinter GUI automatically.
   - `ModuleRegistry` holds every registered module that implements `CaseStudyModule(ABC)` (`get_service()`, `build_view(parent)`, `run_cli()`, `run_demo()`, `reset()`).
   - Also supports `CaseStudyApp.launch_single(module)` so running an individual Case Study script opens the same unified app focused on that module.
2. **Backend Logic & Core ADTs (`case_studies/` + `core/structures/`):**
   - Every Case Study lives in its own isolated Python module (`case_studies/case_study_1_parking_garage.py`, and future `case_study_2_...py`).
   - Business logic never imports `tkinter`, so the exact same rules run identically across the Tkinter GUI, console CLI (`--cli`), lecture walkthrough (`--demo`), and automated unit tests.
3. **Tkinter Frontend (`ui/` — Reserved for UI Team):**
   - Currently contains clean package placeholders (`ui/__init__.py` and `ui/views/__init__.py`) so the UI team can build `ui/main_window.py` (`MainAppWindow`) and `ui/views/parking_garage_view.py` (`ParkingGarageView`) directly without touching backend files.
   - Views bind strictly to `PUPParkingGarage` API responses (`TransactionResult`, `CarRecord`, `get_stack_slots()`, `get_all_records()`).

---

## 2. Case Study 1: PUP Parking Garage (Stack — LIFO)

Models a **single-lane, single-gate parking garage** (`MAX_CAPACITY = 10`) using an encapsulated `ArrayStack` (Last-In, First-Out):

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

- **Arrival (`'a'`):** Validates non-empty plate and ensures the car is not already parked. If all `10` slots are full, rejects entry (`"THE PARKING GARAGE IS FULL! No empty space available"`). Otherwise executes `PUSH` onto `TOP`, increments the car's `arrivals` counter (`+1`), and reports remaining available slots.
- **Departure (`'d'`):** Pre-validates that the garage is non-empty and the target plate is currently inside. Any blocking cars above the target car temporarily `POP` onto an auxiliary `temp_stack` (`+1` `departures` each), the target car `POP`s out permanently (`+1` `departures`), and the blocking cars `PUSH` back in original relative order (`+1` `arrivals` each).

---

## 3. Plugging In Future Case Studies (Case Study 2+)

When new assignments (such as **Case Study 2: Queue — FIFO**) are added:
1. Create a new backend module in `case_studies/` implementing `CaseStudyModule(ABC)`.
2. Create its Tkinter view frame in `ui/views/` calling that module's service API.
3. Register the new module in `case_study_app.py` via `app.register_module(...)` — **zero edits** to Case Study 1 are required.

---

## 4. Project Structure

```text
Case Study/
├── case_study_app.py                     # Unified host runner (Tkinter GUI when ready, --cli, --demo)
├── PLAN_FOR_THE_UI.md                    # Frontend Tkinter handoff guide for the UI team
├── core/
│   ├── base_module.py                    # Abstract CaseStudyModule(ABC) plugin contract
│   ├── registry.py                       # Ordered ModuleRegistry
│   └── structures/array_stack.py         # Encapsulated ArrayStack ADT (MAX = 10)
├── case_studies/
│   └── case_study_1_parking_garage.py    # Case Study 1 logic, DTOs, CLI/demo, and module wrapper
├── ui/                                   # Reserved for UI Team (build MainAppWindow & views here)
│   ├── __init__.py
│   └── views/__init__.py
└── tests/
    └── test_parking_garage.py            # Backend unit tests & modular plugin architecture tests
```

---

## 5. Quick Start & Verification

```powershell
# Launch unified app (auto-launches Tkinter GUI once ui/main_window.py is added; falls back to CLI until then)
python case_study_app.py

# Launch unified interactive CLI menu directly
python case_study_app.py --cli

# Run Engr. Lorico's automated lecture walkthrough
python case_study_app.py --demo

# Run Case Study 1 standalone CLI or walkthrough
python case_studies/case_study_1_parking_garage.py --cli
python case_studies/case_study_1_parking_garage.py --demo

# Run modular unit & plugin-isolation tests
python -m unittest discover -s tests -v
```
