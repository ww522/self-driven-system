"""MySQL 数据访问层：连接池管理 + 建表（DBUtils + PyMySQL）。

对外保持 SQLite 时代的接口形状：
    with get_conn() as conn:        # 上下文管理事务（成功提交/异常回滚，归还连接池）
        cur = conn.execute(sql, params)   # 便捷 execute，返回 cursor（含 lastrowid）
"""
from datetime import date, datetime
from decimal import Decimal

import pymysql
from dbutils.pooled_db import PooledDB

from .config import settings

_pool: PooledDB | None = None


class _Row(dict):
    """兼容 sqlite3.Row：同时支持位置索引（row[0]）与名字索引（row['id']）。"""

    def __getitem__(self, key):
        if isinstance(key, int):
            return list(self.values())[key]
        return super().__getitem__(key)


def _normalize(v):
    """MySQL 值归一化为与 SQLite 时代一致的 Python 类型。"""
    if isinstance(v, datetime):
        return v.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, Decimal):
        return int(v) if v == v.to_integral_value() else float(v)
    return v


class _Cur:
    """cursor 包装：fetch 结果转 _Row 并归一化类型。"""

    def __init__(self, cur):
        self._cur = cur

    @property
    def lastrowid(self) -> int:
        return self._cur.lastrowid

    @property
    def rowcount(self) -> int:
        return self._cur.rowcount

    def fetchone(self) -> _Row | None:
        row = self._cur.fetchone()
        return _Row({k: _normalize(v) for k, v in row.items()}) if row else None

    def fetchall(self) -> list[_Row]:
        return [_Row({k: _normalize(v) for k, v in r.items()}) for r in self._cur.fetchall()]


def init_pool() -> None:
    """初始化全局连接池（FastAPI lifespan 启动时调用）。"""
    global _pool
    _pool = PooledDB(
        creator=pymysql,
        mincached=1,
        maxconnections=5,
        blocking=True,
        host=settings.mysql_host,
        port=settings.mysql_port,
        user=settings.mysql_user,
        password=settings.mysql_password,
        database=settings.mysql_db,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False,
    )


def close_pool() -> None:
    """关闭连接池（FastAPI lifespan 退出时调用）。"""
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None


class _Conn:
    """SQLite 兼容包装：补齐 conn.execute() 便捷方法与 with 事务语义。

    - execute(sql, params) 内部建临时 cursor 执行，返回 cursor（.fetchone/.fetchall/.lastrowid 与 sqlite3 一致）；
    - 进入 with 时固定会话时区为东八区；
    - 退出 with 时成功 commit、异常 rollback，并归还连接池。
    """

    def __init__(self, raw: pymysql.Connection):
        self._raw = raw

    def execute(self, sql: str, params: tuple | list | None = None):
        cur = self._raw.cursor()
        cur.execute(sql, params or ())
        return _Cur(cur)

    def __enter__(self) -> "_Conn":
        cur = self._raw.cursor()
        cur.execute("SET time_zone = '+08:00'")
        cur.close()
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        if exc_type is None:
            self._raw.commit()
        else:
            self._raw.rollback()
        self._raw.close()  # DBUtils：close() 即归还连接池
        return False


def get_conn() -> _Conn:
    """取一个连接（惰性初始化连接池），返回 SQLite 兼容包装。"""
    global _pool
    if _pool is None:
        init_pool()
    return _Conn(_pool.connection())


# 保留 SCHEMA 供一次性旧迁移工具使用；新变更只能新增版本文件。
from pathlib import Path

SCHEMA = (Path(__file__).resolve().parents[1] / "migrations" / "001_legacy.sql").read_text(encoding="utf-8")


def init_db() -> None:
    """检查显式迁移已完成，保留已有阶段激活规则。"""
    from .migrations import require_current

    require_current()
    with get_conn() as conn:
        # MySQL 不允许 UPDATE 直接引用目标表做子查询，用派生表包装 MAX(id)
        conn.execute(
            "UPDATE life_stages SET active = CASE WHEN id = "
            "(SELECT mid FROM (SELECT MAX(id) AS mid FROM life_stages) t) THEN 1 ELSE 0 END"
        )


def today_str() -> str:
    return date.today().isoformat()


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
