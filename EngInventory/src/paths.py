import os
import sys

APP_NAME = "EngInventory"


def user_data_dir() -> str:
    """Create and return the per-user data folder."""
    override = os.environ.get("ENGINVENTORY_DATA_DIR")
    if override:
        path = override
    else:
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        path = os.path.join(base, APP_NAME)
    os.makedirs(path, exist_ok=True)
    return path


def _sub(name: str) -> str:
    path = os.path.join(user_data_dir(), name)
    os.makedirs(path, exist_ok=True)
    return path


def images_dir() -> str:
    return _sub("images")


def thumbnails_dir() -> str:
    return _sub("thumbnails")


def logs_dir() -> str:
    return _sub("logs")


def backups_dir() -> str:
    return _sub("backups")


def db_path() -> str:
    return os.path.join(user_data_dir(), "inventory.db")


def resource_path(relative: str) -> str:
    """Absolute path to a bundled file, relative to the project root."""
    frozen_base = getattr(sys, "_MEIPASS", None)
    if frozen_base is not None:
        base = frozen_base
    else:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative)
