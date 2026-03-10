"""
联动模块 v4 — 规则编辑 + 规则库 + 执行
重构版：完美融入 qfluentwidgets 样式规范布局
"""
import os
import json
from pathlib import Path
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QHeaderView, QAbstractItemView,
    QButtonGroup, QStackedWidget, QTableWidgetItem, QListWidgetItem, QSizePolicy,
    QDialog
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QColor

from qfluentwidgets import (
    PushButton, PrimaryPushButton, TransparentPushButton,
    ListWidget, TableWidget, ComboBox, LineEdit, MessageBoxBase,
    MessageBox, CaptionLabel, BodyLabel, SubtitleLabel,
    RadioButton, FluentIcon as FIF, CardWidget,
    ToolButton
)

import app.database as db
from app.modules.linkage_engine import execute_linkage
from app.modules.file_manager import open_file


def _get_excel_sheets(path: str) -> list:
    """读取 Excel/WPS 文件所有 Sheet 名称（支持 openpyxl + xlrd 双引擎）"""
    if not path or not os.path.exists(path):
        return []
    ext = Path(path).suffix.lower()
    if ext not in ('.xlsx', '.xls', '.xlsm', '.et', '.xltx', '.xltm'):
        return []

    # 1. 先用 openpyxl（支持 .xlsx / .xlsm / WPS 新格式）
    if ext in ('.xlsx', '.xlsm', '.xltx', '.xltm', '.et'):
        try:
            import openpyxl
            wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
            sheets = list(wb.sheetnames)
            wb.close()
            if sheets:
                return sheets
        except Exception:
            pass

    # 2. 对 .xls / .et 或 openpyxl 失败时，用 xlrd（支持 WPS 的 .xls）
    try:
        import xlrd
        wb = xlrd.open_workbook(path, on_demand=True)
        return wb.sheet_names()
    except Exception:
        pass

    return []


# ═══════════════════════════════════════════════════════════════════════════════
#  Excel Sheet + 单元格 选择器组件
# ═══════════════════════════════════════════════════════════════════════════════

class ExcelCellPicker(QWidget):
    """Sheet 下拉 + 单元格输入 的复合组件"""
    def __init__(self, sheets=None, placeholder='如: B2', parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        self._sheet_combo = ComboBox(self)
        self._sheet_combo.setMinimumWidth(150)

        if sheets:
            self._sheet_combo.addItems(sheets)
        else:
            self._sheet_combo.setPlaceholderText('Sheet名（手动输入）')

        lbl = BodyLabel('单元格:', self)

        self._cell_edit = LineEdit(self)
        self._cell_edit.setFixedWidth(100)
        self._cell_edit.setPlaceholderText(placeholder)
        self._cell_edit.setClearButtonEnabled(True)

        layout.addWidget(self._sheet_combo)
        layout.addWidget(lbl)
        layout.addWidget(self._cell_edit)
        layout.addStretch()

    def set_sheets(self, sheets: list):
        self._sheet_combo.clear()
        if sheets:
            self._sheet_combo.addItems(sheets)
        else:
            self._sheet_combo.setPlaceholderText('Sheet名（手动输入）')

    def get_address(self) -> str:
        """返回 Sheet1!B2 格式"""
        sheet = self._sheet_combo.text() if hasattr(self._sheet_combo, 'text') else self._sheet_combo.currentText().strip()
        cell = self._cell_edit.text().strip().upper()
        if sheet and cell:
            return f"{sheet}!{cell}"
        return cell

    def set_address(self, addr: str):
        """解析 Sheet1!B2 格式加载"""
        if '!' in addr:
            sheet, cell = addr.split('!', 1)
            sheet = sheet.strip().strip("'\"")
            idx = self._sheet_combo.findText(sheet)
            if idx >= 0:
                self._sheet_combo.setCurrentIndex(idx)
            else:
                self._sheet_combo.setText(sheet) if hasattr(self._sheet_combo, 'setText') else self._sheet_combo.setCurrentText(sheet)
            self._cell_edit.setText(cell.strip())
        else:
            self._cell_edit.setText(addr.strip())

    def is_valid(self) -> bool:
        return bool(self._cell_edit.text().strip())


# ═══════════════════════════════════════════════════════════════════════════════
#  指令编辑对话框
# ═══════════════════════════════════════════════════════════════════════════════

class InstructionEditorDialog(QDialog):
    """编辑单条修改指令（基于标准 QDialog）"""

    TYPES = [
        ('word_replace',   'Word 搜索替换'),
        ('excel_write',    'Excel 单元格写入'),
        ('filename_field', '文件名联动'),
    ]
    SOURCE_TYPES = [
        ('fixed',       '固定文本'),
        ('excel_cell',  'Excel 单元格'),
        ('word_search', 'Word 段落搜索'),
    ]

    def __init__(self, instr_data=None, main_doc_path='', src_doc_path='', parent=None):
        super().__init__(parent)
        self.setWindowTitle("修改指令编辑")
        self.setMinimumWidth(600)
        self.instr_data = dict(instr_data) if instr_data else {}
        self.main_doc_path = main_doc_path
        self.src_doc_path = src_doc_path
        self._main_sheets = _get_excel_sheets(main_doc_path)
        self._src_sheets = _get_excel_sheets(src_doc_path)
        self._build_ui()
        if self.instr_data:
            self._load()

    def _build_ui(self):
        root = QVBoxLayout()
        root.setSpacing(16)

        # ── 操作类型 ──────────────────────────────────────────────────────────
        root.addWidget(SubtitleLabel("操作类型"))
        type_lay = QHBoxLayout()
        type_lay.setSpacing(24)
        self._type_bg = QButtonGroup(self)
        for key, label in self.TYPES:
            rb = RadioButton(label, self)
            rb.setProperty('key', key)
            self._type_bg.addButton(rb)
            type_lay.addWidget(rb)
        type_lay.addStretch()
        self._type_bg.buttons()[0].setChecked(True)
        self._type_bg.buttonClicked.connect(self._on_type)
        root.addLayout(type_lay)

        # ── 目标位置 ──────────────────────────────────────────────────────────
        root.addWidget(SubtitleLabel("目标位置"))
        target_lay = QVBoxLayout()
        target_lay.setSpacing(8)

        self._target_lbl = BodyLabel('Word 中被替换的旧文字：', self)
        target_lay.addWidget(self._target_lbl)

        self._target_stack = QStackedWidget(self)

        self._target_text_edit = LineEdit(self)
        self._target_text_edit.setPlaceholderText('如: {项目名称} 或 模板')
        self._target_text_edit.setClearButtonEnabled(True)
        self._target_stack.addWidget(self._target_text_edit)

        self._target_cell_picker = ExcelCellPicker(self._main_sheets, '如: B2', self)
        self._target_stack.addWidget(self._target_cell_picker)

        target_lay.addWidget(self._target_stack)

        self._target_no_sheet_lbl = CaptionLabel('⚠️ 未检测到Sheet（被修改文档未选或非Excel），可手动输入Sheet名', self)
        self._target_no_sheet_lbl.setTextColor(Qt.darkYellow, Qt.darkYellow)
        self._target_no_sheet_lbl.hide()
        target_lay.addWidget(self._target_no_sheet_lbl)
        
        root.addLayout(target_lay)

        # ── 数据来源 ──────────────────────────────────────────────────────────
        root.addWidget(SubtitleLabel("数据来源"))
        src_lay = QVBoxLayout()
        src_lay.setSpacing(8)

        src_type_row = QHBoxLayout()
        src_type_row.setSpacing(24)
        self._src_bg = QButtonGroup(self)
        for key, label in self.SOURCE_TYPES:
            rb = RadioButton(label, self)
            rb.setProperty('key', key)
            self._src_bg.addButton(rb)
            src_type_row.addWidget(rb)
        src_type_row.addStretch()
        self._src_bg.buttons()[0].setChecked(True)
        self._src_bg.buttonClicked.connect(self._on_src)
        src_lay.addLayout(src_type_row)

        self._src_stack = QStackedWidget(self)

        self._fixed_edit = LineEdit(self)
        self._fixed_edit.setPlaceholderText('直接输入替换值')
        self._fixed_edit.setClearButtonEnabled(True)
        self._src_stack.addWidget(self._fixed_edit)

        self._src_cell_picker = ExcelCellPicker(self._src_sheets, '如: B2', self)
        self._src_stack.addWidget(self._src_cell_picker)

        self._word_src_edit = LineEdit(self)
        self._word_src_edit.setPlaceholderText('输入关键词，读取包含该词的段落全文')
        self._word_src_edit.setClearButtonEnabled(True)
        self._src_stack.addWidget(self._word_src_edit)

        src_lay.addWidget(self._src_stack)

        self._src_no_sheet_lbl = CaptionLabel('⚠️ 未检测到Sheet（数据来源文档未选或非Excel），可手动输入Sheet名', self)
        self._src_no_sheet_lbl.setTextColor(Qt.darkYellow, Qt.darkYellow)
        self._src_no_sheet_lbl.hide()
        src_lay.addWidget(self._src_no_sheet_lbl)

        root.addLayout(src_lay)

        # ── 提示 ──────────────────────────────────────────────────────────────
        self._hint_lbl = BodyLabel('', self)
        self._hint_lbl.setTextColor(Qt.gray, Qt.gray)
        root.addWidget(self._hint_lbl)

        # 按鈕行
        btn_row = QHBoxLayout()
        self._cancel_btn = PushButton("取 消")
        self._cancel_btn.clicked.connect(self.reject)
        self._yes_btn = PrimaryPushButton("确 认")
        self._yes_btn.clicked.connect(self._save)
        btn_row.addStretch()
        btn_row.addWidget(self._cancel_btn)
        btn_row.addWidget(self._yes_btn)
        root.addLayout(btn_row)

        self.setLayout(root)

        self._on_type()
        self._on_src()
        self._update_hint()

    def _on_type(self):
        key = self._type_bg.checkedButton().property('key')
        labels = {
            'word_replace':   'Word 中被替换的旧文字：',
            'excel_write':    '写入目标（Sheet + 单元格）：',
            'filename_field': '文件名中被替换的字符串：',
        }
        self._target_lbl.setText(labels.get(key, ''))
        if key == 'excel_write':
            self._target_stack.setCurrentIndex(1)
            self._target_no_sheet_lbl.setVisible(not bool(self._main_sheets))
        else:
            self._target_stack.setCurrentIndex(0)
            self._target_no_sheet_lbl.hide()
            placeholders = {
                'word_replace':   '如: {项目名称} 或 广州项目',
                'filename_field': '如: 模板 或 文件名中需替换的部分',
            }
            self._target_text_edit.setPlaceholderText(placeholders.get(key, ''))
        self._update_hint()

    def _on_src(self):
        key = self._src_bg.checkedButton().property('key')
        idx_map = {'fixed': 0, 'excel_cell': 1, 'word_search': 2}
        self._src_stack.setCurrentIndex(idx_map.get(key, 0))
        self._src_no_sheet_lbl.setVisible(key == 'excel_cell' and not bool(self._src_sheets))
        self._update_hint()

    def _update_hint(self):
        itype_btn = self._type_bg.checkedButton()
        stype_btn = self._src_bg.checkedButton()
        if not itype_btn or not stype_btn:
            return
        itype = itype_btn.property('key')
        stype = stype_btn.property('key')
        hints = {
            ('word_replace',   'fixed'):       '💡 将 Word 文档中所有「旧文字」替换为指定的固定文本',
            ('word_replace',   'excel_cell'):  '💡 将 Word 文档中所有「旧文字」替换为数据来源 Excel 指定单元格的值',
            ('word_replace',   'word_search'): '💡 将 Word 文档中所有「旧文字」替换为数据来源 Word 中含关键词的段落全文',
            ('excel_write',    'fixed'):       '💡 将目标 Excel 指定单元格直接写入固定文本（保留单元格格式）',
            ('excel_write',    'excel_cell'):  '💡 将数据来源 Excel 指定单元格的值写入目标 Excel 指定单元格',
            ('excel_write',    'word_search'): '💡 将数据来源 Word 含关键词的段落写入目标 Excel 指定单元格',
            ('filename_field', 'fixed'):       '💡 将输出文件名中「替换词」改为固定文本，定制输出文件名',
            ('filename_field', 'excel_cell'):  '💡 将输出文件名中「替换词」改为数据来源 Excel 指定单元格的值',
            ('filename_field', 'word_search'): '💡 将输出文件名中「替换词」改为数据来源 Word 段落内容',
        }
        self._hint_lbl.setText(hints.get((itype, stype), ''))

    def _load(self):
        d = self.instr_data
        itype = d.get('instr_type', 'word_replace')
        for btn in self._type_bg.buttons():
            if btn.property('key') == itype:
                btn.setChecked(True)
        self._on_type()

        target = d.get('target_detail', '')
        if itype == 'excel_write':
            self._target_cell_picker.set_address(target)
        else:
            self._target_text_edit.setText(target)

        stype = d.get('source_type', 'fixed')
        for btn in self._src_bg.buttons():
            if btn.property('key') == stype:
                btn.setChecked(True)
        self._on_src()

        sdetail = d.get('source_detail', '')
        if stype == 'fixed':
            self._fixed_edit.setText(sdetail)
        elif stype == 'excel_cell':
            self._src_cell_picker.set_address(sdetail)
        elif stype == 'word_search':
            self._word_src_edit.setText(sdetail)

    def _save(self):
        itype = self._type_bg.checkedButton().property('key')
        stype = self._src_bg.checkedButton().property('key')

        if itype == 'excel_write':
            if not self._target_cell_picker.is_valid():
                MessageBox("请填写", "请填写目标单元格（如 B2）", self.window()).exec()
                return
            target = self._target_cell_picker.get_address()
        else:
            target = self._target_text_edit.text().strip()
            if not target:
                MessageBox("请填写", "请填写目标文字或名称", self.window()).exec()
                return

        if stype == 'fixed':
            sdetail = self._fixed_edit.text().strip()
        elif stype == 'excel_cell':
            if not self._src_cell_picker.is_valid():
                MessageBox("请填写", "请填写数据来源单元格（如 B2）", self.window()).exec()
                return
            sdetail = self._src_cell_picker.get_address()
        elif stype == 'word_search':
            sdetail = self._word_src_edit.text().strip()
            if not sdetail:
                MessageBox("请填写", "请填写 Word 关键词", self.window()).exec()
                return
        else:
            sdetail = ''

        self.instr_data = {
            'instr_type': itype,
            'target_detail': target,
            'source_type': stype,
            'source_detail': sdetail,
            'enabled': True,
        }
        self.accept()


# ═══════════════════════════════════════════════════════════════════════════════
#  规则库对话框
# ═══════════════════════════════════════════════════════════════════════════════

class RuleLibraryDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("全局规则库")
        self.setMinimumSize(540, 420)
        self.selected_rule = None
        self._build_ui()
        self._load()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        self._list = ListWidget(self)
        layout.addWidget(self._list)

        btn_row = QHBoxLayout()
        del_btn = PushButton(FIF.DELETE, "删除选中")
        del_btn.clicked.connect(self._delete)
        cancel_btn = PushButton("取 消")
        cancel_btn.clicked.connect(self.reject)
        import_btn = PrimaryPushButton(FIF.DOWNLOAD, "导 入")
        import_btn.clicked.connect(self._import)
        btn_row.addWidget(del_btn)
        btn_row.addStretch()
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(import_btn)
        layout.addLayout(btn_row)

    def _load(self):
        self._list.clear()
        for row in db.get_rule_library():
            desc = row.get('description', '') or '无描述'
            date = (row.get('updated_at', '') or '')[:10]
            item = QListWidgetItem(f"📋 {row['name']}   |  {desc}   [{date}]")
            item.setData(Qt.UserRole, row)
            self._list.addItem(item)

    def _delete(self):
        item = self._list.currentItem()
        if not item:
            return
        row = item.data(Qt.UserRole)
        w = MessageBox('确认', f"从规则库删除「{row['name']}」？", self.window())
        if w.exec():
            db.delete_rule_from_library(row['id'])
            self._load()

    def _import(self):
        item = self._list.currentItem()
        if not item:
            MessageBox('提示', '请先选择一条规则！', self.window()).exec()
            return
        self.selected_rule = item.data(Qt.UserRole)
        self.accept()


# ═══════════════════════════════════════════════════════════════════════════════
#  主联动标签页
# ═══════════════════════════════════════════════════════════════════════════════

class LinkageTab(QWidget):
    status_changed = Signal(str)

    def __init__(self, project: dict, parent=None):
        super().__init__(parent)
        self.project = project
        self.current_rule_id = None
        self.instructions = []
        self._is_loaded = False
        self._setup_ui()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._is_loaded:
            self._load_rule_groups()
            self._is_loaded = True

    # ── 布局 ──────────────────────────────────────────────────────────────────

    def _setup_ui(self):
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setObjectName("LinkageTabContainer")

        root = QHBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        # ── 左侧：方案列表 (采用 CardWidget 包裹) ─────────────────────────
        left = CardWidget(self)
        left.setFixedWidth(240)
        ll = QVBoxLayout(left)
        ll.setContentsMargins(12, 12, 12, 12)
        ll.setSpacing(8)

        title = SubtitleLabel('联动方案', self)
        ll.addWidget(title)

        self._group_list = ListWidget(self)
        self._group_list.currentItemChanged.connect(self._on_group_selected)
        ll.addWidget(self._group_list, 1)

        new_btn = PrimaryPushButton(FIF.ADD, '新建方案')
        new_btn.clicked.connect(self._new_group)
        ll.addWidget(new_btn)

        lib_btn = PushButton(FIF.DOWNLOAD, '从规则库导入')
        lib_btn.clicked.connect(self._import_from_lib)
        ll.addWidget(lib_btn)

        del_btn = PushButton(FIF.DELETE, '删除当前方案')
        del_btn.clicked.connect(self._del_group)
        ll.addWidget(del_btn)

        root.addWidget(left)

        # ── 中部：指令明细 ──────────────────────────────────────────────────
        self._mid_widget = QWidget(self)
        mid_lay = QVBoxLayout(self._mid_widget)
        mid_lay.setContentsMargins(0, 0, 0, 0)
        mid_lay.setSpacing(8)

        self._plan_lbl = SubtitleLabel('← 请选择或新建一个联动方案', self)
        mid_lay.addWidget(self._plan_lbl)

        # 使用 Fluent TableWidget
        self._table = TableWidget(self)
        self._table.setColumnCount(4)
        self._table.setHorizontalHeaderLabels(['操作类型', '目标位置', '数据来源', '来源详情'])
        
        # 调整表头宽度逻辑，使其与 FluentWidget 吻合
        hdr = self._table.horizontalHeader()
        hdr.setSectionResizeMode(QHeaderView.Interactive)
        self._table.setColumnWidth(0, 100)
        self._table.setColumnWidth(1, 140)
        self._table.setColumnWidth(2, 90)
        self._table.setColumnWidth(3, 140)
        hdr.setStretchLastSection(True)
        
        self._table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._table.setSelectionBehavior(QAbstractItemView.SelectRows)
        # 用原生的样式隐藏避免触发内部崩溃
        self._table.verticalHeader().hide()
        self._table.setBorderVisible(True)
        self._table.setBorderRadius(8)
        
        mid_lay.addWidget(self._table, 1)

        # 操作按钮区：改用双行布局防止挤压
        controls_group = QVBoxLayout()
        controls_group.setSpacing(12)
        
        # 第一行：指令编辑控制 (增/删/改/移)
        instr_bar = QHBoxLayout()
        instr_bar.setSpacing(8)
        
        add_btn = PrimaryPushButton(FIF.ADD, '添加指令')
        add_btn.setMinimumWidth(100)
        add_btn.clicked.connect(self._add_instr)
        instr_bar.addWidget(add_btn)

        edit_btn = PushButton(FIF.EDIT, '编辑选中')
        edit_btn.setMinimumWidth(100)
        edit_btn.clicked.connect(self._edit_instr)
        instr_bar.addWidget(edit_btn)

        del_i_btn = PushButton(FIF.DELETE, '删除选中')
        del_i_btn.setMinimumWidth(100)
        del_i_btn.clicked.connect(self._del_instr)
        instr_bar.addWidget(del_i_btn)

        instr_bar.addSpacing(12)
        up_btn = ToolButton(FIF.UP, self)
        up_btn.clicked.connect(self._move_up)
        instr_bar.addWidget(up_btn)

        down_btn = ToolButton(FIF.DOWN, self)
        down_btn.clicked.connect(self._move_down)
        instr_bar.addWidget(down_btn)
        
        instr_bar.addStretch()
        controls_group.addLayout(instr_bar)

        # 第二行：方案管理控制 (导出/保存)
        plan_bar = QHBoxLayout()
        plan_bar.setSpacing(8)
        
        export_lib_btn = PushButton(FIF.PLAY, '导出到规则库')
        export_lib_btn.setMinimumWidth(120)
        export_lib_btn.clicked.connect(self._export_to_lib)
        plan_bar.addWidget(export_lib_btn)
        
        plan_bar.addStretch()
        
        save_btn = PrimaryPushButton(FIF.SAVE, '保存当前方案')
        save_btn.setMinimumWidth(110)
        save_btn.clicked.connect(self._save_rules)
        plan_bar.addWidget(save_btn)
        
        controls_group.addLayout(plan_bar)
        mid_lay.addLayout(controls_group)

        self._mid_widget.setEnabled(False)
        root.addWidget(self._mid_widget, 1)

        # ── 右侧：执行区 ──────────────────────────────────────────────────
        right = CardWidget(self)
        right.setFixedWidth(280)
        rl = QVBoxLayout(right)
        rl.setContentsMargins(16, 16, 16, 16)
        rl.setSpacing(12)

        et = SubtitleLabel('执行替换', self)
        rl.addWidget(et)
        rl.addSpacing(4)

        # 被修改文档区
        rl.addWidget(BodyLabel('被修改文档', self))
        self._main_doc_combo = ComboBox(self)
        rl.addWidget(self._main_doc_combo)

        main_browse = PushButton(FIF.FOLDER, '从电脑选择文件')
        main_browse.clicked.connect(
            lambda: self._browse_file(self._main_doc_combo, '选择被修改文档')
        )
        rl.addWidget(main_browse)
        rl.addSpacing(16)

        # 数据来源文档区
        rl.addWidget(BodyLabel('数据来源文档', self))
        self._src_doc_combo = ComboBox(self)
        rl.addWidget(self._src_doc_combo)

        src_browse = PushButton(FIF.FOLDER, '从电脑选择文件')
        src_browse.clicked.connect(
            lambda: self._browse_file(self._src_doc_combo, '选择数据来源文档', add_none=True)
        )
        rl.addWidget(src_browse)

        rl.addStretch()

        tip = CaptionLabel('先在右侧选好文档，\n再添加指令可自动读取 Sheet 列表', self)
        tip.setTextColor(Qt.gray, Qt.gray)
        rl.addWidget(tip)
        rl.addSpacing(8)

        exec_btn = PrimaryPushButton(FIF.PLAY, '开始执行替换')
        exec_btn.clicked.connect(self._execute)
        rl.addWidget(exec_btn)

        exec_pdf_btn = PushButton(FIF.PRINT, '执行并导出 PDF')
        exec_pdf_btn.clicked.connect(self._execute_pdf)
        rl.addWidget(exec_pdf_btn)

        self._right_widget = right
        root.addWidget(right)

    # ── 工具方法 ──────────────────────────────────────────────────────────────

    def _refresh_file_combos(self):
        files = db.get_project_files(self.project['id'])
        valid = [(f['file_name'], f['file_path'])
                 for f in files if os.path.exists(f['file_path'])]
        
        # _main_doc_combo
        cur_m = self._main_doc_combo.currentText()
        self._main_doc_combo.clear()
        self._main_doc_combo.addItem('【从电脑手动选择】', userData='__browse__')
        for name, path in valid:
            self._main_doc_combo.addItem(name, userData=path)
        if cur_m: self._main_doc_combo.setText(cur_m)

        # _src_doc_combo
        cur_s = self._src_doc_combo.currentText()
        self._src_doc_combo.clear()
        self._src_doc_combo.addItem('【无需数据来源文档】', userData='__none__')
        self._src_doc_combo.addItem('【从电脑手动选择】', userData='__browse__')
        for name, path in valid:
            self._src_doc_combo.addItem(name, userData=path)
        if cur_s: self._src_doc_combo.setText(cur_s)

    def _browse_file(self, combo, title, add_none=False):
        from PySide6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getOpenFileName(
            self, title, '',
            'Office 文档 (*.docx *.doc *.xlsx *.xls *.xlsm);;所有文件 (*.*)'
        )
        if path:
            name = Path(path).name
            combo.addItem(f'[外部] {name}', userData=path)
            combo.setCurrentIndex(combo.count() - 1)

    def _current_path(self, combo) -> str:
        data = combo.currentData()
        if not data or data in ('__browse__', '__none__'):
            return ''
        return data if os.path.exists(data) else ''

    # ── 规则组管理 ────────────────────────────────────────────────────────────

    def _load_rule_groups(self):
        self._group_list.clear()
        for g in db.get_linkage_rules(self.project['id']):
            it = QListWidgetItem(g['name'])
            it.setData(Qt.UserRole, g)
            self._group_list.addItem(it)

    def _on_group_selected(self, cur, prev):
        if not cur:
            self._mid_widget.setEnabled(False)
            self.current_rule_id = None
            self.instructions = []
            return
        g = cur.data(Qt.UserRole)
        self.current_rule_id = g['id']
        self._plan_lbl.setText(f'方案：{g["name"]}')
        try:
            self.instructions = json.loads(g['rule_json'])
        except Exception:
            self.instructions = []
        self._refresh_table()
        self._refresh_file_combos()
        self._mid_widget.setEnabled(True)

    def _new_group(self):
        from PySide6.QtWidgets import QInputDialog
        name, ok = QInputDialog.getText(self, '新建联动方案', '输入方案名称：')
        if ok and name.strip():
            db.save_linkage_rule(self.project['id'], {'name': name.strip(), 'rule_json': '[]'})
            self._load_rule_groups()
            for i in range(self._group_list.count()):
                if self._group_list.item(i).text() == name.strip():
                    self._group_list.setCurrentRow(i)
                    break

    def _del_group(self):
        item = self._group_list.currentItem()
        if not item: return
        g = item.data(Qt.UserRole)
        w = MessageBox('删除确认', f'删除方案「{g["name"]}」？', self.window())
        if w.exec():
            db.delete_linkage_rule(g['id'])
            self._load_rule_groups()
            self._mid_widget.setEnabled(False)
            self.instructions = []
            self._refresh_table()

    def _import_from_lib(self):
        dlg = RuleLibraryDialog(self)
        if dlg.exec() and dlg.selected_rule:
            row = dlg.selected_rule
            name = row['name']
            existing = [self._group_list.item(i).text() for i in range(self._group_list.count())]
            base, cnt = name, 1
            while name in existing:
                name = f"{base}_{cnt}"; cnt += 1
            db.save_linkage_rule(self.project['id'], {'name': name, 'rule_json': row['rule_json']})
            self._load_rule_groups()
            
            from qfluentwidgets import InfoBar
            InfoBar.success("导入成功", f'已从规则库导入方案「{name}」', parent=self, duration=2000)

    def _export_to_lib(self):
        if not self.current_rule_id: return
        g = self._group_list.currentItem().data(Qt.UserRole)
        from PySide6.QtWidgets import QInputDialog
        desc, ok = QInputDialog.getText(self, '导出到规则库', '输入描述（可选）：')
        if ok:
            db.save_rule_to_library(g['name'], json.dumps(self.instructions, ensure_ascii=False), desc.strip())
            from qfluentwidgets import InfoBar
            InfoBar.success("导出成功", f'方案「{g["name"]}」已导出到规则库', parent=self, duration=2000)

    # ── 指令管理 ──────────────────────────────────────────────────────────────

    def _refresh_table(self):
        TYPE_LABELS = {
            'word_replace':   'Word 替换',
            'excel_write':    'Excel 写入',
            'filename_field': '文件名联动',
        }
        SRC_LABELS = {
            'fixed':       '固定值',
            'excel_cell':  'Excel 单元格',
            'word_search': 'Word 段落',
        }
        self._table.setRowCount(len(self.instructions))
        for row, ins in enumerate(self.instructions):
            items = [
                TYPE_LABELS.get(ins.get('instr_type', ''), ins.get('instr_type', '')),
                ins.get('target_detail', ''),
                SRC_LABELS.get(ins.get('source_type', ''), ins.get('source_type', '')),
                ins.get('source_detail', ''),
            ]
            for col, txt in enumerate(items):
                item = QTableWidgetItem(txt)
                item.setToolTip(txt)
                self._table.setItem(row, col, item)
            if not ins.get('enabled', True):
                for col in range(4):
                    it = self._table.item(row, col)
                    if it:
                        it.setForeground(Qt.gray)

    def _add_instr(self):
        main_doc = self._current_path(self._main_doc_combo)
        src_doc = self._current_path(self._src_doc_combo)
        dlg = InstructionEditorDialog(None, main_doc, src_doc, parent=self.window())
        if dlg.exec() and dlg.instr_data:
            self.instructions.append(dlg.instr_data)
            self._refresh_table()
            self._save_rules(silent=True)

    def _edit_instr(self):
        rows = list(set(idx.row() for idx in self._table.selectedIndexes()))
        if not rows: return
        row = rows[0]
        main_doc = self._current_path(self._main_doc_combo)
        src_doc = self._current_path(self._src_doc_combo)
        dlg = InstructionEditorDialog(self.instructions[row], main_doc, src_doc, parent=self.window())
        if dlg.exec() and dlg.instr_data:
            self.instructions[row] = dlg.instr_data
            self._refresh_table()
            self._save_rules(silent=True)

    def _del_instr(self):
        rows = sorted(set(idx.row() for idx in self._table.selectedIndexes()), reverse=True)
        if not rows: return
        for r in rows:
            self.instructions.pop(r)
        self._refresh_table()
        self._save_rules(silent=True)

    def _move_up(self):
        rows = list(set(idx.row() for idx in self._table.selectedIndexes()))
        if not rows or rows[0] == 0: return
        r = rows[0]
        self.instructions[r - 1], self.instructions[r] = self.instructions[r], self.instructions[r - 1]
        self._refresh_table()
        self._table.selectRow(r - 1)
        self._save_rules(silent=True)

    def _move_down(self):
        rows = list(set(idx.row() for idx in self._table.selectedIndexes()))
        if not rows or rows[0] >= len(self.instructions) - 1: return
        r = rows[0]
        self.instructions[r], self.instructions[r + 1] = self.instructions[r + 1], self.instructions[r]
        self._refresh_table()
        self._table.selectRow(r + 1)
        self._save_rules(silent=True)

    def _save_rules(self, silent=False):
        if not self.current_rule_id: return
        g = self._group_list.currentItem().data(Qt.UserRole)
        g['rule_json'] = json.dumps(self.instructions, ensure_ascii=False)
        db.save_linkage_rule(self.project['id'], g)
        
        if not silent:
            from qfluentwidgets import InfoBar
            InfoBar.success("保存成功", '联动方案已保存', parent=self, duration=1500)

    # ── 执行 ──────────────────────────────────────────────────────────────────

    def _get_exec_main_doc(self):
        data = self._main_doc_combo.currentData()
        if not data or data == '__browse__':
            from PySide6.QtWidgets import QFileDialog
            path, _ = QFileDialog.getOpenFileName(
                self, '选择被修改文档', '',
                'Office 文档 (*.docx *.doc *.xlsx *.xls *.xlsm);;所有文件 (*.*)'
            )
            return path
        return data if os.path.exists(data) else ''

    def _get_exec_src_doc(self):
        data = self._src_doc_combo.currentData()
        if data == '__none__': return ''
        if not data or data == '__browse__':
            from PySide6.QtWidgets import QFileDialog
            path, _ = QFileDialog.getOpenFileName(
                self, '选择数据来源文档', '',
                'Office 文档 (*.docx *.doc *.xlsx *.xls *.xlsm);;所有文件 (*.*)'
            )
            return path or ''
        return data if os.path.exists(data) else ''

    def _execute(self, export_pdf=False):
        if not self.instructions:
            MessageBox('提示', '当前方案没有修改指令！', self.window()).exec()
            return
        main_doc = self._get_exec_main_doc()
        if not main_doc or not os.path.exists(main_doc):
            MessageBox('提示', '请先选择有效的被修改文档！', self.window()).exec()
            return
        src_doc = self._get_exec_src_doc()
        needs_src = any(ins.get('source_type') != 'fixed' for ins in self.instructions if ins.get('enabled', True))
        if needs_src and not src_doc:
            MessageBox('提示', '当前方案有需要数据来源的指令，请选择数据来源文档！', self.window()).exec()
            return
        
        self.status_changed.emit('⏳ 正在执行联动替换，请稍候…')
        QTimer.singleShot(100, lambda: self._do_execute(main_doc, src_doc, export_pdf))

    def _execute_pdf(self):
        self._execute(export_pdf=True)

    def _do_execute(self, main_doc, src_doc, export_pdf):
        save_dir = self.project.get('save_dir', '') or str(Path(main_doc).parent)
        res = execute_linkage(self.instructions, main_doc, src_doc, save_dir)

        if res.get('output_path'):
            out_path = res['output_path']
            try:
                db.add_project_file({
                    'project_id': self.project['id'],
                    'module': 'files', 'category': '其他',
                    'file_name': Path(out_path).name, 'file_path': out_path,
                    'file_type': Path(out_path).suffix.lstrip('.'),
                    'version_note': '联动模块生成',
                })
            except Exception:
                pass

            msg = f'替换完成！\n已生成新文件：{Path(out_path).name}'
            if res.get('replaced_count'):
                msg += f'\n共完成 {res["replaced_count"]} 处替换'
            if res.get('failed'):
                msg += '\n⚠️ 部分指令未匹配：\n' + '\n'.join(res['failed'][:5])

            pdf_path = None
            if export_pdf:
                from app.modules.linkage_engine import export_to_pdf
                pdf_path = export_to_pdf(out_path)
                if pdf_path:
                    msg += f'\n📄 已导出 PDF：{Path(pdf_path).name}'

            w = MessageBox('执行完成', msg + '\n\n是否打开修改后的文件？', self.window())
            if w.exec():
                try:
                    open_file(out_path)
                except Exception:
                    os.startfile(out_path)
        else:
            errs = '\n'.join((res.get('failed') or ['未知错误'])[:8])
            MessageBox('执行失败', f'执行过程中出现错误：\n{errs}', self.window()).exec()

        self.status_changed.emit('✅ 联动任务结束')
