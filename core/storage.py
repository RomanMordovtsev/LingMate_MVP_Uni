import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

SETTINGS_PATH = DATA_DIR / "user_settings.json"
HISTORY_PATH = DATA_DIR / "chat_history.json"
PROGRESS_PATH = DATA_DIR / "progress.json"
LESSONS_PATH = DATA_DIR / "active_lessons.json"
ERRORS_PATH = DATA_DIR / "error_log.json"
USAGE_PATH = DATA_DIR / "llm_usage.json"     # roadmap L.1: token counts per model call, no texts
ACCOUNTS_PATH = DATA_DIR / "accounts.json"   # roadmap C.8: login (only when LINGMATE_AUTH is on)

class JsonStore:
    def __init__(self) -> None:
        for path in [SETTINGS_PATH, HISTORY_PATH, PROGRESS_PATH, LESSONS_PATH, ERRORS_PATH, USAGE_PATH]:
            if not path.exists():
                path.write_text("{}", encoding="utf-8")

    def _load(self, path: Path) -> Dict[str, Any]:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def _save(self, path: Path, payload: Dict[str, Any]) -> None:
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def save_settings(self, user_id: str, settings: Dict[str, Any]) -> None:
        data = self._load(SETTINGS_PATH)
        data[user_id] = settings
        self._save(SETTINGS_PATH, data)

    def get_settings(self, user_id: str) -> Optional[Dict[str, Any]]:
        return self._load(SETTINGS_PATH).get(user_id)

    def add_message(self, user_id: str, sender: str, message: str, mode: str) -> None:
        data = self._load(HISTORY_PATH)
        data.setdefault(user_id, []).append({
            "sender": sender,
            "message": message,
            "mode": mode,
            "timestamp": datetime.now().isoformat(timespec="seconds")
        })
        self._save(HISTORY_PATH, data)

    def get_history(self, user_id: str, limit: int = 12) -> List[Dict[str, Any]]:
        return self._load(HISTORY_PATH).get(user_id, [])[-limit:]

    def save_progress_note(self, user_id: str, note: Dict[str, Any]) -> None:
        data = self._load(PROGRESS_PATH)
        data.setdefault(user_id, {"mistakes": [], "vocabulary": [], "completed_scenarios": []})
        data[user_id]["mistakes"].extend(note.get("mistakes", []))
        data[user_id]["vocabulary"].extend(note.get("vocabulary", []))
        for scenario in note.get("completed_scenarios", []):
            if scenario not in data[user_id]["completed_scenarios"]:
                data[user_id]["completed_scenarios"].append(scenario)
        self._save(PROGRESS_PATH, data)

    def get_progress(self, user_id: str) -> Dict[str, Any]:
        return self._load(PROGRESS_PATH).get(user_id, {"mistakes": [], "vocabulary": [], "completed_scenarios": []})

    def save_active_lesson(self, user_id: str, lesson: Dict[str, Any]) -> None:
        data = self._load(LESSONS_PATH)
        data[user_id] = lesson
        self._save(LESSONS_PATH, data)

    def get_active_lesson(self, user_id: str) -> Optional[Dict[str, Any]]:
        return self._load(LESSONS_PATH).get(user_id)

    # --- error log (roadmap 1.6) -------------------------------------------
    def add_error(self, user_id: str, entry: Dict[str, Any], created_at: Optional[str] = None) -> None:
        data = self._load(ERRORS_PATH)
        data.setdefault(user_id, []).append({**entry, "created_at": created_at or datetime.now().isoformat(timespec="seconds")})
        self._save(ERRORS_PATH, data)

    def get_errors(self, user_id: str) -> List[Dict[str, Any]]:
        return self._load(ERRORS_PATH).get(user_id, [])

    # --- model usage (roadmap L.1) -----------------------------------------
    def add_usage(self, user_id: str, rec: Dict[str, Any], created_at: Optional[str] = None) -> None:
        data = self._load(USAGE_PATH)
        data.setdefault(user_id, []).append({**_usage_row(rec), "created_at": created_at or _now()})
        self._save(USAGE_PATH, data)

    def get_usage(self, user_id: str) -> List[Dict[str, Any]]:
        return self._load(USAGE_PATH).get(user_id, [])

    def all_usage(self) -> List[Dict[str, Any]]:
        return [{**r, "user_id": uid} for uid, rows in self._load(USAGE_PATH).items() for r in rows]

    # --- accounts (roadmap C.8) --------------------------------------------
    def get_account(self, email: str) -> Optional[Dict[str, Any]]:
        if not ACCOUNTS_PATH.exists():
            return None
        acc = self._load(ACCOUNTS_PATH).get(email)
        return {**acc, "email": email} if acc else None

    def create_account(self, email: str, user_id: str, password_hash: str) -> bool:
        data = self._load(ACCOUNTS_PATH) if ACCOUNTS_PATH.exists() else {}
        if email in data or any(a["user_id"] == user_id for a in data.values()):
            return False
        data[email] = {"user_id": user_id, "password_hash": password_hash, "created_at": _now()}
        self._save(ACCOUNTS_PATH, data)
        return True

    def account_owns(self, user_id: str) -> bool:
        if not ACCOUNTS_PATH.exists():
            return False
        return any(a["user_id"] == user_id for a in self._load(ACCOUNTS_PATH).values())

    def count_accounts(self) -> int:
        return len(self._load(ACCOUNTS_PATH)) if ACCOUNTS_PATH.exists() else 0

    # --- my data (roadmap 5.5 / C.8 f) -------------------------------------
    def account_for_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        if not ACCOUNTS_PATH.exists():
            return None
        for email, acc in self._load(ACCOUNTS_PATH).items():
            if acc["user_id"] == user_id:
                return {**acc, "email": email}
        return None

    def delete_user(self, user_id: str) -> Dict[str, int]:
        """Remove everything stored under user_id, the account included. Returns counts per part."""
        counts: Dict[str, int] = {}
        for name, path in [("settings", SETTINGS_PATH), ("messages", HISTORY_PATH), ("progress", PROGRESS_PATH),
                           ("active_lesson", LESSONS_PATH), ("error_log", ERRORS_PATH),
                           ("llm_usage", USAGE_PATH)]:
            data = self._load(path)
            item = data.pop(user_id, None)
            counts[name] = len(item) if isinstance(item, list) else int(item is not None)
            self._save(path, data)
        accounts = self._load(ACCOUNTS_PATH) if ACCOUNTS_PATH.exists() else {}
        kept = {e: a for e, a in accounts.items() if a["user_id"] != user_id}
        counts["account"] = len(accounts) - len(kept)
        if ACCOUNTS_PATH.exists():
            self._save(ACCOUNTS_PATH, kept)
        return counts


# ---------------------------------------------------------------------------
# SQLite storage (roadmap 1.1). Same public interface as JsonStore.
# ---------------------------------------------------------------------------
import os
import sqlite3
from contextlib import contextmanager

DB_PATH = DATA_DIR / "lingmate.sqlite3"

_EMPTY_PROGRESS = {"mistakes": [], "vocabulary": [], "completed_scenarios": []}

SCHEMA = """
CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS user_settings (
    user_id TEXT PRIMARY KEY,
    settings TEXT NOT NULL,              -- JSON object (profile grows in roadmap 1.2)
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    sender TEXT NOT NULL,
    message TEXT NOT NULL,
    mode TEXT NOT NULL,
    timestamp TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_messages_user ON messages(user_id, id);
CREATE TABLE IF NOT EXISTS mistakes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    payload TEXT NOT NULL,               -- JSON: string today, structured object from roadmap 1.3
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_mistakes_user ON mistakes(user_id, id);
CREATE TABLE IF NOT EXISTS vocabulary (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    payload TEXT NOT NULL,               -- JSON: string or object
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_vocabulary_user ON vocabulary(user_id, id);
CREATE TABLE IF NOT EXISTS completed_scenarios (
    user_id TEXT NOT NULL,
    scenario_id TEXT NOT NULL,
    completed_at TEXT NOT NULL,
    PRIMARY KEY (user_id, scenario_id)
);
CREATE TABLE IF NOT EXISTS error_log (   -- roadmap 1.6: one row per structured correction
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    error_category TEXT NOT NULL,
    created_at TEXT NOT NULL,
    payload TEXT NOT NULL                -- JSON: the entry from core.error_log.make_entry
);
CREATE INDEX IF NOT EXISTS idx_error_log_user ON error_log(user_id, error_category, id);
CREATE TABLE IF NOT EXISTS accounts (    -- roadmap C.8: login; data stays keyed by user_id
    email TEXT PRIMARY KEY,
    user_id TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS active_lessons (
    user_id TEXT PRIMARY KEY,
    lesson TEXT NOT NULL,                -- JSON object
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS llm_usage (   -- roadmap L.1: one row per model call; counts only, no texts
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    kind TEXT NOT NULL,                  -- free_talk | lesson | judge
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    tokens_in INTEGER NOT NULL,
    tokens_out INTEGER NOT NULL,
    estimated INTEGER NOT NULL           -- 1 = the API gave no counts, ~4 characters per token
);
CREATE INDEX IF NOT EXISTS idx_llm_usage_user ON llm_usage(user_id, id);
"""
SCHEMA_VERSION = 4  # 2: error_log; 3: accounts; 4: llm_usage (all additive, created on start)
# Every table keyed by user_id (export / delete my data, roadmap 5.5). A new table must be added here.
USER_TABLES = [("settings", "user_settings"), ("messages", "messages"), ("mistakes", "mistakes"),
               ("vocabulary", "vocabulary"), ("completed_scenarios", "completed_scenarios"),
               ("active_lesson", "active_lessons"), ("error_log", "error_log"), ("llm_usage", "llm_usage"),
               ("account", "accounts")]
USAGE_COLUMNS = ["kind", "provider", "model", "tokens_in", "tokens_out", "estimated"]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _usage_row(rec: Dict[str, Any]) -> Dict[str, Any]:
    """Only the counted fields of a usage record (core.llm_service), nothing else is kept."""
    return {"kind": str(rec.get("kind") or "other"), "provider": str(rec.get("provider") or ""),
            "model": str(rec.get("model") or ""), "tokens_in": int(rec.get("tokens_in") or 0),
            "tokens_out": int(rec.get("tokens_out") or 0), "estimated": bool(rec.get("estimated"))}


class SqliteStore:
    """SQLite-backed store with the same methods and return shapes as JsonStore.

    One short-lived connection per call keeps it safe for FastAPI's threadpool.
    """

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = Path(db_path) if db_path else DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as conn:
            conn.executescript(SCHEMA)
            if conn.execute("SELECT COUNT(*) FROM schema_version").fetchone()[0] == 0:
                conn.execute("INSERT INTO schema_version (version) VALUES (?)", (SCHEMA_VERSION,))
            else:
                conn.execute("UPDATE schema_version SET version = ? WHERE version < ?",
                             (SCHEMA_VERSION, SCHEMA_VERSION))
        self._backfill_error_log()

    def _backfill_error_log(self) -> None:
        """Once: copy structured mistake lines (written since 1.3) into the error log. Mistakes stay."""
        from core.error_log import entry_from_mistake_line
        with self._conn() as conn:
            if conn.execute("SELECT 1 FROM error_log LIMIT 1").fetchone():
                return
            rows = conn.execute("SELECT user_id, payload, created_at FROM mistakes ORDER BY id").fetchall()
            batch = []
            for user_id, payload, created_at in rows:
                entry = entry_from_mistake_line(json.loads(payload))
                if entry:
                    batch.append((user_id, entry["error_category"], created_at,
                                  json.dumps(entry, ensure_ascii=False)))
            conn.executemany(
                "INSERT INTO error_log (user_id, error_category, created_at, payload) VALUES (?, ?, ?, ?)", batch)

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.db_path)
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def is_empty(self) -> bool:
        with self._conn() as conn:
            tables = ["user_settings", "messages", "mistakes", "vocabulary",
                      "completed_scenarios", "active_lessons", "error_log"]
            return all(conn.execute(f"SELECT 1 FROM {t} LIMIT 1").fetchone() is None for t in tables)

    # --- settings -----------------------------------------------------------
    def save_settings(self, user_id: str, settings: Dict[str, Any]) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO user_settings (user_id, settings, updated_at) VALUES (?, ?, ?) "
                "ON CONFLICT(user_id) DO UPDATE SET settings = excluded.settings, updated_at = excluded.updated_at",
                (user_id, json.dumps(settings, ensure_ascii=False), _now()),
            )

    def get_settings(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._conn() as conn:
            row = conn.execute("SELECT settings FROM user_settings WHERE user_id = ?", (user_id,)).fetchone()
        return json.loads(row[0]) if row else None

    # --- history ------------------------------------------------------------
    def add_message(self, user_id: str, sender: str, message: str, mode: str,
                    timestamp: Optional[str] = None) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO messages (user_id, sender, message, mode, timestamp) VALUES (?, ?, ?, ?, ?)",
                (user_id, sender, message, mode, timestamp or _now()),
            )

    def get_history(self, user_id: str, limit: int = 12) -> List[Dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT sender, message, mode, timestamp FROM messages WHERE user_id = ? "
                "ORDER BY id DESC LIMIT ?",
                (user_id, limit),
            ).fetchall()
        return [{"sender": s, "message": m, "mode": md, "timestamp": ts} for s, m, md, ts in reversed(rows)]

    # --- progress -----------------------------------------------------------
    def save_progress_note(self, user_id: str, note: Dict[str, Any]) -> None:
        now = _now()
        with self._conn() as conn:
            conn.executemany(
                "INSERT INTO mistakes (user_id, payload, created_at) VALUES (?, ?, ?)",
                [(user_id, json.dumps(m, ensure_ascii=False), now) for m in note.get("mistakes", [])],
            )
            conn.executemany(
                "INSERT INTO vocabulary (user_id, payload, created_at) VALUES (?, ?, ?)",
                [(user_id, json.dumps(v, ensure_ascii=False), now) for v in note.get("vocabulary", [])],
            )
            conn.executemany(
                "INSERT OR IGNORE INTO completed_scenarios (user_id, scenario_id, completed_at) VALUES (?, ?, ?)",
                [(user_id, s, now) for s in note.get("completed_scenarios", [])],
            )

    def get_progress(self, user_id: str) -> Dict[str, Any]:
        with self._conn() as conn:
            mistakes = [json.loads(r[0]) for r in conn.execute(
                "SELECT payload FROM mistakes WHERE user_id = ? ORDER BY id", (user_id,))]
            vocabulary = [json.loads(r[0]) for r in conn.execute(
                "SELECT payload FROM vocabulary WHERE user_id = ? ORDER BY id", (user_id,))]
            scenarios = [r[0] for r in conn.execute(
                "SELECT scenario_id FROM completed_scenarios WHERE user_id = ? ORDER BY rowid", (user_id,))]
        return {"mistakes": mistakes, "vocabulary": vocabulary, "completed_scenarios": scenarios}

    # --- active lesson ------------------------------------------------------
    def save_active_lesson(self, user_id: str, lesson: Dict[str, Any]) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO active_lessons (user_id, lesson, updated_at) VALUES (?, ?, ?) "
                "ON CONFLICT(user_id) DO UPDATE SET lesson = excluded.lesson, updated_at = excluded.updated_at",
                (user_id, json.dumps(lesson, ensure_ascii=False), _now()),
            )

    def get_active_lesson(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._conn() as conn:
            row = conn.execute("SELECT lesson FROM active_lessons WHERE user_id = ?", (user_id,)).fetchone()
        return json.loads(row[0]) if row else None

    # --- error log (roadmap 1.6) -------------------------------------------
    def add_error(self, user_id: str, entry: Dict[str, Any], created_at: Optional[str] = None) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO error_log (user_id, error_category, created_at, payload) VALUES (?, ?, ?, ?)",
                (user_id, entry["error_category"], created_at or _now(), json.dumps(entry, ensure_ascii=False)),
            )

    def get_errors(self, user_id: str) -> List[Dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT payload, created_at FROM error_log WHERE user_id = ? ORDER BY id", (user_id,)).fetchall()
        return [{**json.loads(p), "created_at": ts} for p, ts in rows]

    # --- model usage (roadmap L.1) -----------------------------------------
    def add_usage(self, user_id: str, rec: Dict[str, Any], created_at: Optional[str] = None) -> None:
        r = _usage_row(rec)
        with self._conn() as conn:
            conn.execute(f"INSERT INTO llm_usage (user_id, created_at, {', '.join(USAGE_COLUMNS)}) "
                         "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                         (user_id, created_at or _now(), *[int(r[c]) if c == "estimated" else r[c]
                                                          for c in USAGE_COLUMNS]))

    def _usage_rows(self, where: str = "", args: tuple = ()) -> List[Dict[str, Any]]:
        cols = ["user_id", "created_at"] + USAGE_COLUMNS
        with self._conn() as conn:
            rows = conn.execute(f"SELECT {', '.join(cols)} FROM llm_usage {where} ORDER BY id", args).fetchall()
        return [{**dict(zip(cols, row)), "estimated": bool(row[-1])} for row in rows]

    def get_usage(self, user_id: str) -> List[Dict[str, Any]]:
        return [{k: v for k, v in r.items() if k != "user_id"}
                for r in self._usage_rows("WHERE user_id = ?", (user_id,))]

    def all_usage(self) -> List[Dict[str, Any]]:
        return self._usage_rows()

    # --- accounts (roadmap C.8) --------------------------------------------
    def get_account(self, email: str) -> Optional[Dict[str, Any]]:
        with self._conn() as conn:
            row = conn.execute("SELECT email, user_id, password_hash, created_at FROM accounts WHERE email = ?",
                               (email,)).fetchone()
        return dict(zip(["email", "user_id", "password_hash", "created_at"], row)) if row else None

    def create_account(self, email: str, user_id: str, password_hash: str) -> bool:
        try:
            with self._conn() as conn:
                conn.execute("INSERT INTO accounts (email, user_id, password_hash, created_at) VALUES (?, ?, ?, ?)",
                             (email, user_id, password_hash, _now()))
        except sqlite3.IntegrityError:
            return False
        return True

    def account_owns(self, user_id: str) -> bool:
        with self._conn() as conn:
            return conn.execute("SELECT 1 FROM accounts WHERE user_id = ?", (user_id,)).fetchone() is not None

    def count_accounts(self) -> int:
        with self._conn() as conn:
            return conn.execute("SELECT COUNT(*) FROM accounts").fetchone()[0]

    # --- my data (roadmap 5.5 / C.8 f) -------------------------------------
    def account_for_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._conn() as conn:
            row = conn.execute("SELECT email, user_id, password_hash, created_at FROM accounts WHERE user_id = ?",
                               (user_id,)).fetchone()
        return dict(zip(["email", "user_id", "password_hash", "created_at"], row)) if row else None

    def delete_user(self, user_id: str) -> Dict[str, int]:
        """Remove every row of user_id in one transaction, the account included."""
        counts = {}
        with self._conn() as conn:
            for name, table in USER_TABLES:
                counts[name] = conn.execute(f"DELETE FROM {table} WHERE user_id = ?", (user_id,)).rowcount
        return counts


# ---------------------------------------------------------------------------
# JSON → SQLite migration (non-destructive: JSON files are only read)
# ---------------------------------------------------------------------------
def _read_json(path: Path) -> Dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def migrate_json_to_sqlite(store: SqliteStore, data_dir: Optional[Path] = None) -> Dict[str, int]:
    """Copy all JsonStore data into `store`. Returns counts per table. JSON files are left untouched."""
    d = Path(data_dir) if data_dir else DATA_DIR
    counts = {"users": 0, "messages": 0, "mistakes": 0, "vocabulary": 0,
              "completed_scenarios": 0, "active_lessons": 0, "errors": 0}

    for user_id, settings in _read_json(d / SETTINGS_PATH.name).items():
        store.save_settings(user_id, settings)
        counts["users"] += 1

    for user_id, messages in _read_json(d / HISTORY_PATH.name).items():
        for msg in messages or []:
            store.add_message(user_id, msg.get("sender", ""), msg.get("message", ""),
                              msg.get("mode", ""), timestamp=msg.get("timestamp"))
            counts["messages"] += 1

    for user_id, prog in _read_json(d / PROGRESS_PATH.name).items():
        prog = prog or {}
        store.save_progress_note(user_id, prog)
        counts["mistakes"] += len(prog.get("mistakes", []))
        counts["vocabulary"] += len(prog.get("vocabulary", []))
        counts["completed_scenarios"] += len(set(prog.get("completed_scenarios", [])))

    for user_id, lesson in _read_json(d / LESSONS_PATH.name).items():
        store.save_active_lesson(user_id, lesson)
        counts["active_lessons"] += 1

    for user_id, entries in _read_json(d / ERRORS_PATH.name).items():
        for e in entries or []:
            if isinstance(e, dict) and e.get("error_category"):
                e = dict(e)
                store.add_error(user_id, e, created_at=e.pop("created_at", None))
                counts["errors"] += 1

    return counts


def make_store():
    """Store used by the app. LINGMATE_STORAGE=json keeps the old JSON files; default is SQLite.

    On first start with an empty database, existing JSON data is imported automatically.
    """
    database_url = os.getenv("LINGMATE_DATABASE_URL")
    if database_url:  # roadmap C.8 (b): hosted Postgres (Neon); SQLite stays the local default
        from core.storage_pg import PostgresStore
        return PostgresStore(database_url)
    if os.getenv("RENDER"):  # roadmap C.8 (c): Render's disk is wiped on every deploy / restart
        logging.getLogger("lingmate").warning(
            "LINGMATE_DATABASE_URL не задан: данные лягут в SQLite на диске Render и пропадут при перезапуске.")
    if os.getenv("LINGMATE_STORAGE", "sqlite").lower() == "json":
        return JsonStore()
    db_path = os.getenv("LINGMATE_DB_PATH")
    store = SqliteStore(Path(db_path) if db_path else None)
    if store.is_empty() and any(p.exists() for p in [SETTINGS_PATH, HISTORY_PATH, PROGRESS_PATH, LESSONS_PATH]):
        migrate_json_to_sqlite(store)
    return store
