#!/usr/bin/env python3
"""
===============================================================================
CMPE 201 / CMPE 20045: DATA STRUCTURES AND ALGORITHMS
Unified Host Application (`CaseStudyApp`)

Runs all registered Case Study modules inside one plug-and-play desktop app
(Tkinter GUI by default, with `--cli` and `--demo` console modes).
Adding Case Study 2 requires only creating its module and registering it below.
===============================================================================
"""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from case_studies.case_study_1_parking_garage import (
    ParkingGarageModule,
    print_banner,
    show_card2_queue_reference,
)
from case_studies.case_study_2_queue import QueueModule
from core.base_module import CaseStudyModule
from core.registry import ModuleRegistry


class CaseStudyApp:
    """Host shell & module dispatcher for all semester Case Studies."""

    def __init__(
        self,
        title: str = "CaseStudyApp — CMPE 201 Data Structures & Algorithms (PUP BSCPE 2-7)",
    ) -> None:
        self.title = title
        self.registry = ModuleRegistry()

    def register_module(self, module: CaseStudyModule) -> CaseStudyModule:
        """Injects a `CaseStudyModule` plugin into the app registry."""
        return self.registry.register(module)

    def run_gui(self, initial_module_id: Optional[str] = None) -> None:
        """Launches the Tkinter desktop host window (or falls back to CLI if UI is not built yet)."""
        try:
            from ui.main_window import MainAppWindow
        except ImportError:
            print(
                "  [i] Tkinter UI (ui/main_window.py) is not implemented yet — "
                "see PLAN_FOR_THE_UI.md.\n"
                "  [i] Falling back to interactive CLI mode..."
            )
            self.run_cli()
            return

        window = MainAppWindow(
            registry=self.registry,
            title=self.title,
            initial_module_id=initial_module_id,
        )
        window.mainloop()

    def run_demo(self, module_id: Optional[str] = None) -> None:
        """Runs the walkthrough demo for the target (or first) module."""
        modules = self.registry.get_all()
        if not modules:
            print("  [!!] No Case Study modules registered.")
            return
        target = self.registry.get(module_id) if module_id else modules[0]
        target.run_demo()

    def run_cli(self) -> None:
        """Runs the dynamic menu-driven console shell for all registered modules."""
        modules = self.registry.get_all()
        while True:
            print_banner("CMPE 201 DATA STRUCTURES & ALGORITHMS - MACHINE PROBLEM COMPILATION")
            print("  Students / Section: Penaflor & Reyes | PUP BSCPE 2-7")
            print("  Instructor        : Engr. Julian Lorico Jr.")
            print("-" * 78)
            for idx, mod in enumerate(modules, start=1):
                print(f"  [{idx}] {mod.title} ({mod.topic})")
            demo_start = len(modules) + 1
            for offset, mod in enumerate(modules):
                print(f"  [{demo_start + offset}] Run Walkthrough Simulation ({mod.title})")
            ref_opt = demo_start + len(modules)
            print(f"  [{ref_opt}] Case Studies 1 & 2 Reference: Stack (LIFO) & Queue (FIFO) Definitions")
            print("  [0] Exit Program")
            print("-" * 78)

            try:
                choice = input(f"  Select menu option [0-{ref_opt}]: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n  Exiting program. Goodbye!")
                break

            if choice == "0":
                print("\n  Thank you for using the DSA Case Study App. Goodbye!")
                break
            if choice.isdigit():
                num = int(choice)
                if 1 <= num <= len(modules):
                    modules[num - 1].run_cli()
                    continue
                if demo_start <= num < ref_opt:
                    modules[num - demo_start].run_demo()
                    continue
                if num == ref_opt:
                    show_card2_queue_reference()
                    continue

            print(f"  [!!] Invalid menu option '{choice}'. Please enter 0-{ref_opt}.")

    @classmethod
    def launch_single(cls, module: CaseStudyModule, mode: str = "gui") -> None:
        """
        Allows any standalone Case Study script to launch `CaseStudyApp`
        focused solely on itself without duplicating window or menu boilerplate.
        """
        app = cls(title=f"{module.title} — CaseStudyApp")
        app.register_module(module)
        if mode == "cli":
            app.run_cli()
        elif mode == "demo":
            app.run_demo(module.module_id)
        else:
            app.run_gui(initial_module_id=module.module_id)


def create_default_app() -> CaseStudyApp:
    """Builds the main semester app and injects all completed Case Studies."""
    app = CaseStudyApp()
    app.register_module(ParkingGarageModule())
    app.register_module(QueueModule())
    return app


def main(argv: Optional[List[str]] = None) -> None:
    parser = argparse.ArgumentParser(
        description="CMPE 201 DSA Case Study App — Unified Modular Runner"
    )
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Run the interactive console menu instead of the Tkinter GUI.",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run Engr. Lorico's automated walkthrough non-interactively and exit.",
    )
    parser.add_argument(
        "--module",
        default=None,
        help="Optional module_id to open on startup (e.g., cs1_parking_garage, cs2_queue_garage).",
    )
    args = parser.parse_args(argv)

    app = create_default_app()
    if args.demo:
        app.run_demo(args.module)
    elif args.cli:
        app.run_cli()
    else:
        app.run_gui(initial_module_id=args.module)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
