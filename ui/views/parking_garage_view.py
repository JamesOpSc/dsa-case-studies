"""
Starter Tkinter View for Case Study 1: PUP Parking Garage (Stack - LIFO).

UI TEAM OWNERSHIP:
This file belongs to the Frontend / Tkinter UI team. Feel free to redesign
colors, layouts, Canvas car animations, icons, or ttk themes here — just keep
all business logic calls routed through `self.service` (`PUPParkingGarage`)
instead of mutating `ArrayStack._data` directly.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import List, Optional, Tuple

from case_studies.case_study_1_parking_garage import (
    PUPParkingGarage,
    TransactionResult,
)
from ui import theme


class ParkingGarageView(tk.Frame):
    """Interactive Tkinter workspace frame for Case Study 1 (PUP Parking Garage)."""

    def __init__(self, parent: tk.Widget, service: PUPParkingGarage) -> None:
        super().__init__(parent, bg=theme.BG_APP, padx=16, pady=14)
        self.service = service
        self._slot_frames: List[Tuple[tk.Frame, tk.Label, tk.Label]] = []

        self.plate_var = tk.StringVar()
        self.occupancy_var = tk.StringVar()
        self.headline_var = tk.StringVar(
            value="Ready. Enter a car plate number and choose Arrive ('a') or Depart ('d')."
        )

        self._configure_ttk_styles()
        self._build_ui()
        self.refresh_ui()

    def _configure_ttk_styles(self) -> None:
        style = ttk.Style()
        style.configure("Garage.Treeview", font=theme.FONT_SMALL, rowheight=24)
        style.configure("Garage.Treeview.Heading", font=theme.FONT_BODY_BOLD)

    def _build_ui(self) -> None:
        # 1. Top Header Card
        header = tk.Frame(
            self,
            bg=theme.BG_CARD,
            padx=16,
            pady=12,
            highlightthickness=1,
            highlightbackground=theme.BORDER_CARD,
        )
        header.pack(fill="x", pady=(0, 12))

        title_col = tk.Frame(header, bg=theme.BG_CARD)
        title_col.pack(side="left", fill="x", expand=True)

        tk.Label(
            title_col,
            text="Case Study 1: PUP Parking Garage (Single-Gate LIFO Stack)",
            font=theme.FONT_TITLE,
            bg=theme.BG_CARD,
            fg=theme.TEXT_DARK,
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            title_col,
            text="Max Capacity: 10 Cars  |  Blocking cars temporarily POP to street holding (+1 Depart, +1 Arrive)",
            font=theme.FONT_SMALL,
            bg=theme.BG_CARD,
            fg=theme.TEXT_MUTED,
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        self.occupancy_badge = tk.Label(
            header,
            textvariable=self.occupancy_var,
            font=theme.FONT_BODY_BOLD,
            bg=theme.ACCENT_BLUE_SOFT,
            fg=theme.ACCENT_BLUE_DARK,
            padx=12,
            pady=6,
            highlightthickness=1,
            highlightbackground="#93C5FD",
        )
        self.occupancy_badge.pack(side="right")

        # 2. Main Split Grid (Left = 10-Slot Stack Bay, Right = Controls + Trace + Table)
        body = tk.Frame(self, bg=theme.BG_APP)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=4, minsize=315)
        body.columnconfigure(1, weight=6)
        body.rowconfigure(0, weight=1)

        self._build_stack_bay(body)
        self._build_right_panel(body)

    def _build_stack_bay(self, parent: tk.Frame) -> None:
        # TODO (UI TEAM): You can replace these slot labels with a custom tk.Canvas
        # drawing animated car rectangles moving in/out of the gate & temp_stack bay.
        bay_card = tk.Frame(
            parent,
            bg=theme.BG_CARD,
            padx=14,
            pady=12,
            highlightthickness=1,
            highlightbackground=theme.BORDER_CARD,
        )
        bay_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        tk.Label(
            bay_card,
            text="10-Slot Vertical Garage Bay (LIFO)",
            font=theme.FONT_HEADING,
            bg=theme.BG_CARD,
            fg=theme.TEXT_DARK,
            anchor="w",
        ).pack(fill="x")

        gate_banner = tk.Label(
            bay_card,
            text="\u2193 PUSH (Arrive)   |   SINGLE GATE   |   \u2191 POP (Depart)",
            font=("Segoe UI", 8, "bold"),
            bg=theme.ACCENT_BLUE_SOFT,
            fg=theme.ACCENT_BLUE_DARK,
            pady=5,
            highlightthickness=1,
            highlightbackground="#93C5FD",
        )
        gate_banner.pack(fill="x", pady=(8, 8))

        slots_wrap = tk.Frame(bay_card, bg=theme.BG_CARD)
        slots_wrap.pack(fill="both", expand=True)

        self._slot_frames.clear()
        for idx in range(self.service.capacity):
            row = tk.Frame(
                slots_wrap,
                bg=theme.SLOT_EMPTY_BG,
                padx=10,
                pady=6,
                highlightthickness=1,
                highlightbackground=theme.BORDER_CARD,
            )
            row.pack(fill="x", pady=2)

            lbl_left = tk.Label(
                row,
                text=f"Slot {self.service.capacity - idx:02d}",
                font=theme.FONT_BODY_BOLD,
                bg=theme.SLOT_EMPTY_BG,
                fg=theme.SLOT_EMPTY_FG,
                anchor="w",
            )
            lbl_left.pack(side="left", fill="x", expand=True)

            lbl_right = tk.Label(
                row,
                text="[ EMPTY ]",
                font=theme.FONT_MONO,
                bg=theme.SLOT_EMPTY_BG,
                fg=theme.SLOT_EMPTY_FG,
                anchor="e",
            )
            lbl_right.pack(side="right")

            self._slot_frames.append((row, lbl_left, lbl_right))

        tk.Label(
            bay_card,
            text="Closed Dead-End Wall (Bottom = Slot 01)",
            font=("Segoe UI", 8, "bold"),
            bg="#E2E8F0",
            fg=theme.TEXT_MUTED,
            pady=4,
        ).pack(fill="x", pady=(8, 0))

    def _build_right_panel(self, parent: tk.Frame) -> None:
        right = tk.Frame(parent, bg=theme.BG_APP)
        right.grid(row=0, column=1, sticky="nsew")
        right.rowconfigure(2, weight=1)
        right.columnconfigure(0, weight=1)

        # Card A: Transaction Controls
        ctrl_card = tk.Frame(
            right,
            bg=theme.BG_CARD,
            padx=14,
            pady=12,
            highlightthickness=1,
            highlightbackground=theme.BORDER_CARD,
        )
        ctrl_card.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        tk.Label(
            ctrl_card,
            text="Car Transaction Controls",
            font=theme.FONT_HEADING,
            bg=theme.BG_CARD,
            fg=theme.TEXT_DARK,
            anchor="w",
        ).pack(fill="x", pady=(0, 8))

        input_row = tk.Frame(ctrl_card, bg=theme.BG_CARD)
        input_row.pack(fill="x")

        tk.Label(
            input_row,
            text="Plate Number:",
            font=theme.FONT_BODY_BOLD,
            bg=theme.BG_CARD,
            fg=theme.TEXT_DARK,
        ).pack(side="left", padx=(0, 8))

        self.plate_entry = ttk.Entry(
            input_row,
            textvariable=self.plate_var,
            font=theme.FONT_MONO_BOLD,
            width=18,
        )
        self.plate_entry.pack(side="left", ipady=4, padx=(0, 10))
        self.plate_entry.bind("<Return>", lambda _e: self.on_arrive())

        tk.Button(
            input_row,
            text="Arrive ('a')",
            command=self.on_arrive,
            font=theme.FONT_BODY_BOLD,
            bg="#16A34A",
            fg="#FFFFFF",
            activebackground="#15803D",
            activeforeground="#FFFFFF",
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            input_row,
            text="Depart ('d')",
            command=self.on_depart,
            font=theme.FONT_BODY_BOLD,
            bg="#DC2626",
            fg="#FFFFFF",
            activebackground="#B91C1C",
            activeforeground="#FFFFFF",
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            input_row,
            text="Load C1-C6",
            command=self.on_load_demo,
            font=theme.FONT_SMALL,
            bg="#E2E8F0",
            fg=theme.TEXT_DARK,
            relief="flat",
            padx=10,
            pady=6,
            cursor="hand2",
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            input_row,
            text="Reset",
            command=self.on_reset,
            font=theme.FONT_SMALL,
            bg="#E2E8F0",
            fg=theme.TEXT_DARK,
            relief="flat",
            padx=10,
            pady=6,
            cursor="hand2",
        ).pack(side="left")

        # Card B: Status Banner & Maneuver Trace
        trace_card = tk.Frame(
            right,
            bg=theme.BG_CARD,
            padx=14,
            pady=12,
            highlightthickness=1,
            highlightbackground=theme.BORDER_CARD,
        )
        trace_card.grid(row=1, column=0, sticky="ew", pady=(0, 10))

        tk.Label(
            trace_card,
            text="Transaction Feedback & Maneuver Trace",
            font=theme.FONT_HEADING,
            bg=theme.BG_CARD,
            fg=theme.TEXT_DARK,
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        self.status_banner = tk.Label(
            trace_card,
            textvariable=self.headline_var,
            font=theme.FONT_BODY_BOLD,
            bg=theme.NEUTRAL_BG,
            fg=theme.TEXT_DARK,
            anchor="w",
            justify="left",
            wraplength=620,
            padx=10,
            pady=7,
        )
        self.status_banner.pack(fill="x", pady=(0, 8))

        self.trace_text = tk.Text(
            trace_card,
            height=6,
            font=theme.FONT_MONO,
            bg=theme.CONSOLE_BG,
            fg=theme.CONSOLE_FG,
            relief="flat",
            padx=10,
            pady=8,
            wrap="word",
            state="disabled",
        )
        self.trace_text.pack(fill="x")

        # Card C: Car Counters Summary Table
        table_card = tk.Frame(
            right,
            bg=theme.BG_CARD,
            padx=14,
            pady=12,
            highlightthickness=1,
            highlightbackground=theme.BORDER_CARD,
        )
        table_card.grid(row=2, column=0, sticky="nsew")

        tk.Label(
            table_card,
            text="Car Arrival & Departure Counter Table",
            font=theme.FONT_HEADING,
            bg=theme.BG_CARD,
            fg=theme.TEXT_DARK,
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        table_wrap = tk.Frame(table_card, bg=theme.BG_CARD)
        table_wrap.pack(fill="both", expand=True)

        columns = ("plate", "arrivals", "departures", "status")
        self.records_tree = ttk.Treeview(
            table_wrap,
            columns=columns,
            show="headings",
            style="Garage.Treeview",
            height=6,
        )
        self.records_tree.heading("plate", text="Plate Number")
        self.records_tree.heading("arrivals", text="Arrivals")
        self.records_tree.heading("departures", text="Departures")
        self.records_tree.heading("status", text="Current Status")

        self.records_tree.column("plate", width=150, anchor="w")
        self.records_tree.column("arrivals", width=90, anchor="center")
        self.records_tree.column("departures", width=100, anchor="center")
        self.records_tree.column("status", width=180, anchor="w")

        vsb = ttk.Scrollbar(table_wrap, orient="vertical", command=self.records_tree.yview)
        self.records_tree.configure(yscrollcommand=vsb.set)
        self.records_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

    def on_arrive(self) -> None:
        plate = self.plate_var.get()
        result = self.service.process_transaction(plate, "a")
        if result.success:
            self.plate_var.set("")
        self.refresh_ui(result)

    def on_depart(self) -> None:
        plate = self.plate_var.get()
        result = self.service.process_transaction(plate, "d")
        if result.success:
            self.plate_var.set("")
        self.refresh_ui(result)

    def on_load_demo(self) -> None:
        results = self.service.load_lecture_sample()
        last = results[-1] if results else None
        if last is not None:
            last.headline = "Loaded lecture sample: Cars C1..C6 parked (4 slots remaining)."
        self.refresh_ui(last)

    def on_reset(self) -> None:
        self.service.reset()
        self.plate_var.set("")
        self.headline_var.set("Garage cleared and all arrival/departure counters reset.")
        self.status_banner.configure(bg=theme.NEUTRAL_BG, fg=theme.TEXT_DARK)
        self._set_trace_lines(["[OK] Stack cleared (0/10 occupied)."])
        self.refresh_ui()

    def _set_trace_lines(self, lines: List[str]) -> None:
        self.trace_text.configure(state="normal")
        self.trace_text.delete("1.0", "end")
        if lines:
            self.trace_text.insert("end", "\n".join(lines))
        else:
            self.trace_text.insert("end", "(No maneuver steps for this operation.)")
        self.trace_text.configure(state="disabled")

    def refresh_ui(self, result: Optional[TransactionResult] = None) -> None:
        """Synchronizes all UI widgets strictly from `self.service` and DTO results."""
        occ = self.service.garage_stack.size()
        avail = self.service.garage_stack.available_slots()
        self.occupancy_var.set(f"Occupied: {occ}/{self.service.capacity}  |  Available: {avail}")

        # 1. Update status banner & trace log when a TransactionResult is provided
        if result is not None:
            tag = "[OK]" if result.success else "[!!]"
            self.headline_var.set(f"{tag} {result.headline}")
            if result.success:
                self.status_banner.configure(bg=theme.SUCCESS_BG, fg=theme.SUCCESS_FG)
            else:
                self.status_banner.configure(bg=theme.ERROR_BG, fg=theme.ERROR_FG)
            self._set_trace_lines(result.maneuver_steps)

        # 2. Update 10-slot LIFO vertical stack bay
        slots = self.service.get_stack_slots(top_first=True)
        for idx, (slot_no, plate, rec) in enumerate(slots):
            row, lbl_left, lbl_right = self._slot_frames[idx]
            if plate is not None and rec is not None:
                is_top = slot_no == occ
                is_bottom = slot_no == 1
                marker = "  \u2190 TOP" if is_top else ("  \u2190 BOTTOM" if is_bottom else "")
                bg = theme.SLOT_TOP_BG if is_top else theme.SLOT_OCCUPIED_BG
                fg = theme.SLOT_TOP_FG if is_top else theme.TEXT_DARK
                meta_fg = "#DBEAFE" if is_top else theme.TEXT_MUTED
                border = theme.ACCENT_BLUE_DARK if is_top else theme.SLOT_OCCUPIED_BORDER

                row.configure(bg=bg, highlightbackground=border)
                lbl_left.configure(
                    text=f"Slot {slot_no:02d}  \u2022  {plate}{marker}",
                    bg=bg,
                    fg=fg,
                )
                lbl_right.configure(
                    text=f"A:{rec.arrivals}  D:{rec.departures}",
                    bg=bg,
                    fg=meta_fg,
                )
            else:
                row.configure(bg=theme.SLOT_EMPTY_BG, highlightbackground=theme.BORDER_CARD)
                lbl_left.configure(
                    text=f"Slot {slot_no:02d}",
                    bg=theme.SLOT_EMPTY_BG,
                    fg=theme.SLOT_EMPTY_FG,
                )
                lbl_right.configure(
                    text="[ EMPTY ]",
                    bg=theme.SLOT_EMPTY_BG,
                    fg=theme.SLOT_EMPTY_FG,
                )

        # 3. Update Car Counters Table
        for item_id in self.records_tree.get_children():
            self.records_tree.delete(item_id)

        for rec, slot_no in self.service.get_all_records():
            status = f"Parked (Slot #{slot_no})" if rec.currently_parked and slot_no else "Departed Garage"
            self.records_tree.insert(
                "",
                "end",
                values=(rec.plate_number, rec.arrivals, rec.departures, status),
            )
