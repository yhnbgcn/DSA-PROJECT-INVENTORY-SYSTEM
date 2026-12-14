"""
D7 - Singly Linked List.

Used as the record store for active loans.

COMPLEXITY TABLE   (n = nodes)
+--------------+------+
| Operation    | Time |
+--------------+------+
| insert       | O(1) |
| insert_front | O(1) |
| remove       | O(n) |
| remove_where | O(n) |
| find         | O(n) |
| traverse     | O(n) |
+--------------+------+
Space: O(n)
"""

from __future__ import annotations

from typing import Any, Callable, Iterator, List, Optional


class _Node:
    """One list node."""

    __slots__ = ("data", "next")

    def __init__(self, data: Any) -> None:
        """Wrap one value; next is filled in when linked.
        Time: O(1).
        """
        self.data = data
        self.next: Optional["_Node"] = None


class LinkedList:
    """Singly linked list with head and tail pointers."""

    def __init__(self) -> None:
        """Create an empty list.
        Time: O(1).
        """
        self._head: Optional[_Node] = None
        self._tail: Optional[_Node] = None
        self._size = 0

    def insert(self, data: Any) -> None:
        """Append data at the end.
        Time: O(1).
        """
        node = _Node(data)
        if self._tail is None:
            self._head = node
        else:
            self._tail.next = node
        self._tail = node
        self._size += 1

    def insert_front(self, data: Any) -> None:
        """Add data at the start.
        Time: O(1).
        """
        node = _Node(data)
        node.next = self._head
        self._head = node
        if self._tail is None:
            self._tail = node
        self._size += 1

    def remove_where(self, predicate: Callable[[Any], bool]) -> bool:
        """Remove the first item for which predicate(item) is True.

        True if something was removed.
        Time: O(n).
        """
        prev: Optional[_Node] = None
        node = self._head
        while node is not None:
            if predicate(node.data):
                if prev is None:
                    self._head = node.next
                else:
                    prev.next = node.next
                if node is self._tail:
                    self._tail = prev
                self._size -= 1
                return True
            prev = node
            node = node.next
        return False

    def remove(self, data: Any) -> bool:
        """Remove the first item equal to data. True if found.
        Time: O(n).
        """
        return self.remove_where(lambda item: item == data)

    def find(self, predicate: Callable[[Any], bool]) -> Any:
        """First item for which predicate(item) is True, else None.
        Time: O(n).
        """
        node = self._head
        while node is not None:
            if predicate(node.data):
                return node.data
            node = node.next
        return None

    def __iter__(self) -> Iterator[Any]:
        """Iterate front to back.
        Time: O(n).
        """
        node = self._head
        while node is not None:
            yield node.data
            node = node.next

    def traverse(self) -> List[Any]:
        """All items front to back as a list.
        Time: O(n).
        """
        return list(self)

    def is_empty(self) -> bool:
        """True if there are no items.
        Time: O(1).
        """
        return self._size == 0

    def __len__(self) -> int:
        """Number of items.
        Time: O(1).
        """
        return self._size
