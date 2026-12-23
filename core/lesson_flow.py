"""One lesson flow per unit + daily-session split (roadmap C.3 slice 4).

A unit is taught as one tutor lesson in a fixed order of steps:
dialogue (input + noticing) → controlled practice → role-play (task).
The lesson takes 15–25 min, so it is split into daily sessions that reach the
learner's own daily goal (engagement.md rule 1: the learner sets it), with at
least one whole step per session (a step is never cut in the middle).
The daily goal is a minimum, not a cap (Roman 2026-12-01): «today» is what reaches
the goal; the UI always offers the next step right away, with no upper limit.

Pure functions, no I/O: the step records come from settings["input" |
"practice" | "roleplay"][unit_id] written by the step endpoints.
A unit whose steps are all done is «пройден в уроке», not mastered:
mastery needs free-production evidence (C.4, sla §6).
"""
from __future__ import annotations

import math
from datetime import date, datetime, timedelta, timezone
from typing import Dict, Iterable, List, Optional

STEP_ORDER = ("input", "practice", "roleplay")
STEP_LABEL_RU = {"input": "Диалог", "practice": "Упражнения", "roleplay": "Ролевая игра"}
ROLEPLAY_MINUTES = 8   # task + post-task summary; no stored content size to estimate from


def step_minutes(step: str, content) -> int:
    """Rough time estimate from the stored content (min 2 minutes)."""
    if step == "input":
        est = 1 + 0.4 * len(content.lines) + 0.7 * len(content.questions)
    elif step == "practice":
        est = 1.0 * len(content.exercises)
    else:
        est = ROLEPLAY_MINUTES
    return max(2, int(math.ceil(est)))


def step_status(step: str, rec: Optional[dict]) -> str:
    """done | tried | todo. A role-play counts as done only when the outcome was reached."""
    if not rec:
        return "todo"
    if step == "roleplay":
        return "done" if rec.get("outcome_reached") else "tried"
    return "done"


def _local_day(at: Optional[str], tz_offset_min: int) -> Optional[date]:
    """`tz_offset_min` as in JS getTimezoneOffset(): UTC − local, in minutes (Madrid winter = −60)."""
    if not at:
        return None
    try:
        dt = datetime.fromisoformat(at)
    except ValueError:
        return None
    if dt.tzinfo is None:
        # Naive stamps come from the store's datetime.now(): the SERVER's local time (UTC on Render,
        # Madrid time on Roman's laptop). Reading them as UTC put a chat message at 00:20 CET on
        # the previous day.
        dt = dt.astimezone()
    return (dt.astimezone(timezone.utc) - timedelta(minutes=tz_offset_min)).date()


def unit_steps(unit_id: str, contents: Dict[str, object], settings: dict) -> List[dict]:
    """Steps of one unit in lesson order; `contents` = step → content object (missing step = skipped)."""
    out = []
    for step in STEP_ORDER:
        content = contents.get(step)
        if content is None:
            continue
        rec = (settings.get(step) or {}).get(unit_id)
        out.append({"step": step, "label_ru": STEP_LABEL_RU[step],
                    "minutes": step_minutes(step, content),
                    "status": step_status(step, rec), "at": (rec or {}).get("at")})
    return out


def next_step(steps: List[dict]) -> Optional[str]:
    """First step in lesson order that is not done (a tried role-play stays next)."""
    return next((s["step"] for s in steps if s["status"] != "done"), None)


def split_sessions(steps: List[dict], daily_goal: int, budget_today: int) -> List[List[str]]:
    """Remaining steps (in order) packed into sessions. The daily goal is a minimum (Roman
    2026-12-01): a session takes whole steps until it reaches the goal (today: what is left of
    it), so it may run longer, never shorter. Today is empty once the goal is met; the UI still
    offers the next step at once, with no upper limit."""
    remaining = [s for s in steps if s["status"] != "done"]
    sessions: List[List[str]] = []
    budget = budget_today
    while remaining:
        cur, used = [], 0
        while remaining and used < budget:
            used += remaining[0]["minutes"]
            cur.append(remaining.pop(0)["step"])
        sessions.append(cur)
        budget = daily_goal
    return sessions


def minutes_done_today(all_steps: Iterable[dict], today: date, tz_offset_min: int) -> int:
    return sum(s["minutes"] for s in all_steps
               if s["status"] in ("done", "tried") and _local_day(s.get("at"), tz_offset_min) == today)


def current_unit(unit_ids: List[str], steps_by_unit: Dict[str, List[dict]],
                 placement: Optional[dict]) -> Optional[str]:
    """Continue where the learner left off: the most recently touched unfinished unit; otherwise
    the first untouched unit from the placement start, skipping units the test marked as known."""
    unfinished = [u for u in unit_ids if steps_by_unit.get(u) and next_step(steps_by_unit[u])]
    touched = [(max(s["at"] for s in steps_by_unit[u] if s["at"]), u)
               for u in unfinished if any(s["at"] for s in steps_by_unit[u])]
    if touched:
        return max(touched)[1]
    start = (placement or {}).get("start_unit")
    known = set((placement or {}).get("suggested_known") or [])
    begin = unit_ids.index(start) if start in unit_ids else 0
    for u in unit_ids[begin:]:
        if u in unfinished and u not in known:
            return u
    return next((u for u in unit_ids if u in unfinished), None)


def plan(unit_ids: List[str], contents_by_unit: Dict[str, Dict[str, object]], settings: dict,
         *, today: date, tz_offset_min: int = 0, extra_minutes_today: int = 0) -> dict:
    """Today's lesson plan: current unit, its steps, today's steps and the following sessions.
    `extra_minutes_today` = other study done today that counts toward the goal (warm-up review,
    Roman 2026-12-02: «разминка — тоже часть занятий»)."""
    settings = settings or {}
    daily_goal = int(settings.get("daily_goal_minutes") or 10)
    steps_by_unit = {u: unit_steps(u, contents_by_unit.get(u, {}), settings) for u in unit_ids}
    done_today = (minutes_done_today([s for st in steps_by_unit.values() for s in st], today, tz_offset_min)
                  + max(0, int(extra_minutes_today)))
    budget = max(0, daily_goal - done_today)
    placement = settings.get("placement")
    if placement and placement.get("language") not in (None, settings.get("target_language")):
        placement = None
    unit = current_unit(unit_ids, steps_by_unit, placement)
    units_done = [u for u in unit_ids if steps_by_unit[u] and next_step(steps_by_unit[u]) is None]
    base = {"daily_goal": daily_goal, "minutes_today": done_today, "goal_met": done_today >= daily_goal,
            "units_done": units_done,
            "steps_by_unit": {u: [{k: s[k] for k in ("step", "status")} for s in st]
                              for u, st in steps_by_unit.items()}}
    if unit is None:
        return {**base, "unit": None, "steps": [], "next_step": None, "today": [], "later": []}
    steps = steps_by_unit[unit]
    sessions = split_sessions(steps, daily_goal, budget)
    return {**base, "unit": unit, "steps": steps, "next_step": next_step(steps),
            "today": sessions[0] if sessions else [], "later": sessions[1:],
            "lesson_minutes": sum(s["minutes"] for s in steps)}
