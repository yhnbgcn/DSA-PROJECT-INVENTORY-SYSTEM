"""
D5 - Stack

Undo of the most recent return transaction (Ctrl+Z).
All primary operations run at the tail of the backing list.

COMPLEXITY TABLE
+-----------+---------------+
| Operation | Time          |
+-----------+---------------+
| push      | O(1) amort.   |
| pop       | O(1)          |
| peek      | O(1)          |
| is_empty  | O(1)          |
| clear     | O(n)          |
+-----------+---------------+

Space: O(n)
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Generic, TypeVar

T = TypeVar("T")


class Stack(Generic[T]):
    """Array-backed LIFO stack."""

    def __init__(self, items: Iterable[T] | None = None) -> None:
        """Create an empty stack or initialize with items.
        Time: O(n).
        """
        self._data: list[T] = list(items) if items is not None else []

    def push(self, item: T) -> None:
        """Push an item onto the top of the stack.
        Time: O(1) amortized.
        """
        self._data.append(item)

    def pop(self) -> T:
        """Remove and return the top item.

        IndexError if empty.
        Time: O(1).
        """
        if not self._data:
            raise IndexError("Pop from an empty stack")
        return self._data.pop()

    def peek(self) -> T:
        """Top item without removing it. IndexError if empty.
        Time: O(1).
        """
        if not self._data:
            raise IndexError("Peek at an empty stack")
        return self._data[-1]

    def is_empty(self) -> bool:
        """True if there are no items.
        Time: O(1).
        """
        return not self._data

    def clear(self) -> None:
        """Remove all items.
        Time: O(n).
        """
        self._data.clear()

    def __len__(self) -> int:
        """Number of items.
        Time: O(1).
        """
        return len(self._data)
