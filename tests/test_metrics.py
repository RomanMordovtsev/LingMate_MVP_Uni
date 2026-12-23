"""Roadmap 5.4: engagement (D1/D7/D30, study days per week) next to learning (errors per 100 messages)."""
from datetime import date, timedelta

from core import metrics
from core.storage import SqliteStore

TODAY = date(2026, 12, 23)


def _d(*back):
    return {TODAY - timedelta(days=b) for b in back}


def test_learner_days_from_steps_reviews_and_messages():
    s = {"input": {"u": {"at": "2026-12-01T10:00:00+00:00"}}, "srs_log": {"es": {"2026-12-02": 3, "2026-12-03": 0}}}
    msgs = [{"sender": "user", "timestamp": "2026-12-04T09:00:00+00:00"}, {"sender": "bot", "timestamp": "2026-12-05T09:00:00+00:00"}]
    assert metrics.learner_days(s, msgs) == {date(2026, 12, 1), date(2026, 12, 2), date(2026, 12, 4)}


def test_retention_windows_and_eligibility():
    users = {"a": _d(40, 39, 32, 6), "b": _d(40), "c": _d(10, 9, 2), "new": _d(0), "none": set()}
    r = metrics.retention(users, TODAY)
    assert r["learners"] == 4
    assert r["d1"] == {"returned": 2, "eligible": 3, "rate": 0.67}          # a, c returned; new not eligible
    assert r["d7"]["eligible"] == 2 and r["d7"]["returned"] == 1             # a (day 8 = 32) yes, b no; c window open
    assert r["d30"] == {"returned": 1, "eligible": 2, "rate": 0.5}              # a (day 34 = 6 ago) yes, b no


def test_weekly_rows_and_report():
    days = {"a": _d(0, 1), "b": _d(1)}
    msgs = {"a": [{"sender": "user", "timestamp": "2026-12-22T10:00:00"}] * 4, "b": []}
    errs = {"a": [{"created_at": "2026-12-22T10:00:01"}], "b": []}
    rows = metrics.weekly(days, msgs, errs, TODAY, weeks=2)
    assert rows[-1] == {"week": "2026-12-21", "active_learners": 2, "study_days_per_learner": 1.5,
                        "messages": 4, "errors_per_100_messages": 25.0}
    md = metrics.report_md(metrics.retention(days, TODAY), rows, TODAY)
    assert "D7" in md and "Ошибок на 100" in md


def test_cli_reads_a_backup(tmp_path, capsys):
    db = tmp_path / "b.sqlite3"
    st = SqliteStore(db)
    st.save_settings("u1", {"user_id": "u1"})
    st.add_message("u1", "user", "Hola", mode="free_talk")
    assert metrics.main(["--db", str(db)]) == 0
    assert "Учеников с хотя бы одним днём занятий: 1" in capsys.readouterr().out
