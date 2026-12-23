"""Weekly progress report + reflection prompt (roadmap 5.2; sla §8: metacognition — «what was hard,
what will you try next week»; engagement rule 5: progress as competence, not XP).

Derived from stored records for one ISO week (Mon–Sun, the learner's local days): study days,
minutes (lesson steps + warm-up), steps done, role-play tasks completed, phrases that hold in memory
(warm-up cards with an interval ≥ 7 days), errors per category vs the week before, the week's plan
vs what happened. The learner's two reflection answers are stored per week (additive:
``settings["reflection"][language][week_start] = {"hard", "next", "at"}``).
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Callable, Dict, List, Optional, Set

QUESTIONS_RU = {"hard": "Что на этой неделе было трудным?",
                "next": "Что попробуешь на следующей неделе?"}
MAX_ANSWER = 500
STEP_RU = {"input": "диалог", "practice": "упражнения", "roleplay": "ролевая игра"}


def week_start(day: date) -> date:
    return day - timedelta(days=day.weekday())


def build(*, today: date, local_day: Callable[[Optional[str]], Optional[date]], study_days: Set[date],
          steps_by_unit: Dict[str, List[dict]], unit_titles: Dict[str, str], review_log: Dict[str, int],
          minutes_for_reviews: Callable[[int], int], srs_states: Dict[str, dict], errors: List[dict],
          category_ru: Dict[str, str], roleplay: Dict[str, dict], plan_snapshot: Optional[dict],
          reflection: Optional[dict]) -> dict:
    start = week_start(today)
    end = start + timedelta(days=7)
    prev = start - timedelta(days=7)
    in_week = lambda d: d is not None and start <= d < end  # noqa: E731
    in_prev = lambda d: d is not None and prev <= d < start  # noqa: E731

    steps = [(local_day(s.get("at")), u, s) for u, sts in steps_by_unit.items() for s in sts
             if s.get("status") in ("done", "tried")]
    steps = [(d, u, s) for d, u, s in steps if in_week(d)]
    reviews = sum(int(n or 0) for iso, n in (review_log or {}).items() if in_week(_iso(iso)))
    minutes = sum(s["minutes"] for _, _, s in steps) + minutes_for_reviews(reviews)
    tasks = [u for u, rec in (roleplay or {}).items()
             if isinstance(rec, dict) and rec.get("outcome_reached") and in_week(local_day(rec.get("at")))]

    def counts(pred):
        c: Dict[str, int] = {}
        for e in errors:
            if pred(local_day(e.get("created_at"))):
                c[e.get("error_category")] = c.get(e.get("error_category"), 0) + 1
        return c
    now_c, prev_c = counts(in_week), counts(in_prev)
    cats = sorted(set(now_c) | set(prev_c), key=lambda k: (-now_c.get(k, 0), k))
    errors_rows = [{"category": k, "category_ru": category_ru.get(k, k), "this_week": now_c.get(k, 0),
                    "last_week": prev_c.get(k, 0)} for k in cats if k]

    days = sorted(d for d in study_days if in_week(d))
    plan = None
    if plan_snapshot:
        plan = {"planned_sessions": plan_snapshot.get("sessions_per_week"), "study_days": len(days)}
    return {
        "week_start": start.isoformat(), "week_end": (end - timedelta(days=1)).isoformat(),
        "study_days": len(days), "minutes": minutes, "reviews": reviews,
        "steps": [{"unit": u, "unit_title_ru": unit_titles.get(u, u), "step": s["step"],
                   "step_ru": STEP_RU.get(s["step"], s["step"])} for _, u, s in sorted(steps, key=lambda x: x[0])],
        "tasks_done": [{"unit": u, "unit_title_ru": unit_titles.get(u, u)} for u in tasks],
        "phrases_holding": sum(1 for st in (srs_states or {}).values()
                               if isinstance(st, dict) and int(st.get("interval") or 0) >= 7 and not st.get("suspended")),
        "errors": errors_rows, "plan": plan,
        "questions": QUESTIONS_RU, "reflection": reflection or None,
    }


def _iso(text: str) -> Optional[date]:
    try:
        return date.fromisoformat(text)
    except (TypeError, ValueError):
        return None


def save_reflection(settings: dict, language: str, week: str, hard: str, nxt: str,
                    now: Optional[datetime] = None) -> dict:
    """Store the learner's answers for that week (in place); empty answers are allowed."""
    if _iso(week) is None or _iso(week).weekday() != 0:
        raise ValueError("week must be the Monday of an ISO week (YYYY-MM-DD)")
    rec = {"hard": (hard or "").strip()[:MAX_ANSWER], "next": (nxt or "").strip()[:MAX_ANSWER],
           "at": (now or datetime.now(timezone.utc)).isoformat(timespec="seconds")}
    settings.setdefault("reflection", {}).setdefault(language, {})[week] = rec
    return rec
