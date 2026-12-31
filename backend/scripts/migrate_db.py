"""从 backend 执行：python -B scripts/migrate_db.py --status / --apply。"""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import settings
from app.database import close_pool
from app.migrations import apply, status


def main() -> None:
    parser = argparse.ArgumentParser(description="版本化 MySQL 结构迁移（不迁移业务数据）")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--status", action="store_true", help="只读查看版本")
    group.add_argument("--apply", action="store_true", help="显式应用缺失版本")
    args = parser.parse_args()
    print(f"Target: {settings.mysql_host}:{settings.mysql_port}/{settings.mysql_db}")
    try:
        if args.apply:
            print("Applied:", apply())
        for item in status():
            print(item["version"], "applied" if item["applied"] else "pending")
    finally:
        close_pool()


if __name__ == "__main__":
    main()
