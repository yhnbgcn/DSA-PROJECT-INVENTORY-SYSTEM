"""
D8 - Merge Sort (divide-and-conquer stable sort).

Sorting report exports by chosen key.
Preserves relative order of equal elements (stable).

COMPLEXITY TABLE
+------------+------------+
| Case       | Time       |
+------------+------------+
| Best       | O(n log n) |
| Average    | O(n log n) |
| Worst      | O(n log n) |
+------------+------------+

Space: O(n)
"""

from __future__ import annotations

from typing import Any, Callable, Iterable, List, Optional


def merge_sort(items: Iterable[Any],
               key: Optional[Callable[[Any], Any]] = None,
               reverse: bool = False) -> List[Any]:
    """Split in half, sort each half, then merge the two sorted halves.

    Time: O(n log n).
    """
    items = list(items)
    if len(items) <= 1:
        return items
    middle = len(items) // 2
    left = merge_sort(items[:middle], key, reverse)
    right = merge_sort(items[middle:], key, reverse)
    return merge(left, right, key, reverse)


def merge(left: List[Any], right: List[Any],
          key: Optional[Callable[[Any], Any]] = None,
          reverse: bool = False) -> List[Any]:
    """Merge two sorted lists into one.

    Time: O(len(left) + len(right)).
    """
    result = []
    i = j = 0

    while i < len(left) and j < len(right):
        a = left[i] if key is None else key(left[i])
        b = right[j] if key is None else key(right[j])
        take_left = (a >= b) if reverse else (a <= b)
        if take_left:
            result.append(left[i])
            i = i + 1
        else:
            result.append(right[j])
            j = j + 1

    result.extend(left[i:])
    result.extend(right[j:])
    return result
