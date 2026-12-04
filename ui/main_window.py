"""
Main Desktop Host Window (`MainAppWindow`) for the DSA Case Study App.

Provides:
  - Left dark-navy module switcher sidebar dynamically populated from `ModuleRegistry`
  - Top workspace area hosting the active Case Study's `tk.Frame`
  - Clean `switch_module(module_id)` frame swapping so new Case Studies appear
    automatically when registered in `case_study_app.py`.
"""

from __future__ import annotations

import tkinter as tk
from typing import Dict, Optional

from core.registry import ModuleRegistry
from ui import theme


class MainAppWindow(tk.Tk):
    """Unified Tkinter host window displaying registered Case Study modules."""

    def __init__(
        self,
        registry: ModuleRegistry,
        title: str = "CaseStudyApp — CMPE 201 Data Structures & Algorithms (PUP BSCPE 2-7)",
        initial_module_id: Optional[str] = None,
    ) -> None:
        super().__init__()
        self.registry = registry
        self.active_module_id: Optional[str] = None
        self.active_frame: Optional[tk.Frame] = None
        self._nav_buttons: Dict[str, tk.Frame] = {}
        self._nav_titles: Dict[str, tk.Label] = {}
        self._nav_topics: Dict[str, tk.Label] = {}

        self.title(title)
        self.geometry("1180x720")
        self.minsize(1040, 640)
        self.configure(bg=theme.BG_APP)

        self._build_layout()
        self.render_sidebar()

        modules = self.registry.get_all()
        if modules:
            target_id = (
                initial_module_id
                if initial_module_id and self.registry.has(initial_module_id)
                else modules[0].module_id
            )
            self.switch_module(target_id)
        else:
            self._show_empty_state()

    def _build_layout(self) -> None:
        # Left Sidebar
        self.sidebar = tk.Frame(self, bg=theme.BG_SIDEBAR, width=265)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        brand_box = tk.Frame(self.sidebar, bg=theme.BG_SIDEBAR, padx=16, pady=18)
        brand_box.pack(fill="x")

        tk.Label(
            brand_box,
            text="DSA Case Studies",
            font=theme.FONT_BRAND,
            bg=theme.BG_SIDEBAR,
            fg=theme.TEXT_LIGHT,
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            brand_box,
            text="CMPE 201 | Engr. Julian Lorico Jr.",
            font=theme.FONT_SMALL,
            bg=theme.BG_SIDEBAR,
            fg=theme.TEXT_SIDEBAR_MUTED,
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        tk.Label(
            self.sidebar,
            text="REGISTERED MODULES",
            font=("Segoe UI", 8, "bold"),
            bg=theme.BG_SIDEBAR,
            fg="#64748B",
            anchor="w",
            padx=16,
        ).pack(fill="x", pady=(6, 6))

        self.nav_list = tk.Frame(self.sidebar, bg=theme.BG_SIDEBAR, padx=12)
        self.nav_list.pack(fill="both", expand=True)

        # Sidebar footer explaining team boundary
        footer = tk.Frame(
            self.sidebar,
            bg="#141B29",
            padx=12,
            pady=10,
            highlightthickness=1,
            highlightbackground="#334155",
        )
        footer.pack(side="bottom", fill="x", padx=12, pady=14)
        tk.Label(
            footer,
            text="Modular Architecture",
            font=("Segoe UI", 9, "bold"),
            bg="#141B29",
            fg="#93C5FD",
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            footer,
            text="UI Team edits ui/\nBackend owns core/ & case_studies/",
            font=("Segoe UI", 8),
            bg="#141B29",
            fg=theme.TEXT_SIDEBAR_MUTED,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        # Right Workspace Container
        self.content_container = tk.Frame(self, bg=theme.BG_APP)
        self.content_container.pack(side="right", fill="both", expand=True)

    def render_sidebar(self) -> None:
        """Rebuilds clickable sidebar navigation cards for all registered modules."""
        for child in self.nav_list.winfo_children():
            child.destroy()
        self._nav_buttons.clear()
        self._nav_titles.clear()
        self._nav_topics.clear()

        modules = self.registry.get_all()
        for mod in modules:
            card = tk.Frame(
                self.nav_list,
                bg=theme.BG_SIDEBAR_CARD,
                padx=12,
                pady=10,
                cursor="hand2",
                highlightthickness=1,
                highlightbackground="#334155",
            )
            card.pack(fill="x", pady=4)

            lbl_title = tk.Label(
                card,
                text=mod.short_title or mod.title,
                font=theme.FONT_BODY_BOLD,
                bg=theme.BG_SIDEBAR_CARD,
                fg=theme.TEXT_LIGHT,
                anchor="w",
            )
            lbl_title.pack(fill="x")

            lbl_topic = tk.Label(
                card,
                text=mod.topic or mod.module_id,
                font=("Segoe UI", 8),
                bg=theme.BG_SIDEBAR_CARD,
                fg=theme.TEXT_SIDEBAR_MUTED,
                anchor="w",
            )
            lbl_topic.pack(fill="x", pady=(2, 0))

            for widget in (card, lbl_title, lbl_topic):
                widget.bind("<Button-1>", lambda _e, mid=mod.module_id: self.switch_module(mid))

            self._nav_buttons[mod.module_id] = card
            self._nav_titles[mod.module_id] = lbl_title
            self._nav_topics[mod.module_id] = lbl_topic

        # Show plug-in placeholder slot when only Case Study 1 is registered
        if len(modules) <= 1:
            placeholder = tk.Frame(
                self.nav_list,
                bg=theme.BG_SIDEBAR,
                padx=12,
                pady=10,
                highlightthickness=1,
                highlightbackground="#475569",
            )
            placeholder.pack(fill="x", pady=(10, 4))
            tk.Label(
                placeholder,
                text="+ Case Study 2 (Plug-In Slot)",
                font=("Segoe UI", 9, "bold"),
                bg=theme.BG_SIDEBAR,
                fg="#94A3B8",
                anchor="w",
            ).pack(fill="x")
            tk.Label(
                placeholder,
                text="Register via app.register_module(...)",
                font=("Segoe UI", 8),
                bg=theme.BG_SIDEBAR,
                fg="#64748B",
                anchor="w",
            ).pack(fill="x", pady=(2, 0))

        self._update_sidebar_styles()

    def _update_sidebar_styles(self) -> None:
        for mid, card in self._nav_buttons.items():
            is_active = mid == self.active_module_id
            bg = theme.BG_SIDEBAR_ACTIVE if is_active else theme.BG_SIDEBAR_CARD
            border = "#60A5FA" if is_active else "#334155"
            sub_fg = "#DBEAFE" if is_active else theme.TEXT_SIDEBAR_MUTED
            card.configure(bg=bg, highlightbackground=border)
            self._nav_titles[mid].configure(bg=bg, fg=theme.TEXT_LIGHT)
            self._nav_topics[mid].configure(bg=bg, fg=sub_fg)

    def switch_module(self, module_id: str) -> None:
        """Swaps the active right-hand Case Study view frame."""
        module = self.registry.get(module_id)

        if self.active_frame is not None:
            self.active_frame.destroy()
            self.active_frame = None

        view = module.build_view(self.content_container)
        view.pack(fill="both", expand=True)
        self.active_frame = view
        self.active_module_id = module_id
        self._update_sidebar_styles()

    def _show_empty_state(self) -> None:
        frame = tk.Frame(self.content_container, bg=theme.BG_APP)
        frame.pack(fill="both", expand=True)
        tk.Label(
            frame,
            text="No Case Study modules are registered yet.",
            font=theme.FONT_TITLE,
            bg=theme.BG_APP,
            fg=theme.TEXT_MUTED,
        ).pack(expand=True)
        self.active_frame = frame
