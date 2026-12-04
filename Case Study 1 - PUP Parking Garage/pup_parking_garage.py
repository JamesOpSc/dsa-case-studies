#!/usr/bin/env python3
"""
Backward-compatible entrypoint & symbol re-export shim for Case Study 1.

The core Stack ADT and Case Study 1 business logic now live in:
  - core/structures/array_stack.py
  - case_studies/case_study_1_parking_garage.py

Running this file directly preserves the original CLI menu experience (with an
optional `--gui` flag to launch the unified Tkinter app).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from case_study_app import CaseStudyApp, create_default_app
from case_studies.case_study_1_parking_garage import (
    CarRecord,
    PUPParkingGarage,
    ParkingGarageModule,
    TransactionResult,
    normalize_plate,
    print_banner,
    print_transaction_report,
    run_interactive_stack_garage,
    run_lecture_walkthrough_demo,
    show_card2_queue_reference,
)
from core.structures.array_stack import (
    MAX_CAPACITY,
    ArrayStack,
    StackOverflowError,
    StackUnderflowError,
)

__all__ = [
    "MAX_CAPACITY",
    "ArrayStack",
    "CarRecord",
    "PUPParkingGarage",
    "ParkingGarageModule",
    "StackOverflowError",
    "StackUnderflowError",
    "TransactionResult",
    "normalize_plate",
    "print_banner",
    "print_transaction_report",
    "run_interactive_stack_garage",
    "run_lecture_walkthrough_demo",
    "show_card2_queue_reference",
    "main_menu",
    "main",
]


def main_menu() -> None:
    """Delegates to the unified modular CaseStudyApp CLI menu."""
    create_default_app().run_cli()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Case Study 1: PUP Parking Garage (10-Car LIFO Stack Machine Problem)"
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run Engr. Lorico's complete lecture walkthrough non-interactively and exit.",
    )
    parser.add_argument(
        "--gui",
        action="store_true",
        help="Launch the Tkinter GUI via CaseStudyApp.",
    )
    args = parser.parse_args()

    if args.demo:
        run_lecture_walkthrough_demo()
    elif args.gui:
        CaseStudyApp.launch_single(ParkingGarageModule(MAX_CAPACITY), mode="gui")
    else:
        main_menu()


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
