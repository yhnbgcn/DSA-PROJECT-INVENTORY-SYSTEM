from src.dsa.linked_list import LinkedList


def test_insert_traverse():
    ll = LinkedList()
    for x in (1, 2, 3):
        ll.insert(x)
    ll.insert_front(0)
    assert ll.traverse() == [0, 1, 2, 3] and len(ll) == 4


def test_remove_head_middle_tail():
    ll = LinkedList()
    for x in (1, 2, 3, 4):
        ll.insert(x)
    assert ll.remove(1) and ll.remove(3) and ll.remove(4)
    assert ll.traverse() == [2]
    ll.insert(9)
    assert ll.traverse() == [2, 9]


def test_remove_missing_and_empty():
    ll = LinkedList()
    assert ll.is_empty() and ll.remove(1) is False
    assert ll.find(lambda x: True) is None


def test_find_and_remove_where():
    ll = LinkedList()
    for x in ("aa", "bb", "cc"):
        ll.insert(x)
    assert ll.find(lambda s: s.startswith("b")) == "bb"
    assert ll.remove_where(lambda s: s == "cc") and ll.traverse() == [
        "aa",
        "bb",
    ]


def test_remove_last_then_reinsert():
    ll = LinkedList()
    ll.insert(1)
    ll.remove(1)
    assert ll.is_empty()
    ll.insert(2)
    assert ll.traverse() == [2] and list(ll) == [2]
