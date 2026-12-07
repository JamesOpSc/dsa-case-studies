# Plan for the UI (Tkinter Frontend Handoff Guide)

Welcome to the frontend side of our **CMPE 201 Data Structures & Algorithms (`CaseStudyApp`)** project!  
`ui/` now houses the implemented Case Study 1 Tkinter workbench (`ui/theme.py`, `ui/widgets.py`, `ui/main_window.py`, `ui/views/parking_garage_view.py`) and the `dev` testing view for Case Study 2 (`ui/views/queue_view.py`), keeping all frontend code cleanly separated from the backend (`core/`, `case_studies/`) and host runner (`case_study_app.py`).

> **Visual Reference:** Open the [Architecture & UML Slides (Google Slides)](https://docs.google.com/presentation/d/1mAkwvr1VHduw4rdYPeUEL740nYqb85RDefoK7X688Ow/edit) (especially **Slide 6: Tkinter UI Preview** and **Slides 8–14**) to see the full UML diagrams and layout target.

---

## 1. Quick Start — Before & After You Build `ui/`

From the repository root (`Case Study/`):

```powershell
# 1. Launch the Desktop Tkinter GUI
python case_study_app.py

# 2. Run the interactive CLI or lecture demo to compare console behavior
python case_study_app.py --cli
python case_study_app.py --demo

# 3. Run all backend & Tkinter UI automated tests
python -m unittest discover -s tests -v
```

---

## 2. Exact Files & Signatures to Create (Plug-In Hooks)

`case_study_app.py` and `case_studies/case_study_1_parking_garage.py` automatically discover your UI as soon as you create these **two required files** (plus any helper files like `ui/theme.py` or `ui/assets/`):

| File | Class & Signature You Implement | How the Host App Calls It |
| :--- | :--- | :--- |
| **`ui/main_window.py`** *(required)* | `class MainAppWindow(tk.Tk):`<br>`def __init__(self, registry, title=..., initial_module_id=None)` | Called by `CaseStudyApp.run_gui()`. Reads `registry.get_all()`, renders sidebar navigation, and mounts `module.build_view(content_frame)`. |
| **`ui/views/parking_garage_view.py`** *(required)* | `class ParkingGarageView(tk.Frame):`<br>`def __init__(self, parent, service)` | Called by `ParkingGarageModule.build_view(parent)` with `service = PUPParkingGarage(...)`. |
| **`ui/theme.py`** *(optional)* | Color palette & font constants | Suggested place to keep your colors, dark/light tokens, and fonts organized. |
| **`ui/views/queue_view.py`** *(dev testing view)* | `class QueueView(tk.Frame):`<br>`def __init__(self, parent, service)` | Called by `QueueModule.build_view(parent)` with `service = PUPQueueGarage(...)`. Reuses Case Study 1's theme & widgets for testing Case Study 2 (`Queue FIFO`) on `dev`. |

### Minimal Skeleton for `ui/main_window.py`

```python
import tkinter as tk
from typing import Optional
from core.registry import ModuleRegistry

class MainAppWindow(tk.Tk):
    def __init__(
        self,
        registry: ModuleRegistry,
        title: str = "CaseStudyApp — CMPE 201",
        initial_module_id: Optional[str] = None,
    ) -> None:
        super().__init__()
        self.registry = registry
        self.title(title)
        self.active_frame: Optional[tk.Frame] = None

        # Build sidebar from self.registry.get_all() and a right-hand content_container
        # Then mount the initial module via module.build_view(content_container)
```

> **Golden Rule for `ui/`:**  
> Never access `service.garage_stack._data` directly or write `pop()` / `push()` loops inside Tkinter code. Always call the public methods on `self.service` (`PUPParkingGarage`) and render the returned data!

---

## 3. Architecture at a Glance

```text
Student / User interacts with your Tkinter UI (ui/views/parking_garage_view.py)
        │
        ▼  calls self.service.process_transaction(plate, "a" or "d")
PUPParkingGarage (case_studies/case_study_1_parking_garage.py)
        │
        ▼  runs O(1) ArrayStack PUSH or LIFO temp_stack POP/PUSH dance
ArrayStack (core/structures/array_stack.py)
        │
        ▼  returns TransactionResult + updated CarRecords
Your ParkingGarageView renders slots, trace log, and counters table
```

---

## 4. Exact Backend API Contract (For Your Tkinter Widgets)

Inside `ParkingGarageView(parent, service)`, `self.service` is an instance of `PUPParkingGarage` (`case_studies/case_study_1_parking_garage.py`). Use these exact methods and fields:

### A. Actions (Triggered by Buttons / `<Return>`)

| Method | Parameters | Returns | When to Call |
| :--- | :--- | :--- | :--- |
| `service.process_transaction(raw_plate, raw_action)` | `raw_plate: str`, `raw_action: "a" \| "d"` | `TransactionResult` | On **Arrive** (`"a"`) or **Depart** (`"d"`) button click. |
| `service.load_lecture_sample()` | *(none)* | `List[TransactionResult]` | On **Load C1–C6 Sample** demo button click. |
| `service.reset()` | *(none)* | `None` | On **Reset Garage** button click. |

### B. Reading State (Used when Refreshing Widgets)

| Method / Property | Return Type | Purpose in Tkinter |
| :--- | :--- | :--- |
| `service.capacity` | `int` (`10`) | Maximum garage slots. |
| `service.garage_stack.size()` | `int` (`0..10`) | Current number of parked cars. |
| `service.garage_stack.available_slots()` | `int` (`0..10`) | Remaining empty slots. |
| `service.garage_stack.snapshot_bottom_to_top()` | `List[str]` | Read-only plate list from `Slot 1` (`BOTTOM`) up to `TOP`. |
| `service.get_stack_slots(top_first=True)` | `List[Tuple[int, Optional[str], Optional[CarRecord]]]` | Returns all 10 slots `(slot_no, plate_or_None, CarRecord_or_None)` ordered `Slot 10` → `Slot 1`. |
| `service.get_all_records()` | `List[Tuple[CarRecord, Optional[int]]]` | Returns every car's `CarRecord` paired with its current slot number (`None` if departed). |

### C. Returned DTOs (`TransactionResult` & `CarRecord`)

- **`TransactionResult`** fields:
  - `result.success: bool` — `True` if accepted, `False` if rejected (empty plate, duplicate car, garage full `10/10`, empty garage, or plate not found).
  - `result.headline: str` — Ready-to-display banner message (already formatted with details).
  - `result.maneuver_steps: List[str]` — Step-by-step `PUSH(...)` / `POP(...)` trace strings (great for animating or logging!).
  - `result.occupied_slots: int` & `result.available_slots: int` — Updated counts after the operation.
  - `result.car_record: Optional[CarRecord]` — Counter summary for the target car.
- **`CarRecord`** fields:
  - `rec.plate_number: str`
  - `rec.arrivals: int`
  - `rec.departures: int`
  - `rec.currently_parked: bool`

### Minimal Handler Example

```python
def on_depart(self) -> None:
    plate = self.plate_var.get()
    result = self.service.process_transaction(plate, "d")
    if result.success:
        self.plate_var.set("")
    self.refresh_ui(result)
```

---

## 5. Suggested Screen Layout & Ideas

1. **`MainAppWindow` (`ui/main_window.py`)**
   - **Left Sidebar:** Lists all modules registered in `ModuleRegistry` (`mod.short_title`, `mod.topic`). Clicking a module calls `module.build_view(content_container)` and swaps the active frame.
   - **Right Workspace (`content_container`):** Displays the active Case Study view (`ParkingGarageView`).
2. **`ParkingGarageView` (`ui/views/parking_garage_view.py`)**
   - **Header:** Module title + live `Occupied: X/10 | Available: Y` badge.
   - **10-Slot LIFO Garage Bay:** Single-gate entrance/exit at the top (`Slot 10`) down to the dead-end wall (`Slot 01`), highlighting `TOP` and showing `A:x D:y` per car.
   - **Controls & Logs:** Plate input + `Arrive ('a')`, `Depart ('d')`, `Load C1-C6`, `Reset` buttons; color-coded `result.headline` banner + `result.maneuver_steps` log; `ttk.Treeview` table of `service.get_all_records()`.
3. **Creative Upgrades You Can Add:**
   - **Animated `tk.Canvas` Garage Bay:** Draw stylized cars inside Slots `1..10`, show an external **Temporary Holding Street (`temp_stack`)** beside the gate, and animate blocking cars stepping out & back in using `self.after(ms, ...)` based on `result.maneuver_steps`.
   - **Keyboard Shortcuts & Table Click:** `Enter` to Arrive, `Ctrl+D` to Depart, click a parked row in the counters table to auto-fill the plate input.
   - **Custom Theme / `customtkinter`:** You can use standard `tkinter`/`ttk` or `customtkinter` inside `ui/` without touching `core/` or `case_studies/`.

---

## 6. Case Study 2 (`PUPQueueGarage` — FIFO Queue) Backend API Contract

Case Study 2 (`case_studies/case_study_2_queue.py`) is now plugged into `case_study_app.py` via `QueueModule` (`module_id = "cs2_queue_garage"`), with a `dev`-branch testing UI in `ui/views/queue_view.py`. When the UI team customizes or rebuilds `QueueView(parent, service)`, use these public `PUPQueueGarage` methods and properties (never touch `service.garage_queue._data`, `._front`, `._rear`, or `._count` directly):

| Method / Property | Parameters / Return Type | Purpose in Tkinter |
| :--- | :--- | :--- |
| `service.process_transaction(raw_plate, raw_action)` | `"a" \| "d"` → `TransactionResult` | Enqueue at `REAR` (`"a"`) or Dequeue from `FRONT` (`"d"`). |
| `service.load_lecture_sample()` | `List[TransactionResult]` | Resets and enqueues `C1..C6` (`C1` at `FRONT`, `C6` at `REAR`). |
| `service.reset()` | `None` | Clears `garage_queue`, `records`, and `transaction_log`. |
| `service.capacity` | `int` (`10`) | Maximum queue slots. |
| `service.garage_queue.size()` | `int` (`0..10`) | Current number of queued cars. |
| `service.garage_queue.available_slots()` | `int` (`0..10`) | Remaining empty slots. |
| `service.garage_queue.snapshot_front_to_rear()` | `List[str]` | Read-only plate list from `Pos #1` (`FRONT`) to `REAR`. |
| `service.get_queue_slots(rear_first=True)` | `List[Tuple[int, Optional[str], Optional[CarRecord]]]` | All 10 positions `(pos_no, plate_or_None, CarRecord_or_None)` ordered `Pos 10` → `Pos 1`. |
| `service.get_all_records()` | `List[Tuple[CarRecord, Optional[int]]]` | Every `CarRecord` paired with its current 1-based queue position from `FRONT` (`None` if departed). |

- **FIFO Departure Maneuver Events:** When a car behind `FRONT` departs, `service.depart(plate)` emits `ManeuverEvent` items in strict order: `temp_exit` (front blocking cars dequeue from `FRONT` into `temp_queue`, `+1` Departure), `depart` (target exits `FRONT`, `+1` Departure), and `return` (displaced cars dequeue from `temp_queue` and enqueue back at `REAR`, `+1` Arrival).

Once registered in `case_study_app.py`, `MainAppWindow` automatically displays both Case Study 1 and Case Study 2 in the sidebar.

---

## 7. Visual QA Checklist (Test Before Submitting!)

Run `python case_study_app.py` and verify every scenario works cleanly in your UI:

1. **Empty Garage Departure:** Depart `"ABC-123"` on an empty garage → displays empty-garage feedback, no crash.
2. **Blank / Whitespace Input:** Arrive/Depart with `"   "` → displays validation error.
3. **Duplicate Arrival:** Arrive `"C1"`, then Arrive `"c1"` again → rejected (`ALREADY parked`), arrival counter stays `1`.
4. **C1–C6 then C3 Departs (Lecture Trace 1):** Load `C1..C6`, then Depart `"C3"` → `C6, C5, C4` temporarily exit and return (`Arrivals=2, Departures=1`), `C3` shows `Departed Garage` (`A:1, D:1`), `Occupied: 5/10 | Available: 5`.
5. **10/10 Full Garage Overflow (Lecture Trace 2):** Park 10 cars → attempt an 11th car → displays `"THE PARKING GARAGE IS FULL!"` and does not add a counter row for the rejected car.
6. **Bottom Car (`C1`) Departs When Full:** Depart `"C1"` from a full `10/10` garage → `C10..C2` move out & back in, leaving `Slot 10` empty (`9/10 occupied, 1 available`).
7. **Automated Tests:** Always run `python -m unittest discover -s tests -v` before pushing your commits.
