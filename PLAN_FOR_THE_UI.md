# Plan for the UI (Tkinter Frontend Handoff Guide)

Welcome to the frontend side of our **CMPE 201 Data Structures & Algorithms (`CaseStudyApp`)** project!  
This guide explains exactly how our modular codebase is structured, which files **you** own, which **Backend API** methods to call, and what UI improvements you can build next.

> **Visual Reference:** Open the [Architecture & UML Slides (Google Slides)](https://docs.google.com/presentation/d/1mAkwvr1VHduw4rdYPeUEL740nYqb85RDefoK7X688Ow/edit) (especially **Slide 6: Tkinter UI Preview** and **Slides 8–14**) to see the full UML diagrams and layout target.

---

## 1. Quick Start — Run the Starter UI Right Now

From the repository root (`Case Study/`):

```powershell
# 1. Launch the full Desktop Tkinter App (recommended)
python case_study_app.py

# 2. Launch Case Study 1 standalone (also opens the Tkinter UI)
python case_studies/case_study_1_parking_garage.py

# 3. Compare behavior with the Console CLI or Automated Demo
python case_study_app.py --cli
python case_study_app.py --demo

# 4. Run all automated tests (verifies backend + Tkinter UI smoke test)
python -m unittest discover -s tests -v
```

The starter Tkinter UI (`ui/main_window.py` + `ui/views/parking_garage_view.py`) already runs end-to-end so you can test every feature immediately and iterate on the look, animations, and UX without breaking anything.

---

## 2. File Ownership (Avoid Merge Conflicts!)

We separated the project so **UI changes** and **Data Structure / Algorithm changes** live in completely different folders:

| Folder / File | Owner | What Goes Here |
| :--- | :--- | :--- |
| **`ui/theme.py`** | **UI Team (You)** | Colors, dark/light palette, spacing, fonts (`Segoe UI`, `Consolas`). |
| **`ui/main_window.py`** | **UI Team (You)** | `MainAppWindow(tk.Tk)` — left sidebar navigation, app header, and module frame switcher. |
| **`ui/views/parking_garage_view.py`** | **UI Team (You)** | `ParkingGarageView(tk.Frame)` — 10-slot LIFO garage bay, input/buttons, trace log, and counters table. |
| **`ui/views/queue_view.py`** *(future)* | **UI Team (You)** | Tkinter frame for Case Study 2 (Queue FIFO) when assigned. |
| `core/` & `case_studies/` | Backend Lead | `ArrayStack`, `CaseStudyModule`, `ModuleRegistry`, `PUPParkingGarage` logic. |
| `case_study_app.py` | Shared Entry | Registers each `CaseStudyModule` into `CaseStudyApp`. |

> **Golden Rule for `ui/`:**  
> Never access `service.garage_stack._data` directly or write `pop()` / `push()` loops inside Tkinter code. Always call the public methods on `self.service` (`PUPParkingGarage`) and render the returned data!

---

## 3. Architecture at a Glance

```text
Student / User clicks button in Tkinter (ui/views/parking_garage_view.py)
        │
        ▼  calls self.service.process_transaction(plate, "a" or "d")
PUPParkingGarage (case_studies/case_study_1_parking_garage.py)
        │
        ▼  runs O(1) ArrayStack PUSH or LIFO temp_stack POP/PUSH dance
ArrayStack (core/structures/array_stack.py)
        │
        ▼  returns TransactionResult + updated CarRecords
ParkingGarageView.refresh_ui(result) updates slots, trace log, and Treeview table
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

### B. Reading State (Used inside `refresh_ui()`)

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

## 5. Starter UI Layout Breakdown

1. **`MainAppWindow` (`ui/main_window.py`)**
   - **Left Sidebar (`265px` dark navy `#1E2638`):** Lists all modules registered in `ModuleRegistry`. Clicking a card calls `switch_module(module_id)`, destroying the old frame and mounting `module.build_view(self.content_container)`.
   - **Right Workspace (`content_container`):** Hosts the active Case Study frame (`ParkingGarageView`).
2. **`ParkingGarageView` (`ui/views/parking_garage_view.py`)**
   - **Header Card:** Title + live `Occupied: X/10 | Available: Y` badge.
   - **Left Panel (10-Slot LIFO Garage Bay):** Single-gate banner at the top (`Slot 10`) down to dead-end wall (`Slot 01`), highlighting the `TOP` car in Royal Blue (`#2563EB`) with `A:x D:y` badges.
   - **Right Panel:**
     - Plate input + `Arrive ('a')`, `Depart ('d')`, `Load C1-C6`, `Reset` buttons.
     - Color-coded `status_banner` + scrollable dark console `trace_text` showing `res.maneuver_steps`.
     - `ttk.Treeview` (`Plate Number`, `Arrivals`, `Departures`, `Current Status`).

---

## 6. Ideas & Checklist for Your UI Upgrades

Here are high-impact improvements you can build inside `ui/` without waiting on backend changes:

- [ ] **Visual Theme & Polish (`ui/theme.py`):** Customize colors (e.g., PUP Maroon `#800000` & Gold `#FACC15` theme or Dark/Light theme toggle), button hover effects (`<Enter>`/`<Leave>`), and cleaner padding/typography.
- [ ] **Animated `tk.Canvas` Garage Bay (`ui/views/parking_garage_view.py`):** Replace the static slot frames with a `tk.Canvas` that draws stylized cars inside Slots `1..10`, shows an external **Temporary Holding Street (`temp_stack`)** box beside the gate, and animates blocking cars stepping out & back in using `self.after(ms, ...)` based on `result.maneuver_steps`!
- [ ] **Keyboard Shortcuts & Input UX:**
  - Press `Enter` to Arrive, `Shift+Enter` or `Ctrl+D` to Depart, `Esc` to clear input.
  - Auto-focus `plate_entry` on startup and after each transaction.
  - Click a parked row in `records_tree` to pre-fill `plate_var` for quick one-click departure!
- [ ] **Popup / Toast Alerts for Overflow & Errors:** Highlight `"THE PARKING GARAGE IS FULL!"` or duplicate plate rejections with a subtle shake/flash or optional dialog.
- [ ] **Optional `customtkinter` Upgrade:** Since `CaseStudyModule.build_view(parent)` only returns a frame widget, you can even swap `tk`/`ttk` widgets for `customtkinter` inside `ui/` later without modifying `core/` or `case_studies/`.

---

## 7. How Your Case Study 2 UI Will Plug In Later

When Engr. Lorico assigns **Case Study 2 (e.g., Queue — FIFO)**, the backend will add `case_studies/case_study_2_queue.py`, and you simply add **`ui/views/queue_view.py`**:

```python
import tkinter as tk
from ui import theme

class QueueView(tk.Frame):
    def __init__(self, parent: tk.Widget, service) -> None:
        super().__init__(parent, bg=theme.BG_APP, padx=16, pady=14)
        self.service = service
        # Build FRONT / REAR Queue controls and call self.service.enqueue(...) / dequeue()
```

Once registered in `case_study_app.py`, `MainAppWindow`'s sidebar will automatically list both Case Study 1 and Case Study 2!

---

## 8. Visual QA Checklist (Test These Before Submitting!)

Run `python case_study_app.py` and verify every case from Engr. Lorico's specification works cleanly in your UI:

1. **Empty Garage Departure:** Click Depart with `"ABC-123"` on an empty garage → displays red empty-garage message, no crash.
2. **Blank / Whitespace Input:** Click Arrive/Depart with `"   "` → displays validation error.
3. **Duplicate Arrival:** Arrive `"C1"`, then Arrive `"c1"` again → rejected (`ALREADY parked`), arrival counter stays `1`.
4. **C1–C6 then C3 Departs (Lecture Trace 1):** Click `Load C1-C6`, then Depart `"C3"` → `C6, C5, C4` temporarily exit and return (`Arrivals=2, Departures=1`), `C3` becomes `Departed Garage` (`A:1, D:1`), `Occupied: 5/10 | Available: 5`.
5. **10/10 Full Garage Overflow (Lecture Trace 2):** Park 10 cars → attempt an 11th car → displays `"THE PARKING GARAGE IS FULL!"` and does not add a counter row for the rejected car.
6. **Bottom Car (`C1`) Departs When Full:** Depart bottom-most car `"C1"` from a full 10/10 garage → `C10..C2` move out & back in, leaving `Slot 10` empty (`9/10 occupied, 1 available`).
7. **Automated Tests:** Always run `python -m unittest discover -s tests -v` before pushing your commits.
