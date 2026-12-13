import pytest

from src.dsa.queue import Queue


def test_fifo_order():
    q = Queue()
    for name in ["Alpha", "Bravo", "Charlie"]:
        q.enqueue(name)
    assert q.dequeue() == "Alpha"
    assert q.dequeue() == "Bravo"
    assert q.dequeue() == "Charlie"
    assert q.is_empty()


def test_front_does_not_remove():
    q = Queue()
    q.enqueue(1)
    q.enqueue(2)
    assert q.front() == 1
    assert q.front() == 1
    assert len(q) == 2


def test_is_empty_and_len_track_changes():
    q = Queue()
    assert q.is_empty() and len(q) == 0
    q.enqueue("x")
    assert not q.is_empty() and len(q) == 1
    q.dequeue()
    assert q.is_empty() and len(q) == 0


def test_reuse_after_emptying():
    q = Queue()
    q.enqueue(1)
    q.dequeue()
    q.enqueue(2)
    q.enqueue(3)
    assert q.to_list() == [2, 3]
    assert q.dequeue() == 2


def test_to_list_does_not_modify():
    q = Queue()
    for i in range(5):
        q.enqueue(i)
    assert q.to_list() == [0, 1, 2, 3, 4]
    assert len(q) == 5


def test_large_volume():
    q = Queue()
    for i in range(10000):
        q.enqueue(i)
    assert all(q.dequeue() == i for i in range(10000))
    assert q.is_empty()


def test_empty_queue_errors():
    q = Queue()
    with pytest.raises(IndexError):
        q.dequeue()
    with pytest.raises(IndexError):
        q.front()
