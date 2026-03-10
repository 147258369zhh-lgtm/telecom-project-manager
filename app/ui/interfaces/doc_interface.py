"""
全局文档编辑界面 — 作为一级导航栏的独立模块
"""
import os
from pathlib import Path
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QSplitter, QFileDialog, QTreeWidget, QTreeWidgetItem
from PySide6.QtCore import Qt, Signal
from qfluentwidgets import (
    SubtitleLabel, setFont, PrimaryPushButton, PushButton, 
    FluentIcon as FIF, CardWidget, TreeWidget
)
from app.ui.tabs.wps_preview_tab import WpsPreviewTab
from app.config import get_config

class GlobalDocInterface(QWidget):
    """一级导航栏：文档编辑模块"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("GlobalDocInterface")
        self.setup_ui()

    def setup_ui(self):
        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0)

        # 左右分割布局
        self.splitter = QSplitter(Qt.Horizontal)
        
        # --- 左侧：文件资源管理器 ---
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(16, 16, 16, 16)
        left_layout.setSpacing(12)

        title = SubtitleLabel("文档库")
        setFont(title, 20)
        left_layout.addWidget(title)

        # 快速打开按钮
        self.open_btn = PrimaryPushButton(FIF.FOLDER, "选择本地文件", self)
        self.open_btn.clicked.connect(self._on_select_file)
        left_layout.addWidget(self.open_btn)

        # 文件树（简单演示，默认显示项目根目录）
        self.file_tree = TreeWidget()
        self.file_tree.setHeaderHidden(True)
        self.file_tree.itemDoubleClicked.connect(self._on_tree_double_clicked)
        left_layout.addWidget(self.file_tree)

        # --- 右侧：WPS 编辑容器 ---
        self.wps_container = WpsPreviewTab(project={}, parent=self)
        
        self.splitter.addWidget(left_panel)
        self.splitter.addWidget(self.wps_container)
        self.splitter.setStretchFactor(1, 4) # 右侧占大头

        self.layout.addWidget(self.splitter)
        
        # 初始加载
        self._refresh_tree()

    def _refresh_tree(self):
        """刷新侧边栏文件树（显示最近或项目目录）"""
        self.file_tree.clear()
        cfg = get_config()
        # 尝试显示最近编辑目录或根目录
        root_path = cfg.get("last_doc_dir", os.path.expanduser("~/Documents"))
        if not os.path.exists(root_path):
            return

        root_item = QTreeWidgetItem(self.file_tree)
        root_item.setText(0, Path(root_path).name or root_path)
        root_item.setIcon(0, FIF.FOLDER.icon())
        root_item.setData(0, Qt.UserRole, root_path)
        
        # 简单加载一级
        try:
            for entry in os.scandir(root_path):
                if entry.is_file() and entry.name.lower().endswith(('.doc', '.docx', '.xls', '.xlsx', '.et', '.wps')):
                    child = QTreeWidgetItem(root_item)
                    child.setText(0, entry.name)
                    child.setIcon(0, FIF.DOCUMENT.icon())
                    child.setData(0, Qt.UserRole, entry.path)
            root_item.setExpanded(True)
        except:
            pass

    def _on_select_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择办公文档", "", 
            "办公文档 (*.wps *.doc *.docx *.et *.xls *.xlsx);;所有文件 (*.*)"
        )
        if file_path:
            self.load_file(file_path)

    def _on_tree_double_clicked(self, item, col):
        path = item.data(0, Qt.UserRole)
        if path and os.path.isfile(path):
            self.load_file(path)

    def load_file(self, file_path: str):
        """核心方法：唤起 WPS 站内预览"""
        self.wps_container.load_file(file_path)
