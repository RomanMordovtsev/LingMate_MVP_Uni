"""Roadmap 2.1: forgiving streak (rest days), totals never reset. Pure + API shape + UI texts."""
import importlib
import os
import re
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from core import streak
from core.persona import scan

HTML = (Path(__file__).resolve().parent.parent / "static" / "index.html").read_text(encoding="utf-8")
WED = date(2026, 12, 23)          # Wednesday; Monday = 21.12


def _d(*days):
    return {date(2026, 12, d) for d in days}


def test_study_days_from_all_sources():
    days = streak.study_days([date(2026, 12, 1), None], {"2026-12-02": 3, "2026-12-03": 0, "bad": 1},
                             [date(2026, 12, 4)])
    assert days == _d(1, 2, 4)


def test_consecutive_days_and_today_still_running():
    assert streak.summary(_d(21, 22, 23), WED)["current"] == 3
    s = streak.summary(_d(21, 22), WED)        # nothing yet today: not a break
    assert s["current"] == 2 and s["today_done"] is False


def test_two_rest_days_per_week_bridge_the_gap():
    # Thu 17, Fri 18 practised; Sat 19 + Sun 20 rest (week 51); Mon 21, Tue 22 practised
    s = streak.summary(_d(17, 18, 21, 22), WED)
    assert s["current"] == 4 and s["rest_left_this_week"] == 2
    # three missed days in one week break it: 14 (Mon) … 18 (Fri) missing 15, 16, 17
    s = streak.summary(_d(14, 18, 21, 22), WED)
    assert s["current"] == 3          # 18, 21, 22 (19+20 bridged); 15-17 = 3 misses in week 51 → stop
    s = streak.summary(_d(21, 23), WED)     # Tue 22 missed = one rest day used this week
    assert s["current"] == 2 and s["rest_left_this_week"] == 1


def test_totals_never_reset_and_best_is_kept():
    long_run = {date(2026, 11, 2) + timedelta(days=i) for i in range(10)}     # 2–11 Nov
    s = streak.summary(long_run | _d(22), WED)
    assert s["total_days"] == 11 and s["best"] == 10 and s["current"] == 1
    assert streak.summary(set(), WED) == {"current": 0, "best": 0, "total_days": 0,
                                          "today_done": False, "rest_left_this_week": 2}
    # a new learner who starts on Wednesday has not «missed» Monday and Tuesday
    assert streak.summary(_d(23), WED)["rest_left_this_week"] == 2
    assert streak.summary(_d(24), WED)["total_days"] == 0      # future days ignored


@pytest.fixture
def client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    import main
    importlib.reload(main)
    return TestClient(main.app), main


def test_lesson_flow_has_streak(client):
    c, main = client
    today = date.today()
    main.store.save_settings("u1", {"user_id": "u1", "target_language": "es", "daily_goal_minutes": 10,
                                    "srs_log": {"es": {(today - timedelta(days=1)).isoformat(): 4}}})
    c.post("/api/chat", json={"user_id": "u1", "message": "No estoy en la línea."})
    tz = -int(datetime.now().astimezone().utcoffset().total_seconds() // 60)   # the test machine's own zone
    st = c.get(f"/api/lesson-flow/u1?language=es&tz_offset={tz}").json()["streak"]
    assert st["current"] == 2 and st["today_done"] is True and st["total_days"] == 2


def test_ui_streak_texts_are_kind():
    assert "streakText(f.streak)" in HTML and "function daysWord" in HTML
    body = HTML[HTML.index("function streakText"):HTML.index("function cardsWord")]
    texts = re.findall(r"'([^']{6,})'", body)
    assert texts and scan(texts) == []
    assert "потеряешь" not in body and "сгорит" not in body
