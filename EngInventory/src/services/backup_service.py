"""Backup / restore: zip of a consistent DB snapshot + image folders."""

from __future__ import annotations

import logging
import os
import shutil
import sqlite3
import tempfile
import zipfile
from datetime import datetime
from typing import Optional

from src.db.db_manager import Database
from src.paths import backups_dir, images_dir, thumbnails_dir
from src.services import audit

log = logging.getLogger(__name__)
_DB_NAME = "inventory.db"
_FOLDERS = (("images", images_dir), ("thumbnails", thumbnails_dir))


class BackupService:
    """Create and restore backup archives."""

    def __init__(self, db: Database) -> None:
        """Time: O(1)."""
        self._db = db

    @staticmethod
    def default_path() -> str:
        """Timestamped file inside the backups folder. Time: O(1)."""
        stamp = datetime.now().strftime("%m-%d-%Y_%H%M%S")
        return os.path.join(backups_dir(), f"stox_backup_{stamp}.zip")

    def create_backup(self, dest: Optional[str] = None) -> str:
        """Zip the database and image folders; returns the zip path.

        Time: O(N + total image bytes).
        """
        dest = dest or self.default_path()
        with tempfile.TemporaryDirectory() as tmp:
            snapshot = os.path.join(tmp, _DB_NAME)
            self._db.backup_to(snapshot)
            with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.write(snapshot, _DB_NAME)
                for arc, folder in _FOLDERS:
                    for name in sorted(os.listdir(folder())):
                        archive.write(
                            os.path.join(folder(), name), f"{arc}/{name}"
                        )
        audit.audit("BACKUP", "backup", os.path.basename(dest), dest)
        return dest

    def restore(self, archive_path: str) -> None:
        """Replace the live database and images with a backup's contents.

        ValueError for an invalid archive. Time: O(N + total image bytes).
        """
        if not zipfile.is_zipfile(archive_path):
            raise ValueError("That file is not a valid backup archive.")
        with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(
            archive_path
        ) as archive:
            names = archive.namelist()
            if _DB_NAME not in names:
                raise ValueError("Backup does not contain inventory.db.")
            extracted = {"images": [], "thumbnails": []}
            db_copy = os.path.join(tmp, _DB_NAME)
            for info in archive.infolist():
                parts = info.filename.replace("\\", "/").split("/")
                if info.is_dir() or ".." in parts:
                    continue
                if info.filename == _DB_NAME:
                    with archive.open(info) as src, open(db_copy, "wb") as dst:
                        shutil.copyfileobj(src, dst)
                elif len(parts) == 2 and parts[0] in extracted and parts[1]:
                    target = os.path.join(tmp, parts[0], parts[1])
                    os.makedirs(os.path.dirname(target), exist_ok=True)
                    with archive.open(info) as src, open(target, "wb") as dst:
                        shutil.copyfileobj(src, dst)
                    extracted[parts[0]].append(parts[1])
            try:
                check = sqlite3.connect(db_copy)
                check.execute("SELECT COUNT(*) FROM items").fetchone()
                check.close()
            except sqlite3.Error:
                raise ValueError(
                    "The database inside the backup is damaged."
                ) from None

            live_path = self._db.path
            self._db.close()
            for suffix in ("-wal", "-shm"):
                try:
                    os.remove(live_path + suffix)
                except FileNotFoundError:
                    pass
            shutil.copyfile(db_copy, live_path)
            for arc, folder in _FOLDERS:
                for name in os.listdir(folder()):
                    os.remove(os.path.join(folder(), name))
                for name in extracted[arc]:
                    shutil.copyfile(
                        os.path.join(tmp, arc, name),
                        os.path.join(folder(), name),
                    )
        self._db.reopen()
        audit.audit(
            "RESTORE", "backup", os.path.basename(archive_path), archive_path
        )
