"""Learning-burden tags on lesson chunks (roadmap 3.11 slice 2, semantic-analysis §23)."""
from datetime import date

import pytest
from pydantic import ValidationError

from core import practice, srs
from core.curriculum import Example, curriculum, get_unit

DAY = date(2026, 12, 3)


def _card(unit_id, es):
    u = get_unit("es", unit_id)
    cards = srs.unit_cards(u, practice.practice_for("es", u.id), {"input": {u.id: {"at": "2026-12-02T10:00:00+00:00"}}})
    return next(c for c in cards if c["answer"] == es)


def test_every_unit_has_tagged_chunks_and_false_friends_explain_themselves():
    chunks = [c for u in curriculum("es") for c in u.chunks]
    assert sum(c.burden is not None for c in chunks) >= 30
    assert all(c.burden_ru for c in chunks if c.burden == "false_friend")
    with pytest.raises(ValidationError):
        Example(es="la firma", ru="подпись", burden="false_friend")


def test_cognate_skips_the_choice():
    c = _card("es-a2-en-casa", "El radiador de mi habitación está frío.")
    assert c["burden"] == "cognate" and c["tag_ru"] == srs.BURDEN_RU["cognate"]
    s = srs.staged(c, None)
    assert s["stage"] == "hint" and "options" not in s


def test_false_friend_shows_its_note_after_a_right_answer():
    c = _card("es-b1-secretaria", "Necesito que me firme este papel.")
    assert c["tag_ru"] == "ложный друг" and srs.is_heavy(c)
    r = srs.check(srs.staged(c, {"stage": "recall", "reps": 2}), c["answer"])
    assert r["grade"] == "good" and "подпись" in r["explain_ru"]
    r = srs.check(srs.staged(c, None), c["answer"])               # the choice step too
    assert r["grade"] == "good" and r["explain_ru"]


def test_heavy_chunks_come_back_sooner():
    def run(heavy):
        st = None
        out = []
        for _ in range(4):
            st = srs.schedule(st, "good", DAY, heavy=heavy)
            out.append(st["interval"])
        return out
    regular, heavy = run(False), run(True)
    assert regular == [1, 3, 8, 20] and heavy[:2] == [1, 2]
    assert all(h <= r for h, r in zip(heavy, regular)) and heavy[-1] < regular[-1]
    assert not srs.is_heavy({"kind": "error", "burden": "opaque"})
