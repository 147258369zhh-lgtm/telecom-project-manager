"""
新建/编辑项目对话框 — 全面 Fluent 化重构
"""
import os
from datetime import datetime
from PySide6.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QFormLayout, QFileDialog, QWidget
)
from PySide6.QtCore import Qt, QDate
from qfluentwidgets import (
    LineEdit, ComboBox, TextEdit, PushButton, PrimaryPushButton,
    SubtitleLabel, BodyLabel, CaptionLabel, CalendarPicker,
    MessageBoxBase, FluentIcon as FIF
)

from app.config import get_config
import app.database as db


class ProjectDialog(MessageBoxBase):
    """新建/编辑项目对话框 (Fluent 版)"""

    def __init__(self, parent=None, project_data: dict = None):
        super().__init__(parent)
        self.dialog_title = "编辑项目" if project_data else "新建项目"
        self.project_data = project_data
        self.result_data = None
        
        # 调整 Dialog 默认行为
        self.setMinimumWidth(540)
        self.setup_fluent_ui()
        
        if project_data:
            self.load_data(project_data)

    def setup_fluent_ui(self):
        """重新组织内部布局以适配 Fluent 规范"""
        # qfluentwidgets.Dialog 的主体容器是 self.viewLayout (QBoxLayout)
        # 我们将内容直接添加到 self.viewLayout
        layout = self.viewLayout
        # 提升弹窗主容器留白
        layout.setSpacing(24)
        layout.setContentsMargins(24, 24, 24, 16)
        
        self.titleLabel = SubtitleLabel(self.dialog_title, self)
        layout.addWidget(self.titleLabel)

        cfg = get_config()

        # 表单布局
        form = QFormLayout()
        form.setSpacing(16)
        form.setLabelAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)
        
        # 标签辅助函数：使用 Fluent 样式的 BodyLabel
        def _flabel(text: str):
            lbl = BodyLabel(text)
            lbl.setMinimumWidth(100) # 增大列宽，防止文字重叠按钮
            return lbl

        # 项目名称 *
        self.name_edit = LineEdit()
        self.name_edit.setPlaceholderText("请输入项目名称（必填）")
        self.name_edit.setClearButtonEnabled(True)
        form.addRow(_flabel("项目名称 *"), self.name_edit)

        # 项目编号
        self.code_edit = LineEdit()
        self.code_edit.setPlaceholderText("请输入项目编号")
        form.addRow(_flabel("项目编号"), self.code_edit)

        # 所属地市
        self.city_combo = ComboBox()
        self.city_combo.addItem("请选择...", "")
        for c in cfg.get("city_list", []):
            self.city_combo.addItem(c, c)
        form.addRow(_flabel("所属地市"), self.city_combo)

        # 项目类型
        self.type_combo = ComboBox()
        self.type_combo.addItem("请选择...", "")
        for t in cfg.get("project_type_list", []):
            self.type_combo.addItem(t, t)
        form.addRow(_flabel("项目类型"), self.type_combo)

        # 当前阶段
        self.stage_combo = ComboBox()
        for s in ["立项", "勘察", "设计", "上传", "完成"]:
            self.stage_combo.addItem(s, s)
        form.addRow(_flabel("当前阶段"), self.stage_combo)

        # 创建日期 (改用 Fluent CalendarPicker)
        self.date_picker = CalendarPicker()
        self.date_picker.setDate(QDate.currentDate())
        form.addRow(_flabel("创建日期"), self.date_picker)

        # 存档目录
        dir_widget = QWidget()
        dir_layout = QHBoxLayout(dir_widget)
        dir_layout.setContentsMargins(0, 0, 0, 0)
        dir_layout.setSpacing(8)
        self.dir_edit = LineEdit()
        self.dir_edit.setPlaceholderText("选择或输入存档目录")
        # 增加 Tooltip 解决路径太长看不全的问题
        self.dir_edit.textChanged.connect(lambda t: self.dir_edit.setToolTip(t))
        
        dir_btn = PushButton(FIF.FOLDER, "浏览")
        dir_btn.setFixedWidth(80)
        dir_btn.clicked.connect(self.browse_dir)
        dir_layout.addWidget(self.dir_edit, 1)
        dir_layout.addWidget(dir_btn)
        form.addRow(_flabel("存档目录"), dir_widget)

        # 备注
        self.remark_edit = TextEdit()
        self.remark_edit.setPlaceholderText("备注信息（可选）")
        self.remark_edit.setMaximumHeight(100)
        from PySide6.QtGui import QFontMetrics
        self.remark_edit.setMinimumHeight(QFontMetrics(self.remark_edit.font()).lineSpacing() * 3)
        form.addRow(_flabel("备注"), self.remark_edit)

        # ── 套用模板（仅新建时显示）──
        self.template_combo = None
        if not self.project_data:
            self._templates = db.get_all_templates()
            self.template_combo = ComboBox()
            self.template_combo.addItem("不套用模板", None)
            for tpl in self._templates:
                self.template_combo.addItem(tpl['name'], tpl['id'])
            form.addRow(_flabel("套用模板"), self.template_combo)

        layout.addLayout(form)
        
        # 重新配置 Dialog 自带的按钮逻辑
        self.yesButton.setText("确认保存")
        self.yesButton.clicked.disconnect()
        self.yesButton.clicked.connect(self.on_confirm)
        self.cancelButton.setText("取消")

    def browse_dir(self):
        d = QFileDialog.getExistingDirectory(self, "选择存档目录", self.dir_edit.text() or "")
        if d:
            self.dir_edit.setText(d)

    def load_data(self, data: dict):
        self.name_edit.setText(data.get('name', ''))
        self.code_edit.setText(data.get('code', ''))
        
        # city
        idx = self.city_combo.findData(data.get('city', ''))
        if idx >= 0:
            self.city_combo.setCurrentIndex(idx)
        else:
            self.city_combo.setPlaceholderText(data.get('city', ''))
            
        # type
        idx = self.type_combo.findData(data.get('project_type', ''))
        if idx >= 0:
            self.type_combo.setCurrentIndex(idx)
            
        # stage
        idx = self.stage_combo.findData(data.get('stage', '立项'))
        if idx >= 0:
            self.stage_combo.setCurrentIndex(idx)
            
        # date
        if data.get('created_date'):
            try:
                d = QDate.fromString(data['created_date'], "yyyy-MM-dd")
                self.date_picker.setDate(d)
            except Exception:
                pass
        self.dir_edit.setText(data.get('save_dir', ''))
        self.remark_edit.setPlainText(data.get('remark', ''))

    def on_confirm(self):
        name = self.name_edit.text().strip()
        if not name:
            self.name_edit.setPlaceholderText("⚠ 项目名称不能为空！")
            return

        template_id = None
        if self.template_combo:
            template_id = self.template_combo.currentData()

        self.result_data = {
            'name': name,
            'code': self.code_edit.text().strip(),
            'city': self.city_combo.currentText().strip() if self.city_combo.currentText() != "请选择..." else "",
            'project_type': self.type_combo.currentText().strip() if self.type_combo.currentText() != "请选择..." else "",
            'stage': self.stage_combo.currentText(),
            'created_date': self.date_picker.getDate().toString("yyyy-MM-dd"),
            'save_dir': self.dir_edit.text().strip(),
            'remark': self.remark_edit.toPlainText().strip(),
            'template_id': template_id,
        }
        self.accept()
