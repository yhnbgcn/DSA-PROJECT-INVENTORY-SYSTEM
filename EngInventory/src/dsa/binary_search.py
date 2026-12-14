"""
D9 - Binary Search.

Used for fast lookup inside any sorted array or section
(e.g. a sorted report list). The array MUST already be sorted ascending by
the same key because checking would cost O(n)).

COMPLEXITY TABLE   (n = items)
+---------------+----------+
| Operation     | Time     |
+---------------+----------+
| binary_search | O(log n) |
| lower_bound   | O(log n) |
+---------------+----------+
Space: O(1) (iterative)
"""

from __future__ import annotations

from typing import Any, Callable, Optional, Sequence


def lower_bound(
    arr: Sequence[Any], target: Any, key: Optional[Callable[[Any], Any]] = None
) -> int:
    """Index of the first item whose key is >= target (len(arr) if none).
    Time: O(log n).
    """
    keyf = key if key is not None else (lambda x: x)
    low = 0
    high = len(arr)
    while low < high:
        mid = (low + high) // 2
        if keyf(arr[mid]) < target:
            low = mid + 1
        else:
            high = mid
    return low


def binary_search(
    arr: Sequence[Any], target: Any, key: Optional[Callable[[Any], Any]] = None
) -> int:
    """Index of the FIRST item whose key equals target, or -1 if absent.
    Time: O(log n).
    """
    keyf = key if key is not None else (lambda x: x)
    i = lower_bound(arr, target, key)
    if i < len(arr) and keyf(arr[i]) == target:
        return i
    return -1
