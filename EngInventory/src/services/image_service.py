"""Image handling: validate, copy to the data folder,
and make thumbnails.
"""

from __future__ import annotations

import logging
import os
import secrets
import shutil

from PIL import Image, UnidentifiedImageError

from src.paths import images_dir, thumbnails_dir

log = logging.getLogger(__name__)

MAX_BYTES = 2 * 1024 * 1024
THUMB_SIZE = (96, 96)
_FORMATS = {"JPEG": ".jpg", "PNG": ".png"}


class ImageService:
    """Store item photos as {ItemID}_{random8}.{ext}.
    The database keeps only the filename.
    """

    def validate(self, source: str) -> str:
        """Return the extension or raise ValueError.
        Time: O(size).
        """
        if not os.path.isfile(source):
            raise ValueError("Image file not found.")
        if os.path.getsize(source) > MAX_BYTES:
            raise ValueError("Image must be 2 MB or smaller.")
        try:
            with Image.open(source) as img:
                fmt = img.format or ""
                img.verify()
        except (UnidentifiedImageError, OSError):
            raise ValueError("File is not a valid JPG or PNG image.") from None
        if fmt not in _FORMATS:
            raise ValueError("Only JPG and PNG images are allowed.")
        return _FORMATS[fmt]

    def save_image(self, item_id: str, source: str) -> str:
        """Copy source into images/, write thumbnail, return the new filename.
        Time: O(size).
        """
        ext = self.validate(source)
        filename = f"{item_id}_{secrets.token_hex(4)}{ext}"
        shutil.copyfile(source, self.image_path(filename))
        try:
            with Image.open(source) as img:
                img = img.convert("RGBA" if ext == ".png" else "RGB")
                img.thumbnail(THUMB_SIZE)
                img.save(self.thumbnail_path(filename))
        except OSError:
            self.delete_image(filename)
            raise ValueError(
                "Could not create a thumbnail for that image."
            ) from None
        return filename

    def delete_image(self, filename: str) -> None:
        """Remove the image and its thumbnail if present.
        Time: O(1).
        """
        for path in (self.image_path(filename), self.thumbnail_path(filename)):
            try:
                os.remove(path)
            except FileNotFoundError:
                pass
            except OSError:
                log.exception("Could not delete %s", path)

    @staticmethod
    def image_path(filename: str) -> str:
        """Full path of a stored image.
        Time: O(1).
        """
        return os.path.join(images_dir(), os.path.basename(filename))

    @staticmethod
    def thumbnail_path(filename: str) -> str:
        """Full path of a stored thumbnail.
        Time: O(1).
        """
        return os.path.join(thumbnails_dir(), os.path.basename(filename))
