from src.dsa.binary_search import binary_search, lower_bound


def test_found_and_missing():
    arr = [1, 3, 5, 7, 9]
    assert binary_search(arr, 7) == 3 and binary_search(arr, 1) == 0
    assert binary_search(arr, 4) == -1 and binary_search(arr, 10) == -1


def test_empty_and_single():
    assert binary_search([], 1) == -1 and binary_search([4], 4) == 0


def test_first_duplicate():
    assert binary_search([1, 2, 2, 2, 3], 2) == 1


def test_lower_bound():
    arr = [10, 20, 30]
    assert lower_bound(arr, 5) == 0 and lower_bound(arr, 20) == 1
    assert lower_bound(arr, 25) == 2 and lower_bound(arr, 99) == 3


def test_key_function():
    rows = [("a", 1), ("b", 5), ("c", 9)]
    assert binary_search(rows, 5, key=lambda r: r[1]) == 1
    assert binary_search(rows, 6, key=lambda r: r[1]) == -1
