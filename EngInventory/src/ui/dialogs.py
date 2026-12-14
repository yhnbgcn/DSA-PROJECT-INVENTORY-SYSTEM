"""Item detail, add-item form, overdue list, change password."""

from __future__ import annotations

import os
from datetime import date
from typing import Optional

from PySide6.QtCore import QDate, Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QHeaderView,
    QAbstractItemView,
)

from datetime import date
from src.models.item import Item
from src.services.item_service import CONDITIONS
from src.ui.context import AppContext

IMAGE_FILTER = "Images (*.jpg *.jpeg *.png)"


def pick_image(parent) -> str:
    """Open a file dialog for a JPG/PNG; '' if cancelled.
    Time: O(1).
    """
    path, _ = QFileDialog.getOpenFileName(
        parent, "Choose a photo", "", IMAGE_FILTER
    )
    return path


def confirm(parent, title: str, text: str) -> bool:
    """Yes/No confirmation for destructive actions.
    Time: O(1).
    """
    box = QMessageBox.question(
        parent,
        title,
        text,
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No,
    )
    return box == QMessageBox.StandardButton.Yes


class ItemDetailDialog(QDialog):
    """Photo, specifications, waitlist, and actions for one item."""

    def __init__(self, ctx: AppContext, item: Item, parent=None) -> None:
        super().__init__(parent)
        self.ctx, self.item = ctx, item
        self.setWindowTitle(item.name)
        self.setMinimumWidth(640)
        self.photo = QLabel()
        self.photo.setFixedSize(260, 260)
        self.photo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.photo.setStyleSheet("background:#B9B2A6; border-radius:12px;")
        self.form = QFormLayout()
        self.queue = QLabel()
        self.queue.setWordWrap(True)
        self.queue.setObjectName("Muted")
        self.error = QLabel("")
        self.error.setObjectName("Error")
        self.error.setWordWrap(True)

        self.borrow_btn = QPushButton()
        self.borrow_btn.clicked.connect(self._borrow)
        close = QPushButton("Close")
        close.setObjectName("Secondary")
        close.clicked.connect(self.accept)
        buttons = QHBoxLayout()
        buttons.addWidget(self.borrow_btn)
        if ctx.is_admin:
            change = QPushButton("Change photo")
            change.setObjectName("Secondary")
            change.clicked.connect(self._change_photo)
            delete = QPushButton("Delete item")
            delete.setObjectName("Danger")
            delete.clicked.connect(self._delete)
            buttons.addWidget(change)
            buttons.addWidget(delete)
        buttons.addStretch()
        buttons.addWidget(close)

        right = QVBoxLayout()
        title = QLabel(item.name)
        title.setObjectName("Title")
        right.addWidget(title)
        right.addLayout(self.form)
        right.addWidget(self.queue)
        right.addStretch()
        top = QHBoxLayout()
        top.addWidget(self.photo, 0, Qt.AlignmentFlag.AlignTop)
        top.addLayout(right, 1)
        lay = QVBoxLayout(self)
        lay.addLayout(top)
        lay.addWidget(self.error)
        lay.addLayout(buttons)
        self._fill()

    def _fill(self) -> None:
        it = self.item
        path = (
            self.ctx.items.images.image_path(it.image_filename)
            if it.image_filename
            else ""
        )
        if path and os.path.exists(path):
            pm = QPixmap(path).scaled(
                256,
                256,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.photo.setPixmap(pm)
        else:
            self.photo.setText("No photo")
        while self.form.rowCount():
            self.form.removeRow(0)
        for label, value in (
            ("Item ID", it.item_id),
            ("Category", it.category),
            ("Manufacturer", it.manufacturer),
            ("Model", it.model),
            ("Serial No.", it.serial_number),
            ("Condition", it.condition),
            ("Location", it.storage_location),
            ("Acquired", it.date_acquired),
            ("Availability", f"{it.available} of {it.quantity} available"),
        ):
            self.form.addRow(label + ":", QLabel(value or "-"))
        waiting = self.ctx.borrows.waitlist(it.item_id)
        self.queue.setText(
            "Waitlist: "
            + (
                ", ".join(f"{n}. {w}" for n, w in enumerate(waiting, 1))
                or "nobody waiting"
            )
        )
        self.borrow_btn.setText(
            "Borrow" if it.available > 0 else "Join waitlist"
        )

    def _borrow(self) -> None:
        item_id = self.item.item_id
        self.accept()
        QTimer.singleShot(0, lambda: self.ctx.open_borrow(item_id))

    def _change_photo(self) -> None:
        path = pick_image(self)
        if not path:
            return
        try:
            self.ctx.items.replace_image(
                self.item.item_id, path, self.ctx.actor
            )
        except (ValueError, OSError) as err:
            self.error.setText(str(err))
            return
        self.error.setText("")
        self._fill()
        self.ctx.refresh_all()

    def _delete(self) -> None:
        if not confirm(
            self,
            "Delete item",
            f"Delete '{self.item.name}' permanently?\n"
            "Its photo and waitlist are removed too.",
        ):
            return
        try:
            self.ctx.items.delete_item(self.item.item_id, self.ctx.actor)
        except ValueError as err:
            self.error.setText(str(err))
            return
        self.ctx.refresh_all()
        self.accept()


class AddItemDialog(QDialog):
    """Add an item with all specifications and a photo."""

    def __init__(self, ctx: AppContext, parent=None) -> None:
        super().__init__(parent)
        self.ctx = ctx
        self.image_path = ""
        self.setWindowTitle("Add item")
        self.setMinimumWidth(620)
        self.item_id = QLineEdit(ctx.items.next_item_id())
        self.item_id.setReadOnly(True)
        self.name = QLineEdit()
        self.category = QComboBox()
        self.category.setEditable(True)
        self.category.addItems(ctx.items.categories())
        self.category.setCurrentText("")
        self.maker = QLineEdit()
        self.model = QLineEdit()
        self.serial = QLineEdit()
        self.qty = QSpinBox()
        self.qty.setRange(1, 9999)
        self.condition = QComboBox()
        self.condition.addItems(CONDITIONS)
        self.location = QLineEdit()
        self.acquired = QLineEdit()
        self.acquired.setPlaceholderText("MM-dd-yyyy    ")
        form = QFormLayout()
        for label, w in (
            ("Item ID (auto)", self.item_id),
            ("Name *", self.name),
            ("Category *", self.category),
            ("Manufacturer *", self.maker),
            ("Model *", self.model),
            ("Serial No. *", self.serial),
            ("Quantity *", self.qty),
            ("Condition *", self.condition),
            ("Storage location *", self.location),
            ("Date acquired *", self.acquired),
        ):
            form.addRow(label, w)
        self.preview = QLabel("No photo\nselected")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setFixedSize(180, 180)
        self.preview.setStyleSheet("background:#B9B2A6; border-radius:12px;")
        choose = QPushButton("Choose photo (JPG/PNG, max 2 MB)")
        choose.setObjectName("Secondary")
        choose.clicked.connect(self._choose)
        side = QVBoxLayout()
        side.addWidget(self.preview)
        side.addWidget(choose)
        side.addStretch()
        top = QHBoxLayout()
        top.addLayout(form, 1)
        top.addLayout(side)
        self.error = QLabel("")
        self.error.setObjectName("Error")
        self.error.setWordWrap(True)
        save = QPushButton("Save item")
        save.clicked.connect(self._save)
        cancel = QPushButton("Cancel")
        cancel.setObjectName("Secondary")
        cancel.clicked.connect(self.reject)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(cancel)
        row.addWidget(save)
        lay = QVBoxLayout(self)
        lay.addLayout(top)
        lay.addWidget(self.error)
        lay.addLayout(row)

    def _choose(self) -> None:
        path = pick_image(self)
        if not path:
            return
        try:
            self.ctx.items.images.validate(path)
        except ValueError as err:
            self.error.setText(str(err))
            return
        self.error.setText("")
        self.image_path = path
        self.preview.setPixmap(
            QPixmap(path).scaled(
                176,
                176,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

    def _save(self) -> None:
        raw_date = self.acquired.text().strip()

        if not raw_date or raw_date == "//":
            self.error.setText("Date acquired is required (MM-dd-yyyy).")
            return

        parsed_date = QDate.fromString(raw_date.strip(), "MM-dd-yyyy")
        if not parsed_date.isValid():
            self.error.setText(
                "Invalid date (MM-dd-yyyy)."
            )
            return

        if parsed_date > QDate.currentDate():
            self.error.setText("Date acquired cannot be in the future.")
            return

        try:
            self.ctx.items.add_item(
                self.name.text(),
                self.category.currentText(),
                self.qty.value(),
                self.image_path or None,
                self.ctx.actor,
                manufacturer=self.maker.text(),
                model=self.model.text(),
                serial_number=self.serial.text(),
                condition=self.condition.currentText(),
                storage_location=self.location.text(),
                date_acquired=parsed_date.toString("MM-dd-yyyy"),
            )
        except (ValueError, OSError) as err:
            self.error.setText(str(err))
            return
        self.accept()


class OverdueDialog(QDialog):
    """Overdue loans, most overdue first."""

    def __init__(self, ctx: AppContext, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Overdue items")
        self.setMinimumSize(640, 340)
        rows = [(d, b) for d, b in ctx.borrows.overdue() if ctx.owns(b)]
        title = QLabel(
            f"{len(rows)} overdue loan(s)" if rows else "Nothing is overdue."
        )
        title.setObjectName("Title")
        table = fill_overdue_table(ctx, rows)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        lay = QVBoxLayout(self)
        lay.addWidget(title)
        lay.addWidget(table)
        lay.addWidget(close, 0, Qt.AlignmentFlag.AlignRight)


def fill_overdue_table(ctx: AppContext, rows) -> QTableWidget:
    """Build the overdue table (also used on the Loans page).
    Time: O(k).
    """
    table = QTableWidget(len(rows), 5)
    table.setHorizontalHeaderLabels(
        ["Days overdue", "Item", "Borrower", "Due", "Loan #"]
    )
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setAlternatingRowColors(True)
    table.verticalHeader().setVisible(False)
    table.horizontalHeader().setSectionResizeMode(
        QHeaderView.ResizeMode.Stretch
    )
    for r, (days, loan) in enumerate(rows):
        for c, text in enumerate(
            (
                str(days),
                ctx.item_name(loan.item_id),
                loan.borrower,
                loan.due_on,
                str(loan.loan_id),
            )
        ):
            cell = QTableWidgetItem(text)
            if c in (0, 4):
                cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            table.setItem(r, c, cell)
    return table


class ChangePasswordDialog(QDialog):
    """Change the signed-in user's password."""

    def __init__(self, ctx: AppContext, parent=None) -> None:
        super().__init__(parent)
        self.ctx = ctx
        self.setWindowTitle("Change password")
        self.old, self.new, self.new2 = QLineEdit(), QLineEdit(), QLineEdit()
        for w in (self.old, self.new, self.new2):
            w.setEchoMode(QLineEdit.EchoMode.Password)
        form = QFormLayout()
        form.addRow("Current password", self.old)
        form.addRow("New password", self.new)
        form.addRow("Repeat new", self.new2)
        self.error = QLabel("")
        self.error.setObjectName("Error")
        ok = QPushButton("Change")
        ok.clicked.connect(self._submit)
        lay = QVBoxLayout(self)
        lay.addLayout(form)
        lay.addWidget(self.error)
        lay.addWidget(ok)

    def _submit(self) -> None:
        if self.new.text() != self.new2.text():
            self.error.setText("New passwords do not match.")
            return
        try:
            self.ctx.auth.change_password(
                self.ctx.user.username, self.old.text(), self.new.text()
            )
        except ValueError as err:
            self.error.setText(str(err))
            return
        QMessageBox.information(self, "Password", "Password changed.")
        self.accept()
