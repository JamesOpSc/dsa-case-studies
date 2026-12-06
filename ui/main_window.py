"""
Main desktop host window (`MainAppWindow`) for CaseStudyApp.

Discovers all registered `CaseStudyModule` plugins from `ModuleRegistry`,
renders a Windows 11-styled rounded sidebar navigation, and mounts the active
case study's Tkinter view inside the right-hand workspace container.
"""

from __future__ import annotations

import ctypes
import sys
import tkinter as tk
from typing import Callable, Dict, Optional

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
    PUP_MAROON_DARK,
    RADIUS_BUTTON,
    RADIUS_CARD,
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
from ui.widgets import (
    RoundedBadge,
    RoundedButton,
    RoundedCard,
    draw_rounded_rect,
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


def _apply_win11_rounded_window(window: tk.Wm) -> None:
    """Requests Windows 11 DWM rounded window corners when running on Windows."""
    if not sys.platform.startswith("win"):
        return
    try:
        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())  # type: ignore[attr-defined]
        if not hwnd:
            hwnd = window.winfo_id()  # type: ignore[attr-defined]
        dwmwa_window_corner_preference = 33
        dwmwcp_round = ctypes.c_int(2)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd,
            dwmwa_window_corner_preference,
            ctypes.byref(dwmwcp_round),
            ctypes.sizeof(dwmwcp_round),
        )
    except Exception:
        pass


class _SidebarModuleCard(tk.Canvas):
    """Rounded Fluent-style navigation card for a CaseStudyModule."""

    def __init__(
        self,
        parent: tk.Widget,
        module: CaseStudyModule,
        on_select: Callable[[str], None],
    ) -> None:
        super().__init__(
            parent,
            height=58,
            bg=SIDEBAR_BG,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.module = module
        self._on_select = on_select
        self._active = False
        self._hovered = False

        self.bind("<Configure>", lambda _e: self._redraw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", lambda _e: self._on_select(self.module.module_id))
        self._redraw()

    def set_active(self, active: bool) -> None:
        self._active = active
        self._redraw()

    def _on_enter(self, _event: tk.Event) -> None:
        self._hovered = True
        if not self._active:
            self._redraw()

    def _on_leave(self, _event: tk.Event) -> None:
        self._hovered = False
        if not self._active:
            self._redraw()

    def _redraw(self) -> None:
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 2:
            w = 248
        if h <= 2:
            h = 58

        if self._active:
            fill = SIDEBAR_CARD_ACTIVE
            border = SIDEBAR_CARD_ACTIVE_BORDER
            topic_fg = "#FDE68A"
        elif self._hovered:
            fill = SIDEBAR_CARD_HOVER
            border = "#3B4A66"
            topic_fg = SIDEBAR_MUTED
        else:
            fill = SIDEBAR_CARD_BG
            border = SIDEBAR_BORDER
            topic_fg = SIDEBAR_MUTED

        draw_rounded_rect(
            self,
            0,
            0,
            w,
            h,
            radius=10,
            fill=fill,
            outline=border,
            width=1,
        )

        # Rounded gold active indicator pill on the left
        if self._active:
            draw_rounded_rect(
                self,
                6,
                10,
                10,
                h - 10,
                radius=2,
                fill=PUP_GOLD,
                outline="",
                width=0,
            )

        title = self.module.short_title or self.module.title
        topic = self.module.topic or "Interactive Module"
        self.create_text(
            18,
            20,
            text=title,
            fill=SIDEBAR_TEXT,
            font=FONTS["sidebar_title"],
            anchor="w",
        )
        self.create_text(
            18,
            39,
            text=topic,
            fill=topic_fg,
            font=FONTS["sidebar_topic"],
            anchor="w",
        )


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
        self._sidebar_cards: Dict[str, _SidebarModuleCard] = {}
        self._ref_dialog: Optional[tk.Toplevel] = None

        configure_styles(self)
        self._configure_geometry()
        self._build_shell()
        self._populate_sidebar()
        self._mount_initial_module(initial_module_id)
        _apply_win11_rounded_window(self)

    def _configure_geometry(self) -> None:
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        win_w = min(1360, max(1140, screen_w - 80))
        win_h = min(840, max(700, screen_h - 90))
        pos_x = max(0, (screen_w - win_w) // 2)
        pos_y = max(0, (screen_h - win_h) // 2)
        self.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
        self.minsize(1140, 680)

    def _build_shell(self) -> None:
        # Left Sidebar
        self.sidebar = tk.Frame(self, bg=SIDEBAR_BG, width=272)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # PUP Maroon top accent stripe
        tk.Frame(self.sidebar, bg=PUP_MAROON, height=4).pack(fill="x")

        # Brand Header Card
        brand = tk.Frame(self.sidebar, bg=SIDEBAR_HEADER_BG, padx=16, pady=14)
        brand.pack(fill="x")

        badge_row = tk.Frame(brand, bg=SIDEBAR_HEADER_BG)
        badge_row.pack(fill="x")
        RoundedBadge(
            badge_row,
            text="PUP • BSCPE 2-7",
            outer_bg=SIDEBAR_HEADER_BG,
            bg=PUP_MAROON,
            fg=PUP_GOLD,
            font=FONTS["section_label"],
            padx=10,
            pady=3,
            radius=9,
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

        # Rounded Active Module Summary Box
        self.summary_card = RoundedCard(
            self.sidebar,
            outer_bg=SIDEBAR_BG,
            fill=SIDEBAR_HEADER_BG,
            border=SIDEBAR_BORDER,
            radius=10,
            padx=12,
            pady=10,
            auto_height=True,
        )
        self.summary_card.pack(fill="x", padx=12, pady=(12, 8))

        tk.Label(
            self.summary_card.body,
            text="MODULE OVERVIEW",
            bg=SIDEBAR_HEADER_BG,
            fg=PUP_GOLD,
            font=FONTS["section_label"],
            anchor="w",
        ).pack(fill="x")

        self.module_desc_label = tk.Label(
            self.summary_card.body,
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

        self.card2_btn = RoundedButton(
            footer,
            text="Card 2: Queue (FIFO) Reference",
            command=self._open_card2_reference,
            outer_bg=SIDEBAR_HEADER_BG,
            bg=SIDEBAR_CARD_BG,
            hover_bg=SIDEBAR_CARD_HOVER,
            fg=SIDEBAR_TEXT,
            border=SIDEBAR_BORDER,
            font=FONTS["small_bold"],
            radius=RADIUS_BUTTON,
            padx=12,
            pady=7,
            fill_width=True,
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
            card = _SidebarModuleCard(
                self.module_list_frame,
                module=mod,
                on_select=self.select_module,
            )
            card.pack(fill="x", pady=(0, 8))
            self._sidebar_cards[mod.module_id] = card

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
                pady=6,
            ).pack(fill="x")

    def _refresh_sidebar_styles(self) -> None:
        for mid, card in self._sidebar_cards.items():
            card.set_active(mid == self.active_module_id)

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
        card = RoundedCard(
            frame,
            outer_bg=APP_BG,
            fill=CARD_BG,
            border=CARD_BORDER,
            radius=RADIUS_CARD,
            padx=28,
            pady=24,
            auto_height=True,
        )
        card.place(relx=0.5, rely=0.5, anchor="center", width=540)
        tk.Label(
            card.body,
            text="No Case Study Modules Registered",
            bg=CARD_BG,
            fg=TEXT_PRIMARY,
            font=FONTS["view_title"],
        ).pack(pady=(0, 6))
        tk.Label(
            card.body,
            text="Register a CaseStudyModule with CaseStudyApp.register_module() to display it here.",
            bg=CARD_BG,
            fg=TEXT_SECONDARY,
            font=FONTS["body"],
        ).pack()
        self.active_frame = frame

    def _build_placeholder_view(self, module: CaseStudyModule, detail: str) -> tk.Frame:
        frame = tk.Frame(self.content_container, bg=APP_BG, padx=24, pady=24)
        card = RoundedCard(
            frame,
            outer_bg=APP_BG,
            fill=CARD_BG,
            border=CARD_BORDER,
            radius=RADIUS_CARD,
            padx=24,
            pady=20,
            auto_height=True,
        )
        card.pack(fill="x")
        tk.Label(
            card.body,
            text=module.title,
            bg=CARD_BG,
            fg=TEXT_PRIMARY,
            font=FONTS["view_title"],
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            card.body,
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
        dlg.geometry("760x530")
        dlg.minsize(640, 440)
        dlg.transient(self)
        self._ref_dialog = dlg
        _apply_win11_rounded_window(dlg)

        header = tk.Frame(dlg, bg=PUP_MAROON, padx=18, pady=12)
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

        code_card = RoundedCard(
            body,
            outer_bg=APP_BG,
            fill=GARAGE_BG,
            border=SIDEBAR_BORDER,
            radius=RADIUS_CARD,
            padx=12,
            pady=12,
            auto_height=False,
        )
        code_card.pack(fill="both", expand=True)

        text_box = tk.Text(
            code_card.body,
            bg=GARAGE_BG,
            fg="#E2E8F0",
            font=(MONO_FAMILY, 9),
            relief="flat",
            bd=0,
            wrap="none",
        )
        text_box.insert("1.0", _CARD2_QUEUE_TEXT)
        text_box.configure(state="disabled")
        text_box.pack(fill="both", expand=True)

        btn_row = tk.Frame(body, bg=APP_BG, pady=10)
        btn_row.pack(fill="x")
        RoundedButton(
            btn_row,
            text="Close",
            command=dlg.destroy,
            outer_bg=APP_BG,
            bg=PUP_MAROON,
            hover_bg=PUP_MAROON_DARK,
            fg="#FFFFFF",
            font=FONTS["small_bold"],
            radius=RADIUS_BUTTON,
            padx=20,
            pady=6,
        ).pack(side="right")
