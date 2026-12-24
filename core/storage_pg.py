"""Postgres storage (roadmap C.8 slice b): same public interface as SqliteStore.

Selected by ``LINGMATE_DATABASE_URL`` (e.g. a Neon free-tier URL); SQLite stays the
default for local use, the nightly eval and tests. Tables and columns mirror the SQLite
schema (JSON payloads as TEXT, timestamps as the same ISO strings), so data can be
copied both ways row by row (``python -m core.migrate_pg``).

One connection guarded by a lock: enough for one small web instance and FastAPI's
threadpool; it reconnects once when the server dropped it (Neon suspends idle computes).
"""
from __future__ import annotations

import json
import threading
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Dict, List, Optional

SCHEMA_VERSION = 4  # same numbering as SQLite: 2 error_log, 3 accounts, 4 llm_usage

SCHEMA = """
CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS user_settings (
    user_id TEXT PRIMARY KEY, settings TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS messages (
    id BIGSERIAL PRIMARY KEY, user_id TEXT NOT NULL, sender TEXT NOT NULL,
    message TEXT NOT NULL, mode TEXT NOT NULL, timestamp TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_messages_user ON messages(user_id, id);
CREATE TABLE IF NOT EXISTS mistakes (
    id BIGSERIAL PRIMARY KEY, user_id TEXT NOT NULL, payload TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_mistakes_user ON mistakes(user_id, id);
CREATE TABLE IF NOT EXISTS vocabulary (
    id BIGSERIAL PRIMARY KEY, user_id TEXT NOT NULL, payload TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_vocabulary_user ON vocabulary(user_id, id);
CREATE TABLE IF NOT EXISTS completed_scenarios (
    id BIGSERIAL, user_id TEXT NOT NULL, scenario_id TEXT NOT NULL, completed_at TEXT NOT NULL,
    PRIMARY KEY (user_id, scenario_id));
CREATE TABLE IF NOT EXISTS error_log (
    id BIGSERIAL PRIMARY KEY, user_id TEXT NOT NULL, error_category TEXT NOT NULL,
    created_at TEXT NOT NULL, payload TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_error_log_user ON error_log(user_id, error_category, id);
CREATE TABLE IF NOT EXISTS accounts (
    email TEXT PRIMARY KEY, user_id TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS active_lessons (
    user_id TEXT PRIMARY KEY, lesson TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS llm_usage (
    id BIGSERIAL PRIMARY KEY, user_id TEXT NOT NULL, created_at TEXT NOT NULL, kind TEXT NOT NULL,
    provider TEXT NOT NULL, model TEXT NOT NULL, tokens_in INTEGER NOT NULL, tokens_out INTEGER NOT NULL,
    estimated INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS idx_llm_usage_user ON llm_usage(user_id, id);
"""

DATA_TABLES = ["user_settings", "messages", "mistakes", "vocabulary",
               "completed_scenarios", "active_lessons", "error_log"]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _dump(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False)


class PostgresStore:
    def __init__(self, url: str) -> None:
        import psycopg  # optional at import time: only needed when LINGMATE_DATABASE_URL is set
        self._psycopg = psycopg
        self.url = url
        self._lock = threading.Lock()
        self._db = None
        with self._conn() as cur:
            cur.execute("SELECT pg_advisory_xact_lock(4242)")  # two instances starting at once
            cur.execute(SCHEMA)
            cur.execute("SELECT COUNT(*) FROM schema_version")
            if cur.fetchone()[0] == 0:
                cur.execute("INSERT INTO schema_version (version) VALUES (%s)", (SCHEMA_VERSION,))
            else:
                cur.execute("UPDATE schema_version SET version = %s WHERE version < %s",
                            (SCHEMA_VERSION, SCHEMA_VERSION))

    def _connect(self):
        if self._db is None or self._db.closed:
            self._db = self._psycopg.connect(self.url, autocommit=True)  # each call = one transaction()
        return self._db

    @contextmanager
    def _conn(self):
        """A cursor inside one transaction; retried once on a dropped connection before any work."""
        with self._lock:
            try:
                db = self._connect()
                db.execute("SELECT 1")
            except self._psycopg.OperationalError:
                self._db = None
                db = self._connect()
            with db.transaction(), db.cursor() as cur:
                yield cur

    def close(self) -> None:
        if self._db is not None:
            self._db.close()

    def is_empty(self) -> bool:
        with self._conn() as cur:
            for t in DATA_TABLES:
                cur.execute(f"SELECT 1 FROM {t} LIMIT 1")
                if cur.fetchone():
                    return False
        return True

    # --- settings -----------------------------------------------------------
    def save_settings(self, user_id: str, settings: Dict[str, Any]) -> None:
        with self._conn() as cur:
            cur.execute("INSERT INTO user_settings (user_id, settings, updated_at) VALUES (%s, %s, %s) "
                        "ON CONFLICT (user_id) DO UPDATE SET settings = EXCLUDED.settings, "
                        "updated_at = EXCLUDED.updated_at", (user_id, _dump(settings), _now()))

    def get_settings(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._conn() as cur:
            cur.execute("SELECT settings FROM user_settings WHERE user_id = %s", (user_id,))
            row = cur.fetchone()
        return json.loads(row[0]) if row else None

    # --- history ------------------------------------------------------------
    def add_message(self, user_id: str, sender: str, message: str, mode: str,
                    timestamp: Optional[str] = None) -> None:
        with self._conn() as cur:
            cur.execute("INSERT INTO messages (user_id, sender, message, mode, timestamp) "
                        "VALUES (%s, %s, %s, %s, %s)", (user_id, sender, message, mode, timestamp or _now()))

    def get_history(self, user_id: str, limit: int = 12) -> List[Dict[str, Any]]:
        with self._conn() as cur:
            cur.execute("SELECT sender, message, mode, timestamp FROM messages WHERE user_id = %s "
                        "ORDER BY id DESC LIMIT %s", (user_id, limit))
            rows = cur.fetchall()
        return [{"sender": s, "message": m, "mode": md, "timestamp": ts} for s, m, md, ts in reversed(rows)]

    # --- progress -----------------------------------------------------------
    def save_progress_note(self, user_id: str, note: Dict[str, Any]) -> None:
        now = _now()
        with self._conn() as cur:
            cur.executemany("INSERT INTO mistakes (user_id, payload, created_at) VALUES (%s, %s, %s)",
                            [(user_id, _dump(m), now) for m in note.get("mistakes", [])])
            cur.executemany("INSERT INTO vocabulary (user_id, payload, created_at) VALUES (%s, %s, %s)",
                            [(user_id, _dump(v), now) for v in note.get("vocabulary", [])])
            cur.executemany("INSERT INTO completed_scenarios (user_id, scenario_id, completed_at) "
                            "VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
                            [(user_id, s, now) for s in note.get("completed_scenarios", [])])

    def get_progress(self, user_id: str) -> Dict[str, Any]:
        with self._conn() as cur:
            cur.execute("SELECT payload FROM mistakes WHERE user_id = %s ORDER BY id", (user_id,))
            mistakes = [json.loads(r[0]) for r in cur.fetchall()]
            cur.execute("SELECT payload FROM vocabulary WHERE user_id = %s ORDER BY id", (user_id,))
            vocabulary = [json.loads(r[0]) for r in cur.fetchall()]
            cur.execute("SELECT scenario_id FROM completed_scenarios WHERE user_id = %s ORDER BY id", (user_id,))
            scenarios = [r[0] for r in cur.fetchall()]
        return {"mistakes": mistakes, "vocabulary": vocabulary, "completed_scenarios": scenarios}

    # --- active lesson ------------------------------------------------------
    def save_active_lesson(self, user_id: str, lesson: Dict[str, Any]) -> None:
        with self._conn() as cur:
            cur.execute("INSERT INTO active_lessons (user_id, lesson, updated_at) VALUES (%s, %s, %s) "
                        "ON CONFLICT (user_id) DO UPDATE SET lesson = EXCLUDED.lesson, "
                        "updated_at = EXCLUDED.updated_at", (user_id, _dump(lesson), _now()))

    def get_active_lesson(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._conn() as cur:
            cur.execute("SELECT lesson FROM active_lessons WHERE user_id = %s", (user_id,))
            row = cur.fetchone()
        return json.loads(row[0]) if row else None

    # --- error log (roadmap 1.6) -------------------------------------------
    def add_error(self, user_id: str, entry: Dict[str, Any], created_at: Optional[str] = None) -> None:
        with self._conn() as cur:
            cur.execute("INSERT INTO error_log (user_id, error_category, created_at, payload) "
                        "VALUES (%s, %s, %s, %s)",
                        (user_id, entry["error_category"], created_at or _now(), _dump(entry)))

    def get_errors(self, user_id: str) -> List[Dict[str, Any]]:
        with self._conn() as cur:
            cur.execute("SELECT payload, created_at FROM error_log WHERE user_id = %s ORDER BY id", (user_id,))
            rows = cur.fetchall()
        return [{**json.loads(p), "created_at": ts} for p, ts in rows]

    # --- model usage (roadmap L.1) -----------------------------------------
    def add_usage(self, user_id: str, rec: Dict[str, Any], created_at: Optional[str] = None) -> None:
        from core.storage import USAGE_COLUMNS, _usage_row
        r = _usage_row(rec)
        with self._conn() as cur:
            cur.execute(f"INSERT INTO llm_usage (user_id, created_at, {', '.join(USAGE_COLUMNS)}) "
                        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                        (user_id, created_at or _now(),
                         *[int(r[c]) if c == "estimated" else r[c] for c in USAGE_COLUMNS]))

    def _usage_rows(self, where: str = "", args: tuple = ()) -> List[Dict[str, Any]]:
        from core.storage import USAGE_COLUMNS
        cols = ["user_id", "created_at"] + USAGE_COLUMNS
        with self._conn() as cur:
            cur.execute(f"SELECT {', '.join(cols)} FROM llm_usage {where} ORDER BY id", args)
            rows = cur.fetchall()
        return [{**dict(zip(cols, row)), "estimated": bool(row[-1])} for row in rows]

    def get_usage(self, user_id: str) -> List[Dict[str, Any]]:
        return [{k: v for k, v in r.items() if k != "user_id"}
                for r in self._usage_rows("WHERE user_id = %s", (user_id,))]

    def all_usage(self) -> List[Dict[str, Any]]:
        return self._usage_rows()

    # --- accounts (roadmap C.8 a) ------------------------------------------
    def get_account(self, email: str) -> Optional[Dict[str, Any]]:
        with self._conn() as cur:
            cur.execute("SELECT email, user_id, password_hash, created_at FROM accounts WHERE email = %s", (email,))
            row = cur.fetchone()
        return dict(zip(["email", "user_id", "password_hash", "created_at"], row)) if row else None

    def create_account(self, email: str, user_id: str, password_hash: str) -> bool:
        try:
            with self._conn() as cur:
                cur.execute("INSERT INTO accounts (email, user_id, password_hash, created_at) "
                            "VALUES (%s, %s, %s, %s)", (email, user_id, password_hash, _now()))
        except self._psycopg.errors.UniqueViolation:
            return False
        return True

    def account_owns(self, user_id: str) -> bool:
        with self._conn() as cur:
            cur.execute("SELECT 1 FROM accounts WHERE user_id = %s", (user_id,))
            return cur.fetchone() is not None

    def count_accounts(self) -> int:
        with self._conn() as cur:
            cur.execute("SELECT COUNT(*) FROM accounts")
            return cur.fetchone()[0]

    # --- my data (roadmap 5.5 / C.8 f) -------------------------------------
    def account_for_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._conn() as cur:
            cur.execute("SELECT email, user_id, password_hash, created_at FROM accounts WHERE user_id = %s", (user_id,))
            row = cur.fetchone()
        return dict(zip(["email", "user_id", "password_hash", "created_at"], row)) if row else None

    def delete_user(self, user_id: str) -> Dict[str, int]:
        from core.storage import USER_TABLES
        counts = {}
        with self._conn() as cur:
            for name, table in USER_TABLES:
                cur.execute(f"DELETE FROM {table} WHERE user_id = %s", (user_id,))
                counts[name] = cur.rowcount
        return counts


# --- SQLite → Postgres copy (row by row, timestamps kept) -------------------
COPY_COLUMNS = {
    "user_settings": ["user_id", "settings", "updated_at"],
    "messages": ["user_id", "sender", "message", "mode", "timestamp"],
    "mistakes": ["user_id", "payload", "created_at"],
    "vocabulary": ["user_id", "payload", "created_at"],
    "completed_scenarios": ["user_id", "scenario_id", "completed_at"],
    "error_log": ["user_id", "error_category", "created_at", "payload"],
    "active_lessons": ["user_id", "lesson", "updated_at"],
    "accounts": ["email", "user_id", "password_hash", "created_at"],
    "llm_usage": ["user_id", "created_at", "kind", "provider", "model", "tokens_in", "tokens_out", "estimated"],
}


def copy_sqlite_to_postgres(sqlite_path, pg: PostgresStore) -> Dict[str, int]:
    """Copy every row in insertion order. The SQLite file is only read."""
    import sqlite3
    src = sqlite3.connect(f"file:{sqlite_path}?mode=ro", uri=True)
    counts = {}
    try:
        present = {r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        with pg._conn() as cur:
            for table, cols in COPY_COLUMNS.items():
                if table not in present:  # an older backup (e.g. before llm_usage, schema 4)
                    counts[table] = 0
                    continue
                rows = src.execute(f"SELECT {', '.join(cols)} FROM {table} ORDER BY rowid").fetchall()
                placeholders = ", ".join(["%s"] * len(cols))
                cur.executemany(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({placeholders}) "
                                "ON CONFLICT DO NOTHING", rows)
                counts[table] = len(rows)
    finally:
        src.close()
    return counts


# --- Postgres → SQLite export (roadmap C.8 c: nightly backup) ----------------
# Order keeps insertion order for tables with an id and a stable order for keyed ones.
EXPORT_ORDER = {
    "user_settings": "user_id", "messages": "id", "mistakes": "id", "vocabulary": "id",
    "completed_scenarios": "id", "error_log": "id", "active_lessons": "user_id", "accounts": "created_at, email",
    "llm_usage": "id",
}


def copy_postgres_to_sqlite(pg, sqlite_path) -> Dict[str, int]:
    """Copy every row of the hosted database into a new local SQLite file.

    The result opens with the local app (``LINGMATE_DB_PATH``) and copies back with
    ``python -m core.migrate_pg``. Postgres is only read. The file is written next to the
    target under a temporary name and renamed at the end, so a failed run leaves no half backup.
    """
    import os
    import sqlite3
    from pathlib import Path

    from core.storage import SqliteStore

    target = Path(sqlite_path)
    tmp = target.with_name(target.name + ".part")
    tmp.unlink(missing_ok=True)
    SqliteStore(tmp)  # empty file with the current schema
    dst = sqlite3.connect(tmp)
    counts = {}
    try:
        with pg._conn() as cur:
            for table, cols in COPY_COLUMNS.items():
                cur.execute(f"SELECT {', '.join(cols)} FROM {table} ORDER BY {EXPORT_ORDER[table]}")
                rows = cur.fetchall()
                dst.executemany(f"INSERT INTO {table} ({', '.join(cols)}) "
                                f"VALUES ({', '.join(['?'] * len(cols))})", rows)
                counts[table] = len(rows)
        dst.commit()
    except BaseException:
        dst.close()
        tmp.unlink(missing_ok=True)
        raise
    dst.close()
    os.replace(tmp, target)
    return counts
