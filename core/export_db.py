"""Back up the hosted database into a local SQLite file (roadmap C.8 c).

    python -m core.export_db --out backups
    python -m core.export_db --from "postgresql://..." --out D:/LingMate/backups --keep 14

Writes ``lingmate-YYYY-MM-DD.sqlite3`` (one per day; a second run the same day replaces it)
and keeps the newest ``--keep`` backups. The file opens with the local app:
``LINGMATE_DB_PATH=backups/lingmate-2026-12-19.sqlite3 uvicorn main:app``.
The database address comes from --from, LINGMATE_BACKUP_DATABASE_URL or LINGMATE_DATABASE_URL
(in this order; .env is read), so the local app can keep using SQLite while backups read Neon.
"""
import argparse
import os
import sys
from datetime import date
from pathlib import Path

PREFIX = "lingmate-"


def prune(out_dir: Path, keep: int) -> list:
    """Delete the oldest backups beyond ``keep`` (only files this tool wrote)."""
    files = sorted(out_dir.glob(f"{PREFIX}????-??-??.sqlite3"))
    old = files[:-keep] if keep > 0 else []
    for path in old:
        path.unlink()
    return old


def main(argv=None) -> int:
    from dotenv import load_dotenv
    load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--from", dest="src",
                        default=os.getenv("LINGMATE_BACKUP_DATABASE_URL") or os.getenv("LINGMATE_DATABASE_URL"))
    parser.add_argument("--out", type=Path, default=Path("backups"))
    parser.add_argument("--keep", type=int, default=14)
    parser.add_argument("--date", default=date.today().isoformat())
    args = parser.parse_args(argv)
    if not args.src:
        print("Нужен адрес базы: --from, LINGMATE_BACKUP_DATABASE_URL или LINGMATE_DATABASE_URL.")
        return 2
    from core.storage_pg import PostgresStore, copy_postgres_to_sqlite
    args.out.mkdir(parents=True, exist_ok=True)
    target = args.out / f"{PREFIX}{args.date}.sqlite3"
    counts = copy_postgres_to_sqlite(PostgresStore(args.src), target)
    removed = prune(args.out, args.keep)
    print(f"Копия: {target} — " + ", ".join(f"{k}={v}" for k, v in counts.items()))
    if removed:
        print("Удалены старые копии: " + ", ".join(p.name for p in removed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
