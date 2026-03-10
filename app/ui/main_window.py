"""
主窗口 — 全新使用 PySide6-Fluent-Widgets 彻底重构
"""
import os
import subprocess
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem, QLabel
from PySide6.QtCore import Qt, Signal, QUrl
from PySide6.QtGui import QIcon, QDesktopServices, QFont

from qfluentwidgets import (
    FluentWindow, MSFluentWindow, NavigationItemPosition, setTheme, Theme,
    SubtitleLabel, setFont, BodyLabel, CaptionLabel,
    ScrollArea, PushButton, PrimaryPushButton, TransparentPushButton,
    TogglePushButton, ToolButton, FluentIcon as FIF, RoundMenu, Flyout, FlyoutAnimationType,
    FlyoutView, InfoBar, InfoBarPosition, SearchLineEdit, Action, MessageBox
)

from app.config import get_config, save_config, update_config
import app.database as db

# 为旧系统保持兼容
import app.ui.styles as _old_styles
from app.ui.styles import STAGE_COLORS, STAGE_ORDER

from app.ui.dialogs.project_dialog import ProjectDialog
from app.ui.dialogs.template_manager import TemplateManagerDialog, apply_template_to_project
from app.ui.tabs.template_tab import TemplateTab
from app.ui.interfaces.doc_interface import GlobalDocInterface

# === 子界面（各功能页面承载器）===

class EmptyInterface(ScrollArea):
    """欢迎看板 — 无项目选中时的精美首页"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.view = QWidget(self)
        self.setWidget(self.view)
        self.setWidgetResizable(True)
        self.setObjectName("EmptyInterface")
        self.setStyleSheet("ScrollArea { background: transparent; border: none; }")

        root = QVBoxLayout(self.view)
        root.setAlignment(Qt.AlignCenter)
        root.setSpacing(28)
        root.setContentsMargins(60, 60, 60, 60)

        # ── 大标题区 ──────────────────────────────────────────────
        hero_w = QWidget()
        hero_w.setStyleSheet(
            "background: qlineargradient(x1:0,y1:0,x2:1,y2:1,"
            "stop:0 #eef4ff, stop:1 #f5f0ff);"
            "border-radius: 16px; border: 1px solid #dce5f0;"
        )
        hero_lay = QVBoxLayout(hero_w)
        hero_lay.setContentsMargins(40, 36, 40, 36)
        hero_lay.setSpacing(16)
        hero_lay.setAlignment(Qt.AlignCenter)

        icon_lbl = SubtitleLabel("  通信设计项目管家")
        setFont(icon_lbl, 26)
        icon_lbl.setAlignment(Qt.AlignCenter)
        icon_lbl.setStyleSheet("color: #1c2b40; font-weight: 700;")

        hint = BodyLabel("从左侧选择项目，或新建项目开始工作")
        hint.setAlignment(Qt.AlignCenter)
        hint.setStyleSheet("color:#7a90a8; font-size:13px;")

        # 分割线
        from PySide6.QtWidgets import QFrame
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("background: #dce5f0; max-height: 1px; border: none;")

        hero_lay.addWidget(icon_lbl)
        hero_lay.addWidget(hint)
        hero_lay.addWidget(line)

        # 项目统计
        try:
            import app.database as _db
            projects = _db.get_all_projects()
            count = len(projects)
        except Exception:
            count = 0

        stats_lay = QHBoxLayout()
        stats_lay.setSpacing(12)
        stats_lay.setAlignment(Qt.AlignCenter)

        for label, value, color in [
            ("项目总数", str(count), "#4080c8"),
            ("📂 在建", str(count), "#2d7a56"),
        ]:
            card = QWidget()
            card.setStyleSheet(
                f"background: rgba(255,255,255,0.7); border-radius: 10px;"
                f"border: 1px solid #dce5f0;"
            )
            cl = QVBoxLayout(card)
            cl.setContentsMargins(24, 16, 24, 16)
            cl.setSpacing(4)
            num = SubtitleLabel(value)
            setFont(num, 28)
            num.setAlignment(Qt.AlignCenter)
            num.setStyleSheet(f"color: {color}; font-weight: 700;")
            txt = CaptionLabel(label)
            txt.setAlignment(Qt.AlignCenter)
            txt.setStyleSheet("color: #7a90a8;")
            cl.addWidget(num)
            cl.addWidget(txt)
            stats_lay.addWidget(card)

        hero_lay.addLayout(stats_lay)
        root.addWidget(hero_w)

        # ── 操作提示快捷卡 ────────────────────────────────────────
        tips_w = QWidget()
        tips_lay = QHBoxLayout(tips_w)
        tips_lay.setSpacing(16)
        tips_lay.setContentsMargins(0, 0, 0, 0)

        for icon_str, title, desc in [
            ("📋", "选择项目", "双击左侧项目进入工作台"),
            ("＋", "新建项目", "底部「+ 新建项目」快速创建"),
            ("📂", "模板管理", "侧边栏管理文件命名模板"),
        ]:
            tip_card = QWidget()
            tip_card.setStyleSheet(
                "background: rgba(255,255,255,0.6); border-radius: 12px;"
                "border: 1px solid #dce5f0;"
            )
            tc = QVBoxLayout(tip_card)
            tc.setContentsMargins(20, 18, 20, 18)
            tc.setSpacing(8)
            ic = SubtitleLabel(icon_str)
            setFont(ic, 28)
            ic.setAlignment(Qt.AlignCenter)
            t = BodyLabel(title)
            setFont(t, 13)
            t.setAlignment(Qt.AlignCenter)
            t.setStyleSheet("color: #1c2b40; font-weight: 600;")
            d = CaptionLabel(desc)
            d.setAlignment(Qt.AlignCenter)
            d.setStyleSheet("color: #7a90a8;")
            d.setWordWrap(True)
            tc.addWidget(ic)
            tc.addWidget(t)
            tc.addWidget(d)
            tips_lay.addWidget(tip_card)

        root.addWidget(tips_w)


class ProjectDetailInterface(ScrollArea):
    """选中项目后的详情主界面"""
    def __init__(self, main_window, project: dict, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.project = project
        self.view = QWidget(self)
        self.view.setMinimumWidth(850)  # 保证Pivot导航栏和卡片的最小安全宽度
        self.setWidget(self.view)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setObjectName("ProjectDetailInterface")
        self.setStyleSheet("ScrollArea { background: transparent; border: none; }")
        
        self.vbox = QVBoxLayout(self.view)
        self.vbox.setContentsMargins(24, 24, 24, 24)
        self.vbox.setSpacing(16)
        
        self._build_header()
        self._build_tabs()
        
    def _build_header(self):
        # 头部区域
        header_w = QWidget()
        hl = QHBoxLayout(header_w)
        hl.setContentsMargins(0,0,0,0)
        hl.setSpacing(12)
        
        # 返回按钮
        from qfluentwidgets import ToolButton
        self.back_btn = ToolButton(FIF.LEFT_ARROW, header_w)
        self.back_btn.setFixedSize(32, 32)
        self.back_btn.clicked.connect(self._go_back)
        self.back_btn.setToolTip("返回项目列表")
        
        self.title_lbl = SubtitleLabel(self.project.get('name', '未命名项目'))
        setFont(self.title_lbl, 24)
        
        edit_btn = PushButton(FIF.EDIT, "编辑信息")
        edit_btn.clicked.connect(self._edit_proj)
        
        hl.addWidget(self.back_btn)
        hl.addWidget(self.title_lbl)
        hl.addStretch()
        hl.addWidget(edit_btn)
        
        self.vbox.addWidget(header_w)

    def _go_back(self):
        # 切换回项目列表
        if self.main_window:
            self.main_window.navigationInterface.setCurrentItem("project_list_interface")
        
        # 基础信息
        info_lay = QHBoxLayout()
        code = self.project.get('code', '')
        city = self.project.get('city', '')
        typ = self.project.get('project_type', '')
        txt = " | ".join(filter(None, [f"编号:{code}", f"地市:{city}", f"类型:{typ}"]))
        sub_lbl = BodyLabel(txt)
        sub_lbl.setTextColor(Qt.gray, Qt.gray)
        info_lay.addWidget(sub_lbl)
        info_lay.addStretch()
        self.vbox.addLayout(info_lay)
        
        # 阶段进度（使用qfluentwidgets的TogglePushButton连排展示）
        stage_lay = QHBoxLayout()
        stage_lay.addWidget(BodyLabel("当前阶段："))
        
        self.stage_btns = {}
        cur_stage = self.project.get('stage', '立项')
        for s in STAGE_ORDER:
            b = TogglePushButton(s)
            if s == cur_stage:
                b.setChecked(True)
            b.clicked.connect(lambda _, st=s: self._set_stage(st))
            stage_lay.addWidget(b)
            self.stage_btns[s] = b
            
        stage_lay.addStretch()
        self.vbox.addLayout(stage_lay)
        self.vbox.addSpacing(16)
        
    def _build_tabs(self):
        from qfluentwidgets import Pivot, SegmentedWidget, SubtitleLabel
        from PySide6.QtWidgets import QStackedWidget
        
        # 使用 Pivot 导航延迟加载
        self.pivot = Pivot(self)
        self.stacked_widget = QStackedWidget(self)
        self.tab_instances = {} # 缓存已创建的实例
        
        from app.core.registry import registry
        
        # 定义路由配置: (key, text, class_ref)
        self.tab_configs = []
        for spec in registry.get_modules():
            self.tab_configs.append((spec.route_key, spec.name, spec.widget_class))
            
        for key, text, cls in self.tab_configs:
            self.pivot.addItem(
                routeKey=key,
                text=text
            )
        
        # 统一使用信号监听处理切换，防止 onClick 在部分版本失效或冲突
        self.pivot.currentItemChanged.connect(self._handle_pivot_changed)
        
        # 默认加载第一个
        if self.tab_configs:
            first_key = self.tab_configs[0][0]
            first_cls = self.tab_configs[0][2]
            self._show_tab(first_key, first_cls)
            self.pivot.setCurrentItem(first_key)

        self.vbox.addWidget(self.pivot)
        self.vbox.addWidget(self.stacked_widget, 1)

    def _handle_pivot_changed(self, routeKey: str):
        # 根据 routeKey 寻找对应的类并显示
        for key, text, cls in self.tab_configs:
            if key == routeKey:
                self._show_tab(key, cls)
                break

    def _show_tab(self, key, cls):
        if key not in self.tab_instances:
            # 延迟实例化
            widget = cls(self.project, self.main_window)
            widget.setObjectName(key)
            self.stacked_widget.addWidget(widget)
            self.tab_instances[key] = widget
            
        self.stacked_widget.setCurrentWidget(self.tab_instances[key])

    def show_wps_preview(self, file_path: str):
        """外部调用：跳转到 WPS 预览并加载文件"""
        self.pivot.setCurrentItem("wps")
        self._show_tab("wps", WpsPreviewTab)
        tab = self.tab_instances.get("wps")
        if tab:
            tab.load_file(file_path)

    def addSubInterface(self, widget: QWidget, objectName: str, text: str):
        # 保持旧接口兼容（如果其他地方有调用的活）
        widget.setObjectName(objectName)
        self.stacked_widget.addWidget(widget)
        self.pivot.addItem(
            routeKey=objectName,
            text=text,
            onClick=lambda: self.stacked_widget.setCurrentWidget(widget)
        )
        
    def _edit_proj(self):
        dlg = ProjectDialog(self, self.project)
        if dlg.exec_() and dlg.result_data:
            db.update_project(self.project['id'], dlg.result_data)
            self.main_window.refresh_project_list()
            updated = db.get_project(self.project['id'])
            self.main_window.on_project_clicked(updated)

    def _set_stage(self, stage: str):
        db.update_project(self.project['id'], {'stage': stage})
        for s, b in self.stage_btns.items():
            b.setChecked(s == stage)
        self.main_window.refresh_project_list()


# === 自定义侧边栏项目列表 ===

# 阶段颜色映射（莫兰迪低饱和度）
_STAGE_BADGE_COLOR = {
    "立项": "#6a9fd8",   # 冷蓝
    "勘察": "#c9a05a",   # 暖橙
    "设计": "#9b7ec8",   # 淡紫
    "施工": "#5fa88a",   # 青绿
    "上传": "#5aa866",   # 绿
    "竣工": "#888888",   # 灰
}

class ProjectItemWidget(QWidget):
    deleteRequested = Signal(dict)

    def __init__(self, project, parent=None):
        super().__init__(parent)
        self.project = project
        self.setMinimumHeight(72)

        # 整体横向：[彩条] [文字区] [删除]
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 10, 0)
        outer.setSpacing(0)

        # 左侧阶段彩色竖条
        from PySide6.QtWidgets import QFrame
        stage = project.get('stage', '')
        bar_color = _STAGE_BADGE_COLOR.get(stage, '#b0bec5')
        bar = QFrame()
        bar.setFixedWidth(4)
        bar.setStyleSheet(
            f"background: {bar_color}; border-radius: 2px;"
            "margin: 12px 0; border: none;"
        )
        outer.addWidget(bar)
        outer.addSpacing(12)

        # 文字容器
        text_widget = QWidget()
        vl = QVBoxLayout(text_widget)
        vl.setContentsMargins(0, 10, 0, 10)
        vl.setSpacing(4)

        self.name_lbl = BodyLabel(project.get('name', ''))
        setFont(self.name_lbl, 13, weight=QFont.DemiBold)
        self.name_lbl.setStyleSheet("color: #1c2b40;")
        self.name_lbl.setWordWrap(False)

        code = project.get('code', '')
        stage_text = f"● {stage}" if stage else ''
        sub_text = f"{code}  {stage_text}".strip() if code else stage_text
        sub = CaptionLabel(sub_text)
        sub.setStyleSheet(f"color: {bar_color}; font-size: 11px;")

        vl.addWidget(self.name_lbl)
        vl.addWidget(sub)

        outer.addWidget(text_widget, 1)

        # 删除按钮
        from qfluentwidgets import TransparentToolButton
        self.del_btn = TransparentToolButton(FIF.DELETE, self)
        self.del_btn.setFixedSize(28, 28)
        self.del_btn.setIconSize(self.del_btn.size() * 0.5)
        self.del_btn.setToolTip("删除项目")
        self.del_btn.setAttribute(Qt.WA_NoMousePropagation, True)
        self.del_btn.clicked.connect(lambda: self.deleteRequested.emit(self.project))
        outer.addWidget(self.del_btn, 0, Qt.AlignVCenter)


class LeftProjectListInterface(QWidget):
    """侧边导航：只显示项目列表和搜索框"""
    project_selected = Signal(dict)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("ProjectListInterface")
        vl = QVBoxLayout(self)
        vl.setContentsMargins(12, 12, 12, 12)
        vl.setSpacing(4)
        
        # 搜索框
        search_wrap = QWidget()
        sl = QHBoxLayout(search_wrap)
        sl.setContentsMargins(0, 0, 0, 8)
        self.search_box = SearchLineEdit(self)
        self.search_box.setPlaceholderText("搜索项目...")
        self.search_box.textChanged.connect(self.load_projects)
        sl.addWidget(self.search_box)
        vl.addWidget(search_wrap)
        
        # 项目列表
        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet("QListWidget { background: transparent; border: none; outline: none; }")
        self.list_widget.itemDoubleClicked.connect(self._on_item_clicked) # 双击打开
        # 添加右键菜单策略
        self.list_widget.setContextMenuPolicy(Qt.CustomContextMenu)
        self.list_widget.customContextMenuRequested.connect(self._show_context_menu)
        vl.addWidget(self.list_widget, 1)
        
        # 显式设置对象名，供路由使用
        self.setObjectName("project_list_interface")
        
        self.load_projects()
        
    def load_projects(self, kw=""):
        self.list_widget.clear()
        projs = db.get_all_projects()
        kw = kw.lower()
        if kw:
            projs = [p for p in projs if kw in p.get('name','').lower() or kw in p.get('code', '').lower()]
            
        for p in projs:
            item = QListWidgetItem()
            item.setData(Qt.UserRole, p)
            w = ProjectItemWidget(p)
            
            # 使用强信号连接，确保作用域和引用安全
            w.deleteRequested.connect(self._delete_project)
            
            item.setSizeHint(w.sizeHint())
            self.list_widget.addItem(item)
            self.list_widget.setItemWidget(item, w)

    def _on_item_clicked(self, item):
        p = item.data(Qt.UserRole)
        self.project_selected.emit(p)

    def _show_context_menu(self, pos):
        item = self.list_widget.itemAt(pos)
        if not item:
            return
        p = item.data(Qt.UserRole)
        menu = RoundMenu(parent=self)
        
        del_act = Action(FIF.DELETE, "删除此项目")
        del_act.triggered.connect(lambda checked, proj=p: self._delete_project(proj))
        menu.addAction(del_act)
        
        menu.exec(self.list_widget.viewport().mapToGlobal(pos))
        
    def _delete_project(self, p):
        from qfluentwidgets import MessageBox
        from app.database import delete_project
        
        # 确保弹窗挂载在主窗口而非侧边栏，防止焦点丢失导致的删除失败
        w = MessageBox("确认删除", f"确实要永久删除项目「{p['name']}」吗？\n警告：删除后该项目的所有记录将从数据库中移除，此操作不可逆！", self.window())
        if w.exec():
            delete_project(p['id'])
            InfoBar.success(
                title="删除成功",
                content=f"项目「{p['name']}」及其关联数据已永久移除，已自动创建备份副本。",
                orient=Qt.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self.window()
            )
            # 刷新列表并安全同步当前显示状态
            if hasattr(self.window(), 'refresh_project_list'):
                self.window().refresh_project_list()
            else:
                self.load_projects(self.search_box.text())


# === 主窗口（继承自 MSFluentWindow 原生亚克力材质）===

class MainWindow(MSFluentWindow):
    def __init__(self):
        super().__init__()
        db.init_db()
        
        cfg = get_config()
        # 恢复上次的主题色与亮暗模式
        self._set_theme(cfg.get('theme', '浅色（清爽蓝）'))
        self._set_theme_color(cfg.get('theme_color', '#0078d4'))
        self.resize(1280, 800)
        
        self.setWindowTitle("通信设计项目管家 v1.0")
        self.titleBar.setIcon(QIcon(":/icons/logo.png")) # 待配置图标

        # 挂载子界面
        self.project_list_interface = LeftProjectListInterface(self)
        self.project_list_interface.project_selected.connect(self.on_project_clicked)
        
        self.workspace_interface = EmptyInterface(self)
        self.doc_interface = GlobalDocInterface(self)
        self.template_interface = TemplateTab(self)
        self.template_interface.setObjectName("template_manager_interface")
        
        self.initNavigation()
        self.initWindow()

    def initNavigation(self):
        # 左侧导航栏配置
        self.addSubInterface(
            self.project_list_interface,
            FIF.DOCUMENT,
            "项目列表"
        )
        
        self.workspace_interface.setObjectName("workspace_interface")
        self.addSubInterface(
            self.workspace_interface,
            FIF.APPLICATION,
            "工作区",
            position=NavigationItemPosition.SCROLL
        )
        self.addSubInterface(
            self.doc_interface,
            FIF.EDIT,
            "文档编辑",
            position=NavigationItemPosition.SCROLL
        )

        # 默认选中项目列表
        self.navigationInterface.setCurrentItem(self.project_list_interface.objectName())
        

        # 添加各项菜单 (附加专属 FluentIcon 以增加区分度)
        self.navigationInterface.addItem(
            routeKey='new_project',
            icon=FIF.ADD,  # 明确的新增图标
            text='新建项目',
            onClick=self._action_new_project,
            position=NavigationItemPosition.BOTTOM # 移到下方区域
        )
        self.addSubInterface(
            self.template_interface,
            FIF.DOCUMENT,
            "模板管理",
            position=NavigationItemPosition.SCROLL
        )
        
        # 底部工具按钮
        self.navigationInterface.addItem(
            routeKey='pms',
            icon=FIF.CLOUD,
            text='PMS 上传',
            onClick=self._action_pms,
            position=NavigationItemPosition.BOTTOM
        )
        self.navigationInterface.addItem(
            routeKey='theme',
            icon=FIF.PALETTE,
            text='外观个性化',
            onClick=self._show_theme_menu,
            position=NavigationItemPosition.BOTTOM
        )

    def initWindow(self):
        # 如果需要自定义标题栏组件，可以在 TitleBar 上加
        pass
        
    def _action_new_project(self):
        dlg = ProjectDialog(self)
        if dlg.exec_() and dlg.result_data:
            data = dlg.result_data
            pid = db.create_project(data)
            if data.get('template_id') and data.get('save_dir'):
                project = db.get_project(pid)
                if project:
                    apply_template_to_project(data['template_id'], project, data['save_dir'])
            self.refresh_project_list()
            
    def _action_pms(self):
        url = get_config().get('pms_url', 'https://cpms.it.chinamobile.com')
        QDesktopServices.openUrl(QUrl(url))
        
    def _show_theme_menu(self):
        from qfluentwidgets import RoundMenu, Action
        from PySide6.QtGui import QColor

        menu = RoundMenu(parent=self)
        
        # 1. 主题与皮肤切换
        mode_menu = RoundMenu("皮肤与亮暗模式", self)
        mode_menu.setIcon(FIF.BRUSH)
        
        cur_theme = get_config().get('theme', '浅色（清爽蓝）')
        SKINS = [
            '浅色（清爽蓝）',
            '浅色（苍耳绿）',
            '浅色（秋日暖）',
            '浅色（暮光紫）',
            '深色（Fluent）'
        ]
        
        for t_name in SKINS:
            act = Action(FIF.ACCEPT if cur_theme == t_name else FIF.TRANSPARENT, t_name)
            act.triggered.connect(lambda checked, n=t_name: self._set_theme(n))
            mode_menu.addAction(act)
        menu.addMenu(mode_menu)
        
        menu.addSeparator()

        # 2. 淡色系/点缀色切换
        color_menu = RoundMenu("强调色选择", self)
        color_menu.setIcon(FIF.PALETTE)
        
        COLORS = [
            ("默认蓝", "#0078d4"),
            ("淡雅清蓝", "#2b88d8"),
            ("极光绿", "#009688"),
            ("苍苔绿", "#4caf50"),
            ("薰衣紫", "#673ab7"),
            ("落日橙", "#ff9800"),
            ("樱花粉", "#ff4081"),
            ("极简灰", "#607d8b"),
        ]
        
        cur_color = get_config().get('theme_color', '#0078d4').lower()
        for c_label, c_hex in COLORS:
            is_cur = (cur_color == c_hex.lower())
            act = Action(FIF.ACCEPT if is_cur else FIF.TRANSPARENT, c_label)
            act.triggered.connect(lambda checked, h=c_hex: self._set_theme_color(h))
            color_menu.addAction(act)
            
        menu.addMenu(color_menu)

        # 弹出菜单在左下角工具按钮旁边
        btn = self.navigationInterface.widget('theme')
        if btn:
            pos = btn.mapToGlobal(btn.rect().topRight())
            menu.exec(pos)

    def _set_theme(self, t_name: str):
        theme_enum = Theme.DARK if '深' in t_name else Theme.LIGHT
        setTheme(theme_enum)
        update_config('theme', t_name)
        _old_styles.set_current_theme(t_name)
        
        # 强制下发我们扩增的 Fluent 主辅容器多变体现 QSS
        try:
            from app.ui.fluent_styles import build_qss
            self.setStyleSheet(build_qss(t_name))
        except Exception as e:
            print("QSS Injection Error:", e)
        
    def _set_theme_color(self, hex_color: str):
        from qfluentwidgets import setThemeColor
        from PySide6.QtGui import QColor
        setThemeColor(QColor(hex_color))
        update_config('theme_color', hex_color)
        self.update()

    def refresh_project_list(self):
        self.project_list_interface.load_projects(self.project_list_interface.search_box.text())

    def on_project_clicked(self, project: dict):
        # 移除旧工作区实体逻辑层绑定
        if hasattr(self, 'workspace_interface') and self.workspace_interface:
            self.stackedWidget.removeWidget(self.workspace_interface)
            self.workspace_interface.deleteLater()
        
        # 重新创建项目详情页
        self.workspace_interface = ProjectDetailInterface(self, project, self)
        self.workspace_interface.setObjectName("workspace_interface")
        
        # 添加并切换焦点（不再销毁顶栏导航词条，保持'工作区'不变）
        self.stackedWidget.addWidget(self.workspace_interface)
        
        # 显式切换左侧侧边栏高亮为“工作区”
        self.navigationInterface.setCurrentItem("workspace_interface")
        self.stackedWidget.setCurrentWidget(self.workspace_interface)
        self.update()

    def refresh_project_list(self):
        # 检查当前项目是否还存在 (针对删除后)
        self.project_list_interface.load_projects(self.project_list_interface.search_box.text())
        
        if hasattr(self, 'workspace_interface') and hasattr(self.workspace_interface, 'project'):
            cur_id = self.workspace_interface.project.get('id')
            if not db.get_project(cur_id):
                # 如果当前打开的项目被删了，回退到空状态
                self.workspace_interface = EmptyInterface(self)
                self.stackedWidget.addWidget(self.workspace_interface)
                self.stackedWidget.setCurrentWidget(self.workspace_interface)
                self.navigationInterface.setCurrentItem(self.project_list_interface.objectName())

    def closeEvent(self, e):
        cfg = get_config()
        cfg['window_width'] = self.width()
        cfg['window_height'] = self.height()
        save_config(cfg)
        super().closeEvent(e)
