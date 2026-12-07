"""
Centralized color palette, typography, and ttk styling helpers for CaseStudyApp.

Uses standard-library Tkinter/ttk tokens so the desktop UI runs anywhere
Python is installed with zero external package dependencies.
"""

from __future__ import annotations

import sys
import tkinter as tk
from tkinter import ttk
import zlib
from typing import Dict, Tuple

# ---------------------------------------------------------------------------
# Color Palette (PUP Maroon & Gold + Clean Engineering Workspace)
# ---------------------------------------------------------------------------

# Sidebar (Dark Slate)
SIDEBAR_BG = "#141923"
SIDEBAR_HEADER_BG = "#1B2230"
SIDEBAR_CARD_BG = "#1E2636"
SIDEBAR_CARD_HOVER = "#263147"
SIDEBAR_CARD_ACTIVE = "#800000"  # PUP Maroon
SIDEBAR_CARD_ACTIVE_BORDER = "#F5B82E"  # PUP Gold
SIDEBAR_TEXT = "#F8FAFC"
SIDEBAR_MUTED = "#94A3B8"
SIDEBAR_BORDER = "#2A3447"

# Workspace Surfaces (Windows 11 Mica-inspired light canvas)
APP_BG = "#F3F4F6"
CARD_BG = "#FFFFFF"
CARD_BORDER = "#DCE3EC"
SUBTLE_BG = "#F8FAFC"
DIVIDER = "#E2E8F0"

# Windows 11 Corner Radii
RADIUS_CARD = 12
RADIUS_BUTTON = 8
RADIUS_INPUT = 8
RADIUS_BADGE = 11
RADIUS_SLOT = 8
RADIUS_CAR = 7

# Typography Colors
TEXT_PRIMARY = "#0F172A"
TEXT_SECONDARY = "#475569"
TEXT_MUTED = "#64748B"

# Brand & Action Buttons
PUP_MAROON = "#800000"
PUP_MAROON_DARK = "#620000"
PUP_GOLD = "#F5B82E"

ARRIVE_BG = "#059669"
ARRIVE_HOVER = "#047857"
DEPART_BG = "#B91C1C"
DEPART_HOVER = "#991B1B"
SECONDARY_BG = "#E2E8F0"
SECONDARY_HOVER = "#CBD5E1"
SECONDARY_FG = "#0F172A"
SAMPLE_BG = "#1D4ED8"
SAMPLE_HOVER = "#1E40AF"

# Status Banner Variants: (bg, border, fg, tag_bg)
BANNER_NEUTRAL = ("#EFF6FF", "#93C5FD", "#1E3A8A", "#2563EB")
BANNER_SUCCESS = ("#ECFDF5", "#6EE7B7", "#065F46", "#059669")
BANNER_ERROR = ("#FEF2F2", "#FCA5A5", "#991B1B", "#DC2626")
BANNER_ANIMATING = ("#FFFBEB", "#FCD34D", "#92400E", "#D97706")

# Occupancy Badge Variants: (bg, fg)
BADGE_OK = ("#DCFCE7", "#166534")
BADGE_WARN = ("#FEF3C7", "#92400E")
BADGE_FULL = ("#FEE2E2", "#991B1B")
BADGE_NEUTRAL = ("#E2E8F0", "#334155")

# Garage Bay Canvas Palette
GARAGE_BG = "#0F172A"
GARAGE_PANEL_BG = "#162032"
GARAGE_BAY_EMPTY = "#1E293B"
GARAGE_BAY_BORDER = "#334155"
GARAGE_GATE_BG = "#1E293B"
GARAGE_DEAD_END_BG = "#7F1D1D"
GARAGE_DEAD_END_STRIPE = "#F59E0B"
GARAGE_EXIT_GATE_BG = "#064E3B"
GARAGE_EXIT_GATE_BORDER = "#10B981"
TEMP_STREET_BG = "#131C2E"
TEMP_SLOT_BORDER = "#334155"
TOP_BADGE_BG = "#F59E0B"
TOP_BADGE_FG = "#111827"
FRONT_BADGE_BG = "#10B981"
FRONT_BADGE_FG = "#052E16"
REAR_BADGE_BG = "#F59E0B"
REAR_BADGE_FG = "#111827"
HIGHLIGHT_OUTLINE = "#38BDF8"

# Distinct car body colors: (body_fill, cabin_accent, text_color)
CAR_PALETTE: Tuple[Tuple[str, str, str], ...] = (
    ("#2563EB", "#93C5FD", "#FFFFFF"),  # Cobalt Blue
    ("#0D9488", "#99F6E4", "#FFFFFF"),  # Teal
    ("#D97706", "#FDE68A", "#FFFFFF"),  # Amber
    ("#7C3AED", "#DDD6FE", "#FFFFFF"),  # Violet
    ("#DB2777", "#FBCFE8", "#FFFFFF"),  # Rose
    ("#059669", "#A7F3D0", "#FFFFFF"),  # Emerald
    ("#EA580C", "#FED7AA", "#FFFFFF"),  # Burnt Orange
    ("#0284C7", "#BAE6FD", "#FFFFFF"),  # Sky Blue
    ("#9333EA", "#E9D5FF", "#FFFFFF"),  # Purple
    ("#4F46E5", "#C7D2FE", "#FFFFFF"),  # Indigo
)

# ---------------------------------------------------------------------------
# Font Helpers
# ---------------------------------------------------------------------------

UI_FAMILY = "Segoe UI" if sys.platform.startswith("win") else "Helvetica"
MONO_FAMILY = "Consolas" if sys.platform.startswith("win") else "Courier New"

FONTS: Dict[str, Tuple[object, ...]] = {
    "app_title": (UI_FAMILY, 15, "bold"),
    "app_subtitle": (UI_FAMILY, 9),
    "section_label": (UI_FAMILY, 8, "bold"),
    "sidebar_title": (UI_FAMILY, 10, "bold"),
    "sidebar_topic": (UI_FAMILY, 8),
    "view_title": (UI_FAMILY, 17, "bold"),
    "view_subtitle": (UI_FAMILY, 9),
    "card_title": (UI_FAMILY, 10, "bold"),
    "body": (UI_FAMILY, 10),
    "body_bold": (UI_FAMILY, 10, "bold"),
    "small": (UI_FAMILY, 9),
    "small_bold": (UI_FAMILY, 9, "bold"),
    "plate_entry": (MONO_FAMILY, 12, "bold"),
    "mono": (MONO_FAMILY, 9),
    "mono_bold": (MONO_FAMILY, 9, "bold"),
    "badge": (UI_FAMILY, 9, "bold"),
    "canvas_title": (UI_FAMILY, 10, "bold"),
    "canvas_sub": (UI_FAMILY, 8),
    "canvas_slot": (MONO_FAMILY, 9, "bold"),
    "canvas_plate": (MONO_FAMILY, 10, "bold"),
    "canvas_meta": (MONO_FAMILY, 8),
}


def car_colors_for_plate(plate: str) -> Tuple[str, str, str]:
    """Deterministically picks a high-contrast car color scheme for a plate."""
    digest = zlib.crc32(plate.encode("utf-8"))
    return CAR_PALETTE[digest % len(CAR_PALETTE)]


def configure_styles(root: tk.Misc) -> None:
    """Applies clean, consistent ttk styling across platforms."""
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(
        "App.Treeview",
        background=CARD_BG,
        foreground=TEXT_PRIMARY,
        fieldbackground=CARD_BG,
        rowheight=28,
        font=FONTS["small"],
        borderwidth=0,
    )
    style.map(
        "App.Treeview",
        background=[("selected", "#DBEAFE")],
        foreground=[("selected", TEXT_PRIMARY)],
    )
    style.configure(
        "App.Treeview.Heading",
        background="#1E293B",
        foreground="#FFFFFF",
        relief="flat",
        font=FONTS["small_bold"],
        padding=(8, 6),
    )
    style.map(
        "App.Treeview.Heading",
        background=[("active", "#334155")],
    )

    style.configure(
        "App.TNotebook",
        background=CARD_BG,
        borderwidth=0,
        tabmargins=(0, 0, 0, 0),
    )
    style.configure(
        "App.TNotebook.Tab",
        background=SECONDARY_BG,
        foreground=TEXT_SECONDARY,
        padding=(12, 5),
        font=FONTS["small_bold"],
        borderwidth=0,
    )
    style.map(
        "App.TNotebook.Tab",
        background=[("selected", "#1E293B"), ("active", "#CBD5E1")],
        foreground=[("selected", "#FFFFFF"), ("active", TEXT_PRIMARY)],
    )

    style.configure(
        "App.TCheckbutton",
        background=CARD_BG,
        foreground=TEXT_SECONDARY,
        font=FONTS["small"],
    )
    style.map(
        "App.TCheckbutton",
        background=[("active", CARD_BG)],
    )
