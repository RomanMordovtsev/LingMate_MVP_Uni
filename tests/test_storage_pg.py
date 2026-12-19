"""Postgres store (roadmap C.8 b): parity with SqliteStore.

The parity tests need a throwaway Postgres server and run only when
LINGMATE_TEST_DATABASE_URL points at one (each test creates and drops its own database);
otherwise they are skipped. The store selection test needs no server.
"""
import os
import uuid

import pytest

from core import storage
from core.storage import SqliteStore
from tests.test_storage import _exercise, _snapshot

PG_URL = os.getenv("LINGMATE_TEST_DATABASE_URL")
needs_pg = pytest.mark.skipif(not PG_URL, reason="set LINGMATE_TEST_DATABASE_URL to run Postgres parity tests")


@pytest.fixture
def pg_url():
    import psycopg
    from psycopg.conninfo import conninfo_to_dict, make_conninfo
    name = "lm_test_" + uuid.uuid4().hex[:10]
    with psycopg.connect(PG_URL, autocommit=True) as admin:
        admin.execute(f"CREATE DATABASE {name}")
    yield make_conninfo(**{**conninfo_to_dict(PG_URL), "dbname": name})
    with psycopg.connect(PG_URL, autocommit=True) as admin:
        admin.execute(f"DROP DATABASE IF EXISTS {name} WITH (FORCE)")


def test_make_store_picks_postgres_from_env(monkeypatch):
    created = {}

    class FakePg:
        def __init__(self, url):
            created["url"] = url

    import core.storage_pg
    monkeypatch.setattr(core.storage_pg, "PostgresStore", FakePg)
    monkeypatch.setenv("LINGMATE_DATABASE_URL", "postgresql://x@y/z")
    assert isinstance(storage.make_store(), FakePg) and created["url"] == "postgresql://x@y/z"


@needs_pg
def test_postgres_matches_sqlite(pg_url, tmp_path):
    from core.storage_pg import PostgresStore
    pg, sq = PostgresStore(pg_url), SqliteStore(tmp_path / "t.sqlite3")
    assert pg.is_empty()
    _exercise(pg)
    _exercise(sq)
    assert _snapshot(pg) == _snapshot(sq)
    for store in (pg, sq):
        store.add_error("roman", {"error_category": "register", "original": "Perdona"}, created_at="2026-12-01T10:00:00")
        store.add_error("roman", {"error_category": "lexical", "original": "línea"})
    strip = lambda rows: [{k: v for k, v in r.items() if k != "created_at"} for r in rows]
    assert strip(pg.get_errors("roman")) == strip(sq.get_errors("roman"))
    assert pg.get_errors("roman")[0]["created_at"] == "2026-12-01T10:00:00"
    assert not pg.is_empty()
    pg.close()


@needs_pg
def test_postgres_accounts_and_reopen(pg_url):
    from core.storage_pg import PostgresStore
    pg = PostgresStore(pg_url)
    assert pg.count_accounts() == 0
    assert pg.create_account("a@b.es", "ana", "h1")
    assert not pg.create_account("a@b.es", "ana-2", "h2")
    assert not pg.create_account("c@b.es", "ana", "h3")
    assert pg.get_account("a@b.es")["user_id"] == "ana" and pg.account_owns("ana")
    pg.save_settings("ana", {"level": "A2"})
    pg.close()                                   # a dropped connection is reopened
    assert pg.get_settings("ana") == {"level": "A2"}
    again = PostgresStore(pg_url)                 # schema creation is idempotent
    assert again.count_accounts() == 1
    again.close(); pg.close()


@needs_pg
def test_migrate_sqlite_to_postgres(pg_url, tmp_path, capsys):
    from core.migrate_pg import main as migrate_main
    from core.storage_pg import PostgresStore
    src = tmp_path / "local.sqlite3"
    sq = SqliteStore(src)
    _exercise(sq)
    sq.add_error("roman", {"error_category": "register"}, created_at="2026-11-30T09:00:00")
    sq.create_account("roman@x.es", "roman", "hash")
    assert migrate_main(["--from", str(src), "--to", pg_url]) == 0
    pg = PostgresStore(pg_url)
    assert _snapshot(pg) == _snapshot(sq)
    assert pg.get_history("roman")[-1]["timestamp"] == sq.get_history("roman")[-1]["timestamp"]
    assert pg.get_errors("roman") == sq.get_errors("roman")
    assert pg.get_account("roman@x.es")["password_hash"] == "hash"
    assert migrate_main(["--from", str(src), "--to", pg_url]) == 1   # not twice by accident
    assert "уже есть данные" in capsys.readouterr().out
    pg.close()


@needs_pg
def test_export_postgres_to_sqlite_round_trip(pg_url, tmp_path):
    """C.8 (c): the nightly backup = a local SQLite file equal to the hosted database."""
    from core.export_db import main as export_main
    from core.storage_pg import PostgresStore
    pg = PostgresStore(pg_url)
    _exercise(pg)
    pg.add_error("roman", {"error_category": "lexical"}, created_at="2026-12-01T10:00:00")
    pg.create_account("roman@x.es", "roman", "hash")
    assert export_main(["--from", pg_url, "--out", str(tmp_path), "--date", "2026-12-19"]) == 0
    copy = SqliteStore(tmp_path / "lingmate-2026-12-19.sqlite3")
    assert _snapshot(copy) == _snapshot(pg)
    assert copy.get_errors("roman") == pg.get_errors("roman")
    assert copy.get_history("roman")[0]["timestamp"] == pg.get_history("roman")[0]["timestamp"]
    assert copy.get_account("roman@x.es")["password_hash"] == "hash"
    pg.close()
