import random
import pytest

from typing import Any

from src.dsa.min_heap import MinHeap


def drain(h):
    out = []
    while not h.is_empty():
        out.append(h.extract_min())
    return out


def test_extract_in_sorted_order():
    h = MinHeap()
    for k in [5, 3, 8, 1, 9, 2]:
        h.insert(k, f"loan{k}")
    assert [k for k, _ in drain(h)] == [1, 2, 3, 5, 8, 9]


def test_values_travel_with_keys():
    h = MinHeap()
    h.insert("2026-11-30", "loan-B")
    h.insert("2026-11-01", "loan-A")
    assert h.extract_min() == ("2026-11-01", "loan-A")
    assert h.extract_min() == ("2026-11-30", "loan-B")


def test_peek_min_does_not_remove():
    h = MinHeap()
    h.insert(4)
    h.insert(2)
    assert h.peek_min() == (2, None)
    assert len(h) == 2


def test_duplicate_keys():
    h = MinHeap()
    for _ in range(3):
        h.insert(7)
    h.insert(1)
    assert [k for k, _ in drain(h)] == [1, 7, 7, 7]


def test_heapify_builds_a_valid_heap():
    h = MinHeap()
    pairs = [(9, "i"), (4, "d"), (7, "g"), (1, "a"), (8, "h"), (2, "b")]
    h.heapify(pairs)
    assert len(h) == 6
    assert [k for k, _ in drain(h)] == [1, 2, 4, 7, 8, 9]


def test_heapify_replaces_old_contents_and_handles_empty():
    h = MinHeap()
    h.insert(100)
    h.heapify([])
    assert h.is_empty()
    h.heapify([(2, "x")])
    assert h.extract_min() == (2, "x")


def test_random_data_matches_sorted():
    rng = random.Random(3)
    keys = [rng.randint(0, 500) for _ in range(2000)]
    h = MinHeap()
    for k in keys:
        h.insert(k)
    assert [k for k, _ in drain(h)] == sorted(keys)
    h2 = MinHeap()
    h2.heapify([(k, None) for k in keys])
    assert [k for k, _ in drain(h2)] == sorted(keys)


def test_interleaved_insert_and_extract():
    h = MinHeap()
    h.insert(5)
    h.insert(3)
    assert h.extract_min()[0] == 3
    h.insert(1)
    h.insert(4)
    assert h.extract_min()[0] == 1
    assert h.extract_min()[0] == 4
    assert h.extract_min()[0] == 5


def test_error_cases() -> None:
    h: MinHeap[int, str] = MinHeap()

    with pytest.raises(IndexError):
        h.extract_min()

    with pytest.raises(IndexError):
        h.peek_min()

    invalid_list: Any = [1, 2, 3]
    with pytest.raises(TypeError):
        h.heapify(invalid_list)

    invalid_tuple_len: Any = [(1, 2, 3)]
    with pytest.raises(TypeError):
        h.heapify(invalid_tuple_len)
