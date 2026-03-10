"""
模块注册初始化脚本 - 项目启动前在此统一将功能模块挂载到 Registry
"""
from app.core.registry import registry, ModuleSpec
from qfluentwidgets import FluentIcon as FIF

from app.ui.tabs.lixiang_tab import LiXiangTab
from app.ui.tabs.project_files_tab import ProjectFilesTab
from app.ui.tabs.kancha_tab import KanChaTab
from app.ui.tabs.sheji_tab import SheJiTab
from app.ui.tabs.shangchuan_tab import ShangChuanTab
from app.ui.tabs.linkage_tab import LinkageTab
from app.ui.tabs.wps_preview_tab import WpsPreviewTab

def register_all_modules():
    """集中注册业务模块"""
    # 基础信息的优先级排序等可作为扩展属性留待以后
    registry.register_module(ModuleSpec("lixiang", "立项信息", FIF.INFO, LiXiangTab))
    registry.register_module(ModuleSpec("files", "项目文件", FIF.DOCUMENT, ProjectFilesTab))
    registry.register_module(ModuleSpec("kancha", "勘察记录", FIF.CAMERA, KanChaTab))
    registry.register_module(ModuleSpec("sheji", "设计图纸", FIF.EDIT, SheJiTab))
    registry.register_module(ModuleSpec("shangchuan", "资料上传", FIF.UP, ShangChuanTab))
    registry.register_module(ModuleSpec("linkage", "联动方案", FIF.LINK, LinkageTab))
    registry.register_module(ModuleSpec("wps", "文档预览", FIF.VIEW, WpsPreviewTab))
