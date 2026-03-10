"""
上传阶段标签页 — 苹果风格，完全主题感知
已重构为 qfluentwidgets 版本
"""
import os
import json
import shutil
from pathlib import Path
from datetime import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFileDialog, QAbstractItemView, QHeaderView
)
from PySide6.QtCore import Qt, Signal, QThread
from PySide6.QtGui import QColor

from qfluentwidgets import (
    CardWidget, ListWidget, PushButton, PrimaryPushButton,
    SubtitleLabel, CaptionLabel, InfoBadge, InfoLevel,
    TableWidget, LineEdit, TextEdit, MessageBox, FluentIcon as FIF
)

import app.database as db
from app.config import get_config


class ShangChuanTab(QWidget):
    """上传阶段：文件打包 + PMS自动化 (Fluent版)"""
    status_changed = Signal(str)

    def __init__(self, project: dict, parent=None):
        super().__init__(parent)
        self.project = project
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setObjectName("ShangChuanTabContainer")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # ── 文件准备区 ──
        pack_group = CardWidget(self)
        pack_layout = QVBoxLayout(pack_group)
        pack_layout.setContentsMargins(16, 16, 16, 16)
        pack_layout.setSpacing(12)
        
        pack_title = SubtitleLabel("上传文件准备", self)
        pack_layout.addWidget(pack_title)

        # 命名规则
        rule_row = QHBoxLayout()
        rule_lbl = CaptionLabel("命名规则：", self)
        
        cfg = get_config()
        self.rule_edit = LineEdit(pack_group)
        self.rule_edit.setText(cfg.get('file_naming_template', '{项目编号}_{文件类型}_{版本}'))
        
        tip_lbl = CaptionLabel("变量：{项目编号} {项目名称} {文件类型} {版本} {日期}", self)
        tip_lbl.setTextColor(Qt.gray, Qt.gray)
        
        rule_row.addWidget(rule_lbl)
        rule_row.addWidget(self.rule_edit, 1)
        pack_layout.addLayout(rule_row)
        pack_layout.addWidget(tip_lbl)

        # 操作栏
        op_row = QHBoxLayout()
        refresh_btn = PushButton(FIF.SYNC, "刷新列表", self)
        refresh_btn.setMinimumWidth(100)
        refresh_btn.clicked.connect(self.load_data)
        
        pack_btn = PrimaryPushButton(FIF.COMPLETED, "一键打包整理", self)
        pack_btn.setMinimumWidth(140)
        pack_btn.clicked.connect(self.pack_files)
        
        self.sel_count_lbl = CaptionLabel("已选 0 / 0 个文件", self)
        self.sel_count_lbl.setTextColor(Qt.darkGray, Qt.lightGray)
        
        op_row.addWidget(refresh_btn)
        op_row.addStretch()
        op_row.addWidget(self.sel_count_lbl)
        op_row.addWidget(pack_btn)
        
        pack_layout.addLayout(op_row)

        # 文件选择列表
        self.file_list = ListWidget(self)
        self.file_list.setSelectionMode(QAbstractItemView.MultiSelection)
        self.file_list.setMaximumHeight(150)
        self.file_list.itemSelectionChanged.connect(self._update_sel_count)
        
        hint_lbl = CaptionLabel("点击选择要上传的文件（默认全选）", self)
        hint_lbl.setTextColor(Qt.gray, Qt.gray)
        
        pack_layout.addWidget(self.file_list)
        pack_layout.addWidget(hint_lbl)
        layout.addWidget(pack_group)

        # ── PMS 系统区 ──
        pms_group = CardWidget(self)
        pms_layout = QVBoxLayout(pms_group)
        pms_layout.setContentsMargins(16, 16, 16, 16)
        pms_layout.setSpacing(12)
        
        pms_title_row = QHBoxLayout()
        pms_title = SubtitleLabel("PMS 系统上传", self)
        url_lbl = CaptionLabel(f"  {cfg.get('pms_url','')[:60]}...", self)
        url_lbl.setTextColor(Qt.gray, Qt.gray)
        pms_title_row.addWidget(pms_title)
        pms_title_row.addWidget(url_lbl)
        pms_title_row.addStretch()
        pms_layout.addLayout(pms_title_row)

        btn_row = QHBoxLayout()
        open_btn = PrimaryPushButton(FIF.SEND, "打开 PMS 系统", self)
        open_btn.setMinimumWidth(140)
        open_btn.clicked.connect(self.open_pms)
        
        auto_btn = PushButton(FIF.ROBOT, "自动化上传辅助", self)
        auto_btn.setMinimumWidth(140)
        auto_btn.clicked.connect(self.start_auto_upload)
        
        log_btn = PushButton(FIF.DOCUMENT, "上传日志", self)
        log_btn.setMinimumWidth(100)
        log_btn.clicked.connect(self.show_logs)
        
        btn_row.addWidget(open_btn)
        btn_row.addWidget(auto_btn)
        btn_row.addStretch()
        btn_row.addWidget(log_btn)
        
        pms_layout.addLayout(btn_row)

        # 日志显示
        self.log_display = TextEdit(self)
        self.log_display.setReadOnly(True)
        self.log_display.setMaximumHeight(80)
        self.log_display.setPlaceholderText("操作日志...")
        pms_layout.addWidget(self.log_display)
        
        layout.addWidget(pms_group)

        # ── 上传历史 ──
        hist_group = CardWidget(self)
        hist_layout = QVBoxLayout(hist_group)
        hist_layout.setContentsMargins(16, 16, 16, 16)
        hist_layout.setSpacing(12)
        hist_title = SubtitleLabel("上传历史记录", self)
        hist_layout.addWidget(hist_title)

        self.hist_table = TableWidget(self)
        self.hist_table.setColumnCount(4)
        self.hist_table.setHorizontalHeaderLabels(["上传时间", "状态", "文件数", "备注"])
        self.hist_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.hist_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.hist_table.verticalHeader().hide()
        self.hist_table.setMaximumHeight(130)
        
        hist_layout.addWidget(self.hist_table)
        layout.addWidget(hist_group)

    def load_data(self):
        self.file_list.clear() # type: ignore
        all_files = []
        for module in ['lixiang', 'kancha', 'sheji', 'sheji_doc']:
            for f in db.get_project_files(self.project['id'], module, latest_only=True):
                all_files.append(f)
        for f in [b for b in db.get_budget_files(self.project['id']) if b.get('is_latest')]:
            all_files.append(f)

        for f in all_files:
            exists = os.path.exists(f['file_path'])
            ext = Path(f['file_path']).suffix.upper().lstrip('.') or 'FILE'
            ver = f.get('version', 'v1.0')
            text = f"[{ext}]  {f['file_name']}  ·  {ver}"
            if not exists:
                text += "   ⚠ 文件丢失"
                
            from PySide6.QtWidgets import QListWidgetItem
            lw = QListWidgetItem(text)
            lw.setData(Qt.UserRole, f)
            lw.setSelected(True)
            if not exists:
                lw.setForeground(Qt.darkRed)
            self.file_list.addItem(lw) # type: ignore

        self._update_sel_count()
        self.load_history()

    def _update_sel_count(self):
        total = self.file_list.count() # type: ignore
        sel = len([self.file_list.item(i)
                   for i in range(total)
                   if self.file_list.item(i).isSelected()]) # type: ignore
        self.sel_count_lbl.setText(f"已选 {sel} / {total} 个文件")

    def load_history(self):
        from PySide6.QtWidgets import QTableWidgetItem
        logs = db.get_upload_logs(self.project['id'])
        self.hist_table.setRowCount(len(logs))
        for i, log in enumerate(logs):
            self.hist_table.setItem(i, 0, QTableWidgetItem(log.get('upload_time', '')[:16]))
            status = log.get('status', '')
            si = QTableWidgetItem("成功" if status == 'success' else ("失败" if status == 'failed' else "部分"))
            if status == 'success':
                si.setForeground(Qt.darkGreen)
            elif status == 'failed':
                si.setForeground(Qt.darkRed)
            else:
                si.setForeground(Qt.darkYellow)
                
            self.hist_table.setItem(i, 1, si)
            try:
                files = json.loads(log.get('file_list', '[]'))
                self.hist_table.setItem(i, 2, QTableWidgetItem(str(len(files))))
            except Exception:
                self.hist_table.setItem(i, 2, QTableWidgetItem("-"))
            self.hist_table.setItem(i, 3, QTableWidgetItem(log.get('note', '')))

    def pack_files(self):
        selected = [self.file_list.item(i).data(Qt.UserRole)
                    for i in range(self.file_list.count()) # type: ignore
                    if self.file_list.item(i).isSelected()] # type: ignore
        if not selected:
            MessageBox("提示", "请先选择要打包的文件", self.window()).exec()
            return
        dest_dir = QFileDialog.getExistingDirectory(self, "选择打包目录", self.project.get('save_dir', ''))
        if not dest_dir:
            return

        out_dir = Path(dest_dir) / f"上传包_{self.project.get('code') or self.project.get('name','')}_{datetime.now().strftime('%Y%m%d')}"
        out_dir.mkdir(exist_ok=True)

        rule = self.rule_edit.text() or '{项目编号}_{文件类型}_{版本}'
        ok, fail = 0, 0
        for data in selected:
            if not data:
                continue
            src = data['file_path']
            if not os.path.exists(src):
                fail += 1
                continue
            new_name = rule.replace('{项目编号}', self.project.get('code','') or self.project.get('name',''))
            new_name = new_name.replace('{项目名称}', self.project.get('name',''))
            new_name = new_name.replace('{文件类型}', data.get('category', data.get('file_type','文件')))
            new_name = new_name.replace('{版本}', data.get('version','v1.0'))
            new_name = new_name.replace('{日期}', datetime.now().strftime('%Y%m%d'))
            dest_file = out_dir / (new_name + Path(src).suffix)
            try:
                shutil.copy2(src, str(dest_file))
                ok += 1
            except Exception:
                fail += 1

        msg = f"打包完成  成功 {ok} 个"
        if fail:
            msg += f"，失败 {fail} 个"
        self._log(msg)
        MessageBox("打包完成", f"{msg}\n\n输出目录：{out_dir}", self.window()).exec()

    def open_pms(self):
        cfg = get_config()
        url = cfg.get('pms_url', 'https://cpms.it.chinamobile.com/pms/index.html#/out/home')
        import subprocess
        try:
            subprocess.Popen(['msedge', url])
            self._log(f"已打开 Edge → {url}")
        except Exception:
            try:
                os.startfile(url)
                self._log("已打开浏览器")
            except Exception as e:
                MessageBox("打开失败", str(e), self.window()).exec()

    def start_auto_upload(self):
        selected = [self.file_list.item(i).data(Qt.UserRole)
                    for i in range(self.file_list.count()) # type: ignore
                    if self.file_list.item(i).isSelected()] # type: ignore
        file_paths = [f['file_path'] for f in selected if f and os.path.exists(f.get('file_path', ''))]
        if not file_paths:
            MessageBox("提示", "没有可上传的文件", self.window()).exec()
            return
            
        w = MessageBox("自动化上传",
            f"即将启动 PMS 自动化上传辅助：\n"
            f"• 自动打开 Edge 并导航到 PMS\n"
            f"• 自动填写项目编号：{self.project.get('code','')}\n"
            f"• 共 {len(file_paths)} 个文件\n\n继续？",
            self.window())
            
        if not w.exec():
            return
            
        self._log("正在启动 PMS 自动化...")
        self.auto_thread = PMSAutoThread(self.project, file_paths, self)
        self.auto_thread.log_signal.connect(self._log)
        self.auto_thread.done_signal.connect(self.on_auto_done)
        self.auto_thread.start()

    def on_auto_done(self, success: bool, msg: str):
        status = 'success' if success else 'failed'
        file_paths = [self.file_list.item(i).data(Qt.UserRole).get('file_path','') # type: ignore
                      for i in range(self.file_list.count()) # type: ignore
                      if self.file_list.item(i).isSelected()] # type: ignore
        db.add_upload_log(self.project['id'], file_paths, status, msg)
        self.load_history()
        self._log(f"完成：{msg}")

    def show_logs(self):
        logs = db.get_upload_logs(self.project['id'])
        if not logs:
            MessageBox("上传日志", "暂无上传记录", self.window()).exec()
            return
        text = "\n\n".join(f"[{l['upload_time'][:16]}]  {l['status']}\n{l.get('note','')}" for l in logs)
        MessageBox("上传日志", text, self.window()).exec()

    def _log(self, msg: str):
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_display.append(f"[{ts}]  {msg}")


class PMSAutoThread(QThread):
    log_signal = Signal(str)
    done_signal = Signal(bool, str)

    def __init__(self, project: dict, file_paths: list, parent=None):
        super().__init__(parent)
        self.project = project
        self.file_paths = file_paths

    def run(self):
        try:
            from playwright.sync_api import sync_playwright
            cfg = get_config()
            url = cfg.get('pms_url', 'https://cpms.it.chinamobile.com/pms/index.html#/out/home')
            self.log_signal.emit("启动 Edge 浏览器...")
            with sync_playwright() as p:
                exe = self._find_edge()
                browser = p.chromium.launch(executable_path=exe, headless=False,
                                            args=['--start-maximized'])
                page = browser.new_context(no_viewport=True).new_page()
                self.log_signal.emit("导航到 PMS 系统...")
                page.goto(url, timeout=30000)
                page.wait_for_timeout(4000)
                code = self.project.get('code', '')
                if code:
                    try:
                        for inp in page.query_selector_all('input[type="text"]')[:2]:
                            inp.fill(code)
                            self.log_signal.emit(f"已填写项目编号：{code}")
                            break
                    except Exception:
                        pass
                self.log_signal.emit(f"就绪，请在页面完成操作（共 {len(self.file_paths)} 个文件待上传）")
                for fp in self.file_paths:
                    self.log_signal.emit(f"  - {os.path.basename(fp)}")
                page.wait_for_timeout(300000)  # 5分钟
                browser.close()
            self.done_signal.emit(True, "上传 session 结束")
        except ImportError:
            self.log_signal.emit("Playwright 未安装，无法执行此操作")
            self.done_signal.emit(False, "Playwright 未安装")
        except Exception as e:
            self.log_signal.emit(f"错误：{str(e)}")
            self.done_signal.emit(False, str(e))

    def _find_edge(self):
        for p in [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                  r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]:
            if os.path.exists(p):
                return p
        return None
