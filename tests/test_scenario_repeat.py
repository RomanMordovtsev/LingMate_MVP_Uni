"""Roadmap 3.4 slice 1: scenario repeats days later with varied details."""
import importlib
from datetime import date, timedelta

from core import scenario_repeat as sr
from core.scenarios import SCENARIOS, render

D = date(2026, 12, 24)


def test_spacing_grows_and_same_day_counts_once():
    state = {}
    assert sr.record(state, "coffee_shop_es", D)["due"] == (D + timedelta(days=3)).isoformat()
    assert sr.record(state, "coffee_shop_es", D)["count"] == 1          # twice on one day = once
    d2 = D + timedelta(days=3)
    assert sr.record(state, "coffee_shop_es", d2)["due"] == (d2 + timedelta(days=7)).isoformat()
    for i in range(4):
        rec = sr.record(state, "coffee_shop_es", d2 + timedelta(days=10 * (i + 1)))
    assert rec["count"] == 6 and date.fromisoformat(rec["due"]) - date.fromisoformat(rec["last"]) == timedelta(days=30)


def test_variants_rotate_and_are_well_formed():
    assert sr.variant_for("coffee_shop_es", 0) is None
    seen = [sr.variant_for("coffee_shop_es", n)["detail_ru"] for n in range(1, 5)]
    assert len(set(seen[:3])) == 3 and seen[3] == seen[0]
    assert sr.variant_for("coffee_shop", 2) is None                        # no variants → plain repeat
    for sid, variants in sr.VARIANTS.items():
        assert sid in SCENARIOS and len(variants) >= 3
        for v in variants:
            assert v["detail_ru"] and v["situation"] and v["note"]
            assert not v["detail_ru"][0].isupper()                         # reads after «в этот раз»


def test_apply_adds_details_only_on_a_repeat():
    lesson = render("coffee_shop_es")
    assert sr.apply(lesson, "coffee_shop_es", {}) is None and "avena, pero" not in lesson["situation"]
    info = sr.apply(lesson, "coffee_shop_es", {"coffee_shop_es": {"count": 1}})
    assert info == {"count": 1, "detail_ru": sr.VARIANTS["coffee_shop_es"][0]["detail_ru"]}
    assert lesson["situation"].endswith(sr.VARIANTS["coffee_shop_es"][0]["situation"])
    assert "done this scenario 1 time(s)" in lesson["teacher_notes"] and "oat milk" in lesson["teacher_notes"]
    plain = render("coffee_shop")
    assert sr.apply(plain, "coffee_shop", {"coffee_shop": {"count": 2}}) == {"count": 2, "detail_ru": ""}


def test_due_filters_language_and_date_and_sorts():
    state = {"coffee_shop_es": {"count": 1, "due": "2026-12-20"}, "small_talk_es": {"count": 2, "due": "2026-12-23"},
             "hotel_checkin_es": {"count": 1, "due": "2026-12-30"}, "coffee_shop": {"count": 1, "due": "2026-12-01"},
             "gone": {"count": 1, "due": "2026-12-01"}}
    out = sr.due(state, SCENARIOS, "es", D)
    assert [x["scenario_id"] for x in out] == ["coffee_shop_es", "small_talk_es"]
    assert out[1]["detail_ru"] == sr.VARIANTS["small_talk_es"][1]["detail_ru"]


def test_api_finish_schedules_repeat_and_start_brings_details(tmp_path, monkeypatch):
    monkeypatch.setenv("LINGMATE_DB_PATH", str(tmp_path / "api.db"))
    import main
    importlib.reload(main)
    from fastapi.testclient import TestClient

    class Svc:
        def lesson_turn(self, **kw):
            return {"roleplay_reply": "¡Hasta luego!", "source": "gemini", "vocab": [], "correction": None,
                    "should_finish": True, "progress_note": ""}

    client = TestClient(main.app)
    client.post("/api/setup", json={"user_id": "u", "target_language": "es", "level": "A2"})
    first = client.post("/api/lesson/start", json={"user_id": "u", "scenario_id": "coffee_shop_es"}).json()
    assert first["repeat"] is None
    main.llm = Svc()
    done = client.post("/api/lesson/message", json={"user_id": "u", "message": "Gracias, adiós."}).json()
    assert done["repeat_next"]["count"] == 1
    assert client.get("/api/lesson-flow/u").json()["scenario_repeat"] is None     # due in 3 days

    settings = main.store.get_settings("u")
    settings["scenario_reps"]["coffee_shop_es"]["due"] = "2000-01-01"
    main.store.save_settings("u", settings)
    flow = client.get("/api/lesson-flow/u").json()["scenario_repeat"]
    assert flow["scenario_id"] == "coffee_shop_es" and flow["title"].startswith("Cafetería en")
    again = client.post("/api/lesson/start", json={"user_id": "u", "scenario_id": "coffee_shop_es"}).json()
    assert again["repeat"]["count"] == 1 and "овсяном" in again["repeat"]["detail_ru"]
    assert "avena" in main.store.get_active_lesson("u")["situation"]
