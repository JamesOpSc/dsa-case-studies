"""
Main desktop host window (`MainAppWindow`) for CaseStudyApp.

Discovers all registered `CaseStudyModule` plugins from `ModuleRegistry`,
renders the left-hand module navigation sidebar, and mounts the active
case study's Tkinter view inside the right-hand workspace container.
"""

from __future__ import annotations

import tkinter as tk
from typing import Dict, Optional

from core.base_module import CaseStudyModule
from core.registry import ModuleRegistry
from ui.theme import (
    APP_BG,
    CARD_BG,
    CARD_BORDER,
    FONTS,
    GARAGE_BG,
    MONO_FAMILY,
    PUP_GOLD,
    PUP_MAROON,
    SIDEBAR_BG,
    SIDEBAR_BORDER,
    SIDEBAR_CARD_ACTIVE,
    SIDEBAR_CARD_ACTIVE_BORDER,
    SIDEBAR_CARD_BG,
    SIDEBAR_CARD_HOVER,
    SIDEBAR_HEADER_BG,
    SIDEBAR_MUTED,
    SIDEBAR_TEXT,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    configure_styles,
)


_CARD2_QUEUE_TEXT = """\
QUEUE Definition (Card 2 Reference — Upcoming Case Study 2):
  "QUEUE - an ordered list in which ALL insertions are made at one end
   called the REAR, and ALL deletions are made at the other end called
   the FRONT. Also known as FIRST-IN-FIRST-OUT (FIFO) algorithm."

Vertical Data Structure Comparison (Stack LIFO vs. Queue FIFO):

    STACK GARAGE (Case Study 1 - LIFO)        QUEUE GARAGE (Upcoming MP 2 - FIFO)
       v PUSH (Arrive)  ^ POP (Departure)            v ENQUEUE (Insert at REAR)
       +-----------------------------+               +-----------------------------+
       |            [EMPTY]          |               |            [EMPTY]          |
       +-----------------------------+               +-----------------------------+
       |  C6  (Last In, First Out)   | <-- TOP       |  C6  (Newest - REAR)        | <-- REAR
       +-----------------------------+               +-----------------------------+
       |  C5                         |               |  C5                         |
       +-----------------------------+               +-----------------------------+
       |  C4                         |               |  C4                         |
       +-----------------------------+               +-----------------------------+
       |  C3                         |               |  C3                         |
       +-----------------------------+               +-----------------------------+
       |  C2                         |               |  C2                         |
       +-----------------------------+               +-----------------------------+
       |  C1  (Blocked at Dead-End)  | <-- BOTTOM    |  C1  (Oldest - FRONT)       | <-- FRONT
       +-----------------------------+               +-----------------------------+
          (Closed Dead-End Wall)                        ^ DEQUEUE (Exit at FRONT)

Plug-and-Play Architecture Note:
  Adding Case Study 2 requires only adding `case_studies/case_study_2_queue.py`
  and `ui/views/queue_view.py`, then registering it in `case_study_app.py`.
"""


class MainAppWindow(tk.Tk):
    """Unified Tkinter desktop shell hosting all registered Case Study modules."""

    def __init__(
        self,
        registry: ModuleRegistry,
        title: str = "CaseStudyApp — CMPE 201",
        initial_module_id: Optional[str] = None,
    ) -> None:
        super().__init__()
        self.registry = registry
        self.title(title)
        self.configure(bg=APP_BG)

        self.active_frame: Optional[tk.Frame] = None
        self.active_module_id: Optional[str] = None
        self._sidebar_cards: Dict[str, Dict[str, tk.Widget]] = {}
        self._ref_dialog: Optional[tk.Toplevel] = None

        configure_styles(self)
        self._configure_geometry()
        self._build_shell()
        self._populate_sidebar()
        self._mount_initial_module(initial_module_id)

    def _configure_geometry(self) -> None:
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        win_w = min(1360, max(1060, screen_w - 80))
        win_h = min(840, max(700, screen_h - 90))
        pos_x = max(0, (screen_w - win_w) // 2)
        pos_y = max(0, (screen_h - win_h) // 2)
        self.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
        self.minsize(1120, 680)

    def _build_shell(self) -> None:
        # Left Sidebar
        self.sidebar = tk.Frame(self, bg=SIDEBAR_BG, width=272)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # PUP Maroon top accent stripe
        tk.Frame(self.sidebar, bg=PUP_MAROON, height=5).pack(fill="x")

        # Brand Header Card
        brand = tk.Frame(self.sidebar, bg=SIDEBAR_HEADER_BG, padx=16, pady=14)
        brand.pack(fill="x")

        badge_row = tk.Frame(brand, bg=SIDEBAR_HEADER_BG)
        badge_row.pack(fill="x")
        tk.Label(
            badge_row,
            text="PUP • BSCPE 2-7",
            bg=PUP_MAROON,
            fg=PUP_GOLD,
            font=FONTS["section_label"],
            padx=8,
            pady=2,
        ).pack(side="left")

        tk.Label(
            brand,
            text="CaseStudyApp",
            bg=SIDEBAR_HEADER_BG,
            fg=SIDEBAR_TEXT,
            font=FONTS["app_title"],
            anchor="w",
        ).pack(fill="x", pady=(8, 0))

        tk.Label(
            brand,
            text="CMPE 201 / CMPE 20045\nData Structures & Algorithms",
            bg=SIDEBAR_HEADER_BG,
            fg=SIDEBAR_MUTED,
            font=FONTS["app_subtitle"],
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        tk.Frame(self.sidebar, bg=SIDEBAR_BORDER, height=1).pack(fill="x")

        # Module Navigation Section
        tk.Label(
            self.sidebar,
            text="CASE STUDY MODULES",
            bg=SIDEBAR_BG,
            fg=SIDEBAR_MUTED,
            font=FONTS["section_label"],
            anchor="w",
            padx=16,
            pady=10,
        ).pack(fill="x")

        self.module_list_frame = tk.Frame(self.sidebar, bg=SIDEBAR_BG, padx=12)
        self.module_list_frame.pack(fill="x")

        # Active Module Summary Box
        self.summary_frame = tk.Frame(
            self.sidebar,
            bg=SIDEBAR_HEADER_BG,
            highlightbackground=SIDEBAR_BORDER,
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        self.summary_frame.pack(fill="x", padx=12, pady=(14, 8))

        tk.Label(
            self.summary_frame,
            text="MODULE OVERVIEW",
            bg=SIDEBAR_HEADER_BG,
            fg=PUP_GOLD,
            font=FONTS["section_label"],
            anchor="w",
        ).pack(fill="x")

        self.module_desc_label = tk.Label(
            self.summary_frame,
            text="Select a module to begin.",
            bg=SIDEBAR_HEADER_BG,
            fg=SIDEBAR_MUTED,
            font=FONTS["sidebar_topic"],
            justify="left",
            anchor="w",
            wraplength=220,
        )
        self.module_desc_label.pack(fill="x", pady=(4, 0))

        # Spacer pushing footer to the bottom
        tk.Frame(self.sidebar, bg=SIDEBAR_BG).pack(fill="both", expand=True)

        # Sidebar Footer
        tk.Frame(self.sidebar, bg=SIDEBAR_BORDER, height=1).pack(fill="x")
        footer = tk.Frame(self.sidebar, bg=SIDEBAR_HEADER_BG, padx=14, pady=12)
        footer.pack(fill="x")

        self.card2_btn = tk.Button(
            footer,
            text="Card 2: Queue (FIFO) Reference",
            command=self._open_card2_reference,
            bg=SIDEBAR_CARD_BG,
            fg=SIDEBAR_TEXT,
            activebackground=SIDEBAR_CARD_HOVER,
            activeforeground=SIDEBAR_TEXT,
            relief="flat",
            bd=0,
            highlightbackground=SIDEBAR_BORDER,
            highlightthickness=1,
            font=FONTS["small_bold"],
            cursor="hand2",
            pady=7,
        )
        self.card2_btn.pack(fill="x", pady=(0, 10))

        tk.Label(
            footer,
            text="Instructor: Engr. Julian Lorico Jr.\nStudent: Hernz James R. Peñaflor",
            bg=SIDEBAR_HEADER_BG,
            fg=SIDEBAR_MUTED,
            font=FONTS["sidebar_topic"],
            justify="left",
            anchor="w",
        ).pack(fill="x")

        # Right-hand Workspace Container
        self.content_container = tk.Frame(self, bg=APP_BG)
        self.content_container.pack(side="right", fill="both", expand=True)

    def _populate_sidebar(self) -> None:
        for child in self.module_list_frame.winfo_children():
            child.destroy()
        self._sidebar_cards.clear()

        modules = self.registry.get_all()
        if not modules:
            tk.Label(
                self.module_list_frame,
                text="No modules registered.",
                bg=SIDEBAR_BG,
                fg=SIDEBAR_MUTED,
                font=FONTS["small"],
                anchor="w",
                padx=4,
            ).pack(fill="x")
            return

        for mod in modules:
            self._create_sidebar_card(mod)

        if len(modules) == 1:
            tk.Label(
                self.module_list_frame,
                text="+ Upcoming modules (Case Study 2: Queue, etc.) plug in automatically.",
                bg=SIDEBAR_BG,
                fg=SIDEBAR_MUTED,
                font=FONTS["sidebar_topic"],
                justify="left",
                anchor="w",
                wraplength=230,
                padx=4,
                pady=8,
            ).pack(fill="x")

    def _create_sidebar_card(self, module: CaseStudyModule) -> None:
        card = tk.Frame(
            self.module_list_frame,
            bg=SIDEBAR_CARD_BG,
            highlightbackground=SIDEBAR_BORDER,
            highlightthickness=1,
            cursor="hand2",
        )
        card.pack(fill="x", pady=(0, 8))

        indicator = tk.Frame(card, bg=SIDEBAR_CARD_BG, width=4)
        indicator.pack(side="left", fill="y")

        body = tk.Frame(card, bg=SIDEBAR_CARD_BG, padx=10, pady=9)
        body.pack(side="left", fill="both", expand=True)

        title_lbl = tk.Label(
            body,
            text=module.short_title or module.title,
            bg=SIDEBAR_CARD_BG,
            fg=SIDEBAR_TEXT,
            font=FONTS["sidebar_title"],
            anchor="w",
        )
        title_lbl.pack(fill="x")

        topic_lbl = tk.Label(
            body,
            text=module.topic or "Interactive Module",
            bg=SIDEBAR_CARD_BG,
            fg=SIDEBAR_MUTED,
            font=FONTS["sidebar_topic"],
            anchor="w",
        )
        topic_lbl.pack(fill="x", pady=(2, 0))

        widgets = (card, indicator, body, title_lbl, topic_lbl)
        self._sidebar_cards[module.module_id] = {
            "card": card,
            "indicator": indicator,
            "body": body,
            "title": title_lbl,
            "topic": topic_lbl,
        }

        for w in widgets:
            w.bind("<Button-1>", lambda _e, mid=module.module_id: self.select_module(mid))
            w.bind("<Enter>", lambda _e, mid=module.module_id: self._on_card_hover(mid, True))
            w.bind("<Leave>", lambda _e, mid=module.module_id: self._on_card_hover(mid, False))

    def _on_card_hover(self, module_id: str, entering: bool) -> None:
        if module_id == self.active_module_id:
            return
        refs = self._sidebar_cards.get(module_id)
        if not refs:
            return
        bg = SIDEBAR_CARD_HOVER if entering else SIDEBAR_CARD_BG
        refs["card"].configure(bg=bg)
        refs["indicator"].configure(bg=bg)
        refs["body"].configure(bg=bg)
        refs["title"].configure(bg=bg)
        refs["topic"].configure(bg=bg)

    def _refresh_sidebar_styles(self) -> None:
        for mid, refs in self._sidebar_cards.items():
            is_active = mid == self.active_module_id
            bg = SIDEBAR_CARD_ACTIVE if is_active else SIDEBAR_CARD_BG
            border = SIDEBAR_CARD_ACTIVE_BORDER if is_active else SIDEBAR_BORDER
            ind_bg = PUP_GOLD if is_active else SIDEBAR_CARD_BG
            topic_fg = "#FDE68A" if is_active else SIDEBAR_MUTED

            refs["card"].configure(bg=bg, highlightbackground=border)
            refs["indicator"].configure(bg=ind_bg)
            refs["body"].configure(bg=bg)
            refs["title"].configure(bg=bg, fg=SIDEBAR_TEXT)
            refs["topic"].configure(bg=bg, fg=topic_fg)

    def _mount_initial_module(self, initial_module_id: Optional[str]) -> None:
        modules = self.registry.get_all()
        if not modules:
            self._show_empty_registry()
            return

        if initial_module_id and self.registry.has(initial_module_id):
            target_id = initial_module_id
        else:
            target_id = modules[0].module_id

        self.select_module(target_id)

    def select_module(self, module_id: str) -> None:
        """Unmounts the previous view and mounts `module.build_view(...)`."""
        if not self.registry.has(module_id):
            return
        if module_id == self.active_module_id and self.active_frame is not None:
            return

        module = self.registry.get(module_id)

        if self.active_frame is not None:
            self.active_frame.destroy()
            self.active_frame = None

        try:
            view = module.build_view(self.content_container)
        except NotImplementedError as exc:
            view = self._build_placeholder_view(module, str(exc))

        view.pack(fill="both", expand=True)
        self.active_frame = view
        self.active_module_id = module_id
        self.module_desc_label.configure(
            text=module.description or f"{module.title} ({module.topic})"
        )
        self._refresh_sidebar_styles()

    def _show_empty_registry(self) -> None:
        frame = tk.Frame(self.content_container, bg=APP_BG)
        frame.pack(fill="both", expand=True)
        card = tk.Frame(
            frame,
            bg=CARD_BG,
            highlightbackground=CARD_BORDER,
            highlightthickness=1,
            padx=28,
            pady=24,
        )
        card.place(relx=0.5, rely=0.5, anchor="center")
        tk.Label(
            card,
            text="No Case Study Modules Registered",
            bg=CARD_BG,
            fg=TEXT_PRIMARY,
            font=FONTS["view_title"],
        ).pack(pady=(0, 6))
        tk.Label(
            card,
            text="Register a CaseStudyModule with CaseStudyApp.register_module() to display it here.",
            bg=CARD_BG,
            fg=TEXT_SECONDARY,
            font=FONTS["body"],
        ).pack()
        self.active_frame = frame

    def _build_placeholder_view(self, module: CaseStudyModule, detail: str) -> tk.Frame:
        frame = tk.Frame(self.content_container, bg=APP_BG, padx=24, pady=24)
        card = tk.Frame(
            frame,
            bg=CARD_BG,
            highlightbackground=CARD_BORDER,
            highlightthickness=1,
            padx=24,
            pady=20,
        )
        card.pack(fill="x")
        tk.Label(
            card,
            text=module.title,
            bg=CARD_BG,
            fg=TEXT_PRIMARY,
            font=FONTS["view_title"],
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            card,
            text=detail,
            bg=CARD_BG,
            fg=TEXT_MUTED,
            font=FONTS["body"],
            anchor="w",
            wraplength=680,
            justify="left",
        ).pack(fill="x", pady=(8, 0))
        return frame

    def _open_card2_reference(self) -> None:
        if self._ref_dialog is not None and self._ref_dialog.winfo_exists():
            self._ref_dialog.lift()
            self._ref_dialog.focus_force()
            return

        dlg = tk.Toplevel(self)
        dlg.title("Card 2 Reference — Queue (FIFO Architecture)")
        dlg.configure(bg=APP_BG)
        dlg.geometry("760x520")
        dlg.minsize(640, 440)
        dlg.transient(self)
        self._ref_dialog = dlg

        header = tk.Frame(dlg, bg=PUP_MAROON, padx=16, pady=12)
        header.pack(fill="x")
        tk.Label(
            header,
            text="Card 2 Reference: Queue Definition & FIFO Architecture",
            bg=PUP_MAROON,
            fg="#FFFFFF",
            font=FONTS["card_title"],
            anchor="w",
        ).pack(fill="x")

        body = tk.Frame(dlg, bg=APP_BG, padx=16, pady=14)
        body.pack(fill="both", expand=True)

        text_box = tk.Text(
            body,
            bg=GARAGE_BG,
            fg="#E2E8F0",
            font=(MONO_FAMILY, 9),
            relief="flat",
            padx=14,
            pady=12,
            wrap="none",
        )
        text_box.insert("1.0", _CARD2_QUEUE_TEXT)
        text_box.configure(state="disabled")
        text_box.pack(fill="both", expand=True)

        btn_row = tk.Frame(body, bg=APP_BG, pady=10)
        btn_row.pack(fill="x")
        tk.Button(
            btn_row,
            text="Close",
            command=dlg.destroy,
            bg=PUP_MAROON,
            fg="#FFFFFF",
            activebackground="#620000",
            activeforeground="#FFFFFF",
            relief="flat",
            font=FONTS["small_bold"],
            padx=18,
            pady=6,
            cursor="hand2",
        ).pack(side="right")
