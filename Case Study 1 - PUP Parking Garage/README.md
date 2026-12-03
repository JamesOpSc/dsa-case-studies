# Case Study 1 (Machine Problem): PUP Parking Garage

**Course:** `CMPE 201` / `CMPE 20045` — Data Structures and Algorithms  
**Section:** PUP BSCPE 2-7 (1st Semester, AY 2026–2027)  
**Instructor:** Engr. Julian Lorico Jr.  
**Student:** Hernz James R. Peñaflor *(Individual or Group of up to 4 members)*  

---

## 1. Problem Overview & Lecture Audio Specifications

Synthesized from **`CASE STUDY 1.pdf`** and Engr. Julian Lorico Jr.'s **September 14, 2026 Online Lecture Recording (`2026-09-14 15-22-44.m4a`)**:

1. **Single-Gate LIFO Garage (`MAX = 10` Cars):**
   - Models a single-lane parking garage with **one shared gate** for both entrance (`PUSH`) and exit (`POP`) using the **Stack Algorithm (Last-In, First-Out / LIFO)**.
   - The first car to enter (`C1`) parks at the deepest dead-end slot (`Slot 1 / BOTTOM`), and subsequent cars stack toward the gate (`TOP`, up to `Slot 10`).
2. **User Prompts:**
   - Asks the user for the car's **Plate Number** and **Action** (`'a'` for arrival, `'d'` for departure).
3. **Arrival (`'a'`) & Slot Availability Feedback:**
   - Displays remaining available slots out of `10` after each arrival.
   - If `10` cars already occupy the garage, rejects incoming arrivals with **`"THE PARKING GARAGE IS FULL! No empty space available"`**.
   - Rejects empty plate inputs and duplicate arrivals of cars already parked inside.
4. **Departure (`'d'`) & Temporary Maneuver Counter Rule:**
   - When an interior car (e.g., `C3` beneath `C4, C5, C6`) departs:
     - Blocking cars (`C6`, `C5`, `C4`) temporarily `POP` out onto an auxiliary holding stack (`TempStack`) to give way — **each temporary exit increments that car's Departure counter (`+1`)**.
     - Target car (`C3`) `POP`s out permanently (**`+1` Departure**).
     - Blocking cars (`C4`, `C5`, `C6`) `POP` from `TempStack` and `PUSH` back into the garage in their original relative order — **each re-entry increments that car's Arrival counter (`+1`)**.
   - Pre-validates that the garage is non-empty and that the target plate is currently inside **before** popping any cars (preventing false counter inflation on non-existent plates).
5. **Menu-Driven Semester Compilation Ready:**
   - Built inside a unified menu-driven shell (`[1] Stack Parking Garage`, `[2] Automated Lecture Walkthrough`, `[3] Card 2 Queue FIFO Reference / Case Study 2 Slot`, `[0] Exit`) ready for end-of-semester machine problem compilation.

---

## 2. Folder Contents

| File | Description |
| :--- | :--- |
| `pup_parking_garage.py` | **Primary Python 3 Application** — Interactive menu-driven CLI, explicit `ArrayStack` ADT (`MAX = 10`), 10-slot vertical ASCII stack diagram, maneuver trace, and per-car arrival/departure counter table. |
| `test_parking_garage.py` | **Automated Unit Test Suite** — Verifies `ArrayStack` bounds, Engr. Lorico's `C1–C6` (`C3` departs) and `C1–C11` (full overflow + `C1` bottom departure) traces, and all presentation edge-case traps. |
| `pup_parking_garage.c` | **Standard ANSI C (`C99/C11`) Implementation** — Uses `CLEARSTACK`, `EMPTYSTACK`, `FULLSTACK`, `PUSH`, `POP` primitives matching lecture notation. |
| `pup_parking_garage.cpp` | **Modern C++ (`C++17`) OOP Implementation** — Encapsulated `ArrayStack` and `PUPParkingGarage` classes with identical menu-driven logic. |
| `Case Study 1 - PUP Parking Garage Report.docx` | **Editable Word Submission Report** — Formal engineering report with IPO table, pseudocode, step-by-step tracing tables, source code, and verified program output. |
| `Case Study 1 - PUP Parking Garage Transes.md` | **Source Briefing & Presentation Defense Guide** — Structured Markdown reviewer covering algorithms, math invariants, Card 2 Queue FIFO contrast, and presentation Q&A. |
| `Case Study 1 - PUP Parking Garage Transes.html` | **Interactive SynthWave '84 Briefing HTML** — Two-column formatted engineering reference with KaTeX formulas. |
| `Case Study 1 - PUP Parking Garage Transes.pdf` | **Print-Ready ISO A4 PDF Briefing** — High-resolution A4 PDF reviewer for presentation defense and exam study. |

---

## 3. How to Run & Verify

### Run Interactive Menu-Driven Program (Python)
```powershell
python "pup_parking_garage.py"
```

### Run Engr. Lorico's Lecture Walkthrough Non-Interactively
```powershell
python "pup_parking_garage.py" --demo
```

### Run Automated Unit & Edge-Case Tests
```powershell
python -m unittest test_parking_garage.py -v
```

### Compile & Run C / C++ Versions (Optional, with GCC / MinGW / MSVC)
```powershell
gcc -std=c11 -Wall -Wextra pup_parking_garage.c -o pup_parking_garage_c.exe
g++ -std=c++17 -Wall -Wextra pup_parking_garage.cpp -o pup_parking_garage_cpp.exe
```

