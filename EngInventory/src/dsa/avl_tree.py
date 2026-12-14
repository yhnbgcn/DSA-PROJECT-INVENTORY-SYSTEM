"""
D2 - AVL Tree

Sorted browse listing and range queries.

COMPLEXITY TABLE   (n = nodes, k = results of a range query)
+--------------------+------------+
| Operation          | Time       |
+--------------------+------------+
| insert             | O(log n)   |
| delete             | O(log n)   |
| search / contains  | O(log n)   |
| in_order_traversal | O(n)       |
| range_query        | O(log n+k) |
| rotation           | O(1)       |
+--------------------+------------+
Space: O(n)
"""

from __future__ import annotations

from typing import Any, List, Optional, Tuple


class _Node:
    """One tree node."""

    __slots__ = ("key", "value", "left", "right", "height")

    def __init__(self, key: Any, value: Any) -> None:
        self.key = key
        self.value = value
        self.left: Optional["_Node"] = None
        self.right: Optional["_Node"] = None
        self.height = 1


def _height(node: Optional[_Node]) -> int:
    """Height of a subtree (empty = 0).
    Time: O(1).
    """
    return node.height if node is not None else 0


def _update_height(node: _Node) -> None:
    """Recompute node.height from its children.
    Time: O(1).
    """
    lh = _height(node.left)
    rh = _height(node.right)
    node.height = 1 + (lh if lh > rh else rh)


def _balance_factor(node: _Node) -> int:
    """height(left) - height(right).
    Time: O(1).
    """
    return _height(node.left) - _height(node.right)


def _rotate_right(y: _Node) -> _Node:
    """Right rotation around y; returns the new subtree root.
    Time: O(1).
    """
    x = y.left
    y.left = x.right
    x.right = y
    _update_height(y)
    _update_height(x)
    return x


def _rotate_left(x: _Node) -> _Node:
    """Left rotation around x; returns the new subtree root.
    Time: O(1).
    """
    y = x.right
    x.right = y.left
    y.left = x
    _update_height(x)
    _update_height(y)
    return y


def _rebalance(node: _Node) -> _Node:
    """Refresh height, fix any imbalance, return the subtree root.
    Time: O(1).
    """
    _update_height(node)
    balance = _balance_factor(node)
    if balance > 1:
        if _balance_factor(node.left) < 0:  # left-right case
            node.left = _rotate_left(node.left)
        return _rotate_right(node)  # left-left case
    if balance < -1:
        if _balance_factor(node.right) > 0:  # right-left case
            node.right = _rotate_right(node.right)
        return _rotate_left(node)  # right-right case
    return node


def _remove_min(node: _Node) -> Optional[_Node]:
    """Detach the smallest node of a subtree; returns the new subtree root."""
    if node.left is None:
        return node.right
    node.left = _remove_min(node.left)
    return _rebalance(node)


class AVLTree:
    """Self-balancing binary search tree mapping key -> value."""

    def __init__(self) -> None:
        """Create an empty tree.
        Time: O(1).
        """
        self._root: Optional[_Node] = None
        self._size = 0

    def insert(self, key: Any, value: Any = None) -> bool:
        """Insert key -> value. True if new, False if a value was replaced.

        ValueError if key is None.
        Time: O(log n).
        """
        if key is None:
            raise ValueError("key must not be None")
        before = self._size
        self._root = self._insert(self._root, key, value)
        return self._size > before

    def _insert(self, node: Optional[_Node], key: Any, value: Any) -> _Node:
        if node is None:
            self._size += 1
            return _Node(key, value)
        if key < node.key:
            node.left = self._insert(node.left, key, value)
        elif key > node.key:
            node.right = self._insert(node.right, key, value)
        else:
            node.value = value
            return node
        return _rebalance(node)

    def delete(self, key: Any) -> bool:
        """Remove key. True if it existed.
        Time: O(log n).
        """
        before = self._size
        self._root = self._delete(self._root, key)
        return self._size < before

    def _delete(self, node: Optional[_Node], key: Any) -> Optional[_Node]:
        if node is None:
            return None
        if key < node.key:
            node.left = self._delete(node.left, key)
        elif key > node.key:
            node.right = self._delete(node.right, key)
        else:
            self._size -= 1
            if node.left is None:
                return node.right
            if node.right is None:
                return node.left
            successor = node.right
            while successor.left is not None:
                successor = successor.left
            node.key, node.value = successor.key, successor.value
            node.right = _remove_min(node.right)
        return _rebalance(node)

    def _find(self, key: Any) -> Optional[_Node]:
        node = self._root
        while node is not None:
            if key < node.key:
                node = node.left
            elif key > node.key:
                node = node.right
            else:
                return node
        return None

    def search(self, key: Any, default: Any = None) -> Any:
        """Value for key, or default.
        Time: O(log n).
        """
        node = self._find(key)
        return node.value if node is not None else default

    def contains(self, key: Any) -> bool:
        """True if key is present.
        Time: O(log n)."""
        return self._find(key) is not None

    def in_order_traversal(self) -> List[Tuple[Any, Any]]:
        """All (key, value) pairs in ascending key order.
        Time: O(n).
        """
        result: List[Tuple[Any, Any]] = []
        stack: List[_Node] = []
        current = self._root
        while stack or current is not None:
            while current is not None:
                stack.append(current)
                current = current.left
            current = stack.pop()
            result.append((current.key, current.value))
            current = current.right
        return result

    def range_query(self, low: Any, high: Any) -> List[Tuple[Any, Any]]:
        """All (key, value) with low <= key <= high, ascending.

        Time: O(log n + k). Empty list if low > high.
        """
        result: List[Tuple[Any, Any]] = []
        if low > high:
            return result
        self._range(self._root, low, high, result)
        return result

    def _range(
        self,
        node: Optional[_Node],
        low: Any,
        high: Any,
        out: List[Tuple[Any, Any]],
    ) -> None:
        if node is None:
            return
        if low < node.key:
            self._range(node.left, low, high, out)
        if low <= node.key <= high:
            out.append((node.key, node.value))
        if node.key < high:
            self._range(node.right, low, high, out)

    def height(self) -> int:
        """Height of the tree (empty = 0).
        Time: O(1).
        """
        return _height(self._root)

    def root_key(self) -> Any:
        """Key at the root, or None if empty.
        Time: O(1).
        """
        return self._root.key if self._root is not None else None

    def is_balanced(self) -> bool:
        """True if every balance factor is -1/0/1 and stored heights are right.
        Time: O(n).
        """
        return self._check(self._root) >= 0

    def _check(self, node: Optional[_Node]) -> int:
        if node is None:
            return 0
        lh = self._check(node.left)
        rh = self._check(node.right)
        if lh < 0 or rh < 0:
            return -1
        diff = lh - rh
        if diff > 1 or diff < -1:
            return -1
        expected = 1 + (lh if lh > rh else rh)
        if node.height != expected:
            return -1
        return expected

    def __len__(self) -> int:
        """Number of keys.
        Time: O(1).
        """
        return self._size
