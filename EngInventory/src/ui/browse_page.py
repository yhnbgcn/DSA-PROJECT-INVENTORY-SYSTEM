"""Browse inventory: code, A-Z, product type and status filters."""

from __future__ import annotations

import logging
import time

from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.ui.context import AppContext
from src.ui.dialogs import AddItemDialog, ItemDetailDialog
from src.ui.widgets import BROWSE_COLUMNS, ItemTableModel, make_table, wrap

log = logging.getLogger(__name__)
ALL = "All product types"
STATUSES = ["All statuses", "Available", "Out of stock", "Damaged", "Lost"]


def _status_ok(item, status: str) -> bool:
    if status == "Available":
        return item.available > 0
    if status == "Out of stock":
        return item.available == 0
    if status in ("Damaged", "Lost"):
        return item.condition == status
    return True


class BrowsePage(QWidget):
    """Search box text comes from the top bar (`set_query`)."""

    def __init__(self, ctx: AppContext) -> None:
        super().__init__()
        self.ctx = ctx
        self._query = ""
        self._col_sort = None
        self.code = QLineEdit()
        self.code.setPlaceholderText("#E001")
        self.code.setMaximumWidth(140)
        self.sort = QComboBox()
        self.sort.addItems(["A-Z", "Product type"])
        self.category = QComboBox()
        self.status = QComboBox()
        self.status.addItems(STATUSES)
        self.info = QLabel("")
        self.info.setObjectName("Muted")
        self.model = ItemTableModel(
            BROWSE_COLUMNS, ctx.items.images, ctx.borrows.waitlist_count
        )
        self.table = make_table("BrowseTable", self.model)
        self.table.horizontalHeader().sectionClicked.connect(self._on_header)
        self.table.doubleClicked.connect(self._open)
        row = QHBoxLayout()
        row.setSpacing(14)
        row.addWidget(QLabel("Type code:"))
        row.addWidget(self.code)
        row.addSpacing(30)
        row.addWidget(self.sort)
        row.addStretch()
        row.addWidget(self.category)
        row.addWidget(self.status)
        if ctx.is_admin:
            add = QPushButton("+ Add item")
            add.clicked.connect(self._add)
            row.addWidget(add)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.addLayout(row)
        lay.addWidget(wrap(self.table, "WrapBrowse"), 1)
        lay.addWidget(self.info)
        self._fill_categories()
        self.code.textChanged.connect(lambda _t: self.refresh())
        self.sort.currentIndexChanged.connect(self._combo_sort)
        self.category.currentIndexChanged.connect(lambda _i: self.refresh())
        self.status.currentIndexChanged.connect(lambda _i: self.refresh())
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
        """Top-bar search box, every keystroke."""
        self._query = text
        self.refresh()

    def _combo_sort(self) -> None:
        self._col_sort = None
        self.refresh()

    def _on_header(self, col: int) -> None:
        key = self.model.key_at(col)
        if key == "image":
            return
        reverse = bool(
            self._col_sort
            and self._col_sort[0] == key
            and not self._col_sort[1]
        )
        self._col_sort = (key, reverse)
        self.refresh()

    def _open(self, index) -> None:
        item = self.model.item_at(index.row())
        if item is not None:
            ItemDetailDialog(self.ctx, item, self).exec()

    def _add(self) -> None:
        if AddItemDialog(self.ctx, self).exec():
            self.ctx.refresh_all()

    def refresh(self) -> None:
        """Re-run the search."""
        category = self.category.currentText()
        category = None if category in ("", ALL) else category
        status = self.status.currentText()
        start = time.perf_counter()
        code = self.code.text().strip()
        if code:
            hit = self.ctx.items.find_exact(code)
            items = (
                [hit]
                if hit is not None and category in (None, hit.category)
                else []
            )
        else:
            items = self.ctx.items.search(self._query, category)
        items = [i for i in items if _status_ok(i, status)]
        if self._col_sort:
            items = self.model.sorted(items, *self._col_sort)
        elif self.sort.currentText() == "Product type":
            items = self.model.sorted(items, "category", False)
        ms = (time.perf_counter() - start) * 1000.0
        self.model.set_items(items)
        self.info.setText(f"{len(items)} item(s) - search took {ms:.2f} ms")
        if self._query or code:
            log.info(
                "SEARCH | q=%r code=%r | %d results | %.3f ms",
                self._query,
                code,
                len(items),
                ms,
            )
        self.table.horizontalHeader().setSortIndicatorShown(
            self._col_sort is not None
        )

    def reload_categories(self) -> None:
        """After items change.
        Time: O(n log n).
        """
        self._fill_categories()
        self.refresh()
