"""Single-instance guard using an OS file lock in the data folder."""

from __future__ import annotations

import os
from typing import Optional, TextIO

from src.paths import user_data_dir


class InstanceLock:
    """acquire() is False if another copy of the app already holds the lock."""

    def __init__(self, name: str = "app.lock") -> None:
        """Time: O(1)."""
        self._path = os.path.join(user_data_dir(), name)
        self._fh: Optional[TextIO] = None

    def acquire(self) -> bool:
        """Try to take the lock.
        Time: O(1).
        """
        fh = open(self._path, "a+")
        try:
            if os.name == "nt":
                import msvcrt

                if os.path.getsize(self._path) == 0:
                    fh.write("0")
                    fh.flush()
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            fh.close()
            return False
        self._fh = fh
        return True

    def release(self) -> None:
        """Give the lock back.
        Time: O(1).
        """
        if self._fh is None:
            return
        try:
            if os.name == "nt":
                import msvcrt

                self._fh.seek(0)
                msvcrt.locking(self._fh.fileno(), msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
        self._fh.close()
        self._fh = None
