"""
Abstract plugin contract for all Data Structures & Algorithms Case Studies.

Each Case Study (Stack Parking Garage, Queue, Linked List, Trees, etc.)
implements `CaseStudyModule` so it can plug cleanly into `CaseStudyApp`
and mount its Tkinter frame inside `MainAppWindow`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import tkinter as tk


class CaseStudyModule(ABC):
    """Abstract base contract for pluggable DSA Case Study modules."""

    module_id: str = ""
    title: str = ""
    short_title: str = ""
    topic: str = ""
    description: str = ""

    @abstractmethod
    def get_service(self) -> Any:
        """Returns the module's backend service instance."""

    @abstractmethod
    def build_view(self, parent: "tk.Widget") -> "tk.Frame":
        """Builds and returns the Tkinter Frame for this Case Study."""

    @abstractmethod
    def run_cli(self) -> None:
        """Runs this Case Study's interactive console mode."""

    @abstractmethod
    def reset(self) -> None:
        """Resets the module's internal state."""

    def run_demo(self) -> None:
        """Optional non-interactive lecture/walkthrough demo."""
        print(f"  [i] No automated walkthrough demo configured for '{self.title}'.")
