"""Authentication using PBKDF2-HMAC-SHA256 and per-user salts (F11)."""

from __future__ import annotations

import hashlib
import hmac
import logging
import re
import secrets
import sqlite3
from typing import Optional

from src.db.db_manager import Database
from src.models.user import User

log = logging.getLogger(__name__)

ITERATIONS = 200_000
SELF_REGISTER_ROLES = ("Student", "Faculty")
STUDENT_ID_PATTERN = re.compile(r"^\d+-[1-4]-\d+$")


def validate_student_id(id_number: str) -> str:
    """Validate and normalize a YR-YRLEVEL-STUDENTNUMBER ID."""
    id_number = id_number.strip()
    if not STUDENT_ID_PATTERN.fullmatch(id_number):
        raise ValueError(
            "Student ID must use YR-YRLEVEL-STUDENTNUMBER "
            "(for example, 2024-1-12345)."
        )
    return id_number


DEFAULT_USERS = (
    ("admin", "admin123", "Admin", "Administrator", "ADMIN-0001"),
    ("student", "student123", "Student", "Demo Student", "2024-0001"),
    ("faculty", "faculty123", "Faculty", "Demo Faculty", "F-0001"),
)


def hash_password(password: str, salt_hex: str) -> str:
    """PBKDF2-HMAC-SHA256 digest as hex. 
    Time: O(iterations).
    """
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), ITERATIONS
    ).hex()


def _check_password_rules(password: str) -> None:
    if len(password) < 6:
        raise ValueError("Password must be at least 6 characters.")


class AuthService:
    """Create users, verify logins, change passwords."""

    def __init__(self, db: Database) -> None:
        """Time: O(1)."""
        self._db = db

    @property
    def db(self) -> Database:
        """The underlying database. Time: O(1)."""
        return self._db

    def ensure_default_users(self) -> None:
        """First run only: create demo admin/student/faculty accounts.

        Time: O(1) (3 hashes).
        """
        if self._db.count_users() > 0:
            return
        for username, password, role, name, ident in DEFAULT_USERS:
            self._create(username, password, role, name, ident)
        log.info("Created default users.")

    def _create(
        self,
        username: str,
        password: str,
        role: str,
        full_name: str,
        id_number: str,
    ) -> User:
        salt = secrets.token_hex(16)
        self._db.insert_user(
            username,
            role,
            hash_password(password, salt),
            salt,
            full_name,
            id_number,
        )
        user = self._db.get_user(username)
        assert user is not None
        return user

    def reset_account(
        self,
        username: str,
        password: str,
        role: str = "Admin",
        full_name: str = "Administrator",
        id_number: str = "ADMIN-0001",
    ) -> None:
        """Create the account or overwrite its password (recovery).

        Time: O(iterations).
        """
        _check_password_rules(password)
        if self._db.get_user(username) is None:
            self._create(username, password, role, full_name, id_number)
            return
        salt = secrets.token_hex(16)
        self._db.update_password(username, hash_password(password, salt), salt)

    def authenticate(self, username: str, password: str) -> Optional[User]:
        """User if credentials are right, else None. Time: O(iterations)."""
        user = self._db.get_user(username.strip())
        candidate = hash_password(password, user.salt) if user else ""
        if user is None or not hmac.compare_digest(
            candidate, user.password_hash
        ):
            log.warning("Failed login for '%s'.", username)
            return None
        return user

    def register(
        self,
        username: str,
        password: str,
        full_name: str,
        id_number: str,
        role: str,
    ) -> User:
        """Self-registration for Student/Faculty. ValueError on bad input.

        Time: O(iterations).
        """
        username, full_name, id_number = (
            username.strip(),
            full_name.strip(),
            id_number.strip(),
        )
        if len(username) < 3:
            raise ValueError("Username must be at least 3 characters.")
        if not full_name:
            raise ValueError("Full name is required.")
        if not id_number:
            raise ValueError("ID number is required.")
        if role not in SELF_REGISTER_ROLES:
            raise ValueError("Role must be Student or Faculty.")
        _check_password_rules(password)
        if self._db.get_user(username) is not None:
            raise ValueError("That username is already taken.")
        if role == "Student":
            id_number = validate_student_id(id_number)
        try:
            return self._create(username, password, role, full_name, id_number)
        except sqlite3.IntegrityError as err:
            if "UNIQUE" in str(err).upper():
                raise ValueError("That username is already taken.") from None
            log.exception("Could not create user")
            raise ValueError(
                f"Database rejected the new account ({err}). "
                "Your inventory.db is from an older version - "
                "delete the EngInventory data folder "
                "in %LOCALAPPDATA% to start fresh."
            ) from None

    def change_password(self, username: str, old: str, new: str) -> None:
        """Change a password after verifying the old one.
        Time: O(iterations).
        """
        if self.authenticate(username, old) is None:
            raise ValueError("Current password is incorrect.")
        _check_password_rules(new)
        salt = secrets.token_hex(16)
        self._db.update_password(username, hash_password(new, salt), salt)
