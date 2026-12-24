"""Roadmap 5.1 slice 1: CEFR can-do tracker with evidence."""
import importlib

from core import cando
from core.curriculum import curriculum

BAR = "es-a2-en-el-bar"


def test_no_evidence_nothing_achieved():
    units = curriculum("es")
    t = cando.tracker(units, {}, {})
    assert t["achieved"] == [] and len(t["open"]) == sum(len(u.can_do) for u in units)
    assert {l["level"] for l in t["levels"]} >= {"A2"} and all(l["achieved"] == 0 for l in t["levels"])


def test_evidence_kinds_and_strongest_first():
    units = [u for u in curriculum("es") if u.id == BAR]
    tried = {"roleplay": {BAR: {"outcome_reached": False, "at": "2026-12-20T10:00:00"}}}
    assert cando.tracker(units, tried, {})["achieved"] == []          # tried is not evidence
    task = {"roleplay": {BAR: {"outcome_reached": True, "at": "2026-12-20T10:00:00"}}}
    a = cando.tracker(units, task, {})["achieved"]
    assert len(a) == len(units[0].can_do) and a[0]["evidence"] == "task" and a[0]["at"] == "2026-12-20"
    both = {**task, "missions": {"unit:" + BAR: {"status": "done", "done_at": "2026-12-22T18:00:00"}}}
    a = cando.tracker(units, both, {BAR: {"status": "mastered", "mastered_at": "2026-12-21T09:00:00"}})["achieved"]
    assert a[0]["evidence"] == "real_life" and a[0]["more"] == ["mastered", "task"]
    assert a[0]["evidence_ru"] == "сделал(а) в жизни"


def test_api(tmp_path, monkeypatch):
    monkeypatch.setenv("LINGMATE_DB_PATH", str(tmp_path / "api.db"))
    import main
    importlib.reload(main)
    from fastapi.testclient import TestClient
    client = TestClient(main.app)
    client.post("/api/setup", json={"user_id": "u", "target_language": "es", "level": "A2"})
    s = main.store.get_settings("u")
    s["roleplay"] = {BAR: {"outcome_reached": True, "at": "2026-12-20T10:00:00"}}
    main.store.save_settings("u", s)
    t = client.get("/api/can-do/u").json()
    assert t["achieved"] and all(x["unit"] == BAR for x in t["achieved"])
