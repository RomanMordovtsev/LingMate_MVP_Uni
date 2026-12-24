"""Recall ladder for lesson chunks: choose → first letters → from memory (roadmap 3.11 slice 1)."""
import importlib
import os
import tempfile
from datetime import date

import pytest
from fastapi.testclient import TestClient

from core import practice, srs
from core.curriculum import get_unit

DAY = date(2026, 12, 3)
UNIT = get_unit("es", "es-a2-en-el-bar")
PS = practice.practice_for("es", UNIT.id)


def _cards():
    return srs.unit_cards(UNIT, PS, {"input": {UNIT.id: {"at": "2026-12-02T10:00:00+00:00"}}})


def test_first_letters_keep_punctuation():
    assert srs.first_letters("¿Me pones una caña?") == "¿M… p… u… c…?"
    assert srs.first_letters("Con hielo, por favor.") == "C… h…, p… f…."


def test_new_chunk_starts_with_a_choice_among_the_units_chunks():
    card = _cards()[0]
    s = srs.staged(card, None)
    assert s["stage"] == "choose" and card["answer"] in s["options"] and len(s["options"]) == 3
    assert all(o in {c.es for c in UNIT.chunks} for o in s["options"])
    assert srs.staged(card, None)["options"] == s["options"]          # fixed order per card
    pub = srs.public(s)
    assert "answer" not in pub and pub["options"] == s["options"] and pub["stage_ru"].startswith("шаг 1")
    assert srs.check(s, card["answer"])["grade"] == "good"
    wrong = next(o for o in s["options"] if o != card["answer"])
    r = srs.check(s, wrong)
    assert (r["result"], r["grade"]) == ("wrong", "again") and "diff" not in r


def test_hint_and_recall_steps():
    card = _cards()[0]
    h = srs.staged(card, {"stage": "hint", "reps": 1})
    assert h["hint"] == srs.first_letters(card["answer"]) and "options" not in h
    assert srs.public(h)["hint"] == h["hint"]
    r = srs.staged(card, {"stage": "recall", "reps": 2})
    assert "hint" not in r and "options" not in r


def test_legacy_state_without_stage_stays_at_recall_and_other_kinds_have_no_ladder():
    card = _cards()[0]
    assert srs.stage_of(card, {"reps": 3, "interval": 8}) == "recall"
    assert srs.stage_of({"kind": "error"}, None) is None
    assert srs.staged({"kind": "error", "id": "e"}, None) == {"kind": "error", "id": "e"}


def test_a_unit_chunk_with_no_siblings_starts_with_the_hint():
    card = {"id": "chunk:x:1", "kind": "chunk", "answer": "Hola", "siblings": []}
    assert srs.staged(card, None)["stage"] == "hint"


def test_advance_up_and_down_and_notes():
    assert srs.advance({}, "choose", "good")["stage"] == "meaning"
    assert srs.advance({}, "meaning", "good")["stage"] == "hint"
    assert srs.advance({}, "hint", "hard")["stage"] == "recall"
    assert srs.advance({}, "recall", "good")["stage"] == "recall"
    assert srs.advance({}, "recall", "again")["stage"] == "hint"
    assert srs.advance({}, "choose", "again")["stage"] == "choose"
    assert srs.advance({"x": 1}, None, "good") == {"x": 1}
    assert "что она значит" in srs.stage_note("choose", "meaning")
    assert "первыми буквами" in srs.stage_note("meaning", "hint")
    assert "выученной" in srs.stage_note("hint", "recall")
    assert srs.stage_note("recall", "recall") is None and srs.stage_note(None, None) is None


def test_known_only_at_recall():
    assert srs.is_known({"interval": 9})                          # legacy card
    assert srs.is_known({"interval": 9, "stage": "recall"})
    assert not srs.is_known({"interval": 9, "stage": "hint"})
    assert not srs.is_known({"interval": 3, "stage": "recall"})
    assert not srs.is_known({"interval": 9, "suspended": "2026-12-01"})


@pytest.fixture
def client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    import main
    importlib.reload(main)
    return TestClient(main.app), main


def test_api_climbs_the_ladder(client):
    c, main = client
    main.store.save_settings("u1", {"user_id": "u1", "target_language": "es",
                                    "input": {UNIT.id: {"at": "2026-11-01T10:00:00+00:00"}}})
    q = c.get("/api/srs/u1?language=es&limit=50").json()
    card = next(x for x in q["cards"] if x["kind"] == "chunk")
    assert card["stage"] == "choose" and len(card["options"]) == 3 and "answer" not in card
    answer = next(x.es for x in UNIT.chunks if srs.chunk_card_id(UNIT.id, x.es) == card["id"])
    r = c.post("/api/srs/u1/review", json={"card_id": card["id"], "response": answer}).json()
    assert r["grade"] == "good" and r["state"]["stage"] == "meaning"
    s = main.store.get_settings("u1"); s["srs"]["es"][card["id"]]["stage"] = "hint"; main.store.save_settings("u1", s)
    # wrong typed answer at the hint step → back to the choice, due again today
    states = main.store.get_settings("u1")["srs"]["es"]
    states[card["id"]]["due"] = "2026-01-01"
    s = main.store.get_settings("u1"); s["srs"]["es"] = states; main.store.save_settings("u1", s)
    q = c.get("/api/srs/u1?language=es&limit=50").json()
    again = next(x for x in q["cards"] if x["id"] == card["id"])
    assert again["stage"] == "hint" and again["hint"] == srs.first_letters(answer)
    r = c.post("/api/srs/u1/review", json={"card_id": card["id"], "response": "nada que ver"}).json()
    assert r["grade"] == "again" and r["state"]["stage"] == "meaning"
    pack = c.get("/api/srs/u1/offline-pack?language=es").json()["cards"]
    chunks = [x for x in pack if x["kind"] == "chunk"]
    assert chunks and all(x["stage"] in srs.STAGES and x["answer"] for x in chunks)
