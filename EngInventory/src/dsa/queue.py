"""
D4 - Queue

FIFO waitlist per item when availability is zero.
All primary operations run in O(1) via head and tail pointers.

COMPLEXITY TABLE
+-----------+----------+
| Operation | Time     |
+-----------+----------+
| enqueue   | O(1)     |
| dequeue   | O(1)     |
| front     | O(1)     |
| is_empty  | O(1)     |
| size      | O(1)     |
| to_list   | O(n)     |
+-----------+----------+

Space: O(n)
"""

from __future__ import annotations

from typing import Any


class Node:
    def __init__(self, data: Any) -> None:
        self.data = data
        self.next: Node | None = None


class Queue:
    def __init__(self) -> None:
        """Create an empty queue.
        Time: O(1).
        """
        self.head: Node | None = None
        self.tail: Node | None = None
        self.count = 0

    def is_empty(self) -> bool:
        """Return True if the queue has no elements.
        Time: O(1).
        """
        return self.count == 0

    def enqueue(self, item: Any) -> None:
        """Append an item to the rear of the queue for FIFO ordering.
        Time: O(1).
        """
        node = Node(item)
        if not self.tail:
            self.head = node
            self.tail = node
        else:
            self.tail.next = node
            self.tail = node
        self.count += 1

    def dequeue(self) -> Any:
        """Remove and return the item at the front of the queue.
        Time: O(1).
        """
        if self.is_empty():
            raise IndexError("Dequeue from empty queue")
        head = self.head
        assert head is not None
        val = head.data
        self.head = head.next
        if self.head is None:
            self.tail = None
        self.count -= 1
        return val

    def front(self) -> Any:
        """Return the front item without removing it.
        Time: O(1).
        """
        if self.is_empty():
            raise IndexError("In front of empty queue")
        head = self.head
        assert head is not None
        return head.data

    def size(self) -> int:
        """Return the number of items currently in the queue.
        Time: O(1).
        """
        return self.count

    def to_list(self) -> list[Any]:
        """Return items from front to rear as a list.
        Time: O(n).
        """
        result = []
        curr = self.head
        while curr:
            result.append(curr.data)
            curr = curr.next
        return result

    def __len__(self) -> int:
        """Number of items.
        Time: O(1).
        """
        return self.count

    def __repr__(self) -> str:
        parts = [str(x) for x in self.to_list()]
        return "Queue([" + ", ".join(parts) + "])"
