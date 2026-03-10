"""
SQLite 数据库操作模块 — 增加版本组、模板表、模板文件表
"""
import sqlite3
import json
import shutil
from datetime import datetime
from pathlib import Path
from app.config import DB_PATH, BACKUPS_DIR, logger


def get_connection():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def backup_db(label: str = "manual"):
    """执行数据库物理备份快照"""
    try:
        now = datetime.now().strftime("%Y%m%d_%H%M%S")
        bak_file = BACKUPS_DIR / f"projects_{label}_{now}.db.bak"
        shutil.copy2(DB_PATH, bak_file)
        logger.info(f"数据库自动备份成功: {bak_file.name}")
        return bak_file
    except Exception as e:
        logger.error(f"数据库自动备份失败: {e}")
        return None


def init_db():
    """初始化数据库（自动升级已有库）"""
    with get_connection() as conn:
        conn.executescript("""
        -- 项目表
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            code TEXT,
            city TEXT,
            project_type TEXT,
            stage TEXT DEFAULT '立项',
            created_date TEXT,
            remark TEXT,
            save_dir TEXT,
            template_id INTEGER,
            created_at TEXT DEFAULT (datetime('now','localtime')),
            updated_at TEXT DEFAULT (datetime('now','localtime'))
        );

        -- 版本组表（每个项目可建多个命名版本，如"变更版v1""修改版v2"）
        CREATE TABLE IF NOT EXISTS project_versions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            version_name TEXT NOT NULL,
            version_note TEXT,
            created_at TEXT DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
        );

        -- 项目文件表（统一管理所有文件，用 category 区分前/中/后期）
        CREATE TABLE IF NOT EXISTS project_files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            module TEXT NOT NULL DEFAULT 'files',
            category TEXT,
            file_name TEXT NOT NULL,
            file_path TEXT NOT NULL,
            file_type TEXT,
            version TEXT,
            version_note TEXT,
            version_id INTEGER,         -- 关联到 project_versions.id
            is_latest INTEGER DEFAULT 1,
            parent_id INTEGER,
            sort_order INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
            FOREIGN KEY (parent_id) REFERENCES project_files(id),
            FOREIGN KEY (version_id) REFERENCES project_versions(id)
        );

        -- 勘察记录表
        CREATE TABLE IF NOT EXISTS survey_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            survey_date TEXT,
            location TEXT,
            surveyor TEXT,
            note TEXT,
            created_at TEXT DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
        );

        -- 模板表
        CREATE TABLE IF NOT EXISTS templates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            created_at TEXT DEFAULT (datetime('now','localtime'))
        );

        -- 模板文件表（每条对应一个分类下的文件名模板）
        CREATE TABLE IF NOT EXISTS template_files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            template_id INTEGER NOT NULL,
            category TEXT NOT NULL,     -- '前期文件','中期文件','后期文件'
            file_label TEXT NOT NULL,   -- 显示名称，如"违约责任告知书"
            file_name_pattern TEXT,     -- 文件名模板，如"{项目名称}_{文件标签}_{日期}"
            source_path TEXT,           -- 用户上传的模板文件路径（可选）
            sort_order INTEGER DEFAULT 0,
            FOREIGN KEY (template_id) REFERENCES templates(id) ON DELETE CASCADE
        );

        -- 上传日志表
        CREATE TABLE IF NOT EXISTS upload_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            upload_time TEXT DEFAULT (datetime('now','localtime')),
            file_list TEXT,
            status TEXT,
            note TEXT,
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
        );

        -- 预算文件表（保留向后兼容）
        CREATE TABLE IF NOT EXISTS budget_files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            file_name TEXT NOT NULL,
            file_path TEXT NOT NULL,
            version TEXT,
            version_note TEXT,
            is_latest INTEGER DEFAULT 1,
            template_name TEXT,
            created_at TEXT DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
        );
        -- 联动规则表
        CREATE TABLE IF NOT EXISTS linkage_rules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            rule_json TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
        );

        -- 自定义文件分类表
        CREATE TABLE IF NOT EXISTS file_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            created_at TEXT DEFAULT (datetime('now','localtime'))
        );

        -- 全局联动规则库（跨项目共享）
        CREATE TABLE IF NOT EXISTS linkage_rule_library (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT DEFAULT '',
            rule_json TEXT NOT NULL DEFAULT '[]',
            created_at TEXT DEFAULT (datetime('now','localtime')),
            updated_at TEXT DEFAULT (datetime('now','localtime'))
        );
        """)

    _migrate_db()

    # 插入默认分类
    with get_connection() as conn:
        for cat in ['前期文件', '中期文件', '后期文件', '全部', '其他']:
            conn.execute("INSERT OR IGNORE INTO file_categories (name) VALUES (?)", (cat,))


def _migrate_db():
    """对已有库进行字段升级（幂等）"""
    with get_connection() as conn:
        # 给 project_files 增加 version_id 字段（若不存在）
        cols = [r[1] for r in conn.execute("PRAGMA table_info(project_files)").fetchall()]
        if 'version_id' not in cols:
            conn.execute("ALTER TABLE project_files ADD COLUMN version_id INTEGER")
        # 给 projects 增加 template_id 字段（若不存在）
        pcols = [r[1] for r in conn.execute("PRAGMA table_info(projects)").fetchall()]
        if 'template_id' not in pcols:
            conn.execute("ALTER TABLE projects ADD COLUMN template_id INTEGER")
        # 建立全局规则库表（若不存在）
        conn.execute("""
            CREATE TABLE IF NOT EXISTS linkage_rule_library (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT DEFAULT '',
                rule_json TEXT NOT NULL DEFAULT '[]',
                created_at TEXT DEFAULT (datetime('now','localtime')),
                updated_at TEXT DEFAULT (datetime('now','localtime'))
            )
        """)


# ─── 项目 CRUD ───────────────────────────────────────────────────────────────

def get_all_projects(filters: dict = None) -> list:
    with get_connection() as conn:
        sql = "SELECT * FROM projects WHERE 1=1"
        params = []
        if filters:
            if filters.get('keyword'):
                sql += " AND (name LIKE ? OR code LIKE ?)"
                kw = f"%{filters['keyword']}%"
                params += [kw, kw]
            if filters.get('city'):
                sql += " AND city = ?"
                params.append(filters['city'])
            if filters.get('project_type'):
                sql += " AND project_type = ?"
                params.append(filters['project_type'])
            if filters.get('stage'):
                sql += " AND stage = ?"
                params.append(filters['stage'])
        sql += " ORDER BY updated_at DESC"
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def get_project(project_id: int) -> dict:
    with get_connection() as conn:
        r = conn.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
        return dict(r) if r else None


def create_project(data: dict) -> int:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as conn:
        cur = conn.execute("""
            INSERT INTO projects (name, code, city, project_type, stage, created_date, remark, save_dir, template_id, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data.get('name', ''),
            data.get('code', ''),
            data.get('city', ''),
            data.get('project_type', ''),
            data.get('stage', '立项'),
            data.get('created_date', datetime.now().strftime("%Y-%m-%d")),
            data.get('remark', ''),
            data.get('save_dir', ''),
            data.get('template_id'),
            now, now
        ))
        pid = cur.lastrowid
        logger.info(f"创建新项目成功，ID: {pid}, 名称: {data.get('name')}")
        return pid


def update_project(project_id: int, data: dict):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    fields = ['name', 'code', 'city', 'project_type', 'stage', 'created_date', 'remark', 'save_dir', 'template_id']
    sets = ", ".join(f"{f}=?" for f in fields if f in data)
    vals = [data[f] for f in fields if f in data]
    if not sets:
        return
    vals += [now, project_id]
    with get_connection() as conn:
        conn.execute(f"UPDATE projects SET {sets}, updated_at=? WHERE id=?", vals)


def delete_project(project_id: int):
    # 宪法规定：高危修改前强制自动快照
    backup_db(f"del_proj_{project_id}")
    with get_connection() as conn:
        conn.execute("DELETE FROM projects WHERE id=?", (project_id,))
    logger.info(f"项目已删除，ID: {project_id}")


def update_project_stage(project_id: int, stage: str):
    with get_connection() as conn:
        conn.execute(
            "UPDATE projects SET stage=?, updated_at=datetime('now','localtime') WHERE id=?",
            (stage, project_id)
        )


# ─── 版本组 CRUD ──────────────────────────────────────────────────────────────

def get_project_versions(project_id: int) -> list:
    with get_connection() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM project_versions WHERE project_id=? ORDER BY created_at DESC",
            (project_id,)
        ).fetchall()]


def create_project_version(project_id: int, name: str, note: str = '') -> int:
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO project_versions (project_id, version_name, version_note) VALUES (?,?,?)",
            (project_id, name, note)
        )
        return cur.lastrowid


def update_project_version(version_id: int, name: str, note: str = ''):
    with get_connection() as conn:
        conn.execute(
            "UPDATE project_versions SET version_name=?, version_note=? WHERE id=?",
            (name, note, version_id)
        )


def delete_project_version(version_id: int):
    with get_connection() as conn:
        # 解除文件的版本关联
        conn.execute("UPDATE project_files SET version_id=NULL WHERE version_id=?", (version_id,))
        conn.execute("DELETE FROM project_versions WHERE id=?", (version_id,))


# ─── 项目文件 CRUD ───────────────────────────────────────────────────────────

def get_project_files(project_id: int, module: str = 'files', latest_only: bool = False,
                      category: str = None, version_id: int = None) -> list:
    with get_connection() as conn:
        sql = "SELECT * FROM project_files WHERE project_id=? AND module=?"
        params = [project_id, module]
        if latest_only:
            sql += " AND is_latest=1"
        if category and category != '全部':
            sql += " AND category=?"
            params.append(category)
        if version_id is not None:
            sql += " AND version_id=?"
            params.append(version_id)
        sql += " ORDER BY sort_order, category, created_at DESC"
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def add_project_file(data: dict) -> int:
    with get_connection() as conn:
        cur = conn.execute("""
            INSERT INTO project_files
            (project_id, module, category, file_name, file_path, file_type,
             version, version_note, version_id, is_latest, parent_id, sort_order)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            data['project_id'], data.get('module', 'files'),
            data.get('category', '其他'),
            data['file_name'], data['file_path'],
            data.get('file_type', 'other'),
            data.get('version', ''),
            data.get('version_note', ''),
            data.get('version_id'),
            data.get('is_latest', 1),
            data.get('parent_id'),
            data.get('sort_order', 0),
        ))
        if data.get('parent_id'):
            conn.execute("UPDATE project_files SET is_latest=0 WHERE id=?", (data['parent_id'],))
        return cur.lastrowid


def update_project_file(file_id: int, data: dict):
    with get_connection() as conn:
        fields = ['category', 'file_name', 'version', 'version_note', 'version_id', 'sort_order']
        sets = ", ".join(f"{f}=?" for f in fields if f in data)
        vals = [data[f] for f in fields if f in data]
        if sets:
            conn.execute(f"UPDATE project_files SET {sets} WHERE id=?", vals + [file_id])


def delete_project_file(file_id: int):
    with get_connection() as conn:
        conn.execute("DELETE FROM project_files WHERE id=?", (file_id,))


def delete_project_files_many(file_ids: list):
    with get_connection() as conn:
        conn.execute(
            f"DELETE FROM project_files WHERE id IN ({','.join('?' * len(file_ids))})",
            file_ids
        )


# ─── 勘察记录 CRUD ───────────────────────────────────────────────────────────

def get_survey_record(project_id: int) -> dict:
    with get_connection() as conn:
        r = conn.execute(
            "SELECT * FROM survey_records WHERE project_id=? ORDER BY id DESC LIMIT 1",
            (project_id,)
        ).fetchone()
        return dict(r) if r else {}


def save_survey_record(project_id: int, data: dict):
    existing = get_survey_record(project_id)
    with get_connection() as conn:
        if existing:
            conn.execute("""
                UPDATE survey_records SET survey_date=?, location=?, surveyor=?, note=?
                WHERE project_id=?
            """, (data.get('survey_date', ''), data.get('location', ''),
                  data.get('surveyor', ''), data.get('note', ''), project_id))
        else:
            conn.execute("""
                INSERT INTO survey_records (project_id, survey_date, location, surveyor, note)
                VALUES (?,?,?,?,?)
            """, (project_id, data.get('survey_date', ''), data.get('location', ''),
                  data.get('surveyor', ''), data.get('note', '')))


# ─── 模板 CRUD ───────────────────────────────────────────────────────────────

def get_all_templates() -> list:
    with get_connection() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM templates ORDER BY created_at DESC"
        ).fetchall()]


def get_template(template_id: int) -> dict:
    with get_connection() as conn:
        r = conn.execute("SELECT * FROM templates WHERE id=?", (template_id,)).fetchone()
        return dict(r) if r else None


def create_template(name: str, description: str = '') -> int:
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO templates (name, description) VALUES (?,?)", (name, description)
        )
        tid = cur.lastrowid
        # 插入默认分类和条目
        default_items = [
            ('前期文件', '违约责任告知书', '{项目名称}_{文件标签}'),
            ('前期文件', '项目资料', '{项目名称}_{文件标签}'),
            ('中期文件', '设计说明', '{项目名称}_{文件标签}'),
            ('中期文件', '设计预算', '{项目名称}_{文件标签}'),
            ('中期文件', '设计图纸', '{项目名称}_{文件标签}'),
            ('后期文件', '三费清单', '{项目名称}_{文件标签}'),
            ('后期文件', '采购清单', '{项目名称}_{文件标签}'),
            ('后期文件', '设计交底', '{项目名称}_{文件标签}'),
        ]
        for i, (cat, label, pattern) in enumerate(default_items):
            conn.execute(
                "INSERT INTO template_files (template_id, category, file_label, file_name_pattern, sort_order) VALUES (?,?,?,?,?)",
                (tid, cat, label, pattern, i)
            )
        return tid


def update_template(template_id: int, name: str, description: str = ''):
    with get_connection() as conn:
        conn.execute(
            "UPDATE templates SET name=?, description=? WHERE id=?",
            (name, description, template_id)
        )


def delete_template(template_id: int):
    with get_connection() as conn:
        conn.execute("DELETE FROM templates WHERE id=?", (template_id,))


def get_template_files(template_id: int) -> list:
    with get_connection() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM template_files WHERE template_id=? ORDER BY sort_order, category",
            (template_id,)
        ).fetchall()]


def save_template_file(template_id: int, data: dict) -> int:
    with get_connection() as conn:
        if data.get('id'):
            conn.execute("""
                UPDATE template_files SET category=?, file_label=?, file_name_pattern=?, source_path=?, sort_order=?
                WHERE id=?
            """, (data['category'], data['file_label'], data.get('file_name_pattern', ''),
                  data.get('source_path', ''), data.get('sort_order', 0), data['id']))
            return data['id']
        else:
            cur = conn.execute("""
                INSERT INTO template_files (template_id, category, file_label, file_name_pattern, source_path, sort_order)
                VALUES (?,?,?,?,?,?)
            """, (template_id, data['category'], data['file_label'],
                  data.get('file_name_pattern', ''), data.get('source_path', ''),
                  data.get('sort_order', 0)))
            return cur.lastrowid


def delete_template_file(tf_id: int):
    with get_connection() as conn:
        conn.execute("DELETE FROM template_files WHERE id=?", (tf_id,))


# ─── 上传日志 ────────────────────────────────────────────────────────────────

def add_upload_log(project_id: int, file_list: list, status: str, note: str = ''):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO upload_logs (project_id, file_list, status, note)
            VALUES (?,?,?,?)
        """, (project_id, json.dumps(file_list, ensure_ascii=False), status, note))


def get_upload_logs(project_id: int) -> list:
    with get_connection() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM upload_logs WHERE project_id=? ORDER BY upload_time DESC",
            (project_id,)
        ).fetchall()]


# ─── 预算文件（向后兼容） ────────────────────────────────────────────────────

def get_budget_files(project_id: int) -> list:
    with get_connection() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM budget_files WHERE project_id=? ORDER BY created_at DESC",
            (project_id,)
        ).fetchall()]


def add_budget_file(data: dict) -> int:
    with get_connection() as conn:
        cur = conn.execute("""
            INSERT INTO budget_files (project_id, file_name, file_path, version, version_note, is_latest, template_name)
            VALUES (?,?,?,?,?,?,?)
        """, (
            data['project_id'], data['file_name'], data['file_path'],
            data.get('version', 'v1.0'), data.get('version_note', ''),
            1, data.get('template_name', '')
        ))
        return cur.lastrowid

# ─── 联动规则 CRUD ───────────────────────────────────────────────────────────

def get_linkage_rules(project_id: int) -> list:
    with get_connection() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM linkage_rules WHERE project_id=? ORDER BY created_at ASC",
            (project_id,)
        ).fetchall()]

def save_linkage_rule(project_id: int, data: dict) -> int:
    with get_connection() as conn:
        if data.get('id'):
            conn.execute("""
                UPDATE linkage_rules SET name=?, rule_json=? WHERE id=?
            """, (data['name'], data['rule_json'], data['id']))
            return data['id']
        else:
            cur = conn.execute("""
                INSERT INTO linkage_rules (project_id, name, rule_json)
                VALUES (?,?,?)
            """, (project_id, data['name'], data['rule_json']))
            return cur.lastrowid

def delete_linkage_rule(rule_id: int):
    with get_connection() as conn:
        conn.execute("DELETE FROM linkage_rules WHERE id=?", (rule_id,))


# ─── 全局规则库 CRUD（跨项目共享）────────────────────────────────────────────

def get_rule_library() -> list:
    """获取全局规则库所有条目"""
    with get_connection() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM linkage_rule_library ORDER BY updated_at DESC"
        ).fetchall()]


def save_rule_to_library(name: str, rule_json: str, description: str = '', lib_id: int = None) -> int:
    """保存或更新规则到全局规则库"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as conn:
        if lib_id:
            conn.execute("""
                UPDATE linkage_rule_library SET name=?, description=?, rule_json=?, updated_at=?
                WHERE id=?
            """, (name, description, rule_json, now, lib_id))
            return lib_id
        else:
            cur = conn.execute("""
                INSERT INTO linkage_rule_library (name, description, rule_json, created_at, updated_at)
                VALUES (?,?,?,?,?)
            """, (name, description, rule_json, now, now))
            return cur.lastrowid


def delete_rule_from_library(lib_id: int):
    """从全局规则库删除条目"""
    with get_connection() as conn:
        conn.execute("DELETE FROM linkage_rule_library WHERE id=?", (lib_id,))


# ─── 文件分类 CRUD ───────────────────────────────────────────────────────────

def get_all_categories() -> list:
    with get_connection() as conn:
        rows = conn.execute("SELECT name FROM file_categories ORDER BY id ASC").fetchall()
        return [r['name'] for r in rows]

def add_category(name: str):
    with get_connection() as conn:
        conn.execute("INSERT OR IGNORE INTO file_categories (name) VALUES (?)", (name,))
