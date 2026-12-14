"""Tiny audit facade for who did what.
Writes to app.log and, if bound, audit_logs.
"""

from __future__ import annotations

import logging
import sqlite3
from typing import Optional

from src.db.db_manager import Database

log = logging.getLogger("EngInventory.Audit")
_user: str = "system"
_db: Optional[Database] = None


def bind(db: Database) -> None:
    """Remember the database used for audit rows. Time: O(1)."""
    global _db
    _db = db


def set_user(username: str) -> None:
    """Set the acting user for later events. Time: O(1)."""
    global _user
    _user = username


def current_user() -> str:
    """Name of the acting user. Time: O(1)."""
    return _user


def audit(
    action: str,
    target_type: str = "app",
    target_id: str = "",
    details: str = "",
) -> None:
    """Record an event. Never raises. Time: O(1)."""
    action = action.upper()
    try:
        if _db is not None:
            _db.write_audit_log(_user, action, target_type, target_id, details)
            return
    except (sqlite3.Error, RuntimeError):
        log.warning("audit_logs insert failed for %s", action)
    log.info(
        "AUDIT | user=%s | action=%s | %s:%s | %s",
        _user,
        action,
        target_type,
        target_id,
        details,
    )
