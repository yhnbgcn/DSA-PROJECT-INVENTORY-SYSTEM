"""Reports: borrowing history and current inventory to CSV or PDF.

search (lower_bound) to slice the history by date range in O(log n).
"""

from __future__ import annotations

import csv
import logging
import os
from typing import Any, List, Optional, Sequence, Tuple

from src.db.db_manager import Database
from src.dsa.binary_search import lower_bound
from src.dsa.sorting import merge_sort
from src.services import audit
from src.services.item_service import ItemService

log = logging.getLogger(__name__)

HISTORY_HEADER = [
    "Loan #",
    "Item ID",
    "Item",
    "Borrower",
    "Borrowed",
    "Due",
    "Returned",
    "Condition",
    "Role",
    "Purpose",
]
INVENTORY_HEADER = [
    "Item ID",
    "Name",
    "Category",
    "Manufacturer",
    "Model",
    "Serial No.",
    "Quantity",
    "Available",
    "Condition",
    "Location",
    "Acquired",
]


def _sort_key(column: int):
    """Case-insensitive, None-safe key for one tuple column.
    Time: O(1).
    """
    def key(row: Sequence[Any]):
        v = row[column]
        if v is None:
            return ""
        return v.lower() if isinstance(v, str) else v

    return key


class ReportService:
    """Builds sorted report rows and writes them to disk."""

    def __init__(self, db: Database, items: ItemService) -> None:
        """Time: O(1)."""
        self._db = db
        self._items = items

    def history_rows(
        self,
        sort_by: str = "Loan #",
        reverse: bool = False,
        start: Optional[str] = None,
        end: Optional[str] = None,
    ) -> List[Tuple]:
        """Loan history, optionally limited to borrowed_on in [start, end].

        Date slice: merge sort by date + two binary searches.
        Time: O(n log n).
        """
        rows = merge_sort(self._db.loan_history(), key=_sort_key(4))
        if start or end:
            def date_of(row: Sequence[Any]):
                return row[4]

            lo = lower_bound(rows, start or "", key=date_of)
            hi = lower_bound(
                rows, (end or "9999-12-31") + "\uffff", key=date_of
            )
            rows = rows[lo:hi]
        return merge_sort(
            rows, key=_sort_key(HISTORY_HEADER.index(sort_by)), reverse=reverse
        )

    def inventory_rows(
        self, sort_by: str = "Item ID", reverse: bool = False
    ) -> List[Tuple]:
        """Current inventory rows.
        Time: O(n log n).
        """
        rows = [
            (
                i.item_id,
                i.name,
                i.category,
                i.manufacturer,
                i.model,
                i.serial_number,
                i.quantity,
                i.available,
                i.condition,
                i.storage_location,
                i.date_acquired,
            )
            for i in self._items.browse()
        ]
        return merge_sort(
            rows,
            key=_sort_key(INVENTORY_HEADER.index(sort_by)),
            reverse=reverse,
        )

    def export_history(self, path: str, **kwargs: Any) -> int:
        """Write history to .csv or .pdf (by extension); returns row count."""
        rows = self.history_rows(**kwargs)
        self._write(path, "Borrowing History", HISTORY_HEADER, rows)
        return len(rows)

    def export_inventory(self, path: str, **kwargs: Any) -> int:
        """Write inventory to CSV or PDF and return the row count."""
        rows = self.inventory_rows(**kwargs)
        self._write(path, "Current Inventory", INVENTORY_HEADER, rows)
        return len(rows)

    def _write(
        self, path: str, title: str, header: List[str], rows: List[Tuple]
    ) -> None:
        ext = os.path.splitext(path)[1].lower()
        clean = [["" if v is None else v for v in r] for r in rows]
        if ext == ".csv":
            with open(path, "w", newline="", encoding="utf-8-sig") as fh:
                writer = csv.writer(fh)
                writer.writerow(header)
                writer.writerows(clean)
        elif ext == ".pdf":
            self._write_pdf(path, title, header, clean)
        else:
            raise ValueError("Choose a .csv or .pdf file name.")
        audit.audit(
            "EXPORT",
            "report",
            os.path.basename(path),
            f"{title}: {len(rows)} rows",
        )

    @staticmethod
    def _write_pdf(
        path: str, title: str, header: List[str], rows: List[List[Any]]
    ) -> None:
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import A4, landscape
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.platypus import (
                Paragraph,
                SimpleDocTemplate,
                Spacer,
                Table,
                TableStyle,
            )
        except ImportError:
            raise ValueError(
                "PDF export needs the 'reportlab' package."
            ) from None
        doc = SimpleDocTemplate(
            path,
            pagesize=landscape(A4),
            leftMargin=24,
            rightMargin=24,
            topMargin=24,
            bottomMargin=24,
        )
        styles = getSampleStyleSheet()
        cell = styles["BodyText"].clone("cell", fontSize=7, leading=8.5)
        data = [header] + [[Paragraph(str(v), cell) for v in r] for r in rows]
        table = Table(data, repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, 0),
                        colors.HexColor("#7B4A58"),
                    ),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, 0), 8),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [colors.white, colors.HexColor("#F4ECD8")],
                    ),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        doc.build([Paragraph(title, styles["Title"]), Spacer(1, 8), table])
