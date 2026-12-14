"""Waitlist: pending, approved and rejected requests."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QHBoxLayout,
    QMessageBox,
    QPushButton,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.ui.context import AppContext
from src.ui.dialogs import confirm
from src.ui.widgets import (
    StatCard,
    fmt_date,
    make_plain_table,
    thumb_icon,
    wrap,
)

PRIORITY = {
    1: ("High", "#E53935"),
    2: ("Medium", "#1E6FD9"),
    3: ("Medium", "#1E6FD9"),
}
LOW = ("Low", "#2E7D32")
PENDING, APPROVED, REJECTED = "Pending", "Approved", "Rejected"
STATUS_COLOR = {PENDING: "#B8860B", APPROVED: "#2E7D32", REJECTED: "#C62828"}


class WaitlistPage(QWidget):
    """Priority = place in the queue (1st High, 2nd-3rd Medium, later Low)."""

    def __init__(self, ctx: AppContext) -> None:
        super().__init__()
        self.ctx = ctx
        self._query = ""
        self.pending = StatCard("Pending Request")
        self.approved = StatCard("Approved Requests")
        self.rejected = StatCard("Rejected Requests")
        for card in (self.pending, self.approved, self.rejected):
            card.setMinimumWidth(210)
        self.table = make_plain_table(
            [
                "Image",
                "Item name",
                "Qty",
                "Requested By",
                "Date Requested",
                "Priority",
                "Status",
            ]
        )
        cards = QHBoxLayout()
        cards.setSpacing(24)
        for card in (self.pending, self.approved, self.rejected):
            cards.addWidget(card)
        cards.addStretch(1)
        if ctx.is_admin:
            reject = QPushButton("Reject selected")
            reject.setObjectName("Danger")
            reject.setToolTip(
                "Remove the selected pending request from the queue"
            )
            reject.clicked.connect(self._reject)
            cards.addWidget(reject, 0, Qt.AlignmentFlag.AlignBottom)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.addLayout(cards)
        lay.addWidget(wrap(self.table, "WrapBrowse"), 1)
        self.refresh()

    def set_query(self, text: str) -> None:
        """Top-bar search filters by item or person.
        Time: O(W).
        """
        self._query = text.strip().lower()
        self.refresh()

    def _cell(
        self,
        row: int,
        col: int,
        text: str,
        color: str = "",
        bold: bool = False,
    ) -> None:
        cell = QTableWidgetItem(text)
        cell.setTextAlignment(
            Qt.AlignmentFlag.AlignCenter
            if col
            else Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
        )
        if color:
            cell.setForeground(QColor(color))
        if bold:
            font = cell.font()
            font.setBold(True)
            cell.setFont(font)
        self.table.setItem(row, col, cell)

    def _reject(self) -> None:
        row = self.table.currentRow()
        cell = self.table.item(row, 0) if row >= 0 else None
        data = (
            cell.data(Qt.ItemDataRole.UserRole) if cell is not None else None
        )
        if not data or data[2] != PENDING:
            QMessageBox.information(
                self, "Reject", "Select a pending request first."
            )
            return
        item_id, who, _status = data
        if not confirm(
            self,
            "Reject request",
            f"Reject {who}'s request for '{self.ctx.item_name(item_id)}'?",
        ):
            return
        try:
            self.ctx.borrows.reject_waitlist(item_id, who, self.ctx.actor)
        except ValueError as err:
            QMessageBox.warning(self, "Reject", str(err))
        self.ctx.refresh_all()

    def refresh(self) -> None:
        """Rebuild the table.
        Time: O(W + L + R).
        """
        pending, approved, rejected = self.ctx.borrows.waitlist_overview()
        rows = []  # (item_id, who, date, priority, prio_color, status)
        for item_id, who, queued, pos in pending:
            if self.ctx.owns_borrower(who):
                rows.append(
                    (item_id, who, queued, *PRIORITY.get(pos, LOW), PENDING)
                )
        for item_id, who, when in reversed(approved):
            if self.ctx.owns_borrower(who):
                rows.append((item_id, who, when, "-", "", APPROVED))
        for item_id, who, queued, _when in reversed(rejected):
            if self.ctx.owns_borrower(who):
                rows.append((item_id, who, queued, "-", "", REJECTED))
        shown = [
            r
            for r in rows
            if not self._query
            or self._query in self.ctx.item_name(r[0]).lower()
            or self._query in r[1].lower()
        ]
        for card, status in (
            (self.pending, PENDING),
            (self.approved, APPROVED),
            (self.rejected, REJECTED),
        ):
            card.set_values(str(sum(1 for r in shown if r[5] == status)))
        self.table.clearContents()
        self.table.setRowCount(max(len(shown), 6))
        for i, (item_id, who, when, prio, pcolor, status) in enumerate(shown):
            item = self.ctx.items.get(item_id)
            icon_cell = QTableWidgetItem()
            icon_cell.setIcon(thumb_icon(self.ctx.items.images, item))
            icon_cell.setData(Qt.ItemDataRole.UserRole, (item_id, who, status))
            self.table.setItem(i, 0, icon_cell)
            self._cell(i, 1, item.name if item else item_id)
            self._cell(i, 2, "1")
            self._cell(i, 3, who)
            self._cell(i, 4, fmt_date(when))
            self._cell(i, 5, prio, pcolor, True)
            self._cell(i, 6, status, STATUS_COLOR[status], True)
