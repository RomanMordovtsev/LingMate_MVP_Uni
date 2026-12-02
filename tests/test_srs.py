"""Spaced repetition + warm-up queue (roadmap C.3 slice 5 / 3.1 slice 1)."""
import importlib
import os
import tempfile
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from core import practice, srs
from core.curriculum import curriculum, get_unit

DAY = date(2026, 12, 2)
UNIT = get_unit("es", "es-a2-en-el-bar")
PS = practice.practice_for("es", UNIT.id)


def _settings(**steps):
    return {k: {UNIT.id: v} for k, v in steps.items()}


def test_no_cards_before_the_learner_meets_the_unit():
    assert srs.unit_cards(UNIT, PS, {}) == []


def test_chunks_enter_the_deck_after_any_lesson_step_and_are_due_next_day():
    s = _settings(input={"at": "2026-12-02T10:00:00+00:00"})
    cards = srs.unit_cards(UNIT, PS, s)
    assert len(cards) == len(UNIT.chunks) and all(c["kind"] == "chunk" for c in cards)
    assert {c["answer"] for c in cards} == {c.es for c in UNIT.chunks}
    assert srs.queue(cards, {}, DAY) == []                       # spacing: not the same day
    assert len(srs.queue(cards, {}, DAY + timedelta(days=1))) == len(cards)


def test_card_ids_are_stable_and_unique_for_every_unit():
    ids = []
    for u in curriculum("es"):
        s = {"roleplay": {u.id: {"at": "2026-12-01T10:00:00+00:00"}}}
        ids += [c["id"] for c in srs.unit_cards(u, practice.practice_for("es", u.id), s)]
    assert len(ids) == len(set(ids))
    assert srs.chunk_card_id(UNIT.id, "¿Me pones un café con leche?") == srs.chunk_card_id(UNIT.id, "me pones un CAFÉ con leche")


def test_missed_exercises_become_cards_without_the_gap():
    ex = PS.exercises[0]
    s = _settings(practice={"at": "2026-12-02T10:00:00+00:00", "missed": [ex.id, "unknown-id"]})
    cards = srs.unit_cards(UNIT, PS, s)
    exc = [c for c in cards if c["kind"] == "exercise"]
    assert [c["id"] for c in exc] == [f"ex:{UNIT.id}:{ex.id}"]
    assert practice.GAP not in exc[0]["prompt"]
    assert exc[0]["answer"] == ex.full(ex.answers[0])
    # a gap card accepts the gap word alone or the whole sentence
    if ex.kind in ("gap", "choose"):
        assert srs.check(exc[0], ex.answers[0])["result"] == "correct"
    assert srs.check(exc[0], exc[0]["answer"])["result"] == "correct"
    assert "accept" not in srs.public(exc[0])
    # no duplicate: the chunk with the same sentence is covered by the exercise card
    answers = [practice.normalize(c["answer"]) for c in cards]
    assert len(answers) == len(set(answers))
    # the learner's own slips come first in the queue
    assert srs.queue(cards, {}, DAY + timedelta(days=1))[0]["kind"] == "exercise"


def test_practice_summary_records_missed_exercises():
    a, b, c = PS.exercises[:3]
    summ = practice.summarize(PS, [{"exercise_id": a.id, "result": "correct", "attempts": 1},
                                   {"exercise_id": b.id, "result": "correct", "attempts": 2},
                                   {"exercise_id": c.id, "result": "revealed", "attempts": 3}], UNIT)
    assert practice.record(summ)["missed"] == [b.id, c.id]


def test_schedule_sm2_lite():
    s = srs.schedule(None, "good", DAY)
    assert (s["interval"], s["due"]) == (1, (DAY + timedelta(days=1)).isoformat())
    s = srs.schedule(s, "good", DAY + timedelta(days=1))
    assert s["interval"] == 3
    s = srs.schedule(s, "good", DAY + timedelta(days=4))
    assert s["interval"] == round(3 * 2.5)
    h = srs.schedule(s, "hard", DAY + timedelta(days=12))
    assert h["interval"] == round(s["interval"] * 1.2) and h["ease"] < s["ease"]
    a = srs.schedule(s, "again", DAY + timedelta(days=12))
    assert (a["interval"], a["reps"], a["lapses"]) == (0, 0, 1)
    assert a["due"] == (DAY + timedelta(days=12)).isoformat()      # relearn today
    for _ in range(20):
        a = srs.schedule(a, "again", DAY)
    assert a["ease"] == srs.MIN_EASE
    with pytest.raises(ValueError):
        srs.schedule(None, "easy", DAY)


def test_again_today_goes_to_the_end_of_the_queue():
    s = _settings(input={"at": "2026-12-01T10:00:00+00:00"})
    cards = srs.unit_cards(UNIT, PS, s)
    first = srs.queue(cards, {}, DAY)[0]
    states = {first["id"]: srs.schedule(None, "again", DAY)}
    q = srs.queue(cards, states, DAY)
    assert q[-1]["id"] == first["id"] and len(q) == len(cards)


def test_check_suggests_a_grade_but_the_learner_decides():
    card = {"answer": "¿Me pones un café con leche?"}
    assert srs.check(card, "")["suggested"] is None
    assert srs.check(card, "me pones un café con leche")["result"] == "correct"
    r = srs.check(card, "me pones un cafe con leche")
    assert r["result"] == "accent" and r["suggested"] == "good" and r["diff"]
    assert srs.check(card, "quiero un café")["suggested"] == "again"


def test_summary_warmup_is_small_but_due_is_complete():
    s = {"input": {u.id: {"at": "2026-11-20T10:00:00+00:00"} for u in curriculum("es")}}
    cards = [c for u in curriculum("es") for c in srs.unit_cards(u, None, s)]
    out = srs.summary(cards, {}, DAY)
    assert out["due"] == len(cards) > srs.WARMUP_SIZE
    assert out["warmup"] == srs.WARMUP_SIZE and 1 <= out["warmup_minutes"] <= 2


@pytest.fixture
def client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    import main
    importlib.reload(main)
    return TestClient(main.app), main


def test_api_queue_check_review(client):
    c, main = client
    main.store.save_settings("u1", {"user_id": "u1", "target_language": "es",
                                    "input": {UNIT.id: {"at": "2026-11-01T10:00:00+00:00"}}})
    q = c.get("/api/srs/u1?language=es").json()
    assert q["due"] == len(UNIT.chunks) and len(q["cards"]) == srs.WARMUP_SIZE
    card = q["cards"][0]
    assert set(card) >= {"id", "front_ru", "answer"}
    r = c.post("/api/srs/u1/check", json={"card_id": card["id"], "response": card["answer"]}).json()
    assert r["suggested"] == "good"
    r = c.post("/api/srs/u1/review", json={"card_id": card["id"], "grade": "good"}).json()
    assert r["state"]["interval"] == 1 and r["due"] == len(UNIT.chunks) - 1 and r["reviewed_today"] == 1
    stored = main.store.get_settings("u1")
    assert stored["srs"]["es"][card["id"]]["reps"] == 1 and stored["input"]      # other data kept
    assert c.post("/api/srs/u1/review", json={"card_id": card["id"], "grade": "meh"}).status_code == 422
    assert c.post("/api/srs/u1/review", json={"card_id": "chunk:x:1", "grade": "good"}).status_code == 404
    flow = c.get("/api/lesson-flow/u1?language=es").json()
    assert flow["review"]["due"] == len(UNIT.chunks) - 1


def test_api_empty_deck(client):
    c, _ = client
    q = c.get("/api/srs/nobody?language=es").json()
    assert (q["deck"], q["due"], q["cards"]) == (0, 0, [])
    assert c.get("/api/lesson-flow/nobody?language=es").json()["review"]["due"] == 0
