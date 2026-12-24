"""Roadmap 3.10 slice 1: near-synonym pairs with a feature grid."""
from datetime import date, timedelta

from core import near_synonyms as ns, srs
from core.curriculum import curriculum

D = date(2026, 12, 20)


def test_content():
    ps = ns.pairs_for("es")
    units = {u.id for u in curriculum("es")}
    ids = {p.id for p in ps.pairs}
    assert {"saber-conocer", "pedir-preguntar", "llevar-traer"} <= ids      # semantic-analysis §17
    for p in ps.pairs:
        assert p.unit in units
        # every word of the pair is the answer of at least one item (a real choice, not one verb)
        stems = {w: w[:3] for w in p.words}
        for w, st in stems.items():
            assert any(a.lower().startswith(st) or (w == "saber" and a.lower().startswith(("s", "sé")))
                       or (w == "conocer" and a.lower().startswith("conoc")) or (w == "jugar" and a.lower().startswith("jueg"))
                       for it in p.items for a in it.answers), (p.id, w)
        for r in p.grid:
            assert any(r.marks) and len(r.marks) == len(p.words)


def test_cards_and_check():
    assert ns.cards("es", {}) == []
    cards = ns.cards("es", {"es-a2-en-el-bar": D})
    assert {c["pair_ru"] for c in cards} == {"saber / conocer", "pedir / preguntar"}
    assert sorted({c["intro"] for c in cards}) == [D + timedelta(days=1), D + timedelta(days=2)]
    c = next(x for x in cards if x["id"] == "syn:saber-conocer:1")
    assert c["prompt"].startswith("No … a tu hermano.") and "answer" not in srs.public(c)
    ok = srs.check(c, "conozco")
    assert ok["result"] == "correct" and "человека, место" in ok["explain_ru"]
    bad = srs.check(c, "sé")
    assert bad["result"] == "wrong" and "saber" in bad["explain_ru"] and bad["diff"]
