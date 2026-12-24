"""Roadmap 4.10 slice 1: speech-act lessons (refusals, requests) with an auto-checked ranking."""
import importlib

import pytest

from core import speech_acts as sa


def test_content():
    L = sa.lessons_for("es")
    assert {"rechazar", "pedir"} <= set(L)
    for les in L.values():
        assert len({d.distance for d in les.dialogues} | {d.power for d in les.dialogues}) >= 2   # D/P/R vary
        for r in les.rankings:
            # the best option uses at least as many strategy parts as any other
            assert len(r.options[0].uses) == max(len(o.uses) for o in r.options)


def test_public_hides_the_answer():
    les = sa.lessons_for("es")["rechazar"]
    pub = sa.public(les)
    for r, pr in zip(les.rankings, pub["rankings"]):
        assert "effect_ru" not in pr and all(set(o) == {"key", "text"} for o in pr["options"])
        assert [o["text"] for o in pr["options"]] != [o.text for o in r.options]       # not in the answer order
        assert all(not o["key"].isdigit() for o in pr["options"])


def test_check_scores_pairs_and_names_missing_parts():
    les = sa.lessons_for("es")["rechazar"]
    r = les.rankings[0]
    keys = [sa.option_key(r.id, i) for i in range(len(r.options))]
    best = sa.check(les, r.id, keys)
    assert best["score"] == 1.0 and best["exact"] and best["effect_ru"]
    swapped = sa.check(les, r.id, [keys[1], keys[0]] + keys[2:])
    assert 0 < swapped["score"] < 1 and not swapped["exact"]
    short = swapped["options"][1]
    assert short["text"] == "Lo siento, mañana no puedo." and "причина" in short["missing_ru"]
    with pytest.raises(ValueError):
        sa.check(les, r.id, keys[:2])
    with pytest.raises(ValueError):
        sa.check(les, "nope", keys)


def test_api(tmp_path, monkeypatch):
    monkeypatch.setenv("LINGMATE_DB_PATH", str(tmp_path / "api.db"))
    import main
    importlib.reload(main)
    from fastapi.testclient import TestClient
    client = TestClient(main.app)
    client.post("/api/setup", json={"user_id": "u", "target_language": "es", "level": "A2"})
    lst = client.get("/api/speech-acts/u").json()["lessons"]
    assert {x["id"] for x in lst} >= {"pedir", "rechazar"} and all(x["done"] == 0 for x in lst)
    les = client.get("/api/speech-acts/u/pedir").json()
    rk = les["rankings"][0]
    out = client.post("/api/speech-acts/u/pedir/check",
                      json={"ranking": rk["id"], "order": [o["key"] for o in rk["options"]]}).json()
    assert 0 <= out["score"] <= 1
    assert main.store.get_settings("u")["speech_acts"]["pedir"][rk["id"]]["score"] == out["score"]
    assert client.get("/api/speech-acts/u/nope").status_code == 404
    assert client.post("/api/speech-acts/u/pedir/check", json={"ranking": rk["id"], "order": []}).status_code == 400
