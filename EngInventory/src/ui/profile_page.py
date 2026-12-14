"""Profile page with photo, details, password, and sign-out controls."""

from __future__ import annotations

import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.services.profile_service import birthdate_to_text
from src.ui import theme
from src.ui.context import AppContext
from src.ui.dialogs import ChangePasswordDialog, IMAGE_FILTER, confirm
from src.ui.icons import make_icon
from src.ui.widgets import field_box

AVATAR = 104


def circular(pm: QPixmap, size: int) -> QPixmap:
    """Crop a pixmap to a circle.
    Time: O(size^2).
    """
    pm = pm.scaled(
        size,
        size,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )
    out = QPixmap(size, size)
    out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    path = QPainterPath()
    path.addEllipse(0, 0, size, size)
    p.setClipPath(path)
    p.drawPixmap(-(pm.width() - size) // 2, -(pm.height() - size) // 2, pm)
    p.end()
    return out


class ProfilePage(QWidget):
    """Opened from the user chip (top right)."""

    def __init__(self, ctx: AppContext) -> None:
        super().__init__()
        self.ctx = ctx
        self.avatar = QLabel()
        self.avatar.setObjectName("Avatar")
        self.avatar.setFixedSize(AVATAR, AVATAR)
        self.avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        up = QPushButton("Upload Photo")
        up.setObjectName("Link")
        up.clicked.connect(self._upload)
        sep = QLabel("/")
        dele = QPushButton("Delete Photo")
        dele.setObjectName("Link")
        dele.clicked.connect(self._delete_photo)
        links = QHBoxLayout()
        links.setSpacing(0)
        for w in (up, sep, dele):
            links.addWidget(w)
        links.addStretch()
        photo_col = QVBoxLayout()
        photo_col.addWidget(self.avatar)
        photo_col.addLayout(links)

        self.big_name = QLabel()
        self.big_name.setObjectName("BigName")
        self.sub = QLabel()
        self.sub.setObjectName("Muted")
        title = QVBoxLayout()
        title.addStretch()
        title.addWidget(self.big_name)
        title.addWidget(self.sub)
        head = QHBoxLayout()
        head.addLayout(photo_col)
        head.addSpacing(24)
        head.addLayout(title, 1)

        self.name = QLineEdit()
        self.dob = QLineEdit()
        self.dob.setPlaceholderText("mm/dd/yyyy")
        self.city = QLineEdit()
        self.contact = QLineEdit()
        self.email = QLineEdit()
        self.pw = QLineEdit("\u25cf" * 7)
        self.pw.setReadOnly(True)
        self.error = QLabel("")
        self.error.setObjectName("Error")
        self.error.setWordWrap(True)

        left_col = QVBoxLayout()
        left_col.setSpacing(12)
        for label, edit in (
            ("Name:", self.name),
            ("Date of Birth:", self.dob),
            ("City/Province:", self.city),
            ("Contact No.:", self.contact),
        ):
            left_col.addWidget(field_box(label, edit))
        left_col.addStretch()
        save = QPushButton("Save profile")
        save.clicked.connect(self._save)
        change = QPushButton("Change password")
        change.clicked.connect(lambda: ChangePasswordDialog(ctx, self).exec())
        out = QPushButton("Sign out")
        out.setObjectName("Danger")
        out.clicked.connect(lambda: ctx.sign_out())
        self.dark = QPushButton()
        self.dark.setObjectName("Secondary")
        self.dark.clicked.connect(lambda: ctx.toggle_dark())
        right_col = QVBoxLayout()
        right_col.setSpacing(12)
        right_col.addWidget(field_box("Email:", self.email))
        right_col.addWidget(field_box("Password:", self.pw))
        for b_ in (save, change, self.dark):
            right_col.addWidget(b_)
        if ctx.is_admin:
            admin = QPushButton("Admin tools (reports, backup, performance)")
            admin.setObjectName("Secondary")
            admin.clicked.connect(lambda: ctx.open_admin())
            right_col.addWidget(admin)
        right_col.addWidget(out)
        right_col.addWidget(self.error)
        right_col.addStretch()
        grid = QHBoxLayout()
        grid.setSpacing(40)
        grid.addLayout(left_col, 1)
        grid.addLayout(right_col, 1)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 0, 4, 0)
        lay.addLayout(head)
        lay.addSpacing(18)
        lay.addLayout(grid)
        lay.addStretch()
        self.refresh()

    def refresh(self) -> None:
        """Load the user's details into the form.
        Time: O(1).
        """
        u = self.ctx.user
        self.big_name.setText(u.full_name or u.username)
        self.sub.setText(u.email or f"{u.username} ({u.role})")
        self.name.setText(u.full_name)
        self.dob.setText(birthdate_to_text(u.birthdate))
        self.city.setText(u.city)
        self.contact.setText(u.contact)
        self.email.setText(u.email)
        self.dark.setText(
            "Switch to light mode"
            if theme.is_dark()
            else "Switch to dark mode"
        )
        path = (
            self.ctx.items.images.image_path(u.photo_filename)
            if u.photo_filename
            else ""
        )
        if path and os.path.exists(path):
            self.avatar.setPixmap(circular(QPixmap(path), AVATAR - 6))
        else:
            self.avatar.setPixmap(
                make_icon("user", theme.palette()["text"]).pixmap(
                    AVATAR - 30, AVATAR - 30
                )
            )

    def _save(self) -> None:
        try:
            self.ctx.profile.update(
                self.ctx.user,
                self.name.text(),
                self.email.text(),
                self.dob.text(),
                self.city.text(),
                self.contact.text(),
            )
        except ValueError as err:
            self.error.setText(str(err))
            return
        self.error.setText("")
        self.ctx.update_user()
        QMessageBox.information(self, "Profile", "Profile saved.")

    def _upload(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose a profile photo", "", IMAGE_FILTER
        )
        if not path:
            return
        try:
            self.ctx.profile.set_photo(self.ctx.user, path)
        except (ValueError, OSError) as err:
            self.error.setText(str(err))
            return
        self.error.setText("")
        self.refresh()

    def _delete_photo(self) -> None:
        if self.ctx.user.photo_filename and confirm(
            self, "Delete photo", "Remove your profile photo?"
        ):
            self.ctx.profile.delete_photo(self.ctx.user)
            self.refresh()
