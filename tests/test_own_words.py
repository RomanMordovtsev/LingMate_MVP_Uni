"""The learner's own words from «¿Cómo se dice…?» into the warm-up (roadmap 3.5 slice 2)."""
import importlib
import os
import tempfile
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from core import own_words, srs

DAY = date(2026, 12, 29)
SAY = {"term": "салфетки", "answer": "las servilletas", "example": "¿Me pones más servilletas?",
       "note": "Бумажный платочек — el pañuelo.", "kind": "how_to_say"}


def _card(say, day=DAY):
    entry = own_words.to_entry(say, day)
    return own_words.card(own_words.entry_id(entry), entry)


def test_how_to_say_becomes_form_recall_with_the_article():
    c = _card(SAY)
    assert c["kind"] == "word" and c["answer"] == "las servilletas"
    assert c["front_ru"] == "Как сказать: «салфетки»? С артиклем."
    assert srs.check(c, "Las servilletas.")["grade"] == "good"
    assert srs.check(c, "servilletas")["grade"] == "again"            # strict: the article (gender) is part of it
    assert srs.check(c, "las servilletás")["grade"] == "hard"          # accent slip
    assert "¿Me pones más servilletas?" in srs.check(c, "las servilletas")["explain_ru"]   # example after the answer


def test_meaning_question_turns_round_cue_is_the_meaning():
    c = _card({"term": "fíjate", "answer": "обрати внимание", "kind": "meaning"})
    assert c["front_ru"] == "Какое испанское слово значит «обрати внимание»?" and c["answer"] == "fíjate"
    assert srs.check(c, "fijate")["grade"] == "hard"


def test_variants_are_all_accepted():
    c = _card({"term": "салфетка", "answer": "la servilleta / el pañuelo", "kind": "dropin"})
    assert c["accept"] == ["la servilleta", "el pañuelo"] and c["answer"] == "la servilleta"
    assert srs.check(c, "el pañuelo")["grade"] == "good"
    c2 = _card({"term": "тихо", "answer": "bajito o sin hacer ruido"})
    assert c2["accept"] == ["bajito o sin hacer ruido"]                  # «o» splits only before an article
    assert "С артиклем" not in c2["front_ru"]


def test_entries_that_cannot_be_cards():
    assert own_words.to_entry({"term": "", "answer": "la mesa"}, DAY) is None
    assert own_words.to_entry({"term": "x", "answer": ""}, DAY) is None
    assert own_words.to_entry(None, DAY) is None
    long = "Perdone, ¿me deja pasar? Es que mi asiento es el de la ventanilla"
    assert own_words.to_entry({"term": "пропустите", "answer": long}, DAY) is None


def test_spacing_dedupe_and_cap():
    c = _card(SAY)
    assert srs.queue([c], {}, DAY) == [] and srs.queue([c], {}, DAY + timedelta(days=1)) == [c]
    store = {}
    entry = own_words.to_entry(SAY, DAY)
    assert own_words.add(store, entry) == "added" and own_words.add(store, dict(entry)) == "exists"
    full = {f"word:{i}": entry for i in range(own_words.MAX_WORDS)}
    assert own_words.add(full, own_words.to_entry({**SAY, "term": "салфетка"}, DAY)) == "full"


def test_damaged_entry_never_breaks_the_deck():
    settings = {"own_words": {"es": {"word:bad": {"term": "x"}, **{own_words.entry_id(e): e for e in [own_words.to_entry(SAY, DAY)]}}}}
    assert [c["answer"] for c in own_words.cards("es", settings)] == ["las servilletas"]
    assert own_words.cards("it", settings) == []


@pytest.fixture
def client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    import main
    importlib.reload(main)
    return TestClient(main.app), main


def test_api_keep_review_suspend_and_restore(client):
    c, main = client
    main.store.save_settings("u1", {"user_id": "u1", "target_language": "es"})
    r = c.post("/api/srs/u1/own-word", json={"say": SAY}).json()
    assert r["status"] == "added" and r["own_words"] == 1
    assert c.post("/api/srs/u1/own-word", json={"say": SAY}).json()["status"] == "exists"
    today = date.fromisoformat(r["due"]) - timedelta(days=1)
    stored = main.store.get_settings("u1")["own_words"]["es"][r["card_id"]]
    assert stored["term"] == "салфетки" and stored["added"] == today.isoformat()
    q = c.get("/api/srs/u1?language=es").json()
    assert q["deck"] == 1 and q["due"] == 0                              # due from tomorrow
    # due tomorrow: make it due now and review it
    s = main.store.get_settings("u1")
    s.setdefault("srs", {}).setdefault("es", {})[r["card_id"]] = {"due": today.isoformat()}
    main.store.save_settings("u1", s)
    card = c.get("/api/srs/u1?language=es").json()["cards"][0]
    assert card["kind"] == "word" and "answer" not in card and card["front_ru"].startswith("Как сказать")
    assert c.post("/api/srs/u1/review", json={"card_id": card["id"], "response": "las servilletas"}).json()["grade"] == "good"
    # «Убрать карточку», then «В повторение» again brings it back with its history
    assert c.post("/api/srs/u1/suspend", json={"card_id": card["id"]}).json()["deck"] == 0
    assert c.post("/api/srs/u1/own-word", json={"say": SAY}).json()["status"] == "restored"
    st = main.store.get_settings("u1")["srs"]["es"][card["id"]]
    assert "suspended" not in st and st["reps"] == 1
    assert c.get("/api/srs/u1?language=es").json()["deck"] == 1


def test_api_rejects_a_sentence_and_garbage(client):
    c, main = client
    long = {"term": "x", "answer": "Perdone, ¿me deja pasar? Es que mi asiento es el de la ventanilla"}
    assert c.post("/api/srs/u2/own-word", json={"say": long}).status_code == 400
    assert c.post("/api/srs/u2/own-word", json={"say": {"answer": ""}}).status_code == 400
    assert main.store.get_settings("u2") in (None, {}) or "own_words" not in main.store.get_settings("u2")
