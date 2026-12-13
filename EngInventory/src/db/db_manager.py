from __future__ import annotations

import logging
import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timezone
from typing import Iterator, List, Optional, Tuple

from src.models.item import Item
from src.models.borrow import Borrow
from src.models.user import User
from src.paths import (
    backups_dir,
    db_path,
    images_dir,
    logs_dir,
    resource_path,
    thumbnails_dir,
)

# (id, name, category, qty, manufacturer, model,
#  serial, condition, location, acquired)
DEMO_ITEMS = [
    (
        "E001",
        "Soldering Iron",
        "Electronics",
        3,
        "Hakko",
        "FX-888D",
        "HK-1001",
        "Good",
        "Lab A - Shelf 1",
        "2024-08-12",
    ),
    (
        "E002",
        "Digital Multimeter",
        "Electronics",
        2,
        "Fluke",
        "117",
        "FL-2002",
        "Good",
        "Lab A - Shelf 2",
        "2024-08-12",
    ),
    (
        "E003",
        "Oscilloscope",
        "Electronics",
        2,
        "Rigol",
        "DS1054Z",
        "RG-3003",
        "Good",
        "Lab B - Cabinet 1",
        "2023-11-03",
    ),
    (
        "M001",
        "Vernier Caliper",
        "Mechanical",
        5,
        "Mitutoyo",
        "500-196-30",
        "MT-4001",
        "Good",
        "Workshop - Drawer 3",
        "2022-06-20",
    ),
    (
        "M002",
        "Torque Wrench",
        "Mechanical",
        2,
        "Tekton",
        "24335",
        "TK-5002",
        "Damaged",
        "Workshop - Rack 1",
        "2021-02-09",
    ),
    (
        "C001",
        "Concrete Test Hammer",
        "Civil",
        1,
        "Proceq",
        "Original Schmidt",
        "PQ-6001",
        "Good",
        "Civil Lab - Locker 2",
        "2023-01-15",
    ),
]


def _item(row: sqlite3.Row) -> Item:
    """Convert a SQLite items row into an Item model.
    Time Complexity: O(1).
    """
    cols = row.keys()

    def get(name: str, default: str = "") -> str:
        return row[name] if name in cols and row[name] is not None else default

    return Item(
        row["item_id"],
        row["name"],
        row["category"],
        row["quantity"],
        row["available"],
        row["image_filename"],
        thumbnail_filename=(
            row["thumbnail_filename"] if "thumbnail_filename" in cols else None
        ),
        manufacturer=get("manufacturer"),
        model=get("model"),
        serial_number=get("serial_number"),
        condition=get("condition", "Good"),
        storage_location=get("storage_location"),
        date_acquired=get("date_acquired"),
    )


def _loan(row: sqlite3.Row) -> Borrow:
    """Convert a SQLite loans row into a Borrow model.
    Time Complexity: O(1).
    """
    cols = row.keys()
    return Borrow(
        row["loan_id"],
        row["item_id"],
        row["borrower"],
        row["borrowed_on"],
        row["due_on"],
        row["returned_on"],
        row["condition"],
        role=row["role"] if "role" in cols else "",
        purpose=row["purpose"] if "purpose" in cols else "",
    )


def _user(row: sqlite3.Row) -> User:
    """Convert a SQLite users row into a User model.
    Time Complexity: O(1).
    """
    cols = row.keys()
    return User(
        row["user_id"],
        row["username"],
        row["role"],
        row["password_hash"],
        row["salt"],
        full_name=row["full_name"] if "full_name" in cols else "",
        id_number=row["id_number"] if "id_number" in cols else "",
        email=row["email"] if "email" in cols else "",
        birthdate=row["birthdate"] if "birthdate" in cols else "",
        city=row["city"] if "city" in cols else "",
        contact=row["contact"] if "contact" in cols else "",
        photo_filename=(
            row["photo_filename"] if "photo_filename" in cols else ""
        ),
    )


class Database:
    """SQLite transactions and audit logging."""

    def __init__(self, path: Optional[str] = None) -> None:
        """Initialize folders, logging, and SQLite connection.
        Time Complexity: O(S).
        """
        self.path: str = path or str(db_path())
        self._conn: Optional[sqlite3.Connection] = None
        self._depth: int = 0
        self.logger: logging.Logger = logging.getLogger("EngInventory.DB")
        self.ensure_folders()
        self._configure_logging()
        self.connect()

    def _conn_or_raise(self) -> sqlite3.Connection:
        """Return active SQLite connection or raise if closed.
        Time Complexity: O(1).
        """
        if self._conn is None:
            raise RuntimeError("Database connection is closed.")
        return self._conn

    def _configure_logging(self) -> None:
        """Attach a file handler writing to logs_dir() / 'app.log'.
        Time Complexity: O(1).
        """
        log_file = os.path.abspath(os.path.join(logs_dir(), "app.log"))
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False
        for handler in self.logger.handlers:
            if (
                isinstance(handler, logging.FileHandler)
                and handler.baseFilename == log_file
            ):
                return
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(
            logging.Formatter(
                "%(asctime)s | " "%(levelname)s | " "%(name)s | " "%(message)s"
            )
        )
        self.logger.addHandler(file_handler)

    # connect management
    def connect(self) -> None:
        """Open SQLite connection with foreign keys, WAL mode, and schema init.
        Time Complexity: O(S).
        """
        conn = sqlite3.connect(self.path, timeout=10.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = FULL")
        self._conn = conn
        self.init_schema()

    def close(self) -> None:
        """Close the SQLite connection cleanly. Time Complexity: O(1)."""
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def reopen(self) -> None:
        """Close and connect again (used after a restore replaced the file).
        Time Complexity: O(S).
        """
        self.close()
        self.ensure_folders()
        self._configure_logging()
        self.connect()

    def init_schema(self) -> None:
        """Run schema.sql against the database. Time Complexity: O(S)."""
        conn = self._conn_or_raise()
        with open(
            resource_path("src/db/schema.sql"), encoding="utf-8"
        ) as handle:
            conn.executescript(handle.read())
        self._migrate()

    def _migrate(self) -> None:
        """Add any column an older database file is missing. Time: O(S)."""
        conn = self._conn_or_raise()
        text = "TEXT NOT NULL DEFAULT ''"
        wanted = {
            "users": [
                ("full_name", text),
                ("id_number", text),
                ("created_at", text),
                ("email", text),
                ("birthdate", text),
                ("city", text),
                ("contact", text),
                ("photo_filename", text),
            ],
            "items": [
                ("thumbnail_filename", "TEXT"),
                ("manufacturer", text),
                ("model", text),
                ("serial_number", text),
                ("condition", "TEXT NOT NULL DEFAULT 'Good'"),
                ("storage_location", text),
                ("date_acquired", text),
            ],
            "loans": [("role", text), ("purpose", text)],
        }
        for table, columns in wanted.items():
            have = [
                r["name"] for r in conn.execute(f"PRAGMA table_info({table})")
            ]
            for column, ddl in columns:
                if column not in have:
                    conn.execute(
                        f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"
                    )

    @staticmethod
    def ensure_folders() -> None:
        """Create the data folders (images, thumbnails, logs, backups).
        Time Complexity: O(1).
        """
        for folder in (images_dir, thumbnails_dir, logs_dir, backups_dir):
            target = folder()

    @contextmanager
    def tx(self) -> Iterator[None]:
        """Group writes: commit if the block succeeds, roll back if it raises.
        Time Complexity: O(W).
        """
        conn = self._conn_or_raise()
        if self._depth > 0:
            yield
            return
        conn.execute("BEGIN IMMEDIATE")
        self._depth = 1
        try:
            yield
            conn.execute("COMMIT")
        except BaseException:
            try:
                conn.execute("ROLLBACK")
            except sqlite3.Error:
                self.logger.exception("Failed to roll back transaction.")
            self.logger.exception("Transaction failed and rolled back.")
            raise
        finally:
            self._depth = 0

    def backup_to(self, dest_path: str) -> None:
        """Write a consistent copy of the database to dest_path.
        Time Complexity: O(N).
        """
        conn = self._conn_or_raise()
        target = sqlite3.connect(dest_path)
        try:
            conn.backup(target)
        finally:
            target.close()

    # first-run
    def get_meta(self, key: str) -> Optional[str]:
        """Read a metadata value by key. Time Complexity: O(1) average."""
        conn = self._conn_or_raise()
        row = conn.execute(
            "SELECT value FROM meta WHERE key = ?", (key,)
        ).fetchone()
        return row["value"] if row else None

    def set_meta(self, key: str, value: str) -> None:
        """Insert or update a metadata key-value pair.
        Time Complexity: O(1) average.
        """
        conn = self._conn_or_raise()
        conn.execute(
            "INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
            (key, value),
        )

    def seed_sample_items(self) -> None:
        """First run only: add the sample items
        (never again, even if all are deleted).
        Time Complexity: O(M).
        """
        if self.get_meta("seeded"):
            return
        if not self.all_items():
            with self.tx():
                for (
                    item_id,
                    name,
                    category,
                    qty,
                    maker,
                    model,
                    serial,
                    cond,
                    where,
                    acquired,
                ) in DEMO_ITEMS:
                    self.insert_item(
                        Item(
                            item_id,
                            name,
                            category,
                            qty,
                            qty,
                            None,
                            manufacturer=maker,
                            model=model,
                            serial_number=serial,
                            condition=cond,
                            storage_location=where,
                            date_acquired=acquired,
                        )
                    )
        self.set_meta("seeded", "1")

    # items
    def all_items(self) -> List[Item]:
        """Return all items ordered by item_id. Time Complexity: O(N log N)."""
        conn = self._conn_or_raise()
        return [
            _item(r)
            for r in conn.execute("SELECT * FROM items ORDER BY item_id")
        ]

    def insert_item(self, item: Item) -> None:
        """Insert a new item into items. Time Complexity: O(1) average."""
        conn = self._conn_or_raise()
        conn.execute(
            "INSERT INTO items (item_id, name, category, quantity, available, "
            "image_filename, thumbnail_filename, manufacturer, model, "
            "serial_number, condition, storage_location, date_acquired) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                item.item_id,
                item.name,
                item.category,
                item.quantity,
                item.available,
                item.image_filename,
                item.thumbnail_filename,
                item.manufacturer,
                item.model,
                item.serial_number,
                item.condition,
                item.storage_location,
                item.date_acquired,
            ),
        )

    def update_item(self, item: Item) -> None:
        """Update an existing item by item_id.
        Time Complexity: O(1) average.
        """
        conn = self._conn_or_raise()
        conn.execute(
            "UPDATE items SET name = ?, category = ?, quantity = ?, "
            "available = ?, image_filename = ?, thumbnail_filename = ?, "
            "manufacturer = ?, model = ?, serial_number = ?, condition = ?, "
            "storage_location = ?, date_acquired = ? WHERE item_id = ?",
            (
                item.name,
                item.category,
                item.quantity,
                item.available,
                item.image_filename,
                item.thumbnail_filename,
                item.manufacturer,
                item.model,
                item.serial_number,
                item.condition,
                item.storage_location,
                item.date_acquired,
                item.item_id,
            ),
        )

    def set_item_counts(
        self, item_id: str, quantity: int, available: int
    ) -> None:
        """Update total quantity and available count for an item.
        Time Complexity: O(1) average.
        """
        conn = self._conn_or_raise()
        conn.execute(
            "UPDATE items SET quantity = ?, available = ? WHERE item_id = ?",
            (quantity, available, item_id),
        )

    def delete_item(self, item_id: str) -> None:
        """Delete an item by item_id. Time Complexity: O(1) average."""
        conn = self._conn_or_raise()
        conn.execute("DELETE FROM items WHERE item_id = ?", (item_id,))

    def delete_items_with_prefix(self, prefix: str) -> None:
        """Delete every item whose ID starts with prefix (test-data cleanup).
        Time Complexity: O(N).
        """
        conn = self._conn_or_raise()
        conn.execute("DELETE FROM items WHERE item_id LIKE ?", (prefix + "%",))

    # users
    def count_users(self) -> int:
        """Return total number of users. Time Complexity: O(N)."""
        conn = self._conn_or_raise()
        row = conn.execute("SELECT COUNT(*) AS n FROM users").fetchone()
        return int(row["n"]) if row else 0

    def get_user(self, username: str) -> Optional[User]:
        """Fetch a user by username. Time Complexity: O(1) average."""
        conn = self._conn_or_raise()
        row = conn.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        return _user(row) if row else None

    def insert_user(
        self,
        username: str,
        role: str,
        password_hash: str,
        salt: str,
        full_name: str = "",
        id_number: str = "",
    ) -> int:
        """Insert a new user and return user_id.
        Time Complexity: O(1) average.
        """
        conn = self._conn_or_raise()
        cur = conn.execute(
            "INSERT INTO users (username, role, password_hash, salt, "
            "full_name, id_number, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                username,
                role,
                password_hash,
                salt,
                full_name,
                id_number,
                date.today().isoformat(),
            ),
        )
        if cur.lastrowid is None:
            raise RuntimeError("Failed to obtain inserted user ID.")
        return int(cur.lastrowid)

    def update_profile(
        self,
        username: str,
        full_name: str,
        email: str,
        birthdate: str,
        city: str,
        contact: str,
    ) -> None:
        """Save editable profile fields. Time Complexity: O(1) average."""
        conn = self._conn_or_raise()
        conn.execute(
            "UPDATE users SET full_name = ?, email = ?, birthdate = ?, "
            "city = ?, contact = ? WHERE username = ?",
            (full_name, email, birthdate, city, contact, username),
        )

    def set_user_photo(self, username: str, filename: str) -> None:
        """Store the profile photo filename ('' = none).
        Time Complexity: O(1) average.
        """
        conn = self._conn_or_raise()
        conn.execute(
            "UPDATE users SET photo_filename = ? WHERE username = ?",
            (filename, username),
        )

    def update_password(
        self, username: str, password_hash: str, salt: str
    ) -> None:
        """Update password hash and salt for a user.
        Time Complexity: O(1) average.
        """
        conn = self._conn_or_raise()
        conn.execute(
            "UPDATE users SET password_hash = ?, salt = ? WHERE username = ?",
            (password_hash, salt, username),
        )

    # loans
    def active_loans(self) -> List[Borrow]:
        """Return active loans (returned_on IS NULL) ordered by loan_id.
        Time Complexity: O(L log L).
        """
        conn = self._conn_or_raise()
        rows = conn.execute(
            "SELECT * FROM loans WHERE returned_on " "IS NULL ORDER BY loan_id"
        )
        return [_loan(r) for r in rows]

    def insert_loan(self, borrow: Borrow) -> int:
        """Insert a new borrow record and return loan_id.
        Time Complexity: O(1) average.
        """
        conn = self._conn_or_raise()
        cur = conn.execute(
            "INSERT INTO loans (item_id, borrower, borrowed_on, due_on, "
            "role, purpose) VALUES (?, ?, ?, ?, ?, ?)",
            (
                borrow.item_id,
                borrow.borrower,
                borrow.borrowed_on,
                borrow.due_on,
                borrow.role,
                borrow.purpose,
            ),
        )
        if cur.lastrowid is None:
            raise RuntimeError("Failed to obtain inserted borrow ID.")
        return int(cur.lastrowid)

    def mark_returned(
        self, loan_id: int, returned_on: str, condition: str
    ) -> None:
        """Mark a borrow as returned with return date and condition.
        Time Complexity: O(1) average.
        """
        conn = self._conn_or_raise()
        conn.execute(
            "UPDATE loans SET returned_on = ?, "
            "condition = ? WHERE loan_id = ?",
            (returned_on, condition, loan_id),
        )

    def unmark_returned(self, loan_id: int) -> None:
        """Undo a return so the borrow becomes active again.
        Time Complexity: O(1) average.
        """
        conn = self._conn_or_raise()
        conn.execute(
            "UPDATE loans SET returned_on = NULL, "
            "condition = NULL WHERE loan_id = ?",
            (loan_id,),
        )

    def delete_loan(self, loan_id: int) -> None:
        """Delete a borrow record by loan_id.
        Time Complexity: O(1) average.
        """
        conn = self._conn_or_raise()
        conn.execute("DELETE FROM loans WHERE loan_id = ?", (loan_id,))

    def loan_history(self) -> List[Tuple]:
        """Every borrow (active and returned) with the item name.
        Time Complexity: O(L log L).
        """
        conn = self._conn_or_raise()
        rows = conn.execute(
            "SELECT l.loan_id, l.item_id, i.name, l.borrower, "
            "l.borrowed_on, l.due_on, "
            "l.returned_on, l.condition, l.role, l.purpose FROM loans l "
            "JOIN items i ON i.item_id = l.item_id "
            "ORDER BY l.loan_id"
        )
        return [tuple(r) for r in rows]

    # waitlist
    def all_waitlist_entries(self) -> List[Tuple[str, str]]:
        """Return (item_id, borrower) in queue order.
        Time Complexity: O(W log W).
        """
        conn = self._conn_or_raise()
        rows = conn.execute(
            "SELECT item_id, borrower FROM waitlist ORDER BY entry_id"
        )
        return [(r["item_id"], r["borrower"]) for r in rows]

    def replace_waitlist(self, item_id: str, names: List[str]) -> None:
        """Rewrite one item's waitlist so its order matches `names`.
        Time Complexity: O(K).
        """
        with self.tx():
            conn = self._conn_or_raise()
            earlier = {
                r["borrower"]: r["queued_at"]
                for r in conn.execute(
                    "SELECT borrower, queued_at "
                    "FROM waitlist WHERE item_id = ?",
                    (item_id,),
                )
            }  # keep each person's original date
            conn.execute("DELETE FROM waitlist WHERE item_id = ?", (item_id,))
            now = date.today().isoformat()
            for name in names:
                conn.execute(
                    "INSERT INTO waitlist (item_id, borrower, queued_at) "
                    "VALUES (?, ?, ?)",
                    (item_id, name, earlier.get(name, now)),
                )

    def waitlist_details(self) -> List[Tuple[str, str, str]]:
        """(item_id, borrower, queued_at) in queue order.
        Time Complexity: O(W log W).
        """
        conn = self._conn_or_raise()
        rows = conn.execute(
            "SELECT item_id, borrower, queued_at "
            "FROM waitlist ORDER BY entry_id"
        )
        return [(r["item_id"], r["borrower"], r["queued_at"]) for r in rows]

    def insert_rejected(
        self,
        item_id: str,
        borrower: str,
        queued_at: str,
        rejected_at: str,
        rejected_by: str,
    ) -> None:
        """Remember a waitlist request an admin rejected.
        Time Complexity: O(1) average.
        """
        conn = self._conn_or_raise()
        conn.execute(
            "INSERT INTO rejected_requests (item_id, borrower, queued_at, "
            "rejected_at, rejected_by) VALUES (?, ?, ?, ?, ?)",
            (item_id, borrower, queued_at, rejected_at, rejected_by),
        )

    def rejected_requests(self) -> List[Tuple[str, str, str, str]]:
        """(item_id, borrower, queued_at, rejected_at), oldest first.
        Time Complexity: O(R log R).
        """
        conn = self._conn_or_raise()
        rows = conn.execute(
            "SELECT item_id, borrower, queued_at, rejected_at "
            "FROM rejected_requests ORDER BY request_id"
        )
        return [
            (r["item_id"], r["borrower"], r["queued_at"], r["rejected_at"])
            for r in rows
        ]

    # audit logs
    def write_audit_log(
        self,
        actor_username: str,
        action: str,
        target_type: str,
        target_id: str,
        details: str,
    ) -> None:
        """Record an audit event in app.log (and audit_logs if present).
        Time Complexity: O(1).
        """
        ts = datetime.now(timezone.utc).isoformat()
        conn = self._conn_or_raise()
        has_table = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND "
            "name = 'audit_logs'"
        ).fetchone()
        if has_table is not None:
            conn.execute(
                "INSERT INTO audit_logs (timestamp, actor_username, action, "
                "target_type, target_id, details) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (ts, actor_username, action, target_type, target_id, details),
            )
        self.logger.info(
            "AUDIT | user=%s | action=%s | %s:%s | %s",
            actor_username,
            action,
            target_type,
            target_id,
            details,
        )
