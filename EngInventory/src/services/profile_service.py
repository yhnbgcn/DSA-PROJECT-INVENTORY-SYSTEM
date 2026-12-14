"""Profile page logic: editable details and profile photo."""

from __future__ import annotations

import re
from datetime import date, datetime

from src.db.db_manager import Database
from src.models.user import User
from src.services import audit
from src.services.image_service import ImageService

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PHONE = re.compile(r"^[0-9+()\-\s]{0,24}$")


def birthdate_to_text(iso: str) -> str:
    """'2000-01-31' -> '01/31/2000' ('' stays '').
    Time: O(1).
    """
    try:
        d = date.fromisoformat(iso)
    except ValueError:
        return ""
    return f"{d.month:02d}/{d.day:02d}/{d.year}"


class ProfileService:
    """Validate and save the signed-in user's profile."""

    def __init__(self, db: Database, images: ImageService) -> None:
        """Time: O(1)."""
        self._db = db
        self._images = images

    def update(
        self,
        user: User,
        full_name: str,
        email: str,
        birthdate_text: str,
        city: str,
        contact: str,
    ) -> None:
        """Validate and save; ValueError with a clear message.
        Time: O(1).
        """
        full_name, email = full_name.strip(), email.strip()
        city, contact = city.strip(), contact.strip()
        if not full_name:
            raise ValueError("Name is required.")
        if email and not _EMAIL.match(email):
            raise ValueError("Enter a valid email address.")
        if not _PHONE.match(contact):
            raise ValueError(
                "Contact number may only use digits, +, -, ( ) and spaces."
            )
        iso = ""
        text = birthdate_text.strip()
        if text:
            try:
                born = datetime.strptime(text, "%m/%d/%Y").date()
            except ValueError:
                raise ValueError("Date of birth must be mm/dd/yyyy.") from None
            if born >= date.today():
                raise ValueError("Date of birth must be in the past.")
            iso = born.isoformat()
        self._db.update_profile(
            user.username, full_name, email, iso, city, contact
        )
        user.full_name, user.email, user.birthdate = full_name, email, iso
        user.city, user.contact = city, contact
        audit.audit("UPDATE", "user", user.username, "profile updated")

    def set_photo(self, user: User, source: str) -> None:
        """Replace the profile photo (JPG/PNG <= 2 MB).
        Time: O(size).
        """
        new_name = self._images.save_image(f"U{user.user_id}", source)
        old = user.photo_filename
        self._db.set_user_photo(user.username, new_name)
        user.photo_filename = new_name
        if old:
            self._images.delete_image(old)

    def delete_photo(self, user: User) -> None:
        """Remove the profile photo.
        Time: O(1).
        """
        if user.photo_filename:
            self._images.delete_image(user.photo_filename)
        self._db.set_user_photo(user.username, "")
        user.photo_filename = ""
