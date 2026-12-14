"""Return: returned items history + return / undo actions."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.services.borrow_service import CONDITIONS
from src.ui.context import AppContext
from src.ui.dialogs import confirm
from src.ui.widgets import fmt_date, fmt_time, make_plain_table, wrap

ALL = "All product types"


class ReturnDialog(QDialog):
    """Pick one of your active loans and the condition it comes back in."""

    def __init__(self, ctx: AppContext, parent=None) -> None:
        super().__init__(parent)
        self.ctx = ctx
        self.setWindowTitle("Return item")
        self.setMinimumWidth(480)
        self.loan = QComboBox()
        self._ids = []
        for loan, overdue in ctx.borrows.borrow_listing():
            if ctx.owns(loan):
                late = "  (OVERDUE)" if overdue else ""
                self.loan.addItem(
                    f"#{loan.loan_id}  {ctx.item_name(loan.item_id)} - "
                    f"{loan.borrower}{late}"
                )
                self._ids.append(loan.loan_id)
        self.condition = QComboBox()
        self.condition.addItems(CONDITIONS)
        self.error = QLabel("" if self._ids else "You have nothing to return.")
        self.error.setObjectName("Error")
        ok = QPushButton("Return")
        ok.setEnabled(bool(self._ids))
        ok.clicked.connect(self._submit)
        cancel = QPushButton("Cancel")
        cancel.setObjectName("Secondary")
        cancel.clicked.connect(self.reject)
        form = QFormLayout()
        form.addRow("Loan", self.loan)
        form.addRow("Condition", self.condition)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(cancel)
        row.addWidget(ok)
        lay = QVBoxLayout(self)
        lay.addLayout(form)
        lay.addWidget(self.error)
        lay.addLayout(row)

    def _submit(self) -> None:
        try:
            result = self.ctx.borrows.return_item(
                self._ids[self.loan.currentIndex()],
                self.condition.currentText(),
                self.ctx.actor,
            )
        except ValueError as err:
            self.error.setText(str(err))
            return
        if result.promoted:
            QMessageBox.information(
                self,
                "Waitlist",
                f"{result.promoted.borrower} was next in line "
                "and now has the item "
                f"(due {result.promoted.due_on}).",
            )
        self.accept()


class ReturnPage(QWidget):
    """History of returned items.
    Provides return and undo-return actions.
    """

    def __init__(self, ctx: AppContext) -> None:
        super().__init__()
        self.ctx = ctx
        self._query = ""
        self.code = QLineEdit()
        self.code.setPlaceholderText("#E001")
        self.code.setMaximumWidth(140)
        self.category = QComboBox()
        ret = QPushButton("Return an item...")
        ret.clicked.connect(self._return)
        self.undo_btn = QPushButton("Undo last return (Ctrl+Z)")
        self.undo_btn.setObjectName("Secondary")
        self.undo_btn.clicked.connect(self.undo)
        self.table = make_plain_table(
            ["Username", "Returned Items", "Quantity", "Time", "Date"]
        )
        filters = QVBoxLayout()
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Type code:"))
        row1.addWidget(self.code)
        filters.addLayout(row1)
        filters.addWidget(self.category)
        buttons = QHBoxLayout()
        buttons.addWidget(ret)
        buttons.addWidget(self.undo_btn)
        top = QHBoxLayout()
        top.addLayout(filters)
        top.addStretch(1)
        top.addLayout(buttons)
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

    def _return(self) -> None:
        if ReturnDialog(self.ctx, self).exec():
            self.ctx.refresh_all()

    def _can_undo(self) -> bool:
        loan = self.ctx.borrows.peek_undo()
        return loan is not None and self.ctx.owns(loan)

    def undo(self) -> None:
        """Reverse the most recent return (asks first).
        Time: O(n).
        """
        if not self._can_undo():
            return
        loan = self.ctx.borrows.peek_undo()
        if not confirm(
            self,
            "Undo return",
            f"Reopen the loan of '{self.ctx.item_name(loan.item_id)}' "
            f"by {loan.borrower}?",
        ):
            return
        try:
            self.ctx.borrows.undo_last_return(self.ctx.actor)
        except ValueError as err:
            QMessageBox.warning(self, "Undo", str(err))
        self.ctx.refresh_all()

    def refresh(self) -> None:
        """Rebuild the table.
        Time: O(L log L).
        """
        self._fill_categories()
        code = self.code.text().strip().lstrip("#").upper()
        cat = self.category.currentText()
        rows = []
        for r in self.ctx.borrows.returned_history():
            if not self.ctx.owns_borrower(r[3]):
                continue
            item = self.ctx.items.get(r[1])
            if code and code not in r[1].upper():
                continue
            if cat != ALL and (item is None or item.category != cat):
                continue
            if (
                self._query
                and self._query not in r[2].lower()
                and self._query not in r[3].lower()
            ):
                continue
            rows.append(r)
        self.table.clearContents()
        self.table.setRowCount(max(len(rows), 6))
        for i, r in enumerate(rows):
            for c, text in enumerate(
                (r[3], r[2], "1", fmt_time(r[6]), fmt_date(r[6]))
            ):
                cell = QTableWidgetItem(text)
                cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(i, c, cell)
        self.undo_btn.setEnabled(self._can_undo())
