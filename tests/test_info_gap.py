"""Roadmap 4.4 slice 1: information-gap facts in the free scenarios."""
import importlib

from core import info_gap as ig
from core.scenarios import SCENARIOS, render


def test_templates():
    for sid, gaps in ig.GAPS.items():
        assert SCENARIOS[sid]["target_language"] == "es" and len(gaps) >= 2
        for g in gaps:
            assert "{v}" in g["fact"] and len(g["values"]) >= 2


def test_prepare_hides_values_and_varies_by_run():
    lesson = render("coffee_shop_es")
    find = ig.prepare(lesson, "coffee_shop_es", run=0)
    assert [f["id"] for f in find] == ["price", "milk"] and "1,80" not in str(find)
    assert "1,80 euros" in lesson["teacher_notes"] and "never volunteer" in lesson["teacher_notes"]
    again = render("coffee_shop_es")
    ig.prepare(again, "coffee_shop_es", run=1)
    assert again["gap"][0]["answer"] == "2,20"                    # a repeat has new facts
    assert ig.prepare(render("coffee_shop"), "coffee_shop") is None
    assert ig.questions(lesson) == [{"id": "price", "question_ru": "Сколько стоил заказ (в евро)?"},
                                    {"id": "milk", "question_ru": "Какое растительное молоко у них есть?"}]


def test_check_is_lenient_on_form_strict_on_value():
    lesson = render("hotel_checkin_es")
    ig.prepare(lesson, "hotel_checkin_es", run=1)            # room 305, breakfast 10:30
    r = ig.check(lesson, {"room": " 305 ", "breakfast": "a las 10.30"})
    assert r["found"] == 2
    r = ig.check(lesson, {"room": "350", "breakfast": ""})
    assert r["found"] == 0 and r["items"][0]["answer"] == "305"
    cafe = render("coffee_shop_es")
    ig.prepare(cafe, "coffee_shop_es", run=2)
    assert ig.check(cafe, {"price": "3,50 €", "milk": "De Avena"})["found"] == 2


def test_api(tmp_path, monkeypatch):
    monkeypatch.setenv("LINGMATE_DB_PATH", str(tmp_path / "api.db"))
    import main
    importlib.reload(main)
    from fastapi.testclient import TestClient

    class Svc:
        def lesson_turn(self, **kw):
            assert "INFORMATION GAP" in kw["lesson"]["teacher_notes"]
            return {"roleplay_reply": "Son 1,80.", "source": "gemini", "vocab": [], "should_finish": True,
                    "progress_note": "", "correction": None}

    client = TestClient(main.app)
    client.post("/api/setup", json={"user_id": "u", "target_language": "es", "level": "A2"})
    intro = client.post("/api/lesson/start", json={"user_id": "u", "scenario_id": "coffee_shop_es"}).json()
    assert [f["id"] for f in intro["find_out"]] == ["price", "milk"]
    main.llm = Svc()
    done = client.post("/api/lesson/message", json={"user_id": "u", "message": "¿Cuánto es?"}).json()
    assert [q["id"] for q in done["gap_questions"]] == ["price", "milk"]
    r = client.post("/api/lesson/gap-check", json={"user_id": "u", "answers": {"price": "1,80", "milk": "avena"}}).json()
    assert r["found"] == 1 and r["items"][1]["answer"] == "soja"
    assert client.post("/api/lesson/gap-check", json={"user_id": "nobody", "answers": {}}).status_code == 400
    # offline the role gives no facts → no questions
    class Offline:
        def lesson_turn(self, **kw):
            return {"roleplay_reply": "¡Hasta luego!", "source": "fallback", "vocab": [], "should_finish": True,
                    "progress_note": "", "correction": None}

    main.llm = Offline()
    client.post("/api/lesson/start", json={"user_id": "u", "scenario_id": "coffee_shop_es"})
    off = client.post("/api/lesson/message", json={"user_id": "u", "message": "Adiós."}).json()
    assert off["gap_questions"] == []
