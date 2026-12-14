"""Shared state handed to every page and dialog."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from src.models.borrow import Borrow
from src.models.user import User
from src.services.auth_service import AuthService
from src.services.backup_service import BackupService
from src.services.borrow_service import BorrowService
from src.services.item_service import ItemService
from src.services.report_service import ReportService


def _noop(*_args) -> None:
    return None


@dataclass
class AppContext:
    items: ItemService
    borrows: BorrowService
    reports: ReportService
    backups: BackupService
    auth: AuthService
    user: User
    refresh_all: Callable[[], None] = _noop  # set by MainWindow
    reload_all: Callable[[], None] = _noop  # after a restore
    open_borrow: Callable[[str], None] = _noop  # move to Borrow page
    show_overdue: Callable[[], None] = _noop
    toggle_dark: Callable[[], None] = _noop
    sign_out: Callable[[], None] = _noop
    open_admin: Callable[[], None] = _noop
    update_user: Callable[[], None] = _noop  # after the profile changed
    profile: object = None  # ProfileService

    @property
    def is_admin(self) -> bool:
        return self.user.is_admin

    @property
    def actor(self) -> str:
        return self.user.username

    def owns(self, loan: Borrow) -> bool:
        """Admins see every loan; others only their own.
        Time: O(1).
        """
        return self.owns_borrower(loan.borrower)

    def owns_borrower(self, borrower: str) -> bool:
        """Same rule for a plain 'Name (ID)' string.
        Time: O(1).
        """
        if self.is_admin:
            return True
        ident = self.user.id_number
        if ident:
            return borrower.endswith(f"({ident})")
        return borrower.startswith(self.user.full_name or self.user.username)

    def item_name(self, item_id: str) -> str:
        """Display name for an item id.
        Time: O(1) average.
        """
        item: Optional[object] = self.items.get(item_id)
        if item is not None:
            return item.name  # type: ignore[attr-defined]
        return item_id
