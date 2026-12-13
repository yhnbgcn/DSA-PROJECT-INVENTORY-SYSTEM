import logging
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QIcon  # noqa: E402
from PySide6.QtWidgets import QApplication, QDialog, QLabel  # noqa: E402
from PySide6.QtWidgets import QMainWindow, QMessageBox  # noqa: E402

from src.db.db_manager import Database  # noqa: E402
from src.paths import resource_path  # noqa: E402
from src.services import audit  # noqa: E402
from src.services.auth_service import AuthService  # noqa: E402
from src.services.backup_service import BackupService  # noqa: E402
from src.services.image_service import ImageService  # noqa: E402
from src.services.instance_lock import InstanceLock  # noqa: E402
from src.services.item_service import ItemService  # noqa: E402
from src.services.borrow_service import BorrowService  # noqa: E402
from src.services.logging_setup import setup_logging  # noqa: E402
from src.services.report_service import ReportService  # noqa: E402
from src.ui.login_dialog import LoginDialog  # noqa: E402
from src.ui.main_window import MainWindow  # noqa: E402

log = logging.getLogger(__name__)


def unfinished_part(tb) -> str:
    for frame in reversed(traceback.extract_tb(tb)):
        path = frame.filename.replace("\\", "/")
        if "/src/dsa/" in path:
            return f"{path.rsplit('/', 1)[-1]}   ({frame.name})"
    return "a module in src/dsa/"


def explain_stub(tb) -> str:
    return (
        "A data structure in src/dsa/ is not written yet:\n\n"
        f"    {unfinished_part(tb)}\n\n"
        "Write it (see the hints inside that file), then run again."
    )


def excepthook(exc_type, exc, tb) -> None:
    """Friendly message for stubs; log everything else."""
    if issubclass(exc_type, NotImplementedError):
        QMessageBox.information(None, "Not written yet", explain_stub(tb))
        return
    log.error("Unhandled error", exc_info=(exc_type, exc, tb))
    sys.__excepthook__(exc_type, exc, tb)


def build_services(db: Database):
    images = ImageService()
    items = ItemService(db, images)
    items.load_all()
    borrows = BorrowService(db, items)
    reports = ReportService(db, items)
    backups = BackupService(db)
    return items, borrows, reports, backups


def placeholder_window() -> QMainWindow:
    window = QMainWindow()
    window.setWindowTitle("stox.")
    window.resize(900, 600)
    label = QLabel(
        "Waiting for the data structures in src/dsa/ to be written.\n\n"
        "The app will appear here once they work."
    )
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    window.setCentralWidget(label)
    return window


def reset_admin() -> int:
    """Recovery: python src/main.py --reset-admin  ->  admin / admin123."""
    from src.paths import db_path

    db = Database()
    try:
        AuthService(db).reset_account("admin", "admin123")
        users = [f"{u}" for u in _usernames(db)]
    finally:
        db.close()
    sys.stdout.write(
        f"Database: {db_path()}\n"
        "Account 'admin' now has password 'admin123'.\n"
        f"Accounts in this database: {', '.join(users)}\n"
    )
    return 0


def _usernames(db: Database):
    return [
        r["username"]
        for r in db._conn_or_raise().execute(
            "SELECT username FROM users ORDER BY user_id"
        )
    ]


def main() -> int:
    if "--selftest" in sys.argv:
        from selftest import run

        return run()
    if "--reset-admin" in sys.argv:
        return reset_admin()

    setup_logging()
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(resource_path("assets/icons/app.png")))
    sys.excepthook = excepthook

    lock = InstanceLock()
    if not lock.acquire():
        QMessageBox.warning(None, "stox.", "stox. is already running.")
        return 0
    db = None
    try:
        Database.ensure_folders()
        db = Database()
        audit.bind(db)
        db.seed_sample_items()  # first run only
        auth = AuthService(db)
        auth.ensure_default_users()  # first run only
        try:
            items, borrows, reports, backups = build_services(db)
        except NotImplementedError as err:
            QMessageBox.information(
                None, "Not written yet", explain_stub(err.__traceback__)
            )
            window = placeholder_window()
        else:
            app.setQuitOnLastWindowClosed(False)  # decide when to exit
            while True:  # sign in => work => sign out => repeat
                login = LoginDialog(auth)
                if login.exec() != QDialog.DialogCode.Accepted:
                    return 0  # exit confirmed
                audit.set_user(login.user.username)
                audit.audit("login")
                window = MainWindow(
                    items, borrows, reports, backups, auth, login.user
                )
                window.show()
                app.exec()  # returns when the window closes
                signed_out = window.signed_out
                window.deleteLater()
                if not signed_out:  # quit the app
                    return 0
        window.show()
        return app.exec()
    finally:
        if db is not None:
            db.close()
        lock.release()


if __name__ == "__main__":
    sys.exit(main())
