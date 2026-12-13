import random

from src.dsa.sorting import merge_sort


def test_sorts_numbers():
    assert merge_sort([5, 2, 9, 1, 5, 6]) == [1, 2, 5, 5, 6, 9]


def test_empty_single_and_already_sorted():
    assert merge_sort([]) == []
    assert merge_sort([1]) == [1]
    assert merge_sort([1, 2, 3, 4]) == [1, 2, 3, 4]
    assert merge_sort([4, 3, 2, 1]) == [1, 2, 3, 4]


def test_does_not_modify_the_input():
    data = [3, 1, 2]
    result = merge_sort(data)
    assert data == [3, 1, 2]
    assert result == [1, 2, 3]
    assert result is not data


def test_key_function_and_strings():
    items = ["pear", "fig", "banana", "kiwi"]
    assert merge_sort(items) == ["banana", "fig", "kiwi", "pear"]
    assert merge_sort(items, key=len) == ["fig", "pear", "kiwi", "banana"]


def test_stability_ascending():
    rows = [("b", 1), ("a", 1), ("c", 0), ("d", 1), ("e", 0)]
    assert merge_sort(rows, key=lambda r: r[1]) == [
        ("c", 0),
        ("e", 0),
        ("b", 1),
        ("a", 1),
        ("d", 1),
    ]


def test_reverse_and_stability_descending():
    rows = [("b", 1), ("a", 1), ("c", 0), ("d", 1), ("e", 0)]
    assert merge_sort(rows, key=lambda r: r[1], reverse=True) == [
        ("b", 1),
        ("a", 1),
        ("d", 1),
        ("c", 0),
        ("e", 0),
    ]
    assert merge_sort([1, 3, 2], reverse=True) == [3, 2, 1]


def test_random_data_matches_builtin_sorted():
    rng = random.Random(11)
    data = [rng.randint(-1000, 1000) for _ in range(5000)]
    assert merge_sort(data) == sorted(data)
    assert merge_sort(data, reverse=True) == sorted(data, reverse=True)


def test_accepts_any_iterable():
    assert merge_sort(iter([3, 1, 2])) == [1, 2, 3]
    assert merge_sort((9, 8)) == [8, 9]
