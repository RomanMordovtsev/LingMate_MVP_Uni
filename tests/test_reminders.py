"""Roadmap 2.4 slice (a): reminder settings + schedule, pure. No sending."""
import importlib
import os
import tempfile
from datetime import date, datetime, time

import pytest
from fastapi.testclient import TestClient

from core import reminders as r
from core.persona import scan

DAY = date(2026, 12, 23)


def _on(**kw):
    raw = {"push": {"enabled": True}, "email": {"enabled": True}}
    raw.update(kw)
    return r.normalize(raw)


def test_defaults_are_opt_in():
    p = r.normalize(None)
    assert p["push"]["enabled"] is False and p["email"]["enabled"] is False
    assert r.day_plan(p, DAY) == {"push": [], "email": []}
    assert p["email"]["time"] in r.EMAIL_TIME_OPTIONS and len(p["push"]["times"]) == 4


def test_validation():
    with pytest.raises(r.ReminderError):
        r.normalize({"push": {"times": ["10:00", "10:30"]}})          # < 1.5 h apart
    with pytest.raises(r.ReminderError):
        r.normalize({"push": {"times": ["8:00", "10:00", "12:00", "14:00", "16:00"]}})
    with pytest.raises(r.ReminderError):
        r.normalize({"email": {"time": "вечером"}})
    assert r.normalize({"push": {"times": ["20:00", "9:30"]}})["push"]["times"] == ["09:30", "20:00"]


def test_quiet_hours_and_snooze():
    assert r.in_quiet(time(23, 0), {"start": "22:00", "end": "08:00"})
    assert r.in_quiet(time(7, 59), {"start": "22:00", "end": "08:00"})
    assert not r.in_quiet(time(8, 0), {"start": "22:00", "end": "08:00"})
    p = _on(quiet={"start": "20:00", "end": "09:00"})
    assert r.day_plan(p, DAY) == {"push": ["10:00", "13:30", "17:30"], "email": []}
    assert r.day_plan(_on(snooze_until="2026-12-24"), DAY) == {"push": [], "email": []}


def test_due_latest_slot_once_and_never_after_goal():
    p = _on()
    now = datetime(2026, 12, 23, 18, 0)
    assert r.due(p, now, goal_met=False, sent={}) == [{"channel": "push", "slot": "17:30"}]
    assert r.due(p, now, goal_met=False, sent={"push": ["17:30"]}) == []
    assert r.due(p, datetime(2026, 12, 23, 20, 5), goal_met=False, sent={"push": ["17:30"]}) == \
        [{"channel": "email", "slot": "20:00"}]
    assert r.due(p, now, goal_met=True, sent={}) == []
    assert r.due(p, datetime(2026, 12, 23, 9, 0), goal_met=False, sent={}) == []


def test_mark_sent_resets_each_day():
    log = r.mark_sent(None, DAY, "push", "10:00")
    log = r.mark_sent(log, DAY, "push", "10:00")
    assert log == {"day": "2026-12-23", "push": ["10:00"], "email": []}
    assert r.mark_sent(log, date(2026, 12, 24), "email", "20:00")["push"] == []


def test_messages_are_kind():
    texts = [r.message_ru(goal_minutes=10, minutes_today=0, next_task=None),
             r.message_ru(goal_minutes=10, minutes_today=6, next_task="ролевая игра «В баре»", streak_current=5)]
    assert "~4 мин" in texts[1] and "ролевая игра" in texts[1]
    assert scan(texts) == []


@pytest.fixture
def client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    import main
    importlib.reload(main)
    return TestClient(main.app), main


def test_api_roundtrip(client):
    c, main = client
    assert c.get("/api/reminders/u1").json()["reminders"]["push"]["enabled"] is False
    bad = c.post("/api/reminders/u1", json={"push": {"times": ["10:00", "10:15"]}})
    assert bad.status_code == 400 and "полтора" in bad.json()["detail"]
    ok = c.post("/api/reminders/u1", json={"email": {"enabled": True, "time": "15:00"}}).json()
    assert ok["reminders"]["email"] == {"enabled": True, "time": "15:00"}
    got = c.get("/api/reminders/u1").json()
    assert got["today"]["email"] == ["15:00"] and got["today"]["push"] == []
