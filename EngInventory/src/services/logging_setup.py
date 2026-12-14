"""Log to %LOCALAPPDATA%/EngInventory/logs/app.log."""

from __future__ import annotations

import logging
import os

from src.paths import logs_dir

_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"


def setup_logging() -> None:
    """Attach one file handler to the root logger.
    Time: O(1).
    """
    log_file = os.path.abspath(os.path.join(logs_dir(), "app.log"))
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    for handler in root.handlers:
        if (
            isinstance(handler, logging.FileHandler)
            and handler.baseFilename == log_file
        ):
            return
    handler = logging.FileHandler(log_file, encoding="utf-8")
    handler.setFormatter(logging.Formatter(_FORMAT))
    root.addHandler(handler)
