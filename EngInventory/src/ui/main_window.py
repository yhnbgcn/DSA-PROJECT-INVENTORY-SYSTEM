"""Main window: maroon sidebar + cream content panel (matches the mockups)."""

from __future__ import annotations

import logging
from typing import List

from PySide6.QtCore import QSize, QStringListModel, Qt, QTimer
from PySide6.QtGui import QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QCompleter,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from src.models.user import User
from src.paths import resource_path
from src.services import audit
from src.services.auth_service import AuthService
from src.services.backup_service import BackupService
from src.services.borrow_service import BorrowService
from src.services.item_service import ItemService
from src.services.profile_service import ProfileService
from src.services.report_service import ReportService
from src.ui import theme
from src.ui.admin_page import AdminPage
from src.ui.borrow_page import BorrowDialog, BorrowPage
from src.ui.browse_page import BrowsePage
from src.ui.context import AppContext
from src.ui.dialogs import OverdueDialog
from src.ui.home_page import HomePage
from src.ui.icons import make_icon
from src.ui.profile_page import ProfilePage
from src.ui.return_page import ReturnPage
from src.ui.waitlist_page import WaitlistPage

log = logging.getLogger(__name__)
NAV_ICON = "#F4ECD8"
NAV = [
    ("home", "HOME", "Dashboard"),
    ("folder", "BROWSE", "Browse inventory"),
    ("clipboard", "WAITLIST", "Waitlist"),
    ("borrow", "BORROW", "Borrow"),
    ("return", "RETURN", "Return"),
]
PROFILE, ADMIN = 5, 6


class MainWindow(QMainWindow):
    """Sidebar navigation + top bar (search, overdue bell, profile chip)."""

    signed_out = False  # True when the user chose Sign out (not the X button)
    auto_overdue = True  # tests/screenshots set False (the popup is modal)

    def __init__(
        self,
        items: ItemService,
        borrows: BorrowService,
        reports: ReportService,
        backups: BackupService,
        auth: AuthService,
        user: User,
    ) -> None:
        super().__init__()
        theme.apply()
        self.setWindowTitle("stox.")
        self.resize(1100, 700)
        self.ctx = AppContext(items, borrows, reports, backups, auth, user)
        self.ctx.profile = ProfileService(auth.db, items.images)
        self.ctx.refresh_all = self.refresh_all
        self.ctx.reload_all = self.reload_all
        self.ctx.open_borrow = self.open_borrow
        self.ctx.show_overdue = self.show_overdue
        self.ctx.toggle_dark = self.toggle_dark
        self.ctx.sign_out = self.sign_out
        self.ctx.open_admin = lambda: self.go(ADMIN)
        self.ctx.update_user = self.update_user

        self.home = HomePage(self.ctx)
        self.browse = BrowsePage(self.ctx)
        self.waitlist = WaitlistPage(self.ctx)
        self.borrow = BorrowPage(self.ctx)
        self.returns = ReturnPage(self.ctx)
        self.profile = ProfilePage(self.ctx)
        self.pages: List[QWidget] = [
            self.home,
            self.browse,
            self.waitlist,
            self.borrow,
            self.returns,
            self.profile,
        ]
        if user.is_admin:
            self.admin = AdminPage(self.ctx)
            self.pages.append(self.admin)
        self.stack = QStackedWidget()
        for p in self.pages:
            self.stack.addWidget(p)

        # sidebar
        side = QVBoxLayout()
        side.setSpacing(10)
        side.addSpacing(8)
        self.nav: List[QToolButton] = []
        for idx, (icon, _cap, tip) in enumerate(NAV):
            b = self._nav_button(icon, tip)
            b.setCheckable(True)
            b.clicked.connect(lambda _c=False, i=idx: self.go(i))
            self.nav.append(b)
            side.addWidget(b, 0, Qt.AlignmentFlag.AlignHCenter)
        side.addStretch()
        out = self._nav_button("logout", "Sign out")
        out.clicked.connect(self.sign_out)
        side.addWidget(out, 0, Qt.AlignmentFlag.AlignHCenter)
        sidebar = QWidget()
        sidebar.setLayout(side)
        sidebar.setFixedWidth(72)

        # top bar
        self.logo = QLabel("LO\nGO")  # fallback if app.png is missing
        self.logo.setObjectName("Logo")
        self.logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.logo.setFixedSize(64, 56)
        logo_pm = QPixmap(resource_path("assets/icons/app.png"))
        if not logo_pm.isNull():
            self.logo.setPixmap(
                logo_pm.scaled(
                    48,
                    48,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
            self.logo.setStyleSheet("background: transparent;")
        self.title = QLabel("DASHBOARD")
        self.title.setObjectName("PageTitle")
        font = self.title.font()
        font.setLetterSpacing(font.SpacingType.AbsoluteSpacing, 4)
        self.title.setFont(font)
        self.search = QLineEdit()
        self.search.setPlaceholderText("search items...")
        self.search.addAction(
            make_icon("search", "#6A6058"),
            QLineEdit.ActionPosition.LeadingPosition,
        )
        self.completer_model = QStringListModel()
        completer = QCompleter(self.completer_model, self)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        completer.setCompletionMode(
            QCompleter.CompletionMode.UnfilteredPopupCompletion
        )
        self.search.setCompleter(completer)
        self.search.textEdited.connect(self._on_search)
        completer.activated.connect(self._on_search)
        self.search_btn = self._round_button("search", "Search items")
        self.search_btn.clicked.connect(
            lambda: (self.go(1), self._focus_search())
        )
        self.bell = self._round_button("bell", "")
        self.bell.setToolButtonStyle(
            Qt.ToolButtonStyle.ToolButtonTextBesideIcon
        )
        self.bell.clicked.connect(self.show_overdue)
        self.chip = QToolButton()
        self.chip.setObjectName("Chip")
        self.chip.setIconSize(QSize(18, 18))
        self.chip.setToolButtonStyle(
            Qt.ToolButtonStyle.ToolButtonTextBesideIcon
        )
        self.chip.setToolTip("Your profile")
        self.chip.setCursor(Qt.CursorShape.PointingHandCursor)
        self.chip.clicked.connect(lambda: self.go(PROFILE))
        top = QHBoxLayout()
        top.setSpacing(14)
        top.addWidget(self.logo)
        top.addWidget(self.title)
        top.addWidget(self.search, 1)
        top.addStretch(1)
        top.addWidget(self.search_btn)
        top.addWidget(self.bell)
        top.addWidget(self.chip)

        content = QFrame()
        content.setObjectName("Content")
        c_lay = QVBoxLayout(content)
        c_lay.setContentsMargins(20, 16, 20, 16)
        c_lay.addLayout(top)
        c_lay.addWidget(self.stack, 1)
        root = QWidget()
        root.setObjectName("Root")
        r_lay = QHBoxLayout(root)
        r_lay.setContentsMargins(12, 12, 12, 12)
        r_lay.addWidget(sidebar)
        r_lay.addWidget(content, 1)
        self.setCentralWidget(root)

        QShortcut(QKeySequence("Ctrl+Z"), self, activated=self.returns.undo)
        QShortcut(QKeySequence("Ctrl+F"), self, activated=self._focus_search)
        self.update_user()
        self._apply_icons()
        self.go(0)
        self._update_bell()
        if self.auto_overdue:
            QTimer.singleShot(400, lambda: self.show_overdue(only_if_any=True))

    # small builders
    def _nav_button(self, icon: str, tip: str) -> QToolButton:
        b = QToolButton()
        b.setObjectName("Nav")
        b.setIcon(make_icon(icon, NAV_ICON))
        b.setIconSize(QSize(30, 30))
        b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        b.setFixedSize(58, 62)
        b.setToolTip(tip)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        return b

    def _round_button(self, icon: str, tip: str) -> QToolButton:
        b = QToolButton()
        b.setObjectName("Round")
        b.setIcon(make_icon(icon, "#7B4A58"))
        b.setToolTip(tip)
        b.setFixedHeight(32)
        b.setMinimumWidth(32)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        return b

    # navigation/refresh
    def go(self, index: int) -> None:
        """Show a page and update the sidebar and top bar.
        Time: O(1).
        """
        self.stack.setCurrentIndex(index)
        for i, b in enumerate(self.nav):
            b.setChecked(i == index)
            b.setText(NAV[i][1] if i == index else "")
        dashboard, listing = index == 0, 1 <= index <= 4
        self.logo.setVisible(dashboard)
        self.title.setVisible(dashboard)
        self.search_btn.setVisible(dashboard)
        self.search.setVisible(listing)
        if listing:
            page = self.pages[index]
            if hasattr(page, "set_query"):
                page.set_query(self.search.text())
        elif index in (PROFILE,) and hasattr(self.pages[index], "refresh"):
            self.pages[index].refresh()

    def _focus_search(self) -> None:
        if not self.search.isVisible():
            self.go(1)
        self.search.setFocus()
        self.search.selectAll()

    def _on_search(self, text: str) -> None:
        self.completer_model.setStringList(
            self.ctx.items.suggest(text)
        )  # trie
        page = self.stack.currentWidget()
        if hasattr(page, "set_query"):
            page.set_query(text)

    def open_borrow(self, item_id: str = "") -> None:
        """Open the borrow form (optionally for one item). Time: O(1)."""
        self.go(3)
        BorrowDialog(self.ctx, item_id, self).exec()
        self.refresh_all()

    def refresh_all(self) -> None:
        """Re-read every page after data changed. Time: O(n log n)."""
        self.home.refresh()
        self.browse.reload_categories()
        self.waitlist.refresh()
        self.borrow.refresh()
        self.returns.refresh()
        self._update_bell()

    def reload_all(self) -> None:
        """Reload memory after restore, then refresh.
        Time: O(n log n).
        """
        self.ctx.items.load_all()
        self.ctx.borrows.reload()
        self.refresh_all()

    def update_user(self) -> None:
        """Refresh name/photo labels after the profile changed. Time: O(1)."""
        u = self.ctx.user
        self.chip.setText((u.full_name or u.username).upper())
        self.home.refresh()
        self.profile.refresh()

    def _update_bell(self) -> None:
        n = sum(1 for _d, b in self.ctx.borrows.overdue() if self.ctx.owns(b))
        if n:
            self.bell.setToolButtonStyle(
                Qt.ToolButtonStyle.ToolButtonTextBesideIcon
            )
            self.bell.setText(f" {n}")
            self.bell.setMinimumWidth(52)
        else:
            self.bell.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
            self.bell.setText("")
            self.bell.setMinimumWidth(32)
            self.bell.setMaximumWidth(32)
        if n:
            self.bell.setMaximumWidth(120)
        self.bell.setToolTip(
            f"{n} overdue loan(s)" if n else "Nothing overdue"
        )

    def show_overdue(self, only_if_any: bool = False) -> None:
        """Show overdue dashboard on launch or on demand.
        Time: O(L).
        """
        if only_if_any and not any(
            self.ctx.owns(b) for _d, b in self.ctx.borrows.overdue()
        ):
            return
        OverdueDialog(self.ctx, self).exec()

    def _apply_icons(self) -> None:
        """Recolour top-bar icons for the current theme. Time: O(1)."""
        pal = theme.palette()
        self.bell.setIcon(make_icon("bell", pal["accent"]))
        self.search_btn.setIcon(make_icon("search", pal["accent"]))
        self.chip.setIcon(make_icon("user", pal["text"]))
        for act in self.search.actions():
            act.setIcon(make_icon("search", pal["muted"]))

    def toggle_dark(self) -> None:
        """Switch light/dark mode and save the choice. Time: O(1)."""
        theme.set_dark(not theme.is_dark())
        self._apply_icons()
        self.profile.refresh()
        self.home.refresh()

    def sign_out(self) -> None:
        """Close this session and return to sign-in.
        Time: O(1).
        """
        self.signed_out = True
        self.close()

    def closeEvent(self, event) -> None:
        audit.audit("LOGOUT")
        super().closeEvent(event)
        QTimer.singleShot(0, QApplication.quit)
