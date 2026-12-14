"""Borrow: who has what & overdue flagged"""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.services.auth_service import SELF_REGISTER_ROLES
from src.ui.context import AppContext
from src.ui.widgets import StatCard, fmt_date, fmt_time, make_plain_table, wrap

ALL = "All product types"


class BorrowDialog(QDialog):
    """Borrow form for item code, borrower, purpose, and due date."""

    def __init__(
        self, ctx: AppContext, item_id: str = "", parent=None
    ) -> None:
        super().__init__(parent)
        self.ctx = ctx
        u = ctx.user
        self.setWindowTitle("Borrow equipment")
        self.setMinimumWidth(720)
        self.code = QLineEdit(item_id)
        self.code.setPlaceholderText("Item code or serial no., e.g. E001")
        self.ident = QLineEdit(u.id_number)
        self.ident.setPlaceholderText("2024-1-12345")
        self.name = QLineEdit(u.full_name or "")
        self.role = QComboBox()
        self.role.addItems(SELF_REGISTER_ROLES)
        if u.role in SELF_REGISTER_ROLES:
            self.role.setCurrentText(u.role)
            self.role.setEnabled(False)
        if not ctx.is_admin:
            self.name.setReadOnly(bool(u.full_name))
            self.ident.setReadOnly(bool(u.id_number))
        self.purpose = QLineEdit()
        self.due = QLineEdit()
        self.due.setPlaceholderText("MM-dd-yyyy")
        self.info = QLabel("Type an item code to see its availability.")
        self.info.setWordWrap(True)
        self.photo = QLabel()
        self.photo.setFixedSize(150, 150)
        self.photo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.photo.setStyleSheet("background:#B9B2A6; border-radius:12px;")
        self.error = QLabel("")
        self.error.setObjectName("Error")
        self.error.setWordWrap(True)
        self.button = QPushButton("Borrow")
        self.button.clicked.connect(self._submit)
        cancel = QPushButton("Cancel")
        cancel.setObjectName("Secondary")
        cancel.clicked.connect(self.reject)

        form = QFormLayout()
        for label, w in (
            ("Item code", self.code),
            ("Student ID", self.ident),
            ("Name", self.name),
            ("Role", self.role),
            ("Purpose", self.purpose),
            ("Due date", self.due),
        ):
            form.addRow(label, w)
        buttons = QHBoxLayout()
        buttons.addWidget(self.button)
        buttons.addWidget(cancel)
        buttons.addStretch()
        left = QVBoxLayout()
        left.addLayout(form)
        left.addWidget(self.error)
        left.addLayout(buttons)
        left.addStretch()
        card = QFrame()
        card.setObjectName("Card")
        card.setFixedWidth(240)
        right = QVBoxLayout(card)
        right.addWidget(self.photo, 0, Qt.AlignmentFlag.AlignHCenter)
        right.addWidget(self.info)
        right.addStretch()
        lay = QHBoxLayout(self)
        lay.addLayout(left, 1)
        lay.addWidget(card)
        self.code.textChanged.connect(self._show_item)
        self._show_item()

    def _show_item(self) -> None:
        item = self.ctx.items.find_exact(self.code.text())
        self.photo.clear()
        if item is None:
            self.info.setText(
                "No item with that code."
                if self.code.text().strip()
                else "Type an item code to see its availability."
            )
            self.button.setText("Borrow")
            return
        if item.image_filename:
            pm = QPixmap(self.ctx.items.images.image_path(item.image_filename))
            if not pm.isNull():
                self.photo.setPixmap(
                    pm.scaled(
                        146,
                        146,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
        waiting = self.ctx.borrows.waitlist_count(item.item_id)
        text = f"<b>{item.name}</b><br>{item.item_id} - {item.category}<br>"
        text += (
            f"{item.available} of {item.quantity} available"
            if item.available
            else (
                "<span style='color:#B3261E'>None available - "
                "you will be queued</span>"
            )
        )
        if waiting:
            text += f"<br>{waiting} person(s) waiting"
        self.info.setText(text)
        self.button.setText("Borrow" if item.available else "Join waitlist")

    @staticmethod
    def _parse_due(text: str) -> str:
        """ValueError if invalid."""
        text = text.strip()
        for fmt in ("%m-%d-%Y", "%m/%d/%Y"):
            try:
                return datetime.strptime(text, fmt).date().isoformat()
            except ValueError:
                pass
        raise ValueError("Type the due date as MM-dd-yyyy")

    def _submit(self) -> None:
        item = self.ctx.items.find_exact(self.code.text())
        if item is None:
            self.error.setText("Enter a valid item code.")
            return
        try:
            due_iso = self._parse_due(self.due.text())
            result = self.ctx.borrows.borrow(
                item.item_id,
                self.ident.text(),
                self.name.text(),
                self.role.currentText(),
                self.purpose.text(),
                due_iso,
                self.ctx.actor,
            )
        except ValueError as err:
            self.error.setText(str(err))
            return
        if result.status == "borrowed":
            QMessageBox.information(
                self,
                "Borrowed",
                f"{item.name} borrowed. Due {fmt_date(result.loan.due_on)}.",
            )
        else:
            QMessageBox.information(
                self,
                "Waitlisted",
                f"No units are available. You are number {result.position} "
                f"on the waitlist for {item.name}.",
            )
        self.accept()


class BorrowPage(QWidget):
    """Active loans, overdue first (heap order)."""

    def __init__(self, ctx: AppContext) -> None:
        super().__init__()
        self.ctx = ctx
        self._query = ""
        self.code = QLineEdit()
        self.code.setPlaceholderText("#E001")
        self.code.setMaximumWidth(140)
        self.category = QComboBox()
        self.count = StatCard("Borrowed")
        self.count.setFixedWidth(240)
        new = QPushButton("+ Borrow item")
        new.clicked.connect(lambda: ctx.open_borrow(""))
        self.table = make_plain_table(
            ["Username", "Borrowed Items", "Quantity", "Time", "Date"]
        )
        filters = QVBoxLayout()
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Type code:"))
        row1.addWidget(self.code)
        filters.addLayout(row1)
        filters.addWidget(self.category)
        filters.addWidget(new)
        filters.addStretch()
        top = QHBoxLayout()
        top.addLayout(filters)
        top.addStretch(1)
        top.addWidget(self.count)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.addLayout(top)
        lay.addWidget(wrap(self.table, "WrapBrowse"), 1)
        self._fill_categories()
        self.code.textChanged.connect(lambda _t: self.refresh())
        self.category.currentIndexChanged.connect(lambda _i: self.refresh())
        self.refresh()

    def _fill_categories(self) -> None:
        current = self.category.currentText()
        self.category.blockSignals(True)
        self.category.clear()
        self.category.addItem(ALL)
        self.category.addItems(self.ctx.items.categories())
        self.category.setCurrentIndex(max(self.category.findText(current), 0))
        self.category.blockSignals(False)

    def set_query(self, text: str) -> None:
        """Top-bar search filters by person or item.
        Time: O(L).
        """
        self._query = text.strip().lower()
        self.refresh()

    def refresh(self) -> None:
        """Rebuild the table.
        Time: O(L + k log k).
        """
        self._fill_categories()
        code = self.code.text().strip().lstrip("#").upper()
        cat = self.category.currentText()
        rows = []
        for loan, overdue in self.ctx.borrows.borrow_listing():
            if not self.ctx.owns(loan):
                continue
            item = self.ctx.items.get(loan.item_id)
            if code and code not in loan.item_id.upper():
                continue
            if cat != ALL and (item is None or item.category != cat):
                continue
            name = item.name if item else loan.item_id
            if (
                self._query
                and self._query not in name.lower()
                and self._query not in loan.borrower.lower()
            ):
                continue
            rows.append((loan, name, overdue))
        self.count.set_values(str(len(rows)))
        self.table.clearContents()
        self.table.setRowCount(max(len(rows), 6))
        for r, (loan, name, overdue) in enumerate(rows):
            for c, text in enumerate(
                (loan.borrower, name, "1", fmt_time(loan.borrowed_on))
            ):
                cell = QTableWidgetItem(text)
                cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(r, c, cell)
            due = fmt_date(loan.due_on)
            if overdue:
                label = QLabel(
                    f"<div align='center'>{due}<br><span style='color:#E53935;"
                    "font-weight:bold'>Overdue</span></div>"
                )
                self.table.setCellWidget(r, 4, label)
                self.table.setRowHeight(r, 48)
            else:
                cell = QTableWidgetItem(due)
                cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(r, 4, cell)
