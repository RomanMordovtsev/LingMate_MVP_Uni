"""Roadmap L.3 slice 1: daily spend cap for the instance. No network: fake providers, fixed prices."""
import importlib
import os
import tempfile
from datetime import date

import pytest
from fastapi.testclient import TestClient

from core import budget
from core.llm.base import LLMProvider, report_usage
from core.llm_service import LLMService

PRICES = {"local_providers": ["ollama", "rule", "fallback"],
          "models": {"cheap": [{"in": 1.0, "out": 2.0}],
                     "dear": [{"in": 3.0, "out": 10.0}],
                     "nopri": [{"in": None, "out": None}]}}
D1, D2 = date(2026, 12, 25), date(2026, 12, 26)


def row(model="cheap", tin=1_000_000, tout=0, day=D1, provider="gemini"):
    return {"provider": provider, "model": model, "tokens_in": tin, "tokens_out": tout,
            "created_at": f"{day.isoformat()}T10:00:00"}


# --- pure ------------------------------------------------------------------
def test_no_cap_by_default(monkeypatch):
    monkeypatch.delenv("LINGMATE_LLM_DAILY_BUDGET_USD", raising=False)
    reads = []
    g = budget.BudgetGuard(lambda: reads.append(1) or [row()] * 100, PRICES, today=lambda: D1)
    assert g.allowed() and g.state() == "off" and reads == []      # no database read without a cap
    for bad in ("nonsense", "-3", "0"):
        monkeypatch.setenv("LINGMATE_LLM_DAILY_BUDGET_USD", bad)
        assert budget.daily_budget() == 0.0


def test_cost_unpriced_counts_at_highest_price_local_is_free():
    assert budget.fallback_price(PRICES) == {"in": 3.0, "out": 10.0}
    assert budget.cost(row("cheap", 1_000_000, 500_000), PRICES) == pytest.approx(2.0)
    assert budget.cost(row("nopri", 1_000_000, 100_000), PRICES) == pytest.approx(4.0)
    assert budget.cost(row("unknown-model", 0, 1_000_000), PRICES) == pytest.approx(10.0)
    assert budget.cost(row("llama3", 5_000_000, 5_000_000, provider="ollama"), PRICES) == 0.0


def test_cap_counts_today_from_db_then_adds_calls_and_alerts_once(monkeypatch):
    monkeypatch.setenv("LINGMATE_LLM_DAILY_BUDGET_USD", "2.5")
    day, logs, reads = [D1], [], []
    stored = [row(tin=1_000_000), row(tin=9_000_000, day=date(2026, 12, 24))]  # yesterday does not count

    def rows():
        reads.append(1)
        return stored
    g = budget.BudgetGuard(rows, PRICES, today=lambda: day[0], log=logs.append)
    assert g.state() == "ok" and reads == []                      # health check never reads the database
    assert g.allowed() and g.spent == pytest.approx(1.0) and len(reads) == 1
    g.add({"provider": "gemini", "model": "cheap", "tokens_in": 1_000_000, "tokens_out": 0})
    assert g.allowed() and len(reads) == 1                         # read once a day, then in memory
    g.add({"provider": "gemini", "model": "cheap", "tokens_in": 0, "tokens_out": 250_000})
    assert g.spent == pytest.approx(2.5)
    assert not g.allowed() and not g.allowed() and g.state() == "paused"
    assert len(logs) == 1 and "ALERT" in logs[0] and "2.5000" in logs[0]
    day[0] = D2                                                    # a new day starts from the database again
    assert g.allowed() and g.spent == 0.0 and len(reads) == 2 and g.state() == "ok"


def test_read_error_does_not_stop_replies(monkeypatch):
    monkeypatch.setenv("LINGMATE_LLM_DAILY_BUDGET_USD", "1")
    logs = []

    def broken():
        raise RuntimeError("db down")
    g = budget.BudgetGuard(broken, PRICES, today=lambda: D1, log=logs.append)
    assert g.allowed() and "could not read usage" in logs[0]


def test_real_prices_file_has_a_fallback_price():
    p = budget.fallback_price(budget.usage_report.load_prices())
    assert p["in"] > 0 and p["out"] > 0


def test_pause_note_is_in_yuji_voice():
    from core.persona import scan
    assert scan([budget.PAUSE_NOTE_RU]) == []


# --- API -------------------------------------------------------------------
class Dear(LLMProvider):
    """Every call reports 1M input tokens of the «dear» model: $3 per call at PRICES."""
    name = "gemini"
    model_name = "dear"

    def __init__(self):
        self.calls = 0

    def is_configured(self):
        return True

    def generate_json(self, system_prompt, user_prompt):
        self.calls += 1
        report_usage(1_000_000, 0)
        return {"reply": "¡Qué bien! ¿Y tú?", "roleplay_reply": "Claro, ¿algo más?", "correction": None,
                "vocab": [], "encouragement": "", "should_finish": False}


@pytest.fixture
def app(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    monkeypatch.setenv("LINGMATE_LLM_DAILY_BUDGET_USD", "5")
    monkeypatch.delenv("LINGMATE_LLM_DAILY_LIMIT", raising=False)
    import main
    importlib.reload(main)
    main.spend.prices = PRICES
    provider = Dear()
    main.llm = LLMService(provider=provider)
    for uid in ("u1", "u2"):
        main.store.save_settings(uid, {"user_id": uid, "target_language": "es", "native_language": "ru",
                                       "level": "A2", "daily_goal_minutes": 10})
    return TestClient(main.app), main, provider


def test_cap_pauses_the_model_for_everyone_and_says_so_once(app):
    client, main, provider = app
    say = lambda uid: client.post("/api/chat", json={"user_id": uid, "message": "Hola, ¿qué tal?"}).json()  # noqa: E731
    assert client.get("/healthz").json()["llm_budget"] == "ok"
    first, second = say("u1"), say("u2")                     # $3 + $3 = $6 ≥ $5
    assert first["source"] != "fallback" and second["source"] != "fallback" and provider.calls == 2
    third = say("u1")
    assert third["source"] == "fallback" and provider.calls == 2
    assert third["quota_note_ru"] == budget.PAUSE_NOTE_RU
    assert "quota_note_ru" not in say("u1")                  # the note once a day per learner
    assert say("u2")["quota_note_ru"] == budget.PAUSE_NOTE_RU
    assert client.get("/healthz").json()["llm_budget"] == "paused"
    assert len(main.store.all_usage()) == 2                  # only real model calls are logged


def test_lesson_turn_also_paused(app):
    client, main, provider = app
    main.spend.spent, main.spend._day = 99.0, main.spend._today()
    assert client.post("/api/lesson/start", json={"user_id": "u1", "scenario_id": "coffee_shop_es"}).status_code == 200
    r = client.post("/api/lesson/message", json={"user_id": "u1", "message": "Un café, por favor"}).json()
    assert r["source"] == "fallback" and provider.calls == 0
