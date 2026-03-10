"""
主题工具函数 — 为各模块提供当前主题感知的样式字符串
"""
from app.ui.styles import get_theme_colors


def t():
    """便捷获取当前主题颜色字典"""
    return get_theme_colors()


def list_style(border_radius: int = 12) -> str:
    c = t()
    return f"""
        QListWidget {{
            background: {c['bg_panel']}; border: 1px solid {c['border']};
            border-radius: {border_radius}px; outline: none;
            padding: 8px;
        }}
        QListWidget::item {{
            padding: 16px 20px; border-radius: 8px; margin: 2px 8px;
            color: {c['text_primary']};
            border-bottom: 1px solid {c['border']}40;
        }}
        QListWidget::item:hover {{ background: {c['bg_card']}; }}
        QListWidget::item:selected {{
            background: {c['accent']}15;
            border-left: 4px solid {c['accent']};
            color: {c['text_primary']};
            font-weight: 600;
        }}
        QListWidget::item:alternate {{ background: {c['list_alt']}; }}
    """


def sidebar_list_style() -> str:
    """侧边栏分类列表"""
    c = t()
    return f"""
        QListWidget {{
            background: {c['bg_sidebar']}; border: none; outline: none;
        }}
        QListWidget::item {{
            padding: 6px 12px; border-radius: 6px; margin: 1px 4px;
            color: {c['text_secondary']}; font-size: 12px;
        }}
        QListWidget::item:hover {{ background: {c['bg_card']}; color: {c['text_primary']}; }}
        QListWidget::item:selected {{
            background: {c['accent']}20;
            color: {c['accent']};
            font-weight: 600;
        }}
    """


def table_style() -> str:
    c = t()
    return f"""
        QTableWidget {{
            background: {c['bg_panel']}; border: 1px solid {c['border']};
            border-radius: 12px; outline: none; gridline-color: {c['border']};
            padding: 4px;
        }}
        QTableWidget::item {{ padding: 12px 16px; color: {c['text_primary']}; }}
        QTableWidget::item:selected {{ background: {c['accent']}20; color: {c['text_primary']}; }}
        QHeaderView::section {{
            background: {c['bg_card']}; color: {c['text_secondary']};
            border: none; border-bottom: 1px solid {c['border']};
            padding: 12px 16px; font-size: 13px; font-weight: 600; letter-spacing: 0.5px;
        }}
    """


def groupbox_style() -> str:
    c = t()
    return f"""
        QGroupBox {{
            border: 1px solid {c['border']}; border-radius: 12px;
            margin-top: 18px; padding: 24px 16px 16px 16px;
            background: {c['bg_panel']};
            color: {c['text_secondary']}; font-size: 13px; font-weight: 600;
        }}
        QGroupBox::title {{
            subcontrol-origin: margin; subcontrol-position: top left;
            left: 16px; padding: 0 8px;
            background: {c['bg_panel']};
            color: {c['accent']};
        }}
    """


def input_style() -> str:
    c = t()
    return f"""
        QLineEdit, QTextEdit, QPlainTextEdit {{
            background: {c['input_bg']}; border: 1px solid {c['border']};
            border-radius: 8px; padding: 10px 14px; color: {c['text_primary']};
            font-size: 13px;
        }}
        QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
            border-color: {c['accent']}; background: {c['bg_panel']};
        }}
    """


def primary_btn(text_color: str = "#ffffff") -> str:
    c = t()
    return f"""
        QPushButton {{
            background: {c['accent']}; border: none; border-radius: 8px;
            color: {text_color}; font-weight: 600; padding: 8px 20px;
            font-size: 13px;
        }}
        QPushButton:hover {{ background: {c['accent_hover']}; }}
        QPushButton:pressed {{ background: {c['accent']}cc; }}
    """


def ghost_btn(accent: str = None) -> str:
    c = t()
    ac = accent or c['accent']
    return f"""
        QPushButton {{
            background: {ac}10; border: 1px solid {ac}30;
            border-radius: 8px; color: {ac}; font-weight: 500; padding: 8px 20px;
            font-size: 13px;
        }}
        QPushButton:hover {{ background: {ac}20; border-color: {ac}60; }}
        QPushButton:pressed {{ background: {ac}40; }}
    """


def danger_btn() -> str:
    c = t()
    return f"""
        QPushButton {{
            background: {c['danger']}15; border: 1px solid {c['danger']}30;
            border-radius: 7px; color: {c['danger']}; font-size: 12px;
        }}
        QPushButton:hover {{ background: {c['danger']}30; }}
    """


def section_label_style() -> str:
    c = t()
    return f"color: {c['text_muted']}; font-size: 10px; font-weight: 700; letter-spacing: 1px; background: transparent;"


def card_style() -> str:
    c = t()
    return f"""
        QFrame {{
            background: {c['bg_panel']}; border: 1px solid {c['border']};
            border-radius: 12px;
            padding: 16px;
        }}
    """


def drop_area_style(hover: bool = False) -> str:
    c = t()
    if hover:
        return f"""
            QFrame {{
                background: {c['accent']}10; border: 2px dashed {c['accent']};
                border-radius: 8px;
            }}
        """
    return f"""
        QFrame {{
            background: {c['bg_card']}; border: 2px dashed {c['border']};
            border-radius: 8px;
        }}
        QFrame:hover {{
            border-color: {c['accent']}80; background: {c['accent']}08;
        }}
    """
