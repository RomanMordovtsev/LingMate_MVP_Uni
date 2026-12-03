"""C.4 slice 1: mastery on evidence from free production, spiral review."""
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


def test_record_use_clean_error_unchecked():
    ev = {}
    _use(ev, ["poner_pedir"], category="lexical")          # correction in the point's category → error
    _use(ev, ["poner_pedir"], category="spelling_accent")  # other category → the form itself was right
    _use(ev, ["tu_usted_servicio"], checked=False)         # offline fallback: no checker
    _use(ev, ["no_such_point"])
    rec = ev[BAR]
    assert rec["poner_pedir"]["error"] == 1 and rec["poner_pedir"]["clean"] == 1
    assert mastery.grammar_status(rec["poner_pedir"]) == "correct"
    assert mastery.grammar_status(rec["tu_usted_servicio"]) == "unchecked"
    assert "no_such_point" not in rec
    _use(ev, ["poner_pedir"], category="clitic")
    assert mastery.grammar_status(ev[BAR]["poner_pedir"]) == "error"
    assert mastery.grammar_status(None) == "not_yet"


def test_steps_done_is_not_mastered():
    m = mastery.unit_mastery(_unit(), DONE_STEPS, {"outcome_reached": True}, None, [], None, NOW)
    assert m["status"] == "lesson_done" and not m["new"]
    assert any("сказать самому" in line for line in m["missing_ru"])
    # unchecked uses (offline) never count as correct
    ev = {}
    _use(ev, ["poner_pedir", "tu_usted_servicio"], checked=False)
    m = mastery.unit_mastery(_unit(), DONE_STEPS, {"outcome_reached": True}, ev[BAR], [], None, NOW)
    assert m["status"] == "lesson_done"


def test_mastered_needs_can_do_correct_forms_and_no_persistent_error():
    ev = {}
    _use(ev, ["poner_pedir", "tu_usted_servicio"])
    no_task = mastery.unit_mastery(_unit(), TRIED, {"outcome_reached": False}, ev[BAR], [], None, NOW)
    assert no_task["status"] == "in_progress" and "выполнить задачу ролевой игры" in no_task["missing_ru"]
    persistent = mastery.unit_mastery(_unit(), DONE_STEPS, {"outcome_reached": True}, ev[BAR], ["register"], None, NOW)
    assert persistent["status"] == "lesson_done" and persistent["persistent"] == ["register"]
    assert any("регистр" in line for line in persistent["missing_ru"])
    ok = mastery.unit_mastery(_unit(), DONE_STEPS, {"outcome_reached": True}, ev[BAR], ["mood"], None, NOW)
    assert ok["status"] == "mastered" and ok["new"] and ok["missing_ru"] == []


def test_spiral_review_after_a_slip_a_persistent_error_or_a_long_pause():
    ev = {}
    _use(ev, ["poner_pedir", "tu_usted_servicio"])
    stamp = NOW.isoformat()
    args = (_unit(), DONE_STEPS, {"outcome_reached": True})
    assert mastery.unit_mastery(*args, ev[BAR], [], stamp, NOW)["status"] == "mastered"
    later = NOW + timedelta(days=mastery.SPIRAL_DAYS + 1)
    stale = mastery.unit_mastery(*args, ev[BAR], [], stamp, later)
    assert stale["status"] == "review" and "давно" in stale["review_ru"][0] and not stale["new"]
    _use(ev, ["poner_pedir"], now=later)                     # a correct use clears the pause
    assert mastery.unit_mastery(*args, ev[BAR], [], stamp, later)["status"] == "mastered"
    _use(ev, ["poner_pedir"], category="clitic", now=later)  # the error comes back
    slip = mastery.unit_mastery(*args, ev[BAR], [], stamp, later)
    assert slip["status"] == "review" and "с ошибкой" in slip["review_ru"][0]
    assert mastery.unit_mastery(*args, {}, ["clitic"], stamp, NOW)["status"] == "review"


def test_overview_stamp_and_review_suggestion():
    units = [_unit(), get_unit("es", "es-a2-ayer-en-el-taller")]
    settings = {"roleplay": {BAR: {"outcome_reached": True}}}
    ev = settings.setdefault("free_use", {}).setdefault("es", {})
    _use(ev, ["poner_pedir", "tu_usted_servicio"])
    res = mastery.overview(units, {BAR: DONE_STEPS}, settings, "es", [], NOW)
    assert res[BAR]["status"] == "mastered" and res["es-a2-ayer-en-el-taller"]["status"] == "not_started"
    assert mastery.stamp_new(settings, "es", res, NOW) == [BAR]
    assert settings["mastery"]["es"][BAR]["mastered_at"].startswith("2026-12-03")
    res = mastery.overview(units, {BAR: DONE_STEPS}, settings, "es", [], NOW)
    assert not res[BAR]["new"] and mastery.stamp_new(settings, "es", res, NOW) == []
    assert mastery.review_suggestion(units, res) is None
    res = mastery.overview(units, {BAR: DONE_STEPS}, settings, "es", ["register"], NOW)
    sug = mastery.review_suggestion(units, res)
    assert sug["unit"] == BAR and sug["title_ru"] and sug["reasons_ru"]


@pytest.fixture()
def client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    import main
    importlib.reload(main)
    return TestClient(main.app)


def test_api_roleplay_and_chat_feed_mastery(client, monkeypatch):
    import main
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
    assert r["roleplay_summary"]["outcome_reached"]
    assert r["mastered_new"] == [{"unit": BAR, "title_ru": get_unit("es", BAR).title_ru}]
    flow = client.get("/api/lesson-flow/u1?language=es").json()
    assert flow["mastery"][BAR]["status"] == "mastered" and flow["review_unit"] is None
    # free chat is free production too; an error in the point's category → spiral review
    monkeypatch.setattr(main.llm, "free_talk", lambda **kw: {
        "reply": "¡Claro!", "source": "gemini", "model": "fake", "vocab": [],
        "correction": {"original": "me pones", "corrected": "¿me pones…?", "error_category": "clitic",
                       "cf_type": "recast", "explanation": "…"}})
    r = client.post("/api/chat", json={"user_id": "u1", "message": "Ayer en el bar dije me pones un vino"}).json()
    assert r["mastered_new"] == []
    flow = client.get("/api/lesson-flow/u1?language=es").json()
    assert flow["mastery"][BAR]["status"] == "review"
    assert flow["review_unit"]["unit"] == BAR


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
