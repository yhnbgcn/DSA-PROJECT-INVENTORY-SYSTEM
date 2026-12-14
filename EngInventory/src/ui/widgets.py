"""Reusable widgets: item table model, stat card, small helpers."""

from __future__ import annotations

import os
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Tuple

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QTableView,
    QTableWidget,
    QVBoxLayout,
)

from src.dsa.sorting import merge_sort
from src.models.item import Item
from src.services.image_service import ImageService

THUMB = 44


def fmt_date(stamp: str) -> str:
    """Format a timestamp or date as 'November 25, 2026'.
    Time: O(1).
    """
    try:
        d = datetime.strptime(stamp[:10], "%m-%d-%Y")
    except ValueError:
        return stamp or ""
    return f"{d:%B} {d.day}, {d.year}"


def fmt_time(stamp: str) -> str:
    """Format a timestamp as '2:35 PM', or empty without a time.
    Time: O(1).
    """
    try:
        t = datetime.strptime(stamp[:16], "%m-%d-%Y %H:%M")
    except ValueError:
        return ""
    return (
        f"{t.hour % 12 or 12}:{t.minute:02d} {'AM' if t.hour < 12 else 'PM'}"
    )


def fmt_stamp(stamp: str) -> str:
    """'2026-11-25 14:35' -> '11/25/26 - 2:35 PM'.
    Time: O(1).
    """
    try:
        d = datetime.strptime(stamp[:10], "%m-%d-%Y")
    except ValueError:
        return stamp or ""
    t = fmt_time(stamp)
    return f"{d:%m/%d/%y}" + (f" - {t}" if t else "")


_ICONS: Dict[str, QIcon] = {}


def thumb_icon(images: ImageService, item: Optional[Item]) -> QIcon:
    """Small cached icon for an item photo (grey box if none).
    Time: O(1).
    """
    name = (item.thumbnail_filename or item.image_filename) if item else None
    key = name or ""
    icon = _ICONS.get(key)
    if icon is None:
        if len(_ICONS) > 600:
            _ICONS.clear()
        path = images.thumbnail_path(name) if name else ""
        pm = (
            QPixmap(path)
            if path and os.path.exists(path)
            else QPixmap(THUMB, THUMB)
        )
        if pm.isNull() or not (path and os.path.exists(path)):
            pm = QPixmap(THUMB, THUMB)
            pm.fill(QColor("#B9B2A6"))
        icon = QIcon(
            pm.scaled(
                THUMB,
                THUMB,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )
        _ICONS[key] = icon
    return icon


def make_plain_table(
    headers: List[str], object_name: str = ""
) -> QTableWidget:
    """Read-only striped QTableWidget used by the list pages.
    Time: O(1).
    """
    t = QTableWidget(0, len(headers))
    if object_name:
        t.setObjectName(object_name)
    t.setHorizontalHeaderLabels(headers)
    t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    t.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    t.setAlternatingRowColors(True)
    t.setShowGrid(object_name == "HomeTable")
    t.setIconSize(QSize(THUMB, THUMB))
    t.verticalHeader().setVisible(False)
    t.verticalHeader().setDefaultSectionSize(46)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    return t


def field_box(label: str, edit: QLineEdit) -> QFrame:
    """Grey rounded 'Label: [value]' box for the profile page.
    Time: O(1).
    """
    frame = QFrame()
    frame.setObjectName("FieldBox")
    lay = QHBoxLayout(frame)
    lay.setContentsMargins(14, 6, 14, 6)
    lay.addWidget(QLabel(label))
    lay.addWidget(edit, 1)
    return frame


class ClickCard(QFrame):
    """A Card that emits `clicked` when pressed."""

    clicked = Signal()

    def mousePressEvent(self, event) -> None:
        self.clicked.emit()
        super().mousePressEvent(event)


HOME_COLUMNS = [
    ("image", "Image"),
    ("name", "Items"),
    ("code", "Code"),
    ("quantity", "Quantity"),
    ("availability", "Availability"),
    ("waitlist", "Wish list"),
]
BROWSE_COLUMNS = [
    ("image", "Image"),
    ("name", "Item"),
    ("category", "Product Type"),
    ("quantity", "No. of Items"),
    ("availability", "Inventory"),
    ("code", "Product Code"),
    ("condition", "Condition"),
    ("location", "Location"),
]
_CENTERED = {
    "quantity",
    "availability",
    "waitlist",
    "available",
    "code",
    "condition",
    "category",
}


class ItemTableModel(QAbstractTableModel):
    """Read-only model over a list of Items (scales to thousands of rows)."""

    def __init__(
        self,
        columns: List[Tuple[str, str]],
        images: ImageService,
        waitlist_count: Callable[[str], int],
    ) -> None:
        super().__init__()
        self._cols = columns
        self._images = images
        self._wait = waitlist_count
        self._items: List[Item] = []
        self._cache: Dict[str, QPixmap] = {}
        self._placeholder = QPixmap(THUMB, THUMB)
        self._placeholder.fill(QColor("#B9B2A6"))

    def set_items(self, items: List[Item]) -> None:
        """Replace the rows.
        Time: O(1) (+ view repaint).
        """
        self.beginResetModel()
        self._items = items
        if len(self._cache) > 600:
            self._cache.clear()
        self.endResetModel()

    def item_at(self, row: int) -> Optional[Item]:
        """Item shown in a row or None.
        Time: O(1).
        """
        return self._items[row] if 0 <= row < len(self._items) else None

    def key_at(self, column: int) -> str:
        """Column key ('name', 'code', ...).
        Time: O(1).
        """
        return self._cols[column][0]

    def sort_value(self, item: Item, key: str) -> Any:
        """Sort key for a column.
        Time: O(1).
        """
        return {
            "name": item.name.lower(),
            "code": item.item_id,
            "category": item.category.lower(),
            "quantity": item.quantity,
            "availability": item.available,
            "available": item.available,
            "condition": item.condition,
            "location": item.storage_location.lower(),
            "waitlist": self._wait(item.item_id),
        }.get(key, item.name.lower())

    def sorted(self, items: List[Item], key: str, reverse: bool) -> List[Item]:
        """Stable merge sort of items by a column.
        Time: O(n log n).
        """
        return merge_sort(
            items, key=lambda i: self.sort_value(i, key), reverse=reverse
        )

    def _thumb(self, item: Item) -> QPixmap:
        name = item.thumbnail_filename or item.image_filename
        if not name:
            return self._placeholder
        pm = self._cache.get(name)
        if pm is None:
            path = self._images.thumbnail_path(name)
            pm = QPixmap(path) if os.path.exists(path) else self._placeholder
            if not pm.isNull() and pm is not self._placeholder:
                pm = pm.scaled(
                    THUMB,
                    THUMB,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            self._cache[name] = pm
        return pm

    def _text(self, item: Item, key: str) -> str:
        return {
            "name": item.name,
            "code": item.item_id,
            "category": item.category,
            "quantity": str(item.quantity),
            "availability": str(item.available),
            "available": f"{item.available} of {item.quantity}",
            "condition": item.condition,
            "location": item.storage_location,
            "waitlist": str(self._wait(item.item_id)),
        }.get(key, "")

    # Qt model API
    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._items)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._cols)

    def headerData(
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> Any:
        if (
            orientation == Qt.Orientation.Horizontal
            and role == Qt.ItemDataRole.DisplayRole
        ):
            return self._cols[section][1]
        return None

    def data(
        self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole
    ) -> Any:
        if not index.isValid():
            return None
        item = self._items[index.row()]
        key = self._cols[index.column()][0]
        if role == Qt.ItemDataRole.DisplayRole and key != "image":
            return self._text(item, key)
        if role == Qt.ItemDataRole.DecorationRole and key == "image":
            return self._thumb(item)
        if role == Qt.ItemDataRole.TextAlignmentRole and key in _CENTERED:
            return int(Qt.AlignmentFlag.AlignCenter)
        if (
            role == Qt.ItemDataRole.ForegroundRole
            and key == "availability"
            and item.available == 0
        ):
            return QColor("#B3261E")
        return None


def make_table(
    name: str, model: ItemTableModel, stretch_col: int = 1
) -> QTableView:
    """A styled, read-only, row-selecting table view.
    Time: O(1).
    """
    view = QTableView()
    view.setObjectName(name)
    view.setModel(model)
    view.setIconSize(QSize(THUMB, THUMB))
    view.setAlternatingRowColors(True)
    view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    view.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    view.setShowGrid(name == "HomeTable")
    view.verticalHeader().setVisible(False)
    view.verticalHeader().setDefaultSectionSize(THUMB + 12)
    view.horizontalHeader().setSectionsClickable(True)
    view.horizontalHeader().setSortIndicatorShown(True)
    view.horizontalHeader().setSectionResizeMode(
        QHeaderView.ResizeMode.Interactive
    )
    view.horizontalHeader().setSectionResizeMode(
        stretch_col, QHeaderView.ResizeMode.Stretch
    )
    view.setColumnWidth(0, 72)
    return view


def wrap(widget: QFrame, object_name: str, margin: int = 10) -> QFrame:
    """Put a widget inside a rounded coloured panel.
    Time: O(1).
    """
    frame = QFrame()
    frame.setObjectName(object_name)
    lay = QVBoxLayout(frame)
    lay.setContentsMargins(margin, margin, margin, margin)
    lay.addWidget(widget)
    return frame


class StatCard(QFrame):
    """Blue-grey card: title, big number, optional percentage."""

    def __init__(self, title: str) -> None:
        super().__init__()
        self.setObjectName("Card")
        self.setMinimumWidth(270)
        self._title = QLabel(title)
        self._title.setObjectName("StatTitle")
        self._value = QLabel("0")
        self._value.setObjectName("StatValue")
        self._pct = QLabel("")
        self._pct.setObjectName("StatPct")
        from PySide6.QtWidgets import QGridLayout

        lay = QGridLayout(self)
        lay.setContentsMargins(14, 8, 14, 10)
        lay.addWidget(self._title, 0, 0, 1, 2)
        lay.addWidget(self._value, 1, 0)
        lay.addWidget(self._pct, 1, 1, Qt.AlignmentFlag.AlignTop)
        lay.setColumnStretch(0, 1)

    def set_values(self, value: str, pct: str = "", tip: str = "") -> None:
        """Update the number and percentage.
        Time: O(1).
        """
        self._value.setText(value)
        self._pct.setText(pct)
        self.setToolTip(tip)
