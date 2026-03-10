"""
Fluent Design Token System — Windows 11 Fluent Design for PySide6
=================================================================
所有颜色、间距、圆角、字体均在此统一定义。
通过 build_fluent_qss(mode) 生成全局 QSS。
"""
from __future__ import annotations

# ─── Typography ───────────────────────────────────────────────────────────────
FONT_STACK = '"Segoe UI Variable", "Segoe UI", "Microsoft YaHei UI", "Microsoft YaHei", sans-serif'
FS = {
    "display":  20,   # 大标题
    "title":    15,   # 节标题
    "subtitle": 13,   # 子标题
    "body":     12,   # 正文
    "caption":  11,   # 标注/辅助
    "badge":    10,   # 徽章
}

# ─── Radii ────────────────────────────────────────────────────────────────────
R = {
    "xs":  3,   # 标签 chip
    "sm":  5,   # 输入框
    "md":  7,   # 按钮
    "lg":  8,   # 卡片
    "xl": 12,   # 对话框
}

# ─── Spacing ─────────────────────────────────────────────────────────────────
SP = {
    "2":  2,
    "4":  4,
    "6":  6,
    "8":  8,
    "10": 10,
    "12": 12,
    "16": 16,
    "20": 20,
    "24": 24,
    "32": 32,
    "sm": 4,   # 语义化映射
    "md": 8,
    "lg": 12,
    "xl": 20
}

# ─── Light Theme Tokens ───────────────────────────────────────────────────────
LIGHT = {
    # 背景层 -- 微蓝调冷灰，消除白纸感，建立层次
    "bg_mica":        "#eef1f8",   # 底层冷蓝灰底影
    "bg_base":        "#f6f8fd",   # 侧边导航区极淡蓝白
    "bg_card":        "#ffffff",   # 内容卡片纯白
    "bg_card_alt":    "#f3f6fb",   # 表格交错行
    "bg_overlay":     "rgba(255,255,255,0.96)",

    # 边框 -- 加强层次，消除平淡
    "border_subtle":  "#dce5f0",
    "border":         "#b8c9dc",
    "border_strong":  "#8aa3bc",

    # 强调色 -- 低饱和科技蓝（莫兰迪调）
    "accent":         "#4080c8",
    "accent_hover":   "#3370b8",
    "accent_pressed": "#285fa0",
    "accent_light":   "#d8e8f6",
    "accent_text":    "#1a4a80",

    # 文字 -- 偏蓝调深色
    "text_primary":   "#1c2b40",
    "text_secondary": "#3d5270",
    "text_tertiary":  "#7a90a8",
    "text_link":      "#4080c8",
    "text_on_accent": "#ffffff",

    # 交互状态
    "hover_bg":       "rgba(64,128,200,0.06)",
    "pressed_bg":     "rgba(64,128,200,0.12)",
    "sel_bg":         "rgba(64,128,200,0.09)",
    "sel_border":     "#4080c8",

    # 功能色 -- 清淡莫兰迪
    "success":        "#2d7a56",
    "success_bg":     "#e3f4ec",
    "warning":        "#856300",
    "warning_bg":     "#fdf4d8",
    "danger":         "#9b3535",
    "danger_bg":      "#fbe8e8",
    "info":           "#3369a8",
    "info_bg":        "#dce9f6",

    # 阴影
    "shadow_sm":      "rgba(20,40,80,0.07)",
    "shadow_md":      "rgba(20,40,80,0.13)",
}


DARK = {
    "bg_mica":        "#1c1c1c",
    "bg_base":        "#202020",
    "bg_card":        "#2b2b2b",
    "bg_card_alt":    "#323232",
    "bg_overlay":     "rgba(40,40,40,0.85)",

    "border_subtle":  "#3a3a3a",
    "border":         "#484848",
    "border_strong":  "#606060",

    "accent":         "#60cdff",
    "accent_hover":   "#78d8ff",
    "accent_pressed": "#48c8ff",
    "accent_light":   "#003c5a",
    "accent_text":    "#60cdff",

    "text_primary":   "#f3f3f3",
    "text_secondary": "#acacac",
    "text_tertiary":  "#686868",
    "text_link":      "#60cdff",
    "text_on_accent": "#000000",

    "hover_bg":       "rgba(255,255,255,0.06)",
    "pressed_bg":     "rgba(255,255,255,0.12)",
    "sel_bg":         "rgba(96,205,255,0.12)",
    "sel_border":     "#60cdff",

    "success":        "#6ccb5f",
    "success_bg":     "#1a3a19",
    "warning":        "#f9c118",
    "warning_bg":     "#3a2c00",
    "danger":         "#fc99a0",
    "danger_bg":      "#3a1215",
    "info":           "#60cdff",
    "info_bg":        "#002f4a",

    "shadow_sm":      "rgba(0,0,0,0.2)",
    "shadow_md":      "rgba(0,0,0,0.35)",
}

# 衍生浅色主题：产生底层与卡片的微弱色彩差异
LIGHT_MINT = LIGHT.copy()
LIGHT_MINT.update({
    "bg_mica":        "#eef7f2",   # 淡薄荷底层
    "bg_base":        "#f4fbf6",   # 包含侧标的稍亮区域
    "bg_card_alt":    "#ebf5ef",   # 表格交替行
})

LIGHT_AUTUMN = LIGHT.copy()
LIGHT_AUTUMN.update({
    "bg_mica":        "#fdf5eb",   # 温暖的奶咖底层
    "bg_base":        "#fffaf5",   # 侧标区域
    "bg_card_alt":    "#f8ede2",   # 表格交替行
})

LIGHT_LILAC = LIGHT.copy()
LIGHT_LILAC.update({
    "bg_mica":        "#f4eff9",   # 优雅淡紫底层
    "bg_base":        "#f9f6fc",   # 侧标区域
    "bg_card_alt":    "#efeaf5",   # 表格交替行
})

THEMES: dict[str, dict] = {
    "浅色（清爽蓝）": LIGHT,
    "浅色（苍耳绿）": LIGHT_MINT,
    "浅色（秋日暖）": LIGHT_AUTUMN,
    "浅色（暮光紫）": LIGHT_LILAC,
    "深色（Fluent）": DARK,
}

DEFAULT_THEME = "浅色（清爽蓝）"

_current_theme = DEFAULT_THEME


def get_tokens(theme_name: str = None) -> dict:
    return THEMES.get(theme_name or _current_theme, LIGHT)


def get_current_theme() -> str:
    return _current_theme


def set_current_theme(name: str):
    global _current_theme
    _current_theme = name


# ─── Global QSS Builder ───────────────────────────────────────────────────────

def build_qss(theme_name: str = None) -> str:
    # 获取当前主题 Token
    t = get_tokens(theme_name)
    
    # 将全局定义本地化，防止 f-string 作用域查找失败导致 NameError
    r = R
    s = SP
    fs = FS
    f = FONT_STACK

    return f"""
/* ══════════════════════════════════════════════════════════════════════
   Layer 0 — 全局底座：浅灰色质感 B端背景
   ══════════════════════════════════════════════════════════════════════ */
QMainWindow, QWidget#central_widget {{
    background-color: {t["bg_mica"]};
}}

/* ══════════════════════════════════════════════════════════════════════
   Layer 1 — 内容容器：纯白色 + 柔和投影区隔
   ══════════════════════════════════════════════════════════════════════ */
#ProjectListInterface {{
    background-color: {t["bg_base"]};
    /* 右侧通过多重透明边框模拟微弱的软投影 */
    border-right: 1px solid {t["border_subtle"]};
}}

/* 给工作区一个白底带阴影的独立卡片承载器 */
#ProjectDetailInterface, #EmptyInterface {{
    background-color: {t["bg_card"]};
    border-radius: {r["lg"]}px;
    border: 1px solid {t["border_subtle"]};
    /* 使用深灰色产生下沉对比 */
    border-bottom: 2px solid {t["border"]};
    margin: 12px;
}}
QScrollArea {{
    background-color: transparent;
    border: none;
}}

/* ══════════════════════════════════════════════════════════════════════
   Layer 2 — 弹出层与悬浮按钮：更深的立体落影
   ══════════════════════════════════════════════════════════════════════ */
QDialog {{
    background-color: {t["bg_card"]};
    border: 1px solid {t["border"]};
    border-radius: 12px;
    border-bottom: 3px solid {t["border_strong"]}; /* 极其明确的落影 */
    border-right: 2px solid {t["border"]};
}}

/* ══════════════════════════════════════════════════════════════════════
   Scrollbar
   ══════════════════════════════════════════════════════════════════════ */
QScrollBar:vertical {{
    background: transparent;
    width: 6px;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background: {t["border"]};
    border-radius: 3px;
    min-height: 32px;
}}
QScrollBar::handle:vertical:hover {{ background: {t["border_strong"]}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar:horizontal {{
    background: transparent;
    height: 6px;
    margin: 0;
}}
QScrollBar::handle:horizontal {{
    background: {t["border"]};
    border-radius: 3px;
    min-width: 32px;
}}
QScrollBar::handle:horizontal:hover {{ background: {t["border_strong"]}; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}

/* ══════════════════════════════════════════════════════════════════════
   Button — 视觉轻量化悬浮风格
   移除粗重实线，通过微阴影及背景色对比凸显点击区域
   ══════════════════════════════════════════════════════════════════════ */
QPushButton {{
    background: {t["bg_card"]};
    border: 1px solid {t["border_subtle"]};   /* 仅使用微弱的1px轮廓线 */
    border-radius: {r["md"]}px;
    color: {t["text_primary"]};
    font-size: {fs["body"]}px;
    padding: {s["sm"]}px {s["md"]}px;
    min-width: 80px;
    border-bottom: 2px solid {t["border"]};  
}}
QPushButton:hover {{
    background: {t["bg_card_alt"]};
}}
QPushButton:pressed {{
    background: {t["pressed_bg"]};
    border-bottom: 1px solid {t["border_subtle"]}; /* 按下时阴影下沉消失 */
    padding-top: calc({s["sm"]}px + 1px);
}}
QPushButton:disabled {{
    color: {t["text_tertiary"]};
    border: 1px solid {t["border_subtle"]};
    background: transparent;
}}

/* ══════════════════════════════════════════════════════════════════════
   Line / Text Inputs
   ══════════════════════════════════════════════════════════════════════ */
QLineEdit, QTextEdit, QPlainTextEdit {{
    background: {t["bg_card"]};
    border: 1px solid {t["border"]};
    border-bottom: 2px solid {t["border_strong"]};
    border-radius: {r["sm"]}px;
    color: {t["text_primary"]};
    padding: 5px 10px;
    selection-background-color: {t["accent_light"]};
    selection-color: {t["text_primary"]};
}}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
    border-color: {t["accent"]};
    border-bottom: 2px solid {t["accent"]};
}}
QLineEdit::placeholder {{ color: {t["text_tertiary"]}; }}

/* ══════════════════════════════════════════════════════════════════════
   ComboBox - 下拉框强调其可点击性
   ══════════════════════════════════════════════════════════════════════ */
QComboBox {{
    background: {t["bg_card"]};
    border: 1px solid {t["border"]};
    border-bottom: 2px solid {t["border_strong"]};
    border-radius: {r["sm"]}px;
    color: {t["text_primary"]};
    padding: 5px 28px 5px 12px;
    min-height: 30px;
    font-size: {FS["body"]}px;
}}
QComboBox:hover {{
    border-color: {t["accent"]};
    border-bottom: 2px solid {t["accent"]};
}}
QComboBox:focus {{
    border-bottom: 2px solid {t["accent_hover"]};
}}
QComboBox::drop-down {{ 
    border: none; 
    width: 24px; 
}}
QComboBox QAbstractItemView {{
    background: {t["bg_card"]};
    border: 1px solid {t["border_strong"]}; /* 加深弹窗轮廓阴影感 */
    border-radius: {r["md"]}px;
    color: {t["text_primary"]};
    selection-background-color: {t["sel_bg"]};
    selection-color: {t["accent"]};
    padding: 4px;
    outline: none;
}}

/* ══════════════════════════════════════════════════════════════════════
   List & Table — 干净卡片化
   ══════════════════════════════════════════════════════════════════════ */
QListWidget, QTableWidget {{
    background: {t["bg_card"]};
    border: 1px solid {t["border_subtle"]};
    border-radius: {r["lg"]}px;
    outline: none;
}}
QListWidget::item, QTableWidget::item {{
    padding: 10px;    /* 为所有文字赋予宽裕的 10px breathing room */
    border-radius: {r["md"]}px;
    margin: 4px;      /* 隔开彼此形成独立卡片 */
}}
QListWidget::item:hover, QTableWidget::item:hover {{
    background: {t["bg_card"]}; 
    /* 划过生成纯白独立层级错觉 */
    border: 1px solid {t["border_subtle"]}; 
}}
QListWidget::item:selected {{
    background: {t["bg_card"]};
    border: 1px solid {t["sel_border"]};
    border-left: 4px solid {t["sel_border"]}; /* 左侧强调装饰 */
    color: {t["text_primary"]};
}}
QTreeWidget::item {{
    padding: 8px 12px;
    border-radius: {r["md"]}px;
    margin: 2px 6px;
    color: {t["text_secondary"]};
}}
QTreeWidget::item:hover {{
    background: {t["hover_bg"]};
    color: {t["text_primary"]};
    border: 1px solid {t["border_subtle"]}; /* 微小亮边高亮指示 */
}}
QTreeWidget::item:selected {{
    background: {t["sel_bg"]};
    color: {t["accent"]};
    border: 1px solid {t["sel_border"]};
    border-left: 4px solid {t["accent"]}; /* 极其醒目的左置彩边 */
    padding-left: 9px;
    font-weight: 600;
}}
QTreeWidget::branch {{ background: transparent; }}

/* ══════════════════════════════════════════════════════════════════════
   TableWidget - 斑马线加强与行列高亮
   ══════════════════════════════════════════════════════════════════════ */
QTableWidget {{
    background: {t["bg_card"]};
    border: 1px solid {t["border"]}; /* 加深边框线框定工作区范围 */
    border-radius: {r["lg"]}px;
    gridline-color: {t["border_subtle"]};
    alternate-background-color: {t["bg_card_alt"]};
    outline: none;
}}
QTableWidget::item {{
    padding: 8px 12px;
    color: {t["text_primary"]};
    border: none;
}}
QTableWidget::item:hover {{
    background: {t["hover_bg"]};
}}
QTableWidget::item:selected {{
    background: {t["sel_bg"]};
    color: {t["accent_text"]};
}}
QHeaderView::section {{
    background: {t["bg_base"]};
    color: {t["text_secondary"]};
    border: none;
    border-bottom: 2px solid {t["border_strong"]}; /* 突出表头下沿阴影厚度 */
    border-right: 1px solid {t["border_subtle"]};
    padding: 10px 12px;
    font-size: {FS["caption"]}px;
    font-weight: 700;
    letter-spacing: 0.5px;
}}
QHeaderView::section:hover {{
    background: {t["bg_card"]};
}}
QHeaderView::section:last {{ border-right: none; }}

/* ══════════════════════════════════════════════════════════════════════
   TabWidget
   ══════════════════════════════════════════════════════════════════════ */
QTabWidget::pane {{
    border: none;
    background: {t["bg_card"]};
}}
QTabBar {{
    background: transparent;
}}
QTabBar::tab {{
    background: transparent;
    color: {t["text_tertiary"]};
    border: none;
    border-bottom: 2px solid transparent;
    padding: 10px 20px 8px 20px;
    font-size: {FS["body"]}px;
    font-weight: 500;
    min-width: 80px;
    margin-right: 2px;
}}
QTabBar::tab:hover {{
    color: {t["text_secondary"]};
    background: {t["hover_bg"]};
    border-radius: {r["sm"]}px {r["sm"]}px 0 0;
}}
QTabBar::tab:selected {{
    color: {t["accent"]};
    font-weight: 700;
    border-bottom: 2px solid {t["accent"]};
}}

/* ══════════════════════════════════════════════════════════════════════
   GroupBox
   ══════════════════════════════════════════════════════════════════════ */
QGroupBox {{
    border: 1px solid {t["border_subtle"]};
    border-radius: {r["lg"]}px;
    margin-top: 14px;
    padding: 12px 10px 10px 10px;
    font-size: {FS["caption"]}px;
    font-weight: 600;
    color: {t["text_secondary"]};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    background: {t["bg_base"]};
}}

/* ══════════════════════════════════════════════════════════════════════
   RadioButton / CheckBox
   ══════════════════════════════════════════════════════════════════════ */
QRadioButton, QCheckBox {{
    color: {t["text_primary"]};
    font-size: {FS["body"]}px;
    spacing: 8px;
}}
QRadioButton::indicator {{
    width: 16px;
    height: 16px;
    border-radius: 8px;
    border: 2px solid {t["border_strong"]};
    background: {t["bg_card"]};
}}
QRadioButton::indicator:checked {{
    border: 2px solid {t["accent"]};
    background: {t["accent"]};
}}
QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border-radius: {r["xs"]}px;
    border: 2px solid {t["border_strong"]};
    background: {t["bg_card"]};
}}
QCheckBox::indicator:checked {{
    border: 2px solid {t["accent"]};
    background: {t["accent"]};
}}

/* ══════════════════════════════════════════════════════════════════════
   QDialog
   ══════════════════════════════════════════════════════════════════════ */
QDialog {{
    background: {t["bg_card"]};
}}

/* ══════════════════════════════════════════════════════════════════════
   Tooltip
   ══════════════════════════════════════════════════════════════════════ */
QToolTip {{
    background: {t["bg_card"]};
    border: 1px solid {t["border"]};
    border-radius: {r["sm"]}px;
    color: {t["text_primary"]};
    padding: 5px 10px;
    font-size: {FS["caption"]}px;
}}

/* ══════════════════════════════════════════════════════════════════════
   StatusBar
   ══════════════════════════════════════════════════════════════════════ */
QStatusBar {{
    background: {t["bg_base"]};
    color: {t["text_tertiary"]};
    border-top: 1px solid {t["border_subtle"]};
    font-size: {FS["caption"]}px;
}}

/* ══════════════════════════════════════════════════════════════════════
   QMenu
   ══════════════════════════════════════════════════════════════════════ */
QMenu {{
    background: {t["bg_card"]};
    border: 1px solid {t["border"]};
    border-radius: {r["lg"]}px;
    padding: 4px;
}}
QMenu::item {{
    padding: 8px 28px 8px 16px;
    border-radius: {r["md"]}px;
    color: {t["text_primary"]};
    font-size: {FS["body"]}px;
}}
QMenu::item:selected {{ background: {t["sel_bg"]}; color: {t["accent"]}; }}
QMenu::separator {{
    height: 1px;
    background: {t["border_subtle"]};
    margin: 4px 10px;
}}

/* ══════════════════════════════════════════════════════════════════════
   Splitter
   ══════════════════════════════════════════════════════════════════════ */
QSplitter::handle {{
    background: {t["border_subtle"]};
    width: 1px;
    height: 1px;
}}
QSplitter::handle:hover {{ background: {t["accent"]}; }}

/* ══════════════════════════════════════════════════════════════════════
   Label
   ══════════════════════════════════════════════════════════════════════ */
QLabel {{ background: transparent; color: {t["text_primary"]}; }}

/* ══════════════════════════════════════════════════════════════════════
   ProgressBar
   ══════════════════════════════════════════════════════════════════════ */
QProgressBar {{
    background: {t["bg_card_alt"]};
    border: 1px solid {t["border_subtle"]};
    border-radius: {r["xs"]}px;
    height: 4px;
    text-align: center;
    color: transparent;
}}
QProgressBar::chunk {{
    background: {t["accent"]};
    border-radius: {r["xs"]}px;
}}

/* ══════════════════════════════════════════════════════════════════════
   Frame
   ══════════════════════════════════════════════════════════════════════ */
QFrame[frameShape="4"], QFrame[frameShape="5"] {{
    background: {t["border_subtle"]};
    border: none;
}}
"""


# ─── Helper: Fluent Button QSS ────────────────────────────────────────────────

def accent_btn_qss(tokens: dict = None) -> str:
    t = tokens or get_tokens()
    return f"""
        QPushButton {{
            background: {t["accent"]};
            border: 1px solid {t["accent_hover"]};
            border-radius: {R["md"]}px;
            color: {t["text_on_accent"]};
            font-size: {FS["body"]}px;
            font-weight: 600;
            padding: 0 12px;
            min-height: 32px;
            min-width: 88px;
        }}
        QPushButton:hover {{ background: {t["accent_hover"]}; }}
        QPushButton:pressed {{ background: {t["accent_pressed"]}; }}
        QPushButton:disabled {{ background: {t["accent_light"]}; color: {t["text_tertiary"]}; }}
    """


def subtle_btn_qss(color: str, tokens: dict = None) -> str:
    """带颜色强调的 Subtle 按钮"""
    t = tokens or get_tokens()
    return f"""
        QPushButton {{
            background: transparent;
            border: 1px solid {color}55;
            border-radius: {R["md"]}px;
            color: {color};
            font-size: {FS["body"]}px;
            font-weight: 500;
            padding: 0 10px;
            min-height: 32px;
            min-width: 80px;
        }}
        QPushButton:hover {{
            background: {color}12;
            border-color: {color};
        }}
        QPushButton:pressed {{ background: {color}22; }}
        QPushButton:disabled {{ color: {t["text_tertiary"]}; border-color: {t["border_subtle"]}; }}
    """


def danger_btn_qss(tokens: dict = None) -> str:
    t = tokens or get_tokens()
    return subtle_btn_qss(t["danger"], t)


def nav_sidebar_qss(tokens: dict = None) -> str:
    """导航栏背景样式"""
    t = tokens or get_tokens()
    return f"""
        QWidget#NavRail {{
            background: {t["bg_base"]};
            border-right: 1px solid {t["border_subtle"]};
        }}
    """
