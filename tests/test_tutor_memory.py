"""Tutor memory + week plan (roadmap C.5 slice 1)."""
import importlib
import os
import tempfile
from datetime import date

import pytest
from fastapi.testclient import TestClient

from core import lesson_input, practice, roleplay
from core.curriculum import curriculum
from core.lesson_flow import unit_steps
from core.tutor_memory import (activity_days, day_ru, memory, session_on, snapshot, week_plan)

UNITS = [u.id for u in curriculum("es")]
TITLES = {u.id: u.title_ru for u in curriculum("es")}
CONTENTS = {u: {"input": lesson_input.input_for("es", u), "practice": practice.practice_for("es", u),
                "roleplay": roleplay.roleplay_for("es", u)} for u in UNITS}
THU = date(2026, 12, 3)   # Thursday


def _steps(settings):
    return {u: unit_steps(u, CONTENTS[u], settings) for u in UNITS}


def _settings(**kw):
    return {"target_language": "es", "daily_goal_minutes": 10, **kw}


def test_day_labels():
    assert day_ru(THU, THU) == "сегодня"
    assert day_ru(date(2026, 12, 2), THU) == "вчера"
    assert day_ru(date(2026, 12, 1), THU) == "позавчера"
    assert day_ru(date(2026, 11, 30), THU) == "в понедельник"
    assert day_ru(date(2026, 11, 20), THU) == "20.11"


def test_activity_days_from_steps_reviews_errors_and_free_use():
    s = _settings(input={UNITS[0]: {"at": "2026-11-30T10:00:00"}},
                  srs_log={"es": {"2026-12-01": 4, "2026-12-02": 0}},
                  free_use={"es": {UNITS[0]: {"g": {"last_at": "2026-11-28T09:00:00"}}}})
    errors = [{"error_category": "gender", "created_at": "2026-11-29T20:00:00", "target_language": "es"},
              {"error_category": "gender", "created_at": "2026-11-27T20:00:00", "target_language": "it"}]
    assert activity_days(s, errors, "es") == {date(2026, 11, 30), date(2026, 12, 1), date(2026, 11, 28),
                                              date(2026, 11, 29)}


def test_local_day_uses_the_learners_timezone():
    s = _settings(input={UNITS[0]: {"at": "2026-12-02T23:30:00+00:00"}})
    assert activity_days(s, [], "es", tz_offset_min=-60) == {THU}      # Madrid: 00:30 on Thursday


def test_memory_names_last_session_and_what_was_hard():
    s = _settings(input={UNITS[0]: {"at": "2026-12-01T18:00:00"}},
                  practice={UNITS[0]: {"at": "2026-12-01T18:10:00"}},
                  roleplay={UNITS[1]: {"at": "2026-11-28T18:00:00", "outcome_reached": False}},
                  srs_log={"es": {"2026-12-01": 6}})
    errors = [{"error_category": c, "created_at": "2026-12-01T18:05:00"} for c in ("ser_estar", "gender", "ser_estar")]
    m = memory(s, errors, "es", TITLES, today=THU)
    last = m["last"]
    assert last["day"] == "2026-12-01" and last["day_ru"] == "позавчера" and last["days_ago"] == 2
    assert [x["step"] for x in last["steps"]] == ["input", "practice"]
    assert last["steps"][0]["title_ru"] == TITLES[UNITS[0]]
    assert last["reviews"] == 6
    assert [h["category"] for h in last["hard"]] == ["ser_estar", "gender"]
    assert m["today"] is None and m["study_days_total"] == 2
    tried = session_on(date(2026, 11, 28), s, [], "es", TITLES)["steps"][0]
    assert tried["label_ru"].endswith("(начата)")


def test_memory_for_a_new_learner_is_empty():
    m = memory({}, [], "es", TITLES, today=THU)
    assert m == {"last": None, "today": None, "study_days_total": 0}


def test_week_plan_packs_whole_steps_into_the_sessions_left():
    s = _settings()
    w = week_plan(UNITS, _steps(s), UNITS[0], s, [], "es", TITLES, today=THU)
    # Thursday, nothing done this week: Thu..Sun = 4 days left < 5 sessions a week
    assert len(w["sessions"]) == 4 and w["sessions"][0]["today"]
    for sess, nxt in zip(w["sessions"], w["sessions"][1:]):   # goal reached, or the unit ended
        assert sess["minutes"] >= 10 or sess["items"][-1]["unit"] != nxt["items"][0]["unit"]
    assert len({it["unit"] for sess in w["sessions"] for it in sess["items"][:1]}) >= 2
    assert all(len({it["unit"] for it in sess["items"]}) == 1 for sess in w["sessions"])
    first = w["sessions"][0]["items"]
    assert [it["step"] for it in first] == ["input", "practice"] and first[0]["unit"] == UNITS[0]
    assert w["finishes"][0]["unit"] == UNITS[0] and w["units"][:2] == UNITS[:2]
    assert w["week_start"] == "2026-11-30"


def test_week_plan_counts_study_days_and_goal_met_today():
    s = _settings(daily_goal_minutes=10,
                  input={UNITS[0]: {"at": "2026-12-01T10:00:00"}},
                  practice={UNITS[0]: {"at": "2026-12-02T10:00:00"}},
                  srs_log={"es": {"2026-11-30": 3, "2026-12-03": 30}})
    w = week_plan(UNITS, _steps(s), UNITS[0], s, [], "es", TITLES, today=THU, minutes_today=10)
    # 3 days before today + today done = 4 of 5 → one session left, and it is not today
    assert w["study_days_this_week"] == 4 and w["goal_met_today"]
    assert len(w["sessions"]) == 1 and not w["sessions"][0]["today"]
    assert w["sessions"][0]["items"][0]["step"] == "roleplay"


def test_sessions_per_week_setting_and_sunday():
    s = _settings(sessions_per_week=7)
    sun = date(2026, 12, 6)
    assert len(week_plan(UNITS, _steps(s), UNITS[0], s, [], "es", TITLES, today=sun)["sessions"]) == 1
    assert week_plan(UNITS, _steps(s), UNITS[0], s, [], "es", TITLES, today=sun, minutes_today=10)["sessions"] == []


def test_review_unit_goes_first_and_known_units_are_skipped():
    s = _settings(placement={"suggested_known": [UNITS[1]]})
    rv = {"unit": UNITS[3], "title_ru": "x", "kind": "relearn", "reasons_ru": []}
    w = week_plan(UNITS, _steps(s), UNITS[0], s, [], "es", TITLES, today=date(2026, 11, 30), review_unit=rv)
    first = w["sessions"][0]["items"][0]
    assert first["kind"] == "review" and first["unit"] == UNITS[3] and first["label_ru"] == "Повторить урок"
    assert UNITS[1] not in w["units"]


def test_snapshot_is_written_once_per_week():
    s = _settings()
    w = week_plan(UNITS, _steps(s), UNITS[0], s, [], "es", TITLES, today=THU)
    assert snapshot(s, "es", w, "2026-12-03T10:00:00")
    assert not snapshot(s, "es", w, "2026-12-03T11:00:00")
    snap = s["week_plan"]["es"]["2026-11-30"]
    assert snap["created_at"] == "2026-12-03T10:00:00" and snap["sessions"] == 4


@pytest.fixture
def client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    import main
    importlib.reload(main)
    return TestClient(main.app)


def test_api_returns_memory_and_week(client):
    import main
    uid = "mem-user"
    main.store.save_settings(uid, {"user_id": uid, "target_language": "es", "daily_goal_minutes": 10,
                                   "input": {UNITS[0]: {"at": "2020-01-01T10:00:00"}}})
    r = client.get(f"/api/lesson-flow/{uid}?tz_offset=-60").json()
    assert r["memory"]["last"]["steps"][0]["step"] == "input"
    assert r["week"]["sessions"] and r["week"]["sessions"][0]["items"][0]["step"] == "practice"
    stored = main.store.get_settings(uid)["week_plan"]["es"]
    assert list(stored) == [r["week"]["week_start"]]
    nobody = client.get("/api/lesson-flow/nobody").json()
    assert nobody["memory"]["last"] is None and "week_plan" not in (main.store.get_settings("nobody") or {})
