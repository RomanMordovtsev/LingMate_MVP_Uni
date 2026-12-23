"""Role-play hand-off of a lesson (roadmap C.3 slice 3)."""
import importlib
import os
import tempfile

import pytest
import yaml
from fastapi.testclient import TestClient

from core.curriculum import curriculum, get_unit
from core.roleplay import (RoleplayError, RoleplaySet, build_lesson, focus_tip, public_intro,
                           roleplay_for, summarize, targets_in, track, validate_set)

UNIT_IDS = [u.id for u in curriculum("es")]


@pytest.mark.parametrize("unit_id", UNIT_IDS)
def test_every_unit_has_a_valid_roleplay(unit_id):
    unit, rp = get_unit("es", unit_id), roleplay_for("es", unit_id)
    assert rp is not None, f"{unit_id}: no role-play"
    assert {t.grammar for t in rp.targets} == {g.id for g in unit.grammar}
    assert set(rp.chunks) <= {c.es for c in unit.chunks}
    assert rp.bot_knows and rp.outcome and rp.opening


def _raw():
    return yaml.safe_load(open("curriculum/es/roleplay/es-a2-en-el-bar.yaml", encoding="utf-8"))


def test_validation_rejects_bad_sets():
    unit = get_unit("es", "es-a2-en-el-bar")
    raw = _raw()
    bad = dict(raw, targets=[t for t in raw["targets"] if t["grammar"] != "tu_usted_servicio"] * 2)
    with pytest.raises(RoleplayError, match="without a target|duplicate"):
        validate_set(RoleplaySet.model_validate(bad), unit)
    bad = dict(raw, chunks=raw["chunks"][:2] + ["Una caña, por favor."])
    with pytest.raises(RoleplayError, match="not in the unit"):
        validate_set(RoleplaySet.model_validate(bad), unit)
    t = dict(raw["targets"][0], patterns=["Me Pones"])
    with pytest.raises(RoleplayError, match="lower case"):
        validate_set(RoleplaySet.model_validate(dict(raw, targets=[t, raw["targets"][1]])), unit)
    t = dict(raw["targets"][0], patterns=["xyz nunca"])
    with pytest.raises(RoleplayError, match="never matched"):
        validate_set(RoleplaySet.model_validate(dict(raw, targets=[t, raw["targets"][1]])), unit)
    with pytest.raises(ValueError):
        RoleplaySet.model_validate(dict(raw, address="vos"))


def test_targets_match_whole_words_ignoring_accents_case_punctuation():
    rp = roleplay_for("es", "es-a2-en-el-bar")
    assert targets_in("¡Hola! ¿ME PÓNES un cortado?", rp.targets) == ["me_pones"]
    assert targets_in("Póngame un café, por favor", rp.targets) == ["me_pones"]
    assert targets_in("¿Tenéis leche de avena?", rp.targets) == ["tu_camarero"]
    assert targets_in("Quiero un café", rp.targets) == []
    assert targets_in("contenéis", rp.targets) == []          # not a substring hit inside a word
    rp7 = roleplay_for("es", "es-b1-buenos-deseos")
    assert targets_in("Ojala que te vaya bien en el examen", rp7.targets) == ["que_subj", "espero_que"]
    # Roman's real "incluso si haga" case would not count as "espero que"
    assert targets_in("incluso si haga frío", rp7.targets) == []


def test_focus_tip_follows_the_learners_errors():
    unit = get_unit("es", "es-a2-en-el-bar")
    assert focus_tip(unit)["grammar"] == "poner_pedir" and focus_tip(unit)["from_errors"] is False
    from datetime import datetime
    now = datetime.now().isoformat(timespec="seconds")
    errs = [{"error_category": "register", "created_at": now, "target_language": "es-ES",
             "original": "Quiero una Coca-Cola", "corrected": "¿Me pones una Coca-Cola?"}] * 3 \
        + [{"error_category": "lexical", "created_at": now}]
    tip = focus_tip(unit, errs)
    assert tip["grammar"] == "tu_usted_servicio" and tip["from_errors"] is True and tip["tip_ru"]
    assert tip["category"] == "register" and tip["example"]["corrected"] == "¿Me pones una Coca-Cola?"
    assert "3 раза" in tip["reason_ru"]
    # errors made while learning another language do not pick the tip
    other = [{**e, "target_language": "it"} for e in errs]
    assert focus_tip(unit, other)["from_errors"] is False
    # and the model is told to prompt self-repair on that category
    lesson = build_lesson(roleplay_for("es", unit.id), unit, {}, errs)
    assert "prompt them to fix it themselves" in lesson["teacher_notes"]
    assert "prompt them to fix it" not in build_lesson(roleplay_for("es", unit.id), unit, {})["teacher_notes"]


def test_build_lesson_uses_the_learners_city_and_hides_the_gap():
    unit, rp = get_unit("es", "es-a2-tramites"), roleplay_for("es", "es-a2-tramites")
    lesson = build_lesson(rp, unit, {"city": "Vitoria-Gasteiz"})
    assert "Vitoria-Gasteiz" in lesson["situation"] and "{city}" not in lesson["situation"]
    assert "una ciudad de España" in build_lesson(rp, unit, {})["situation"]
    assert lesson["scenario_id"] == "unit:es-a2-tramites"
    assert all(f in lesson["teacher_notes"] for f in rp.bot_knows)
    assert "usted" in lesson["teacher_notes"]
    intro = public_intro(lesson)
    assert "teacher_notes" not in intro and "outcome" not in intro
    assert len(intro["key_phrases"]) == len(rp.chunks) and all(k["meaning"] for k in intro["key_phrases"])


def test_track_and_summary():
    unit, rp = get_unit("es", "es-a2-en-casa"), roleplay_for("es", "es-a2-en-casa")
    lesson = build_lesson(rp, unit)
    assert track(lesson, "Hola, la calefacción no funciona") == ["genero"]
    assert track(lesson, "La calefacción no funciona en mi habitación") == []
    assert track(lesson, "¿Puedo quitar la caldera?") == ["poner_quitar"]
    s = summarize(lesson, finished=True)
    assert s["turns"] == 3 and s["status"] == "roleplayed" and not s["not_yet"]
    s = summarize(build_lesson(rp, unit), finished=False)
    assert s["status"] == "tried" and len(s["not_yet"]) == 2


@pytest.fixture()
def client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    import main
    importlib.reload(main)
    return TestClient(main.app)


def test_api_flow_offline(client):
    """No model configured: the unit role-play stays in Spanish and closes on «gracias»."""
    import main
    main.llm.is_configured = lambda: False
    store = main.store
    base = "/api/curriculum/es/units/es-a2-en-el-bar/roleplay"
    assert client.post(base + "/start", json={"user_id": "u1"}).status_code == 400   # no settings yet
    store.save_settings("u1", {"user_id": "u1", "target_language": "es", "level": "A2", "city": "Bilbao",
                               "native_language": "ru"})
    intro = client.post(base + "/start", json={"user_id": "u1"}).json()
    assert intro["scenario_id"] == "unit:es-a2-en-el-bar" and "Bilbao" in intro["situation"]
    assert intro["form_tip"]["tip_ru"] and intro["targets"] and intro["learner_role_ru"]
    assert client.get("/api/curriculum/es").json()["roleplay"] == UNIT_IDS
    r = client.post("/api/lesson/message", json={"user_id": "u1", "message": "Hola, ¿me pones un cortado?"}).json()
    assert r["roleplay_reply"].startswith("Vale") and r["targets_new"] == ["me_pones"]
    assert r["should_finish"] is False and "roleplay_summary" not in r
    # leaving early stores «tried»
    s = client.post(base + "/finish", json={"user_id": "u1"}).json()
    assert s["status"] == "tried"
    assert client.get("/api/practice/u1").json()["roleplay"]["es-a2-en-el-bar"]["status"] == "tried"
    r = client.post("/api/lesson/message", json={"user_id": "u1", "message": "¿Me cobras? Gracias"}).json()
    assert r["should_finish"] is True
    summ = r["roleplay_summary"]
    assert summ["status"] == "roleplayed" and {t["id"] for t in summ["used"]} == {"me_pones", "tu_camarero"}
    st = store.get_settings("u1")
    assert st["roleplay"]["es-a2-en-el-bar"]["outcome_reached"] is True and st["city"] == "Bilbao"
    # a later early exit never overwrites the reached outcome
    client.post(base + "/finish", json={"user_id": "u1"})
    assert store.get_settings("u1")["roleplay"]["es-a2-en-el-bar"]["status"] == "roleplayed"
    # finish for another unit / without an active unit lesson
    assert client.post("/api/curriculum/es/units/es-a2-tramites/roleplay/finish",
                       json={"user_id": "u1"}).status_code == 400
    assert client.post("/api/curriculum/es/units/es-a2-no-such/roleplay/start",
                       json={"user_id": "u1"}).status_code == 404


def test_api_uses_the_model_reply_and_logs_errors(client, monkeypatch):
    import main
    store = main.store
    store.save_settings("u2", {"user_id": "u2", "target_language": "es", "level": "A2"})
    client.post("/api/curriculum/es/units/es-b1-buenos-deseos/roleplay/start", json={"user_id": "u2"})
    seen = {}

    def fake_turn(*, settings, lesson, history, message, **_):
        seen["lesson"] = lesson
        return {"roleplay_reply": "¡Gracias! Igualmente.", "should_finish": False, "vocab": [], "source": "gemini",
                "model": "fake", "progress_note": "",
                "correction": {"original": "incluso si haga", "corrected": "aunque haga",
                               "error_category": "mood", "cf_type": "recast", "is_transfer": True,
                               "transfer_source": "en", "explanation": "…"}}

    monkeypatch.setattr(main.llm, "lesson_turn", fake_turn)
    r = client.post("/api/lesson/message", json={"user_id": "u2", "message": "¡Que aproveche! Voy incluso si haga frío"}).json()
    assert r["targets_new"] == ["que_subj"]
    assert "compañera" in seen["lesson"]["teacher_notes"] and seen["lesson"]["outcome"]
    errs = store.get_errors("u2")
    assert errs and errs[0]["scenario_id"] == "unit:es-b1-buenos-deseos" and errs[0]["mode"] == "lesson"
