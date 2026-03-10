"""
项目文件模块 — 统一管理前期/中期/后期文件
重构版：完全引入 qfluentwidgets 标准控件，废弃一切手写 QSS 布局
"""
import os
import shutil
from pathlib import Path
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTreeWidget, QTreeWidgetItem, QMenu,
    QFileDialog, QListWidgetItem, QAbstractItemView, QFrame, QApplication
)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QColor, QFont, QIcon

from qfluentwidgets import (
    PushButton, PrimaryPushButton, TransparentPushButton, ToolButton, ImageLabel,
    ListWidget, TreeWidget, SubtitleLabel, BodyLabel, CaptionLabel,
    SearchLineEdit, ComboBox, MessageBox, MessageBoxBase, LineEdit, Dialog, setFont,
    FluentIcon as FIF, Flyout, FlyoutAnimationType, Action, RoundMenu
)

import app.database as db
from app.modules.file_manager import open_file, open_with_autocad, get_file_type, get_file_size_str

# 动态获取，保留预设的子标签用于新建文件时参考
CAT_LABELS = {
    "前期文件": ["违约责任告知书", "项目资料", "授权委托书", "其他"],
    "中期文件": ["设计说明", "设计预算", "设计图纸", "其他"],
    "后期文件": ["三费清单", "采购清单", "设计交底", "其他"],
}

class ProjectFilesTab(QWidget):
    """项目文件模块（基于 FluentWidget）"""
    status_changed = Signal(str)

    def __init__(self, project: dict, parent=None):
        super().__init__(parent)
        self.project = project
        self.current_category = "全部"
        self.current_version_id = None   # None = 全部版本
        self._is_loaded = False
        self.setup_ui()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._is_loaded:
            self.load_versions()
            self.load_files()
            self._is_loaded = True

    # ═══════════════ 界面构建 ═══════════════════════════════════════════════

    def setup_ui(self):
        # 取消原来的各种背景色硬编码 QSS，由 FluentWidget 父容器自动接管透明度
        self.setAttribute(Qt.WA_StyledBackground, True)
        
        main = QHBoxLayout(self)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)

        # ── 左侧边栏 ──
        sidebar = self._build_sidebar()
        main.addWidget(sidebar)

        # ── 右侧主区域 ──
        right = QWidget()
        r_layout = QVBoxLayout(right)
        r_layout.setContentsMargins(24, 24, 24, 24)
        r_layout.setSpacing(16)

        # 工具栏
        r_layout.addWidget(self._build_toolbar())

        self.file_tree = TreeWidget()
        self.file_tree.setColumnCount(5)
        self.file_tree.setHeaderLabels(["文件名称", "分类", "版本", "大小", "添加时间"])
        self.file_tree.setColumnWidth(0, 320)
        self.file_tree.setColumnWidth(1, 140)
        self.file_tree.setColumnWidth(2, 140)
        self.file_tree.setColumnWidth(3, 100)
        self.file_tree.setColumnWidth(4, 140)
        
        self.file_tree.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.file_tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.file_tree.customContextMenuRequested.connect(self.show_context_menu)
        self.file_tree.itemDoubleClicked.connect(self.on_double_click)
        self.file_tree.setAcceptDrops(True)
        self.file_tree.setDragDropMode(QAbstractItemView.DropOnly)
        self.file_tree.dropEvent = self.on_tree_drop

        r_layout.addWidget(self.file_tree)

        # 底部信息栏
        self.info_bar = CaptionLabel("0 个文件")
        self.info_bar.setTextColor(Qt.gray, Qt.gray)
        r_layout.addWidget(self.info_bar)

        main.addWidget(right, 1)

    def _build_sidebar(self):
        sidebar = QWidget()
        sidebar.setFixedWidth(240)
        # 用自带的边框机制区分侧边布局
        sidebar.setObjectName("FileSidebar")
        sidebar.setStyleSheet("""
            QWidget#FileSidebar {
                border-right: 1px solid rgba(0, 0, 0, 0.08); 
            }
        """)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(20, 24, 20, 24)
        layout.setSpacing(12)

        # 分类标题
        cat_lbl = CaptionLabel("文 件 分 类")
        cat_lbl.setTextColor(Qt.gray, Qt.gray)
        layout.addWidget(cat_lbl)

        # 分类容器
        self.cat_layout = QVBoxLayout()
        self.cat_layout.setContentsMargins(0, 0, 0, 0)
        self.cat_layout.setSpacing(2)
        layout.addLayout(self.cat_layout)

        self.cat_buttons = {}
        self.refresh_categories()
        
        # 分割线
        layout.addSpacing(12)
        div = QFrame()
        div.setFrameShape(QFrame.HLine)
        div.setStyleSheet("border-bottom: 1px solid rgba(0,0,0,0.08);")
        layout.addWidget(div)
        layout.addSpacing(12)

        ver_lbl = CaptionLabel("版 本 筛 选")
        ver_lbl.setTextColor(Qt.gray, Qt.gray)
        layout.addWidget(ver_lbl)

        # 版本列表：采用 qfluentwidgets 的 ListWidget
        self.ver_list = ListWidget()
        self.ver_list.currentItemChanged.connect(self.on_version_changed)
        layout.addWidget(self.ver_list)

        # 版本管理按钮: 使用标准按钮
        ver_btn = PushButton(FIF.SETTING, "管理版本")
        ver_btn.clicked.connect(self.manage_versions)
        layout.addWidget(ver_btn)

        return sidebar

    def refresh_categories(self):
        # 清除旧按钮
        while self.cat_layout.count():
            w = self.cat_layout.takeAt(0).widget()
            if w:
                w.deleteLater()
        
        self.cat_buttons.clear()
        
        cats = ["全部"] + db.get_all_categories()
        for cat in cats:
            # 使用 TransparentPushButton 做侧边栏的选择态
            btn = TransparentPushButton(FIF.FOLDER, cat)
            class CheckingBtn(TransparentPushButton):
                def __init__(self, *args, **kwargs):
                    super().__init__(*args, **kwargs)
                    self._is_selected = False
                def set_selected(self, val):
                    self._is_selected = val
                    self.update()
            
            # 使用简单的样式技巧
            if cat == self.current_category:
                btn.setStyleSheet("QPushButton { font-weight: bold; }")
                
            btn.clicked.connect(lambda _, b=cat: self.set_category(b))
            self.cat_layout.addWidget(btn)
            self.cat_buttons[cat] = btn

        add_cat_btn = TransparentPushButton(FIF.ADD, "添加分类")
        add_cat_btn.clicked.connect(self.add_custom_category)
        self.cat_layout.addWidget(add_cat_btn)

    def _build_toolbar(self):
        bar = QWidget()
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(0, 0, 0, 12)
        layout.setSpacing(12)

        # 头部按钮使用 PrimaryPushButton 作为强调， PushButton 是普调
        add_btn = PrimaryPushButton(FIF.ADD, "添加文件")
        add_btn.clicked.connect(self.add_files_dialog)

        folder_btn = PushButton(FIF.FOLDER_ADD, "批量导入文件夹")
        folder_btn.clicked.connect(self.add_folder)

        copy_btn = PushButton(FIF.COPY, "复制选中")
        copy_btn.clicked.connect(self.copy_selected_files)

        del_btn = PushButton(FIF.DELETE, "删除选中")
        del_btn.clicked.connect(self.delete_selected)

        self.sel_lbl = CaptionLabel("")

        layout.addWidget(add_btn)
        layout.addWidget(folder_btn)
        layout.addStretch()
        layout.addWidget(self.sel_lbl)
        layout.addWidget(copy_btn)
        layout.addWidget(del_btn)

        return bar

    # ═══════════════ 数据加载 ═══════════════════════════════════════════════

    def load_versions(self):
        self.ver_list.blockSignals(True)
        self.ver_list.clear()
        # 全部
        all_item = QListWidgetItem("❖ 全部版本")
        all_item.setData(Qt.UserRole, None)
        self.ver_list.addItem(all_item)
        self.ver_list.setCurrentRow(0)
        # 各版本组
        for v in db.get_project_versions(self.project['id']):
            it = QListWidgetItem(f"🔖 {v['version_name']}")
            it.setData(Qt.UserRole, v['id'])
            it.setToolTip(v.get('version_note', ''))
            self.ver_list.addItem(it)
        self.ver_list.blockSignals(False)

    def load_files(self):
        self.file_tree.clear()
        cat_filter = None if self.current_category == "全部" else self.current_category
        files = db.get_project_files(
            self.project['id'], module='files',
            category=cat_filter,
            version_id=self.current_version_id
        )

        categories = db.get_all_categories()
        cats_to_show = [self.current_category] if cat_filter else categories

        by_cat = {c_: [] for c_ in categories}
        by_cat['其他'] = []
        for f in files:
            fc = f.get('category', '其他')
            if fc in by_cat:
                by_cat[fc].append(f)
            else:
                by_cat.setdefault(fc, []).append(f)

        total = 0
        for cat in cats_to_show:
            items = by_cat.get(cat, [])
            if not items and cat_filter:
                pass
            
            grp = QTreeWidgetItem(self.file_tree)
            grp.setText(0, f"  📁 {cat}  ({len(items)})")
            f_font = QFont()
            f_font.setBold(True)
            grp.setFont(0, f_font)
            grp.setData(0, Qt.UserRole, None)
            grp.setFlags(Qt.ItemIsEnabled)
            grp.setExpanded(True)

            for f in items:
                exists = os.path.exists(f['file_path'])
                size = get_file_size_str(f['file_path']) if exists else "文件丢失"
                
                it = QTreeWidgetItem(grp)
                
                # 依据后缀给予简单直观的情绪化图标
                ext = f['file_name'].split('.')[-1].lower() if '.' in f['file_name'] else ''
                icon_str = "📄"
                if ext in ['xls', 'xlsx', 'xlsm', 'csv']:
                    icon_str = "📊"
                elif ext in ['doc', 'docx']:
                    icon_str = "📝"
                elif ext == 'pdf':
                    icon_str = "📕"
                elif ext in ['jpg', 'png', 'jpeg', 'gif', 'bmp']:
                    icon_str = "🖼️"
                elif ext in ['zip', 'rar', '7z']:
                    icon_str = "📦"
                elif ext in ['dwg', 'dxf']:
                    icon_str = "📐"
                
                it.setText(0, f"  {icon_str}  {f['file_name']}")
                it.setText(1, f.get('category', ''))
                it.setText(2, f.get('version', ''))
                it.setText(3, size)
                it.setText(4, f.get('created_at', '')[:10])
                it.setData(0, Qt.UserRole, f)

                if not exists:
                    it.setForeground(0, QColor("#e81123"))
                    it.setText(3, "⚠ 丢失")
                total += 1

        if not cat_filter:
            others = []
            for fc, flist in by_cat.items():
                if fc not in categories:
                    others.extend(flist)
            if others:
                grp = QTreeWidgetItem(self.file_tree)
                grp.setText(0, f"  📁 其他文件  ({len(others)})")
                grp.setData(0, Qt.UserRole, None)
                grp.setFlags(Qt.ItemIsEnabled)
                grp.setExpanded(True)
                for f in others:
                    exists = os.path.exists(f['file_path'])
                    size = get_file_size_str(f['file_path']) if exists else "文件丢失"
                    it = QTreeWidgetItem(grp)
                    
                    ext = f['file_name'].split('.')[-1].lower() if '.' in f['file_name'] else ''
                    icon_str = "📄"
                    if ext in ['xls', 'xlsx', 'xlsm', 'csv']:
                        icon_str = "📊"
                    elif ext in ['doc', 'docx']:
                        icon_str = "📝"
                    elif ext == 'pdf':
                        icon_str = "📕"
                    elif ext in ['jpg', 'png', 'jpeg', 'gif', 'bmp']:
                        icon_str = "🖼️"
                    elif ext in ['zip', 'rar', '7z']:
                        icon_str = "📦"
                    elif ext in ['dwg', 'dxf']:
                        icon_str = "📐"

                    it.setText(0, f"  {icon_str}  {f['file_name']}")
                    it.setText(1, f.get('category', '其他'))
                    it.setText(2, f.get('version', ''))
                    it.setText(3, size)
                    it.setText(4, f.get('created_at', '')[:10])
                    it.setData(0, Qt.UserRole, f)
                    total += 1

        ver_text = ""
        if self.current_version_id:
            vname = self.ver_list.currentItem().text() if self.ver_list.currentItem() else ""
            ver_text = f"  ·  版本：{vname}"
        self.info_bar.setText(f"共 {total} 个文件{ver_text}   （Ctrl/Shift 多选，双击打开）")

    # ═══════════════ 事件处理 ═══════════════════════════════════════════════

    def set_category(self, cat: str):
        self.current_category = cat
        for k, btn in self.cat_buttons.items():
            if k == cat:
                btn.setStyleSheet("QPushButton { font-weight: bold; background: rgba(0,0,0, 0.05); border-radius: 6px; }")
            else:
                btn.setStyleSheet("")
        self.load_files()

    def add_custom_category(self):
        # 【重要】原先的 QInputDialog 用原生的，可在此改造为 MessageBox，为了兼容暂时保留
        from PySide6.QtWidgets import QInputDialog
        name, ok = QInputDialog.getText(self, "添加分类", "输入新分类名称：")
        if ok and name.strip():
            db.add_category(name.strip())
            self.refresh_categories()
            self.set_category(name.strip())

    def on_version_changed(self, cur, prev):
        if cur:
            self.current_version_id = cur.data(Qt.UserRole)
            self.load_files()

    def on_double_click(self, item, col):
        f = item.data(0, Qt.UserRole)
        if f:
            path = f['file_path']
            ext = Path(path).suffix.lower()
            # 如果是 WPS/Office 文件，尝试在站内打开
            if ext in ('.doc', '.docx', '.xls', '.xlsx', '.et', '.wps'):
                if hasattr(self.parent(), 'show_wps_preview'):
                    self.parent().show_wps_preview(path)
                elif hasattr(self.window(), 'navigationInterface'):
                    # 尝试从 window 找详情接口
                    detail = self.window().findChild(QWidget, "ProjectDetailInterface")
                    if detail and hasattr(detail, 'show_wps_preview'):
                        detail.show_wps_preview(path)
                    else:
                        open_file(path, self)
                else:
                    open_file(path, self)
            elif ext in ('.dwg', '.dxf'):
                open_with_autocad(path, self)
            else:
                open_file(path, self)

    def on_tree_drop(self, event):
        if event.mimeData().hasUrls():
            paths = [url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()]
            if paths:
                self._add_files(paths)
            event.accept()

    def _get_selected_files(self) -> list:
        result = []
        for item in self.file_tree.selectedItems():
            f = item.data(0, Qt.UserRole)
            if f:
                result.append(f)
        return result

    # ═══════════════ 文件操作 ════════════════════════════════════════════════

    def add_files_dialog(self):
        files, _ = QFileDialog.getOpenFileNames(self, "选择文件", "", "所有文件 (*.*)")
        if files:
            self._add_files(files)

    def add_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "选择文件夹批量导入")
        if not folder:
            return
        paths = [os.path.join(r, f) for r, _, fs in os.walk(folder) for f in fs]
        if paths:
            self._add_files(paths)

    def _add_files(self, paths: list):
        # 暂时使用原生对话框以免重写过于复杂
        from PySide6.QtWidgets import QInputDialog
        cat_opts = db.get_all_categories()
        if not cat_opts: cat_opts = ["其他"]
        default_cat = self.current_category if self.current_category != "全部" else cat_opts[0]
        cat, ok = QInputDialog.getItem(self, "文件分类", "归入哪个阶段分类：", cat_opts,
                                       cat_opts.index(default_cat) if default_cat in cat_opts else 0, False)
        if not ok:
            return

        labels = CAT_LABELS.get(cat, ["其他"])
        label, ok2 = QInputDialog.getItem(self, "文件标签", f"选择具体文件类型（{cat}）：", labels, 0, True)
        if not ok2:
            label = "其他"

        versions = db.get_project_versions(self.project['id'])
        version_id = None
        if versions:
            ver_names = ["不关联版本"] + [v['version_name'] for v in versions]
            ver_choice, ok3 = QInputDialog.getItem(self, "关联版本", "关联到哪个版本组：", ver_names, 0, False)
            if ok3 and ver_choice != "不关联版本":
                for v in versions:
                    if v['version_name'] == ver_choice:
                        version_id = v['id']
                        break

        save_dir = self.project.get('save_dir', '')
        added = 0
        for path in paths:
            fname = Path(path).name
            if save_dir:
                cat_dir = Path(save_dir) / cat
                cat_dir.mkdir(parents=True, exist_ok=True)
                dest = str(cat_dir / fname)
                try:
                    shutil.copy2(path, dest)
                except Exception:
                    dest = path
            else:
                dest = path

            db.add_project_file({
                'project_id': self.project['id'],
                'module': 'files',
                'category': cat,
                'file_name': fname,
                'file_path': dest,
                'file_type': get_file_type(dest),
                'version': label,
                'version_id': version_id,
            })
            added += 1

        self.load_files()
        self.status_changed.emit(f"已添加 {added} 个文件 → {cat}")

    def copy_selected_files(self):
        files = self._get_selected_files()
        if not files:
            MessageBox("提示", "请先选中文件", self).exec()
            return
        dest_dir = QFileDialog.getExistingDirectory(self, "选择复制目标文件夹")
        if not dest_dir:
            return
        ok_cnt, fail = 0, 0
        for f in files:
            try:
                shutil.copy2(f['file_path'], str(Path(dest_dir) / f['file_name']))
                ok_cnt += 1
            except Exception:
                fail += 1
        msg = f"复制完成，成功 {ok_cnt} 个"
        if fail: msg += f"，失败 {fail} 个"
        self.status_changed.emit(msg)

    def delete_selected(self):
        files = self._get_selected_files()
        if not files:
            return
        
        w = MessageBox("确认删除", f"从记录中移除 {len(files)} 个文件？\n（不会删除磁盘文件）", self)
        if w.exec() == True:
            db.delete_project_files_many([f['id'] for f in files])
            self.load_files()
            self.status_changed.emit(f"已移除 {len(files)} 个文件记录")

    def show_context_menu(self, pos):
        files = self._get_selected_files()
        if not files:
            return
        # 使用 qfluentwidgets 的 RoundMenu 以替代丑陋的原生菜单
        menu = RoundMenu(parent=self.file_tree)
        
        a_open = Action(FIF.PLAY, "打开文件" if len(files) == 1 else f"打开 {len(files)} 个文件", self)
        menu.addAction(a_open)

        # 针对 WPS 文件的特殊动作
        if len(files) == 1:
            ext = Path(files[0]['file_path']).suffix.lower()
            if ext in ('.doc', '.docx', '.xls', '.xlsx', '.et', '.wps'):
                a_prev = Action(FIF.VIEW, "站内预览(WPS)", self)
                a_prev.triggered.connect(lambda: self.on_double_click(self.file_tree.currentItem(), 0))
                menu.insertAction(a_open, a_prev)
        
        menu.addSeparator()
        a_cat = Action(FIF.TAG, "修改分类", self)
        a_ver = Action(FIF.BRANCH, "设置版本组", self)
        menu.addAction(a_cat)
        menu.addAction(a_ver)
        
        menu.addSeparator()
        a_copy = Action(FIF.COPY, "复制到...", self)
        menu.addAction(a_copy)
        
        menu.addSeparator()
        a_del = Action(FIF.DELETE, "移除记录", self)
        menu.addAction(a_del)

        action = menu.exec(self.file_tree.mapToGlobal(pos))
        if not action:
            return

        if action == a_open:
            for f in files:
                ext = Path(f['file_path']).suffix.lower()
                if ext in ('.dwg', '.dxf'):
                    open_with_autocad(f['file_path'], self)
                else:
                    open_file(f['file_path'], self)
        elif action == a_cat:
            from PySide6.QtWidgets import QInputDialog
            cat_opts = db.get_all_categories()
            if not cat_opts: cat_opts = ["其他"]
            cat, ok = QInputDialog.getItem(self, "修改分类", "选择新分类：", cat_opts, 0, False)
            if ok:
                for f in files:
                    db.update_project_file(f['id'], {'category': cat})
                self.load_files()
        elif action == a_ver:
            versions = db.get_project_versions(self.project['id'])
            if not versions:
                MessageBox("提示", "请先在左侧「管理版本」创建版本组", self).exec()
                return
            ver_names = ["不关联"] + [v['version_name'] for v in versions]
            from PySide6.QtWidgets import QInputDialog
            ver, ok = QInputDialog.getItem(self, "关联版本", "选择版本组：", ver_names, 0, False)
            if ok:
                version_id = None
                for v in versions:
                    if v['version_name'] == ver:
                        version_id = v['id']
                        break
                for f in files:
                    db.update_project_file(f['id'], {'version_id': version_id})
                self.load_files()
        elif action == a_copy:
            self.copy_selected_files()
        elif action == a_del:
            self.delete_selected()

    # ═══════════════ 版本管理 ═══════════════════════════════════════════════

    def manage_versions(self):
        dlg = VersionManagerDialog(self.project, self)
        dlg.exec()
        self.load_versions()
        self.load_files()


# ─── 版本管理对话框 ────────────────────────────────────────────────────────────
class VersionManagerDialog(MessageBoxBase):
    def __init__(self, project: dict, parent=None):
        # 继承自 qfluentwidgets.MessageBoxBase 实现完美原生视窗模糊
        super().__init__(parent)
        self.project = project
        self.setMinimumWidth(380)
        
        self._setup_ui()
        self.load()

    def _setup_ui(self):
        from qfluentwidgets import SubtitleLabel
        self.titleLabel = SubtitleLabel("管理版本", self)
        self.viewLayout.addWidget(self.titleLabel)
        
        self.ver_list = ListWidget()
        self.viewLayout.addWidget(self.ver_list)

        btn_row = QHBoxLayout()
        add_btn = PushButton(FIF.ADD, "新建版本")
        add_btn.clicked.connect(self.add_version)
        edit_btn = PushButton(FIF.EDIT, "编辑")
        edit_btn.clicked.connect(self.edit_version)
        del_btn = PushButton(FIF.DELETE, "删除")
        del_btn.clicked.connect(self.del_version)

        btn_row.addWidget(add_btn)
        btn_row.addWidget(edit_btn)
        btn_row.addStretch()
        btn_row.addWidget(del_btn)
        
        self.viewLayout.addLayout(btn_row)

    def load(self):
        self.ver_list.clear()
        for v in db.get_project_versions(self.project['id']):
            note = f"  {v['version_note']}" if v.get('version_note') else ""
            it = QListWidgetItem(f"{v['version_name']}{note}")
            it.setData(Qt.UserRole, v)
            self.ver_list.addItem(it)

    def add_version(self):
        from PySide6.QtWidgets import QInputDialog
        name, ok = QInputDialog.getText(self, "新建版本", "版本名称（如：变更版v1）：")
        if ok and name.strip():
            note, _ = QInputDialog.getText(self, "版本备注", "备注说明（可选）：")
            db.create_project_version(self.project['id'], name.strip(), note)
            self.load()

    def edit_version(self):
        item = self.ver_list.currentItem()
        if not item:
            return
        v = item.data(Qt.UserRole)
        from PySide6.QtWidgets import QInputDialog
        name, ok = QInputDialog.getText(self, "编辑版本名", "版本名称：", text=v['version_name'])
        if ok and name.strip():
            note, _ = QInputDialog.getText(self, "版本备注", "备注：", text=v.get('version_note', ''))
            db.update_project_version(v['id'], name.strip(), note)
            self.load()

    def del_version(self):
        item = self.ver_list.currentItem()
        if not item:
            return
        v = item.data(Qt.UserRole)
        w = MessageBox("删除确认", f"删除版本「{v['version_name']}」？\n（已关联该版本的文件将变为无版本组）", self.window())
        if w.exec():
            db.delete_project_version(v['id'])
            self.load()
