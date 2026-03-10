import os
import shutil
import uuid
import time
from pathlib import Path

# 取代 QAxWidget，直接使用 Windows 底层黑客技术操控原厂进程
import win32com.client
import win32gui
import win32con
import pythoncom
import win32process

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSizePolicy
)
from qfluentwidgets import PrimaryPushButton, TitleLabel, IndeterminateProgressRing, StrongBodyLabel, InfoBar, InfoBarPosition


class HwndContainerWidget(QWidget):
    """绝对物理底座：管理真实原生系统进程窗口 HWND"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.child_hwnd = 0

    def set_child_hwnd(self, hwnd):
        self.child_hwnd = hwnd
        self._sync_size()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._sync_size()
        # 针对最大化时的瞬间形变，补发延时指令防底层滞后
        QTimer.singleShot(100, self._sync_size)
        QTimer.singleShot(300, self._sync_size)

    def _sync_size(self):
        if self.child_hwnd:
            try:
                # 给定硬性坐标 (针对 GA_ROOT 这种曾是桌面顶级窗口的存在，MoveWindow 更加暴力有效)
                win32gui.MoveWindow(self.child_hwnd, 0, 0, self.width(), self.height(), True)
                
                # 强行下发 C++ 系统底层窗口占位参数 (双保底)
                win32gui.SetWindowPos(
                    self.child_hwnd, 0, 0, 0, 
                    self.width(), self.height(), 
                    win32con.SWP_NOZORDER | win32con.SWP_NOACTIVATE | win32con.SWP_FRAMECHANGED
                )
                # 针对脱离宿主渲染层带来的残影截断，进行物理像素级暴风洗地刷新
                flags = win32con.RDW_INVALIDATE | win32con.RDW_ALLCHILDREN | win32con.RDW_UPDATENOW | win32con.RDW_ERASE
                win32gui.RedrawWindow(self.child_hwnd, None, None, flags)
            except:
                pass


class NativeOfficeViewer(QWidget):
    """
    终极解耦、原生 Office 预览内核 (Win32 HWND 劫持版)。
    彻底摒弃卡顿且充满缝隙 BUG 的 QAxWidget，将真实外部软件窗口暴力嵌合。
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_file = None
        self.app = None
        self.doc = None
        self.hwnd = 0
        self._setup_core()

    def _setup_core(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0)
        
        self.hint_lbl = StrongBodyLabel("未加载文档")
        self.hint_lbl.setAlignment(Qt.AlignCenter)
        self.hint_lbl.setStyleSheet("color: #666;")
        
        self.progress_ring = IndeterminateProgressRing()
        self.progress_ring.setFixedSize(50, 50)
        self.progress_ring.setTextVisible(True)
        self.progress_ring.hide()
        
        # Win32 HWND 画布
        self.ole_container = HwndContainerWidget()
        self.ole_container.setStyleSheet("background-color: #E5E5E5;") 
        self.ole_container.hide()
        
        self.layout.addWidget(self.hint_lbl)
        self.layout.addWidget(self.progress_ring, 0, Qt.AlignCenter)
        self.layout.addWidget(self.ole_container)
        
    def show_hint(self, text):
        self._destroy_office_process()
        self.progress_ring.stop()
        self.progress_ring.hide()
        self.ole_container.hide()
        self.hint_lbl.setText(text)
        self.hint_lbl.show()

    def load_file(self, file_path: str):
        if not file_path or not os.path.exists(file_path): 
            self.show_hint("指定的文件不存在")
            return
        
        self.current_file = file_path
        self.hint_lbl.hide()
        self.ole_container.hide()
        self._destroy_office_process()
        
        self.progress_ring.start()
        self.progress_ring.show()
        
        # 排队交回主线程缓冲
        QTimer.singleShot(50, self._perform_hwnd_mount)

    def _perform_hwnd_mount(self):
        try:
            # 初始化 COM
            pythoncom.CoInitialize() 
            
            abs_path = os.path.abspath(self.current_file).replace("/", "\\")
            ext = os.path.splitext(abs_path)[1].lower()
            
            self.hwnd = 0
            
            if ext in ['.xls', '.xlsx', '.xlsm']:
                # 独立派生全新 Excel 进程 (防止干扰用户自己开的 Excel)
                self.app = win32com.client.DispatchEx("Excel.Application")
                # 绝密封闭：不要让它在桌面上“闪现”
                self.app.Visible = False
                self.app.DisplayAlerts = False
                
                try: 
                    self.app.ExecuteExcel4Macro('SHOW.TOOLBAR("Ribbon",False)')
                    self.app.DisplayFormulaBar = False
                except: pass
                
                self.doc = self.app.Workbooks.Open(abs_path)
                try: 
                    self.hwnd = win32gui.GetAncestor(self.app.Hwnd, win32con.GA_ROOT)
                except:
                    self.hwnd = self.app.Hwnd
                
            elif ext in ['.doc', '.docx']:
                self.app = win32com.client.DispatchEx("Word.Application")
                self.app.Visible = False  # 隐藏状态启动
                self.app.DisplayAlerts = False
                
                self.doc = self.app.Documents.Open(abs_path)
                
                # 轮询等待系统为其生成可见窗口并捕获 Hwnd
                for _ in range(50): # 增加等待时间，防止大型文档加载慢
                    try:
                        ahwnd = self.app.ActiveWindow.Hwnd
                        if ahwnd:
                            # 循线追踪找到它真正的顶级主窗体 (防止抓到子部件导致尺寸丢失)
                            root = win32gui.GetAncestor(ahwnd, win32con.GA_ROOT)
                            if root:
                                self.hwnd = root
                                break
                    except:
                        pass
                    time.sleep(0.1)
                        
            if not self.hwnd:
                raise ValueError("Win32内核未能捕获到已启动的 Office 窗口系统句柄。")
                
            # ====== 核心大杀器: Win32 窗口接管/劫持 ======
            # 1. 扒掉边框和系统外衣 (去掉标题栏拉伸框等)
            style = win32gui.GetWindowLong(self.hwnd, win32con.GWL_STYLE)
            style = style & ~win32con.WS_CAPTION & ~win32con.WS_THICKFRAME & ~win32con.WS_MINIMIZEBOX & ~win32con.WS_MAXIMIZEBOX & ~win32con.WS_SYSMENU & ~win32con.WS_POPUP
            # 注入身为“子控件”的基因
            style = style | win32con.WS_CHILD
            win32gui.SetWindowLong(self.hwnd, win32con.GWL_STYLE, style)
            
            # 1b. 剩离扩展样式中导致 DWM 合成层透明鬼框的项目
            # WS_EX_APPWINDOW 将它跢出任务栏，WS_EX_LAYERED 关闭透明层合成
            ex_style = win32gui.GetWindowLong(self.hwnd, win32con.GWL_EXSTYLE)
            ex_style = ex_style & ~win32con.WS_EX_APPWINDOW & ~win32con.WS_EX_LAYERED
            win32gui.SetWindowLong(self.hwnd, win32con.GWL_EXSTYLE, ex_style)
            
            # 2. 强行认贼作父，将 Office 的窗口归宿绑定到咱们 Qt 的纯白板子里
            # DwmSetWindowAttribute CLOAK: tell DWM to invisibilize this window entirely
            # before SetParent. This is cleaner than SW_HIDE because DWM won't render
            # any ghost/transparent frame for a cloaked window during the reparenting.
            import ctypes
            try:
                DWMWA_CLOAK = 13
                cloak_val = ctypes.c_int(1)
                ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    self.hwnd, DWMWA_CLOAK,
                    ctypes.byref(cloak_val), ctypes.sizeof(cloak_val))
            except: pass
            
            qt_hwnd = int(self.ole_container.winId())
            win32gui.SetParent(self.hwnd, qt_hwnd)
            
            # Un-cloak after reparenting so it renders inside our Qt container
            try:
                uncloak = ctypes.c_int(0)
                ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    self.hwnd, DWMWA_CLOAK,
                    ctypes.byref(uncloak), ctypes.sizeof(uncloak))
            except: pass
            
            # 2b. SetParent 会在桌面上留下 DWM 合成层的透明残影（透明鬼框）
            # 必须强制刷新桌面 HWND 把那一帧无效区彻底清空
            try:
                desktop_hwnd = win32gui.GetDesktopWindow()
                win32gui.RedrawWindow(desktop_hwnd, None, None,
                    win32con.RDW_INVALIDATE | win32con.RDW_ALLCHILDREN | win32con.RDW_UPDATENOW | win32con.RDW_ERASE)
            except: pass
            
            # 3. 彻底嵌入完成后，再将其重见天日，避免在桌面闪烁
            try: self.app.Visible = True
            except: pass
            
            # 恢复到 NORMAL 状态，以接受 MoveWindow 指令控制（因为如果是 MAXIMIZED 会抵抗位置修正）
            win32gui.ShowWindow(self.hwnd, win32con.SW_RESTORE)
            
            # 4. 交接管理权
            self.ole_container.set_child_hwnd(self.hwnd)
            
            # 5. 暴力抹除 WPS 等国产软件喜欢附带弹出的多余空白“主页/中心页”
            # 从寄生存活下来的文档窗口中取得它背后程序的底层 PID
            _, pid = win32process.GetWindowThreadProcessId(self.hwnd)
            
            def enum_cb(h, _):
                # 寻找桌面上：如果和我们要嵌入的窗口处于同一后台程序分支且依然在“抛头露面”的无关弹窗，全部隐形
                if h != self.hwnd and win32gui.IsWindowVisible(h):
                    _, h_pid = win32process.GetWindowThreadProcessId(h)
                    if h_pid == pid:
                        win32gui.ShowWindow(h, win32con.SW_HIDE)
            
            win32gui.EnumWindows(enum_cb, None)
            
            # UI 收尾
            from PySide6.QtWidgets import QApplication
            QApplication.processEvents()
            
            self.progress_ring.stop()
            self.progress_ring.hide()
            self.ole_container.show()
            self.ole_container._sync_size()
            
            InfoBar.success("超级原生嵌入", f"真实系统进程已强行合并至主窗体，彻底终结缝隙残像！", 
                            duration=2500, position=InfoBarPosition.TOP_RIGHT, parent=self)
            
        except Exception as e:
            self._handle_ax_error(str(e))
            
    def _handle_ax_error(self, err_msg):
        self.show_hint(f"强行嵌合 Win32 窗口进程时遭遇抵抗，挂载失败。\n建议直接点击上方蓝色按钮在外部查看。\n错误诊断: {err_msg}")

    def _destroy_office_process(self):
        """摧毁幽灵进程和绑定的劫持链"""
        if self.ole_container:
            self.ole_container.child_hwnd = 0
            
        # 安全释放并关闭
        if self.hwnd:
            try: win32gui.SetParent(self.hwnd, 0)
            except: pass
            
        if self.doc:
            try: self.doc.Close(False)
            except: pass
            
        if self.app:
            try: self.app.Quit()
            except: pass
            
        self.doc = None
        self.app = None
        self.hwnd = 0


class WpsPreviewTab(QWidget):
    """
    专为管家主项目详情界面定制的带有 Title 和工具栏的 Preview 外壳 Tab
    后期改变位置时，可以直接带走内部的 NativeOfficeViewer，抛弃这层外壳。
    """
    def __init__(self, project=None, parent=None):
        super().__init__(parent)
        self.project = project
        self.current_file = None
        self.setup_ui()

    def setup_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(20, 20, 20, 20)
        self.layout.setSpacing(15)

        self.header_layout = QHBoxLayout()
        self.title_lbl = TitleLabel("未选择文件")
        
        self.edit_btn = PrimaryPushButton("在独立的外部办公窗口中打开")
        self.edit_btn.clicked.connect(self._open_external)
        self.edit_btn.hide()
        
        self.header_layout.addWidget(self.title_lbl)
        self.header_layout.addStretch(1)
        self.header_layout.addWidget(self.edit_btn)
        self.layout.addLayout(self.header_layout)

        # ====== 核心挂载层：纯净无依赖的预览构件 ======
        self.viewer = NativeOfficeViewer(self)
        self.viewer.show_hint("请在左侧列表中选择要预览的文档")
        self.layout.addWidget(self.viewer, 1)

    def load_file(self, file_path: str):
        if not os.path.exists(file_path): return
        
        self.current_file = file_path
        file_name = os.path.basename(file_path)
        self.title_lbl.setText(f"纯血模式: {file_name}")
        self.edit_btn.show()

        # 调用底层内核开始加载
        self.viewer.load_file(file_path)

    def _open_external(self):
        """脱离软件束缚，直接唤醒系统级进程"""
        if self.current_file and os.path.exists(self.current_file):
            try:
                import subprocess
                if os.name == 'nt':
                    os.startfile(self.current_file)
                else:
                    subprocess.call(['open', self.current_file])
            except Exception as e:
                InfoBar.error("外部打开失败", f"{str(e)}", parent=self)

    def closeEvent(self, event):
        if hasattr(self, 'viewer') and self.viewer:
            if hasattr(self.viewer, '_destroy_office_process'):
                self.viewer._destroy_office_process()
        super().closeEvent(event)
