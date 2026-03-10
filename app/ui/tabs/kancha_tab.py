"""
勘察阶段标签页 — 苹果风格，完全主题感知
重构版：使用 qfluentwidgets 提供原生支持的表单与列表控件
"""
import os
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFrame,
    QListWidgetItem, QAbstractItemView
)
from PySide6.QtCore import Qt, QDate, Signal
from PySide6.QtGui import QColor, QFont

from qfluentwidgets import (
    PushButton, PrimaryPushButton, TransparentPushButton,
    ListWidget, CalendarPicker, TextEdit, LineEdit,
    CaptionLabel, BodyLabel, SubtitleLabel, ImageLabel,
    MessageBox, RoundMenu, Action, FluentIcon as FIF,
    CardWidget, SimpleCardWidget
)

import app.database as db
from app.ui.widgets import FileDropArea
from app.modules.file_manager import (
    open_file, get_file_type, get_file_size_str, copy_to_project_dir
)


class KanChaTab(QWidget):
    """勘察阶段：资料收集联动"""
    status_changed = Signal(str)

    def __init__(self, project: dict, parent=None):
        super().__init__(parent)
        self.project = project
        self._is_loaded = False
        self.setup_ui()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._is_loaded:
            self.load_data()
            self._is_loaded = True

    def setup_ui(self):
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setObjectName("KanchaTabContainer")

        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(16)

        # ── 左侧勘察信息面板（采用卡片） ──
        info_panel = CardWidget(self)
        info_panel.setFixedWidth(300)
        
        info_layout = QVBoxLayout(info_panel)
        info_layout.setContentsMargins(20, 20, 20, 20)
        info_layout.setSpacing(16)

        # 标题
        header_lbl = SubtitleLabel("勘察信息")
        info_layout.addWidget(header_lbl)
        info_layout.addSpacing(8)

        # 勘察日期 (改用 CalendarPicker)
        info_layout.addWidget(BodyLabel("勘察日期"))
        self.date_picker = CalendarPicker(self)
        self.date_picker.setDate(QDate.currentDate())
        info_layout.addWidget(self.date_picker)

        # 勘察地点 (改用 LineEdit)
        info_layout.addWidget(BodyLabel("勘察地点"))
        self.location_edit = LineEdit(self)
        self.location_edit.setPlaceholderText("输入地点...")
        self.location_edit.setClearButtonEnabled(True)
        info_layout.addWidget(self.location_edit)

        # 勘察人员
        info_layout.addWidget(BodyLabel("勘察人员"))
        self.surveyor_edit = LineEdit(self)
        self.surveyor_edit.setPlaceholderText("输入人员姓名...")
        self.surveyor_edit.setClearButtonEnabled(True)
        info_layout.addWidget(self.surveyor_edit)

        # 摘要备注
        info_layout.addWidget(BodyLabel("勘察摘要"))
        self.note_edit = TextEdit(self)
        self.note_edit.setPlaceholderText("记录勘察要点...")
        info_layout.addWidget(self.note_edit)

        # 保存按钮
        save_btn = PrimaryPushButton(FIF.SAVE, "保存记录")
        save_btn.setMinimumWidth(100)
        save_btn.clicked.connect(self.save_record)
        info_layout.addWidget(save_btn)
        
        info_layout.addStretch()
        main_layout.addWidget(info_panel)

        # ── 右侧文件列表 ──
        right = QWidget(self)
        r_layout = QVBoxLayout(right)
        r_layout.setContentsMargins(0, 0, 0, 0)
        r_layout.setSpacing(12)

        # 操作栏
        action_bar = QHBoxLayout()
        action_bar.setSpacing(8)

        add_btn = PrimaryPushButton(FIF.ADD, "添加资料")
        add_btn.setMinimumWidth(100)
        add_btn.clicked.connect(self.add_files_dialog)

        add_folder_btn = PushButton(FIF.FOLDER_ADD, "批量导入")
        add_folder_btn.setMinimumWidth(100)
        add_folder_btn.clicked.connect(self.add_folder)

        self.count_lbl = CaptionLabel("0 项资料")
        self.count_lbl.setTextColor(Qt.gray, Qt.gray)
        
        action_bar.addWidget(add_btn)
        action_bar.addWidget(add_folder_btn)
        action_bar.addStretch()
        action_bar.addWidget(self.count_lbl)
        
        r_layout.addLayout(action_bar)

        # 拖拽区 - 虽然是手写的 Widget, 但只处理 drop，UI由类内部定义
        self.drop_area = FileDropArea("拖入勘察资料（照片、文档、数据）")
        self.drop_area.files_dropped.connect(self._add_files)
        r_layout.addWidget(self.drop_area)

        # 文件列表: 改用 ListWidget
        self.file_list = ListWidget(self)
        self.file_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.file_list.customContextMenuRequested.connect(self.show_context_menu)
        self.file_list.itemDoubleClicked.connect(self.on_item_double_clicked)
        r_layout.addWidget(self.file_list)
        
        main_layout.addWidget(right, 1)

    def load_data(self):
        rec = db.get_survey_record(self.project['id'])
        if rec:
            if rec.get('survey_date'):
                try:
                    self.date_picker.setDate(QDate.fromString(rec['survey_date'], "yyyy-MM-dd"))
                except Exception:
                    pass
            self.location_edit.setText(rec.get('location', ''))
            self.surveyor_edit.setText(rec.get('surveyor', ''))
            self.note_edit.setPlainText(rec.get('note', ''))
        self.load_files()

    def load_files(self):
        self.file_list.clear()
        files = db.get_project_files(self.project['id'], 'kancha')
        self.count_lbl.setText(f"{len(files)} 项资料")
        
        if not files:
            item = QListWidgetItem("暂无资料，请拖入或点击添加")
            item.setFlags(Qt.NoItemFlags)
            self.file_list.addItem(item)
            return
            
        for f in files:
            exists = os.path.exists(f['file_path'])
            ext = Path(f['file_path']).suffix.upper().lstrip('.') or 'FILE'
            size = get_file_size_str(f['file_path']) if exists else "文件丢失"
            
            line1 = f"[{ext}]  {f['file_name']}"
            line2 = f"         {size}"
            if not exists:
                line2 += "  ·  ⚠ 不存在"
                
            lw_item = QListWidgetItem(f"{line1}\n{line2}")
            lw_item.setData(Qt.UserRole, f)
            if not exists:
                lw_item.setForeground(QColor("#a4262c"))
            self.file_list.addItem(lw_item)

    def save_record(self):
        db.save_survey_record(self.project['id'], {
            'survey_date': self.date_picker.getDate().toString("yyyy-MM-dd"),
            'location': self.location_edit.text().strip(),
            'surveyor': self.surveyor_edit.text().strip(),
            'note': self.note_edit.toPlainText().strip(),
        })
        from qfluentwidgets import InfoBar, InfoBarPosition
        InfoBar.success("保存成功", "勘察记录已保存", duration=2000, parent=self.window(), position=InfoBarPosition.TOP)

    def add_files_dialog(self):
        from PySide6.QtWidgets import QFileDialog
        files, _ = QFileDialog.getOpenFileNames(self, "选择勘察资料", "", "所有文件 (*.*)")
        if files:
            self._add_files(files)

    def add_folder(self):
        from PySide6.QtWidgets import QFileDialog
        folder = QFileDialog.getExistingDirectory(self, "选择文件夹批量导入")
        if not folder:
            return
        paths = [os.path.join(r, f) for r, _, fs in os.walk(folder) for f in fs]
        if paths:
            self._add_files(paths)

    def _add_files(self, paths: list):
        save_dir = self.project.get('save_dir', '')
        for path in paths:
            dest = copy_to_project_dir(path, save_dir, '勘察') if save_dir else path
            db.add_project_file({
                'project_id': self.project['id'], 'module': 'kancha',
                'category': '勘察资料', 'file_name': Path(dest).name,
                'file_path': dest, 'file_type': get_file_type(dest), 'version': 'v1.0',
            })
        self.load_files()

    def show_context_menu(self, pos):
        item = self.file_list.itemAt(pos)
        if not item:
            return
        data = item.data(Qt.UserRole)
        if not data:
            return
            
        menu = RoundMenu(parent=self.file_list)
        
        a_open = Action(FIF.PLAY, "打开文件", self)
        menu.addAction(a_open)
        
        menu.addSeparator()
        
        a_del = Action(FIF.DELETE, "移除记录", self)
        menu.addAction(a_del)
        
        action = menu.exec(self.file_list.mapToGlobal(pos))
        
        if action == a_open:
            open_file(data['file_path'], self)
        elif action == a_del:
            w = MessageBox("确认", f"移除：{data['file_name']}？", self.window())
            if w.exec():
                db.delete_project_file(data['id'])
                self.load_files()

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
