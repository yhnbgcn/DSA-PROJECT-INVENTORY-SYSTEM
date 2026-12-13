import pytest

from src.dsa.stack import Stack


def test_lifo_order():
    s = Stack()
    for x in [1, 2, 3]:
        s.push(x)
    assert s.pop() == 3
    assert s.pop() == 2
    assert s.pop() == 1
    assert s.is_empty()


def test_peek_does_not_remove():
    s = Stack()
    s.push("a")
    s.push("b")
    assert s.peek() == "b"
    assert s.peek() == "b"
    assert len(s) == 2


def test_is_empty_and_len():
    s = Stack()
    assert s.is_empty() and len(s) == 0
    s.push(1)
    assert not s.is_empty() and len(s) == 1


def test_push_after_pop():
    s = Stack()
    s.push(1)
    s.pop()
    s.push(2)
    assert s.peek() == 2
    assert len(s) == 1


def test_stores_any_object():
    s = Stack()
    s.push({"loan": 7, "item": "multimeter"})
    s.push(None)
    assert s.pop() is None
    assert s.pop()["loan"] == 7


def test_large_volume():
    s = Stack()
    for i in range(10000):
        s.push(i)
    assert all(s.pop() == i for i in range(9999, -1, -1))


def test_empty_stack_errors():
    s = Stack()
    with pytest.raises(IndexError):
        s.pop()
    with pytest.raises(IndexError):
        s.peek()
