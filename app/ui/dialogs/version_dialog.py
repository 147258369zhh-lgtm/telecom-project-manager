"""
文件版本管理对话框
"""
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QTextEdit, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QFrame, QAbstractItemView
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
import app.database as db


class FileVersionDialog(QDialog):
    """查看并管理文件版本历史"""

    def __init__(self, file_record: dict, project_id: int, module: str, parent=None):
        super().__init__(parent)
        self.file_record = file_record
        self.project_id = project_id
        self.module = module
        self.setWindowTitle(f"版本历史 — {file_record['file_name']}")
        self.setMinimumSize(640, 380)
        self.setup_ui()
        self.load_versions()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 16)

        title = QLabel(f"📋 版本历史：{self.file_record['file_name']}")
        title.setStyleSheet("font-size:14px; font-weight:700; color:#e2e8f0;")
        layout.addWidget(title)

        # 版本表格
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["版本", "创建时间", "修改说明", "状态"])
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        layout.addWidget(self.table)

        # 关闭按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        close_btn = QPushButton("关闭")
        close_btn.setFixedWidth(90)
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)
        layout.addLayout(btn_layout)

    def load_versions(self):
        rows = db.get_file_versions(
            self.project_id,
            self.file_record['file_name'],
            self.module
        )
        self.table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            self.table.setItem(i, 0, QTableWidgetItem(row.get('version', '-')))
            self.table.setItem(i, 1, QTableWidgetItem(row.get('created_at', '-')))
            self.table.setItem(i, 2, QTableWidgetItem(row.get('version_note', '')))

            status = "最新版本" if row.get('is_latest') else "历史版本"
            status_item = QTableWidgetItem(status)
            if row.get('is_latest'):
                status_item.setForeground(QColor("#48bb78"))
            else:
                status_item.setForeground(QColor("#64748b"))
            self.table.setItem(i, 3, status_item)
