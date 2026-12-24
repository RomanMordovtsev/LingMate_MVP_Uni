"""Spaced repetition + warm-up queue (roadmap C.3 slice 5 / 3.1 slice 1)."""
import importlib
import os
import tempfile
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from core import calques, near_synonyms, verb_frames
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
    assert not {"accept", "answer"} & set(srs.public(exc[0]))       # no answer before the attempt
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


def test_strict_check_sets_the_grade():
    card = {"answer": "¿Me pones un café con leche?", "level": "A2"}
    r = srs.check(card, "")
    assert (r["result"], r["grade"], r["answer"]) == ("unknown", "again", card["answer"])
    assert srs.check(card, "me pones un café con leche")["grade"] == "good"
    assert srs.check(card, "¿Me pones un café con leche, por favor?")["grade"] == "good"   # polite tail
    r = srs.check(card, "me pones un cafe con leche")
    assert (r["result"], r["grade"]) == ("accent", "hard") and r["diff"]
    # speech recognition writes accents itself: an accent-only mismatch is not the learner's error
    assert srs.check(card, "me pones un cafe con leche", mode="spoken")["grade"] == "good"
    r = srs.check(card, "quiero un café")
    assert (r["result"], r["grade"]) == ("wrong", "again") and r["diff"]


def test_feedback_follows_the_learners_stage():
    b1 = get_unit("es", "es-b1-buenos-deseos")
    s = {"input": {b1.id: {"at": "2026-12-01T10:00:00+00:00"}},
         "practice": {b1.id: {"at": "2026-12-01T10:00:00+00:00",
                              "missed": [practice.practice_for("es", b1.id).exercises[0].id]}}}
    card = next(c for c in srs.unit_cards(b1, practice.practice_for("es", b1.id), s) if c["kind"] == "exercise")
    now = srs.check(card, "algo distinto", learner_level="B1")
    assert now["stage"] == "now" and now["tip_ru"] and now["explain_ru"]
    later = srs.check(card, "algo distinto", learner_level="A2")
    assert later["stage"] == "later" and "B1" in later["stage_note_ru"] and b1.title_ru in later["stage_note_ru"]
    assert "tip_ru" not in later and later["diff"]           # the error is still pointed out
    assert later["grade"] == "again"
    assert srs.check(card, "", learner_level="A2")["stage"] == "later"     # «не помню» too
    # only the gap word typed → the diff shows the whole sentence
    words = [seg.get("text", "") for seg in later["diff"]]
    assert len(" ".join(words).split()) >= len(card["answer"].split())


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


def test_api_review_is_strict_and_counts_toward_the_goal(client):
    c, main = client
    main.store.save_settings("u1", {"user_id": "u1", "target_language": "es", "daily_goal_minutes": 10,
                                    "input": {UNIT.id: {"at": "2026-11-01T10:00:00+00:00"}}})
    q = c.get("/api/srs/u1?language=es").json()
    frames = (len(verb_frames.cards("es", {UNIT.id: date(2026, 11, 1)}))
                  + len(calques.cards("es", {UNIT.id: date(2026, 11, 1)}))
                  + len(near_synonyms.cards("es", {UNIT.id: date(2026, 11, 1)})))   # 3.6 frames + 3.7 calques of that unit too
    assert q["due"] == len(UNIT.chunks) + frames and len(q["cards"]) == srs.WARMUP_SIZE
    card = q["cards"][0]
    assert "answer" not in card
    answer = next(x.es for x in UNIT.chunks if srs.chunk_card_id(UNIT.id, x.es) == card["id"])
    r = c.post("/api/srs/u1/review", json={"card_id": card["id"], "response": answer}).json()
    assert (r["result"], r["grade"], r["state"]["interval"]) == ("correct", "good", 1)
    assert r["due"] == len(UNIT.chunks) + frames - 1 and r["reviewed_today"] == 1
    card2 = q["cards"][1]
    r = c.post("/api/srs/u1/review", json={"card_id": card2["id"], "response": "", "mode": "spoken"}).json()
    assert r["grade"] == "again" and r["answer"] and r["reviewed_today"] == 2
    stored = main.store.get_settings("u1")
    assert stored["srs"]["es"][card["id"]]["reps"] == 1 and stored["input"]      # other data kept
    assert c.post("/api/srs/u1/review", json={"card_id": "chunk:x:1"}).status_code == 404
    flow = c.get("/api/lesson-flow/u1?language=es").json()
    assert flow["review"]["due"] == len(UNIT.chunks) + frames - 1  # card2 is due again today
    # 2 reviews ≈ 1 min of the daily goal (Roman 2026-12-02: the warm-up is part of the session)
    assert flow["review"]["minutes_today"] == 1 and flow["minutes_today"] == 1


def test_api_empty_deck(client):
    c, _ = client
    q = c.get("/api/srs/nobody?language=es").json()
    assert (q["deck"], q["due"], q["cards"]) == (0, 0, [])
    assert c.get("/api/lesson-flow/nobody?language=es").json()["review"]["due"] == 0


# --- 3.1 slice 2: cards from the learner's own persistent errors (sla §5) -------------------
NOW = __import__("datetime").datetime(2026, 12, 15, 21, 0)


def _err(day, original, corrected, cat="ser_estar", message=None, mode="free_talk", lang="es", expl="Состояние → estar."):
    return {"error_category": cat, "original": original, "corrected": corrected, "message": message or original,
            "mode": mode, "explanation": expl, "target_language": lang,
            "created_at": f"2026-12-{day:02d}T10:00:00"}


def test_no_error_cards_without_a_persistent_category():
    entries = [_err(14, "soy cansado", "estoy cansado"), _err(15, "es lejos", "está lejos")]
    assert srs.error_cards(entries, "es", now=NOW) == []


def test_persistent_category_gives_sentence_cards_recurrent_first_and_capped():
    entries = [_err(1, "soy cansado", "estoy cansado", message="Hoy soy cansado. Voy a dormir."),
               _err(5, "es lejos", "está lejos"),
               _err(9, "soy cansado", "estoy cansado", message="Uf, soy cansado"),
               _err(12, "es en Vitoria", "está en Vitoria", message="Mi piso es en Vitoria"),
               _err(14, "es abierto", "está abierto"),
               _err(14, "Tengo pagar", "Tengo que pagar", cat="lexical"),
               _err(13, "soy enfermo", "estoy enfermo", mode="practice")]
    cards = srs.error_cards(entries, "es", now=NOW)
    assert len(cards) == srs.ERROR_CARDS_PER_CATEGORY and {c["category"] for c in cards} == {"ser_estar"}
    first = cards[0]                                      # same form on 2 days → first
    assert (first["prompt"], first["answer"]) == ("Uf, soy cansado", "Uf, estoy cansado")
    assert first["kind"] == "error" and first["times"] == 2 and first["intro"] == date(2026, 12, 1)
    assert "estoy cansado" in first["accept"] and first["explain_ru"]
    assert [c["answer"] for c in cards[1:]] == ["está abierto", "Mi piso está en Vitoria"]  # then the most recent
    assert all("enfermo" not in c["prompt"] for c in cards)  # drill slips never make error cards
    assert len({c["id"] for c in cards}) == len(cards)
    assert srs.error_cards(entries, "it", now=NOW) == []     # per target language


def test_error_card_check_and_queue_order():
    entries = [_err(1, "soy cansado", "estoy cansado"), _err(5, "soy cansado", "estoy cansado"),
               _err(9, "soy cansado", "estoy cansado")]
    card = srs.error_cards(entries, "es", now=NOW)[0]
    assert srs.check(card, "Estoy cansado.")["grade"] == "good"
    r = srs.check(card, "soy cansado")
    assert r["grade"] == "again" and r["diff"] and r["explain_ru"] == "Состояние → estar." and r["stage"] == "now"
    chunk = {"id": "chunk:x", "kind": "chunk", "intro": date(2026, 12, 1), "answer": "x"}
    assert [c["kind"] for c in srs.queue([chunk, card], {}, date(2026, 12, 15))] == ["error", "chunk"]
    assert srs.public(card)["prompt"] == "soy cansado" and "answer" not in srs.public(card)
    # «Это не ошибка»: a suspended card leaves the queue and the deck
    states = {card["id"]: {"suspended": "2026-12-15"}}
    assert srs.queue([chunk, card], states, date(2026, 12, 15)) == [chunk]
    assert srs.summary([chunk, card], states, date(2026, 12, 15))["deck"] == 1


def test_long_message_keeps_only_the_fragment():
    long = "Ayer fui al centro con mis amigos de la universidad y después de cenar soy cansado y me fui a casa muy tarde"
    entries = [_err(d, "soy cansado", "estoy cansado", message=long) for d in (1, 5, 9)]
    card = srs.error_cards(entries, "es", now=NOW)[0]
    assert (card["prompt"], card["answer"]) == ("soy cansado", "estoy cansado")


def _recent(d: int) -> str:
    """Error-log time relative to today: persistent = seen in the last 14 days, so fixed December dates
    stopped counting on 2026-12-23 (the days 1/5/9 map to 10/6/2 days ago)."""
    return (date.today() - timedelta(days=11 - d)).isoformat() + "T10:00:00"


def test_api_error_cards_review_and_suspend(client):
    c, main = client
    main.store.save_settings("u2", {"user_id": "u2", "target_language": "es"})
    for d in (1, 5, 9):
        main.store.add_error("u2", _err(d, "es lejos", "está lejos", message="La estación es lejos"),
                             created_at=_recent(d))
    q = c.get("/api/srs/u2?language=es").json()
    assert q["errors"] == 1 and q["due"] == 1
    card = q["cards"][0]
    assert card["kind"] == "error" and card["prompt"] == "La estación es lejos" and "answer" not in card
    r = c.post("/api/srs/u2/review", json={"card_id": card["id"], "response": "La estación está lejos"}).json()
    assert r["grade"] == "good" and r["due"] == 0
    s = c.post("/api/srs/u2/suspend", json={"card_id": card["id"]}).json()
    assert s["suspended"] and s["deck"] == 0 and s["errors"] == 0
    stored = main.store.get_settings("u2")["srs"]["es"][card["id"]]
    assert stored["suspended"] and stored["reps"] == 1                     # review history kept
    assert c.get("/api/lesson-flow/u2?language=es").json()["review"]["deck"] == 0
    # lesson cards cannot be removed this way
    main.store.save_settings("u2", {**main.store.get_settings("u2"), "input": {UNIT.id: {"at": "2026-11-01T10:00:00+00:00"}}})
    chunk = c.get("/api/srs/u2?language=es").json()["cards"][0]
    assert c.post("/api/srs/u2/suspend", json={"card_id": chunk["id"]}).status_code == 400


class _Judge:
    """Fake LLM provider for the alternative-answer judge (no network)."""
    name = "fake"

    def __init__(self, acceptable):
        self.acceptable, self.calls = acceptable, []

    def is_configured(self):
        return True

    def generate_json(self, system_prompt, user_prompt):
        self.calls.append(user_prompt)
        return {"acceptable": self.acceptable, "reason_ru": "fila — тоже «очередь»." if self.acceptable else "Так не говорят."}


def _seed_cola(main):
    main.store.save_settings("u3", {"user_id": "u3", "target_language": "es"})
    for d in (1, 5, 9):
        main.store.add_error("u3", _err(d, "línea", "cola", cat="lexical", message="La línea es muy larga hoy",
                                        expl="Очередь — la cola."), created_at=_recent(d))


def test_api_other_right_variant_is_judged_and_remembered(client):
    """Roman 2026-12-15 (option b): a different right fix is not an error."""
    from core.llm_service import LLMService
    c, main = client
    _seed_cola(main)
    judge = _Judge(True)
    main.llm = LLMService(provider=judge)
    card = c.get("/api/srs/u3?language=es").json()["cards"][0]
    r = c.post("/api/srs/u3/review", json={"card_id": card["id"], "response": "La fila es muy larga hoy"}).json()
    assert (r["result"], r["grade"]) == ("alternative", "good") and r["reason_ru"] and not r.get("diff")
    assert "La línea es muy larga hoy" in judge.calls[0] and "La fila es muy larga hoy" in judge.calls[0]
    st = main.store.get_settings("u3")["srs"]["es"][card["id"]]
    assert st["accepted"] == ["La fila es muy larga hoy"] and st["reps"] == 1
    # next time the same variant is right without a model call
    r = c.post("/api/srs/u3/review", json={"card_id": card["id"], "response": "la fila es muy larga hoy"}).json()
    assert r["result"] == "correct" and len(judge.calls) == 1
    # the stored correction itself never needs the model
    c.post("/api/srs/u3/review", json={"card_id": card["id"], "response": "La cola es muy larga hoy"})
    assert len(judge.calls) == 1


def test_api_wrong_variant_stays_wrong_and_no_model_means_no_grade(client):
    from core.llm_service import LLMService
    c, main = client
    _seed_cola(main)
    main.llm = LLMService(provider=_Judge(False))
    card = c.get("/api/srs/u3?language=es").json()["cards"][0]
    r = c.post("/api/srs/u3/review", json={"card_id": card["id"], "response": "La línea es muy larga hoy"}).json()
    assert (r["result"], r["grade"]) == ("wrong", "again") and r["reason_ru"] and r["diff"]
    _seed_cola(main)                                    # fresh state
    main.llm = LLMService(provider=_Judge(None))         # model answers without a verdict → like no model
    r = c.post("/api/srs/u3/review", json={"card_id": card["id"], "response": "La fila es muy larga hoy"}).json()
    assert (r["result"], r["grade"]) == ("unverified", None) and r["due"] == 1
    assert r["reviewed_today"] == 0 and card["id"] not in (main.store.get_settings("u3").get("srs") or {}).get("es", {})
    # empty answer («не помню») never calls the model
    judge = _Judge(True); main.llm = LLMService(provider=judge)
    r = c.post("/api/srs/u3/review", json={"card_id": card["id"], "response": ""}).json()
    assert r["grade"] == "again" and judge.calls == []
