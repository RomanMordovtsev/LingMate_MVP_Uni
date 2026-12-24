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
    assert enc["Este piso es más grande que el otro."]["times"] == 1    # «Eso sí, este piso es más grande…»


def test_every_unit_lists_all_its_chunks_and_most_are_in_the_dialogue():
    for u in curriculum("es"):
        inp = input_for("es", u.id)
        if not inp:
            continue
        enc = public(inp, u)["chunks"]
        assert [c["es"] for c in enc] == [c.es for c in u.chunks]
        assert sum(c["times"] > 0 for c in enc) >= 2          # the validator's minimum
        assert all("answer" not in c for c in enc)


def test_clitic_variants_count_as_the_same_chunk():
    u = get_unit("es", "es-a2-me-lo-llevo")
    enc = {c["es"]: c for c in chunk_encounters(input_for("es", u.id), u)}
    assert enc["Me lo llevo."]["times"] == 2                       # me la llevo (la lámpara)
    assert enc["No lo veo, ¿me lo enseña?"]["times"] == 1          # no las veo, ¿me las enseña?


def test_reworked_dialogues_use_most_of_their_chunks():
    # 3.11 slice 6: dialogues reworked so the key chunks occur (semantic-analysis §22)
    for uid, least in (("es-a2-centro-de-salud", 6), ("es-a2-como-esta", 5), ("es-a2-me-lo-llevo", 5),
                       ("es-a2-tramites", 6), ("es-a2-como-llego", 6), ("es-b1-secretaria", 5),
                       ("es-a2-en-el-bar", 6), ("es-a2-hoy-he-hecho", 6), ("es-a2-ayer-en-el-taller", 5),
                       ("es-a2-estaba-cuando", 6), ("es-b1-aunque", 6), ("es-a2-busco-piso", 7)):
        u = get_unit("es", uid)
        assert sum(c["times"] > 0 for c in chunk_encounters(input_for("es", u.id), u)) >= least, uid


def test_placeholder_chunk_matches_with_a_gap():
    from core.lesson_input import _find_chunk
    line = "Mi correo es ivan punto petrov arroba gmail punto com."
    assert _find_chunk(line, "Mi correo es… arroba… punto com.") == (0, len(line) - 1)
    assert _find_chunk("Mi correo es arroba punto com.", "Mi correo es… arroba… punto com.") is None   # «…» needs a word
    assert _find_chunk("Bajas?", "¿Subes? / ¿Bajas?") == (0, 5)
