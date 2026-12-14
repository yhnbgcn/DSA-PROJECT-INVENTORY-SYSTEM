"""Colours and Qt style sheet.

Light uses the mockup palette; dark is the bonus dark mode.
"""

from __future__ import annotations

import re
from typing import Dict, Optional

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

LIGHT: Dict[str, str] = dict(
    sidebar="#7a4854",
    navhi="#C9D1DB",
    bg="#F4ECD8",
    card="#C9D1DB",
    header="#E9DFC6",
    row="#CFE4FB",
    row_alt="#E8F2FC",
    text="#1E1B18",
    accent="#7a4854",
    onaccent="#FFFFFF",
    field="#D9D9D9",
    muted="#6A6058",
    ok="#3E7C4F",
    danger="#7a4854",
    logo="#D9D9D9",
    logotext="#1E1B18",
    homerow="#EADFC5",
    homerow_alt="#F1E8D2",
)
DARK: Dict[str, str] = dict(
    sidebar="#2A1D22",
    navhi="#4A3A41",
    bg="#1F1C1E",
    card="#33373E",
    header="#3B3338",
    row="#2D3947",
    row_alt="#344353",
    text="#EDE6DC",
    accent="#B97A8C",
    onaccent="#1A1214",
    field="#43464C",
    muted="#A99F95",
    ok="#7CC495",
    danger="#F2877F",
    logo="#3B3338",
    logotext="#EDE6DC",
    homerow="#2C2729",
    homerow_alt="#352F32",
)

_TEMPLATE = """
* {
    font-family: "Georgia", "Times New Roman", serif;
    font-size: 13px;
    color: @text;
}
QWidget#Root { background: @sidebar; }
QFrame#Content { background: @bg; border-radius: 26px; }
QDialog, QMessageBox, QInputDialog { background: @bg; }
QLabel { background: transparent; }
QLabel#Logo { background: @logo; color: @logotext; border-radius: 12px;
              font-size: 15px; font-weight: bold; }
QLabel#Title { font-size: 20px; font-weight: bold; }
QLabel#Muted { color: @muted; }
QLabel#Error { color: @danger; font-weight: bold; }
QToolButton#Nav {
    border: none; border-radius: 28px; padding: 6px;
    background: transparent; font-size: 8px;
    font-weight: bold; color: @sidebar;
}
QToolButton#Nav:hover { background: rgba(255,255,255,40); }
QToolButton#Nav:checked { background: @navhi; }
QToolButton#Round {
    background: @field; border: 1px solid @field;
    border-radius: 16px; padding: 5px 9px;
}
QToolButton#Chip {
    background: @field; border: 1px solid @field;
    border-radius: 16px; padding: 5px 14px;
    font-weight: bold;
}
QToolButton#Chip::menu-indicator { image: none; }
QFrame#Card {
    background: @card; border: 2px solid @accent;
    border-radius: 12px;
}
QLabel#StatTitle { font-weight: bold; font-size: 14px; }
QLabel#StatValue { font-size: 42px; font-weight: bold; }
QLabel#StatPct { color: @ok; font-weight: bold; font-size: 14px; }
QFrame#WrapHome { background: @accent; border-radius: 16px; }
QFrame#WrapBrowse { background: @card; border-radius: 14px; }
QLineEdit, QComboBox, QDateEdit, QSpinBox, QTextEdit, QPlainTextEdit {
    background: @field; border: 1px solid transparent; border-radius: 10px;
    padding: 6px 10px;
    selection-background-color: @accent;
    selection-color: @onaccent;
}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QSpinBox:focus {
    border: 1px solid @accent;
}
QLineEdit:read-only { color: @muted; }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView, QCompleter QAbstractItemView, QMenu {
    background: @bg; border: 1px solid @accent;
    selection-background-color: @accent; selection-color: @onaccent; }
QPushButton {
    background: @accent; color: @onaccent;
    border: none; border-radius: 10px;
    padding: 8px 18px; font-weight: bold;
}
QPushButton:hover { background: @sidebar; }
QPushButton:disabled { background: @field; color: @muted; }
QPushButton#Secondary { background: @card; color: @text; }
QPushButton#Danger { background: @danger; color: #FFFFFF; }
QTableView, QTableWidget {
    background: @card; alternate-background-color: @row_alt;
    border: none; border-radius: 8px; gridline-color: transparent;
    selection-background-color: @accent;
    selection-color: @onaccent; outline: 0;
}
QTableView#HomeTable {
    background: @homerow;
    alternate-background-color: @homerow_alt;
    gridline-color: @accent; border-radius: 0;
}
QTableView::item { padding: 4px 8px; }
QHeaderView::section {
    background: @row_alt; border: 1px solid @card;
    padding: 6px 8px; font-weight: bold;
}
QTableView#HomeTable QHeaderView::section {
    background: @header; border: 1px solid @accent;
}
QLabel#PageTitle { font-size: 34px; font-weight: bold; color: @accent; }
QLabel#Welcome { font-size: 30px; color: @accent; }
QLabel#BigName { font-size: 44px; font-weight: bold; }
QFrame#FieldBox { background: @field; border-radius: 12px; }
QFrame#FieldBox QLineEdit {
    background: transparent; border: none; padding: 4px 2px;
}
QFrame#FieldBox QLabel { color: @muted; }
QPushButton#Link {
    background: transparent; color: @text;
    text-decoration: underline; padding: 2px 4px;
    font-weight: normal;
}
QPushButton#Link:hover { color: @accent; }
QLabel#Avatar {
    border: 3px solid @text; border-radius: 52px;
    background: @field;
}
QTabWidget::pane { border: none; }
QTabBar::tab {
    background: @card; padding: 8px 20px;
    border-radius: 10px; margin-right: 6px;
}
QTabBar::tab:selected {
    background: @accent; color: @onaccent; font-weight: bold;
}
QScrollBar:vertical { background: transparent; width: 12px; }
QScrollBar::handle:vertical {
    background: @accent; border-radius: 6px; min-height: 30px;
}
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QScrollBar:horizontal { background: transparent; height: 12px; }
QScrollBar::handle:horizontal {
    background: @accent; border-radius: 6px; min-width: 30px;
}
QToolTip {
    background: @bg; color: @text;
    border: 1px solid @accent; padding: 4px;
}
QCheckBox { spacing: 8px; }
"""


def stylesheet(palette: Dict[str, str]) -> str:
    """Fill @tokens in the template. 
    Time: O(len(template)).
    """
    return re.sub(r"@(\w+)", lambda m: palette[m.group(1)], _TEMPLATE)


def _settings() -> QSettings:
    return QSettings("EngInventory", "EngInventory")


def is_dark() -> bool:
    """Saved dark-mode preference.
    Time: O(1).
    """
    return _settings().value("dark_mode", False, type=bool)


def set_dark(flag: bool) -> None:
    """Save the preference and restyle the whole app.
    Time: O(1).
    """
    _settings().setValue("dark_mode", flag)
    apply()


def palette() -> Dict[str, str]:
    """Current colour palette.
    Time: O(1).
    """
    return DARK if is_dark() else LIGHT


def apply(app: Optional[QApplication] = None) -> None:
    """Apply the saved theme to the application.
    Time: O(1).
    """
    app = app or QApplication.instance()
    if app is not None:
        app.setStyleSheet(stylesheet(palette()))
