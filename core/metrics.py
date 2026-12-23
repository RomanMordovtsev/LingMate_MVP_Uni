"""Engagement metrics next to learning metrics (roadmap 5.4; engagement.md rule 9:
«engagement that doesn't move learning is not success»).

    python -m core.metrics                                  # local database (LINGMATE_DB_PATH or default)
    python -m core.metrics --db backups/lingmate-2026-12-23.sqlite3

Prints a short Markdown report: learners, D1 / D7 / D30 return, study days per week, and the
learning side — errors per 100 own messages per week. Read-only; nothing is stored. Run it on a
backup (core.export_db) to measure the hosted instance without touching it.

Definitions (small groups → windows, not single days):
* study day = any lesson step, warm-up review or own chat message that UTC day;
* D1 = studied on the day after the first study day; D7 = studied on any day 7–13 days after it
  (the second week); D30 = any day 30–36 days after it. Only learners whose window is over count.
"""
from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta, timezone
from typing import Dict, Iterable, List, Optional, Set

STEPS = ("input", "practice", "roleplay")
WINDOWS = {"d1": (1, 1), "d7": (7, 13), "d30": (30, 36)}


def _day(at: Optional[str]) -> Optional[date]:
    if not at:
        return None
    try:
        dt = datetime.fromisoformat(str(at))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.astimezone()          # naive = the server's local time (see lesson_flow._local_day)
    return dt.astimezone(timezone.utc).date()


def learner_days(settings: dict, messages: Iterable[dict]) -> Set[date]:
    days: Set[date] = set()
    for step in STEPS:
        for rec in ((settings or {}).get(step) or {}).values():
            if isinstance(rec, dict) and _day(rec.get("at")):
                days.add(_day(rec["at"]))
    for log in ((settings or {}).get("srs_log") or {}).values():
        for iso, n in (log or {}).items():
            try:
                if int(n) > 0:
                    days.add(date.fromisoformat(iso))
            except (TypeError, ValueError):
                pass
    for m in messages or []:
        if m.get("sender") == "user" and _day(m.get("timestamp")):
            days.add(_day(m["timestamp"]))
    return days


def retention(days_by_user: Dict[str, Set[date]], today: date) -> dict:
    out = {"learners": sum(bool(d) for d in days_by_user.values())}
    for key, (lo, hi) in WINDOWS.items():
        eligible = returned = 0
        for days in days_by_user.values():
            if not days:
                continue
            first = min(days)
            if first + timedelta(days=hi) >= today:
                continue                         # window not over yet
            eligible += 1
            returned += any(first + timedelta(days=k) in days for k in range(lo, hi + 1))
        out[key] = {"returned": returned, "eligible": eligible,
                    "rate": round(returned / eligible, 2) if eligible else None}
    return out


def _monday(d: date) -> date:
    return d - timedelta(days=d.weekday())


def weekly(days_by_user: Dict[str, Set[date]], msgs_by_user: Dict[str, List[dict]],
           errors_by_user: Dict[str, List[dict]], today: date, weeks: int = 4) -> List[dict]:
    """Last `weeks` ISO weeks, oldest first: active learners, study days per active learner,
    own messages, errors per 100 own messages."""
    rows = []
    for w in range(weeks - 1, -1, -1):
        start = _monday(today) - timedelta(weeks=w)
        end = start + timedelta(days=7)
        in_week = lambda d: d is not None and start <= d < end  # noqa: E731
        active = {u: sum(in_week(d) for d in days) for u, days in days_by_user.items()}
        active = {u: n for u, n in active.items() if n}
        msgs = sum(1 for ms in msgs_by_user.values() for m in ms
                   if m.get("sender") == "user" and in_week(_day(m.get("timestamp"))))
        errs = sum(1 for es in errors_by_user.values() for e in es if in_week(_day(e.get("created_at"))))
        rows.append({"week": start.isoformat(), "active_learners": len(active),
                     "study_days_per_learner": round(sum(active.values()) / len(active), 1) if active else None,
                     "messages": msgs, "errors_per_100_messages": round(100 * errs / msgs, 1) if msgs else None})
    return rows


def report_md(ret: dict, rows: List[dict], today: date) -> str:
    def pct(x):
        return "—" if x is None else f"{round(100 * x)}%"
    lines = [f"# LingMate: вовлечённость и учёба на {today.isoformat()}", "",
             f"Учеников с хотя бы одним днём занятий: {ret['learners']}", "",
             "| Возврат | Вернулись | Из скольких | Доля |", "|---|---|---|---|"]
    for key, label in (("d1", "D1 (на следующий день)"), ("d7", "D7 (вторая неделя)"), ("d30", "D30 (через месяц)")):
        r = ret[key]
        lines.append(f"| {label} | {r['returned']} | {r['eligible']} | {pct(r['rate'])} |")
    lines += ["", "| Неделя с | Активных | Дней занятий на ученика | Сообщений | Ошибок на 100 сообщений |",
              "|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['week']} | {r['active_learners']} | {r['study_days_per_learner'] or '—'} | "
                     f"{r['messages']} | {r['errors_per_100_messages'] if r['errors_per_100_messages'] is not None else '—'} |")
    lines += ["", "Ошибки на 100 сообщений — грубая мера: меньше = точнее, но и сложность фраз растёт (5.9)."]
    return "\n".join(lines) + "\n"


def collect(store, user_ids: Iterable[str]):
    days, msgs, errs = {}, {}, {}
    for uid in user_ids:
        m = store.get_history(uid, limit=10 ** 6)
        msgs[uid], errs[uid] = m, store.get_errors(uid)
        days[uid] = learner_days(store.get_settings(uid) or {}, m)
    return days, msgs, errs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="LingMate engagement + learning metrics (roadmap 5.4)")
    ap.add_argument("--db", help="SQLite file (default: LINGMATE_DB_PATH or data/lingmate.sqlite3)")
    args = ap.parse_args(argv)
    from core.storage import DB_PATH, SqliteStore
    import os
    store = SqliteStore(args.db or os.getenv("LINGMATE_DB_PATH") or DB_PATH)
    with store._conn() as conn:
        ids = [r[0] for r in conn.execute("SELECT user_id FROM user_settings UNION SELECT user_id FROM messages")]
    today = datetime.now(timezone.utc).date()
    days, msgs, errs = collect(store, ids)
    print(report_md(retention(days, today), weekly(days, msgs, errs, today), today), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
