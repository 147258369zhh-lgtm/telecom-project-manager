"""
立项阶段标签页 — 苹果风格，完全主题感知
已重构为 qfluentwidgets 版本
"""
import os
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFileDialog, QMenu
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor

from qfluentwidgets import (
    CardWidget, ListWidget, PushButton, PrimaryPushButton,
    TitleLabel, SubtitleLabel, BodyLabel, CaptionLabel,
    Dialog, LineEdit, ComboBox, MessageBox, FluentIcon as FIF,
    Action, RoundMenu
)

import app.database as db
from app.ui.widgets import FileDropArea
from app.ui.dialogs.version_dialog import FileVersionDialog
from app.modules.file_manager import (
    open_file, get_file_type, get_file_size_str, copy_to_project_dir
)
from app.config import get_config


class LiXiangTab(QWidget):
    """立项阶段：前期文件整理 (Fluent版)"""
    status_changed = Signal(str)

    def __init__(self, project: dict, parent=None):
        super().__init__(parent)
        self.project = project
        self.current_category = "全部"
        self._is_loaded = False
        self.setup_ui()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._is_loaded:
            self.load_files()
            self._is_loaded = True

    def setup_ui(self):
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setObjectName("LiXiangTabContainer")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # ── 左侧分类面板 ──
        sidebar = CardWidget(self)
        sidebar.setFixedWidth(200)
        s_layout = QVBoxLayout(sidebar)
        s_layout.setContentsMargins(12, 12, 12, 12)
        s_layout.setSpacing(8)

        cat_header = SubtitleLabel("文件分类", self)
        s_layout.addWidget(cat_header)

        cfg = get_config()
        self.categories = ["全部"] + cfg.get("file_categories_lixiang", [])
        
        self.cat_list = ListWidget(self)
        for cat in self.categories:
            self.cat_list.addItem(cat)
        self.cat_list.setCurrentRow(0)
        self.cat_list.currentTextChanged.connect(self.on_category_changed)
        
        s_layout.addWidget(self.cat_list, 1)
        layout.addWidget(sidebar)

        # ── 右侧文件区 ──
        right = QWidget(self)
        r_layout = QVBoxLayout(right)
        r_layout.setContentsMargins(0, 0, 0, 0)
        r_layout.setSpacing(10)

        # 操作栏
        action_bar = QHBoxLayout()
        action_bar.setSpacing(8)

        add_btn = PrimaryPushButton(FIF.ADD, "添加文件", self)
        add_btn.setMinimumWidth(100)
        add_btn.clicked.connect(self.add_files_dialog)

        add_folder_btn = PushButton(FIF.FOLDER_ADD, "批量导入", self)
        add_folder_btn.setMinimumWidth(100)
        add_folder_btn.clicked.connect(self.add_folder)

        self.file_count_lbl = CaptionLabel("0 个文件", self)
        self.file_count_lbl.setTextColor(Qt.gray, Qt.gray)

        action_bar.addWidget(add_btn)
        action_bar.addWidget(add_folder_btn)
        action_bar.addStretch()
        action_bar.addWidget(self.file_count_lbl)
        
        r_layout.addLayout(action_bar)

        # 拖拽区
        self.drop_area = FileDropArea("拖入文件，或点击「添加文件」按钮")
        self.drop_area.files_dropped.connect(self.on_files_dropped)
        r_layout.addWidget(self.drop_area)

        # 文件列表
        self.file_list = ListWidget(self)
        self.file_list.setAlternatingRowColors(True)
        self.file_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.file_list.customContextMenuRequested.connect(self.show_context_menu)
        self.file_list.itemDoubleClicked.connect(self.on_item_double_clicked)
        
        r_layout.addWidget(self.file_list, 1)
        layout.addWidget(right, 1)

    def on_category_changed(self, cat: str):
        self.current_category = cat
        self.load_files()

    def load_files(self):
        self.file_list.clear()
        files = db.get_project_files(self.project['id'], 'lixiang')
        filtered = [f for f in files if self.current_category == "全部" or f.get('category') == self.current_category]
        self.file_count_lbl.setText(f"{len(filtered)} 个文件")

        if not filtered:
            from PySide6.QtWidgets import QListWidgetItem
            item = QListWidgetItem("    暂无文件，请拖入或点击添加")
            item.setFlags(Qt.NoItemFlags)
            self.file_list.addItem(item)
            return

        for f in filtered:
            exists = os.path.exists(f['file_path'])
            ext = Path(f['file_path']).suffix.upper().lstrip('.') or 'FILE'
            name = f['file_name']
            cat = f.get('category', '')
            ver = f.get('version', '')
            size = get_file_size_str(f['file_path']) if exists else "文件丢失"

            line1 = f"[{ext}]  {name}"
            if ver:
                line1 += f"    {ver}"
            line2 = f"         {cat}  ·  {size}"
            if not exists:
                line2 += "  ·  ⚠ 文件不存在"

            from PySide6.QtWidgets import QListWidgetItem
            lw_item = QListWidgetItem(f"{line1}\n{line2}")
            lw_item.setData(Qt.UserRole, f)
            if not exists:
                lw_item.setForeground(Qt.darkRed)
            self.file_list.addItem(lw_item)

    def on_files_dropped(self, paths: list):
        self._add_files(paths)

    def add_files_dialog(self):
        files, _ = QFileDialog.getOpenFileNames(self, "选择文件", "", "所有文件 (*.*)")
        if files:
            self._add_files(files)

    def add_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "选择文件夹批量导入")
        if not folder:
            return
        paths = []
        for root, _, files in os.walk(folder):
            for f in files:
                paths.append(os.path.join(root, f))
        if paths:
            self._add_files(paths)

    def _add_files(self, paths: list):
        cfg = get_config()
        cats = cfg.get("file_categories_lixiang", ["其他"])
        
        # 使用自定义的 ComboBox Dialog
        dlg = Dialog("选择文件分类", "请为添加的文件选择相应的阶段分类", self.window())
        combo = ComboBox(dlg.widget)
        combo.addItems(cats)
        if hasattr(dlg, 'viewLayout'):
            dlg.viewLayout.addWidget(combo)
        
        if dlg.exec():
            cat = combo.text() if hasattr(combo, 'text') else combo.currentText()
            if not cat: cat = "其他"
            save_dir = self.project.get('save_dir', '')
            added = 0
            for path in paths:
                dest = copy_to_project_dir(path, save_dir, '立项') if save_dir else path
                db.add_project_file({
                    'project_id': self.project['id'],
                    'module': 'lixiang',
                    'category': cat,
                    'file_name': Path(dest).name,
                    'file_path': dest,
                    'file_type': get_file_type(dest),
                    'version': 'v1.0',
                })
                added += 1
            self.load_files()
            self.status_changed.emit(f"✅ 已添加 {added} 个文件")

    def show_context_menu(self, pos):
        item = self.file_list.itemAt(pos)
        if not item or not item.data(Qt.UserRole):
            return
        data = item.data(Qt.UserRole)
        
        menu = RoundMenu(parent=self)
        
        act_open = Action(FIF.FOLDER, "打开文件")
        act_open.triggered.connect(lambda: open_file(data['file_path'], self))
        menu.addAction(act_open)
        
        act_ver = Action(FIF.HISTORY, "版本历史")
        act_ver.triggered.connect(lambda: FileVersionDialog(data, self.project['id'], 'lixiang', self).exec_())
        menu.addAction(act_ver)
        
        menu.addSeparator()
        
        act_del = Action(FIF.DELETE, "移除")
        def _delete():
            w = MessageBox("确认", f"移除文件：{data['file_name']}？\n（不会删除磁盘文件）", self.window())
            if w.exec():
                db.delete_project_file(data['id'])
                self.load_files()
        act_del.triggered.connect(_delete)
        menu.addAction(act_del)
        
        menu.exec(self.file_list.mapToGlobal(pos))

    def on_item_double_clicked(self, item):
        data = item.data(Qt.UserRole)
        if not data: return
        path = data['file_path']
        ext = Path(path).suffix.lower()
        if ext in ('.doc', '.docx', '.xls', '.xlsx', '.et', '.wps'):
            parent = self.parent()
            while parent and not hasattr(parent, 'show_wps_preview'):
                parent = parent.parent()
            if parent:
                parent.show_wps_preview(path)
                return
        open_file(path, self)
