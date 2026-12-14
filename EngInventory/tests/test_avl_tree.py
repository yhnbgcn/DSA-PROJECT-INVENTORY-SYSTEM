import pytest
from src.dsa.avl_tree import AVLTree


def test_insert_search_order():
    t = AVLTree()
    for k in [5, 3, 8, 1, 4]:
        assert t.insert(k, str(k)) is True
    assert t.insert(5, "five") is False and t.search(5) == "five"
    assert [k for k, _ in t.in_order_traversal()] == [1, 3, 4, 5, 8]
    assert len(t) == 5 and t.contains(4) and not t.contains(9)


def test_rotations_keep_balance():
    t = AVLTree()
    for k in range(1, 1024):
        t.insert(k)
    assert t.is_balanced() and t.height() <= 15


def test_each_rotation_case():
    for keys in ([3, 2, 1], [1, 2, 3], [3, 1, 2], [1, 3, 2]):
        t = AVLTree()
        for k in keys:
            t.insert(k)
        assert t.root_key() == 2 and t.is_balanced()


def test_delete_and_range():
    t = AVLTree()
    for k in range(20):
        t.insert(k, k)
    assert t.delete(10) and not t.delete(10) and t.is_balanced()
    assert [k for k, _ in t.range_query(5, 12)] == [5, 6, 7, 8, 9, 11, 12]
    assert t.range_query(12, 5) == []


def test_errors_and_empty():
    t = AVLTree()
    with pytest.raises(ValueError):
        t.insert(None)
    assert (
        t.in_order_traversal() == []
        and t.height() == 0
        and t.root_key() is None
    )
