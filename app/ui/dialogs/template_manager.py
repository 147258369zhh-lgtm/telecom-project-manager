"""
模板管理对话框 — 创建/编辑模板，支持文件名模式定义和模板文件上传
"""
import os
import shutil
from pathlib import Path
from PySide6.QtCore import Qt

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QLineEdit, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView,
    QMessageBox, QInputDialog, QFileDialog, QComboBox,
    QTextEdit, QSplitter, QWidget, QFrame, QTabWidget
)
from PySide6.QtGui import QColor, QFont

import app.database as db
from app.config import APP_DATA_DIR
from app.ui.styles import get_theme_colors as _c

from qfluentwidgets import (
    PushButton, PrimaryPushButton, TransparentPushButton,
    ListWidget, TableWidget, LineEdit, TextEdit,
    SubtitleLabel, BodyLabel, CaptionLabel,
    Dialog, MessageBox, FluentIcon as FIF,
    Action, RoundMenu, setTheme, Theme
)

TEMPLATE_STORE = APP_DATA_DIR / "templates"
CATEGORIES = ["前期文件", "中期文件", "后期文件"]
PLACEHOLDERS = "{项目名称} {项目编号} {项目类型} {地市} {日期} {文件标签}"


# 移除过时的 _mk_btn 硬编码样式，改用 Fluent 标准类


class TemplateManagerDialog(QDialog):
    """模板管理主对话框"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("模板管理")
        self.setMinimumSize(780, 560)
        self.current_template_id = None
        TEMPLATE_STORE.mkdir(parents=True, exist_ok=True)
        self.setup_ui()
        self.load_templates()

    def setup_ui(self):
        main = QHBoxLayout(self)
        main.setSpacing(0)
        main.setContentsMargins(0, 0, 0, 0)

        # ── 左侧模板列表 ──
        left_panel = QFrame(self)
        left_panel.setFixedWidth(240)
        left_panel.setObjectName("left_panel")
        ll = QVBoxLayout(left_panel)
        ll.setContentsMargins(16, 24, 16, 24)
        ll.setSpacing(16)

        title = SubtitleLabel("我的模板", left_panel)
        ll.addWidget(title)

        self.tpl_list = ListWidget(left_panel)
        self.tpl_list.currentItemChanged.connect(self.on_template_selected)
        ll.addWidget(self.tpl_list)

        # 左下按钮
        bl = QHBoxLayout()
        bl.setSpacing(8)
        self.new_btn = PrimaryPushButton(FIF.ADD, "新建", left_panel)
        self.new_btn.clicked.connect(self.new_template)
        self.del_btn = PushButton(FIF.DELETE, "删除", left_panel)
        self.del_btn.clicked.connect(self.del_template)
        bl.addWidget(self.new_btn)
        bl.addWidget(self.del_btn)
        ll.addLayout(bl)

        main.addWidget(left_panel)

        # ── 右侧编辑区 ──
        self.right_panel = QFrame(self)
        rl = QVBoxLayout(self.right_panel)
        rl.setContentsMargins(32, 24, 32, 24)
        rl.setSpacing(20)

        # 基本信息
        info_row = QHBoxLayout()
        self.name_edit = LineEdit(self.right_panel)
        self.name_edit.setPlaceholderText("请输入模板名称...")
        self.name_save_btn = PrimaryPushButton("保存名称", self.right_panel)
        self.name_save_btn.clicked.connect(self.save_template_info)
        info_row.addWidget(BodyLabel("模板名称："))
        info_row.addWidget(self.name_edit, 1)
        info_row.addWidget(self.name_save_btn)
        rl.addLayout(info_row)

        # 占位符说明
        ph_card = QFrame(self.right_panel)
        ph_card.setStyleSheet("background: rgba(128,128,128,0.05); border-radius: 6px;")
        ph_lay = QVBoxLayout(ph_card)
        ph_txt = CaptionLabel(f"📌 常用占位符：{PLACEHOLDERS}", ph_card)
        ph_txt.setWordWrap(True)
        ph_lay.addWidget(ph_txt)
        rl.addWidget(ph_card)

        # 文件条目表格
        rl.addWidget(SubtitleLabel("模板工作项配置"))

        self.file_table = TableWidget(self.right_panel)
        self.file_table.setColumnCount(4)
        self.file_table.setHorizontalHeaderLabels(["阶段", "文件类型标签", "文件名重命名模式", "关联原始模板文件"])
        self.file_table.setColumnWidth(0, 100)
        self.file_table.setColumnWidth(1, 140)
        self.file_table.setColumnWidth(2, 260)
        self.file_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.file_table.setAlternatingRowColors(True)
        rl.addWidget(self.file_table)

        # 条目操作按钮
        op_row = QHBoxLayout()
        self.add_row_btn = PushButton(FIF.ADD, "添加条目", self.right_panel)
        self.add_row_btn.clicked.connect(self.add_file_row)
        self.del_row_btn = PushButton(FIF.DELETE, "删除选中", self.right_panel)
        self.del_row_btn.clicked.connect(self.del_file_row)
        self.upload_tpl_btn = PushButton(FIF.UP, "上传文件", self.right_panel)
        self.upload_tpl_btn.clicked.connect(self.upload_template_file)
        self.save_all_btn = PrimaryPushButton(FIF.SAVE, "保存所有配置", self.right_panel)
        self.save_all_btn.clicked.connect(self.save_all_rows)
        
        op_row.addWidget(self.add_row_btn)
        op_row.addWidget(self.del_row_btn)
        op_row.addWidget(self.upload_tpl_btn)
        op_row.addStretch()
        op_row.addWidget(self.save_all_btn)
        rl.addLayout(op_row)

        # 底部提示与关闭
        hint = CaptionLabel("双击「文件名模式」可直接编辑；上传原始模板后，新项目将自动按规则生成带数据的副本。")
        hint.setStyleSheet("color: #7a90a8; padding-top: 8px;")
        rl.addWidget(hint)
        
        btn_box = QHBoxLayout()
        btn_box.addStretch()
        self.close_btn = PushButton("关 闭", self.right_panel)
        self.close_btn.setFixedWidth(120)
        self.close_btn.clicked.connect(self.accept)
        btn_box.addWidget(self.close_btn)
        rl.addLayout(btn_box)

        main.addWidget(self.right_panel, 1)

        # 初始状态
        self.right_panel.setEnabled(False)

    def load_templates(self):
        self.tpl_list.clear()
        for t in db.get_all_templates():
            it = QListWidgetItem(t['name'])
            it.setData(Qt.UserRole, t)
            self.tpl_list.addItem(it)

    def on_template_selected(self, cur, prev):
        if not cur:
            self.right_panel.setEnabled(False)
            return
        t = cur.data(Qt.UserRole)
        self.current_template_id = t['id']
        self.name_edit.setText(t['name'])
        self.right_panel.setEnabled(True)
        self.load_file_rows()

    def load_file_rows(self):
        if not self.current_template_id:
            return
        files = db.get_template_files(self.current_template_id)
        self.file_table.setRowCount(len(files))
        for row, f in enumerate(files):
            self.file_table.setItem(row, 0, QTableWidgetItem(f['category']))
            self.file_table.setItem(row, 1, QTableWidgetItem(f['file_label']))
            self.file_table.setItem(row, 2, QTableWidgetItem(f.get('file_name_pattern', '')))
            src = f.get('source_path', '')
            src_display = Path(src).name if src else "（未上传）"
            it = QTableWidgetItem(src_display)
            it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            it.setData(Qt.UserRole, f)
            it.setForeground(QColor(_c()['success'] if src else _c()['text_muted']))
            self.file_table.setItem(row, 3, it)

    def new_template(self):
        name, ok = QInputDialog.getText(self, "新建模板", "模板名称：")
        if ok and name.strip():
            tid = db.create_template(name.strip())
            self.load_templates()
            # 选中新建的
            for i in range(self.tpl_list.count()):
                it = self.tpl_list.item(i)
                if it.data(Qt.UserRole)['id'] == tid:
                    self.tpl_list.setCurrentItem(it)
                    break

    def del_template(self):
        item = self.tpl_list.currentItem()
        if not item:
            return
        t = item.data(Qt.UserRole)
        if QMessageBox.question(self, "删除确认", f"删除模板「{t['name']}」？",
                                QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            db.delete_template(t['id'])
            self.current_template_id = None
            self.right_panel.setEnabled(False)
            self.load_templates()

    def save_template_info(self):
        if not self.current_template_id:
            return
        name = self.name_edit.text().strip()
        if not name:
            return
        db.update_template(self.current_template_id, name)
        self.load_templates()

    def add_file_row(self):
        if not self.current_template_id:
            return
        c = _c()
        row = self.file_table.rowCount()
        cat, ok = QInputDialog.getItem(self, "阶段分类", "选择阶段：", CATEGORIES, 0, False)
        if not ok:
            return
        label, ok2 = QInputDialog.getText(self, "文件标签", "输入文件标签名（如：设计说明）：")
        if not ok2 or not label.strip():
            return
        db.save_template_file(self.current_template_id, {
            'category': cat, 'file_label': label.strip(),
            'file_name_pattern': f"{{项目名称}}_{label.strip()}_{{日期}}",
            'sort_order': row,
        })
        self.load_file_rows()

    def del_file_row(self):
        rows = list(set(idx.row() for idx in self.file_table.selectedIndexes()))
        if not rows:
            return
        for row in sorted(rows, reverse=True):
            it = self.file_table.item(row, 3)
            if it:
                f = it.data(Qt.UserRole)
                if f and f.get('id'):
                    db.delete_template_file(f['id'])
        self.load_file_rows()

    def save_all_rows(self):
        if not self.current_template_id:
            return
        existing = {f['id']: f for f in db.get_template_files(self.current_template_id)}
        for row in range(self.file_table.rowCount()):
            it3 = self.file_table.item(row, 3)
            if not it3:
                continue
            f = it3.data(Qt.UserRole)
            if not f:
                continue
            pattern = (self.file_table.item(row, 2) or QTableWidgetItem()).text().strip()
            db.save_template_file(self.current_template_id, {
                'id': f.get('id'),
                'category': (self.file_table.item(row, 0) or QTableWidgetItem()).text(),
                'file_label': (self.file_table.item(row, 1) or QTableWidgetItem()).text(),
                'file_name_pattern': pattern,
                'source_path': f.get('source_path', ''),
                'sort_order': row,
            })
        self.load_file_rows()
        QMessageBox.information(self, "✓", "模板条目已保存")

    def upload_template_file(self):
        rows = list(set(idx.row() for idx in self.file_table.selectedIndexes()))
        if len(rows) != 1:
            QMessageBox.information(self, "提示", "请先选中一行，再上传该行的模板文件")
            return
        row = rows[0]
        it3 = self.file_table.item(row, 3)
        if not it3:
            return
        f = it3.data(Qt.UserRole)
        src, _ = QFileDialog.getOpenFileName(self, "选择模板文件", "", "所有文件 (*.*)")
        if not src:
            return
        dest_dir = TEMPLATE_STORE / str(self.current_template_id)
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = str(dest_dir / Path(src).name)
        shutil.copy2(src, dest)
        f['source_path'] = dest
        db.save_template_file(self.current_template_id, f)
        self.load_file_rows()


# ─── 套用模板工具函数 ──────────────────────────────────────────────────────────

def apply_template_to_project(template_id: int, project: dict, save_dir: str):
    """
    根据模板在项目存档目录生成文件（复制模板文件并按命名规则重命名）
    project: dict with keys name, code, city, project_type, created_date
    """
    if not template_id:
        return []
    files = db.get_template_files(template_id)
    created = []
    for f in files:
        pattern = f.get('file_name_pattern', f['file_label'])
        # 替换占位符
        fname = pattern
        fname = fname.replace("{项目名称}", project.get('name', ''))
        fname = fname.replace("{项目编号}", project.get('code', ''))
        fname = fname.replace("{项目类型}", project.get('project_type', ''))
        fname = fname.replace("{地市}", project.get('city', ''))
        fname = fname.replace("{日期}", project.get('created_date', '').replace('-', ''))
        fname = fname.replace("{文件标签}", f['file_label'])

        src = f.get('source_path', '')
        if src and os.path.exists(src) and save_dir:
            ext = Path(src).suffix
            dest_name = fname + ext
            cat_dir = Path(save_dir) / f['category']
            cat_dir.mkdir(parents=True, exist_ok=True)
            dest = str(cat_dir / dest_name)
            shutil.copy2(src, dest)
        else:
            # 无模板文件或没有设置目录：只在数据库记录一个占位条目（文件路径为空）
            dest = ""
            dest_name = fname

        # 写入数据库
        fid = db.add_project_file({
            'project_id': project['id'],
            'module': 'files',
            'category': f['category'],
            'file_name': dest_name,
            'file_path': dest,
            'file_type': Path(dest).suffix.lstrip('.') if dest else 'placeholder',
            'version': f['file_label'],
        })
        created.append(fid)
    return created
