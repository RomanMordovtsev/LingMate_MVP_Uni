"""Roadmap 5.5 / C.8 (f) part 2: export / delete my data. No network, temp stores."""
import importlib
import json
import os
import re
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from core import auth, my_data, storage
from core.persona import scan
from core.storage import JsonStore, SqliteStore

HTML = (Path(__file__).resolve().parent.parent / "static" / "index.html").read_text(encoding="utf-8")


def _fill(store, uid):
    store.save_settings(uid, {"user_id": uid, "target_language": "es", "srs": {"es": {"c1": {"due": "2026-12-24"}}}})
    store.add_message(uid, "user", "No estoy en la línea.", mode="free_talk")
    store.add_message(uid, "bot", "¡Ah, la cola!", mode="free_talk")
    store.save_progress_note(uid, {"mistakes": ["línea → cola"], "vocabulary": ["la cola"],
                                   "completed_scenarios": ["coffee_shop_es"]})
    store.add_error(uid, {"error_category": "lexical", "original": "línea", "corrected": "cola"})
    store.save_active_lesson(uid, {"scenario_id": "coffee_shop_es"})
    store.create_account(f"{uid}@x.es", uid, auth.hash_password("12345678"))


@pytest.fixture(params=["sqlite", "json"])
def store(request, monkeypatch, tmp_path):
    if request.param == "sqlite":
        return SqliteStore(tmp_path / "t.db")
    for name in ["SETTINGS_PATH", "HISTORY_PATH", "PROGRESS_PATH", "LESSONS_PATH", "ERRORS_PATH", "ACCOUNTS_PATH"]:
        monkeypatch.setattr(storage, name, tmp_path / (name.lower() + ".json"))
    return JsonStore()


def test_export_has_everything_but_the_password(store):
    _fill(store, "ana")
    _fill(store, "bea")
    out = my_data.export(store, "ana")
    assert out["format"] == my_data.EXPORT_FORMAT and out["user_id"] == "ana"
    assert out["account"]["email"] == "ana@x.es" and "password_hash" not in json.dumps(out)
    assert out["settings"]["srs"]["es"]["c1"]["due"] == "2026-12-24"
    assert [m["message"] for m in out["messages"]] == ["No estoy en la línea.", "¡Ah, la cola!"]
    assert out["progress"]["vocabulary"] == ["la cola"] and out["error_log"][0]["corrected"] == "cola"
    assert out["active_lesson"]["scenario_id"] == "coffee_shop_es"
    assert "bea" not in json.dumps(out)


def test_delete_removes_only_that_learner(store):
    _fill(store, "ana")
    _fill(store, "bea")
    counts = store.delete_user("ana")
    assert counts["settings"] == 1 and counts["account"] == 1 and counts["error_log"] == 1
    empty = my_data.export(store, "ana")
    assert empty["settings"] is None and empty["messages"] == [] and empty["account"] is None
    assert empty["error_log"] == [] and empty["active_lesson"] is None and empty["progress"]["vocabulary"] == []
    assert my_data.export(store, "bea")["account"]["email"] == "bea@x.es"
    assert store.get_account("ana@x.es") is None and store.count_accounts() == 1


def test_sqlite_user_tables_cover_the_schema(tmp_path):
    s = SqliteStore(tmp_path / "t.db")
    with s._conn() as conn:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert tables - {"schema_version", "sqlite_sequence"} == {t for _, t in storage.USER_TABLES}


def test_confirm_word_and_filename():
    assert my_data.confirmed(" Удалить ") and not my_data.confirmed("да") and not my_data.confirmed(None)
    assert my_data.filename("roman/demo").startswith("lingmate-roman-demo-")


@pytest.fixture
def main_auth(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    monkeypatch.setenv("LINGMATE_AUTH", "1")
    monkeypatch.setenv("LINGMATE_SECRET_KEY", "test-secret")
    import main
    importlib.reload(main)
    yield main
    monkeypatch.delenv("LINGMATE_AUTH")
    importlib.reload(main)


def test_api_export_and_delete_with_password(main_auth):
    main = main_auth
    c = TestClient(main.app)
    uid = c.post("/api/auth/signup", json={"email": "ana@x.es", "password": "12345678"}).json()["user_id"]
    c.post("/api/setup", json={"user_id": uid, "target_language": "es", "level": "A2"})
    r = c.get(f"/api/my-data/{uid}/export")
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    assert r.json()["settings"]["level"] == "A2" and r.json()["account"]["email"] == "ana@x.es"
    other = TestClient(main.app)
    assert other.get(f"/api/my-data/{uid}/export").status_code == 401          # not logged in
    assert c.post(f"/api/my-data/{uid}/delete", json={"confirm": "да"}).status_code == 400
    assert c.post(f"/api/my-data/{uid}/delete", json={"confirm": "удалить", "password": "nope"}).status_code == 401
    r = c.post(f"/api/my-data/{uid}/delete", json={"confirm": "удалить", "password": "12345678"})
    assert r.status_code == 200 and r.json()["deleted"]["account"] == 1
    assert main.store.get_settings(uid) is None and main.store.count_accounts() == 0
    assert c.get("/api/auth/me").json()["user_id"] is None                    # cookie cleared


def test_ui_texts():
    assert "exportMyData()" in HTML and "deleteMyData()" in HTML and "clearOfflineData();" in HTML
    assert scan(["Всё, что LingMate хранит о тебе: профиль, разговоры, ошибки, повторения. Файл можно сохранить себе.",
                 "Готово: данные удалены."]) == []


def test_privacy_page_open_and_linked(main_auth):
    c = TestClient(main_auth.app)
    r = c.get("/privacy")                       # no session needed
    assert r.status_code == 200 and "Какие данные хранит LingMate" in r.text
    for fact in ["Франкфурт", "Gemini", "Скачать мои данные", "Удалить аккаунт и данные", "18 лет", "scrypt"]:
        assert fact in r.text
    assert HTML.count('href="/privacy"') == 2
    text = re.sub(r"<[^>]+>", " ", r.text)
    assert scan([text]) == []
