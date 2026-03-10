"""
补丁脚本：升级 EmptyInterface（欢迎看板）和 ProjectItemWidget（阶段彩条）
"""
content = open(r'c:\Users\29136\2.28\app\ui\main_window.py', encoding='utf-8').read()

# ─── 1. 替换 EmptyInterface ───────────────────────────────────────────────────
old_empty = '''class EmptyInterface(ScrollArea):
    """右侧没有选中项目时的空状态"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.view = QWidget(self)
        self.setWidget(self.view)
        self.setWidgetResizable(True)
        self.setObjectName("EmptyInterface")
        
        vbox = QVBoxLayout(self.view)
        vbox.setAlignment(Qt.AlignCenter)
        vbox.setSpacing(16)
        
        icon = SubtitleLabel("📡")
        icon.setAlignment(Qt.AlignCenter)
        setFont(icon, 64)
        
        lbl = SubtitleLabel("选择左侧项目开始工作")
        lbl.setAlignment(Qt.AlignCenter)
        
        sub = BodyLabel("或点击底部 「＋ 新建项目」 创建第一个项目")
        sub.setAlignment(Qt.AlignCenter)
        sub.setTextColor(Qt.gray, Qt.gray)
        
        vbox.addWidget(icon)
        vbox.addWidget(lbl)
        vbox.addWidget(sub)
        self.setStyleSheet("ScrollArea { background: transparent; border: none; }")'''

new_empty = '''class EmptyInterface(ScrollArea):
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

        root.addWidget(tips_w)'''

if old_empty in content:
    content = content.replace(old_empty, new_empty, 1)
    print("EmptyInterface 替换成功")
else:
    print("EmptyInterface 未找到！")

# ─── 2. 替换 ProjectItemWidget ────────────────────────────────────────────────
old_item = '''class ProjectItemWidget(QWidget):
    deleteRequested = Signal(dict) # 新增信号

    def __init__(self, project, parent=None):
        super().__init__(parent)
        self.project = project
        self.setMinimumHeight(80)
        
        # 整体横向布局，左侧文本，右侧按钮
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(15, 12, 10, 12)
        main_layout.setSpacing(10)
        
        # 左侧文本容器
        text_widget = QWidget()
        vl = QVBoxLayout(text_widget)
        vl.setContentsMargins(0, 0, 0, 0)
        vl.setSpacing(6)
        
        # 主标题
        self.name_lbl = BodyLabel(project.get('name', ''))
        setFont(self.name_lbl, 14, weight=QFont.Bold)
        self.name_lbl.setStyleSheet("color: #1a1a1a;")
        self.name_lbl.setWordWrap(False)
        self.name_lbl.setFixedHeight(30)
        
        # 副标题
        code = project.get('code', '')
        stage = project.get('stage', '')
        sub = CaptionLabel(f"{code} · {stage}" if code else stage)
        sub.setStyleSheet("color: #64748b;")
        sub.setFixedHeight(24)
        
        vl.addWidget(self.name_lbl)
        vl.addWidget(sub)
        vl.addStretch(1)
        
        main_layout.addWidget(text_widget, 1)
        
        # 删除按钮
        from qfluentwidgets import TransparentToolButton
        self.del_btn = TransparentToolButton(FIF.DELETE, self)
        self.del_btn.setFixedSize(32, 32)
        self.del_btn.setIconSize(self.del_btn.size() * 0.5)
        self.del_btn.setToolTip("删除项目")
        # 阻止事件传递到 ListItem 导致其触发选中
        self.del_btn.setAttribute(Qt.WA_NoMousePropagation, True)
        
        # 直接连接内部信号
        self.del_btn.clicked.connect(lambda: self.deleteRequested.emit(self.project))
        
        main_layout.addWidget(self.del_btn, 0, Qt.AlignVCenter)'''

new_item = '''# 阶段颜色映射（莫兰迪低饱和度）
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
        outer.addWidget(self.del_btn, 0, Qt.AlignVCenter)'''

if old_item in content:
    content = content.replace(old_item, new_item, 1)
    print("ProjectItemWidget 替换成功")
else:
    print("ProjectItemWidget 未找到！")

open(r'c:\Users\29136\2.28\app\ui\main_window.py', 'w', encoding='utf-8').write(content)
print("main_window.py 写入完成")
