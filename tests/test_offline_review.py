"""Roadmap C.8 slice (e): warm-up without internet — offline pack + queued answers graded on sync."""
import importlib
import os
import re
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from core import calques, near_synonyms, verb_frames
from core import srs
from core.curriculum import get_unit
from core.persona import scan

UNIT = get_unit("es", "es-a2-en-el-bar")
HTML = (Path(__file__).resolve().parent.parent / "static" / "index.html").read_text(encoding="utf-8")
TODAY = datetime.now(timezone.utc).date()


def _answer(card_id):
    return next(x.es for x in UNIT.chunks if srs.chunk_card_id(UNIT.id, x.es) == card_id)


def test_offline_pack_has_answers_and_looks_ahead():
    s = {"input": {UNIT.id: {"at": "2026-12-01T10:00:00+00:00"}}}
    cards = srs.unit_cards(UNIT, None, s)
    day = date(2026, 12, 1)              # cards first due on 2026-12-02 → nothing due today
    assert srs.queue(cards, {}, day) == []
    pack = srs.offline_pack(cards, {}, day)
    assert len(pack) == len(cards) and all(p["answer"] and p["due"] == "2026-12-02" for p in pack)
    assert srs.offline_pack(cards, {}, day, days_ahead=0) == []
    assert len(srs.offline_pack(cards, {}, day, size=2)) == 2


def test_sync_day_rejects_future_old_and_garbage():
    today = date(2026, 12, 22)
    assert srs.sync_day("2026-12-20", today) == date(2026, 12, 20)
    assert srs.sync_day("2026-12-23", today) is None
    assert srs.sync_day("2026-11-01", today) is None
    assert srs.sync_day("вчера", today) is None


@pytest.fixture
def client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    import main
    importlib.reload(main)
    main.store.save_settings("u1", {"user_id": "u1", "target_language": "es", "daily_goal_minutes": 10,
                                    "input": {UNIT.id: {"at": "2026-11-01T10:00:00+00:00"}}})
    return TestClient(main.app), main


def test_api_pack_then_sync_grades_strictly_on_the_offline_day(client):
    c, main = client
    pack = c.get("/api/srs/u1/offline-pack?language=es").json()
    assert pack["user_id"] == "u1" and len(pack["cards"]) == min(srs.OFFLINE_PACK_SIZE,
                                                                len(UNIT.chunks) + (len(verb_frames.cards("es", {UNIT.id: date(2026, 11, 1)}))
                  + len(calques.cards("es", {UNIT.id: date(2026, 11, 1)}))
                  + len(near_synonyms.cards("es", {UNIT.id: date(2026, 11, 1)}))))
    a, b = pack["cards"][0], pack["cards"][1]
    assert a["answer"] == _answer(a["id"])
    yesterday = (TODAY - timedelta(days=1)).isoformat()
    body = {"language": "es", "reviews": [
        {"id": "r1", "card_id": a["id"], "response": a["answer"].upper(), "day": yesterday},
        {"id": "r2", "card_id": b["id"], "response": "otra cosa", "day": yesterday},
        {"id": "r3", "card_id": "chunk:nope", "response": "x", "day": yesterday},
        {"id": "r4", "card_id": b["id"], "response": "x", "day": "2020-01-01"}]}
    r = c.post("/api/srs/u1/sync", json=body).json()
    st = {x["id"]: x for x in r["results"]}
    assert (st["r1"]["status"], st["r1"]["grade"]) == ("graded", "good")       # graded by the server
    assert (st["r2"]["status"], st["r2"]["grade"], st["r2"]["answer"]) == ("graded", "again", b["answer"])
    assert st["r3"]["status"] == "missing" and st["r4"]["status"] == "too_old"
    assert (r["graded"], r["right"]) == (2, 1)
    stored = main.store.get_settings("u1")
    state = stored["srs"]["es"][a["id"]]
    assert state["last"] == yesterday and state["due"] == TODAY.isoformat()     # 1 day from the offline day
    assert stored["srs_log"]["es"] == {yesterday: 2}                            # counts for that day's goal
    # the same upload again (e.g. the page lost the reply): nothing is graded twice
    again = c.post("/api/srs/u1/sync", json=body).json()
    assert {x["status"] for x in again["results"]} == {"duplicate"}
    assert main.store.get_settings("u1")["srs_log"]["es"] == {yesterday: 2}


def test_api_sync_skips_a_card_reviewed_meanwhile_elsewhere(client):
    c, main = client
    card = c.get("/api/srs/u1/offline-pack?language=es").json()["cards"][0]
    assert c.post("/api/srs/u1/review", json={"card_id": card["id"], "response": card["answer"]}).json()["grade"] == "good"
    r = c.post("/api/srs/u1/sync", json={"reviews": [
        {"id": "x1", "card_id": card["id"], "response": "", "day": TODAY.isoformat()}]}).json()
    assert r["results"][0]["status"] == "not_due" and r["graded"] == 0
    assert main.store.get_settings("u1")["srs"]["es"][card["id"]]["last_grade"] == "good"   # not overwritten


def test_api_sync_keeps_only_recent_ids(client):
    c, main = client
    cid = c.get("/api/srs/u1/offline-pack").json()["cards"][0]["id"]
    reviews = [{"id": f"n{i}", "card_id": cid, "response": "", "day": TODAY.isoformat()} for i in range(200)]
    c.post("/api/srs/u1/sync", json={"reviews": reviews})
    c.post("/api/srs/u1/sync", json={"reviews": [dict(r, id="m" + r["id"]) for r in reviews]})
    assert len(main.store.get_settings("u1")["srs_synced"]["es"]) == srs.SYNC_KEEP_IDS
    assert c.post("/api/srs/u1/sync", json={"reviews": reviews + reviews[:1]}).status_code == 422  # > 200


def test_page_queues_offline_answers_and_syncs_on_reconnect():
    assert "/offline-pack?language=" in HTML and "/sync'" in HTML
    assert "window.addEventListener('online'" in HTML and "syncOfflineQueue()" in HTML
    assert "function isNetworkError" in HTML
    # the pack holds the learner's own sentences → cleared on logout
    m = re.search(r"async function authLogout\(\) \{(.*?)\n\}", HTML, re.S)
    assert m and "clearOfflineData()" in m.group(1)
    # the client never sets a grade: the queued item has no grade field
    q = re.search(r"function queueOfflineAnswer\(.*?\n\}", HTML, re.S)
    assert q and "grade" not in q.group(0)


def test_offline_texts_keep_yuji_tone():
    texts = re.findall(r"OFFLINE_TEXT = \{(.*?)\};", HTML, re.S)
    assert texts
    strings = re.findall(r"'([^']+)'", texts[0])
    assert len(strings) >= 6 and scan(strings) == []
