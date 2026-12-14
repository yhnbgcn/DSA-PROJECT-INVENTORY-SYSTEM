"""BorrowService - borrow, waitlist, return, undo and overdue logic.

Write-through: SQLite changes happen inside db.tx(); memory is updated only
after the transaction succeeds.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import List, Optional, Tuple

from src.db.db_manager import Database
from src.dsa.hash_table import HashTable
from src.dsa.linked_list import LinkedList
from src.dsa.sorting import merge_sort
from src.dsa.min_heap import MinHeap
from src.dsa.queue import Queue
from src.dsa.stack import Stack
from src.models.borrow import Borrow
from src.services.item_service import ItemService

log = logging.getLogger(__name__)

ROLES = ("Student", "Faculty")
CONDITIONS = ("Good", "Damaged", "Lost")
PROMOTED_LOAN_DAYS = 7  # due date given to someone promoted from the waitlist


@dataclass
class BorrowResult:
    """Outcome of borrow(): borrowed loan or waitlist position."""

    status: str
    loan: Optional[Borrow] = None
    position: int = 0


@dataclass
class ReturnResult:
    """Closed loan and the waitlist borrower promoted, if any."""

    loan: Borrow
    promoted: Optional[Borrow] = None


@dataclass
class _UndoRecord:
    loan: Borrow
    condition: str
    promoted: Optional[Borrow]
    waitlist_before: List[str]


def _today() -> str:
    return date.today().isoformat()


def _now() -> str:
    """Date and time to the minute, e.g. 2026-11-25 14:35."""
    return datetime.now().strftime("%m-%d-%Y %H:%M")


class BorrowService:
    """Loans, waitlists, returns, undo, overdue."""

    def __init__(self, db: Database, items: ItemService) -> None:
        """Load active loans and waitlists from SQLite.
        Time: O(L + W).
        """
        self._db = db
        self._items = items
        self.reload()
        items.add_delete_guard(self._guard_delete)
        items.add_after_delete(self._forget_item)

    def reload(self) -> None:
        """Rebuild all in-memory structures from SQLite (also after a restore).
        Time: O(L + W).
        """
        self._active = LinkedList()
        self._loans = HashTable()  # loan_id -> Borrow
        self._waitlists = HashTable()  # item_id -> Queue of borrower strings
        self._undo: Stack[_UndoRecord] = Stack()
        for loan in self._db.active_loans():
            self._store(loan)
        for item_id, borrower in self._db.all_waitlist_entries():
            self._queue_for(item_id).enqueue(borrower)

    # internal helpers
    def _store(self, loan: Borrow) -> None:
        self._active.insert(loan)
        self._loans.insert(loan.loan_id, loan)

    def _remove(self, loan: Borrow) -> None:
        self._active.remove_where(lambda b: b is loan)
        self._loans.delete(loan.loan_id)

    def _queue_for(self, item_id: str) -> Queue:
        q = self._waitlists.get(item_id)
        if q is None:
            q = Queue()
            self._waitlists.insert(item_id, q)
        return q

    def _guard_delete(self, item_id: str) -> None:
        if self._active.find(lambda b: b.item_id == item_id) is not None:
            raise ValueError(
                "Cannot delete an item that is currently on loan."
            )

    def _forget_item(self, item_id: str) -> None:
        self._waitlists.delete(item_id)
        for loan in [b for b in self._active if b.item_id == item_id]:
            self._remove(loan)

    # borrow / waitlist
    def borrow(
        self,
        item_id: str,
        id_number: str,
        name: str,
        role: str,
        purpose: str,
        due_on: str,
        actor: str = "system",
    ) -> BorrowResult:
        """Borrow an item, or join its waitlist if none are available.
        Time: O(1) average (+ O(W) to copy the waitlist when queueing).
        """
        id_number, name, purpose = (
            id_number.strip(),
            name.strip(),
            purpose.strip(),
        )
        if not id_number:
            raise ValueError("ID number is required.")
        if not name:
            raise ValueError("Name is required.")
        if role not in ROLES:
            raise ValueError("Role must be Student or Faculty.")
        if not purpose:
            raise ValueError("Purpose is required.")
        try:
            due = date.fromisoformat(due_on)
        except ValueError:
            raise ValueError(
                "Due date must be in MM-dd-yyyy format."
            ) from None
        if due < date.today():
            raise ValueError("Due date cannot be in the past.")

        item = self._items.require(item_id)
        borrower = f"{name} ({id_number})"
        queue = self._queue_for(item_id)
        if borrower in queue.to_list():
            raise ValueError("You are already on the waitlist for this item.")

        detail = f"{borrower} | {role} | {purpose}"
        if item.available > 0:
            loan = Borrow(
                0,
                item_id,
                borrower,
                _now(),
                due_on,
                role=role,
                purpose=purpose,
            )
            with self._db.tx():
                loan.loan_id = self._db.insert_loan(loan)
                self._db.write_audit_log(
                    actor,
                    "BORROW",
                    "item",
                    item_id,
                    f"{detail} | due {due_on}",
                )
                self._items.adjust_available(item_id, -1)
            self._store(loan)
            return BorrowResult("borrowed", loan)

        before = queue.to_list()
        try:
            with self._db.tx():
                self._db.replace_waitlist(item_id, before + [borrower])
                self._db.write_audit_log(
                    actor, "WAITLIST", "item", item_id, detail
                )
        except BaseException:
            raise  # nothing in memory has changed yet
        queue.enqueue(borrower)
        return BorrowResult("waitlisted", None, len(queue))

    # return/undo
    def return_item(
        self, loan_id: int, condition: str, actor: str = "system"
    ) -> ReturnResult:
        """Close a loan, restore availability, promote the next waiter.

        Good/Damaged -> available + 1. Lost -> total quantity - 1.
        Time: O(n) to unlink from the list + O(W) waitlist rewrite.
        """
        if condition not in CONDITIONS:
            raise ValueError("Condition must be Good, Damaged or Lost.")
        loan = self._loans.get(loan_id)
        if loan is None:
            raise ValueError("That loan is not active.")
        item = self._items.require(loan.item_id)

        new_q, new_a = item.quantity, item.available
        if condition == "Lost":
            new_q -= 1
        else:
            new_a += 1

        today = _now()
        queue = self._queue_for(loan.item_id)
        before = queue.to_list()
        promoted: Optional[Borrow] = None
        with self._db.tx():
            self._db.mark_returned(loan.loan_id, today, condition)
            if before and new_a > 0:
                due = (
                    date.today() + timedelta(days=PROMOTED_LOAN_DAYS)
                ).isoformat()
                promoted = Borrow(
                    0,
                    loan.item_id,
                    before[0],
                    today,
                    due,
                    purpose="Waitlist promotion",
                )
                promoted.loan_id = self._db.insert_loan(promoted)
                self._db.replace_waitlist(loan.item_id, before[1:])
                new_a -= 1
            self._db.set_item_counts(loan.item_id, new_q, new_a)
            self._db.write_audit_log(
                actor,
                "RETURN",
                "loan",
                str(loan.loan_id),
                f"{loan.borrower} returned {loan.item_id} ({condition})",
            )
            if promoted:
                self._db.write_audit_log(
                    actor,
                    "BORROW",
                    "item",
                    loan.item_id,
                    f"{promoted.borrower} promoted from waitlist "
                    f"| due {promoted.due_on}",
                )

        loan.returned_on, loan.condition = today, condition
        self._remove(loan)
        self._items.apply_counts(loan.item_id, new_q, new_a)
        if promoted:
            queue.dequeue()
            self._store(promoted)
        self._undo.push(_UndoRecord(loan, condition, promoted, before))
        return ReturnResult(loan, promoted)

    def can_undo(self) -> bool:
        """True if a return can be undone.
        Time: O(1).
        """
        return not self._undo.is_empty()

    def undo_last_return(self, actor: str = "system") -> Borrow:
        """Reverse the most recent return and any promotion.

        Counts are restored by delta, preserving later borrows.
        Time: O(n) + O(W).
        """
        if self._undo.is_empty():
            raise ValueError("Nothing to undo.")
        rec = self._undo.peek()
        loan, promoted = rec.loan, rec.promoted
        item = self._items.get(loan.item_id)
        if item is None:
            self._undo.pop()
            raise ValueError("The item no longer exists; cannot undo.")

        new_q, new_a = item.quantity, item.available
        if rec.condition == "Lost":
            new_q += 1
        else:
            new_a -= 1
        if promoted:
            if self._loans.get(promoted.loan_id) is None:
                raise ValueError(
                    "The promoted loan was already returned; cannot undo."
                )
            new_a += 1
        if new_a < 0:
            raise ValueError("The item has been borrowed since; cannot undo.")

        restored = ([promoted.borrower] if promoted else []) + self._queue_for(
            loan.item_id
        ).to_list()
        with self._db.tx():
            if promoted:
                self._db.delete_loan(promoted.loan_id)
                self._db.replace_waitlist(loan.item_id, restored)
            self._db.unmark_returned(loan.loan_id)
            self._db.set_item_counts(loan.item_id, new_q, new_a)
            self._db.write_audit_log(
                actor,
                "UNDO_RETURN",
                "loan",
                str(loan.loan_id),
                f"{loan.item_id} return undone",
            )
        self._undo.pop()

        if promoted:
            self._remove(promoted)
            queue = Queue()
            for name in restored:
                queue.enqueue(name)
            self._waitlists.insert(loan.item_id, queue)
        loan.returned_on, loan.condition = None, None
        self._store(loan)
        self._items.apply_counts(loan.item_id, new_q, new_a)
        return loan

    # queries
    def peek_undo(self) -> Optional[Borrow]:
        """The loan the next undo would reopen, or None.
        Time: O(1).
        """
        return None if self._undo.is_empty() else self._undo.peek().loan

    def waitlist_count(self, item_id: str) -> int:
        """Number of people waiting for item_id.
        Time: O(1) average.
        """
        q = self._waitlists.get(item_id)
        return len(q) if q is not None else 0

    def borrow_listing(self) -> List[Tuple[Borrow, int]]:
        """List loans as (loan, days_overdue).
        Most overdue loans come first, followed by current loans.
        Time: O(L + k log k).
        """
        out: List[Tuple[Borrow, int]] = []
        seen = HashTable()
        for days, loan in self.overdue():
            out.append((loan, days))
            seen.insert(loan.loan_id, True)
        for loan in self._active:
            if not seen.contains(loan.loan_id):
                out.append((loan, 0))
        return out

    def returned_history(self) -> List[Tuple]:
        """History rows that were returned, newest return first.
        Time: O(L log L).
        """
        rows = [r for r in self._db.loan_history() if r[6] is not None]
        return merge_sort(rows, key=lambda r: r[6], reverse=True)

    def recent_activity(self, limit: int = 8) -> List[Tuple]:
        """Newest loans first (for the dashboard).
        Time: O(L log L).
        """
        rows = merge_sort(
            self._db.loan_history(), key=lambda r: r[0], reverse=True
        )
        return rows[:limit]

    def reject_waitlist(
        self, item_id: str, borrower: str, actor: str = "system"
    ) -> None:
        """Remove a pending request from the queue and keep it as 'rejected'.
        Time: O(W).
        """
        queue = self._queue_for(item_id)
        names = queue.to_list()
        if borrower not in names:
            raise ValueError("That request is no longer on the waitlist.")
        remaining = [n for n in names if n != borrower]
        queued_at = next(
            (
                q
                for i, b, q in self._db.waitlist_details()
                if i == item_id and b == borrower
            ),
            _today(),
        )
        with self._db.tx():
            self._db.replace_waitlist(item_id, remaining)
            self._db.insert_rejected(
                item_id, borrower, queued_at, _now(), actor
            )
            self._db.write_audit_log(
                actor, "WAITLIST", "item", item_id, f"{borrower} rejected"
            )
        fresh = Queue()
        for name in remaining:
            fresh.enqueue(name)
        self._waitlists.insert(item_id, fresh)

    def waitlist_overview(
        self,
    ) -> Tuple[List[Tuple], List[Tuple], List[Tuple]]:
        """(pending, approved, rejected) for the Waitlist page.

        pending : (item_id, borrower, queued_at, position)
        approved: (item_id, borrower, borrowed_on) - promoted from a waitlist
        rejected: (item_id, borrower, queued_at, rejected_at)
        Time: O(W + L).
        """
        counts = HashTable()
        pending: List[Tuple] = []
        for item_id, borrower, queued_at in self._db.waitlist_details():
            n = (counts.get(item_id) or 0) + 1
            counts.insert(item_id, n)
            pending.append((item_id, borrower, queued_at, n))
        approved = [
            (r[1], r[3], r[4])
            for r in self._db.loan_history()
            if r[9] == "Waitlist promotion"
        ]
        return pending, approved, self._db.rejected_requests()

    def active_loans(self) -> List[Borrow]:
        """All active loans, oldest first.
        Time: O(n).
        """
        return self._active.traverse()

    def loans_for(self, borrower_text: str) -> List[Borrow]:
        """Active loans whose borrower string contains the text (e.g. an ID).
        Time: O(n)."""
        t = borrower_text.strip().lower()
        return [b for b in self._active if t in b.borrower.lower()]

    def waitlist(self, item_id: str) -> List[str]:
        """Borrowers waiting for item_id, next first.
        Time: O(W).
        """
        q = self._waitlists.get(item_id)
        return q.to_list() if q is not None else []

    def history(self) -> List[Tuple]:
        """Every loan with item name (for reports).
        Time: O(L log L).
        """
        return self._db.loan_history()

    def overdue(self, today: Optional[str] = None) -> List[Tuple[int, Borrow]]:
        """Overdue loans, most overdue first, as (days_overdue, Borrow).

        A min-heap keyed by due date uses heapify O(n), then extracts
        k values in O(k log k).
        """
        today = today or _today()
        heap: MinHeap = MinHeap()
        heap.heapify([(b.due_on, b) for b in self._active if b.due_on < today])
        now = date.fromisoformat(today)
        out: List[Tuple[int, Borrow]] = []
        while not heap.is_empty():
            due_on, loan = heap.extract_min()
            out.append(((now - date.fromisoformat(due_on)).days, loan))
        return out
