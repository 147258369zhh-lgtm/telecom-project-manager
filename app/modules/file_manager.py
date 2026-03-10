"""
文件管理模块 — 文件操作、AutoCAD打开、WPS打开等
"""
import os
import subprocess
import shutil
from pathlib import Path
from PySide6.QtWidgets import QMessageBox
from app.config import get_config


def get_file_type(file_path: str) -> str:
    """根据文件扩展名判断文件类型"""
    ext = Path(file_path).suffix.lower()
    type_map = {
        '.dwg': 'dwg', '.dxf': 'dwg',
        '.doc': 'doc', '.docx': 'doc',
        '.xls': 'xls', '.xlsx': 'xls', '.et': 'xls',
        '.pdf': 'pdf',
        '.jpg': 'img', '.jpeg': 'img', '.png': 'img',
        '.bmp': 'img', '.gif': 'img', '.tif': 'img', '.tiff': 'img',
        '.zip': 'zip', '.rar': 'zip', '.7z': 'zip',
    }
    return type_map.get(ext, 'other')


def get_file_icon(file_type: str) -> str:
    """获取文件类型对应的图标emoji"""
    icons = {
        'dwg': '📐',
        'doc': '📝',
        'xls': '📊',
        'pdf': '📄',
        'img': '🖼',
        'zip': '📦',
        'other': '📎',
    }
    return icons.get(file_type, '📎')


def open_file(file_path: str, parent=None) -> bool:
    """用系统默认程序打开文件"""
    if not os.path.exists(file_path):
        QMessageBox.warning(parent, "文件不存在", f"文件不存在或已移动：\n{file_path}")
        return False
    try:
        os.startfile(file_path)
        return True
    except Exception as e:
        QMessageBox.critical(parent, "打开失败", f"无法打开文件：\n{str(e)}")
        return False


def open_with_autocad(file_path: str, parent=None) -> bool:
    """用 AutoCAD 打开 DWG 文件"""
    if not os.path.exists(file_path):
        QMessageBox.warning(parent, "文件不存在", f"文件不存在：\n{file_path}")
        return False

    cfg = get_config()
    autocad_path = cfg.get('autocad_path', '')

    # 如果未配置路径，先尝试自动查找
    if not autocad_path or not os.path.exists(autocad_path):
        autocad_path = _find_autocad()
        if autocad_path:
            from app.config import update_config
            update_config('autocad_path', autocad_path)

    if not autocad_path:
        # 尝试系统默认打开
        try:
            os.startfile(file_path)
            return True
        except Exception:
            QMessageBox.warning(parent, "AutoCAD未找到",
                "未找到AutoCAD安装路径，已尝试系统默认打开。\n"
                "您可在 设置 → AutoCAD路径 中手动配置。")
            return False

    try:
        subprocess.Popen([autocad_path, file_path])
        return True
    except Exception as e:
        # 回退到系统默认
        try:
            os.startfile(file_path)
            return True
        except Exception:
            QMessageBox.critical(parent, "打开失败", f"AutoCAD打开失败：\n{str(e)}")
            return False


def _find_autocad() -> str:
    """自动在常见位置查找 AutoCAD 可执行文件"""
    search_dirs = [
        r"C:\Program Files\Autodesk",
        r"C:\Program Files (x86)\Autodesk",
        r"D:\Program Files\Autodesk",
        r"D:\Autodesk",
    ]
    for base in search_dirs:
        if not os.path.exists(base):
            continue
        for entry in sorted(os.listdir(base), reverse=True):
            if 'AutoCAD' in entry:
                exe = os.path.join(base, entry, 'acad.exe')
                if os.path.exists(exe):
                    return exe
    return ''


def open_folder(folder_path: str, parent=None) -> bool:
    """在资源管理器中打开文件夹"""
    if not os.path.exists(folder_path):
        try:
            os.makedirs(folder_path, exist_ok=True)
        except Exception:
            QMessageBox.warning(parent, "目录不存在", f"目录不存在：\n{folder_path}")
            return False
    try:
        subprocess.Popen(['explorer', folder_path])
        return True
    except Exception:
        try:
            os.startfile(folder_path)
            return True
        except Exception as e:
            QMessageBox.critical(parent, "打开失败", str(e))
            return False


def copy_to_project_dir(src_path: str, project_dir: str, sub_folder: str = '') -> str:
    """将文件复制到项目目录，返回目标路径"""
    if not project_dir:
        return src_path  # 未设置项目目录，返回原路径

    dest_dir = Path(project_dir)
    if sub_folder:
        dest_dir = dest_dir / sub_folder
    dest_dir.mkdir(parents=True, exist_ok=True)

    src = Path(src_path)
    dest = dest_dir / src.name
    # 避免覆盖同名文件，加数字后缀
    counter = 1
    while dest.exists():
        dest = dest_dir / f"{src.stem}_{counter}{src.suffix}"
        counter += 1

    shutil.copy2(str(src), str(dest))
    return str(dest)


def format_file_size(size_bytes: int) -> str:
    """格式化文件大小"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"


def get_file_size_str(file_path: str) -> str:
    try:
        return format_file_size(os.path.getsize(file_path))
    except Exception:
        return "未知"
