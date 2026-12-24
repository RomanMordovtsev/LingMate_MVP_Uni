"""Roadmap 6.0 slice 1: intro pronunciation lessons + listening quiz results."""
import importlib
from datetime import datetime

import pytest

from core import pronunciation as pr


def test_content_covers_the_ru_priority_list():
    snd = pr.sounds_for("es")
    assert {"vocales", "r-rr", "bdg", "theta", "te-de"} <= set(snd)       # phonetics §3 + roadmap 6.0
    rr = snd["r-rr"]
    assert ["pero", "perro"] == [w.es for w in rr.pairs[0]]
    assert "длительность" in rr.how_ru                                    # Amengual 2016: duration
    assert pr.sounds_for("xx") == {}


def test_record():
    s = {}
    assert pr.record(s, "r-rr", 5, 6, datetime(2026, 12, 24))["right"] == 5
    for bad in ((7, 6), (0, 0), (-1, 3)):
        with pytest.raises(ValueError):
            pr.record(s, "r-rr", *bad, datetime(2026, 12, 24))


def test_api(tmp_path, monkeypatch):
    monkeypatch.setenv("LINGMATE_DB_PATH", str(tmp_path / "api.db"))
    import main
    importlib.reload(main)
    from fastapi.testclient import TestClient
    client = TestClient(main.app)
    client.post("/api/setup", json={"user_id": "u", "target_language": "es", "level": "A2"})
    assert len(client.get("/api/pronunciation/u").json()["sounds"]) == 5
    assert client.get("/api/pronunciation/u/theta").json()["place"] == "teeth"
    assert client.post("/api/pronunciation/u/theta", json={"right": 4, "total": 6}).json()["right"] == 4
    over = {x["id"]: x for x in client.get("/api/pronunciation/u").json()["sounds"]}
    assert over["theta"]["total"] == 6
    assert client.post("/api/pronunciation/u/theta", json={"right": 9, "total": 6}).status_code == 400
    assert client.get("/api/pronunciation/u/nope").status_code == 404


# --- 6.1: listening cards in the warm-up ------------------------------------
def test_listen_cards_after_the_intro_quiz():
    from core import srs
    assert pr.listen_cards("es", {}) == []
    s = {"pronunciation": {"r-rr": {"right": 4, "total": 6, "at": "2026-12-24T10:00:00"}}}
    cards = pr.listen_cards("es", s)
    assert len(cards) == 2 * len(pr.sounds_for("es")["r-rr"].pairs)
    c = next(x for x in cards if x["id"] == "listen:r-rr:0:1")
    assert c["say"] == "perro" and c["options"] == ["pero", "perro"] and str(c["intro"]) == "2026-12-25"
    pub = srs.public(c)
    assert pub["say"] == "perro" and "answer" not in pub        # the client must play the word
    assert srs.check(c, "perro")["result"] == "correct"
    bad = srs.check(c, "pero")
    assert bad["result"] == "wrong" and "diff" not in bad and "собака" in bad["explain_ru"]
