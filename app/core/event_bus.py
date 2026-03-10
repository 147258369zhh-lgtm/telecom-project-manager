"""
事件总线模块 (Event Bus) — 提供去中心化的发布订阅机制，彻底解耦组件间通信。
"""
from typing import Callable, Dict, List, Any
from app.utils.logger import logger


class EventBus:
    _instance = None
    _subscribers: Dict[str, List[Callable]] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._subscribers = {}
        return cls._instance

    @classmethod
    def subscribe(cls, event_name: str, callback: Callable):
        """订阅事件"""
        if event_name not in cls._subscribers:
            cls._subscribers[event_name] = []
        if callback not in cls._subscribers[event_name]:
            cls._subscribers[event_name].append(callback)
            logger.debug(f"EventBus: 订阅了事件 [{event_name}]")

    @classmethod
    def unsubscribe(cls, event_name: str, callback: Callable):
        """取消订阅事件"""
        if event_name in cls._subscribers and callback in cls._subscribers[event_name]:
            cls._subscribers[event_name].remove(callback)
            logger.debug(f"EventBus: 取消订阅事件 [{event_name}]")

    @classmethod
    def publish(cls, event_name: str, **kwargs: Any):
        """发布事件，传递参数"""
        logger.debug(f"EventBus: 发布事件 [{event_name}] with data: {kwargs}")
        if event_name in cls._subscribers:
            for callback in cls._subscribers[event_name]:
                try:
                    callback(**kwargs)
                except Exception as e:
                    logger.error(f"EventBus: 处理事件 [{event_name}] 时发生异常: {e}")

# 全局快捷调用单例
bus = EventBus()
