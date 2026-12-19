"""Roadmap C.8 (c): deploy config, health check, chat history endpoint, Postgres → SQLite backup.

The backup logic is tested against a fake "Postgres" that answers the same SELECTs from a
SQLite file (no server needed); a real round trip runs in test_storage_pg when
LINGMATE_TEST_DATABASE_URL is set.
"""
import os
import sqlite3
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from core import export_db
from core.storage import SqliteStore
from core.storage_pg import COPY_COLUMNS, copy_postgres_to_sqlite
from tests.test_storage import _exercise, _snapshot

ROOT = Path(__file__).resolve().parent.parent


class _Cursor:
    def __init__(self, cur):
        self.cur = cur

    def execute(self, sql):
        # SQLite's completed_scenarios has no id column (Postgres has one); rowid = same order
        self.cur.execute(sql.replace("ORDER BY id", "ORDER BY rowid"))

    def fetchall(self):
        return self.cur.fetchall()


class FakePg:
    """Answers copy_postgres_to_sqlite's SELECTs from a SQLite file (same tables and columns)."""

    def __init__(self, path):
        self.path = path

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.path)
        try:
            yield _Cursor(conn.cursor())
        finally:
            conn.close()


def _source(tmp_path):
    src = SqliteStore(tmp_path / "src.sqlite3")
    _exercise(src)
    src.add_error("roman", {"error_category": "lexical", "original": "la línea", "corrected": "la cola"})
    src.create_account("roman@example.es", "roman", "scrypt$hash")
    return src


def test_backup_copies_every_row_and_opens_as_a_store(tmp_path):
    src = _source(tmp_path)
    out = tmp_path / "out" / "lingmate-2026-12-19.sqlite3"
    out.parent.mkdir()
    counts = copy_postgres_to_sqlite(FakePg(src.db_path), out)
    assert set(counts) == set(COPY_COLUMNS)
    assert counts["messages"] == 16 and counts["accounts"] == 1 and counts["error_log"] >= 1
    copy = SqliteStore(out)
    assert _snapshot(copy) == _snapshot(src)
    assert copy.get_errors("roman") == src.get_errors("roman")
    assert copy.get_account("roman@example.es")["user_id"] == "roman"
    assert not list(out.parent.glob("*.part"))


def test_failed_backup_leaves_no_file(tmp_path):
    class Broken(FakePg):
        @contextmanager
        def _conn(self):
            raise ConnectionError("Neon is asleep")
            yield  # pragma: no cover

    out = tmp_path / "lingmate-2026-12-19.sqlite3"
    with pytest.raises(ConnectionError):
        copy_postgres_to_sqlite(Broken(tmp_path / "x"), out)
    assert list(tmp_path.iterdir()) == []


def test_prune_keeps_newest_and_only_own_files(tmp_path):
    for day in range(1, 6):
        (tmp_path / f"lingmate-2026-12-0{day}.sqlite3").write_text("x")
    (tmp_path / "my-notes.sqlite3").write_text("keep")
    removed = export_db.prune(tmp_path, keep=3)
    assert [p.name for p in removed] == ["lingmate-2026-12-01.sqlite3", "lingmate-2026-12-02.sqlite3"]
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "lingmate-2026-12-03.sqlite3", "lingmate-2026-12-04.sqlite3", "lingmate-2026-12-05.sqlite3", "my-notes.sqlite3"]


def test_export_cli_needs_an_address(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv("LINGMATE_BACKUP_DATABASE_URL", raising=False)
    monkeypatch.delenv("LINGMATE_DATABASE_URL", raising=False)
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: False)
    assert export_db.main(["--out", str(tmp_path)]) == 2
    assert "Нужен адрес базы" in capsys.readouterr().out


def test_render_blueprint_is_safe():
    service = yaml.safe_load((ROOT / "render.yaml").read_text(encoding="utf-8"))["services"][0]
    assert service["plan"] == "free" and service["region"] == "frankfurt"
    assert service["branch"] != "main"
    assert service["healthCheckPath"] == "/healthz"
    assert "$PORT" in service["startCommand"] and "--proxy-headers" in service["startCommand"]
    env = {e["key"]: e for e in service["envVars"]}
    assert env["LINGMATE_AUTH"]["value"] == "1"
    assert env["LINGMATE_SECRET_KEY"].get("generateValue") is True
    for secret in ["LINGMATE_DATABASE_URL", "GEMINI_API_KEY", "LINGMATE_SIGNUP_CODE"]:
        assert env[secret].get("sync") is False and "value" not in env[secret]


@pytest.fixture
def app(monkeypatch, tmp_path):
    monkeypatch.setenv("LINGMATE_DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.delenv("LINGMATE_AUTH", raising=False)
    import main
    from core.storage import make_store
    monkeypatch.setattr(main, "store", make_store())
    return main


def test_healthz_does_not_touch_the_database_unless_asked(app, monkeypatch):
    c = TestClient(app.app)
    calls = []
    monkeypatch.setattr(app.store, "count_accounts", lambda: calls.append(1) or 0)
    body = c.get("/healthz").json()
    assert body["ok"] is True and body["storage"] == "SqliteStore" and calls == []
    assert c.get("/healthz?db=1").json()["db"] == "ok" and calls == [1]

    def down():
        raise OSError("connection refused")
    monkeypatch.setattr(app.store, "count_accounts", down)
    r = c.get("/healthz?db=1")
    assert r.status_code == 503 and r.json() == {"ok": False, "error": "OSError"}


def test_history_returns_last_free_talk_messages(app):
    for i in range(30):
        app.store.add_message("roman", "user" if i % 2 == 0 else "bot", f"m{i}", mode="free_talk")
        app.store.add_message("roman", "user", f"lesson {i}", mode="lesson")
    app.store.add_message("ana", "user", "hola", mode="free_talk")
    data = TestClient(app.app).get("/api/history/roman?limit=5").json()
    assert data["mode"] == "free_talk"
    assert [m["message"] for m in data["messages"]] == ["m25", "m26", "m27", "m28", "m29"]
    assert {m["sender"] for m in data["messages"]} == {"user", "bot"}
    assert len(TestClient(app.app).get("/api/history/roman?limit=500").json()["messages"]) == 30


def test_history_is_private_when_login_is_on(app, monkeypatch):
    from core import auth
    monkeypatch.setenv("LINGMATE_AUTH", "1")
    monkeypatch.setenv("LINGMATE_SECRET_KEY", "k")
    c = TestClient(app.app)
    assert c.get("/api/history/roman").status_code == 401
    c.cookies.set(auth.COOKIE_NAME, auth.make_token("ana"))
    assert c.get("/api/history/roman").status_code == 403
    assert c.get("/api/history/ana").status_code == 200


def _import_main(tmp_path, **env):
    full = {k: v for k, v in os.environ.items() if not k.startswith("LINGMATE_")}
    full.update({"LINGMATE_DB_PATH": str(tmp_path / "t.db"), "RENDER": "true"}, **env)
    return subprocess.run([sys.executable, "-c", "import main"], cwd=ROOT, env=full,
                          capture_output=True, text=True, timeout=60)


def test_hosted_instance_refuses_to_start_without_login(tmp_path):
    r = _import_main(tmp_path)
    assert r.returncode != 0 and "LINGMATE_AUTH=1" in r.stderr
    ok = _import_main(tmp_path, LINGMATE_AUTH="1", LINGMATE_SECRET_KEY="k")
    assert ok.returncode == 0, ok.stderr
    assert "пропадут при перезапуске" in ok.stderr  # SQLite on Render's disk: warned
