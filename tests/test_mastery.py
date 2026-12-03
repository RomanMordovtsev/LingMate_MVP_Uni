"""C.4 slice 1: mastery on evidence from free production, scheduled like SRS cards; spiral review."""
import importlib
import os
import tempfile
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from core import mastery
from core.curriculum import get_unit
from core.roleplay import roleplay_for

BAR = "es-a2-en-el-bar"
NOW = datetime(2026, 12, 3, 20, 0)
TRIED = [{"step": "roleplay", "status": "tried"}]
DONE_STEPS = [{"step": s, "status": "done"} for s in ("input", "practice", "roleplay")]


def _unit():
    return get_unit("es", BAR)


def _use(ev, grammar, category=None, checked=True, now=NOW):
    return mastery.record_use(ev, _unit(), grammar, category, checked=checked, now=now, mode="roleplay")


def test_hits_by_unit_maps_targets_to_grammar_points():
    rps = {BAR: roleplay_for("es", BAR), "es-a2-ayer-en-el-taller": roleplay_for("es", "es-a2-ayer-en-el-taller")}
    hits = mastery.hits_by_unit("Hola, ¿me pones un café? Ayer dejé una mochila y vengo a recogerla", rps)
    assert hits[BAR] == ["poner_pedir"]
    assert set(hits["es-a2-ayer-en-el-taller"]) == {"indefinido_ayer", "dejar_traer_llevar"}
    assert mastery.hits_by_unit("Buenos días", rps) == {}


BOTH = ["poner_pedir", "tu_usted_servicio"]
DAY1, DAY4 = NOW + timedelta(days=1), NOW + timedelta(days=4)


def _spaced(ev, grammar=BOTH):
    """Three correct uses on spaced days: day 0, +1 (due), +4 (due after the 3-day interval)."""
    for t in (NOW, DAY1, DAY4):
        _use(ev, grammar, now=t)
    return ev


def test_record_use_clean_error_unchecked():
    ev = {}
    _use(ev, ["poner_pedir"], category="lexical")          # correction in the point's category → error
    _use(ev, ["poner_pedir"], category="spelling_accent")  # other category → the form itself was right
    _use(ev, ["tu_usted_servicio"], checked=False)         # offline fallback: no checker
    _use(ev, ["no_such_point"])
    rec = ev[BAR]
    assert rec["poner_pedir"]["error"] == 1 and rec["poner_pedir"]["clean"] == 1
    assert mastery.grammar_status(rec["poner_pedir"]) == "learning"
    assert mastery.grammar_status(rec["tu_usted_servicio"]) == "unchecked"
    assert "no_such_point" not in rec
    _use(ev, ["poner_pedir"], category="clitic")
    assert mastery.grammar_status(ev[BAR]["poner_pedir"]) == "error"
    assert ev[BAR]["poner_pedir"]["srs"]["lapses"] == 2
    assert mastery.grammar_status(None) == "not_yet"


def test_uses_are_scheduled_like_srs_cards():
    ev = {}
    for _ in range(5):                 # massed: many correct uses on one day = one step
        _use(ev, ["poner_pedir"])
    st = ev[BAR]["poner_pedir"]["srs"]
    assert ev[BAR]["poner_pedir"]["clean"] == 5 and st["reps"] == 1 and st["due"] == "2026-12-04"
    _use(ev, ["poner_pedir"], now=DAY1)
    assert ev[BAR]["poner_pedir"]["srs"]["reps"] == 2 and ev[BAR]["poner_pedir"]["srs"]["interval"] == 3
    _use(ev, ["poner_pedir"], now=NOW + timedelta(days=2))   # before due → no progress
    assert ev[BAR]["poner_pedir"]["srs"]["reps"] == 2
    _use(ev, ["poner_pedir"], now=DAY4)
    rec = ev[BAR]["poner_pedir"]
    assert rec["srs"]["reps"] == mastery.MASTERY_REPS and mastery.grammar_status(rec, DAY4.date()) == "strong"
    assert mastery.grammar_status(rec, DAY4.date() + timedelta(days=rec["srs"]["interval"])) == "due"


def test_steps_done_is_not_mastered():
    m = mastery.unit_mastery(_unit(), DONE_STEPS, {"outcome_reached": True}, None, [], None, NOW)
    assert m["status"] == "lesson_done" and not m["new"]
    assert any("сказать самому" in line for line in m["missing_ru"])
    # unchecked uses (offline) never count as correct
    ev = {}
    _use(ev, BOTH, checked=False)
    m = mastery.unit_mastery(_unit(), DONE_STEPS, {"outcome_reached": True}, ev[BAR], [], None, NOW)
    assert m["status"] == "lesson_done"
    # one correct day is not enough: the forms must come back on spaced days
    m = mastery.unit_mastery(_unit(), DONE_STEPS, {"outcome_reached": True}, _use({}, BOTH)[BAR], [], None, NOW)
    assert m["status"] == "lesson_done"
    assert any("1 из 3, следующий раз с завтра" in line for line in m["missing_ru"])


def test_mastered_needs_can_do_spaced_correct_forms_and_no_persistent_error():
    ev = _spaced({})
    no_task = mastery.unit_mastery(_unit(), TRIED, {"outcome_reached": False}, ev[BAR], [], None, DAY4)
    assert no_task["status"] == "in_progress" and "выполнить задачу ролевой игры" in no_task["missing_ru"]
    persistent = mastery.unit_mastery(_unit(), DONE_STEPS, {"outcome_reached": True}, ev[BAR], ["register"], None, DAY4)
    assert persistent["status"] == "lesson_done" and persistent["persistent"] == ["register"]
    assert any("регистр" in line for line in persistent["missing_ru"])
    ok = mastery.unit_mastery(_unit(), DONE_STEPS, {"outcome_reached": True}, ev[BAR], ["mood"], None, DAY4)
    assert ok["status"] == "mastered" and ok["new"] and ok["missing_ru"] == []


def test_review_follows_the_srs_schedule_and_relearn_after_an_error():
    ev = _spaced({})
    stamp = DAY4.isoformat()
    args = (_unit(), DONE_STEPS, {"outcome_reached": True})
    assert mastery.unit_mastery(*args, ev[BAR], [], stamp, DAY4)["status"] == "mastered"
    due = DAY4 + timedelta(days=ev[BAR]["poner_pedir"]["srs"]["interval"])
    m = mastery.unit_mastery(*args, ev[BAR], [], stamp, due)
    assert m["status"] == "review" and m["review_kind"] == "review" and "по интервалу" in m["review_ru"][0]
    _use(ev, BOTH, now=due)                                  # used correctly when due → next, longer interval
    assert mastery.unit_mastery(*args, ev[BAR], [], stamp, due)["status"] == "mastered"
    assert ev[BAR]["poner_pedir"]["srs"]["interval"] > 8
    _use(ev, ["poner_pedir"], category="clitic", now=due)   # forgotten → repeat the lesson
    m = mastery.unit_mastery(*args, ev[BAR], [], stamp, due)
    assert m["status"] == "review" and m["review_kind"] == "relearn" and "забылась" in m["review_ru"][0]
    _use(ev, ["poner_pedir"], now=due)                       # correct again, but relearning: interval restarts
    m = mastery.unit_mastery(*args, ev[BAR], [], stamp, due)
    assert m["review_kind"] == "review" and ev[BAR]["poner_pedir"]["srs"]["interval"] == 1
    assert mastery.unit_mastery(*args, ev[BAR], ["clitic"], stamp, DAY4)["review_kind"] == "relearn"


def test_overview_stamp_and_review_suggestion():
    units = [_unit(), get_unit("es", "es-a2-ayer-en-el-taller")]
    settings = {"roleplay": {BAR: {"outcome_reached": True}}}
    _spaced(settings.setdefault("free_use", {}).setdefault("es", {}))
    res = mastery.overview(units, {BAR: DONE_STEPS}, settings, "es", [], DAY4)
    assert res[BAR]["status"] == "mastered" and res["es-a2-ayer-en-el-taller"]["status"] == "not_started"
    assert mastery.stamp_new(settings, "es", res, DAY4) == [BAR]
    assert settings["mastery"]["es"][BAR]["mastered_at"].startswith("2026-12-07")
    res = mastery.overview(units, {BAR: DONE_STEPS}, settings, "es", [], DAY4)
    assert not res[BAR]["new"] and mastery.stamp_new(settings, "es", res, DAY4) == []
    assert mastery.review_suggestion(units, res) is None
    res = mastery.overview(units, {BAR: DONE_STEPS}, settings, "es", ["register"], DAY4)
    sug = mastery.review_suggestion(units, res)
    assert sug["unit"] == BAR and sug["kind"] == "relearn" and sug["reasons_ru"]


def test_lesson_done_with_an_error_suggests_repeating_the_lesson():
    units = [_unit()]
    settings = {"roleplay": {BAR: {"outcome_reached": True}}}
    _use(settings.setdefault("free_use", {}).setdefault("es", {}), ["poner_pedir"], category="lexical")
    res = mastery.overview(units, {BAR: DONE_STEPS}, settings, "es", [], NOW)
    assert res[BAR]["status"] == "lesson_done" and res[BAR]["review_kind"] == "relearn"
    assert mastery.review_suggestion(units, res)["kind"] == "relearn"


@pytest.fixture()
def client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    import main
    importlib.reload(main)
    return TestClient(main.app)


class _Clock(datetime):
    now_value = NOW

    @classmethod
    def now(cls, tz=None):
        return cls.now_value if tz is None else cls.now_value.replace(tzinfo=tz)


def test_api_roleplay_and_chat_feed_mastery(client, monkeypatch):
    import main
    monkeypatch.setattr(main, "datetime", _Clock)
    monkeypatch.setattr(_Clock, "now_value", NOW)
    store = main.store
    store.save_settings("u1", {"user_id": "u1", "target_language": "es", "level": "A2", "native_language": "ru"})
    reply = {"roleplay_reply": "Vale.", "should_finish": False, "vocab": [], "source": "gemini", "model": "fake",
             "progress_note": "", "correction": None}
    monkeypatch.setattr(main.llm, "lesson_turn", lambda **kw: dict(reply))
    base = "/api/curriculum/es/units/" + BAR + "/roleplay"
    client.post(base + "/start", json={"user_id": "u1"})
    r = client.post("/api/lesson/message", json={"user_id": "u1", "message": "¿Me pones un cortado?"}).json()
    assert r["mastered_new"] == []
    ev = store.get_settings("u1")["free_use"]["es"][BAR]
    assert ev["poner_pedir"]["clean"] == 1 and ev["poner_pedir"]["last_mode"] == "roleplay"
    assert list(store.get_settings("u1")["free_use"]["es"]) == [BAR]   # «pones» of other units not counted here
    reply["should_finish"] = True
    r = client.post("/api/lesson/message", json={"user_id": "u1", "message": "¿Me cobras, por favor?"}).json()
    assert r["roleplay_summary"]["outcome_reached"] and r["mastered_new"] == []   # one day is not enough
    # free chat counts too (Roman 2026-12-03); spaced days like SRS cards
    chat = {"correction": None}
    monkeypatch.setattr(main.llm, "free_talk", lambda **kw: {
        "reply": "¡Claro!", "source": "gemini", "model": "fake", "vocab": [], "correction": chat["correction"]})
    msg = {"user_id": "u1", "message": "En el bar siempre digo: ¿me pones un café? y luego ¿me cobras?"}
    _Clock.now_value = DAY1
    assert client.post("/api/chat", json=msg).json()["mastered_new"] == []
    _Clock.now_value = DAY4
    r = client.post("/api/chat", json=msg).json()
    assert r["mastered_new"] == [{"unit": BAR, "title_ru": get_unit("es", BAR).title_ru}]
    flow = client.get("/api/lesson-flow/u1?language=es").json()
    assert flow["mastery"][BAR]["status"] == "mastered" and flow["review_unit"] is None
    # an error in the point's category → the structure is forgotten → repeat the lesson
    chat["correction"] = {"original": "me pones", "corrected": "¿me pones…?", "error_category": "clitic",
                          "cf_type": "recast", "explanation": "…"}
    r = client.post("/api/chat", json={"user_id": "u1", "message": "Ayer en el bar dije me pones un vino"}).json()
    assert r["mastered_new"] == []
    flow = client.get("/api/lesson-flow/u1?language=es").json()
    assert flow["mastery"][BAR]["status"] == "review"
    assert flow["review_unit"]["unit"] == BAR and flow["review_unit"]["kind"] == "relearn"


def test_api_offline_uses_are_unchecked(client):
    import main
    main.llm.is_configured = lambda: False
    store = main.store
    store.save_settings("u2", {"user_id": "u2", "target_language": "es", "level": "A2"})
    client.post("/api/curriculum/es/units/" + BAR + "/roleplay/start", json={"user_id": "u2"})
    r = client.post("/api/lesson/message", json={"user_id": "u2", "message": "¿Me pones un café? ¿Me cobras? Gracias"}).json()
    assert r["should_finish"] and r["mastered_new"] == []
    flow = client.get("/api/lesson-flow/u2?language=es").json()
    m = flow["mastery"][BAR]
    assert m["status"] != "mastered" and {g["status"] for g in m["grammar"]} == {"unchecked"}


def test_missing_lines_distinguish_unchecked_from_not_used():
    ev = {}
    _use(ev, ["poner_pedir"], checked=False)
    assert mastery.unit_mastery(_unit(), [], None, ev[BAR], [], None, NOW)["status"] == "not_started"  # chat only
    m = mastery.unit_mastery(_unit(), TRIED, None, ev[BAR], [], None, NOW)
    assert m["status"] == "in_progress"
    assert any(line.startswith("сказал, но без ИИ") and "¿Me pones" in line for line in m["missing_ru"])
    assert any(line.startswith("сказать самому") and "tú или usted" in line for line in m["missing_ru"])
