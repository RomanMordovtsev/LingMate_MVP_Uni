"""Input + noticing step of a lesson (roadmap C.3 slice 2)."""
import os
import tempfile

import pytest
import yaml
from fastapi.testclient import TestClient

from core.curriculum import curriculum, get_unit
from core.lesson_input import (InputError, InputSet, check, chunks_used, grammar_cards, input_for,
                               public, summarize, validate_set)

UNIT_IDS = [u.id for u in curriculum("es")]


@pytest.mark.parametrize("unit_id", UNIT_IDS)
def test_every_unit_has_a_valid_dialogue(unit_id):
    unit = get_unit("es", unit_id)
    inp = input_for("es", unit_id)
    assert inp is not None, f"{unit_id}: no dialogue"
    # every grammar point is highlighted, meaning question first, ≥ 2 of the unit's chunks used
    assert {n.grammar for l in inp.lines for n in l.notice} == {g.id for g in unit.grammar}
    assert inp.questions[0].focus == "meaning"
    assert {q.grammar for q in inp.questions if q.focus == "form"} <= {g.id for g in unit.grammar}
    assert len(chunks_used(inp, unit)) >= 2


@pytest.mark.parametrize("unit_id", UNIT_IDS)
def test_public_view_has_no_answer_key_and_parts_rebuild_the_line(unit_id):
    unit, inp = get_unit("es", unit_id), input_for("es", unit_id)
    data = public(inp, unit)
    assert all(set(q) == {"id", "focus", "grammar", "question_ru", "options"} for q in data["questions"])
    for line in data["lines"]:
        assert "".join(p["text"] for p in line["parts"]) == line["text"]
    highlighted = [p for l in data["lines"] for p in l["parts"] if "grammar" in p]
    assert len(highlighted) == sum(len(l.notice) for l in inp.lines)


def _base():
    unit = get_unit("es", "es-a2-en-el-bar")
    raw = yaml.safe_load(open("curriculum/es/input/es-a2-en-el-bar.yaml", encoding="utf-8"))
    return unit, raw


def test_validation_rejects_bad_sets():
    unit, raw = _base()
    bad = dict(raw, lines=[l for l in raw["lines"] if all(n["grammar"] != "tu_usted_servicio" for n in l.get("notice", []))])
    with pytest.raises(InputError, match="never highlighted"):
        validate_set(InputSet.model_validate(bad), unit)
    bad = dict(raw, questions=list(reversed(raw["questions"])))
    with pytest.raises(InputError, match="meaning"):
        validate_set(InputSet.model_validate(bad), unit)
    bad = dict(raw, transfer={"poner_pedir": ["ru_es.no_such_rule"]})
    with pytest.raises(InputError, match="unknown transfer"):
        validate_set(InputSet.model_validate(bad), unit)
    with pytest.raises(ValueError, match="not in the line"):
        InputSet.model_validate(dict(raw, lines=[dict(raw["lines"][0], notice=[{"text": "xyz", "grammar": "poner_pedir"}])] + raw["lines"][1:]))
    with pytest.raises(ValueError, match="overlap"):
        InputSet.model_validate(dict(raw, lines=[dict(raw["lines"][1], notice=[
            {"text": "Me pones", "grammar": "poner_pedir"}, {"text": "pones un", "grammar": "poner_pedir"}])] + raw["lines"][1:]))
    q = dict(raw["questions"][0], answer="не из списка")
    with pytest.raises(ValueError, match="answer"):
        InputSet.model_validate(dict(raw, questions=[q] + raw["questions"][1:]))


def test_transfer_cards_follow_the_learner_repertoire():
    unit, inp = get_unit("es", "es-a2-como-esta"), input_for("es", "es-a2-como-esta")
    ru_only = {c["id"]: c for c in grammar_cards(inp, unit, {"languages": [{"code": "ru", "level": "L1"}]})}
    assert [t["rule_id"] for t in ru_only["ser_estar_estado"]["transfer"]] == ["ru_es.ser_estar"]
    full = {"target_language": "es", "languages": [{"code": "ru", "level": "L1"}, {"code": "en", "level": "C1"},
                                                    {"code": "it", "level": "A1"}, {"code": "es", "level": "A2"}]}
    cards = {c["id"]: c for c in grammar_cards(inp, unit, full)}
    assert [t["source"] for t in cards["ser_estar_estado"]["transfer"]] == ["ru", "en", "it"]
    assert all(t["note"] for t in cards["ser_estar_estado"]["transfer"])
    assert cards["ser_estar_estado"]["tip_ru"] == unit.grammar[0].tip_ru
    # no profile → L1 Russian by default
    assert grammar_cards(inp, unit)[0]["transfer"][0]["source"] == "ru"


def test_check_and_summary():
    inp = input_for("es", "es-a2-en-el-bar")
    meaning, form = inp.questions[0], inp.questions[1]
    ok = check(meaning, meaning.answer)
    assert ok["correct"] and ok["note_ru"] is None and ok["explain_ru"]
    wrong = check(meaning, "Кофе с овсяным молоком")
    assert not wrong["correct"] and wrong["answer"] == meaning.answer and wrong["note_ru"]
    assert check(form, None)["correct"] is False
    s = summarize(inp, [{"question_id": meaning.id, "correct": True}, {"question_id": form.id, "correct": False},
                        {"question_id": "nope", "correct": True}])
    assert (s["answered"], s["meaning_ok"], s["form_right"], s["form_total"]) == (2, True, 0, 2)
    assert s["status"] == "listened"


@pytest.fixture()
def client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    import importlib
    import main
    importlib.reload(main)
    return TestClient(main.app)


def test_api_flow(client):
    from main import store
    store.save_settings("u1", {"user_id": "u1", "target_language": "es", "level": "A2",
                               "languages": [{"code": "ru", "level": "L1"}, {"code": "it", "level": "A1"}]})
    base = "/api/curriculum/es/units/es-b1-buenos-deseos/input"
    data = client.get(base, params={"user_id": "u1"}).json()
    assert data["lines"] and data["setting_ru"] and data["variant"] == "es-ES"
    sources = {t["source"] for c in data["grammar"] for t in c["transfer"]}
    assert sources == {"ru", "it"}
    q = data["questions"][0]
    r = client.post(base + "/check", json={"question_id": q["id"], "choice": q["options"][0]}).json()
    assert set(r) >= {"correct", "answer", "explain_ru"}
    assert client.post(base + "/check", json={"question_id": "nope"}).status_code == 404
    s = client.post(base + "/finish", json={"user_id": "u1", "results": [{"question_id": q["id"], "correct": True}]}).json()
    assert s["meaning_ok"] is True
    progress = client.get("/api/practice/u1").json()
    assert progress["input"]["es-b1-buenos-deseos"]["status"] == "listened"
    st = store.get_settings("u1")
    assert st["level"] == "A2" and st["languages"][1]["code"] == "it"   # other settings kept
    assert client.get("/api/curriculum/es").json()["input"] == UNIT_IDS
    assert client.get("/api/curriculum/es/units/es-a2-no-such/input").status_code == 404
    # comprehension answers never reach the error log
    assert store.get_errors("u1") == []


def test_shared_contrast_is_shown_once():
    """es-b1-estaba-cuando links ru_es.aspect to all three grammar points: one card, not three."""
    unit = get_unit("es", "es-b1-estaba-cuando")
    cards = grammar_cards(input_for("es", unit.id), unit, {"native_language": "ru", "target_language": "es"})
    ids = [t["rule_id"] for c in cards for t in c["transfer"]]
    assert ids.count("ru_es.aspect") == 1 and len(ids) == len(set(ids))
