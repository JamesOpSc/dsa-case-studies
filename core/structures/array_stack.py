"""
Fixed-capacity Array-Based Stack Abstract Data Type (LIFO).

Extracted from Case Study 1 (PUP Parking Garage) so ADTs remain isolated,
encapsulated, and reusable with zero UI framework dependencies.
"""

from __future__ import annotations

from typing import List, Optional

MAX_CAPACITY: int = 10


class StackOverflowError(Exception):
    """Raised when attempting to PUSH onto a full fixed-capacity stack."""


class StackUnderflowError(Exception):
    """Raised when attempting to POP or PEEK from an empty stack."""


class ArrayStack:
    """
    Explicit fixed-capacity Array-Based Stack Abstract Data Type (ADT).

    Strictly enforces LIFO (Last-In, First-Out) access exclusively at `top`:
      - Empty state: top == -1
      - Full state:  top == capacity - 1
      - Active size: top + 1

    No middle-of-array insertions, deletions, or slicing are permitted.
    """

    def __init__(self, capacity: int = MAX_CAPACITY) -> None:
        if capacity <= 0:
            raise ValueError("Stack capacity must be a positive integer.")
        self._capacity: int = capacity
        self._data: List[Optional[str]] = [None] * capacity
        self._top: int = -1

    @property
    def capacity(self) -> int:
        return self._capacity

    @property
    def top_index(self) -> int:
        return self._top

    def is_empty(self) -> bool:
        """Returns True if the stack contains 0 elements (top == -1)."""
        return self._top == -1

    def is_full(self) -> bool:
        """Returns True if the stack has reached maximum capacity."""
        return self._top == self._capacity - 1

    def size(self) -> int:
        """Returns current number of elements in the stack."""
        return self._top + 1

    def available_slots(self) -> int:
        """Returns remaining unoccupied slots in the fixed-size stack."""
        return self._capacity - self.size()

    def push(self, item: str) -> None:
        """Pushes an item onto the TOP of the stack in O(1) time."""
        if self.is_full():
            raise StackOverflowError(
                f"Stack Overflow: Garage capacity ({self._capacity}) reached."
            )
        self._top += 1
        self._data[self._top] = item

    def pop(self) -> str:
        """Removes and returns the item at the TOP of the stack in O(1) time."""
        if self.is_empty():
            raise StackUnderflowError("Stack Underflow: Stack is empty.")
        item = self._data[self._top]
        self._data[self._top] = None
        self._top -= 1
        assert item is not None
        return item

    def peek(self) -> str:
        """Inspects the item at the TOP without modifying the stack pointer."""
        if self.is_empty():
            raise StackUnderflowError("Stack Underflow: Stack is empty.")
        item = self._data[self._top]
        assert item is not None
        return item

    def clear(self) -> None:
        """Resets stack to empty state (CLEARSTACK)."""
        for i in range(self._top + 1):
            self._data[i] = None
        self._top = -1

    def snapshot_bottom_to_top(self) -> List[str]:
        """
        Read-only traversal snapshot from bottom (index 0) to top (index top)
        strictly for UI visualization and reporting without mutating stack state.
        """
        return [self._data[i] for i in range(self._top + 1) if self._data[i] is not None]
