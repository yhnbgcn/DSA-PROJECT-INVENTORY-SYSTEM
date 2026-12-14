"""
D1 - Hash Table

Item lookup by Item ID / serial number.
Uses multiplicative hashing for int keys and DJB2 for str keys.

COMPLEXITY TABLE
+-----------+---------------+
| Operation | Time          |
+-----------+---------------+
| insert    | O(1) amort.   |
| get       | O(1) avg.     |
| delete    | O(1) avg.     |
| contains  | O(1) avg.     |
| keys      | O(n + m)      |
| items     | O(n + m)      |
+-----------+---------------+

Space: O(n + m)  (n = entries, m = bucket count)
"""

from __future__ import annotations

from typing import Any, Iterator


class Node:
    """One entry in a bucket's chain."""

    __slots__ = ("key", "value", "next")

    def __init__(self, key: Any, value: Any, next: Node | None = None) -> None:
        """Store one key/value pair and link it to the next node.
        Time: O(1).
        """
        self.key = key
        self.value = value
        self.next = next


class HashTable:
    """Separate-chaining hash table for int and str keys."""

    def __init__(self, limit: int = 16, upper_limit: float = 0.75) -> None:
        """Create an empty hash table.
        Time: O(m).
        """
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise ValueError("Limit must be an integer >= 1")
        if upper_limit <= 0:
            raise ValueError("Upper limit must be > 0")
        self._buckets: list[Node | None] = [None] * limit
        self._size = 0
        self._max_load = upper_limit

    def _hash(self, key: Any) -> int:
        """32-bit hash of an int or str key.
        Time: O(len(key)) for str.
        """
        if isinstance(key, bool) or not isinstance(key, (int, str)):
            raise TypeError("Keys must be a/an int or str")
        if isinstance(key, int):
            return (key * 2654435761) & 0xFFFFFFFF
        h = 5381
        for ch in key:
            h = ((h << 5) + h + ord(ch)) & 0xFFFFFFFF
        return h

    def _index(self, key: Any) -> int:
        """Bucket number for key.
        Time: O(1) for ints, O(len(key)) for str.
        """
        return self._hash(key) % len(self._buckets)

    def insert(self, key: Any, value: Any) -> bool:
        """Insert or update a (key, value) pair.
        Time: O(1) amortized.
        """
        idx = self._index(key)
        node = self._buckets[idx]
        while node is not None:
            if node.key == key:
                node.value = value
                return False
            node = node.next
        self._buckets[idx] = Node(key, value, self._buckets[idx])
        self._size += 1
        if self._size / len(self._buckets) > self._max_load:
            self._resize(len(self._buckets) * 2)
        return True

    def get(self, key: Any, default: Any = None) -> Any:
        """Return the value for key, or default if not found.
        Time: O(1) average.
        """
        node = self._buckets[self._index(key)]
        while node is not None:
            if node.key == key:
                return node.value
            node = node.next
        return default

    def delete(self, key: Any) -> bool:
        """Remove key from the table if present.
        Time: O(1) average.
        """
        idx = self._index(key)
        prev: Node | None = None
        node = self._buckets[idx]
        while node is not None:
            if node.key == key:
                if prev is None:
                    self._buckets[idx] = node.next
                else:
                    prev.next = node.next
                self._size -= 1
                return True
            prev = node
            node = node.next
        return False

    def contains(self, key: Any) -> bool:
        """Return True if key exists in the table.
        Time: O(1) average.
        """
        node = self._buckets[self._index(key)]
        while node is not None:
            if node.key == key:
                return True
            node = node.next
        return False

    def _resize(self, new_limit: int) -> None:
        """Re-hash every node into a bigger bucket array.
        Time: O(n + m).
        """
        new_buckets: list[Node | None] = [None] * new_limit
        for head in self._buckets:
            node = head
            while node is not None:
                next_node = node.next
                idx = self._hash(node.key) % new_limit
                node.next = new_buckets[idx]
                new_buckets[idx] = node
                node = next_node
        self._buckets = new_buckets

    def keys(self) -> Iterator[Any]:
        """Yield all keys in the table.
        Time: O(n + m).
        """
        for head in self._buckets:
            node = head
            while node is not None:
                yield node.key
                node = node.next

    def items(self) -> Iterator[tuple[Any, Any]]:
        """Yield all (key, value) pairs in the table.
        Time: O(n + m).
        """
        for head in self._buckets:
            node = head
            while node is not None:
                yield node.key, node.value
                node = node.next

    @property
    def limit(self) -> int:
        """Current number of buckets.
        Time: O(1).
        """
        return len(self._buckets)

    def __len__(self) -> int:
        """Number of entries.
        Time: O(1).
        """
        return self._size

    def __contains__(self, key: Any) -> bool:
        """Support 'key in table' membership check.
        Time: O(1) average.
        """
        return self.contains(key)
