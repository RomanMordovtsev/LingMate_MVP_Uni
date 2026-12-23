"""Roadmap 4.2 slice 1: scenarios use the learner's city (docs/feedback/2026-11-05 §7)."""
import importlib
import os
import tempfile

import pytest
from fastapi.testclient import TestClient

from core import scenarios as sc

ROMAN = {"target_language": "es", "city": "Vitoria-Gasteiz", "country": "Spain"}


def test_no_placeholder_left_and_defaults():
    for item in sc.render_all(None):
        assert "{city}" not in item["title"] + item["situation"], item["id"]
    assert sc.render("coffee_shop_es")["title"] == "Cafetería en Madrid"
    assert "{city}" in sc.SCENARIOS["coffee_shop_es"]["title"]          # the template is not mutated


def test_learner_city_when_it_fits_the_language():
    assert sc.render("coffee_shop_es", ROMAN)["title"] == "Cafetería en Vitoria-Gasteiz"
    assert "Vitoria-Gasteiz" in sc.render("hotel_checkin_es", ROMAN)["situation"]
    # learning Italian while living in Spain → keep Rome
    assert sc.render("coffee_shop_it", {**ROMAN, "target_language": "it"})["title"] == "Bar a Roma"
    # Spanish learner in Russia → Madrid; unknown country → own city
    assert sc.learner_city("es", {**ROMAN, "country": "Russia"}) is None
    assert sc.learner_city("es", {"target_language": "es", "city": "Bilbao"}) == "Bilbao"


@pytest.fixture
def client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    import main
    importlib.reload(main)
    return TestClient(main.app), main


def test_api_list_and_lesson_use_the_city(client):
    c, main = client
    main.store.save_settings("u1", {"user_id": "u1", "native_language": "ru", "level": "A2", **ROMAN})
    titles = {s["id"]: s["title"] for s in c.get("/api/scenarios/u1").json()["scenarios"]}
    assert titles["coffee_shop_es"] == "Cafetería en Vitoria-Gasteiz" and titles["coffee_shop"] == "Coffee shop in London"
    assert c.get("/api/status").json()["scenarios"][0]["title"] == "Coffee shop in London"
    r = c.post("/api/lesson/start", json={"user_id": "u1", "scenario_id": "coffee_shop_es"}).json()
    assert r["title"] == "Cafetería en Vitoria-Gasteiz"
    assert "Vitoria-Gasteiz" in main.store.get_active_lesson("u1")["situation"]
