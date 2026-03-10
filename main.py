"""
通信设计项目管家 — 程序入口
"""
import sys
import traceback
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from qfluentwidgets import MessageBox
from app.config import logger, LOGS_DIR

from app.database import init_db
from app.ui.styles import DARK_THEME
from app.ui.main_window import MainWindow


def handle_exception(exc_type, exc_value, exc_traceback):
    """全局异常处理器：弹出提示并记录日志"""
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return

    err_msg = "".join(traceback.format_exception(exc_type, exc_value, exc_traceback))
    logger.error(f"捕获到未处理的致命异常: \n{err_msg}")

    # 弹出傻瓜式报错窗口
    try:
        if QApplication.instance():
            dlg = MessageBox(
                "系统发生预期外的技术故障",
                f"抱歉，程序遇到一个错误。我们将相关信息记录在了以下路径：\n\n{LOGS_DIR}\n\n请将该路径下的最新日志发送给技术人员进行诊断处理。",
                QApplication.activeWindow() or None
            )
            dlg.exec()
    except:
        pass


def main():
    # 设置全局异常钩子
    sys.excepthook = handle_exception
    
    # 初始化数据库
    init_db()
    
    # 挂载所有模块到注册中心
    from app.core.init_modules import register_all_modules
    register_all_modules()

    # 创建应用
    app = QApplication(sys.argv)
    app.setApplicationName("通信设计项目管家")
    app.setOrganizationName("CommDesign")

    # 设置默认字体
    font = QFont("Microsoft YaHei UI", 10)
    app.setFont(font)

    # 注：移除硬编码的 app.setStyleSheet(DARK_THEME)
    # 由 qfluentwidgets 的 setTheme 和 FluentWindow 的内建机制接管全局样式

    # 创建主窗口
    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
