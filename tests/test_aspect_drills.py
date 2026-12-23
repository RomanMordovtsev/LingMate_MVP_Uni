"""Roadmap 3.8: aspect contrast drills (RU perfective/imperfective → pretérito) as warm-up cards."""
import importlib
import os
import tempfile
from datetime import date

import pytest
from fastapi.testclient import TestClient

from core import aspect_drills, srs
from core.curriculum import get_unit
from core.persona import scan

DS = aspect_drills.drills_for("es")


def test_drill_file_is_valid_and_targets_the_breakpoints():
    assert DS and all(get_unit("es", u) for u in DS.after_units)
    kinds = {i.timeline for i in DS.items}
    assert kinds == {"closed", "single", "ongoing", "repeated"}
    closed = [i for i in DS.items if i.timeline == "closed"]
    assert len(closed) >= 4 and all(i.answers[0] in ("viví", "esperamos", "llamé", "trabajó", "estudié") for i in closed)
    assert scan([i.explain_ru for i in DS.items]) == []


def test_cards_only_for_russian_l1_after_both_units():
    met = {u: date(2026, 12, 1) for u in DS.after_units}
    assert aspect_drills.cards("es", {}, {DS.after_units[0]: date(2026, 12, 1)}, "ru") == []
    assert aspect_drills.cards("es", {}, met, "en") == []
    cards = aspect_drills.cards("es", {}, met, "ru")
    assert len(cards) == len(DS.items) and cards[0]["intro"] == date(2026, 12, 1)
    quijote = next(c for c in cards if c["id"] == "drill:aspect:has-leido-quijote")
    assert quijote["answer"] == "¿Has leído el Quijote?" and "timeline" not in srs.public(quijote)
    assert srs.public(quijote)["timeline_ru"].startswith("●")


def test_strict_check_gap_only_and_full_sentence():
    met = {u: date(2026, 12, 1) for u in DS.after_units}
    card = next(c for c in aspect_drills.cards("es", {}, met, "ru") if c["id"] == "drill:aspect:vivi-dos-anos")
    assert srs.check(card, "viví")["grade"] == "good"
    assert srs.check(card, "Viví dos años en Moscú y luego me mudé.")["grade"] == "good"
    assert srs.check(card, "vivi")["grade"] == "hard"                 # accent matters
    wrong = srs.check(card, "vivía", learner_level="A2")
    assert wrong["grade"] == "again" and "рамка" in wrong["explain_ru"]


@pytest.fixture
def client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    import main
    importlib.reload(main)
    return TestClient(main.app), main


def test_drills_in_the_warmup_queue(client):
    c, main = client
    at = "2026-11-01T10:00:00+00:00"
    main.store.save_settings("u1", {"user_id": "u1", "target_language": "es", "native_language": "ru",
                                    "input": {u: {"at": at} for u in DS.after_units}})
    q = c.get("/api/srs/u1?language=es&limit=100").json()
    drills = [x for x in q["cards"] if x["kind"] == "drill"]
    assert len(drills) == len(DS.items) and "answer" not in drills[0]
    r = c.post("/api/srs/u1/review", json={"card_id": "drill:aspect:llame-tres-veces", "response": "llamé",
                                           "language": "es"}).json()
    assert r["grade"] == "good"
