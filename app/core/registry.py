"""
模块注册中心 (Registry) — 管理系统中各自独立的业务模块。
新功能只需在这里注册一次，主窗口将自动读取并装配界面，无需修改底座。
"""
from typing import Dict, Any, Type
from PySide6.QtWidgets import QWidget
from qfluentwidgets import FluentIconBase

from app.utils.logger import logger


class ModuleSpec:
    def __init__(self, 
                 route_key: str, 
                 name: str, 
                 icon: FluentIconBase, 
                 widget_class: Type[QWidget],
                 position: str = "scroll"): # "top", "scroll", "bottom"
        self.route_key = route_key
        self.name = name
        self.icon = icon
        self.widget_class = widget_class
        self.position = position


class Registry:
    _instance = None
    _modules: Dict[str, ModuleSpec] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._modules = {}
        return cls._instance

    @classmethod
    def register_module(cls, spec: ModuleSpec):
        """注册一个独立业务模块"""
        if spec.route_key in cls._modules:
            logger.warning(f"Registry: 模块路由 [{spec.route_key}] 已存在，将被覆盖。")
        cls._modules[spec.route_key] = spec
        logger.info(f"Registry: 成功挂载新模块: {spec.name} ({spec.route_key})")

    @classmethod
    def get_modules(cls) -> list[ModuleSpec]:
        """获取所有已注册模块（可根据需求增加权限过滤机制）"""
        return list(cls._modules.values())

    @classmethod
    def clear(cls):
        """清空注册表 (仅测试使用)"""
        cls._modules.clear()

registry = Registry()
