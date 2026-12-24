"""Type-B words: everyday words with an administrative sense (roadmap 3.11 slice 4, semantic-analysis §24)."""
from datetime import date, timedelta

from core import special_senses, srs

D = date(2026, 12, 1)


def test_list_is_the_one_roman_confirmed_and_examples_contain_the_word():
    ss = special_senses.senses_for("es")
    assert [w.word for w in ss.words] == ["alta", "baja", "cita", "recibo", "cuota"]
    assert all(w.word in s.example.lower() for w in ss.words for s in w.senses)


def test_cards_enter_after_the_unit_one_word_per_day():
    assert special_senses.cards("es", {}) == []
    cards = special_senses.cards("es", {"es-a2-centro-de-salud": D, "es-a2-tienda-movil": D})
    by = {c["id"]: c for c in cards}
    assert set(by) == {"sense:baja:0", "sense:baja:1", "sense:cita:0", "sense:cuota:0"}
    assert by["sense:baja:0"]["intro"] == by["sense:baja:1"]["intro"] == D + timedelta(days=1)
    assert by["sense:cita:0"]["intro"] > by["sense:baja:0"]["intro"]
    assert len({c["id"] for c in cards}) == len(cards)


def test_card_asks_for_the_chunk_and_shows_both_senses():
    c = next(x for x in special_senses.cards("es", {"es-a2-centro-de-salud": D}) if x["id"] == "sense:cita:0")
    pub = srs.public(c)
    assert "answer" not in pub and pub["prompt"].startswith("cita — запись")
    r = srs.check(c, "Tengo cita a las diez")
    assert r["grade"] == "good" and "свидание" in r["explain_ru"] and "запись" in r["explain_ru"]
    assert srs.check(c, "Tengo una cita a las diez.")["grade"] == "again"
    assert srs.staged(c, None) == c                                   # no chunk ladder for this kind
