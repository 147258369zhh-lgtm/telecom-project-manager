"""
全局 UI 样式主题 — 支持多套主题切换，含渐变按钮质感
"""

# ─── 主题定义 ──────────────────────────────────────────────────────────────────
# btn_grad_top / btn_grad_bot：按钮上到下渐变，产生微微立体浮雕感
# btn_shadow：按钮底边阴影色，加粗后有"悬浮"效果

THEMES = {
    "深色专业": {
        "bg_main":      "#1a1d23",
        "bg_panel":     "#1e2230",
        "bg_card":      "#252933",
        "bg_sidebar":   "#141720",
        "border":       "#3a4060",
        "border_hover": "#4a90d9",
        "text_primary": "#e2e8f0",
        "text_secondary":"#94a3b8",
        "text_muted":   "#4a5568",
        "accent":       "#4a90d9",
        "accent_hover": "#5aa0e9",
        "accent_bg":    "#1e40af",
        "success":      "#38a169",
        "warning":      "#dd6b20",
        "danger":       "#e53e3e",
        "input_bg":     "#252933",
        "list_alt":     "#222637",
        "btn_grad_top": "#2e3447",
        "btn_grad_bot": "#1c2030",
        "btn_shadow":   "#0d1017",
    },
    "深海蓝": {
        "bg_main":      "#0d1117",
        "bg_panel":     "#161b22",
        "bg_card":      "#21262d",
        "bg_sidebar":   "#090d13",
        "border":       "#3d4450",
        "border_hover": "#388bfd",
        "text_primary": "#e6edf3",
        "text_secondary":"#8b949e",
        "text_muted":   "#484f58",
        "accent":       "#388bfd",
        "accent_hover": "#58a6ff",
        "accent_bg":    "#1f6feb",
        "success":      "#3fb950",
        "warning":      "#d29922",
        "danger":       "#f85149",
        "input_bg":     "#21262d",
        "list_alt":     "#1c2128",
        "btn_grad_top": "#272e3a",
        "btn_grad_bot": "#12171e",
        "btn_shadow":   "#050810",
    },
    "墨绿商务": {
        "bg_main":      "#0f1c14",
        "bg_panel":     "#141f18",
        "bg_card":      "#1a2820",
        "bg_sidebar":   "#0a1410",
        "border":       "#2e4530",
        "border_hover": "#4caf50",
        "text_primary": "#e8f5e9",
        "text_secondary":"#81c784",
        "text_muted":   "#4a5e4a",
        "accent":       "#4caf50",
        "accent_hover": "#66bb6a",
        "accent_bg":    "#1b5e20",
        "success":      "#43a047",
        "warning":      "#f9a825",
        "danger":       "#e53935",
        "input_bg":     "#1a2820",
        "list_alt":     "#162019",
        "btn_grad_top": "#1f3028",
        "btn_grad_bot": "#0e1a10",
        "btn_shadow":   "#060e08",
    },
    "紫夜主题": {
        "bg_main":      "#13111c",
        "bg_panel":     "#18162a",
        "bg_card":      "#1f1d32",
        "bg_sidebar":   "#0d0b16",
        "border":       "#3a3560",
        "border_hover": "#7c3aed",
        "text_primary": "#ede9fe",
        "text_secondary":"#a78bfa",
        "text_muted":   "#4c4480",
        "accent":       "#7c3aed",
        "accent_hover": "#8b5cf6",
        "accent_bg":    "#4c1d95",
        "success":      "#34d399",
        "warning":      "#f59e0b",
        "danger":       "#f87171",
        "input_bg":     "#1f1d32",
        "list_alt":     "#1a182e",
        "btn_grad_top": "#252240",
        "btn_grad_bot": "#130f22",
        "btn_shadow":   "#08060f",
    },
    "浅色清爽": {
        "bg_main":      "#eef2f7",
        "bg_panel":     "#ffffff",
        "bg_card":      "#dce4ef",
        "bg_sidebar":   "#d0dae8",
        "btn_surface":  "#c8d4e6",
        "border":       "#8fa8c8",
        "border_hover": "#2563eb",
        "text_primary": "#0f172a",
        "text_secondary":"#334155",
        "text_muted":   "#64748b",
        "accent":       "#2563eb",
        "accent_hover": "#1d4ed8",
        "accent_bg":    "#bfdbfe",
        "success":      "#15803d",
        "warning":      "#b45309",
        "danger":       "#b91c1c",
        "input_bg":     "#f8fafc",
        "list_alt":     "#e8eef5",
        # 亮色主题：按钮顶部偏白 → 底部明显深蓝灰，大幅提升立体感
        "btn_grad_top": "#ddeaf8",
        "btn_grad_bot": "#b0c8e0",
        "btn_shadow":   "#6a90b8",
    },
}

DEFAULT_THEME = "深色专业"


def build_stylesheet(theme_name: str = DEFAULT_THEME) -> str:
    t = THEMES.get(theme_name, THEMES[DEFAULT_THEME])

    return f"""
/* ── 全局 ── */
QWidget {{
    background-color: {t['bg_main']};
    color: {t['text_primary']};
    font-family: "Microsoft YaHei UI", "Microsoft YaHei", SimHei, sans-serif;
    font-size: 13px;
}}
QMainWindow {{ background-color: {t['bg_main']}; }}

/* ── 滚动条 ── */
QScrollBar:vertical {{
    background: {t['bg_main']}; width: 8px; border-radius: 4px;
}}
QScrollBar::handle:vertical {{
    background: {t['border']}; border-radius: 4px; min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{ background: {t['accent']}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar:horizontal {{
    background: {t['bg_main']}; height: 8px; border-radius: 4px;
}}
QScrollBar::handle:horizontal {{
    background: {t['border']}; border-radius: 4px; min-width: 30px;
}}
QScrollBar::handle:horizontal:hover {{ background: {t['accent']}; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}

/* ── 输入框 ── */
QLineEdit, QTextEdit, QPlainTextEdit {{
    background-color: {t['input_bg']};
    border: 1.5px solid {t['border']};
    border-radius: 6px;
    padding: 6px 10px;
    color: {t['text_primary']};
    selection-background-color: {t['accent']};
}}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
    border-color: {t['accent']};
}}

/* ── 下拉框 ── */
QComboBox {{
    background-color: {t['input_bg']};
    border: 1.5px solid {t['border']};
    border-radius: 6px;
    padding: 5px 10px;
    color: {t['text_primary']};
    min-height: 30px;
}}
QComboBox:hover {{ border-color: {t['accent']}; }}
QComboBox:focus {{ border-color: {t['accent']}; }}
QComboBox::drop-down {{
    subcontrol-origin: padding; subcontrol-position: top right;
    width: 24px; border-left: 1px solid {t['border']};
    border-radius: 0 6px 6px 0;
}}
QComboBox QAbstractItemView {{
    background-color: {t['input_bg']};
    border: 1px solid {t['accent']};
    border-radius: 6px;
    selection-background-color: {t['accent']};
    color: {t['text_primary']};
    padding: 2px;
}}

/* ═══════════════════════════════════════════
   按钮 — 渐变浮雕质感，全主题通用
   顶亮底暗 + 底边加粗阴影 = macOS 立体感
   ═══════════════════════════════════════════ */
QPushButton {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 {t['btn_grad_top']},
        stop:1 {t['btn_grad_bot']});
    border: 1.5px solid {t['border']};
    border-bottom: 3px solid {t['btn_shadow']};
    border-radius: 7px;
    padding: 5px 16px;
    color: {t['text_primary']};
    font-weight: 600;
    min-height: 28px;
}}
QPushButton:hover {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 {t['btn_grad_top']},
        stop:1 {t['btn_grad_bot']});
    border-color: {t['accent']};
    border-bottom: 3px solid {t['accent']};
    color: {t['accent']};
}}
QPushButton:pressed {{
    /* 按压效果：翻转渐变 + 顶边加粗（内凹感） */
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 {t['btn_grad_bot']},
        stop:1 {t['btn_grad_top']});
    border-top: 3px solid {t['btn_shadow']};
    border-bottom: 1.5px solid {t['border']};
    border-left: 1.5px solid {t['border']};
    border-right: 1.5px solid {t['border']};
    color: {t['text_primary']};
    padding-top: 7px;
    padding-bottom: 3px;
}}
QPushButton:disabled {{
    background: {t['bg_main']};
    border: 1px solid {t['border']}44;
    color: {t['text_muted']};
}}

/* ── 标签 ── */
QLabel {{ background: transparent; color: {t['text_primary']}; }}

/* ── 列表/树 ── */
QListWidget, QTreeWidget, QTableWidget {{
    background-color: {t['bg_panel']};
    border: 1.5px solid {t['border']};
    border-radius: 8px;
    outline: none;
    alternate-background-color: {t['list_alt']};
}}
QListWidget::item, QTreeWidget::item {{
    padding: 6px 10px;
    border-radius: 4px;
    margin: 1px 4px;
}}
QListWidget::item:hover, QTreeWidget::item:hover {{
    background-color: {t['bg_card']};
}}
QListWidget::item:selected, QTreeWidget::item:selected {{
    background-color: {t['accent']}20;
    color: {t['accent']};
    border-left: 3px solid {t['accent']};
}}
QTreeWidget::branch {{ background: transparent; }}

QTableWidget {{ gridline-color: {t['border']}; }}
QTableWidget::item {{ padding: 4px 8px; }}
QTableWidget::item:selected {{ background-color: {t['accent']}20; }}
QHeaderView::section {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 {t['btn_grad_top']}, stop:1 {t['btn_grad_bot']});
    color: {t['text_secondary']};
    border: none;
    border-bottom: 2px solid {t['btn_shadow']};
    border-right: 1px solid {t['border']};
    padding: 6px 10px;
    font-weight: 600;
    font-size: 11px;
}}

/* ── 标签页 ── */
QTabWidget::pane {{
    border: 1.5px solid {t['border']};
    border-radius: 8px;
    background-color: {t['bg_panel']};
    top: -1px;
}}
QTabBar::tab {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 {t['btn_grad_top']}, stop:1 {t['btn_grad_bot']});
    color: {t['text_muted']};
    border: 1px solid {t['border']};
    border-bottom: none;
    padding: 8px 20px;
    font-weight: 500;
    font-size: 13px;
    margin-right: 2px;
}}
QTabBar::tab:first {{ border-radius: 8px 0 0 0; }}
QTabBar::tab:last {{ border-radius: 0 8px 0 0; }}
QTabBar::tab:selected {{
    background-color: {t['bg_panel']};
    color: {t['accent']};
    border-color: {t['accent']};
    font-weight: 700;
}}
QTabBar::tab:hover:!selected {{
    background: {t['bg_card']};
    color: {t['text_secondary']};
}}

/* ── 分割器 ── */
QSplitter::handle {{
    background-color: {t['border']};
    width: 1px; height: 1px;
}}
QSplitter::handle:hover {{ background-color: {t['accent']}; }}

/* ── 分组框 ── */
QGroupBox {{
    border: 1.5px solid {t['border']};
    border-radius: 8px;
    margin-top: 12px;
    padding: 12px 8px 8px 8px;
    font-weight: 600;
    color: {t['text_secondary']};
    font-size: 12px;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 5px;
    color: {t['text_secondary']};
}}

/* ── 日期选择 ── */
QDateEdit {{
    background-color: {t['input_bg']};
    border: 1.5px solid {t['border']};
    border-radius: 6px;
    padding: 5px 10px;
    color: {t['text_primary']};
}}
QDateEdit:focus {{ border-color: {t['accent']}; }}
QDateEdit::drop-down {{ subcontrol-origin: padding; subcontrol-position: top right; width: 20px; }}

/* ── 消息框 ── */
QMessageBox {{ background-color: {t['bg_panel']}; }}
QMessageBox QPushButton {{ min-width: 80px; }}

/* ── 菜单 ── */
QMenu {{
    background-color: {t['bg_panel']};
    border: 1.5px solid {t['border']};
    border-radius: 8px;
    padding: 4px;
}}
QMenu::item {{
    padding: 7px 24px 7px 14px;
    border-radius: 5px;
    color: {t['text_primary']};
    font-size: 12px;
}}
QMenu::item:selected {{ background-color: {t['accent']}; color: #fff; }}
QMenu::separator {{
    height: 1px;
    background-color: {t['border']};
    margin: 4px 8px;
}}

/* ── 工具提示 ── */
QToolTip {{
    background-color: {t['bg_panel']};
    border: 1.5px solid {t['accent']};
    border-radius: 6px;
    padding: 5px 10px;
    color: {t['text_primary']};
    font-size: 12px;
}}

/* ── 状态栏 ── */
QStatusBar {{
    background-color: {t['bg_sidebar']};
    color: {t['text_muted']};
    border-top: 1px solid {t['border']};
}}

/* ── 分隔线 ── */
QFrame[frameShape="4"], QFrame[frameShape="5"] {{
    color: {t['border']};
    border: none;
    background: {t['border']};
    max-height: 1px;
}}

/* ── 对话框 ── */
QDialog {{
    background-color: {t['bg_panel']};
}}

/* ── 进度条 ── */
QProgressBar {{
    background: {t['bg_card']};
    border: 1px solid {t['border']};
    border-radius: 4px;
    height: 8px;
    text-align: center;
    color: transparent;
}}
QProgressBar::chunk {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 {t['accent']}, stop:1 {t['success']});
    border-radius: 4px;
}}
"""


# 向后兼容
DARK_THEME = build_stylesheet("深色专业")

# 阶段颜色映射
STAGE_COLORS = {
    "立项": {"bg": "#2563eb26", "text": "#2563eb", "dot": "#2563eb"},
    "勘察": {"bg": "#d9770626", "text": "#c05621", "dot": "#d97706"},
    "设计": {"bg": "#15803d26", "text": "#15803d", "dot": "#16a34a"},
    "上传": {"bg": "#7c3aed26", "text": "#6d28d9", "dot": "#7c3aed"},
    "完成": {"bg": "#05966926", "text": "#065f46", "dot": "#059669"},
}

STAGE_ORDER = ["立项", "勘察", "设计", "上传", "完成"]

_current_theme = DEFAULT_THEME


def get_current_theme() -> str:
    return _current_theme


def set_current_theme(name: str):
    global _current_theme
    _current_theme = name


def get_theme_colors(theme_name: str = None) -> dict:
    """
    返回当前主题的颜色字典。
    当使用 Fluent 主题时，自动桥接到 fluent_styles.py 的 Token 系统，
    确保所有子模块（kancha_tab、project_files_tab 等）自动获得正确颜色。
    """
    name = theme_name or _current_theme
    # ── 如果是 Fluent 主题（新系统），做颜色键映射 ──
    if name.startswith("浅色（") or name == "深色（Fluent）":
        try:
            from app.ui.fluent_styles import get_tokens
            t = get_tokens(name)
            # 将 Fluent Token 映射到旧颜色键名，让所有子Tab透明使用
            return {
                "bg_main":        t["bg_mica"],
                "bg_panel":       t["bg_card"],
                "bg_card":        t["bg_card_alt"],
                "bg_sidebar":     t["bg_base"],
                "border":         t["border"],
                "border_hover":   t["accent"],
                "text_primary":   t["text_primary"],
                "text_secondary": t["text_secondary"],
                "text_muted":     t["text_tertiary"],
                "accent":         t["accent"],
                "accent_hover":   t["accent_hover"],
                "accent_bg":      t["accent_light"],
                "success":        t["success"],
                "warning":        t["warning"],
                "danger":         t["danger"],
                "input_bg":       t["bg_card"],
                "list_alt":       t["bg_card_alt"],
                "btn_grad_top":   t["bg_card"],
                "btn_grad_bot":   t["bg_base"],
                "btn_shadow":     t["border"],
                "btn_surface":    t["bg_base"],
            }
        except Exception:
            pass
    # ── 旧主题：原样返回 ──
    return THEMES.get(name, THEMES[DEFAULT_THEME])

