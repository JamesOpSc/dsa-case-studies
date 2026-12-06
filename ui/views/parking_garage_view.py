"""
Tkinter view (`ParkingGarageView`) for Case Study 1: PUP Parking Garage (LIFO Stack).

Windows 11 Fluent-styled rounded workbench communicating strictly via the public
`PUPParkingGarage` service contract (`process_transaction`, `load_lecture_sample`,
`reset`, `get_stack_slots`, `get_all_records`, and read-only `garage_stack` helpers).
"""

from __future__ import annotations

import re
import tkinter as tk
from tkinter import ttk
from typing import Any, Dict, List, Optional, Tuple

from case_studies.case_study_1_parking_garage import (
    PUPParkingGarage,
    TransactionResult,
)
from ui.theme import (
    APP_BG,
    ARRIVE_BG,
    ARRIVE_HOVER,
    BADGE_FULL,
    BADGE_NEUTRAL,
    BADGE_OK,
    BADGE_WARN,
    BANNER_ANIMATING,
    BANNER_ERROR,
    BANNER_NEUTRAL,
    BANNER_SUCCESS,
    CARD_BG,
    CARD_BORDER,
    DEPART_BG,
    DEPART_HOVER,
    DIVIDER,
    FONTS,
    GARAGE_BAY_BORDER,
    GARAGE_BAY_EMPTY,
    GARAGE_BG,
    GARAGE_DEAD_END_BG,
    GARAGE_DEAD_END_STRIPE,
    GARAGE_GATE_BG,
    GARAGE_PANEL_BG,
    HIGHLIGHT_OUTLINE,
    PUP_GOLD,
    RADIUS_BADGE,
    RADIUS_BUTTON,
    RADIUS_CAR,
    RADIUS_CARD,
    RADIUS_INPUT,
    RADIUS_SLOT,
    SAMPLE_BG,
    SAMPLE_HOVER,
    SECONDARY_BG,
    SECONDARY_FG,
    SECONDARY_HOVER,
    SUBTLE_BG,
    TEMP_SLOT_BORDER,
    TEMP_STREET_BG,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    TOP_BADGE_BG,
    TOP_BADGE_FG,
    car_colors_for_plate,
)
from ui.widgets import (
    RoundedBadge,
    RoundedButton,
    RoundedCard,
    RoundedEntry,
    draw_rounded_rect,
)

# Tuple representation for rendered slot snapshots: (plate, arrivals, departures)
CarTuple = Tuple[str, int, int]


class ParkingGarageView(tk.Frame):
    """Interactive Tkinter workbench & LIFO stack visualizer for Case Study 1."""

    ARRIVAL_FRAME_MS = 240
    DEPARTURE_FRAME_MS = 380

    def __init__(self, parent: tk.Widget, service: PUPParkingGarage) -> None:
        super().__init__(parent, bg=APP_BG)
        self.service = service

        self.plate_var = tk.StringVar()
        self.animate_var = tk.BooleanVar(value=True)

        self._animating: bool = False
        self._anim_after_id: Optional[str] = None
        self._focus_after_id: Optional[str] = None
        self._anim_frames: List[Dict[str, Any]] = []
        self._anim_index: int = 0
        self._anim_delay_ms: int = self.DEPARTURE_FRAME_MS

        self._display_garage: List[CarTuple] = []
        self._display_temp: List[CarTuple] = []
        self._exiting_plate: Optional[str] = None
        self._entering_plate: Optional[str] = None
        self._highlighted_plate: Optional[str] = None
        self._active_step_idx: Optional[int] = None
        self._canvas_caption: str = "Ready — Single-gate LIFO stack"
        self._last_result: Optional[TransactionResult] = None

        self._build_layout()
        self._bind_shortcuts()
        self._sync_from_service(result=None)
        self._focus_after_id = self.after_idle(self._focus_entry)

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------

    def _build_layout(self) -> None:
        container = tk.Frame(self, bg=APP_BG, padx=18, pady=14)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=5, minsize=380)
        container.columnconfigure(1, weight=6, minsize=430)
        container.rowconfigure(1, weight=1)

        self._build_header(container)
        self._build_garage_panel(container)
        self._build_controls_and_tables(container)

    def _build_header(self, parent: tk.Frame) -> None:
        header = tk.Frame(parent, bg=APP_BG)
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))

        badges = tk.Frame(header, bg=APP_BG)
        badges.pack(side="right", anchor="e", padx=(12, 0))

        self.occupied_badge = RoundedBadge(
            badges,
            text="Occupied: 0/10",
            outer_bg=APP_BG,
            bg=BADGE_NEUTRAL[0],
            fg=BADGE_NEUTRAL[1],
            font=FONTS["badge"],
            padx=12,
            pady=5,
            radius=RADIUS_BADGE,
        )
        self.occupied_badge.pack(side="left", padx=(0, 8))

        self.available_badge = RoundedBadge(
            badges,
            text="Available: 10",
            outer_bg=APP_BG,
            bg=BADGE_NEUTRAL[0],
            fg=BADGE_NEUTRAL[1],
            font=FONTS["badge"],
            padx=12,
            pady=5,
            radius=RADIUS_BADGE,
        )
        self.available_badge.pack(side="left", padx=(0, 8))

        self.top_badge = RoundedBadge(
            badges,
            text="TOP: EMPTY (-1)",
            outer_bg=APP_BG,
            bg=BADGE_NEUTRAL[0],
            fg=BADGE_NEUTRAL[1],
            font=FONTS["badge"],
            padx=12,
            pady=5,
            radius=RADIUS_BADGE,
        )
        self.top_badge.pack(side="left")

        title_col = tk.Frame(header, bg=APP_BG)
        title_col.pack(side="left", fill="x", expand=True)

        tk.Label(
            title_col,
            text="Case Study 1: PUP Parking Garage",
            bg=APP_BG,
            fg=TEXT_PRIMARY,
            font=FONTS["view_title"],
            anchor="w",
        ).pack(fill="x")

        tk.Label(
            title_col,
            text=(
                f"Stack Algorithm (LIFO — Last-In, First-Out)  •  "
                f"Single-Lane, Single-Gate Bay (Capacity: {self.service.capacity} Cars)"
            ),
            bg=APP_BG,
            fg=TEXT_SECONDARY,
            font=FONTS["view_subtitle"],
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

    def _build_garage_panel(self, parent: tk.Frame) -> None:
        card = RoundedCard(
            parent,
            outer_bg=APP_BG,
            fill=CARD_BG,
            border=CARD_BORDER,
            radius=RADIUS_CARD,
            padx=12,
            pady=10,
            auto_height=False,
        )
        card.grid(row=1, column=0, sticky="nsew", padx=(0, 12))

        card_header = tk.Frame(card.body, bg=CARD_BG, padx=2, pady=2)
        card_header.pack(fill="x")

        tk.Label(
            card_header,
            text="LIFO Garage Bay & Holding Street",
            bg=CARD_BG,
            fg=TEXT_PRIMARY,
            font=FONTS["card_title"],
            anchor="w",
        ).pack(side="left")

        tk.Label(
            card_header,
            text="TOP = Gate  •  Slot 01 = Dead-End",
            bg=CARD_BG,
            fg=TEXT_MUTED,
            font=FONTS["small"],
            anchor="e",
        ).pack(side="right")

        tk.Frame(card.body, bg=DIVIDER, height=1).pack(fill="x", pady=(8, 8))

        self.canvas = tk.Canvas(
            card.body,
            bg=CARD_BG,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _e: self._redraw_canvas())

    def _build_controls_and_tables(self, parent: tk.Frame) -> None:
        right = tk.Frame(parent, bg=APP_BG)
        right.grid(row=1, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(3, weight=1)

        # 1. Rounded Controls Card
        ctrl_card = RoundedCard(
            right,
            outer_bg=APP_BG,
            fill=CARD_BG,
            border=CARD_BORDER,
            radius=RADIUS_CARD,
            padx=14,
            pady=12,
            auto_height=True,
        )
        ctrl_card.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        input_row = tk.Frame(ctrl_card.body, bg=CARD_BG)
        input_row.pack(fill="x")
        input_row.columnconfigure(1, weight=1, minsize=90)

        tk.Label(
            input_row,
            text="Plate Number:",
            bg=CARD_BG,
            fg=TEXT_PRIMARY,
            font=FONTS["body_bold"],
        ).grid(row=0, column=0, sticky="w", padx=(0, 8))

        self.plate_input = RoundedEntry(
            input_row,
            textvariable=self.plate_var,
            outer_bg=CARD_BG,
            radius=RADIUS_INPUT,
            width=10,
        )
        self.plate_input.grid(row=0, column=1, sticky="ew", padx=(0, 8))
        self.plate_entry = self.plate_input.entry

        self.arrive_btn = RoundedButton(
            input_row,
            text="Arrive ('a')",
            command=self.on_arrive,
            outer_bg=CARD_BG,
            bg=ARRIVE_BG,
            hover_bg=ARRIVE_HOVER,
            fg="#FFFFFF",
            radius=RADIUS_BUTTON,
            padx=13,
            pady=7,
        )
        self.arrive_btn.grid(row=0, column=2, sticky="e", padx=(0, 6))

        self.depart_btn = RoundedButton(
            input_row,
            text="Depart ('d')",
            command=self.on_depart,
            outer_bg=CARD_BG,
            bg=DEPART_BG,
            hover_bg=DEPART_HOVER,
            fg="#FFFFFF",
            radius=RADIUS_BUTTON,
            padx=13,
            pady=7,
        )
        self.depart_btn.grid(row=0, column=3, sticky="e")

        util_row = tk.Frame(ctrl_card.body, bg=CARD_BG)
        util_row.pack(fill="x", pady=(10, 0))
        util_row.columnconfigure(2, weight=1)

        self.sample_btn = RoundedButton(
            util_row,
            text="Load C1–C6 Sample",
            command=self.on_load_sample,
            outer_bg=CARD_BG,
            bg=SAMPLE_BG,
            hover_bg=SAMPLE_HOVER,
            fg="#FFFFFF",
            radius=RADIUS_BUTTON,
            padx=11,
            pady=5,
        )
        self.sample_btn.grid(row=0, column=0, sticky="w", padx=(0, 6))

        self.reset_btn = RoundedButton(
            util_row,
            text="Reset Garage",
            command=self.on_reset,
            outer_bg=CARD_BG,
            bg=SECONDARY_BG,
            hover_bg=SECONDARY_HOVER,
            fg=SECONDARY_FG,
            radius=RADIUS_BUTTON,
            padx=11,
            pady=5,
        )
        self.reset_btn.grid(row=0, column=1, sticky="w", padx=(0, 10))

        self.anim_check = ttk.Checkbutton(
            util_row,
            text="Animate",
            variable=self.animate_var,
            style="App.TCheckbutton",
        )
        self.anim_check.grid(row=0, column=2, sticky="w")

        self.skip_anim_btn = RoundedButton(
            util_row,
            text="Skip",
            command=self.skip_animation,
            outer_bg=CARD_BG,
            bg=SECONDARY_BG,
            hover_bg=SECONDARY_HOVER,
            fg=SECONDARY_FG,
            radius=RADIUS_BUTTON,
            padx=12,
            pady=5,
        )
        self.skip_anim_btn.configure(state="disabled")
        self.skip_anim_btn.grid(row=0, column=3, sticky="e")

        tk.Label(
            ctrl_card.body,
            text="Shortcuts: Enter = Arrive  •  Ctrl+D = Depart  •  Click row to fill",
            bg=CARD_BG,
            fg=TEXT_MUTED,
            font=FONTS["small"],
            anchor="w",
        ).pack(fill="x", pady=(8, 0))

        # 2. Rounded Transaction Feedback Banner
        self.banner_frame = RoundedCard(
            right,
            outer_bg=APP_BG,
            fill=BANNER_NEUTRAL[0],
            border=BANNER_NEUTRAL[1],
            radius=RADIUS_CARD,
            padx=12,
            pady=10,
            auto_height=True,
        )
        self.banner_frame.grid(row=1, column=0, sticky="ew", pady=(0, 10))

        self.status_tag_label = RoundedBadge(
            self.banner_frame.body,
            text="READY",
            outer_bg=BANNER_NEUTRAL[0],
            bg=BANNER_NEUTRAL[3],
            fg="#FFFFFF",
            font=FONTS["section_label"],
            padx=9,
            pady=3,
            radius=8,
        )
        self.status_tag_label.pack(side="left", anchor="nw", padx=(0, 10), pady=(1, 0))

        self.headline_label = tk.Label(
            self.banner_frame.body,
            text="Enter a plate number (e.g., C1 or ABC-1234) and click Arrive ('a') or Depart ('d').",
            bg=BANNER_NEUTRAL[0],
            fg=BANNER_NEUTRAL[2],
            font=FONTS["body_bold"],
            justify="left",
            anchor="w",
            wraplength=460,
        )
        self.headline_label.pack(side="left", fill="x", expand=True)
        self.banner_frame.bind("<Configure>", self._on_banner_resize, add="+")

        # 3. Rounded Maneuver Trace & Chronological Log Card
        trace_card = RoundedCard(
            right,
            outer_bg=APP_BG,
            fill=CARD_BG,
            border=CARD_BORDER,
            radius=RADIUS_CARD,
            padx=12,
            pady=10,
            auto_height=True,
        )
        trace_card.grid(row=2, column=0, sticky="ew", pady=(0, 10))

        self.log_notebook = ttk.Notebook(trace_card.body, style="App.TNotebook")
        self.log_notebook.pack(fill="both", expand=True)

        # Tab 1: Latest Maneuver Trace
        trace_tab = tk.Frame(self.log_notebook, bg=SUBTLE_BG)
        self.log_notebook.add(trace_tab, text="Maneuver Trace")

        self.trace_text = tk.Text(
            trace_tab,
            height=6,
            bg=SUBTLE_BG,
            fg=TEXT_PRIMARY,
            font=FONTS["mono"],
            relief="flat",
            wrap="word",
            padx=8,
            pady=6,
            state="disabled",
        )
        trace_scroll = ttk.Scrollbar(trace_tab, orient="vertical", command=self.trace_text.yview)
        self.trace_text.configure(yscrollcommand=trace_scroll.set)
        self.trace_text.pack(side="left", fill="both", expand=True)
        trace_scroll.pack(side="right", fill="y")

        self.trace_text.tag_configure("pop_step", foreground="#B91C1C")
        self.trace_text.tag_configure("push_step", foreground="#047857")
        self.trace_text.tag_configure("info_step", foreground=TEXT_SECONDARY)
        self.trace_text.tag_configure(
            "active_step",
            background="#FEF3C7",
            foreground="#78350F",
            font=FONTS["mono_bold"],
        )

        # Tab 2: Full Chronological Log
        log_tab = tk.Frame(self.log_notebook, bg=SUBTLE_BG)
        self.log_notebook.add(log_tab, text="Transaction Log (0)")
        self._log_tab_ref = log_tab

        self.log_text = tk.Text(
            log_tab,
            height=6,
            bg=SUBTLE_BG,
            fg=TEXT_PRIMARY,
            font=FONTS["mono"],
            relief="flat",
            wrap="word",
            padx=8,
            pady=6,
            state="disabled",
        )
        log_scroll = ttk.Scrollbar(log_tab, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scroll.set)
        self.log_text.pack(side="left", fill="both", expand=True)
        log_scroll.pack(side="right", fill="y")

        # 4. Rounded Car Arrival & Departure Counters Table Card
        table_card = RoundedCard(
            right,
            outer_bg=APP_BG,
            fill=CARD_BG,
            border=CARD_BORDER,
            radius=RADIUS_CARD,
            padx=12,
            pady=10,
            auto_height=False,
        )
        table_card.grid(row=3, column=0, sticky="nsew")
        table_card.body.columnconfigure(0, weight=1)
        table_card.body.rowconfigure(1, weight=1)

        table_hdr = tk.Frame(table_card.body, bg=CARD_BG)
        table_hdr.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))

        tk.Label(
            table_hdr,
            text="All Cars Arrival & Departure Counters",
            bg=CARD_BG,
            fg=TEXT_PRIMARY,
            font=FONTS["card_title"],
            anchor="w",
        ).pack(side="left")

        self.records_count_label = tk.Label(
            table_hdr,
            text="0 car(s) recorded",
            bg=CARD_BG,
            fg=TEXT_MUTED,
            font=FONTS["small"],
            anchor="e",
        )
        self.records_count_label.pack(side="right")

        columns = ("plate", "arrivals", "departures", "status")
        self.counters_tree = ttk.Treeview(
            table_card.body,
            columns=columns,
            show="headings",
            style="App.Treeview",
            selectmode="browse",
        )
        self.counters_tree.heading("plate", text="Plate Number")
        self.counters_tree.heading("arrivals", text="Arrivals")
        self.counters_tree.heading("departures", text="Departures")
        self.counters_tree.heading("status", text="Current Status")

        self.counters_tree.column("plate", width=115, minwidth=85, anchor="w")
        self.counters_tree.column("arrivals", width=70, minwidth=60, anchor="center")
        self.counters_tree.column("departures", width=80, minwidth=65, anchor="center")
        self.counters_tree.column("status", width=155, minwidth=120, anchor="w")

        self.counters_tree.tag_configure("parked", foreground="#065F46")
        self.counters_tree.tag_configure("departed", foreground=TEXT_MUTED)

        tree_scroll = ttk.Scrollbar(
            table_card.body,
            orient="vertical",
            command=self.counters_tree.yview,
        )
        self.counters_tree.configure(yscrollcommand=tree_scroll.set)
        self.counters_tree.grid(row=1, column=0, sticky="nsew")
        tree_scroll.grid(row=1, column=1, sticky="ns")
        self.counters_tree.bind("<<TreeviewSelect>>", self._on_table_select)

    def _bind_shortcuts(self) -> None:
        self.plate_entry.bind("<Return>", lambda _e: self.on_arrive())
        self.plate_entry.bind("<KP_Enter>", lambda _e: self.on_arrive())
        self.plate_entry.bind("<Control-d>", self._handle_ctrl_d)
        self.plate_entry.bind("<Control-D>", self._handle_ctrl_d)
        self.bind("<Control-d>", self._handle_ctrl_d)
        self.bind("<Control-D>", self._handle_ctrl_d)
        self.bind("<Destroy>", self._on_destroy)

        toplevel = self.winfo_toplevel()
        if toplevel is not None:
            toplevel._active_cs1_view = self  # type: ignore[attr-defined]
            if not getattr(toplevel, "_cs1_ctrl_d_bound", False):
                toplevel._cs1_ctrl_d_bound = True  # type: ignore[attr-defined]

                def _dispatch_ctrl_d(_event: tk.Event) -> Optional[str]:
                    view = getattr(toplevel, "_active_cs1_view", None)
                    if view is not None and view.winfo_exists() and view.winfo_ismapped():
                        view.on_depart()
                        return "break"
                    return None

                toplevel.bind("<Control-d>", _dispatch_ctrl_d, add="+")
                toplevel.bind("<Control-D>", _dispatch_ctrl_d, add="+")

    def _handle_ctrl_d(self, _event: tk.Event) -> str:
        self.on_depart()
        return "break"

    def _on_destroy(self, event: tk.Event) -> None:
        if event.widget is self:
            self._cancel_animation_timer()
            if self._focus_after_id is not None:
                try:
                    self.after_cancel(self._focus_after_id)
                except tk.TclError:
                    pass
                self._focus_after_id = None
            try:
                toplevel = self.winfo_toplevel()
                if getattr(toplevel, "_active_cs1_view", None) is self:
                    toplevel._active_cs1_view = None  # type: ignore[attr-defined]
            except tk.TclError:
                pass

    def _focus_entry(self) -> None:
        self._focus_after_id = None
        if self.winfo_exists():
            self.plate_entry.focus_set()

    def _on_banner_resize(self, event: tk.Event) -> None:
        wrap = max(220, event.width - 135)
        self.headline_label.configure(wraplength=wrap)

    def _on_table_select(self, _event: tk.Event) -> None:
        selected = self.counters_tree.selection()
        if not selected:
            return
        values = self.counters_tree.item(selected[0], "values")
        if values:
            self.plate_var.set(str(values[0]))
            self.plate_entry.focus_set()
            self.plate_entry.icursor("end")

    # ------------------------------------------------------------------
    # User Actions (Bound Strictly to Public PUPParkingGarage API)
    # ------------------------------------------------------------------

    def on_arrive(self) -> None:
        """Handles Arrival ('a') transaction."""
        self._execute_transaction("a")

    def on_depart(self) -> None:
        """Handles Departure ('d') transaction."""
        self._execute_transaction("d")

    def on_load_sample(self) -> None:
        """Loads Engr. Lorico's C1..C6 initial garage state."""
        self.skip_animation()
        results = self.service.load_lecture_sample()
        last = results[-1] if results else None
        if last is not None:
            summary = TransactionResult(
                success=True,
                action="a",
                plate_number="C1..C6",
                headline=(
                    "SAMPLE LOADED: Parked C1 through C6 (Engr. Lorico's initial state). "
                    f"Occupied: {last.occupied_slots}/{self.service.capacity} | "
                    f"Available: {last.available_slots}."
                ),
                maneuver_steps=[r.maneuver_steps[0] for r in results if r.maneuver_steps],
                occupied_slots=last.occupied_slots,
                available_slots=last.available_slots,
                car_record=last.car_record,
            )
        else:
            summary = None
        self.plate_var.set("")
        self._sync_from_service(summary)
        self._focus_entry()

    def on_reset(self) -> None:
        """Clears the garage and resets all car counters."""
        self.skip_animation()
        self.service.reset()
        self.plate_var.set("")
        reset_result = TransactionResult(
            success=True,
            action="reset",
            plate_number="",
            headline=(
                f"GARAGE RESET: Cleared all slots and counters "
                f"({self.service.capacity} available slots)."
            ),
            maneuver_steps=[],
            occupied_slots=0,
            available_slots=self.service.capacity,
            car_record=None,
        )
        self._sync_from_service(reset_result)
        self._focus_entry()

    def _execute_transaction(self, action: str) -> None:
        self.skip_animation()

        pre_slots = self._snapshot_car_tuples()
        plate = self.plate_var.get()
        result = self.service.process_transaction(plate, action)
        if result.success:
            self.plate_var.set("")

        self._last_result = result

        if (
            result.success
            and self.animate_var.get()
            and (result.maneuver_events or result.maneuver_steps)
        ):
            frames = self._build_animation_frames(pre_slots, result)
            if frames:
                self._start_animation(frames, action)
                self._focus_entry()
                return

        self._refresh_status_widgets(result)
        self._sync_canvas_from_service(result)
        self._focus_entry()

    # ------------------------------------------------------------------
    # State Synchronization & Widget Refresh
    # ------------------------------------------------------------------

    def refresh_ui(self, result: Optional[TransactionResult] = None) -> None:
        """Public refresh method updating badges, banner, trace, table, and canvas."""
        self.skip_animation()
        self._sync_from_service(result)

    def _sync_from_service(self, result: Optional[TransactionResult]) -> None:
        self._last_result = result
        self._refresh_status_widgets(result)
        self._sync_canvas_from_service(result)

    def _snapshot_car_tuples(self) -> List[CarTuple]:
        slots = self.service.get_stack_slots(top_first=False)
        items: List[CarTuple] = []
        for _slot_no, plate, rec in slots:
            if plate is not None and rec is not None:
                items.append((plate, rec.arrivals, rec.departures))
        return items

    def _sync_canvas_from_service(self, result: Optional[TransactionResult]) -> None:
        self._display_garage = self._snapshot_car_tuples()
        self._display_temp = []
        self._exiting_plate = None
        self._entering_plate = None
        self._highlighted_plate = None
        self._active_step_idx = None

        occ = self.service.garage_stack.size()
        cap = self.service.capacity
        if result is not None and not result.success:
            self._canvas_caption = f"Rejected — {occ}/{cap} occupied"
        else:
            self._canvas_caption = f"Garage synced — {occ}/{cap} occupied"

        self._refresh_trace_panel(result, active_step_idx=None)
        self._redraw_canvas()

    def _update_header_badges(self, occ: int, cap: int, top_plate: Optional[str]) -> None:
        avail = max(0, cap - occ)
        if occ >= cap:
            occ_bg, occ_fg = BADGE_FULL
        elif occ >= max(1, cap - 2):
            occ_bg, occ_fg = BADGE_WARN
        elif occ > 0:
            occ_bg, occ_fg = BADGE_OK
        else:
            occ_bg, occ_fg = BADGE_NEUTRAL

        self.occupied_badge.configure(
            text=f"Occupied: {occ}/{cap}",
            bg=occ_bg,
            fg=occ_fg,
        )

        avail_bg, avail_fg = BADGE_FULL if avail == 0 else BADGE_NEUTRAL
        self.available_badge.configure(
            text=f"Available: {avail}",
            bg=avail_bg,
            fg=avail_fg,
        )

        top_text = f"TOP: {top_plate} (Slot #{occ})" if top_plate else "TOP: EMPTY (-1)"
        self.top_badge.configure(text=top_text)

    def _refresh_status_widgets(self, result: Optional[TransactionResult]) -> None:
        occ = self.service.garage_stack.size()
        cap = self.service.capacity
        cars = self.service.garage_stack.snapshot_bottom_to_top()
        self._update_header_badges(occ, cap, cars[-1] if cars else None)

        if result is None:
            bg, border, fg, tag_bg = BANNER_NEUTRAL
            tag_text = "READY"
            headline = "Enter a plate number (e.g., C1 or ABC-1234) and click Arrive ('a') or Depart ('d')."
        elif result.success:
            bg, border, fg, tag_bg = BANNER_SUCCESS
            tag_text = "OK"
            headline = result.headline
        else:
            bg, border, fg, tag_bg = BANNER_ERROR
            tag_text = "REJECTED"
            headline = result.headline

        self.banner_frame.set_style(fill=bg, border=border)
        self.status_tag_label.configure(text=tag_text, bg=tag_bg, outer_bg=bg)
        self.headline_label.configure(text=headline, bg=bg, fg=fg)

        self._refresh_trace_panel(result, active_step_idx=self._active_step_idx)
        self._refresh_transaction_log()
        self._refresh_counters_table()

    def _refresh_trace_panel(
        self,
        result: Optional[TransactionResult],
        active_step_idx: Optional[int],
    ) -> None:
        self.trace_text.configure(state="normal")
        self.trace_text.delete("1.0", "end")

        if result is None:
            self.trace_text.insert(
                "end",
                "No maneuvers recorded yet. Perform an Arrival or Departure or load C1–C6.",
                "info_step",
            )
        elif not result.maneuver_steps:
            self.trace_text.insert("end", result.headline, "info_step")
        else:
            for idx, step in enumerate(result.maneuver_steps):
                line = f"{idx + 1:02d}. {step}\n"
                if active_step_idx is not None and idx == active_step_idx:
                    tag = "active_step"
                elif step.startswith("POP"):
                    tag = "pop_step"
                elif step.startswith("PUSH"):
                    tag = "push_step"
                else:
                    tag = "info_step"
                self.trace_text.insert("end", line, tag)

            if active_step_idx is not None:
                self.trace_text.see(f"{active_step_idx + 1}.0")

        self.trace_text.configure(state="disabled")

    def _refresh_transaction_log(self) -> None:
        entries = self.service.transaction_log
        self.log_notebook.tab(self._log_tab_ref, text=f"Transaction Log ({len(entries)})")

        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        if not entries:
            self.log_text.insert("end", "(No transactions recorded yet.)")
        else:
            for idx, entry in enumerate(entries, start=1):
                self.log_text.insert("end", f"{idx:02d}. {entry}\n")
            self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _refresh_counters_table(self) -> None:
        for item in self.counters_tree.get_children():
            self.counters_tree.delete(item)

        records = self.service.get_all_records()
        self.records_count_label.configure(text=f"{len(records)} car(s) recorded")

        for rec, slot_no in records:
            if rec.currently_parked and slot_no is not None:
                status = f"Parked (Slot #{slot_no})"
                row_tag = "parked"
            else:
                status = "Departed Garage"
                row_tag = "departed"

            self.counters_tree.insert(
                "",
                "end",
                values=(rec.plate_number, rec.arrivals, rec.departures, status),
                tags=(row_tag,),
            )

    # ------------------------------------------------------------------
    # Step-by-Step LIFO Maneuver Animation (Driven by result.maneuver_steps)
    # ------------------------------------------------------------------

    def _build_animation_frames(
        self,
        initial_garage: List[CarTuple],
        result: TransactionResult,
    ) -> List[Dict[str, Any]]:
        garage_sim: List[CarTuple] = list(initial_garage)
        temp_sim: List[CarTuple] = []
        frames: List[Dict[str, Any]] = []

        if result.maneuver_events:
            for ev in result.maneuver_events:
                idx = ev.step_index
                plate = ev.plate_number
                arr, dep = ev.arrivals, ev.departures
                step_text = (
                    result.maneuver_steps[idx]
                    if 0 <= idx < len(result.maneuver_steps)
                    else plate
                )
                if ev.kind == "arrive":
                    frames.append(
                        {
                            "garage": list(garage_sim),
                            "temp": list(temp_sim),
                            "entering": plate,
                            "exiting": None,
                            "highlighted": plate,
                            "step_idx": idx,
                            "caption": f"Step {idx + 1}: Car [{plate}] entering Single Gate...",
                        }
                    )
                    garage_sim.append((plate, arr, dep))
                    frames.append(
                        {
                            "garage": list(garage_sim),
                            "temp": list(temp_sim),
                            "entering": None,
                            "exiting": None,
                            "highlighted": plate,
                            "step_idx": idx,
                            "caption": f"Step {idx + 1}: {step_text}",
                        }
                    )
                elif ev.kind == "temp_exit":
                    if garage_sim:
                        garage_sim.pop()
                    temp_sim.append((plate, arr, dep))
                    frames.append(
                        {
                            "garage": list(garage_sim),
                            "temp": list(temp_sim),
                            "entering": None,
                            "exiting": None,
                            "highlighted": plate,
                            "step_idx": idx,
                            "caption": f"Step {idx + 1}: Blocker [{plate}] POPped to Temp Street (D:{dep})",
                        }
                    )
                elif ev.kind == "depart":
                    if garage_sim:
                        garage_sim.pop()
                    frames.append(
                        {
                            "garage": list(garage_sim),
                            "temp": list(temp_sim),
                            "entering": None,
                            "exiting": plate,
                            "highlighted": plate,
                            "step_idx": idx,
                            "caption": f"Step {idx + 1}: Target [{plate}] PERMANENTLY DEPARTED gate!",
                        }
                    )
                elif ev.kind == "return":
                    if temp_sim:
                        temp_sim.pop()
                    garage_sim.append((plate, arr, dep))
                    frames.append(
                        {
                            "garage": list(garage_sim),
                            "temp": list(temp_sim),
                            "entering": None,
                            "exiting": None,
                            "highlighted": plate,
                            "step_idx": idx,
                            "caption": f"Step {idx + 1}: Blocker [{plate}] returned to Slot #{len(garage_sim)} (A:{arr})",
                        }
                    )
            return frames

        # Fallback regex parsing if a custom service does not emit maneuver_events
        for idx, step in enumerate(result.maneuver_steps):
            m_arr = re.search(
                r"^PUSH\(Garage,\s*(.+?)\)\s*->\s*Parked.*\[Arrivals:\s*(\d+),\s*Departures:\s*(\d+)\]",
                step,
            )
            if m_arr:
                plate = m_arr.group(1).strip()
                arr, dep = int(m_arr.group(2)), int(m_arr.group(3))
                frames.append(
                    {
                        "garage": list(garage_sim),
                        "temp": list(temp_sim),
                        "entering": plate,
                        "exiting": None,
                        "highlighted": plate,
                        "step_idx": idx,
                        "caption": f"Step {idx + 1}: Car [{plate}] entering Single Gate...",
                    }
                )
                garage_sim.append((plate, arr, dep))
                frames.append(
                    {
                        "garage": list(garage_sim),
                        "temp": list(temp_sim),
                        "entering": None,
                        "exiting": None,
                        "highlighted": plate,
                        "step_idx": idx,
                        "caption": f"Step {idx + 1}: {step}",
                    }
                )
                continue

            m_temp_out = re.search(
                r"^POP\(Garage\)\s*->\s*Car \[(.+?)\]\s+temporarily exited.*\(Arrivals:\s*(\d+),\s*Departures:\s*(\d+)\)",
                step,
            )
            if m_temp_out:
                plate = m_temp_out.group(1)
                arr, dep = int(m_temp_out.group(2)), int(m_temp_out.group(3))
                if garage_sim:
                    garage_sim.pop()
                temp_sim.append((plate, arr, dep))
                frames.append(
                    {
                        "garage": list(garage_sim),
                        "temp": list(temp_sim),
                        "entering": None,
                        "exiting": None,
                        "highlighted": plate,
                        "step_idx": idx,
                        "caption": f"Step {idx + 1}: Blocker [{plate}] POPped to Temp Street (D:{dep})",
                    }
                )
                continue

            m_perm = re.search(
                r"^POP\(Garage\)\s*->\s*Car \[(.+?)\]\s+PERMANENTLY DEPARTED.*\(Arrivals:\s*(\d+),\s*Departures:\s*(\d+)\)",
                step,
            )
            if m_perm:
                plate = m_perm.group(1)
                if garage_sim:
                    garage_sim.pop()
                frames.append(
                    {
                        "garage": list(garage_sim),
                        "temp": list(temp_sim),
                        "entering": None,
                        "exiting": plate,
                        "highlighted": plate,
                        "step_idx": idx,
                        "caption": f"Step {idx + 1}: Target [{plate}] PERMANENTLY DEPARTED gate!",
                    }
                )
                continue

            m_ret = re.search(
                r"^PUSH\(Garage\)\s*->\s*Car \[(.+?)\]\s+returned into garage.*\(Arrivals:\s*(\d+),\s*Departures:\s*(\d+)\)",
                step,
            )
            if m_ret:
                plate = m_ret.group(1)
                arr, dep = int(m_ret.group(2)), int(m_ret.group(3))
                if temp_sim:
                    temp_sim.pop()
                garage_sim.append((plate, arr, dep))
                frames.append(
                    {
                        "garage": list(garage_sim),
                        "temp": list(temp_sim),
                        "entering": None,
                        "exiting": None,
                        "highlighted": plate,
                        "step_idx": idx,
                        "caption": f"Step {idx + 1}: Blocker [{plate}] returned to Slot #{len(garage_sim)} (A:{arr})",
                    }
                )
                continue

        return frames

    def _start_animation(self, frames: List[Dict[str, Any]], action: str) -> None:
        self._animating = True
        self._anim_frames = frames
        self._anim_index = 0
        self._anim_delay_ms = (
            self.ARRIVAL_FRAME_MS if action == "a" else self.DEPARTURE_FRAME_MS
        )
        bg, border, fg, tag_bg = BANNER_ANIMATING
        self.banner_frame.set_style(fill=bg, border=border)
        self.status_tag_label.configure(text="ANIMATING", bg=tag_bg, outer_bg=bg)
        self.headline_label.configure(bg=bg, fg=fg)
        self.skip_anim_btn.configure(state="normal")
        self._step_animation()

    def _step_animation(self) -> None:
        if not self.winfo_exists():
            return

        if not self._animating or self._anim_index >= len(self._anim_frames):
            self._finish_animation()
            return

        frame = self._anim_frames[self._anim_index]
        self._anim_index += 1

        self._display_garage = frame["garage"]
        self._display_temp = frame["temp"]
        self._entering_plate = frame["entering"]
        self._exiting_plate = frame["exiting"]
        self._highlighted_plate = frame["highlighted"]
        self._active_step_idx = frame["step_idx"]
        self._canvas_caption = frame["caption"]

        top_plate = self._display_garage[-1][0] if self._display_garage else None
        self._update_header_badges(
            len(self._display_garage),
            self.service.capacity,
            top_plate,
        )
        self.headline_label.configure(text=frame["caption"])
        self._refresh_trace_panel(self._last_result, active_step_idx=self._active_step_idx)
        self._redraw_canvas()

        self._anim_after_id = self.after(self._anim_delay_ms, self._step_animation)

    def _finish_animation(self) -> None:
        self._cancel_animation_timer()
        self._animating = False
        self._anim_frames = []
        self._anim_index = 0
        if self.winfo_exists():
            self.skip_anim_btn.configure(state="disabled")
            self._active_step_idx = None
            self._refresh_status_widgets(self._last_result)
            self._sync_canvas_from_service(self._last_result)

    def skip_animation(self) -> None:
        """Immediately completes any in-flight canvas animation and syncs to live state."""
        if self._animating or self._anim_after_id is not None:
            self._finish_animation()

    def _cancel_animation_timer(self) -> None:
        if self._anim_after_id is not None:
            try:
                self.after_cancel(self._anim_after_id)
            except tk.TclError:
                pass
            self._anim_after_id = None

    # ------------------------------------------------------------------
    # Rounded Canvas Rendering (10-Slot LIFO Stack + Temp Holding Street)
    # ------------------------------------------------------------------

    def _redraw_canvas(self) -> None:
        c = self.canvas
        c.delete("all")

        w = c.winfo_width() if c.winfo_width() > 20 else 440
        h = c.winfo_height() if c.winfo_height() > 20 else 560
        cap = self.service.capacity

        # Rounded dark asphalt backdrop inside the white card
        draw_rounded_rect(
            c,
            0,
            0,
            w,
            h,
            radius=10,
            fill=GARAGE_BG,
            outline="",
            width=0,
        )

        pad = 14
        col_gap = 12
        garage_w = int((w - 2 * pad - col_gap) * 0.65)
        street_w = (w - 2 * pad - col_gap) - garage_w

        gx0 = pad
        gx1 = gx0 + garage_w
        sx0 = gx1 + col_gap
        sx1 = sx0 + street_w

        # Top Section Headers
        c.create_text(
            gx0 + 4,
            12,
            text=f"GARAGE STACK (MAX = {cap})",
            fill="#F8FAFC",
            font=FONTS["canvas_title"],
            anchor="nw",
        )
        c.create_text(
            sx0 + 4,
            12,
            text="TEMP STREET",
            fill="#F8FAFC",
            font=FONTS["canvas_title"],
            anchor="nw",
        )
        c.create_text(
            sx0 + 4,
            30,
            text="(temp_stack)",
            fill="#94A3B8",
            font=FONTS["canvas_sub"],
            anchor="nw",
        )

        # Rounded Single Entrance / Exit Gate Banner
        gate_y0, gate_y1 = 36, 64
        draw_rounded_rect(
            c,
            gx0,
            gate_y0,
            gx1,
            gate_y1,
            radius=8,
            fill=GARAGE_GATE_BG,
            outline="#475569",
            width=1,
        )
        gate_label = (
            "▼ PUSH (Arrive)   SINGLE GATE   ▲ POP (Depart)"
            if garage_w >= 295
            else "▼ PUSH   SINGLE GATE   ▲ POP"
        )
        c.create_text(
            (gx0 + gx1) / 2,
            (gate_y0 + gate_y1) / 2,
            text=gate_label,
            fill=PUP_GOLD,
            font=FONTS["small_bold"] if garage_w >= 260 else FONTS["canvas_sub"],
        )

        # Vertical Geometry for Slots + Dead-End + Caption
        slots_top = 72
        dead_end_h = 26
        caption_h = 28
        slots_bottom = h - dead_end_h - caption_h - 14
        slot_h = max(16.0, (slots_bottom - slots_top) / cap)
        actual_slots_bottom = slots_top + slot_h * cap

        # Rounded Garage Outer Shell
        draw_rounded_rect(
            c,
            gx0,
            slots_top - 2,
            gx1,
            actual_slots_bottom + 2,
            radius=10,
            fill=GARAGE_PANEL_BG,
            outline="#334155",
            width=1,
        )

        top_idx = len(self._display_garage) - 1
        label_w = 34
        bay_x0 = gx0 + label_w + 6
        bay_x1 = gx1 - 8

        for slot_no in range(cap, 0, -1):
            idx = slot_no - 1
            row_i = cap - slot_no
            y0 = slots_top + row_i * slot_h + 2
            y1 = slots_top + (row_i + 1) * slot_h - 2
            cy = (y0 + y1) / 2

            c.create_text(
                gx0 + label_w / 2 + 3,
                cy,
                text=f"S{slot_no:02d}",
                fill="#94A3B8",
                font=FONTS["canvas_slot"],
            )

            if idx < len(self._display_garage):
                plate, arr, dep = self._display_garage[idx]
                is_top = idx == top_idx
                is_bottom = slot_no == 1
                is_highlighted = plate == self._highlighted_plate

                outline = (
                    HIGHLIGHT_OUTLINE
                    if is_highlighted
                    else (TOP_BADGE_BG if is_top else "#475569")
                )
                outline_w = 2 if (is_top or is_highlighted) else 1

                draw_rounded_rect(
                    c,
                    bay_x0,
                    y0,
                    bay_x1,
                    y1,
                    radius=RADIUS_SLOT,
                    fill="#111827",
                    outline=outline,
                    width=outline_w,
                )

                car_right = bay_x1 - (48 if (is_top or is_bottom) else 8)
                self._draw_car(
                    x0=bay_x0 + 6,
                    y0=y0 + 3,
                    x1=car_right,
                    y1=y1 - 3,
                    plate=plate,
                    meta=f"A:{arr} D:{dep}",
                )

                if is_top:
                    self._draw_slot_tag(
                        x1=bay_x1 - 5,
                        cy=cy,
                        text="TOP",
                        bg=TOP_BADGE_BG,
                        fg=TOP_BADGE_FG,
                    )
                elif is_bottom:
                    self._draw_slot_tag(
                        x1=bay_x1 - 5,
                        cy=cy,
                        text="BOT",
                        bg="#334155",
                        fg="#E2E8F0",
                    )
            else:
                draw_rounded_rect(
                    c,
                    bay_x0,
                    y0,
                    bay_x1,
                    y1,
                    radius=RADIUS_SLOT,
                    fill=GARAGE_BAY_EMPTY,
                    outline=GARAGE_BAY_BORDER,
                    width=1,
                    dash=(4, 3),
                )
                c.create_text(
                    (bay_x0 + bay_x1) / 2,
                    cy,
                    text="[ EMPTY ]",
                    fill="#64748B",
                    font=FONTS["canvas_meta"],
                )

        # Rounded Dead-End Wall below Slot 01 (clamped above bottom caption bar)
        wall_y0 = actual_slots_bottom + 4
        wall_y1 = min(wall_y0 + dead_end_h, h - caption_h - 8)
        draw_rounded_rect(
            c,
            gx0,
            wall_y0,
            gx1,
            wall_y1,
            radius=8,
            fill=GARAGE_DEAD_END_BG,
            outline="#B91C1C",
            width=1,
        )
        for sx in range(gx0 + 10, gx0 + 28, 8):
            c.create_line(
                sx, wall_y1 - 3, sx + 6, wall_y0 + 3,
                fill=GARAGE_DEAD_END_STRIPE, width=2,
            )
        for sx in range(gx1 - 28, gx1 - 10, 8):
            c.create_line(
                sx, wall_y1 - 3, sx + 6, wall_y0 + 3,
                fill=GARAGE_DEAD_END_STRIPE, width=2,
            )
        c.create_text(
            (gx0 + gx1) / 2,
            (wall_y0 + wall_y1) / 2,
            text="CLOSED DEAD-END WALL",
            fill="#FFFFFF",
            font=FONTS["small_bold"],
        )

        # Right Panel: Rounded Gate Transition Box + Temp Holding Street
        gate_lane_y0 = 46
        gate_lane_y1 = 92
        if self._exiting_plate:
            draw_rounded_rect(
                c,
                sx0,
                gate_lane_y0,
                sx1,
                gate_lane_y1,
                radius=8,
                fill="#450A0A",
                outline="#EF4444",
                width=2,
            )
            c.create_text(
                (sx0 + sx1) / 2,
                gate_lane_y0 + 10,
                text="EXITING GARAGE →",
                fill="#FCA5A5",
                font=FONTS["canvas_sub"],
            )
            self._draw_car(
                x0=sx0 + 8,
                y0=gate_lane_y0 + 18,
                x1=sx1 - 8,
                y1=gate_lane_y1 - 4,
                plate=self._exiting_plate,
                meta="OUT",
            )
        elif self._entering_plate:
            draw_rounded_rect(
                c,
                sx0,
                gate_lane_y0,
                sx1,
                gate_lane_y1,
                radius=8,
                fill="#064E3B",
                outline="#10B981",
                width=2,
            )
            c.create_text(
                (sx0 + sx1) / 2,
                gate_lane_y0 + 10,
                text="← ENTERING GATE",
                fill="#6EE7B7",
                font=FONTS["canvas_sub"],
            )
            self._draw_car(
                x0=sx0 + 8,
                y0=gate_lane_y0 + 18,
                x1=sx1 - 8,
                y1=gate_lane_y1 - 4,
                plate=self._entering_plate,
                meta="IN",
            )
        else:
            draw_rounded_rect(
                c,
                sx0,
                gate_lane_y0,
                sx1,
                gate_lane_y1,
                radius=8,
                fill=TEMP_STREET_BG,
                outline=TEMP_SLOT_BORDER,
                width=1,
                dash=(3, 3),
            )
            c.create_text(
                (sx0 + sx1) / 2,
                (gate_lane_y0 + gate_lane_y1) / 2,
                text="◄ Gate Driveway ►",
                fill="#64748B",
                font=FONTS["canvas_meta"],
            )

        # Rounded Temp Street Holding Lane
        street_y0 = gate_lane_y1 + 8
        street_y1 = wall_y1
        draw_rounded_rect(
            c,
            sx0,
            street_y0,
            sx1,
            street_y1,
            radius=10,
            fill=TEMP_STREET_BG,
            outline=TEMP_SLOT_BORDER,
            width=1,
        )

        if self._display_temp:
            temp_slot_h = min(
                38.0,
                (street_y1 - street_y0 - 16) / max(cap, len(self._display_temp)),
            )
            for idx, (plate, arr, dep) in enumerate(self._display_temp):
                ty1 = street_y1 - 8 - idx * temp_slot_h
                ty0 = ty1 - temp_slot_h + 4
                is_temp_top = idx == len(self._display_temp) - 1
                border = PUP_GOLD if is_temp_top else "#475569"
                draw_rounded_rect(
                    c,
                    sx0 + 6,
                    ty0,
                    sx1 - 6,
                    ty1,
                    radius=RADIUS_SLOT,
                    fill="#1E293B",
                    outline=border,
                    width=2 if is_temp_top else 1,
                )
                self._draw_car(
                    x0=sx0 + 10,
                    y0=ty0 + 3,
                    x1=sx1 - 10,
                    y1=ty1 - 3,
                    plate=plate,
                    meta="TEMP" if not is_temp_top else "TOP",
                )
        else:
            c.create_text(
                (sx0 + sx1) / 2,
                (street_y0 + street_y1) / 2,
                text=(
                    "Street Clear\n\n"
                    "When an inner car\n"
                    "departs, blocking cars\n"
                    "POP here temporarily\n"
                    "and PUSH back in."
                ),
                fill="#64748B",
                font=FONTS["canvas_sub"],
                justify="center",
            )

        # Rounded Bottom Live Caption Bar
        cap_y0 = h - caption_h - 4
        cap_y1 = h - 6
        draw_rounded_rect(
            c,
            pad,
            cap_y0,
            w - pad,
            cap_y1,
            radius=8,
            fill="#1E293B",
            outline=PUP_GOLD if self._animating else "#334155",
            width=1,
        )
        max_cap_chars = max(24, int((w - 2 * pad - 24) / 6.8))
        shown_caption = (
            self._canvas_caption
            if len(self._canvas_caption) <= max_cap_chars
            else self._canvas_caption[: max_cap_chars - 1] + "…"
        )
        c.create_text(
            pad + 10,
            (cap_y0 + cap_y1) / 2,
            text=shown_caption,
            fill="#FDE68A" if self._animating else "#CBD5E1",
            font=FONTS["canvas_meta"],
            anchor="w",
        )

    def _draw_car(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        plate: str,
        meta: str,
    ) -> None:
        c = self.canvas
        if x1 - x0 < 36 or y1 - y0 < 14:
            return

        body_fill, cabin_accent, text_fg = car_colors_for_plate(plate)

        # Rounded car body
        draw_rounded_rect(
            c,
            x0,
            y0 + 1,
            x1,
            y1 - 1,
            radius=RADIUS_CAR,
            fill=body_fill,
            outline="#0F172A",
            width=1,
        )

        # Rounded windshield / cabin accent strip
        if y1 - y0 >= 16:
            draw_rounded_rect(
                c,
                x0 + 4,
                y0 + 4,
                x0 + 10,
                y1 - 4,
                radius=2,
                fill=cabin_accent,
                outline="",
                width=0,
            )

        cy = (y0 + y1) / 2
        avail_w = x1 - x0
        if avail_w >= 118:
            max_chars = max(6, int((avail_w - 78) / 8))
            shown_plate = (
                plate if len(plate) <= max_chars else plate[: max_chars - 1] + "…"
            )
            c.create_text(
                x0 + 15,
                cy,
                text=shown_plate,
                fill=text_fg,
                font=FONTS["canvas_plate"],
                anchor="w",
            )
            c.create_text(
                x1 - 7,
                cy,
                text=meta,
                fill=cabin_accent,
                font=FONTS["canvas_meta"],
                anchor="e",
            )
        else:
            max_chars = max(5, int((avail_w - 18) / 7))
            shown_plate = (
                plate if len(plate) <= max_chars else plate[: max_chars - 1] + "…"
            )
            c.create_text(
                (x0 + x1 + 6) / 2,
                cy,
                text=shown_plate,
                fill=text_fg,
                font=FONTS["canvas_meta"],
                anchor="center",
            )

    def _draw_slot_tag(
        self,
        x1: float,
        cy: float,
        text: str,
        bg: str,
        fg: str,
    ) -> None:
        c = self.canvas
        tag_w = 34
        tag_h = 16
        draw_rounded_rect(
            c,
            x1 - tag_w,
            cy - tag_h / 2,
            x1,
            cy + tag_h / 2,
            radius=7,
            fill=bg,
            outline="",
            width=0,
        )
        c.create_text(
            x1 - tag_w / 2,
            cy,
            text=text,
            fill=fg,
            font=FONTS["section_label"],
        )
