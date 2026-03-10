"""
设计阶段标签页 — 苹果风格，完全主题感知
已重构为 qfluentwidgets 版本
"""
import os
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFileDialog, QStackedWidget
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor

from qfluentwidgets import (
    CardWidget, ListWidget, PushButton, PrimaryPushButton,
    SegmentedWidget, SubtitleLabel, CaptionLabel,
    Dialog, LineEdit, MessageBox, FluentIcon as FIF,
    Action, RoundMenu, Pivot
)

import app.database as db
from app.ui.widgets import FileDropArea
from app.ui.dialogs.version_dialog import FileVersionDialog
from app.modules.file_manager import (
    open_file, open_with_autocad, get_file_size_str, copy_to_project_dir, get_file_type
)


def _next_version(ver: str) -> str:
    try:
        parts = ver.lstrip('v').split('.')
        parts[-1] = str(int(parts[-1]) + 1)
        return 'v' + '.'.join(parts)
    except Exception:
        return 'v2.0'


class SheJiTab(QWidget):
    """设计阶段：图纸管理 + 预算管理 + 设计说明 (Fluent版)"""
    status_changed = Signal(str)

    def __init__(self, project: dict, parent=None):
        super().__init__(parent)
        self.project = project
        self.setup_ui()

    def setup_ui(self):
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setObjectName("SheJiTabContainer")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        self.segment = SegmentedWidget(self)
        self.stacked_widget = QStackedWidget(self)

        self.dwg_panel = DWGPanel(self.project, self)
        self.dwg_panel.status_changed.connect(self.status_changed)
        
        self.budget_panel = BudgetPanel(self.project, self)
        self.budget_panel.status_changed.connect(self.status_changed)
        
        self.doc_panel = DocPanel(self.project, 'sheji_doc', '设计说明', self)
        self.doc_panel.status_changed.connect(self.status_changed)

        self.addSubInterface(self.dwg_panel, "dwg", "图纸关联")
        self.addSubInterface(self.budget_panel, "budget", "预算管理")
        self.addSubInterface(self.doc_panel, "doc", "设计说明")

        # 头部导航区居左对齐
        nav_layout = QHBoxLayout()
        nav_layout.addWidget(self.segment)
        nav_layout.addStretch()

        layout.addLayout(nav_layout)
        layout.addWidget(self.stacked_widget, 1)
        
        self.segment.setCurrentItem("dwg")

    def addSubInterface(self, widget: QWidget, objectName: str, text: str):
        widget.setObjectName(objectName)
        self.stacked_widget.addWidget(widget)
        self.segment.addItem(
            routeKey=objectName,
            text=text,
            onClick=lambda: self.stacked_widget.setCurrentWidget(widget)
        )


# ─── 图纸管理面板 ──────────────────────────────────────────────────────────────

class DWGPanel(CardWidget):
    status_changed = Signal(str)

    def __init__(self, project: dict, parent=None):
        super().__init__(parent)
        self.project = project
        self._is_loaded = False
        self.setup_ui()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._is_loaded:
            self.load_files()
            self._is_loaded = True

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # 操作栏
        bar = QHBoxLayout()
        bar.setSpacing(8)
        
        add_btn = PrimaryPushButton(FIF.ADD, "添加图纸", self)
        add_btn.setMinimumWidth(100)
        add_btn.clicked.connect(self.add_dwg_dialog)
        
        ver_btn = PushButton(FIF.UPDATE, "添加新版本", self)
        ver_btn.setMinimumWidth(110)
        ver_btn.clicked.connect(self.add_new_version)
        
        self.count_lbl = CaptionLabel("0 张图纸", self)
        self.count_lbl.setTextColor(Qt.gray, Qt.gray)
        
        bar.addWidget(add_btn)
        bar.addWidget(ver_btn)
        bar.addStretch()
        bar.addWidget(self.count_lbl)
        
        layout.addLayout(bar)

        drop = FileDropArea("拖入 AutoCAD 图纸文件（.dwg / .dxf）")
        drop.files_dropped.connect(self._add_files)
        layout.addWidget(drop)

        self.file_list = ListWidget(self)
        self.file_list.setAlternatingRowColors(True)
        self.file_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.file_list.customContextMenuRequested.connect(self.show_context_menu)
        self.file_list.itemDoubleClicked.connect(
            lambda item: open_with_autocad(item.data(Qt.UserRole)['file_path'], self) if item.data(Qt.UserRole) else None
        )
        layout.addWidget(self.file_list, 1)

        hint = CaptionLabel("双击图纸在 AutoCAD 中打开 · 右键查看版本历史", self)
        hint.setTextColor(Qt.gray, Qt.gray)
        layout.addWidget(hint)

    def load_files(self):
        self.file_list.clear() # type: ignore
        files = db.get_project_files(self.project['id'], 'sheji', latest_only=True)
        self.count_lbl.setText(f"{len(files)} 张图纸（最新版）")
        for f in files:
            exists = os.path.exists(f['file_path'])
            size = get_file_size_str(f['file_path']) if exists else "文件丢失"
            ver = f.get('version', 'v1.0')
            line1 = f"[DWG]  {f['file_name']}    {ver}"
            line2 = f"         {size}  ·  {f.get('created_at','')[:10]}"
            if f.get('version_note'):
                line2 += f"  ·  {f['version_note']}"
                
            from PySide6.QtWidgets import QListWidgetItem
            lw = QListWidgetItem(f"{line1}\n{line2}")
            lw.setData(Qt.UserRole, f)
            if not exists:
                lw.setForeground(Qt.darkRed)
            self.file_list.addItem(lw) # type: ignore

    def add_dwg_dialog(self):
        files, _ = QFileDialog.getOpenFileNames(self, "选择图纸", "", "AutoCAD (*.dwg *.dxf);;所有文件 (*.*)")
        if files:
            self._add_files(files)

    def add_new_version(self):
        item = self.file_list.currentItem() # type: ignore
        if not item:
            MessageBox("提示", "请先选中一张图纸", self.window()).exec()
            return
        old = item.data(Qt.UserRole)
        file, _ = QFileDialog.getOpenFileName(self, f"选择新版本文件", "", "AutoCAD (*.dwg *.dxf);;所有文件 (*.*)")
        if not file:
            return
            
        dlg = Dialog("添加图纸新版本", "请确认新的版本号与可选的修改说明", self.window())
        ver_edit = LineEdit(dlg.widget)
        ver_edit.setText(_next_version(old.get('version', 'v1.0')))
        note_edit = LineEdit(dlg.widget)
        note_edit.setPlaceholderText("本次修改说明（可选）")
        if hasattr(dlg, 'viewLayout'):
            dlg.viewLayout.addWidget(SubtitleLabel("版本号"))
            dlg.viewLayout.addWidget(ver_edit)
            dlg.viewLayout.addWidget(SubtitleLabel("修改说明"))
            dlg.viewLayout.addWidget(note_edit)
            
        if dlg.exec():
            ver = ver_edit.text()
            note = note_edit.text()
            save_dir = self.project.get('save_dir', '')
            dest = copy_to_project_dir(file, save_dir, '设计/图纸') if save_dir else file
            db.add_project_file({
                'project_id': self.project['id'], 'module': 'sheji', 'category': '图纸',
                'file_name': Path(dest).name, 'file_path': dest, 'file_type': 'dwg',
                'version': ver.strip() or _next_version(old.get('version', 'v1.0')),
                'version_note': note, 'parent_id': old['id'],
            })
            self.load_files()
            self.status_changed.emit(f"✅ 图纸已更新至 {ver}")

    def _add_files(self, paths: list):
        dlg = Dialog("添加图纸", "批量指定图纸的初始版本号", self.window())
        ver_edit = LineEdit(dlg.widget)
        ver_edit.setText("v1.0")
        if hasattr(dlg, 'viewLayout'):
            dlg.viewLayout.addWidget(ver_edit)
            
        if dlg.exec():
            ver = ver_edit.text().strip() or "v1.0"
            save_dir = self.project.get('save_dir', '')
            for path in paths:
                dest = copy_to_project_dir(path, save_dir, '设计/图纸') if save_dir else path
                db.add_project_file({
                    'project_id': self.project['id'], 'module': 'sheji', 'category': '图纸',
                    'file_name': Path(dest).name, 'file_path': dest, 'file_type': 'dwg',
                    'version': ver,
                })
            self.load_files()
            self.status_changed.emit(f"✅ 已添加 {len(paths)} 张图纸")

    def show_context_menu(self, pos):
        item = self.file_list.itemAt(pos) # type: ignore
        if not item or not item.data(Qt.UserRole):
            return
        data = item.data(Qt.UserRole)
        
        menu = RoundMenu(parent=self)
        
        act_acd = Action(FIF.PALETTE, "用 AutoCAD 打开")
        act_acd.triggered.connect(lambda: open_with_autocad(data['file_path'], self))
        menu.addAction(act_acd)
        
        act_sys = Action(FIF.FOLDER, "系统默认打开")
        act_sys.triggered.connect(lambda: open_file(data['file_path'], self))
        menu.addAction(act_sys)
        
        act_ver = Action(FIF.HISTORY, "版本历史")
        act_ver.triggered.connect(lambda: FileVersionDialog(data, self.project['id'], 'sheji', self).exec_())
        menu.addAction(act_ver)
        
        menu.addSeparator()
        
        act_del = Action(FIF.DELETE, "移除")
        def _delete():
            w = MessageBox("确认", f"移除：{data['file_name']}？", self.window())
            if w.exec():
                db.delete_project_file(data['id'])
                self.load_files()
        act_del.triggered.connect(_delete)
        menu.addAction(act_del)
        
        menu.exec(self.file_list.mapToGlobal(pos)) # type: ignore


# ─── 预算管理面板 ──────────────────────────────────────────────────────────────

class BudgetPanel(CardWidget):
    status_changed = Signal(str)

    def __init__(self, project: dict, parent=None):
        super().__init__(parent)
        self.project = project
        self._is_loaded = False
        self.setup_ui()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._is_loaded:
            self.load_files()
            self._is_loaded = True

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        bar = QHBoxLayout()
        bar.setSpacing(8)
        
        add_btn = PrimaryPushButton(FIF.ADD, "添加预算文件", self)
        add_btn.setMinimumWidth(140)
        add_btn.clicked.connect(self.add_budget_dialog)
        
        ver_btn = PushButton(FIF.UPDATE, "添加新版本", self)
        ver_btn.setMinimumWidth(110)
        ver_btn.clicked.connect(self.add_new_version)
        
        self.count_lbl = CaptionLabel("0 份预算", self)
        self.count_lbl.setTextColor(Qt.gray, Qt.gray)
        
        bar.addWidget(add_btn)
        bar.addWidget(ver_btn)
        bar.addStretch()
        bar.addWidget(self.count_lbl)
        
        layout.addLayout(bar)

        drop = FileDropArea("拖入预算文件（WPS、Excel）")
        drop.files_dropped.connect(self._add_files)
        layout.addWidget(drop)

        self.file_list = ListWidget(self)
        self.file_list.setAlternatingRowColors(True)
        self.file_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.file_list.customContextMenuRequested.connect(self.show_context_menu)
        self.file_list.itemDoubleClicked.connect(self._open_budget)
        layout.addWidget(self.file_list, 1)

    def load_files(self):
        self.file_list.clear() # type: ignore
        files = [f for f in db.get_budget_files(self.project['id']) if f.get('is_latest')]
        self.count_lbl.setText(f"{len(files)} 份预算（最新版）")
        for f in files:
            exists = os.path.exists(f['file_path'])
            ext = Path(f['file_path']).suffix.upper().lstrip('.') or 'XLS'
            size = get_file_size_str(f['file_path']) if exists else "文件丢失"
            ver = f.get('version', 'v1.0')
            line1 = f"[{ext}]  {f['file_name']}    {ver}"
            line2 = f"         {size}  ·  {f.get('created_at','')[:10]}"
            
            from PySide6.QtWidgets import QListWidgetItem
            lw = QListWidgetItem(f"{line1}\n{line2}")
            lw.setData(Qt.UserRole, f)
            if not exists:
                lw.setForeground(Qt.darkRed)
            self.file_list.addItem(lw) # type: ignore

    def add_budget_dialog(self):
        files, _ = QFileDialog.getOpenFileNames(self, "选择预算文件", "", "Excel/WPS (*.xlsx *.xls *.et *.xlsm);;所有文件 (*.*)")
        if files:
            self._add_files(files)

    def add_new_version(self):
        item = self.file_list.currentItem() # type: ignore
        if not item:
            MessageBox("提示", "请先选中一份预算文件", self.window()).exec()
            return
        old = item.data(Qt.UserRole)
        file, _ = QFileDialog.getOpenFileName(self, "选择新版本", "", "Excel/WPS (*.xlsx *.xls *.et *.xlsm);;所有文件 (*.*)")
        if not file:
            return
            
        dlg = Dialog("添加预算新版本", "请确认新的版本号与可选的修改说明", self.window())
        ver_edit = LineEdit(dlg.widget)
        ver_edit.setText(_next_version(old.get('version', 'v1.0')))
        note_edit = LineEdit(dlg.widget)
        note_edit.setPlaceholderText("修改说明（可选）")
        if hasattr(dlg, 'viewLayout'):
            dlg.viewLayout.addWidget(SubtitleLabel("版本号"))
            dlg.viewLayout.addWidget(ver_edit)
            dlg.viewLayout.addWidget(SubtitleLabel("修改说明"))
            dlg.viewLayout.addWidget(note_edit)
            
        if dlg.exec():
            ver = ver_edit.text()
            note = note_edit.text()
            save_dir = self.project.get('save_dir', '')
            dest = copy_to_project_dir(file, save_dir, '设计/预算') if save_dir else file
            db.add_budget_file({
                'project_id': self.project['id'],
                'file_name': Path(dest).name, 'file_path': dest,
                'version': ver.strip() or 'v2.0',
                'version_note': note, 'template_name': old.get('template_name', ''),
            })
            self.load_files()
            self.status_changed.emit("✅ 预算已更新")

    def _add_files(self, paths: list):
        save_dir = self.project.get('save_dir', '')
        for path in paths:
            dest = copy_to_project_dir(path, save_dir, '设计/预算') if save_dir else path
            db.add_budget_file({
                'project_id': self.project['id'],
                'file_name': Path(dest).name, 'file_path': dest, 'version': 'v1.0',
            })
        self.load_files()
        self.status_changed.emit(f"✅ 已添加 {len(paths)} 份预算")

    def show_context_menu(self, pos):
        item = self.file_list.itemAt(pos) # type: ignore
        if not item or not item.data(Qt.UserRole):
            return
        data = item.data(Qt.UserRole)
        
        menu = RoundMenu(parent=self)
        
        act_sys = Action(FIF.FOLDER, "打开文件")
        act_sys.triggered.connect(lambda: open_file(data['file_path'], self))
        menu.addAction(act_sys)
        
        menu.addSeparator()
        
        act_del = Action(FIF.DELETE, "移除")
        def _delete():
            w = MessageBox("确认", f"移除：{data['file_name']}？", self.window())
            if w.exec():
                with db.get_connection() as conn:
                    conn.execute("DELETE FROM budget_files WHERE id=?", (data['id'],))
                self.load_files()
        act_del.triggered.connect(_delete)
        menu.addAction(act_del)
        
        menu.exec(self.file_list.mapToGlobal(pos)) # type: ignore

    def _open_budget(self, item):
        data = item.data(Qt.UserRole)
        if not data: return
        path = data['file_path']
        from PySide6.QtWidgets import QWidget
        parent = self.parent()
        while parent and not hasattr(parent, 'show_wps_preview'):
            parent = parent.parent()
        if parent:
            parent.show_wps_preview(path)
        else:
            open_file(path, self)


# ─── 设计说明面板 ──────────────────────────────────────────────────────────────

class DocPanel(CardWidget):
    status_changed = Signal(str)

    def __init__(self, project: dict, module: str, label: str, parent=None):
        super().__init__(parent)
        self.project = project
        self.module = module
        self.label = label
        self._is_loaded = False
        self.setup_ui()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._is_loaded:
            self.load_files()
            self._is_loaded = True

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        bar = QHBoxLayout()
        bar.setSpacing(8)
        
        add_btn = PrimaryPushButton(FIF.ADD, f"添加{self.label}", self)
        add_btn.setMinimumWidth(120)
        add_btn.clicked.connect(self.add_dialog)
        
        self.count_lbl = CaptionLabel("0 份文件", self)
        self.count_lbl.setTextColor(Qt.gray, Qt.gray)
        
        bar.addWidget(add_btn)
        bar.addStretch()
        bar.addWidget(self.count_lbl)
        
        layout.addLayout(bar)

        drop = FileDropArea(f"拖入{self.label}文件")
        drop.files_dropped.connect(self._add_files)
        layout.addWidget(drop)

        self.file_list = ListWidget(self)
        self.file_list.setAlternatingRowColors(True)
        self.file_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.file_list.customContextMenuRequested.connect(self.show_ctx)
        self.file_list.itemDoubleClicked.connect(self._open_doc)
        layout.addWidget(self.file_list, 1)

    def load_files(self):
        self.file_list.clear() # type: ignore
        files = db.get_project_files(self.project['id'], self.module)
        self.count_lbl.setText(f"{len(files)} 份文件")
        for f in files:
            exists = os.path.exists(f['file_path'])
            ext = Path(f['file_path']).suffix.upper().lstrip('.') or 'DOC'
            ver = f.get('version', '')
            line1 = f"[{ext}]  {f['file_name']}" + (f"    {ver}" if ver else "")
            
            from PySide6.QtWidgets import QListWidgetItem
            lw = QListWidgetItem(f"{line1}\n         {f.get('created_at','')[:10]}")
            lw.setData(Qt.UserRole, f)
            if not exists:
                lw.setForeground(Qt.darkRed)
            self.file_list.addItem(lw) # type: ignore

    def add_dialog(self):
        files, _ = QFileDialog.getOpenFileNames(self, f"选择{self.label}文件", "", "所有文件 (*.*)")
        if files:
            self._add_files(files)

    def _add_files(self, paths: list):
        save_dir = self.project.get('save_dir', '')
        for path in paths:
            dest = copy_to_project_dir(path, save_dir, f'设计/{self.label}') if save_dir else path
            db.add_project_file({
                'project_id': self.project['id'], 'module': self.module,
                'category': self.label, 'file_name': Path(dest).name,
                'file_path': dest, 'file_type': get_file_type(dest), 'version': 'v1.0',
            })
        self.load_files()
        self.status_changed.emit(f"✅ 已添加 {len(paths)} 份{self.label}")

    def show_ctx(self, pos):
        item = self.file_list.itemAt(pos) # type: ignore
        if not item or not item.data(Qt.UserRole):
            return
        data = item.data(Qt.UserRole)
        
        menu = RoundMenu(parent=self)
        
        act_sys = Action(FIF.FOLDER, "打开文件")
        act_sys.triggered.connect(lambda: open_file(data['file_path'], self))
        menu.addAction(act_sys)
        
        act_ver = Action(FIF.HISTORY, "版本历史")
        act_ver.triggered.connect(lambda: FileVersionDialog(data, self.project['id'], self.module, self).exec_())
        menu.addAction(act_ver)
        
        menu.addSeparator()
        
        act_del = Action(FIF.DELETE, "移除")
        def _delete():
            db.delete_project_file(data['id'])
            self.load_files()
        act_del.triggered.connect(_delete)
        menu.addAction(act_del)
        
        menu.exec(self.file_list.mapToGlobal(pos)) # type: ignore

    def _open_doc(self, item):
        data = item.data(Qt.UserRole)
        if not data: return
        path = data['file_path']
        from PySide6.QtWidgets import QWidget
        parent = self.parent()
        while parent and not hasattr(parent, 'show_wps_preview'):
            parent = parent.parent()
        if parent:
            parent.show_wps_preview(path)
        else:
            open_file(path, self)
