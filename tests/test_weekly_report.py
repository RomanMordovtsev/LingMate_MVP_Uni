"""Roadmap 5.2: weekly report + reflection prompt."""
import importlib
import os
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from core import weekly_report as wr
from core.persona import scan

HTML = (Path(__file__).resolve().parent.parent / "static" / "index.html").read_text(encoding="utf-8")
WED = date(2026, 12, 23)


def _day(at):
    return datetime.fromisoformat(at).date() if at else None


def test_build_counts_this_week_and_compares_errors():
    rep = wr.build(
        today=WED, local_day=_day, study_days={date(2026, 12, 21), date(2026, 12, 23), date(2026, 12, 18)},
        steps_by_unit={"bar": [{"step": "input", "status": "done", "minutes": 8, "at": "2026-12-21T10:00:00"},
                               {"step": "practice", "status": "done", "minutes": 6, "at": "2026-12-15T10:00:00"}]},
        unit_titles={"bar": "В баре"}, review_log={"2026-12-22": 6, "2026-12-14": 9},
        minutes_for_reviews=lambda n: n, srs_states={"a": {"interval": 9}, "b": {"interval": 3},
                                                     "c": {"interval": 20, "suspended": "x"}},
        errors=[{"error_category": "lexical", "created_at": "2026-12-22T10:00:00"},
                {"error_category": "lexical", "created_at": "2026-12-16T10:00:00"},
                {"error_category": "gender", "created_at": "2026-12-15T10:00:00"}],
        category_ru={"lexical": "слова", "gender": "род"},
        roleplay={"bar": {"outcome_reached": True, "at": "2026-12-23T09:00:00"}},
        plan_snapshot={"sessions_per_week": 5}, reflection=None)
    assert rep["week_start"] == "2026-12-21" and rep["week_end"] == "2026-12-27"
    assert rep["study_days"] == 2 and rep["reviews"] == 6 and rep["minutes"] == 14
    assert [s["step"] for s in rep["steps"]] == ["input"] and rep["tasks_done"][0]["unit"] == "bar"
    assert rep["phrases_holding"] == 1
    assert rep["errors"][0] == {"category": "lexical", "category_ru": "слова", "this_week": 1, "last_week": 1}
    assert rep["plan"] == {"planned_sessions": 5, "study_days": 2}
    assert scan(list(rep["questions"].values())) == []


def test_save_reflection_validates_the_week():
    s = {}
    rec = wr.save_reflection(s, "es", "2026-12-21", " subjuntivo ", "x" * 900)
    assert rec["hard"] == "subjuntivo" and len(rec["next"]) == wr.MAX_ANSWER
    assert s["reflection"]["es"]["2026-12-21"]["hard"] == "subjuntivo"
    with pytest.raises(ValueError):
        wr.save_reflection(s, "es", "2026-12-23", "", "")      # a Wednesday


@pytest.fixture
def client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    import main
    importlib.reload(main)
    return TestClient(main.app), main


def test_api_report_and_reflection(client):
    c, main = client
    main.store.save_settings("u1", {"user_id": "u1", "target_language": "es"})
    c.post("/api/chat", json={"user_id": "u1", "message": "No estoy en la línea."})
    w = c.get("/api/weekly/u1?language=es").json()
    today = datetime.now(timezone.utc).date()
    assert w["week_start"] == (today - timedelta(days=today.weekday())).isoformat() and w["study_days"] == 1
    assert c.post("/api/weekly/u1/reflection", json={"week_start": "2026-12-23"}).status_code == 400
    ok = c.post("/api/weekly/u1/reflection", json={"language": "es", "week_start": w["week_start"],
                                                   "hard": "ser y estar", "next": "más roleplay"}).json()
    assert ok["ok"] and c.get("/api/weekly/u1?language=es").json()["reflection"]["hard"] == "ser y estar"


def test_ui_has_weekly():
    assert "renderWeekly(box)" in HTML and "function fillWeekly" in HTML
