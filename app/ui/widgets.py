"""
通用自定义控件库 — 苹果风格，完全主题感知
"""
import os
from PySide6.QtWidgets import (
    QWidget, QLabel, QHBoxLayout, QVBoxLayout,
    QPushButton, QFrame, QFileDialog, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QColor, QPainter, QBrush, QPen, QFont

from app.ui.styles import STAGE_COLORS, get_theme_colors


# ─── 阶段徽章 ──────────────────────────────────────────────────────────────────

class StageBadge(QLabel):
    """阶段标签徽章（紧凑彩色药丸形）"""
    def __init__(self, stage: str, parent=None):
        super().__init__(parent)
        self.set_stage(stage)
        self.setAlignment(Qt.AlignCenter)
        self.setContentsMargins(0, 0, 0, 0)

    def set_stage(self, stage: str):
        self.setText(f" {stage} ")
        colors = STAGE_COLORS.get(stage, {"bg": "#2d3346", "text": "#94a3b8"})
        self.setStyleSheet(f"""
            QLabel {{
                background: {colors['bg']};
                color: {colors['text']};
                border-radius: 12px;
                font-size: 11px;
                font-weight: 700;
                padding: 4px 12px;
                letter-spacing: 0.5px;
            }}
        """)
        self.adjustSize()
        self.setFixedHeight(24)


# ─── 阶段进度条 ────────────────────────────────────────────────────────────────

class StageProgressBar(QWidget):
    """macOS 分段控件风格的阶段进度条"""
    stage_clicked = Signal(str)
    STAGES = ["立项", "勘察", "设计", "上传", "完成"]

    def __init__(self, current_stage: str, parent=None):
        super().__init__(parent)
        self.current_stage = current_stage
        self.setFixedHeight(28)
        self.setup_ui()

    def setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setSpacing(1)
        layout.setContentsMargins(0, 0, 0, 0)

        try:
            current_idx = self.STAGES.index(self.current_stage)
        except ValueError:
            current_idx = 0

        c = get_theme_colors()
        self.stage_btns = []

        for i, stage in enumerate(self.STAGES):
            btn = QPushButton(stage)
            btn.setFixedHeight(28)
            btn.setCursor(Qt.PointingHandCursor)

            is_done = i < current_idx
            is_current = i == current_idx
            colors = STAGE_COLORS.get(stage, {})

            if is_done:
                style = f"""
                    QPushButton {{
                        background: {c['success']}18;
                        color: {c['success']};
                        border: 1px solid {c['success']}30;
                        font-size: 13px; font-weight: 500;
                        padding: 0 16px;
                    }}
                    QPushButton:hover {{ background: {c['success']}28; }}
                """
            elif is_current:
                style = f"""
                    QPushButton {{
                        background: {colors.get('bg', c['accent_bg'])};
                        color: {colors.get('text', c['accent'])};
                        border: 1px solid {colors.get('text', c['accent'])}50;
                        font-size: 13px; font-weight: 700;
                        padding: 0 16px;
                    }}
                """
            else:
                style = f"""
                    QPushButton {{
                        background: transparent;
                        color: {c['text_muted']};
                        border: 1px solid {c['border']};
                        font-size: 13px; font-weight: 400;
                        padding: 0 16px;
                    }}
                    QPushButton:hover {{ color: {c['text_secondary']}; background: {c['bg_card']}; }}
                """

            radius_left = "14px" if i == 0 else "0"
            radius_right = "14px" if i == len(self.STAGES) - 1 else "0"
            left_border = "" if i == 0 else "border-left: none;"
            style = style.replace("padding: 0 16px;", f"padding: 0 16px; border-radius: {radius_left} {radius_right} {radius_right} {radius_left}; {left_border}")

            btn.setStyleSheet(style)
            sname = stage
            btn.clicked.connect(lambda _, s=sname: self.stage_clicked.emit(s))
            layout.addWidget(btn)
            self.stage_btns.append(btn)

    def update_stage(self, stage: str):
        self.current_stage = stage
        while self.layout().count():
            item = self.layout().takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.stage_btns.clear()
        self.setup_ui()


# ─── 文件拖拽区 ────────────────────────────────────────────────────────────────

class FileDropArea(QFrame):
    """文件拖拽上传区 — 苹果风格"""
    files_dropped = Signal(list)

    def __init__(self, hint="拖入文件或点击选择", parent=None):
        super().__init__(parent)
        self.hint = hint
        self.setAcceptDrops(True)
        self._hovering = False
        self.setup_ui()
        self.refresh_style()

    def setup_ui(self):
        self.setMinimumHeight(120)
        self.setMaximumHeight(120)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        icon_lbl = QLabel("↑")
        icon_lbl.setAlignment(Qt.AlignCenter)
        icon_lbl.setStyleSheet("font-size:32px; font-weight:300; background:transparent; border:none;")
        icon_lbl.setFixedWidth(40)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        text_col.setAlignment(Qt.AlignCenter)

        self.main_lbl = QLabel(self.hint)
        self.main_lbl.setStyleSheet("font-size:14px; font-weight:600; background:transparent; border:none;")

        sub_lbl = QLabel("支持拖入或点击选择任意格式")
        sub_lbl.setStyleSheet("font-size:12px; opacity:0.7; background:transparent; border:none;")

        text_col.addWidget(self.main_lbl)
        text_col.addWidget(sub_lbl)


        self.setCursor(Qt.PointingHandCursor)
        self._icon = icon_lbl
        self._sub = sub_lbl

    def refresh_style(self, hovering: bool = False):
        c = get_theme_colors()
        if hovering:
            self.setStyleSheet(f"""
                QFrame {{ background: {c['accent']}12; border: 2px dashed {c['accent']};
                    border-radius: 16px; margin: 4px; }}
            """)
            self.main_lbl.setStyleSheet(f"font-size:14px; font-weight:700; color:{c['accent']}; background:transparent; border:none;")
            self._icon.setStyleSheet(f"font-size:32px; font-weight:300; color:{c['accent']}; background:transparent; border:none;")
            self._sub.setStyleSheet(f"font-size:12px; color:{c['accent']}cc; background:transparent; border:none;")
        else:
            self.setStyleSheet(f"""
                QFrame {{ background: {c['bg_panel']}; border: 2px dashed {c['border']};
                    border-radius: 16px; margin: 4px; }}
                QFrame:hover {{ border-color: {c['accent']}80; background: {c['accent']}08; }}
            """)
            self.main_lbl.setStyleSheet(f"font-size:14px; font-weight:600; color:{c['text_secondary']}; background:transparent; border:none;")
            self._icon.setStyleSheet(f"font-size:32px; font-weight:300; color:{c['text_muted']}; background:transparent; border:none;")
            self._sub.setStyleSheet(f"font-size:12px; color:{c['text_muted']}; background:transparent; border:none;")

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.refresh_style(True)

    def dragLeaveEvent(self, event):
        self.refresh_style(False)

    def dropEvent(self, event):
        paths = [url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()]
        if paths:
            self.files_dropped.emit(paths)
        self.refresh_style(False)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            files, _ = QFileDialog.getOpenFileNames(self, "选择文件", "", "所有文件 (*.*)")
            if files:
                self.files_dropped.emit(files)


# ─── 空状态提示 ────────────────────────────────────────────────────────────────

class EmptyHint(QWidget):
    def __init__(self, icon="", text="暂无数据", subtext="", parent=None):
        super().__init__(parent)
        c = get_theme_colors()
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(6)

        if icon:
            icon_lbl = QLabel(icon)
            icon_lbl.setAlignment(Qt.AlignCenter)
            icon_lbl.setStyleSheet(f"font-size:48px; background:transparent; color:{c['text_muted']}80;")
            layout.addWidget(icon_lbl)

        text_lbl = QLabel(text)
        text_lbl.setAlignment(Qt.AlignCenter)
        text_lbl.setStyleSheet(f"color:{c['text_secondary']}; font-size:14px; font-weight:600; background:transparent;")
        layout.addWidget(text_lbl)

        if subtext:
            sub_lbl = QLabel(subtext)
            sub_lbl.setAlignment(Qt.AlignCenter)
            sub_lbl.setStyleSheet(f"color:{c['text_muted']}; font-size:12px; background:transparent;")
            layout.addWidget(sub_lbl)


# ─── 区块标题行 ────────────────────────────────────────────────────────────────

class SectionHeader(QWidget):
    """带分隔线的区块标题（可选操作按钮）"""
    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        c = get_theme_colors()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.setFixedHeight(28)

        lbl = QLabel(title.upper())
        lbl.setStyleSheet(f"color:{c['text_muted']}; font-size:12px; font-weight:700; "
                          f"letter-spacing:1px; background:transparent;")
        layout.addWidget(lbl)
        layout.addStretch()
        self.layout_ = layout

    def add_button(self, text: str, color: str = None) -> QPushButton:
        c = get_theme_colors()
        color = color or c['accent']
        btn = QPushButton(text)
        btn.setFixedHeight(26)
        btn.setStyleSheet(f"""
            QPushButton {{ background:{color}18; border:1px solid {color}30;
                border-radius:8px; color:{color}; font-size:12px;
                font-weight:600; padding:0 14px; }}
            QPushButton:hover {{ background:{color}30; }}
            QPushButton:pressed {{ background:{color}; color:#fff; }}
        """)
        self.layout_.addWidget(btn)
        return btn
