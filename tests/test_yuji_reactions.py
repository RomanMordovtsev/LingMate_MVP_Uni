"""Roadmap 2.3: Yuji's state + line (milestones, goal, effort, return after a break; never guilt)."""
import importlib
import os
import re
import tempfile
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from core import yuji
from core.persona import scan

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
TODAY = date(2026, 12, 23)


def _days(*back):
    return {TODAY - timedelta(days=b) for b in back}


def test_priority_and_states():
    r = yuji.reaction(today=TODAY, study_days=_days(0, 1, 2), streak={"current": 3}, goal_met=True)
    assert r["state"] == "celebrating" and r["text_ru"].startswith("3 дня")
    assert yuji.reaction(today=TODAY, study_days=_days(0), streak={"current": 1}, goal_met=False,
                         mastered_today=True)["text_ru"].startswith("Новая тема")
    assert "Цель на сегодня" in yuji.reaction(today=TODAY, study_days=_days(0, 1), streak={"current": 2},
                                              goal_met=True)["text_ru"]
    assert yuji.reaction(today=TODAY, study_days=_days(0, 1), streak={"current": 2}, goal_met=False)["state"] == "encouraging"
    first = yuji.reaction(today=TODAY, study_days=set(), streak={}, goal_met=False)
    assert first["state"] == "greeting" and "Я Юдзи" in first["text_ru"] and first["fact"]
    back = yuji.reaction(today=TODAY, study_days=_days(9), streak={"current": 0}, goal_met=False)
    assert "Рад тебя видеть" in back["text_ru"]


def test_all_texts_kind_and_facts_sourced():
    texts = []
    for days, cur, goal, mast in [(_days(0), 7, False, False), (_days(0), 1, False, True), (_days(0), 1, True, False),
                                  (_days(0), 1, False, False), (set(), 0, False, False), (_days(5), 0, False, False),
                                  (_days(1), 1, False, False)]:
        texts.append(yuji.reaction(today=TODAY, study_days=days, streak={"current": cur}, goal_met=goal,
                                   mastered_today=mast)["text_ru"])
    texts += [t for t, _ in yuji.FACTS]
    assert scan(texts) == []
    assert not any(re.search(r"\bты (\w+л)\b", t) for t in texts)     # no gendered past for the learner
    assert all(src for _, src in yuji.FACTS)
    assert len({yuji.fact_for(TODAY + timedelta(days=i))["text_ru"] for i in range(len(yuji.FACTS))}) == len(yuji.FACTS)


def test_badges_exist_and_are_cached():
    sw = (ROOT / "static" / "sw.js").read_text(encoding="utf-8")
    for state in yuji.STATES:
        svg = (ROOT / "static" / "yuji" / f"{state}.svg").read_text(encoding="utf-8")
        assert svg.startswith("<svg") and "aria-label" in svg
        assert f"/static/yuji/{state}.svg" in sw and f"'{state}'" in HTML
    assert (ROOT / "static" / "yuji-lingmate.png").exists()          # the original art stays


@pytest.fixture
def client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    import main
    importlib.reload(main)
    return TestClient(main.app), main


def test_lesson_flow_has_yuji(client):
    c, main = client
    main.store.save_settings("u1", {"user_id": "u1", "target_language": "es"})
    y = c.get("/api/lesson-flow/u1?language=es").json()["yuji"]
    assert y["state"] == "greeting" and y["fact"]["source"]
    c.post("/api/chat", json={"user_id": "u1", "message": "Perdona, ¿puedo?"})
    assert c.get("/api/lesson-flow/u1?language=es").json()["yuji"]["state"] == "encouraging"
