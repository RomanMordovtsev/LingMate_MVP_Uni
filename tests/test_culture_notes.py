"""Roadmap 4.9: intercultural note + one reflection question in units and Spanish scenarios."""
import importlib
import os
import re
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from core.curriculum import curriculum
from core.persona import scan
from core.scenarios import SCENARIOS

HTML = (Path(__file__).resolve().parent.parent / "static" / "index.html").read_text(encoding="utf-8")


def test_every_spanish_unit_and_scenario_has_note_and_question():
    texts = []
    for u in curriculum("es"):
        assert u.culture_ru and "?" in u.reflection_ru, u.id
        texts.append(u.reflection_ru)
    for sid, sc in SCENARIOS.items():
        if sc["target_language"] == "es":
            assert sc["culture_ru"] and "?" in sc["reflection_ru"], sid
            texts.append(sc["reflection_ru"])
    assert scan(texts) == []
    assert not any(re.search(r"\b(\w+л ли ты|ты \w+л)\b", t) for t in texts)   # gender-neutral questions


@pytest.fixture
def client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    import main
    importlib.reload(main)
    return TestClient(main.app), main


def test_api_returns_them(client):
    c, main = client
    main.store.save_settings("u1", {"user_id": "u1", "target_language": "es", "native_language": "ru", "level": "A2"})
    r = c.post("/api/lesson/start", json={"user_id": "u1", "scenario_id": "small_talk_es"}).json()
    assert "dos besos" in r["culture_ru"] and r["reflection_ru"]
    inp = c.get("/api/curriculum/es/units/es-a2-en-el-bar/input?user_id=u1").json()
    assert "Me pones" in inp["culture_ru"] and inp["reflection_ru"]


def test_ui_shows_the_box():
    assert "function cultureBox" in HTML and HTML.count("cultureBox(") >= 3
