"""
D6 - Min-Heap

Overdue dashboard (earliest due date first).
Entries are (k, v) pairs ordered by key only.

COMPLEXITY TABLE
+-------------+----------+
| Operation   | Time     |
+-------------+----------+
| insert      | O(log n) |
| extract_min | O(log n) |
| peek_min    | O(1)     |
| heapify     | O(n)     |
| is_empty    | O(1)     |
+-------------+----------+

Space: O(n)
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING, Any, Generic, TypeVar

if TYPE_CHECKING:
    from _typeshed import SupportsDunderLT

Key = TypeVar("Key", bound="SupportsDunderLT[Any]")
Value = TypeVar("Value")


class MinHeap(Generic[Key, Value]):
    """Binary min-heap of (k, v) pairs."""

    def __init__(self) -> None:
        """Create an empty heap.
        Time: O(1).
        """
        self._data: list[tuple[Key, Value]] = []

    def insert(self, key: Key, value: Value = None) -> None:
        """Add an entry.
        Time: O(log n).
        """
        self._data.append((key, value))
        self._sift_up(len(self._data) - 1)

    def extract_min(self) -> tuple[Key, Value]:
        """Remove and return the entry with the smallest key.

        IndexError if empty.
        Time: O(log n).
        """
        if not self._data:
            raise IndexError("Extract minimum from an empty heap")
        smallest = self._data[0]
        last = self._data.pop()
        if self._data:
            self._data[0] = last
            self._sift_down(0)
        return smallest

    def peek_min(self) -> tuple[Key, Value]:
        """Smallest entry without removing it. IndexError if empty.
        Time: O(1).
        """
        if not self._data:
            raise IndexError("Peek minimum from an empty heap")
        return self._data[0]

    def heapify(self, pairs: Iterable[tuple[Key, Value]]) -> None:
        """Replace the contents with pairs (bottom-up build).

        TypeError if an item is not a (k, v) pair.
        Time: O(n).
        """
        entries: list[tuple[Key, Value]] = []
        for pair in pairs:
            if not isinstance(pair, tuple) or len(pair) != 2:
                raise TypeError("Heapify expects (k, v) tuples")
            entries.append(pair)
        self._data = entries
        for i in range(len(self._data) // 2 - 1, -1, -1):
            self._sift_down(i)

    def is_empty(self) -> bool:
        """True if there are no entries.
        Time: O(1).
        """
        return not self._data

    def _sift_up(self, i: int) -> None:
        """Move entry i up until its parent is no larger.
        Time: O(log n).
        """
        data = self._data
        while i > 0:
            parent = (i - 1) // 2
            if data[i][0] < data[parent][0]:
                data[i], data[parent] = data[parent], data[i]
                i = parent
            else:
                break

    def _sift_down(self, i: int) -> None:
        """Move entry i down until both children are no smaller.
        Time: O(log n).
        """
        data = self._data
        n = len(data)
        while True:
            left = 2 * i + 1
            right = left + 1
            smallest = i
            if left < n and data[left][0] < data[smallest][0]:
                smallest = left
            if right < n and data[right][0] < data[smallest][0]:
                smallest = right
            if smallest == i:
                break
            data[i], data[smallest] = data[smallest], data[i]
            i = smallest

    def __len__(self) -> int:
        """Number of entries.
        Time: O(1).
        """
        return len(self._data)
