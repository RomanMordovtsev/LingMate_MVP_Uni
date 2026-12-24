"""Key chunks made noticeable in the input step (roadmap 3.11 slice 5, semantic-analysis §22)."""
from core.curriculum import curriculum, get_unit
from core.lesson_input import chunk_encounters, input_for, public


def test_chunks_found_ignoring_case_accents_and_punctuation():
    u = get_unit("es", "es-a2-busco-piso")
    enc = {c["es"]: c for c in chunk_encounters(input_for("es", u.id), u)}
    asc = enc["¿Hay ascensor?"]
    assert asc["times"] == 2
    marked = ["".join(p["text"] for p in l["parts"] if p.get("chunk")) for l in asc["lines"]]
    assert [m.lower() for m in marked] == ["hay ascensor", "hay ascensor"]
    assert all("".join(p["text"] for p in l["parts"]) == l["text"] for l in asc["lines"])
    assert enc["Este piso es más grande que el otro."]["times"] == 0


def test_every_unit_lists_all_its_chunks_and_most_are_in_the_dialogue():
    for u in curriculum("es"):
        inp = input_for("es", u.id)
        if not inp:
            continue
        enc = public(inp, u)["chunks"]
        assert [c["es"] for c in enc] == [c.es for c in u.chunks]
        assert sum(c["times"] > 0 for c in enc) >= 2          # the validator's minimum
        assert all("answer" not in c for c in enc)
