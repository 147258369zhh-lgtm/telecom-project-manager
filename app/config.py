"""
应用配置管理模块
"""
import json
import os
import sys
from pathlib import Path
from app.utils.logger import logger


# 环境感知
IS_RELEASE = getattr(sys, 'frozen', False)

# 应用数据目录
APP_DATA_DIR = Path(os.environ.get('APPDATA', '')) / "通信设计项目管家"
DB_PATH = APP_DATA_DIR / "projects.db"
CONFIG_PATH = APP_DATA_DIR / "config.json"
TEMPLATES_DIR = APP_DATA_DIR / "templates"
LOGS_DIR = APP_DATA_DIR / "logs"
BACKUPS_DIR = APP_DATA_DIR / "backups"

# 确保目录存在
for d in [APP_DATA_DIR, TEMPLATES_DIR, LOGS_DIR, BACKUPS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# 初始化日志系统
logger.init(LOGS_DIR)

# 默认配置
DEFAULT_CONFIG = {
    "theme": "dark",
    "autocad_path": "",
    "wps_path": "",
    "default_save_dir": str(Path.home() / "Documents" / "通信设计项目"),
    "pms_url": "https://cpms.it.chinamobile.com/pms/index.html#/out/home",
    "city_list": [
        "广州", "深圳", "佛山", "东莞", "中山", "珠海",
        "惠州", "江门", "肇庆", "清远", "韶关", "河源",
        "梅州", "汕头", "汕尾", "揭阳", "潮州", "湛江",
        "茂名", "阳江", "云浮"
    ],
    "project_type_list": [
        "新建工程", "扩容工程", "改造工程", "迁改工程",
        "应急工程", "维护工程", "勘察设计"
    ],
    "file_naming_template": "{项目编号}_{文件类型}_{版本}",
    "file_categories_lixiang": ["批复文件", "合同", "委托书", "设计任务书", "其他"],
    "file_categories_kancha": ["现场照片", "勘察记录", "坐标数据", "其他"],
    "window_width": 1400,
    "window_height": 860,
}


def load_config() -> dict:
    """加载配置文件"""
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
            # 合并默认配置（新版本可能有新字段）
            for k, v in DEFAULT_CONFIG.items():
                if k not in cfg:
                    cfg[k] = v
            return cfg
        except Exception:
            pass
    return DEFAULT_CONFIG.copy()


def save_config(config: dict):
    """保存配置文件"""
    with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


# 全局配置单例
_config = None


def get_config() -> dict:
    global _config
    if _config is None:
        _config = load_config()
    return _config


def update_config(key: str, value):
    cfg = get_config()
    cfg[key] = value
    save_config(cfg)
