"""Roadmap L.1: token counts per model call → cost per learner. No network, mocked providers."""
import importlib
import json
import sqlite3
import threading
from datetime import date
from types import SimpleNamespace
from unittest.mock import MagicMock

import httpx
import pytest

from core import my_data, storage, usage_report
from core.llm.base import LLMProvider, pop_usage, report_usage
from core.llm.openai_compat_provider import OpenAICompatProvider
from core.llm_service import LLMService
from core.storage import JsonStore, SqliteStore

REPLY = {"reply": "¡Qué bien!", "correction": None, "vocab": [], "encouragement": ""}
SETTINGS = {"user_id": "u", "target_language": "es", "native_language": "ru", "level": "A2"}


class Counted(LLMProvider):
    """Reports counts like a real API; `counts=None` = an API that gives none."""
    def __init__(self, name="fake", counts=(120, 30), fail=False):
        self.name, self.model_name, self.counts, self.fail = name, "m-1", counts, fail

    def is_configured(self):
        return True

    def generate_json(self, system_prompt, user_prompt):
        if self.counts:
            report_usage(*self.counts)
        if self.fail:
            raise RuntimeError("HTTP 500 boom")
        return dict(REPLY)


def _talk(svc):
    return svc.free_talk(settings=SETTINGS, progress={}, history=[], message="Hola")


def test_service_records_api_counts_per_call():
    svc = LLMService(provider=Counted())
    _talk(svc)
    recs = svc.take_usage()
    assert recs == [{"kind": "free_talk", "provider": "fake", "model": "m-1", "tokens_in": 120,
                     "tokens_out": 30, "estimated": False}]
    assert svc.take_usage() == []          # taken once


def test_estimate_when_api_gives_no_counts_and_failed_call_is_not_counted():
    svc = LLMService()
    svc.providers = [Counted("a", counts=(999, 999), fail=True), Counted("b", counts=None)]
    svc.provider, svc.retry_delays = svc.providers[0], []
    _talk(svc)
    (rec,) = svc.take_usage()
    assert rec["provider"] == "b" and rec["estimated"] is True
    assert rec["tokens_in"] > 100 and 0 < rec["tokens_out"] < 50   # ~4 chars per token of prompt / reply


def test_fallback_and_judge_kinds():
    svc = LLMService(provider=Counted())
    svc.free_talk(settings=SETTINGS, progress={}, history=[], message="Hola", use_model=False)
    assert svc.take_usage() == []          # rule-based answer: no model call
    # an unusable answer (no "acceptable") is still a paid call, so it is counted
    assert svc.judge_meaning(phrase="¿Me pones un café?", meaning="Налей кофе", response="дай кофе") is None
    assert [r["kind"] for r in svc.take_usage()] == ["judge"]


def test_judge_records_kind():
    p = Counted()
    p.generate_json = lambda s, u: (report_usage(40, 8), {"acceptable": True, "reason_ru": "ок"})[1]
    svc = LLMService(provider=p)
    assert svc.judge_meaning(phrase="x", meaning="y", response="z")["acceptable"] is True
    assert svc.take_usage()[0]["kind"] == "judge"


def test_usage_is_per_thread():
    svc = LLMService(provider=Counted())
    _talk(svc)
    seen = []
    t = threading.Thread(target=lambda: seen.append(svc.take_usage()))
    t.start(), t.join()
    assert seen == [[]] and len(svc.take_usage()) == 1


def test_providers_report_counts(monkeypatch):
    def handler(request):
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(REPLY)}}],
                                         "usage": {"prompt_tokens": 812, "completion_tokens": 64}})
    monkeypatch.setenv("OPENAI_COMPAT_T_BASE_URL", "https://x/v1")
    monkeypatch.setenv("OPENAI_COMPAT_T_MODEL", "openai/gpt-oss-120b")
    p = OpenAICompatProvider("t", client=httpx.Client(transport=httpx.MockTransport(handler)))
    pop_usage()
    p.generate_json("s", "u")
    assert pop_usage() == {"in": 812, "out": 64}

    from core.llm.gemini_provider import GeminiProvider
    g = GeminiProvider.__new__(GeminiProvider)
    g.model_name = "gemini-3.1-flash-lite"
    resp = SimpleNamespace(text=json.dumps(REPLY), usage_metadata=SimpleNamespace(
        prompt_token_count=700, candidates_token_count=50, thoughts_token_count=20))
    g.client = MagicMock()
    g.client.models.generate_content.return_value = resp
    import core.llm.gemini_provider as gp
    monkeypatch.setattr(gp, "types", MagicMock())
    g.generate_json("s", "u")
    assert pop_usage() == {"in": 700, "out": 70}       # thinking tokens are billed as output


@pytest.fixture(params=["sqlite", "json"])
def store(request, monkeypatch, tmp_path):
    if request.param == "sqlite":
        return SqliteStore(tmp_path / "t.db")
    for name in ["SETTINGS_PATH", "HISTORY_PATH", "PROGRESS_PATH", "LESSONS_PATH", "ERRORS_PATH", "ACCOUNTS_PATH",
                 "USAGE_PATH"]:
        monkeypatch.setattr(storage, name, tmp_path / (name.lower() + ".json"))
    return JsonStore()


REC = {"kind": "free_talk", "provider": "gemini", "model": "gemini-3.1-flash-lite", "tokens_in": 1000,
       "tokens_out": 200, "estimated": False, "text": "never kept"}


def test_store_keeps_counts_only_and_export_delete(store):
    store.add_usage("ana", REC, created_at="2026-12-24T10:00:00")
    store.add_usage("bea", REC)
    (row,) = store.get_usage("ana")
    assert row == {**{k: v for k, v in REC.items() if k != "text"}, "created_at": "2026-12-24T10:00:00"}
    assert {r["user_id"] for r in store.all_usage()} == {"ana", "bea"}
    assert my_data.export(store, "ana")["llm_usage"] == [row]
    assert store.delete_user("ana")["llm_usage"] == 1
    assert store.get_usage("ana") == [] and len(store.get_usage("bea")) == 1


def test_old_sqlite_file_gets_the_table(tmp_path):
    db = tmp_path / "old.db"
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE schema_version (version INTEGER NOT NULL)")
        conn.execute("INSERT INTO schema_version VALUES (3)")
    s = SqliteStore(db)
    s.add_usage("u", REC)
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT version FROM schema_version").fetchone()[0] == storage.SCHEMA_VERSION == 4


PRICES = {"checked": "2026-12-24", "local_providers": ["ollama"], "models": {
    "gemini-3.1-flash-lite": [{"in": 0.25, "out": 1.50}],
    "flash": [{"in": 0.75, "out": 3.75}, {"from": date(2027, 1, 1), "in": 1.50, "out": 7.50}],
    "command-a-03-2025": [{"in": None, "out": None}]}}


def test_prices_by_date_local_and_unknown():
    p = usage_report.price_for
    assert p(PRICES, "gemini", "flash", date(2026, 12, 31))["in"] == 0.75
    assert p(PRICES, "gemini", "flash", date(2027, 1, 2))["in"] == 1.50
    assert p(PRICES, "ollama", "gemma4:e2b", None)["in"] == 0
    assert p(PRICES, "compat:cohere", "command-a-03-2025", None) is None
    assert p(PRICES, "compat:x", "unknown", None) is None
    row = {**REC, "created_at": "2026-12-24T10:00:00"}
    assert usage_report.call_cost(row, PRICES) == pytest.approx((1000 * 0.25 + 200 * 1.5) / 1e6)


def test_real_price_file_loads_with_sources():
    prices = usage_report.load_prices()
    assert prices["models"]["gemini-3.1-flash-lite"][0]["in"] == 0.25
    for model, entries in prices["models"].items():
        for e in entries:
            assert e.get("source") and e.get("checked"), model


def test_summary_and_report():
    rows = [{**REC, "user_id": "roman", "created_at": f"2026-12-{d:02d}T10:00:00"} for d in (20, 20, 22)]
    rows += [{**REC, "user_id": "roman", "provider": "compat:cohere", "model": "command-a-03-2025",
              "kind": "lesson", "estimated": True, "created_at": "2026-12-22T11:00:00"},
             {**REC, "user_id": "old", "created_at": "2026-10-01T10:00:00"}]
    win = usage_report.window(rows, date(2026, 12, 24), 10)
    assert {r["user_id"] for r in win} == {"roman"}
    s = usage_report.summarize(win, PRICES, 10)
    a = s["learners"]["roman"]
    one = (1000 * 0.25 + 200 * 1.5) / 1e6
    assert a["calls"] == 4 and a["active_days"] == 2 and a["unpriced_calls"] == 1
    assert a["cost"] == pytest.approx(3 * one) and a["per_active_day"] == pytest.approx(1.5 * one)
    assert a["month_every_day"] == pytest.approx(45 * one) and a["month_at_pace"] == pytest.approx(9 * one)
    md = usage_report.report_md(s, PRICES, date(2026, 12, 24))
    assert "roman" in md and "**нет цены**" in md and "Без цены" in md and "~4 символа" in md
    assert "ролевая игра урока" in md
    assert "Вызовов модели" in usage_report.report_md(usage_report.summarize([], PRICES, 30), PRICES, date.today())


def test_cli_on_a_file(tmp_path, capsys):
    db = tmp_path / "b.db"
    SqliteStore(db).add_usage("roman", REC, created_at="2026-12-23T09:00:00")
    assert usage_report.main(["--db", str(db), "--today", "2026-12-24", "--days", "7"]) == 0
    out = capsys.readouterr().out
    assert "| roman | 1 | 1 |" in out and "gemini-3.1-flash-lite" in out
    assert usage_report.main(["--db", str(tmp_path / "nope.db")]) == 2


def test_api_chat_stores_usage(tmp_path, monkeypatch):
    monkeypatch.setenv("LINGMATE_DB_PATH", str(tmp_path / "api.db"))
    import main
    importlib.reload(main)
    from fastapi.testclient import TestClient
    main.llm = LLMService(provider=Counted("gemini"))
    client = TestClient(main.app)
    client.post("/api/setup", json={"user_id": "u", "target_language": "es", "level": "A2"})
    r = client.post("/api/chat", json={"user_id": "u", "message": "Hola, ¿qué tal?"})
    assert r.status_code == 200
    (row,) = main.store.get_usage("u")
    assert row["kind"] == "free_talk" and row["tokens_in"] == 120 and row["provider"] == "gemini"
    assert "Hola" not in json.dumps(row)
