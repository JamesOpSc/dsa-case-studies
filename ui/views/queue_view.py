"""
Tkinter testing view (`QueueView`) for Case Study 2: PUP Parking Garage (FIFO Queue).

Reuses the Case Study 1 Fluent Workbench (`ui.theme` and `ui.widgets`) on the
`dev` branch and communicates strictly via the public `PUPQueueGarage` service
contract (`process_transaction`, `load_lecture_sample`, `reset`,
`get_queue_slots`, `get_all_records`, and read-only `garage_queue` helpers).
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any, Dict, List, Optional, Tuple

from case_studies.case_study_1_parking_garage import TransactionResult
from case_studies.case_study_2_queue import PUPQueueGarage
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
    FRONT_BADGE_BG,
    FRONT_BADGE_FG,
    GARAGE_BAY_BORDER,
    GARAGE_BAY_EMPTY,
    GARAGE_BG,
    GARAGE_EXIT_GATE_BG,
    GARAGE_EXIT_GATE_BORDER,
    GARAGE_GATE_BG,
    GARAGE_PANEL_BG,
    HIGHLIGHT_OUTLINE,
    PUP_GOLD,
    RADIUS_BADGE,
    RADIUS_BUTTON,
    RADIUS_CARD,
    RADIUS_INPUT,
    RADIUS_SLOT,
    REAR_BADGE_BG,
    REAR_BADGE_FG,
    SAMPLE_BG,
    SAMPLE_HOVER,
    SECONDARY_BG,
    SECONDARY_FG,
    SECONDARY_HOVER,
    SUBTLE_BG,
    TEMP_SLOT_BORDER,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)
from ui.widgets import (
    RoundedBadge,
    RoundedButton,
    RoundedCard,
    RoundedEntry,
    draw_car_shape,
    draw_rounded_rect,
    draw_street_road,
)

# Tuple representation for rendered queue slot snapshots: (plate, arrivals, departures)
CarTuple = Tuple[str, int, int]


class QueueView(tk.Frame):
    """Interactive Tkinter testing workbench & FIFO queue visualizer for Case Study 2."""

    ARRIVAL_FRAME_MS = 240
    DEPARTURE_FRAME_MS = 380

    def __init__(self, parent: tk.Widget, service: PUPQueueGarage) -> None:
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
        self._canvas_caption: str = "Ready — Two-gate FIFO queue (REAR in → FRONT out)"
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

        self.endpoints_badge = RoundedBadge(
            badges,
            text="FRONT/REAR: EMPTY",
            outer_bg=APP_BG,
            bg=BADGE_NEUTRAL[0],
            fg=BADGE_NEUTRAL[1],
            font=FONTS["badge"],
            padx=12,
            pady=5,
            radius=RADIUS_BADGE,
        )
        self.endpoints_badge.pack(side="left")

        title_col = tk.Frame(header, bg=APP_BG)
        title_col.pack(side="left", fill="x", expand=True)

        tk.Label(
            title_col,
            text="Case Study 2: PUP Parking Garage (Queue)",
            bg=APP_BG,
            fg=TEXT_PRIMARY,
            font=FONTS["view_title"],
            anchor="w",
        ).pack(fill="x")

        tk.Label(
            title_col,
            text=(
                "Queue Algorithm (FIFO — First-In, First-Out)  •  "
                "Two-Gate Bay: REAR In → FRONT Out (Dev Testing UI)"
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
            text="FIFO Queue Bay & Holding Loop",
            bg=CARD_BG,
            fg=TEXT_PRIMARY,
            font=FONTS["card_title"],
            anchor="w",
        ).pack(side="left")

        tk.Label(
            card_header,
            text="REAR = In (Top)  •  FRONT = Out (P01)",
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
            text="Shortcuts: Enter = Enqueue ('a')  •  Ctrl+D = Dequeue ('d')  •  Click row to fill",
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
        self.counters_tree.column("status", width=165, minwidth=125, anchor="w")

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
            toplevel._active_cs2_view = self  # type: ignore[attr-defined]
            if not getattr(toplevel, "_cs2_ctrl_d_bound", False):
                toplevel._cs2_ctrl_d_bound = True  # type: ignore[attr-defined]

                def _dispatch_ctrl_d(_event: tk.Event) -> Optional[str]:
                    view = getattr(toplevel, "_active_cs2_view", None)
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
                if getattr(toplevel, "_active_cs2_view", None) is self:
                    toplevel._active_cs2_view = None  # type: ignore[attr-defined]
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
    # User Actions (Bound Strictly to Public PUPQueueGarage API)
    # ------------------------------------------------------------------

    def on_arrive(self) -> None:
        """Handles Arrival ('a') transaction via Queue ENQUEUE at REAR."""
        self._execute_transaction("a")

    def on_depart(self) -> None:
        """Handles Departure ('d') transaction via Queue DEQUEUE at FRONT."""
        self._execute_transaction("d")

    def on_load_sample(self) -> None:
        """Loads Card 2's C1..C6 initial queue state (C1 at FRONT, C6 at REAR)."""
        self.skip_animation()
        results = self.service.load_lecture_sample()
        last = results[-1] if results else None
        if last is not None:
            summary = TransactionResult(
                success=True,
                action="a",
                plate_number="C1..C6",
                headline=(
                    "SAMPLE LOADED: Enqueued C1..C6 (C1 at FRONT, C6 at REAR). "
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
        """Clears the queue garage and resets all car counters."""
        self.skip_animation()
        self.service.reset()
        self.plate_var.set("")
        reset_result = TransactionResult(
            success=True,
            action="reset",
            plate_number="",
            headline=(
                f"QUEUE RESET: Cleared all slots and counters "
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
            and result.maneuver_events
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
        slots = self.service.get_queue_slots(rear_first=False)
        items: List[CarTuple] = []
        for _pos_no, plate, rec in slots:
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

        occ = self.service.garage_queue.size()
        cap = self.service.capacity
        if result is not None and not result.success:
            self._canvas_caption = f"Rejected — {occ}/{cap} occupied"
        else:
            self._canvas_caption = f"Queue synced — {occ}/{cap} occupied"

        self._refresh_trace_panel(result, active_step_idx=None)
        self._redraw_canvas()

    @staticmethod
    def _short_plate(plate: str, max_len: int = 8) -> str:
        return plate if len(plate) <= max_len else plate[: max_len - 1] + "…"

    def _update_header_badges(
        self,
        occ: int,
        cap: int,
        front_plate: Optional[str],
        rear_plate: Optional[str],
    ) -> None:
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

        if front_plate is None or rear_plate is None or occ == 0:
            ep_text = "FRONT/REAR: EMPTY"
        elif occ == 1 or front_plate == rear_plate:
            ep_text = f"F/R: {self._short_plate(front_plate)}"
        else:
            ep_text = (
                f"F: {self._short_plate(front_plate, 6)} • "
                f"R: {self._short_plate(rear_plate, 6)}"
            )
        self.endpoints_badge.configure(text=ep_text)

    def _refresh_status_widgets(self, result: Optional[TransactionResult]) -> None:
        occ = self.service.garage_queue.size()
        cap = self.service.capacity
        cars = self.service.garage_queue.snapshot_front_to_rear()
        self._update_header_badges(
            occ,
            cap,
            cars[0] if cars else None,
            cars[-1] if cars else None,
        )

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
                elif step.startswith("DEQUEUE"):
                    tag = "pop_step"
                elif step.startswith("ENQUEUE"):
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
        occ = self.service.garage_queue.size()
        self.records_count_label.configure(text=f"{len(records)} car(s) recorded")

        for rec, pos_no in records:
            if rec.currently_parked and pos_no is not None:
                if pos_no == 1 and occ == 1:
                    status = "Queued (Pos #1 - FRONT/REAR)"
                elif pos_no == 1:
                    status = "Queued (Pos #1 - FRONT)"
                elif pos_no == occ:
                    status = f"Queued (Pos #{pos_no} - REAR)"
                else:
                    status = f"Queued (Pos #{pos_no})"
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
    # Step-by-Step FIFO Maneuver Animation (Driven by result.maneuver_events)
    # ------------------------------------------------------------------

    def _build_animation_frames(
        self,
        initial_garage: List[CarTuple],
        result: TransactionResult,
    ) -> List[Dict[str, Any]]:
        garage_sim: List[CarTuple] = list(initial_garage)
        temp_sim: List[CarTuple] = []
        frames: List[Dict[str, Any]] = []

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
                        "caption": f"Step {idx + 1}: Car [{plate}] entering REAR Gate...",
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
                    garage_sim.pop(0)
                temp_sim.append((plate, arr, dep))
                frames.append(
                    {
                        "garage": list(garage_sim),
                        "temp": list(temp_sim),
                        "entering": None,
                        "exiting": None,
                        "highlighted": plate,
                        "step_idx": idx,
                        "caption": f"Step {idx + 1}: Front car [{plate}] exited FRONT to Loop Lane (D:{dep})",
                    }
                )
            elif ev.kind == "depart":
                if garage_sim:
                    garage_sim.pop(0)
                frames.append(
                    {
                        "garage": list(garage_sim),
                        "temp": list(temp_sim),
                        "entering": None,
                        "exiting": plate,
                        "highlighted": plate,
                        "step_idx": idx,
                        "caption": f"Step {idx + 1}: Target [{plate}] PERMANENTLY DEPARTED FRONT gate!",
                    }
                )
            elif ev.kind == "return":
                if temp_sim:
                    temp_sim.pop(0)
                garage_sim.append((plate, arr, dep))
                frames.append(
                    {
                        "garage": list(garage_sim),
                        "temp": list(temp_sim),
                        "entering": None,
                        "exiting": None,
                        "highlighted": plate,
                        "step_idx": idx,
                        "caption": f"Step {idx + 1}: Displaced car [{plate}] enqueued back at REAR Pos #{len(garage_sim)} (A:{arr})",
                    }
                )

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

        self._cancel_animation_timer()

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

        front_plate = self._display_garage[0][0] if self._display_garage else None
        rear_plate = self._display_garage[-1][0] if self._display_garage else None
        self._update_header_badges(
            len(self._display_garage),
            self.service.capacity,
            front_plate,
            rear_plate,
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
    # Rounded Canvas Rendering (10-Slot FIFO Queue + Loop Holding Lane)
    # ------------------------------------------------------------------

    def _redraw_canvas(self) -> None:
        c = self.canvas
        c.delete("all")

        w = c.winfo_width() if c.winfo_width() > 20 else 440
        h = c.winfo_height() if c.winfo_height() > 20 else 560
        cap = self.service.capacity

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
            text=f"GARAGE QUEUE (MAX = {cap})",
            fill="#F8FAFC",
            font=FONTS["canvas_title"],
            anchor="nw",
        )
        c.create_text(
            sx0 + 4,
            12,
            text="LOOP STREET",
            fill="#F8FAFC",
            font=FONTS["canvas_title"],
            anchor="nw",
        )
        c.create_text(
            sx0 + 4,
            30,
            text="(temp_queue)",
            fill="#94A3B8",
            font=FONTS["canvas_sub"],
            anchor="nw",
        )

        # Rounded REAR Entrance Gate Banner (Top)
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
            "▼ ENQUEUE (Arrive) — REAR ENTRANCE GATE"
            if garage_w >= 305
            else "▼ ENQUEUE (REAR ENTRANCE)"
        )
        c.create_text(
            (gx0 + gx1) / 2,
            (gate_y0 + gate_y1) / 2,
            text=gate_label,
            fill=PUP_GOLD,
            font=FONTS["small_bold"] if garage_w >= 260 else FONTS["canvas_sub"],
        )

        # Vertical Geometry for Queue Positions + FRONT Exit Gate + Caption
        slots_top = 72
        exit_gate_h = 26
        caption_h = 28
        slots_bottom = h - exit_gate_h - caption_h - 14
        slot_h = max(16.0, (slots_bottom - slots_top) / cap)
        actual_slots_bottom = slots_top + slot_h * cap

        # Rounded Queue Outer Shell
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

        occ = len(self._display_garage)
        rear_idx = occ - 1
        label_w = 34
        bay_x0 = gx0 + label_w + 6
        bay_x1 = gx1 - 8

        for pos_no in range(cap, 0, -1):
            idx = pos_no - 1
            row_i = cap - pos_no
            y0 = slots_top + row_i * slot_h + 2
            y1 = slots_top + (row_i + 1) * slot_h - 2
            cy = (y0 + y1) / 2

            c.create_text(
                gx0 + label_w / 2 + 3,
                cy,
                text=f"P{pos_no:02d}",
                fill="#94A3B8",
                font=FONTS["canvas_slot"],
            )

            if idx < occ:
                plate, arr, dep = self._display_garage[idx]
                is_front = idx == 0
                is_rear = idx == rear_idx
                is_highlighted = plate == self._highlighted_plate

                if is_highlighted:
                    outline = HIGHLIGHT_OUTLINE
                elif is_front:
                    outline = FRONT_BADGE_BG
                elif is_rear:
                    outline = REAR_BADGE_BG
                else:
                    outline = "#475569"
                outline_w = 2 if (is_front or is_rear or is_highlighted) else 1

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

                car_right = bay_x1 - (54 if (is_front or is_rear) else 8)
                self._draw_car(
                    x0=bay_x0 + 6,
                    y0=y0 + 3,
                    x1=car_right,
                    y1=y1 - 3,
                    plate=plate,
                    meta=f"A:{arr} D:{dep}",
                )

                if is_front and is_rear:
                    self._draw_slot_tag(
                        x1=bay_x1 - 5,
                        cy=cy,
                        text="F/R",
                        bg=FRONT_BADGE_BG,
                        fg=FRONT_BADGE_FG,
                    )
                elif is_front:
                    self._draw_slot_tag(
                        x1=bay_x1 - 5,
                        cy=cy,
                        text="FRONT",
                        bg=FRONT_BADGE_BG,
                        fg=FRONT_BADGE_FG,
                    )
                elif is_rear:
                    self._draw_slot_tag(
                        x1=bay_x1 - 5,
                        cy=cy,
                        text="REAR",
                        bg=REAR_BADGE_BG,
                        fg=REAR_BADGE_FG,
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

        # Rounded FRONT Exit Gate Banner below P01 (replacing Case Study 1's Dead-End Wall)
        exit_y0 = actual_slots_bottom + 4
        exit_y1 = min(exit_y0 + exit_gate_h, h - caption_h - 8)
        draw_rounded_rect(
            c,
            gx0,
            exit_y0,
            gx1,
            exit_y1,
            radius=8,
            fill=GARAGE_EXIT_GATE_BG,
            outline=GARAGE_EXIT_GATE_BORDER,
            width=1,
        )
        exit_label = (
            "▼ DEQUEUE (Depart) — FRONT EXIT GATE"
            if garage_w >= 305
            else "▼ DEQUEUE (FRONT EXIT)"
        )
        c.create_text(
            (gx0 + gx1) / 2,
            (exit_y0 + exit_y1) / 2,
            text=exit_label,
            fill="#A7F3D0",
            font=FONTS["small_bold"] if garage_w >= 260 else FONTS["canvas_sub"],
        )

        # Right Panel: Gate Transition Box + Loop Holding Lane (temp_queue)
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
                text="← EXITING FRONT",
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
                facing="left",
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
                text="ENTERING REAR →",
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
                facing="right",
            )
        else:
            draw_rounded_rect(
                c,
                sx0,
                gate_lane_y0,
                sx1,
                gate_lane_y1,
                radius=8,
                fill="#1A2230",
                outline=TEMP_SLOT_BORDER,
                width=1,
                dash=(3, 3),
            )
            c.create_text(
                (sx0 + sx1) / 2,
                (gate_lane_y0 + gate_lane_y1) / 2,
                text="◄ FIFO Gates ►",
                fill="#94A3B8",
                font=FONTS["canvas_meta"],
            )

        # Asphalt Loop Street (temp_queue rendered in FIFO order: index 0 = NEXT at bottom)
        street_y0 = gate_lane_y1 + 8
        street_y1 = exit_y1
        draw_street_road(c, sx0, street_y0, sx1, street_y1, mode="queue")
        curb_w = max(5.0, min(8.0, street_w * 0.06))
        sh_in = max(4.0, curb_w * 0.65)
        bay_pad = curb_w + sh_in + 2.0
        lane_pad = curb_w + sh_in + 5.0

        if self._display_temp:
            top_pad = 22.0
            bot_pad = 22.0
            avail_street_h = max(40.0, (street_y1 - street_y0) - top_pad - bot_pad)
            temp_slot_h = min(38.0, avail_street_h / max(cap, len(self._display_temp)))
            for idx, (plate, _arr, _dep) in enumerate(self._display_temp):
                ty1 = street_y1 - bot_pad - idx * temp_slot_h
                ty0 = ty1 - temp_slot_h + 4
                is_next_out = idx == 0
                border = FRONT_BADGE_BG if is_next_out else "#64748B"
                c.create_rectangle(
                    sx0 + bay_pad,
                    ty0,
                    sx1 - bay_pad,
                    ty1,
                    fill="#0F172A",
                    outline=border,
                    dash=() if is_next_out else (3, 2),
                    width=2 if is_next_out else 1,
                )
                self._draw_car(
                    x0=sx0 + bay_pad + 3,
                    y0=ty0 + 2,
                    x1=sx1 - bay_pad - 3,
                    y1=ty1 - 2,
                    plate=plate,
                    meta="NEXT" if is_next_out else "HOLD",
                    facing="right",
                )
        else:
            max_box_w = max(72.0, (sx1 - sx0) - 2 * lane_pad)
            text_w = max(56.0, max_box_w - 20.0)
            scx = (sx0 + sx1) / 2.0
            scy = (street_y0 + street_y1) / 2.0
            text_id = c.create_text(
                scx,
                scy,
                text=(
                    "Loop Street Clear\n\n"
                    "Front cars exit\n"
                    "FRONT here, then\n"
                    "ENQUEUE at REAR."
                ),
                fill="#CBD5E1",
                font=FONTS["canvas_sub"],
                justify="center",
                width=text_w,
                tags=("street_sign_text",),
            )
            tb = c.bbox(text_id)
            if tb is not None:
                box_x0 = max(sx0 + lane_pad, tb[0] - 10)
                box_y0 = tb[1] - 10
                box_x1 = min(sx1 - lane_pad, tb[2] + 10)
                box_y1 = tb[3] + 10
            else:
                box_x0, box_y0 = sx0 + lane_pad, scy - 44
                box_x1, box_y1 = sx1 - lane_pad, scy + 44
            sign_id = c.create_rectangle(
                box_x0,
                box_y0,
                box_x1,
                box_y1,
                fill="#0F172A",
                outline="#475569",
                width=1,
                tags=("street_sign_box",),
            )
            c.tag_lower(sign_id, text_id)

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
        facing: str = "right",
    ) -> None:
        draw_car_shape(
            self.canvas,
            x0,
            y0,
            x1,
            y1,
            plate=plate,
            meta=meta,
            facing=facing,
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
        tag_w = 42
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
