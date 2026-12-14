"""
Admin tools: reports,
backup/restore,
benchmark/test data.
"""

from __future__ import annotations

import logging
from typing import Optional

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from src.services import benchmark
from src.services.report_service import HISTORY_HEADER, INVENTORY_HEADER
from src.ui.context import AppContext
from src.ui.dialogs import confirm

log = logging.getLogger(__name__)
_FILTER = "CSV file (*.csv);;PDF file (*.pdf)"


class AdminPage(QWidget):
    """Reports, backups, and performance tools."""

    def __init__(self, ctx: AppContext) -> None:
        super().__init__()
        self.ctx = ctx
        tabs = QTabWidget()
        tabs.addTab(self._reports_tab(), "Reports")
        tabs.addTab(self._backup_tab(), "Backup / Restore")
        tabs.addTab(self._bench_tab(), "Performance")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.addWidget(tabs)

    # reports
    def _reports_tab(self) -> QWidget:
        w = QWidget()
        self.hist_sort = QComboBox()
        self.hist_sort.addItems(HISTORY_HEADER[:7])
        self.inv_sort = QComboBox()
        self.inv_sort.addItems(INVENTORY_HEADER)
        self.desc = QCheckBox("Descending")
        self.use_dates = QCheckBox("Only loans borrowed between")
        self.d_from = QDateEdit(QDate.currentDate().addMonths(-1))
        self.d_to = QDateEdit(QDate.currentDate())
        for d in (self.d_from, self.d_to):
            d.setCalendarPopup(True)
            d.setDisplayFormat("MM/dd/yyyy")
        hist = QPushButton("Export borrowing history...")
        hist.clicked.connect(self._export_history)
        inv = QPushButton("Export current inventory...")
        inv.clicked.connect(self._export_inventory)
        self.report_msg = QLabel("")
        self.report_msg.setObjectName("Muted")
        form = QFormLayout()
        form.addRow("History sorted by", self.hist_sort)
        row = QHBoxLayout()
        row.addWidget(self.use_dates)
        row.addWidget(self.d_from)
        row.addWidget(QLabel("and"))
        row.addWidget(self.d_to)
        form.addRow(row)
        form.addRow("Inventory sorted by", self.inv_sort)
        form.addRow(self.desc)
        lay = QVBoxLayout(w)
        lay.addLayout(form)
        lay.addWidget(hist, 0, Qt.AlignmentFlag.AlignLeft)
        lay.addWidget(inv, 0, Qt.AlignmentFlag.AlignLeft)
        lay.addWidget(self.report_msg)
        lay.addStretch()
        return w

    def _ask_path(self, title: str, stem: str) -> Optional[str]:
        path, chosen = QFileDialog.getSaveFileName(self, title, stem, _FILTER)
        if not path:
            return None
        if not path.lower().endswith((".csv", ".pdf")):
            path += ".pdf" if "PDF" in chosen else ".csv"
        return path

    def _export_history(self) -> None:
        path = self._ask_path(
            "Export borrowing history", "borrowing_history.csv"
        )
        if not path:
            return
        kwargs = dict(
            sort_by=self.hist_sort.currentText(), reverse=self.desc.isChecked()
        )
        if self.use_dates.isChecked():
            kwargs["start"] = self.d_from.date().toString("MM/dd/yyyy")
            kwargs["end"] = self.d_to.date().toString("MM/dd/yyyy")
        try:
            n = self.ctx.reports.export_history(path, **kwargs)
        except (ValueError, OSError) as err:
            QMessageBox.warning(self, "Export", str(err))
            return
        self.report_msg.setText(f"Exported {n} loan(s) to {path}")

    def _export_inventory(self) -> None:
        path = self._ask_path("Export inventory", "inventory.csv")
        if not path:
            return
        try:
            n = self.ctx.reports.export_inventory(
                path,
                sort_by=self.inv_sort.currentText(),
                reverse=self.desc.isChecked(),
            )
        except (ValueError, OSError) as err:
            QMessageBox.warning(self, "Export", str(err))
            return
        self.report_msg.setText(f"Exported {n} item(s) to {path}")

    # backup
    def _backup_tab(self) -> QWidget:
        w = QWidget()
        make = QPushButton("Create backup (.zip)...")
        make.clicked.connect(self._backup)
        restore = QPushButton("Restore from backup...")
        restore.setObjectName("Danger")
        restore.clicked.connect(self._restore)
        self.backup_msg = QLabel(
            "A backup contains the database and all item photos."
        )
        self.backup_msg.setObjectName("Muted")
        self.backup_msg.setWordWrap(True)
        lay = QVBoxLayout(w)
        lay.addWidget(make, 0, Qt.AlignmentFlag.AlignLeft)
        lay.addWidget(restore, 0, Qt.AlignmentFlag.AlignLeft)
        lay.addWidget(self.backup_msg)
        lay.addStretch()
        return w

    def _backup(self) -> None:
        default = self.ctx.backups.default_path()
        path, _ = QFileDialog.getSaveFileName(
            self, "Save backup", default, "Backup (*.zip)"
        )
        if not path:
            return
        try:
            self.ctx.backups.create_backup(path)
        except (OSError, ValueError) as err:
            QMessageBox.warning(self, "Backup", str(err))
            return
        self.backup_msg.setText(f"Backup saved to {path}")

    def _restore(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose a backup", "", "Backup (*.zip)"
        )
        if not path:
            return
        if not confirm(
            self,
            "Restore backup",
            "Restoring REPLACES all current data and photos with the backup.\n"
            "Continue?",
        ):
            return
        try:
            self.ctx.backups.restore(path)
        except (OSError, ValueError) as err:
            QMessageBox.warning(self, "Restore", str(err))
            return
        self.ctx.reload_all()
        self.backup_msg.setText(f"Restored from {path}")

    # performance
    def _bench_tab(self) -> QWidget:
        w = QWidget()
        self.count = QSpinBox()
        self.count.setRange(100, 20000)
        self.count.setValue(5000)
        gen = QPushButton("Generate test items")
        gen.clicked.connect(self._generate)
        rem = QPushButton("Remove test items")
        rem.setObjectName("Secondary")
        rem.clicked.connect(self._remove)
        run = QPushButton("Run benchmark")
        run.clicked.connect(self._run)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(
            ["Method", "Big-O", "Average time (ms)"]
        )
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.bench_msg = QLabel("Timings are also written to logs/app.log.")
        self.bench_msg.setObjectName("Muted")
        row = QHBoxLayout()
        row.addWidget(QLabel("Test items:"))
        row.addWidget(self.count)
        row.addWidget(gen)
        row.addWidget(rem)
        row.addStretch()
        row.addWidget(run)
        lay = QVBoxLayout(w)
        lay.addLayout(row)
        lay.addWidget(self.table, 1)
        lay.addWidget(self.bench_msg)
        return w

    def _generate(self) -> None:
        n = self.count.value()
        if not confirm(
            self,
            "Generate test data",
            f"Add {n} fake items (IDs start with T)?",
        ):
            return
        made = self.ctx.items.bulk_import(benchmark.generate_items(n))
        self.bench_msg.setText(f"Added {made} test items.")
        self.ctx.refresh_all()

    def _remove(self) -> None:
        if not confirm(
            self,
            "Remove test data",
            "Delete every item whose ID starts with 'T' (and their loans)?",
        ):
            return
        n = self.ctx.items.remove_by_prefix(
            benchmark.TEST_PREFIX, self.ctx.actor
        )
        self.bench_msg.setText(f"Removed {n} test items.")
        self.ctx.refresh_all()

    def _run(self) -> None:
        try:
            rows = benchmark.run_benchmark(self.ctx.items)
        except ValueError as err:
            QMessageBox.information(self, "Benchmark", str(err))
            return
        self.table.setRowCount(len(rows))
        for r, (label, big_o, ms) in enumerate(rows):
            for c, text in enumerate((label, big_o, f"{ms:.4f}")):
                self.table.setItem(r, c, QTableWidgetItem(text))
        self.bench_msg.setText(
            f"Measured over {self.ctx.items.count()} items."
        )
