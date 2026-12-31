"""显式版本迁移：只建结构，不导入、清洗或重算业务记录。"""
from hashlib import sha256
from pathlib import Path
import re

from .database import get_conn

MIGRATION_DIR = Path(__file__).resolve().parents[1] / "migrations"
LEDGER_SQL = """CREATE TABLE IF NOT EXISTS schema_migrations (
    version VARCHAR(80) PRIMARY KEY,
    checksum CHAR(64) NOT NULL,
    applied_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB CHARACTER SET utf8mb4"""


def files() -> list[Path]:
    return sorted(MIGRATION_DIR.glob("[0-9][0-9][0-9]_*.sql"))


def statements(path: Path) -> list[str]:
    text = re.sub(r"--[^\n]*", "", path.read_text(encoding="utf-8"))
    return [part.strip() for part in text.split(";") if part.strip()]


def _applied(conn) -> dict[str, str]:
    exists = conn.execute(
        "SELECT 1 FROM information_schema.tables "
        "WHERE table_schema=DATABASE() AND table_name='schema_migrations'"
    ).fetchone()
    if not exists:
        return {}
    return {row["version"]: row["checksum"] for row in conn.execute(
        "SELECT version, checksum FROM schema_migrations ORDER BY version"
    ).fetchall()}


def _checksum(path: Path) -> str:
    # Git 的 CRLF/LF 转换不应让两台电脑得出不同校验值。
    return sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()


def _check_history(applied: dict[str, str]) -> None:
    expected = {path.stem: _checksum(path) for path in files()}
    for version, checksum in applied.items():
        if version not in expected:
            raise RuntimeError(f"数据库版本 {version} 高于或不属于当前代码，请先更新代码")
        if checksum != expected[version]:
            raise RuntimeError(f"已执行迁移 {version} 的内容发生变化；请恢复原文件并新增迁移")
    versions = list(expected)
    if list(applied) != versions[:len(applied)]:
        raise RuntimeError("迁移版本不连续，请核查 schema_migrations，勿手动补写版本")


def status() -> list[dict]:
    """只读检查，可用于空库；不创建版本表。"""
    with get_conn() as conn:
        applied = _applied(conn)
        _check_history(applied)
        return [{"version": path.stem, "applied": path.stem in applied} for path in files()]


def require_current() -> None:
    if any(not item["applied"] for item in status()):
        raise RuntimeError("数据库待升级：请先在 backend 执行 python -B scripts/migrate_db.py --apply")


def _check_existing_columns(conn, statement: str) -> None:
    """拒绝把同名但结构不兼容的旧表当作迁移完成。"""
    create = re.search(r"CREATE TABLE IF NOT EXISTS (\w+)", statement)
    if create is None:
        return
    table = create.group(1)
    rows = conn.execute(
        "SELECT COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_DEFAULT, EXTRA FROM information_schema.columns "
        "WHERE table_schema=DATABASE() AND table_name=%s", (table,)
    ).fetchall()
    if not rows:
        return
    actual = {row["COLUMN_NAME"]: row for row in rows}
    for line in statement.splitlines()[1:]:
        match = re.match(r"\s*(\w+)\s+(INT|TINYINT|DATETIME|DATE|TEXT|MEDIUMTEXT|VARCHAR\(\d+\)|CHAR\(\d+\))(?=\s|,)(.*)", line, re.I)
        if not match:
            continue
        name, column_type, _ = match.groups()
        row = actual.get(name)
        column_type = column_type.lower()
        nullable = "NO" if "NOT NULL" in line or "PRIMARY KEY" in line else "YES"
        if not row or row["COLUMN_TYPE"].lower() != column_type or row["IS_NULLABLE"] != nullable:
            raise RuntimeError(f"表 {table} 列 {name} 与迁移定义不兼容；已保留现有数据，请核查后再升级")
        if "AUTO_INCREMENT" in line and "auto_increment" not in row["EXTRA"]:
            raise RuntimeError(f"表 {table} 列 {name} 自增属性不兼容，请先核查")
        default = re.search(r"DEFAULT\s+('.*?'|CURRENT_TIMESTAMP|-?\d+)", line, re.I)
        expected_default = default.group(1).strip("'") if default else None
        actual_default = row["COLUMN_DEFAULT"]
        if expected_default == "CURRENT_TIMESTAMP":
            actual_default = str(actual_default).upper().removesuffix("()")
        if actual_default != expected_default:
            raise RuntimeError(f"表 {table} 列 {name} 默认值不兼容，请先核查")
    engine = conn.execute(
        "SELECT ENGINE FROM information_schema.tables WHERE table_schema=DATABASE() AND table_name=%s",
        (table,),
    ).fetchone()["ENGINE"]
    if engine != "InnoDB":
        raise RuntimeError(f"表 {table} 必须使用 InnoDB 才能保证业务事务，请先核查")
    indexes = conn.execute(f"SHOW INDEX FROM `{table}`").fetchall()
    actual_indexes = {}
    for row in indexes:
        actual_indexes.setdefault(row["Key_name"], []).append(row)
    if [row["Column_name"] for row in actual_indexes.get("PRIMARY", [])] != ["id"]:
        raise RuntimeError(f"表 {table} 主键不兼容，请先核查")
    for unique, name, columns in re.findall(
        r"(UNIQUE KEY|INDEX) (\w+) \(([^)]+)\)", statement
    ):
        index = sorted(actual_indexes.get(name, []), key=lambda row: row["Seq_in_index"])
        if ([row["Column_name"] for row in index] != [c.strip() for c in columns.split(",")]
                or (unique == "UNIQUE KEY" and any(row["Non_unique"] for row in index))):
            raise RuntimeError(f"表 {table} 索引 {name} 不兼容，请先核查；不会自动重建旧索引")
    for column, referenced_table, referenced_column in re.findall(
        r"FOREIGN KEY \((\w+)\) REFERENCES (\w+)\((\w+)\)", statement
    ):
        reference = conn.execute(
            "SELECT 1 FROM information_schema.key_column_usage WHERE table_schema=DATABASE() "
            "AND table_name=%s AND column_name=%s AND referenced_table_name=%s "
            "AND referenced_column_name=%s",
            (table, column, referenced_table, referenced_column),
        ).fetchone()
        if not reference:
            raise RuntimeError(f"表 {table} 外键 {column} 不兼容，请先核查")


def apply() -> list[str]:
    with get_conn() as conn:
        version = conn.execute("SELECT VERSION() AS version").fetchone()["version"]
        if not version.startswith("8.") or "MariaDB" in version:
            raise RuntimeError("本项目迁移要求 MySQL 8")
        applied = _applied(conn)
        _check_history(applied)
        pending = [path for path in files() if path.stem not in applied]
        for path in pending:
            for statement in statements(path):
                _check_existing_columns(conn, statement)
        conn.execute(LEDGER_SQL)
        completed = []
        for path in pending:
            for statement in statements(path):
                conn.execute(statement)
            conn.execute("INSERT INTO schema_migrations (version,checksum) VALUES (%s,%s)",
                         (path.stem, _checksum(path)))
            # DDL 隐式提交，逐版本记录；失败后保留已执行版本，重跑未完成版本。
            conn._raw.commit()
            completed.append(path.stem)
        return completed
