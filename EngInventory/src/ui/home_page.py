"""Dashboard with welcome, stat cards, upload, and recent-borrow activity."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.ui import theme
from src.ui.context import AppContext
from src.ui.dialogs import AddItemDialog
from src.ui.icons import make_icon
from src.ui.widgets import ClickCard, StatCard, fmt_stamp, make_plain_table

ROW_H = 30
MAX_ROWS = 40


class HomePage(QWidget):
    """Show totals, recent borrow activity, and quick actions."""

    def __init__(self, ctx: AppContext) -> None:
        super().__init__()
        self.ctx = ctx
        self._fill = 0
        self.welcome = QLabel()
        self.welcome.setObjectName("Welcome")
        self.total = StatCard("Total Products")
        self.stock = StatCard("In Stock")
        cards = QHBoxLayout()
        cards.setSpacing(36)
        cards.addWidget(self.total)
        cards.addWidget(self.stock)
        cards.addStretch(1)
        if ctx.is_admin:
            card = ClickCard()
            card.setObjectName("Card")
            card.setFixedWidth(250)
            card.setCursor(Qt.CursorShape.PointingHandCursor)
            card.setToolTip("Add an item with its photo")
            row = QHBoxLayout(card)
            row.setContentsMargins(16, 8, 16, 8)
            title = QLabel("Upload Item")
            title.setObjectName("StatTitle")
            self.pic = QLabel()
            row.addWidget(title, 1)
            row.addWidget(self.pic)
            card.clicked.connect(self._add_item)
            cards.addWidget(card)

        self.table = make_plain_table(
            ["Users", "Borrowed Item", "Time and Date"], "HomeTable"
        )
        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.NoSelection
        )
        self.table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.table.verticalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        links = QHBoxLayout()
        if ctx.is_admin:
            for label, ext in (("Export CSV", "csv"), ("Export PDF", "pdf")):
                b = QPushButton(label)
                b.setObjectName("Link")
                b.setCursor(Qt.CursorShape.PointingHandCursor)
                b.clicked.connect(lambda _c=False, e=ext: self._export(e))
                links.addWidget(b)
        links.addStretch()

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 4, 0, 0)
        root.addWidget(self.welcome)
        root.addLayout(cards)
        root.addSpacing(10)
        root.addWidget(self.table, 1)
        root.addLayout(links)

        self._timer = QTimer(self)  # real time update
        self._timer.timeout.connect(
            lambda: self.isVisible() and self.refresh()
        )
        self._timer.start(5000)
        self.refresh()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        QTimer.singleShot(0, self._fit)

    def _fit(self) -> None:
        """Add blank rows so the grid always reaches the bottom.
        Time: O(1).
        """
        fill = self.table.viewport().height() // ROW_H
        if fill != self._fill:
            self.refresh()

    def _add_item(self) -> None:
        if AddItemDialog(self.ctx, self).exec():
            self.ctx.refresh_all()

    def _export(self, ext: str) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export borrowing history",
            f"borrowing_history.{ext}",
            "CSV file (*.csv)" if ext == "csv" else "PDF file (*.pdf)",
        )
        if not path:
            return
        if not path.lower().endswith("." + ext):
            path += "." + ext
        try:
            n = self.ctx.reports.export_history(path)
        except (ValueError, OSError) as err:
            QMessageBox.warning(self, "Export", str(err))
            return
        QMessageBox.information(
            self, "Export", f"Exported {n} loan(s) to\n{path}"
        )

    def refresh(self) -> None:
        """Recompute totals and the activity list.
        Time: O(n + L log L).
        """
        user = self.ctx.user
        self.welcome.setText(f"Welcome, {user.full_name or user.username}!")
        total, avail, _types, _good = self.ctx.items.stats()
        self.total.set_values(str(total))
        self.stock.set_values(str(avail))
        rows = [
            r
            for r in self.ctx.borrows.recent_activity(200)
            if self.ctx.owns_borrower(r[3])
        ][:MAX_ROWS]
        self._fill = self.table.viewport().height() // ROW_H
        self.table.clearContents()
        self.table.setRowCount(max(len(rows), self._fill, 8))
        for r, row in enumerate(rows):
            for c, text in enumerate((row[3], row[2], fmt_stamp(row[4]))):
                cell = QTableWidgetItem(text)
                if c:
                    cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(r, c, cell)
        if self.ctx.is_admin:
            self.pic.setPixmap(
                make_icon("photo", theme.palette()["accent"]).pixmap(44, 44)
            )
