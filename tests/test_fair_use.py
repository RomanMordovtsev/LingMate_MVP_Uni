"""Roadmap C.8 slice (f) part 1: daily model limit per learner + open sign-up with rate limits.
No network: the model is a fake provider."""
import importlib
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from core import fair_use
from core.llm.base import LLMProvider
from core.llm_service import LLMService
from core.persona import scan

HTML = (Path(__file__).resolve().parent.parent / "static" / "index.html").read_text(encoding="utf-8")
DAY1 = datetime(2026, 12, 23, 10, tzinfo=timezone.utc).timestamp()
DAY2 = datetime(2026, 12, 24, 0, 30, tzinfo=timezone.utc).timestamp()


class CountingProvider(LLMProvider):
    name = "fake"
    model_name = "fake-1"

    def __init__(self):
        self.calls = 0

    def is_configured(self):
        return True

    def generate_json(self, system_prompt, user_prompt):
        self.calls += 1
        if "self-correction" in system_prompt:
            return {"acceptable": True, "reason_ru": "Так тоже правильно."}
        return {"reply": "¡Qué bien! ¿Y tú?", "roleplay_reply": "Claro, ¿algo más?", "correction": None,
                "vocab": [], "should_finish": False}


# --- pure ------------------------------------------------------------------
def test_no_limit_by_default(monkeypatch):
    monkeypatch.delenv("LINGMATE_LLM_DAILY_LIMIT", raising=False)
    st = fair_use.status({"llm_use": {"day": "2026-12-23", "count": 999}}, "u1", now=DAY1)
    assert st == {"limit": None, "used": 999, "left": None, "allowed": True}
    monkeypatch.setenv("LINGMATE_LLM_DAILY_LIMIT", "nonsense")
    assert fair_use.daily_limit() == 0


def test_limit_counts_per_utc_day_and_exempts_owner(monkeypatch):
    monkeypatch.setenv("LINGMATE_LLM_DAILY_LIMIT", "2")
    monkeypatch.setenv("LINGMATE_LLM_UNLIMITED_USERS", " roman-demo , other ")
    s = {}
    assert fair_use.record(s, now=DAY1) == 1 and fair_use.record(s, now=DAY1) == 2
    assert fair_use.status(s, "u1", now=DAY1) == {"limit": 2, "used": 2, "left": 0, "allowed": False}
    assert fair_use.status(s, "roman-demo", now=DAY1)["allowed"] is True
    assert fair_use.status(s, "u1", now=DAY2)["allowed"] is True       # a new UTC day
    assert fair_use.note_once(s, now=DAY1) is True and fair_use.note_once(s, now=DAY1) is False
    assert fair_use.record(s, now=DAY1) == 3 and s["llm_use"]["noted"] is True
    assert fair_use.record(s, now=DAY2) == 1 and s["llm_use"] == {"day": "2026-12-24", "count": 1}
    assert fair_use.note_once(s, now=DAY2) is True


def test_signup_limiter_per_ip_and_per_day():
    lim = fair_use.SignupLimiter(per_ip=2, per_day=3)
    for _ in range(2):
        assert lim.blocked("1.1.1.1", now=0) is None
        lim.add("1.1.1.1", now=0)
    assert lim.blocked("1.1.1.1", now=10) == "ip"
    assert lim.blocked("1.1.1.1", now=fair_use.IP_WINDOW_S + 1) is None   # the hour has passed
    lim.add("2.2.2.2", now=20)
    assert lim.blocked("3.3.3.3", now=30) == "day"
    assert lim.blocked("3.3.3.3", now=fair_use.DAY_S + 21) is None


def test_service_skips_the_model_when_not_allowed():
    p = CountingProvider()
    svc = LLMService(provider=p)
    kw = {"settings": {"target_language": "es", "native_language": "ru", "level": "A2"},
          "progress": {"mistakes": [], "vocabulary": [], "completed_scenarios": []}, "history": [],
          "message": "No estoy en la línea."}
    assert svc.free_talk(**kw, use_model=False)["source"] == "fallback" and p.calls == 0
    assert svc.free_talk(**kw)["source"] == "fake" and p.calls == 1


def test_quota_note_tone():
    note = fair_use.QUOTA_NOTE_RU.format(limit=100)
    assert scan([note]) == [] and "100" in note


# --- API -------------------------------------------------------------------
@pytest.fixture
def client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    monkeypatch.setenv("LINGMATE_LLM_DAILY_LIMIT", "2")
    monkeypatch.setenv("LINGMATE_LLM_UNLIMITED_USERS", "owner")
    import main
    importlib.reload(main)
    provider = CountingProvider()
    main.llm = LLMService(provider=provider)
    for uid in ("u1", "owner"):
        main.store.save_settings(uid, {"user_id": uid, "target_language": "es", "native_language": "ru",
                                       "level": "A2", "daily_goal_minutes": 10})
    return TestClient(main.app), main, provider


def test_chat_falls_back_after_the_daily_limit(client):
    c, main, provider = client
    msgs = ["Perdona, ¿puedo?", "No estoy en la línea.", "Me esfuerzo practicar lo más possible."]
    r = [c.post("/api/chat", json={"user_id": "u1", "message": m}).json() for m in msgs]
    assert [x["source"] for x in r] == ["fake", "fake", "fallback"] and provider.calls == 2
    assert r[0]["llm_quota"] == {"limit": 2, "used": 1, "left": 1}
    assert r[1]["llm_quota"]["left"] == 0 and "quota_note_ru" not in r[1]
    assert "2 в день" in r[2]["quota_note_ru"] and r[2]["llm_quota"]["used"] == 2
    assert main.store.get_settings("u1")["llm_use"]["count"] == 2
    again = c.post("/api/chat", json={"user_id": "u1", "message": "Hola"}).json()
    assert again["source"] == "fallback" and "quota_note_ru" not in again     # the note is said once a day
    # the owner is not limited and gets no quota fields
    o = [c.post("/api/chat", json={"user_id": "owner", "message": m}).json() for m in msgs]
    assert all(x["source"] == "fake" and "llm_quota" not in x for x in o)


def test_lesson_turns_count_too(client):
    c, main, provider = client
    main.store.save_settings("u1", {**main.store.get_settings("u1"), "llm_use": {
        "day": datetime.now(timezone.utc).date().isoformat(), "count": 2}})
    assert c.post("/api/lesson/start", json={"user_id": "u1", "scenario_id": "coffee_shop_es"}).status_code == 200
    r = c.post("/api/lesson/message", json={"user_id": "u1", "message": "Una Coca-Cola, por favor."}).json()
    assert r["source"] == "fallback" and provider.calls == 0 and r["quota_note_ru"]


def test_judge_respects_the_limit(client):
    c, main, provider = client
    card = {"id": "err-1", "kind": "error", "prompt": "No estoy en la línea.", "answer": "No estoy en la cola.",
            "category": "lexical", "explain_ru": ""}
    from core import srs
    real = srs.needs_judge
    srs.needs_judge = lambda card, res: True
    try:
        s = {"user_id": "u1", "target_language": "es"}
        main._grade_review(s, card, "No estoy haciendo cola.", "typed", datetime.now().date(), "es", "u1")
        assert provider.calls == 1 and s["llm_use"]["count"] == 1
        s["llm_use"]["count"] = 2
        res = main._grade_review(s, card, "No estoy haciendo la cola.", "typed", datetime.now().date(), "es", "u1")
        assert provider.calls == 1 and res["grade"] is None      # unverified, never graded as wrong
    finally:
        srs.needs_judge = real


@pytest.fixture
def auth_client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    monkeypatch.setenv("LINGMATE_AUTH", "1")
    monkeypatch.setenv("LINGMATE_SECRET_KEY", "test-secret")
    monkeypatch.delenv("LINGMATE_SIGNUP_CODE", raising=False)
    import main
    importlib.reload(main)
    yield main
    monkeypatch.delenv("LINGMATE_AUTH")
    importlib.reload(main)


def _signup(main, email):
    return TestClient(main.app).post("/api/auth/signup", json={"email": email, "password": "12345678"})


def test_open_signup_needs_no_code_and_is_rate_limited(auth_client, monkeypatch):
    main = auth_client
    assert _signup(main, "owner@b.es").status_code == 200
    assert _signup(main, "x@b.es").status_code == 403                 # invite mode by default
    monkeypatch.setenv("LINGMATE_SIGNUP", "open")
    me = TestClient(main.app).get("/api/auth/me").json()
    assert me["signup_open"] is True and me["invite_required"] is False
    for i in range(fair_use.SIGNUPS_PER_IP):
        assert _signup(main, f"l{i}@b.es").status_code == 200
    r = _signup(main, "late@b.es")
    assert r.status_code == 429 and "через час" in r.json()["detail"]


def test_ui_shows_quota_and_hides_code_in_open_mode():
    assert "function quotaLabel" in HTML and HTML.count("quotaLabel(data) + modelLabel(data)") == 2
    assert "AUTH.inviteRequired" in HTML
    texts = re.findall(r"'([^']*Сегодня с моделью[^']*)'", HTML)
    assert texts and scan(texts) == []


# docs/feedback/2026-12-24 task 4: provider terms before open sign-up.

def test_terms_warnings_empty_when_signup_closed():
    assert fair_use.signup_terms_warnings("gemini,compat:groq,compat:cohere", open_signup=False) == []


def test_terms_warnings_name_restricted_providers_in_chain_order():
    lines = fair_use.signup_terms_warnings("Gemini, compat:groq ,compat:cohere,compat:nvidia", open_signup=True)
    assert len(lines) == 3
    assert "gemini" in lines[0] and "ЕЭЗ" in lines[0]
    assert "compat:cohere" in lines[1] and "compat:nvidia" in lines[2]
    assert not any("groq" in line for line in lines)


def test_terms_warnings_auto_means_gemini_and_no_duplicates():
    assert len(fair_use.signup_terms_warnings("auto", open_signup=True)) == 1
    assert len(fair_use.signup_terms_warnings("gemini,gemini", open_signup=True)) == 1
    assert fair_use.signup_terms_warnings("compat:groq,ollama", open_signup=True) == []


def test_terms_warnings_read_env(monkeypatch):
    monkeypatch.setenv("LINGMATE_SIGNUP", "open")
    monkeypatch.setenv("LLM_PROVIDER", "compat:cohere")
    assert len(fair_use.signup_terms_warnings()) == 1
    monkeypatch.delenv("LLM_PROVIDER")  # default provider is gemini
    assert "gemini" in fair_use.signup_terms_warnings()[0]
    monkeypatch.setenv("LINGMATE_SIGNUP", "code")
    assert fair_use.signup_terms_warnings() == []
