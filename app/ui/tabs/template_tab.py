"""
模板管理页面 — 嵌入式 Tab 模式，支持创建/编辑模板、文件上传及重命名模式定义
"""
import os
import shutil
from pathlib import Path
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFrame,
    QListWidgetItem, QTableWidgetItem, QHeaderView, QInputDialog, QFileDialog
)
from PySide6.QtGui import QColor

import app.database as db
from app.config import APP_DATA_DIR
from app.ui.styles import get_theme_colors as _c

from qfluentwidgets import (
    PushButton, PrimaryPushButton, TransparentPushButton,
    ListWidget, TableWidget, LineEdit, 
    SubtitleLabel, BodyLabel, CaptionLabel,
    FluentIcon as FIF, InfoBar, InfoBarPosition
)

TEMPLATE_STORE = APP_DATA_DIR / "templates"
CATEGORIES = ["前期文件", "中期文件", "后期文件"]
PLACEHOLDERS = "{项目名称} {项目编号} {项目类型} {地市} {日期} {文件标签}"

class TemplateTab(QWidget):
    """模板管理嵌入式页面"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_template_id = None
        TEMPLATE_STORE.mkdir(parents=True, exist_ok=True)
        self.setup_ui()
        self.load_templates()

    def setup_ui(self):
        # 整体布局：左右分栏
        self.main_layout = QHBoxLayout(self)
        self.main_layout.setContentsMargins(12, 12, 12, 12)
        self.main_layout.setSpacing(12)

        # ── 左侧模板列表 (Master) ──
        left_panel = QFrame(self)
        left_panel.setFixedWidth(240)
        left_panel.setObjectName("TemplateLeftPanel")
        # 借鉴 Fluent 风格：稍微加点背景区分
        left_panel.setStyleSheet("QFrame#TemplateLeftPanel { background: rgba(0,0,0,0.02); border-radius: 8px; }")
        
        ll = QVBoxLayout(left_panel)
        ll.setContentsMargins(12, 16, 12, 16)
        ll.setSpacing(10)

        title = SubtitleLabel("我的模板", left_panel)
        ll.addWidget(title)

        self.tpl_list = ListWidget(left_panel)
        self.tpl_list.currentItemChanged.connect(self.on_template_selected)
        ll.addWidget(self.tpl_list)

        # 左下操作按钮
        bl = QHBoxLayout()
        bl.setSpacing(8)
        self.new_btn = PrimaryPushButton(FIF.ADD, "新建", left_panel)
        self.new_btn.clicked.connect(self.new_template)
        self.del_btn = PushButton(FIF.DELETE, "删除", left_panel)
        self.del_btn.clicked.connect(self.del_template)
        bl.addWidget(self.new_btn)
        bl.addWidget(self.del_btn)
        ll.addLayout(bl)

        self.main_layout.addWidget(left_panel)

        # ── 右侧编辑区 (Detail) ──
        self.right_panel = QFrame(self)
        self.right_panel.setObjectName("TemplateRightPanel")
        self.right_panel.setStyleSheet("QFrame#TemplateRightPanel { background: transparent; }")
        
        rl = QVBoxLayout(self.right_panel)
        rl.setContentsMargins(8, 0, 8, 0) # 内部不再需要大边距，底座已有
        rl.setSpacing(16)

        # 1. 顶部标题栏 + 名称修改
        info_card = QWidget()
        info_lay = QHBoxLayout(info_card)
        info_lay.setContentsMargins(0, 0, 0, 0)
        
        self.name_edit = LineEdit()
        self.name_edit.setPlaceholderText("请输入模板名称...")
        self.name_save_btn = PrimaryPushButton(FIF.SAVE, "保存名称")
        self.name_save_btn.clicked.connect(self.save_template_info)
        
        info_lay.addWidget(BodyLabel("当前模板："))
        info_lay.addWidget(self.name_edit, 1)
        info_lay.addWidget(self.name_save_btn)
        rl.addWidget(info_card)

        # 2. 占位符图解卡片
        ph_card = QFrame()
        ph_card.setStyleSheet("background: rgba(128,128,128,0.05); border-radius: 6px;")
        ph_lay = QVBoxLayout(ph_card)
        ph_txt = CaptionLabel(f"🚀 核心占位符：{PLACEHOLDERS}", ph_card)
        ph_txt.setWordWrap(True)
        ph_lay.addWidget(ph_txt)
        rl.addWidget(ph_card)

        # 3. 核心配置列表
        rl.addWidget(SubtitleLabel("模板工作项配置"))

        self.file_table = TableWidget()
        self.file_table.setColumnCount(4)
        self.file_table.setHorizontalHeaderLabels(["阶段", "文件类型标签", "文件名重命名模式", "关联原始模板文件"])
        self.file_table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.file_table.setColumnWidth(0, 100)
        self.file_table.setColumnWidth(1, 140)
        self.file_table.setColumnWidth(2, 260)
        self.file_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.file_table.setAlternatingRowColors(True)
        rl.addWidget(self.file_table)

        # 4. 条目操作区
        op_row = QHBoxLayout()
        self.add_row_btn = PushButton(FIF.ADD, "添加单条配置")
        self.add_row_btn.clicked.connect(self.add_file_row)
        self.del_row_btn = PushButton(FIF.DELETE, "删除选中行")
        self.del_row_btn.clicked.connect(self.del_file_row)
        self.upload_tpl_btn = PushButton(FIF.UP, "上传原始文件")
        self.upload_tpl_btn.clicked.connect(self.upload_template_file)
        
        self.save_all_btn = PrimaryPushButton(FIF.SAVE, "保存所有变动")
        self.save_all_btn.clicked.connect(self.save_all_rows)
        
        op_row.addWidget(self.add_row_btn)
        op_row.addWidget(self.del_row_btn)
        op_row.addWidget(self.upload_tpl_btn)
        op_row.addStretch()
        op_row.addWidget(self.save_all_btn)
        rl.addLayout(op_row)

        # 提示语
        rl.addWidget(CaptionLabel("💡 工作流提示：双击「模式」可直接编辑。上传原始模板后，新建项目将自动按此规则生成文档副本。"))

        self.main_layout.addWidget(self.right_panel, 1)

        # 初始锁定状态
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
            self.current_template_id = None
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
            # 根据是否有文件显示颜色
            color = _c()['success'] if src else _c()['text_muted']
            it.setForeground(QColor(color))
            self.file_table.setItem(row, 3, it)

    def new_template(self):
        name, ok = QInputDialog.getText(self, "新建模板", "输入模板名称：")
        if ok and name.strip():
            tid = db.create_template(name.strip())
            self.load_templates()
            for i in range(self.tpl_list.count()):
                it = self.tpl_list.item(i)
                if it.data(Qt.UserRole)['id'] == tid:
                    self.tpl_list.setCurrentItem(it)
                    break

    def del_template(self):
        item = self.tpl_list.currentItem()
        if not item: return
        t = item.data(Qt.UserRole)
        # TODO: 使用 Fluent MessageBox 替换
        from qfluentwidgets import MessageBox
        m = MessageBox("确认删除", f"确实要移除模板「{t['name']}」吗？此操作不可撤销。", self.window())
        if m.exec():
            db.delete_template(t['id'])
            self.current_template_id = None
            self.right_panel.setEnabled(False)
            self.load_templates()

    def save_template_info(self):
        if not self.current_template_id: return
        name = self.name_edit.text().strip()
        if not name: return
        db.update_template(self.current_template_id, name)
        self.load_templates()
        InfoBar.success("保存成功", "模板基本信息已更新", parent=self.window())

    def add_file_row(self):
        if not self.current_template_id: return
        cat, ok = QInputDialog.getItem(self, "分类", "选择阶段分类：", CATEGORIES, 0, False)
        if not ok: return
        label, ok2 = QInputDialog.getText(self, "标签", "输入显示标签（如：前期踏勘报告）：")
        if not ok2 or not label.strip(): return
        
        db.save_template_file(self.current_template_id, {
            'category': cat, 'file_label': label.strip(),
            'file_name_pattern': f"{{项目名称}}_{label.strip()}_{{日期}}",
            'sort_order': self.file_table.rowCount(),
        })
        self.load_file_rows()

    def del_file_row(self):
        rows = list(set(idx.row() for idx in self.file_table.selectedIndexes()))
        if not rows: return
        for row in sorted(rows, reverse=True):
            it = self.file_table.item(row, 3)
            if it:
                f = it.data(Qt.UserRole)
                if f and f.get('id'):
                    db.delete_template_file(f['id'])
        self.load_file_rows()

    def save_all_rows(self):
        if not self.current_template_id: return
        for row in range(self.file_table.rowCount()):
            it3 = self.file_table.item(row, 3)
            if not it3: continue
            f = it3.data(Qt.UserRole)
            if not f: continue
            
            db.save_template_file(self.current_template_id, {
                'id': f.get('id'),
                'category': (self.file_table.item(row, 0) or QTableWidgetItem()).text(),
                'file_label': (self.file_table.item(row, 1) or QTableWidgetItem()).text(),
                'file_name_pattern': (self.file_table.item(row, 2) or QTableWidgetItem()).text().strip(),
                'source_path': f.get('source_path', ''),
                'sort_order': row,
            })
        self.load_file_rows()
        InfoBar.success("保存成功", "所有工作项配置已同步到本地数据库", 
                        position=InfoBarPosition.TOP, parent=self.window())

    def upload_template_file(self):
        rows = list(set(idx.row() for idx in self.file_table.selectedIndexes()))
        if len(rows) != 1:
            InfoBar.warning("提示", "请先在表格中选中具体的一行，再上传关联文件", parent=self.window())
            return
        row = rows[0]
        it3 = self.file_table.item(row, 3)
        if not it3: return
        f = it3.data(Qt.UserRole)
        
        src, _ = QFileDialog.getOpenFileName(self, "选择原始模板文件", "", "所有文件 (*.*)")
        if not src: return
        
        dest_dir = TEMPLATE_STORE / str(self.current_template_id)
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = str(dest_dir / Path(src).name)
        shutil.copy2(src, dest)
        
        f['source_path'] = dest
        db.save_template_file(self.current_template_id, f)
        self.load_file_rows()
        InfoBar.success("上传成功", f"文件 {Path(src).name} 已存入本地仓库", parent=self.window())
