"""
D3 - Trie

Used for prefix autocomplete in the search box.
Words are lower-cased and stripped; only ASCII characters are supported
(children are a fixed list of 128 slots indexed by ord(char)).

COMPLEXITY TABLE   (k = length of the word / prefix)
+---------------+--------------+
| Operation     | Time         |
+---------------+--------------+
| insert        | O(k)         |
| contains      | O(k)         |
| search_prefix | O(k + size)  |
| remove        | O(k)         |
+---------------+--------------+
Space: O(total characters stored * 128 slots per node)
"""

from __future__ import annotations

from typing import List, Optional, Tuple

_ALPHABET = 128


class _TrieNode:
    """One trie node."""

    __slots__ = ("children", "is_word", "child_count")

    def __init__(self) -> None:
        """An empty node with 128 unused child slots.
        Time: O(1).
        """
        self.children: List[Optional["_TrieNode"]] = [None] * _ALPHABET
        self.is_word = False
        self.child_count = 0


class Trie:
    """Prefix tree of words."""

    def __init__(self) -> None:
        """Create an empty trie.
        Time: O(1).
        """
        self._root = _TrieNode()
        self._size = 0
        self._nodes = 1

    @staticmethod
    def _clean(word: str) -> str:
        """Validate and normalize a word.
        Raise TypeError or ValueError for bad input.
        """
        if not isinstance(word, str):
            raise TypeError("word must be a str")
        text = word.strip().lower()
        if text == "":
            raise ValueError("word must not be empty")
        for ch in text:
            if ord(ch) >= _ALPHABET:
                raise ValueError("only ASCII characters are supported")
        return text

    def _walk(self, text: str) -> Optional[_TrieNode]:
        """Node reached by following text from the root, or None."""
        node = self._root
        for ch in text:
            o = ord(ch)
            if o >= _ALPHABET:
                return None
            node = node.children[o]
            if node is None:
                return None
        return node

    def insert(self, word: str) -> bool:
        """Add word. True if new, False if already present.
        Time: O(k).
        """
        text = self._clean(word)
        node = self._root
        for ch in text:
            o = ord(ch)
            child = node.children[o]
            if child is None:
                child = _TrieNode()
                node.children[o] = child
                node.child_count += 1
                self._nodes += 1
            node = child
        if node.is_word:
            return False
        node.is_word = True
        self._size += 1
        return True

    def contains(self, word: str) -> bool:
        """True only if word was inserted (not just a prefix).
        Time: O(k).
        """
        if not isinstance(word, str):
            raise TypeError("word must be a str")
        text = word.strip().lower()
        if text == "":
            return False
        node = self._walk(text)
        return node is not None and node.is_word

    def search_prefix(
        self, prefix: str, limit: Optional[int] = None
    ) -> List[str]:
        """Stored words starting with prefix, alphabetical.

        Unknown prefix -> []. Empty prefix -> every word. `limit` stops early.
        Time: O(k + size of the subtree visited).
        """
        if not isinstance(prefix, str):
            raise TypeError("prefix must be a str")
        if limit is not None and limit <= 0:
            return []
        text = prefix.lower()
        start = self._walk(text)
        if start is None:
            return []
        results: List[str] = []
        stack: List[Tuple[_TrieNode, str]] = [(start, text)]
        while stack:
            node, so_far = stack.pop()
            if node.is_word:
                results.append(so_far)
                if limit is not None and len(results) >= limit:
                    break
            for o in range(_ALPHABET - 1, -1, -1):
                child = node.children[o]
                if child is not None:
                    stack.append((child, so_far + chr(o)))
        return results

    def remove(self, word: str) -> bool:
        """Remove word. True if it existed. Prunes unused nodes.
        Time: O(k).
        """
        if not isinstance(word, str):
            raise TypeError("word must be a str")
        text = word.strip().lower()
        node = self._root
        path: List[Tuple[_TrieNode, int]] = []
        for ch in text:
            o = ord(ch)
            if o >= _ALPHABET:
                return False
            child = node.children[o]
            if child is None:
                return False
            path.append((node, o))
            node = child
        if not node.is_word:
            return False
        node.is_word = False
        self._size -= 1
        while path and not node.is_word and node.child_count == 0:
            parent, o = path.pop()
            parent.children[o] = None
            parent.child_count -= 1
            self._nodes -= 1
            node = parent
        return True

    def node_count(self) -> int:
        """Number of nodes including the root.
        Time: O(1).
        """
        return self._nodes

    def __len__(self) -> int:
        """Number of words stored.
        Time: O(1).
        """
        return self._size
