"""One lesson flow + daily-session split (roadmap C.3 slice 4)."""
import importlib
import os
import tempfile
from datetime import date

import pytest
from fastapi.testclient import TestClient

from core import lesson_input, practice, roleplay
from core.curriculum import curriculum
from core.lesson_flow import (current_unit, minutes_done_today, next_step, plan, split_sessions,
                              step_status, unit_steps)

UNITS = [u.id for u in curriculum("es")]
CONTENTS = {u: {"input": lesson_input.input_for("es", u), "practice": practice.practice_for("es", u),
                "roleplay": roleplay.roleplay_for("es", u)} for u in UNITS}
TODAY = date(2026, 12, 1)


def _steps(statuses, minutes=(6, 7, 8)):
    return [{"step": s, "label_ru": s, "minutes": m, "status": st, "at": None}
            for s, m, st in zip(("input", "practice", "roleplay"), minutes, statuses)]


@pytest.mark.parametrize("unit_id", UNITS)
def test_every_unit_is_a_15_25_minute_lesson_of_three_steps(unit_id):
    steps = unit_steps(unit_id, CONTENTS[unit_id], {})
    assert [s["step"] for s in steps] == ["input", "practice", "roleplay"]
    assert 15 <= sum(s["minutes"] for s in steps) <= 25, steps


def test_step_status_roleplay_needs_the_outcome():
    assert step_status("input", None) == "todo"
    assert step_status("practice", {"at": "x"}) == "done"
    assert step_status("roleplay", {"outcome_reached": False}) == "tried"
    assert step_status("roleplay", {"outcome_reached": True}) == "done"
    assert next_step(_steps(["done", "done", "tried"])) == "roleplay"
    assert next_step(_steps(["done", "done", "done"])) is None


def test_split_reaches_the_goal_with_whole_steps_and_no_cap():
    steps = _steps(["todo"] * 3)          # 6, 7, 8 minutes
    assert split_sessions(steps, 10, 10) == [["input", "practice"], ["roleplay"]]
    assert split_sessions(steps, 13, 13) == [["input", "practice"], ["roleplay"]]
    assert split_sessions(steps, 30, 30) == [["input", "practice", "roleplay"]]
    # goal smaller than any step: one whole step per day, never cut
    assert split_sessions(steps, 5, 5) == [["input"], ["practice"], ["roleplay"]]
    # 3 minutes of today's goal left: one more whole step reaches it
    assert split_sessions(steps, 10, 3) == [["input"], ["practice", "roleplay"]]


def test_goal_met_today_leaves_today_empty():
    steps = _steps(["done", "todo", "todo"])
    assert split_sessions(steps, 10, 0) == [[], ["practice", "roleplay"]]
    assert split_sessions(_steps(["done"] * 3), 10, 0) == []


def test_minutes_today_use_the_learners_local_day():
    s = _steps(["done", "tried", "todo"])
    s[0]["at"] = "2026-11-30T23:30:00+00:00"   # 00:30 on 1.12 in Madrid (UTC+1)
    s[1]["at"] = "2026-12-01T10:00:00+00:00"
    assert minutes_done_today(s, TODAY, -60) == 6 + 7
    assert minutes_done_today(s, TODAY, 0) == 7


def test_current_unit_continues_where_left_off():
    a, b, c = "u1", "u2", "u3"
    by = {a: _steps(["todo"] * 3), b: _steps(["todo"] * 3), c: _steps(["todo"] * 3)}
    assert current_unit([a, b, c], by, None) == a
    assert current_unit([a, b, c], by, {"start_unit": b}) == b
    assert current_unit([a, b, c], by, {"start_unit": a, "suggested_known": [a]}) == b
    by[c][0].update(status="done", at="2026-11-30T10:00:00+00:00")
    by[a][0].update(status="done", at="2026-11-29T10:00:00+00:00")
    assert current_unit([a, b, c], by, {"start_unit": b}) == c   # most recently touched, unfinished
    for st in by[c]:
        st.update(status="done", at="2026-11-30T10:00:00+00:00")
    assert current_unit([a, b, c], by, {"start_unit": b}) == a   # c finished → a was touched


def test_plan_on_real_units():
    u1, u2 = UNITS[0], UNITS[1]
    p = plan(UNITS, CONTENTS, {"daily_goal_minutes": 10}, today=TODAY)
    assert p["unit"] == u1 and p["next_step"] == "input" and p["today"] == ["input", "practice"]
    assert p["later"] == [["roleplay"]] and not p["goal_met"]

    settings = {"daily_goal_minutes": 10, "target_language": "es",
                "placement": {"language": "es", "start_unit": u2},
                "input": {u2: {"status": "listened", "at": "2026-12-01T09:00:00+00:00"}}}
    p = plan(UNITS, CONTENTS, settings, today=TODAY)
    assert p["unit"] == u2 and p["next_step"] == "practice"
    assert p["minutes_today"] > 0 and p["today"] in ([], ["practice"])

    settings["daily_goal_minutes"] = 60
    for k in ("practice", "roleplay"):
        settings[k] = {u2: {"outcome_reached": True, "at": "2026-12-01T09:30:00+00:00"}}
    p = plan(UNITS, CONTENTS, settings, today=TODAY)
    assert u2 in p["units_done"] and p["unit"] != u2


def test_placement_of_another_language_is_ignored():
    p = plan(UNITS, CONTENTS, {"target_language": "es", "placement": {"language": "it", "start_unit": UNITS[3]}},
             today=TODAY)
    assert p["unit"] == UNITS[0]


@pytest.fixture
def client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    import main
    importlib.reload(main)
    return TestClient(main.app)


def test_api_follows_the_steps(client):
    import main
    uid = "flow-user"
    main.store.save_settings(uid, {"user_id": uid, "target_language": "es", "daily_goal_minutes": 10})
    r = client.get(f"/api/lesson-flow/{uid}?tz_offset=-60").json()
    assert r["unit"] == UNITS[0] and r["today"] == ["input", "practice"] and r["unit_title"]
    assert [s["step"] for s in r["steps"]] == ["input", "practice", "roleplay"]

    inp = lesson_input.input_for("es", UNITS[0])
    client.post(f"/api/curriculum/es/units/{UNITS[0]}/input/finish",
                json={"user_id": uid, "results": [{"question_id": q.id, "choice": q.answer} for q in inp.questions]})
    r = client.get(f"/api/lesson-flow/{uid}?tz_offset=-60").json()
    assert r["next_step"] == "practice" and r["minutes_today"] > 0
    assert r["steps_by_unit"][UNITS[0]][0]["status"] == "done"
    # 10-minute goal is a minimum: after the dialogue (~8 min) practice still belongs to today
    assert r["today"] == ["practice"] and not r["goal_met"]
    assert client.get("/api/lesson-flow/nobody").json()["unit"] == UNITS[0]


def test_extra_minutes_count_toward_the_goal():
    base = plan(UNITS, CONTENTS, {"daily_goal_minutes": 10}, today=TODAY)
    more = plan(UNITS, CONTENTS, {"daily_goal_minutes": 10}, today=TODAY, extra_minutes_today=10)
    assert base["minutes_today"] == 0 and not base["goal_met"]
    assert more["minutes_today"] == 10 and more["goal_met"] and more["today"] == []
