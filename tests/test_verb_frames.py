"""Roadmap 3.6 slice 1: polysemous verbs through their main frames, three meaning sources."""
from datetime import date, timedelta

from core import srs, verb_frames as vf
from core.curriculum import curriculum
from core.practice import normalize


def test_content_is_valid_and_linked_to_real_units():
    fs = vf.frames_for("es")
    unit_ids = {u.id for u in curriculum("es")}
    assert {v.verb for v in fs.verbs} >= {"quedar", "llevar", "dar", "echar"}   # semantic-analysis §3 list
    for v in fs.verbs:
        assert v.unit in unit_ids and 2 <= len(v.frames) <= 4
        for f in v.frames:
            # the example uses the verb (any form): its stem or a known irregular form
            stems = {"quedar": "qued", "llevar": "lle", "poner": "p", "dar": "d", "echar": "ech", "pasar": "pas"}
            assert stems[v.verb] in normalize(f.example), f.example
            assert f.ru and f.example_ru and f.situation_ru


def test_cards_enter_with_their_unit_one_verb_per_day():
    d = date(2026, 12, 20)
    assert vf.cards("es", {}) == [] and vf.cards("fr", {"x": d}) == []
    cards = vf.cards("es", {"es-a2-en-el-bar": d, "es-a2-en-casa": d})
    verbs = [c["verb"] for c in cards]
    assert set(verbs) == {"quedar", "poner"} and len(cards) == 6
    intro = {c["verb"]: c["intro"] for c in cards}
    assert intro["quedar"] == d + timedelta(days=1) and intro["poner"] == d + timedelta(days=2)
    c = cards[0]
    assert c["kind"] == "frame" and c["prompt"].startswith("quedar · ")
    assert "quedar con alguien" in c["explain_ru"] and "Где:" in c["explain_ru"]   # company + usage
    assert set(srs.public(c)) == {"id", "kind", "unit", "level", "front_ru", "prompt"}  # answer hidden


def test_check_shows_the_frame_grid_even_when_right():
    c = vf.cards("es", {"es-a2-en-el-bar": date(2026, 12, 20)})[0]
    ok = srs.check(c, c["answer"])
    assert ok["result"] == "correct" and "quedar bien" in ok["explain_ru"]
    bad = srs.check(c, "He quedado a unos amigos.")
    assert bad["result"] == "wrong" and bad["explain_ru"] == c["explain_ru"]
