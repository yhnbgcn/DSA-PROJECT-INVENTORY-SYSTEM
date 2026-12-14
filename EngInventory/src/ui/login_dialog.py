"""Login and self-registration dialogs"""

from __future__ import annotations

from typing import Optional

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
    QVBoxLayout,
)

from src.models.user import User
from src.services.auth_service import SELF_REGISTER_ROLES, AuthService
from src.ui import theme


class RegisterDialog(QDialog):
    """Create a Student/Faculty account."""

    def __init__(self, auth: AuthService, parent=None) -> None:
        super().__init__(parent)
        self._auth = auth
        self.username: str = ""
        self.setWindowTitle("Create account")
        self.setMinimumWidth(380)
        self.name = QLineEdit()
        self.ident = QLineEdit()
        self.ident.setPlaceholderText("2024-1-12345")
        self.role = QComboBox()
        self.role.addItems(SELF_REGISTER_ROLES)
        self.user = QLineEdit()
        self.pw = QLineEdit()
        self.pw.setEchoMode(QLineEdit.EchoMode.Password)
        self.pw2 = QLineEdit()
        self.pw2.setEchoMode(QLineEdit.EchoMode.Password)
        self.error = QLabel("")
        self.error.setObjectName("Error")
        self.error.setWordWrap(True)
        form = QFormLayout()
        form.addRow("Full name", self.name)
        form.addRow("Student ID", self.ident)
        form.addRow("Role", self.role)
        form.addRow("Username", self.user)
        form.addRow("Password", self.pw)
        form.addRow("Repeat password", self.pw2)
        ok = QPushButton("Create account")
        cancel = QPushButton("Cancel")
        cancel.setObjectName("Secondary")
        ok.clicked.connect(self._submit)
        cancel.clicked.connect(self.reject)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(cancel)
        row.addWidget(ok)
        lay = QVBoxLayout(self)
        lay.addLayout(form)
        lay.addWidget(self.error)
        lay.addLayout(row)

    def _submit(self) -> None:
        if self.pw.text() != self.pw2.text():
            self.error.setText("Passwords do not match.")
            return
        try:
            user = self._auth.register(
                self.user.text(),
                self.pw.text(),
                self.name.text(),
                self.ident.text(),
                self.role.currentText(),
            )
        except ValueError as err:
            self.error.setText(str(err))
            return
        self.username = user.username
        self.accept()


class LoginDialog(QDialog):
    """Ask for username/password; `.user` is set when accepted."""

    def __init__(self, auth: AuthService) -> None:
        super().__init__()
        theme.apply()
        self._auth = auth
        self.user: Optional[User] = None
        self.setWindowTitle("stox. - Sign in")
        self.setMinimumWidth(360)
        title = QLabel("stox.")
        title.setObjectName("Title")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub = QLabel("School of Engineering equipment & tools")
        sub.setObjectName("Muted")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.username = QLineEdit()
        self.username.setPlaceholderText("Username")
        self.password = QLineEdit()
        self.password.setPlaceholderText("Password")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.returnPressed.connect(self._login)
        self.username.returnPressed.connect(self.password.setFocus)
        self.error = QLabel("")
        self.error.setObjectName("Error")
        login = QPushButton("Sign in")
        login.setDefault(True)
        login.clicked.connect(self._login)
        register = QPushButton("Create account")
        register.setObjectName("Secondary")
        register.clicked.connect(self._register)
        leave = QPushButton("Exit")
        leave.setObjectName("Secondary")
        leave.clicked.connect(self.reject)
        lay = QVBoxLayout(self)
        lay.setSpacing(10)
        for w in (
            title,
            sub,
            self.username,
            self.password,
            self.error,
            login,
            register,
            leave,
        ):
            lay.addWidget(w)

    def reject(self) -> None:
        """Exit button, Esc and the window X all ask first.
        Time: O(1).
        """
        box = QMessageBox.question(
            self,
            "Exit stox.",
            "Exit stox.?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if box == QMessageBox.StandardButton.Yes:
            super().reject()

    def _login(self) -> None:
        user = self._auth.authenticate(
            self.username.text(), self.password.text()
        )
        if user is None:
            self.error.setText("Wrong username or password.")
            self.password.clear()
            return
        self.user = user
        self.accept()

    def _register(self) -> None:
        dialog = RegisterDialog(self._auth, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.username.setText(dialog.username)
            self.password.clear()
            self.password.setFocus()
            self.error.setText("")
