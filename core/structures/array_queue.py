"""
Fixed-capacity Circular Array-Based Queue Abstract Data Type (FIFO).

Mirrors `ArrayStack` so ADTs remain isolated, encapsulated, and reusable across
Case Studies with zero UI framework dependencies.
"""

from __future__ import annotations

from typing import List, Optional

from core.structures.array_stack import MAX_CAPACITY


class QueueOverflowError(Exception):
    """Raised when attempting to ENQUEUE onto a full fixed-capacity queue."""


class QueueUnderflowError(Exception):
    """Raised when attempting to DEQUEUE or PEEK from an empty queue."""


class ArrayQueue:
    """
    Explicit fixed-capacity Circular Array-Based Queue Abstract Data Type (ADT).

    Strictly enforces FIFO (First-In, First-Out) access at opposite ends:
      - Insertions (`enqueue`) occur exclusively at `REAR`.
      - Deletions (`dequeue`) occur exclusively at `FRONT`.
      - Empty state: count == 0 (front_index == -1, rear_index == -1).
      - Full state:  count == capacity.

    No middle-of-array insertions, deletions, or slicing are permitted.
    """

    def __init__(self, capacity: int = MAX_CAPACITY) -> None:
        if capacity <= 0:
            raise ValueError("Queue capacity must be a positive integer.")
        self._capacity: int = capacity
        self._data: List[Optional[str]] = [None] * capacity
        self._front: int = 0
        self._rear: int = -1
        self._count: int = 0

    @property
    def capacity(self) -> int:
        return self._capacity

    @property
    def front_index(self) -> int:
        return -1 if self._count == 0 else self._front

    @property
    def rear_index(self) -> int:
        return -1 if self._count == 0 else self._rear

    def is_empty(self) -> bool:
        """Returns True if the queue contains 0 elements."""
        return self._count == 0

    def is_full(self) -> bool:
        """Returns True if the queue has reached maximum capacity."""
        return self._count == self._capacity

    def size(self) -> int:
        """Returns current number of elements in the queue."""
        return self._count

    def available_slots(self) -> int:
        """Returns remaining unoccupied slots in the fixed-size queue."""
        return self._capacity - self._count

    def enqueue(self, item: str) -> None:
        """Inserts an item at the REAR of the queue in O(1) time."""
        if self.is_full():
            raise QueueOverflowError(
                f"Queue Overflow: Garage capacity ({self._capacity}) reached."
            )
        self._rear = (self._rear + 1) % self._capacity
        self._data[self._rear] = item
        self._count += 1

    def dequeue(self) -> str:
        """Removes and returns the item at the FRONT of the queue in O(1) time."""
        if self.is_empty():
            raise QueueUnderflowError("Queue Underflow: Queue is empty.")
        item = self._data[self._front]
        self._data[self._front] = None
        self._count -= 1
        if self._count == 0:
            self._front = 0
            self._rear = -1
        else:
            self._front = (self._front + 1) % self._capacity
        assert item is not None
        return item

    def peek_front(self) -> str:
        """Inspects the item at the FRONT without modifying queue pointers."""
        if self.is_empty():
            raise QueueUnderflowError("Queue Underflow: Queue is empty.")
        item = self._data[self._front]
        assert item is not None
        return item

    def peek_rear(self) -> str:
        """Inspects the item at the REAR without modifying queue pointers."""
        if self.is_empty():
            raise QueueUnderflowError("Queue Underflow: Queue is empty.")
        item = self._data[self._rear]
        assert item is not None
        return item

    def peek(self) -> str:
        """Alias for `peek_front()` inspecting the next item to dequeue."""
        return self.peek_front()

    def clear(self) -> None:
        """Resets queue to empty state."""
        for i in range(self._capacity):
            self._data[i] = None
        self._front = 0
        self._rear = -1
        self._count = 0

    def snapshot_front_to_rear(self) -> List[str]:
        """
        Read-only traversal snapshot from FRONT (index 0) to REAR (last item)
        strictly for UI visualization and reporting without mutating queue state.
        """
        result: List[str] = []
        for i in range(self._count):
            item = self._data[(self._front + i) % self._capacity]
            if item is not None:
                result.append(item)
        return result
