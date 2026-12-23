"""Roadmap 2.2: day wrap-up — 1 highlight (effort / own production first) + 1 thing to remember."""
import importlib
import os
import re
import tempfile
from datetime import date, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from core import wrapup
from core.persona import scan

HTML = (Path(__file__).resolve().parent.parent / "static" / "index.html").read_text(encoding="utf-8")
TODAY = date(2026, 12, 23)


def _day(at):
    return datetime.fromisoformat(at).date() if at else None


def _wu(**kw):
    base = dict(today=TODAY, local_day=_day, steps_by_unit={}, unit_titles={"bar": "В баре"}, free_use={},
                grammar_labels={("bar", "me_pones"): "¿me pones…? для заказа"}, errors=[], reviews_today=0,
                messages_today=0, unit_chunks={"bar": ["¿Me pones un café?", "Para mí, una caña."]})
    base.update(kw)
    return wrapup.day_wrapup(**base)


def test_nothing_today_means_no_wrapup():
    old = {"bar": [{"step": "input", "status": "done", "at": "2026-12-20T10:00:00"}]}
    assert _wu(steps_by_unit=old) is None


def test_own_production_beats_steps_and_error_is_remembered():
    w = _wu(free_use={"bar": {"me_pones": {"last_clean_at": "2026-12-23T19:00:00"}}},
            steps_by_unit={"bar": [{"step": "practice", "status": "done", "at": "2026-12-23T18:00:00"}]},
            errors=[{"original": "No estoy en la línea.", "corrected": "No estoy en la cola.",
                     "explanation": "Очередь — la cola.", "created_at": "2026-12-23T19:05:00"},
                    {"original": "x", "corrected": "y", "created_at": "2026-12-22T19:05:00"}])
    assert "¿me pones…?" in w["highlight_ru"]
    assert w["remember"] == {"original": "No estoy en la línea.", "corrected": "No estoy en la cola.",
                             "explanation": "Очередь — la cola."}


def test_steps_then_reviews_then_messages_and_chunk_fallback():
    w = _wu(steps_by_unit={"bar": [{"step": "input", "status": "done", "at": "2026-12-23T10:00:00"},
                                   {"step": "practice", "status": "tried", "at": "2026-12-23T10:20:00"}]})
    assert "«Упражнения» в уроке «В баре»" in w["highlight_ru"] and "2" in w["highlight_ru"]
    assert w["remember"] == {"chunk": "¿Me pones un café?"}
    assert "3 карточки" in _wu(reviews_today=3)["highlight_ru"]
    m = _wu(messages_today=5)
    assert "5 сообщений" in m["highlight_ru"] and m["remember"] is None


def test_texts_are_kind_and_gender_neutral():
    texts = [_wu(free_use={"bar": {"me_pones": {"last_clean_at": "2026-12-23T19:00:00"}}})["highlight_ru"],
             _wu(steps_by_unit={"bar": [{"step": "roleplay", "status": "done", "at": "2026-12-23T10:00:00"}]})["highlight_ru"],
             _wu(reviews_today=1)["highlight_ru"], _wu(messages_today=21)["highlight_ru"]]
    assert scan(texts) == []
    assert not any(re.search(r"\b(сказал|прошёл|повторил|написал)\b", t) for t in texts)


@pytest.fixture
def client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    import main
    importlib.reload(main)
    return TestClient(main.app), main


def test_lesson_flow_has_wrapup(client):
    c, main = client
    main.store.save_settings("u1", {"user_id": "u1", "target_language": "es"})
    assert c.get("/api/lesson-flow/u1?language=es").json()["wrapup"] is None
    c.post("/api/chat", json={"user_id": "u1", "message": "Perdona, ¿puedo?"})
    wu = c.get("/api/lesson-flow/u1?language=es").json()["wrapup"]
    assert "1 сообщение" in wu["highlight_ru"]


def test_ui_renders_wrapup():
    assert "f.wrapup" in HTML and "Итог дня: " in HTML and "Запомнить фразу" in HTML
