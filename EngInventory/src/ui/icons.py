"""Vector icons drawn with QPainter."""

from __future__ import annotations

from typing import Callable, Dict

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap


def _poly(p: QPainter, *pts) -> None:
    p.drawPolyline([QPointF(x, y) for x, y in pts])


def _home(p):
    _poly(p, (8, 32), (32, 10), (56, 32))
    _poly(p, (14, 28), (14, 54), (50, 54), (50, 28))
    _poly(p, (26, 54), (26, 40), (38, 40), (38, 54))


def _folder(p):
    p.drawRoundedRect(QRectF(8, 18, 48, 36), 5, 5)
    _poly(p, (8, 18), (8, 12), (24, 12), (28, 18))


def _download(p):
    p.drawRoundedRect(QRectF(10, 10, 44, 44), 6, 6)
    _poly(p, (32, 18), (32, 40))
    _poly(p, (23, 32), (32, 41), (41, 32))


def _clipboard(p):
    p.drawRoundedRect(QRectF(14, 12, 36, 44), 5, 5)
    p.drawRoundedRect(QRectF(24, 6, 16, 10), 3, 3)
    for y in (28, 38, 48):
        _poly(p, (22, y), (42, y))


def _cycle(p):
    p.drawArc(QRectF(12, 12, 40, 40), 30 * 16, 140 * 16)
    p.drawArc(QRectF(12, 12, 40, 40), 210 * 16, 140 * 16)
    _poly(p, (12, 20), (12, 29), (21, 27))
    _poly(p, (52, 44), (52, 35), (43, 37))
    p.drawRoundedRect(QRectF(26, 26, 12, 12), 3, 3)


def _logout(p):
    _poly(p, (28, 10), (10, 10), (10, 54), (28, 54))
    _poly(p, (54, 32), (22, 32))
    _poly(p, (32, 22), (22, 32), (32, 42))


def _search(p):
    p.drawEllipse(QRectF(10, 10, 30, 30))
    _poly(p, (35, 35), (54, 54))


def _bell(p):
    p.drawArc(QRectF(16, 10, 32, 34), 0, 180 * 16)
    _poly(p, (16, 27), (16, 44))
    _poly(p, (48, 27), (48, 44))
    _poly(p, (10, 46), (54, 46))
    p.drawArc(QRectF(26, 46, 12, 10), 180 * 16, 180 * 16)


def _user(p):
    p.drawEllipse(QRectF(21, 8, 22, 22))
    p.drawArc(QRectF(10, 34, 44, 40), 0, 180 * 16)


def _plus(p):
    _poly(p, (32, 12), (32, 52))
    _poly(p, (12, 32), (52, 32))


def _borrow(p):  # hand + wrench
    p.drawEllipse(QRectF(38, 6, 16, 16))
    _poly(p, (42, 20), (22, 40))
    _poly(p, (6, 44), (18, 38), (34, 44), (52, 40))
    _poly(p, (6, 52), (30, 58), (58, 46))


def _return(p):  # circular arrows with crossed tools
    p.drawArc(QRectF(8, 8, 48, 48), 30 * 16, 140 * 16)
    p.drawArc(QRectF(8, 8, 48, 48), 210 * 16, 140 * 16)
    _poly(p, (8, 18), (8, 28), (18, 26))
    _poly(p, (56, 46), (56, 36), (46, 38))
    _poly(p, (24, 24), (40, 40))
    _poly(p, (40, 24), (24, 40))


def _photo(p):
    p.drawRoundedRect(QRectF(6, 14, 44, 38), 5, 5)
    _poly(p, (10, 46), (22, 32), (30, 40), (38, 28), (46, 40))
    p.drawEllipse(QRectF(16, 20, 8, 8))
    _poly(p, (52, 4), (52, 18))
    _poly(p, (45, 11), (59, 11))


_DRAW: Dict[str, Callable[[QPainter], None]] = {
    "home": _home,
    "folder": _folder,
    "download": _download,
    "clipboard": _clipboard,
    "cycle": _cycle,
    "logout": _logout,
    "search": _search,
    "borrow": _borrow,
    "return": _return,
    "photo": _photo,
    "bell": _bell,
    "user": _user,
    "plus": _plus,
}


def make_icon(name: str, color: str = "#F4ECD8", size: int = 64) -> QIcon:
    """Draw the named icon in `color`.
    Time: O(1).
    """
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor(color), 4.5)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    _DRAW[name](p)
    p.end()
    return QIcon(pm)
