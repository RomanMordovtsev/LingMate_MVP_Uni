"""Copy the local SQLite database into Postgres (roadmap C.8 b).

    python -m core.migrate_pg --to "postgresql://user:pass@host/db?sslmode=require"
    python -m core.migrate_pg --from data/lingmate.sqlite3 --to "$LINGMATE_DATABASE_URL"

The SQLite file only gets missing tables added (additive schema update). Rows keep their timestamps and order. Refuses to copy into
a Postgres database that already has data unless --force (existing keys are then skipped).
"""
import argparse
import os
import sys
from pathlib import Path

from core.storage import DB_PATH, SqliteStore
from core.storage_pg import PostgresStore, copy_sqlite_to_postgres


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--from", dest="src", type=Path, default=DB_PATH)
    parser.add_argument("--to", dest="dst", default=os.getenv("LINGMATE_DATABASE_URL"))
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)
    if not args.dst:
        print("Нужен адрес базы: --to или LINGMATE_DATABASE_URL.")
        return 2
    if not args.src.exists():
        print(f"{args.src} не найден.")
        return 2
    SqliteStore(args.src)  # brings an old local file up to the current schema (additive)
    pg = PostgresStore(args.dst)
    if not pg.is_empty() and not args.force:
        print("В Postgres уже есть данные; ничего не скопировано (--force — скопировать, пропуская совпадения).")
        return 1
    counts = copy_sqlite_to_postgres(args.src, pg)
    print("Скопировано: " + ", ".join(f"{k}={v}" for k, v in counts.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
