"""Roadmap 4.1 slice 1: pre-task → task with outcome → post-task for the free scenarios."""
import importlib

from core import task_cycle as tc
from core.scenarios import SCENARIOS, render


def test_templates_cover_spanish_scenarios():
    for sid, sc in SCENARIOS.items():
        if sc["target_language"] == "es":
            assert sid in tc.TASKS and len(tc.TASKS[sid]["follow_up"]) >= 2
    milk = tc.TASKS["coffee_shop_es"]["follow_up"][0]["phrase"]
    assert "semidesnatada" in milk and "desnatada" in milk      # docs/feedback/2026-11-05 §6


def test_prepare_adds_outcome_and_follow_up():
    lesson = tc.prepare(render("coffee_shop_es"), "coffee_shop_es")
    assert "Task outcome" in lesson["teacher_notes"] and "semidesnatada" in lesson["teacher_notes"]
    assert lesson["said"] == [] and lesson["follow_up"]
    plain = tc.prepare(render("coffee_shop"), "coffee_shop")
    assert "outcome" not in plain and plain["said"] == []


def test_variants_and_summary():
    assert tc._variants("leche entera / semidesnatada / desnatada") == \
        ["leche entera", "leche semidesnatada", "leche desnatada"]
    assert tc._variants("¿Me pone...?") == ["me pone"]
    lesson = tc.prepare(render("coffee_shop_es"), "coffee_shop_es")
    lesson.update(scenario_id="coffee_shop_es", started_at="2026-12-24T10:00:00",
                  said=["Hola, ¿me pone un café con leche semidesnatada?", "Para llevar, gracias. ¿Me cobras?"])
    errors = [{"scenario_id": "coffee_shop_es", "created_at": "2026-12-24T10:01:00", "original": "un café con leche",
               "corrected": "un café con leche, por favor", "error_category": "register"},
              {"scenario_id": "coffee_shop_es", "created_at": "2026-12-20T10:01:00", "original": "old", "corrected": "x"},
              {"scenario_id": "hotel_checkin_es", "created_at": "2026-12-24T10:02:00", "original": "a", "corrected": "b"}]
    s = tc.summary(lesson, errors, finished=True)
    assert s["outcome_reached"] and s["turns"] == 2
    assert "¿Me pone...?" in s["used"] and "leche entera / semidesnatada / desnatada" in s["used"]
    assert "¿Me cobras?" in s["used"] and "¿Cuánto es?" in s["not_yet"]
    assert [c["original"] for c in s["corrections"]] == ["un café con leche"]   # this task only


def test_api_summary_on_finish(tmp_path, monkeypatch):
    monkeypatch.setenv("LINGMATE_DB_PATH", str(tmp_path / "api.db"))
    import main
    importlib.reload(main)
    from fastapi.testclient import TestClient

    class Svc:
        n = 0

        def lesson_turn(self, **kw):
            Svc.n += 1
            done = Svc.n >= 2
            return {"roleplay_reply": "Vale.", "source": "gemini", "vocab": [], "should_finish": done,
                    "progress_note": "",
                    "correction": None if done else {"original": "un cafe", "corrected": "un café",
                                                     "error_category": "spelling_accent", "diff": []}}

    client = TestClient(main.app)
    client.post("/api/setup", json={"user_id": "u", "target_language": "es", "level": "A2"})
    intro = client.post("/api/lesson/start", json={"user_id": "u", "scenario_id": "coffee_shop_es"}).json()
    assert intro["follow_up"][0]["phrase"].startswith("leche entera")
    main.llm = Svc()
    first = client.post("/api/lesson/message", json={"user_id": "u", "message": "¿Me pone un cafe?"}).json()
    assert "task_summary" not in first
    done = client.post("/api/lesson/message", json={"user_id": "u", "message": "Para llevar. ¿Me cobras?"}).json()
    t = done["task_summary"]
    assert t["turns"] == 2 and "¿Me cobras?" in t["used"]
    assert t["corrections"] == [{"original": "un cafe", "corrected": "un café", "category": "spelling_accent"}]
