"""ItemService - in-memory item indexes kept in sync with SQLite.
Writes are also persisted to SQLite.

Every mutation writes to SQLite first (inside a transaction) and only then
updates the in-memory structures, so memory never gets ahead of the database.
"""

from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Callable, List, Optional, Tuple

from src.db.db_manager import Database
from src.dsa.avl_tree import AVLTree
from src.dsa.hash_table import HashTable
from src.dsa.sorting import merge_sort
from src.dsa.trie import Trie
from src.models.item import Item

log = logging.getLogger(__name__)

CONDITIONS = ("Good", "Damaged", "Lost")
_HIGH = "\U0010ffff"


def _key(item: Item) -> Tuple[str, str]:
    """AVL key: unique because item_id breaks name ties.
    Time: O(1).
    """
    return (item.name.strip().lower(), item.item_id)


class ItemService:
    """Item catalogue: add, delete, search, browse, availability."""

    def __init__(self, db: Database, images) -> None:
        """`images` is the ImageService.
        Time: O(1).
        """
        self._db = db
        self._images = images
        self._by_id = HashTable()
        self._by_serial = HashTable()
        self._tree = AVLTree()
        self._trie = Trie()
        self._next_num = 1
        self._delete_guards: List[Callable[[str], None]] = []
        self._after_delete: List[Callable[[str], None]] = []

    @property
    def images(self):
        """The ImageService used by this catalogue.
        Time: O(1).
        """
        return self._images

    # hooks (BorrowService registers these)
    def add_delete_guard(self, guard: Callable[[str], None]) -> None:
        """guard(item_id) raises ValueError to veto a delete.
        Time: O(1).
        """
        self._delete_guards.append(guard)

    def add_after_delete(self, hook: Callable[[str], None]) -> None:
        """hook(item_id) runs after an item was deleted.
        Time: O(1).
        """
        self._after_delete.append(hook)

    # loading/indexing
    def load_all(self) -> None:
        """Rebuild every in-memory structure from SQLite.
        Time: O(N log N).
        """
        self._by_id = HashTable()
        self._by_serial = HashTable()
        self._tree = AVLTree()
        self._trie = Trie()
        self._next_num = 1
        for item in self._db.all_items():
            self._index(item)
        log.info("Loaded %d items into memory.", len(self._by_id))

    def _index(self, item: Item) -> None:
        """Add item to every structure.
        Time: O(log n + k).
        """
        self._by_id.insert(item.item_id, item)
        if item.serial_number:
            self._by_serial.insert(item.serial_number.upper(), item)
        self._tree.insert(_key(item), item)
        try:
            self._trie.insert(item.name)
        except ValueError:  # empty / non-ASCII name: still searchable via AVL
            pass
        tail = item.item_id[1:]
        if item.item_id[:1] == "E" and tail.isdigit():
            self._next_num = max(self._next_num, int(tail) + 1)

    def _unindex(self, item: Item) -> None:
        """Remove item from every structure.
        Time: O(log n + k).
        """
        self._by_id.delete(item.item_id)
        if item.serial_number:
            self._by_serial.delete(item.serial_number.upper())
        self._tree.delete(_key(item))
        name = item.name.strip().lower()
        if not self._tree.range_query((name, ""), (name, _HIGH)):
            self._trie.remove(name)

    # lookups
    def get(self, item_id: str) -> Optional[Item]:
        """Item by exact ID or None.
        Time: O(1) average.
        """
        return self._by_id.get(item_id)

    def require(self, item_id: str) -> Item:
        """Item by ID or ValueError.
        Time: O(1) average.
        """
        item = self.get(item_id)
        if item is None:
            raise ValueError(f"Item '{item_id}' does not exist.")
        return item

    def find_exact(self, text: str) -> Optional[Item]:
        """Item whose ID or serial number equals text (case-insensitive).
        Time: O(1) average.
        """
        t = text.strip().lstrip("#")
        if not t:
            return None
        return (
            self.get(t)
            or self.get(t.upper())
            or self._by_serial.get(t.upper())
        )

    def count(self) -> int:
        """Number of items.
        Time: O(1).
        """
        return len(self._by_id)

    def suggest(self, prefix: str, limit: int = 8) -> List[str]:
        """Autocomplete names (trie).
        Time: O(k + size visited).
        """
        prefix = prefix.strip().lower()
        if not prefix:
            return []
        return self._trie.search_prefix(prefix, limit)

    def search(self, text: str, category: Optional[str] = None) -> List[Item]:
        """Live search: exact ID/serial first, then name prefix (A-Z).

        Optional category filter. Empty text returns everything.
        Time: O(log n + k).
        """
        text = text.strip()
        found: List[Item] = []
        exact = self.find_exact(text)
        if exact is not None:
            found.append(exact)
        p = text.lower()
        for _, item in self._tree.range_query((p, ""), (p + _HIGH, _HIGH)):
            if item is not exact:
                found.append(item)
        if category:
            found = [i for i in found if i.category == category]
        return found

    def browse(
        self, category: Optional[str] = None, by: str = "name"
    ) -> List[Item]:
        """Sorted listing. by='name' (A-Z, AVL in-order) or 'category'.
        Time: O(n) for name, O(n log n) for category.
        """
        items = [v for _, v in self._tree.in_order_traversal()]
        if category:
            items = [i for i in items if i.category == category]
        if by == "category":
            return merge_sort(
                items, key=lambda i: i.category.lower()
            )  # stable
        return items

    def categories(self) -> List[str]:
        """Distinct categories, sorted.
        Time: O(n log n).
        """
        seen = HashTable()
        for _, item in self._by_id.items():
            seen.insert(item.category, True)
        return merge_sort(list(seen.keys()), key=lambda c: c.lower())

    def stats(self) -> Tuple[int, int, int, float]:
        """Summarize units, types, and Good-condition coverage.
        Time: O(n).
        """
        total = avail = good = types = 0
        for _, item in self._by_id.items():
            total += item.quantity
            avail += item.available
            types += 1
            good += item.condition == "Good"
        return total, avail, types, (100.0 * good / types if types else 0.0)

    def next_item_id(self) -> str:
        """Auto Item ID 'E001', 'E002', ...
        Time: O(1).
        """
        return f"E{self._next_num:03d}"

    def _has_name_model(self, name: str, model: str) -> bool:
        n = name.strip().lower()
        return any(
            i.model.lower() == model.lower()
            for _, i in self._tree.range_query((n, ""), (n, _HIGH))
        )

    # mutations
    def add_item(
        self,
        name: str,
        category: str,
        quantity: int,
        image_source: Optional[str] = None,
        actor: str = "system",
        *,
        manufacturer: str = "",
        model: str = "",
        serial_number: str = "",
        condition: str = "Good",
        storage_location: str = "",
        date_acquired: str = "",
    ) -> Item:
        """Validate, store (DB then memory) and return the new Item.

        Every specification field is required; duplicate serial numbers and
        duplicate (name, model) pairs are rejected.
        Time: O(log n + k).
        """
        name, category = name.strip(), category.strip()
        manufacturer, model = manufacturer.strip(), model.strip()
        serial_number = serial_number.strip()
        storage_location = storage_location.strip()
        date_acquired = date_acquired.strip()
        for label, value in (
            ("Name", name),
            ("Category", category),
            ("Manufacturer", manufacturer),
            ("Model", model),
            ("Serial number", serial_number),
            ("Storage location", storage_location),
            ("Date acquired", date_acquired),
        ):
            if not value:
                raise ValueError(f"{label} is required.")
        if (
            isinstance(quantity, bool)
            or not isinstance(quantity, int)
            or quantity < 1
        ):
            raise ValueError("Quantity must be a whole number of at least 1.")
        if condition not in CONDITIONS:
            raise ValueError("Condition must be Good, Damaged or Lost.")
        try:
            acquired = datetime.strptime(date_acquired, "%m-%d-%Y").date()
        except ValueError:
            raise ValueError(
                "Date acquired must be in MM-dd-yyyy format."
            ) from None
        if acquired > date.today():
            raise ValueError("Date acquired cannot be in the future.")
        if self._by_serial.contains(serial_number.upper()):
            raise ValueError(
                f"Serial number '{serial_number}' already exists."
            )
        if self._has_name_model(name, model):
            raise ValueError(f"'{name}' model '{model}' already exists.")

        item_id = self.next_item_id()
        filename: Optional[str] = None
        if image_source:
            filename = self._images.save_image(
                item_id, image_source
            )  # may raise
        item = Item(
            item_id,
            name,
            category,
            quantity,
            quantity,
            filename,
            filename,
            manufacturer,
            model,
            serial_number,
            condition,
            storage_location,
            date_acquired,
        )
        try:
            with self._db.tx():
                self._db.insert_item(item)
                self._db.write_audit_log(
                    actor,
                    "ADD",
                    "item",
                    item_id,
                    f"{name} x{quantity} [{category}]",
                )
        except BaseException:
            if filename:
                self._images.delete_image(filename)
            raise
        self._index(item)
        return item

    def replace_image(
        self, item_id: str, image_source: str, actor: str = "system"
    ) -> None:
        """Swap an item's photo and delete the old file.
        Time: O(1) average.
        """
        item = self.require(item_id)
        new_name = self._images.save_image(item_id, image_source)
        old_name = item.image_filename
        item.image_filename = item.thumbnail_filename = new_name
        try:
            with self._db.tx():
                self._db.update_item(item)
                self._db.write_audit_log(
                    actor, "UPDATE", "item", item_id, "image replaced"
                )
        except BaseException:
            item.image_filename = item.thumbnail_filename = old_name
            self._images.delete_image(new_name)
            raise
        if old_name:
            self._images.delete_image(old_name)

    def delete_item(self, item_id: str, actor: str = "system") -> None:
        """Delete item, its image file, and (via SQL cascade) its waitlist.
        Time: O(log n).
        """
        item = self.require(item_id)
        for guard in self._delete_guards:
            guard(item_id)  # raises ValueError to veto
        with self._db.tx():
            self._db.delete_item(item_id)
            self._db.write_audit_log(
                actor, "DELETE", "item", item_id, item.name
            )
        self._unindex(item)
        if item.image_filename:
            self._images.delete_image(item.image_filename)
        for hook in self._after_delete:
            hook(item_id)

    def bulk_import(self, items: List[Item]) -> int:
        """Insert many items in one transaction.
        Test data: Time O(m log n).
        """
        fresh = [i for i in items if self.get(i.item_id) is None]
        with self._db.tx():
            for i in fresh:
                self._db.insert_item(i)
        for i in fresh:
            self._index(i)
        return len(fresh)

    def remove_by_prefix(self, prefix: str, actor: str = "system") -> int:
        """Delete all items whose ID starts with prefix (test-data cleanup).
        Time: O(n + m log n).
        """
        victims = [i for i in self.browse() if i.item_id.startswith(prefix)]
        with self._db.tx():
            self._db.delete_items_with_prefix(prefix)
            self._db.write_audit_log(
                actor,
                "DELETE",
                "item",
                prefix + "*",
                f"{len(victims)} test items removed",
            )
        for i in victims:
            self._unindex(i)
            for hook in self._after_delete:
                hook(i.item_id)
        return len(victims)

    def set_counts(self, item_id: str, quantity: int, available: int) -> None:
        """Write counts to SQLite, then memory.
        Time: O(1) average.
        """
        if quantity < 0 or available < 0 or available > quantity:
            raise ValueError("Invalid item counts.")
        self._db.set_item_counts(item_id, quantity, available)
        self.apply_counts(item_id, quantity, available)

    def apply_counts(
        self, item_id: str, quantity: int, available: int
    ) -> None:
        """Memory-only count update (after the DB already changed).
        Time: O(1) average.
        """
        item = self.require(item_id)
        item.quantity = quantity
        item.available = available

    def adjust_available(self, item_id: str, delta: int) -> None:
        """available += delta (DB + memory).
        Time: O(1) average.
        """
        item = self.require(item_id)
        self.set_counts(item_id, item.quantity, item.available + delta)
