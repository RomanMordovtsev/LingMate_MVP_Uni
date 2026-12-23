"""Forgiving streak + totals that never reset (roadmap 2.1; engagement.md rules 1–2).

A **study day** = the learner practised at all that local day: a lesson step (dialogue, practice,
role-play), a warm-up review or a free-talk message. The daily goal stays a minimum, never a cap
(Roman 2026-12-01), and is shown next to the streak, but a short day still counts: the streak
rewards showing up, the goal is the learner's own commitment (engagement rule 1).

**Rest days:** up to ``REST_DAYS_PER_WEEK`` days without practice per calendar week (Mon–Sun) are
taken automatically and do not break the streak (engagement rule 2). Today never breaks it: it
is still running. Rest days don't add to the streak. **Totals** (study days, best streak) are
derived from all history and never go down.

Pure: everything is derived from stored records, nothing new to keep in sync.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Dict, Iterable, Optional, Set

REST_DAYS_PER_WEEK = 2


def study_days(step_days: Iterable[Optional[date]], review_log: Dict[str, int],
               message_days: Iterable[Optional[date]] = ()) -> Set[date]:
    days = {d for d in step_days if d} | {d for d in message_days if d}
    for iso, n in (review_log or {}).items():
        try:
            if int(n) > 0:
                days.add(date.fromisoformat(iso))
        except (TypeError, ValueError):
            continue
    return days


def _week(d: date):
    return d.isocalendar()[:2]


def _run_ending(days: Set[date], end: date, rest: int) -> int:
    """Streak length (study days) of the run that ends on `end`, walking back with rest days."""
    count, used, d = 0, {}, end
    earliest = min(days) if days else end
    while d >= earliest:
        if d in days:
            count += 1
        else:
            wk = _week(d)
            if used.get(wk, 0) >= rest:
                break
            used[wk] = used.get(wk, 0) + 1
        d -= timedelta(days=1)
    return count


def summary(days: Set[date], today: date, rest: int = REST_DAYS_PER_WEEK) -> dict:
    """{"current", "best", "total_days", "today_done", "rest_left_this_week"}."""
    days = {d for d in days if d <= today}
    start = today if today in days else today - timedelta(days=1)
    current = _run_ending(days, start, rest) if days else 0
    # rest days already taken this week inside the current run (today excluded: still running)
    # (days before the learner's very first study day are not «missed»)
    monday = max(today - timedelta(days=today.weekday()), min(days) if days else today)
    missed = sum(1 for i in range((today - monday).days) if monday + timedelta(days=i) not in days)
    best = 0
    for d in sorted(days):
        if d + timedelta(days=1) in days:
            continue                     # only score each run at its last day
        best = max(best, _run_ending(days, d, rest))
    return {"current": current, "best": max(best, current), "total_days": len(days),
            "today_done": today in days, "rest_left_this_week": max(0, rest - missed)}
