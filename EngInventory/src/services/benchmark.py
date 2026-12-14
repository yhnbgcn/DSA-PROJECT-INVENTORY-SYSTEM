"""Benchmarks + test-data generator.

Compares a deliberately slow linear scan with the optimized structures on the
live dataset and logs the timings to app.log.
"""

from __future__ import annotations

import logging
import time
from typing import Callable, List, Tuple

from src.dsa.binary_search import binary_search
from src.dsa.sorting import merge_sort
from src.models.item import Item
from src.services.item_service import ItemService

log = logging.getLogger(__name__)

TEST_PREFIX = "T"
_NOUNS = (
    "Multimeter",
    "Oscilloscope",
    "Caliper",
    "Micrometer",
    "Wrench",
    "Soldering Station",
    "Power Supply",
    "Function Generator",
    "Drill",
    "Torque Gauge",
    "Thermometer",
    "Breadboard Kit",
    "Clamp Meter",
    "Level",
    "Hammer",
    "Protractor",
)
_CATS = ("Electronics", "Mechanical", "Civil", "Chemical", "Safety")


def generate_items(count: int, start: int = 1) -> List[Item]:
    """Create `count` fake items with unique IDs/serials.
    Time: O(count).
    """
    items = []
    for n in range(start, start + count):
        noun = _NOUNS[n % len(_NOUNS)]
        qty = 1 + n % 6
        items.append(
            Item(
                f"{TEST_PREFIX}{n:05d}",
                f"{noun} {n:05d}",
                _CATS[n % len(_CATS)],
                qty,
                qty,
                None,
                None,
                "TestCo",
                f"M{n % 97}",
                f"TST-{n:06d}",
                "Good",
                f"Lab {n % 9} - Shelf {n % 5}",
                "2024-01-01",
            )
        )
    return items


def _time_ms(fn: Callable[[], object], repeats: int) -> float:
    start = time.perf_counter()
    for _ in range(repeats):
        fn()
    return (time.perf_counter() - start) * 1000.0 / repeats


def run_benchmark(
    items: ItemService, repeats: int = 200
) -> List[Tuple[str, str, float]]:
    """Return (method, Big-O, average ms) rows over the current dataset."""
    everything = items.browse()
    n = len(everything)
    if n == 0:
        raise ValueError("No items to benchmark.")
    target = everything[n * 2 // 3]
    by_id = merge_sort(everything, key=lambda i: i.item_id)
    prefix = target.name[:4].lower()

    def linear_id():
        for i in everything:
            if i.item_id == target.item_id:
                return i

    def linear_prefix():
        return [i for i in everything if i.name.lower().startswith(prefix)]

    rows = [
        (
            "Linear scan by ID",
            "O(n)",
            _time_ms(linear_id, max(1, repeats // 10)),
        ),
        (
            "Binary search by ID (sorted array)",
            "O(log n)",
            _time_ms(
                lambda: binary_search(
                    by_id, target.item_id, key=lambda i: i.item_id
                ),
                repeats,
            ),
        ),
        (
            "Hash table lookup by ID",
            "O(1)",
            _time_ms(lambda: items.get(target.item_id), repeats),
        ),
        (
            "Linear scan by name prefix",
            "O(n)",
            _time_ms(linear_prefix, max(1, repeats // 10)),
        ),
        (
            "AVL range query by name prefix",
            "O(log n + k)",
            _time_ms(lambda: items.search(prefix), repeats),
        ),
        (
            "Trie autocomplete (8 names)",
            "O(k + size)",
            _time_ms(lambda: items.suggest(prefix, 8), repeats),
        ),
    ]
    for label, big_o, ms in rows:
        log.info("BENCH | n=%d | %s | %s | %.4f ms", n, label, big_o, ms)
    return rows
