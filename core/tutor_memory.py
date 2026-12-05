"""Tutor memory + week plan (roadmap C.5, slice 1). Pure functions, no LLM, no I/O.

A human tutor opens a session with «last time we did X, today Y» and keeps a plan for the week.
Everything Yuji needs is already stored (step records, warm-up log, error log, free-production
evidence), so the memory is *derived*, not a new store:
- `activity_days` — the learner's local days with any study (lesson step, warm-up review, logged
  error from chat / lesson / practice, free-production use);
- `session_on` — what was done on one day: lesson steps, warm-up cards, what was hard (error
  categories of that day, most frequent first: the tutor names the difficulty, sla §5);
- `week_plan` — the remaining lesson steps of the current unit and the next units, packed into the
  sessions left this week (Mon–Sun); a session never starts a second unit (like `lesson_flow`).
  The daily goal is a minimum, not a cap (Roman 2026-12-01): a
  session takes whole steps until it reaches the goal. Engagement.md rule 2: 1–2 rest days a week,
  so the default is DEFAULT_SESSIONS_PER_WEEK study days. A spiral-review unit (C.4) goes first in
  the next session (spacing, multilingual-education §4).
Sessions are practice days, not calendar promises: the UI says «занятие 2», not «в среду».
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Dict, Iterable, List, Optional, Set

from core.lesson_flow import STEP_LABEL_RU, ROLEPLAY_MINUTES, _local_day

DEFAULT_SESSIONS_PER_WEEK = 5   # engagement.md rule 2: 1–2 automatic rest days per week
WEEKDAY_RU = ("в понедельник", "во вторник", "в среду", "в четверг", "в пятницу", "в субботу", "в воскресенье")
CATEGORY_RU = {"article": "артикль", "gender": "род", "agreement": "согласование", "ser_estar": "ser / estar",
               "tense_aspect": "время / вид", "mood": "наклонение", "preposition": "предлог",
               "clitic": "местоимение", "word_order": "порядок слов", "lexical": "слово",
               "spelling_accent": "орфография / ударение", "register": "регистр"}


def day_ru(day: date, today: date) -> str:
    """«сегодня», «вчера», «позавчера», «во вторник» (this week), else «02.12»."""
    delta = (today - day).days
    if delta == 0:
        return "сегодня"
    if delta == 1:
        return "вчера"
    if delta == 2:
        return "позавчера"
    if 0 < delta < 7:
        return WEEKDAY_RU[day.weekday()]
    return day.strftime("%d.%m")


def _errors_for(errors: Iterable[dict], language: str) -> List[dict]:
    return [e for e in errors or [] if e.get("target_language") in (None, language)]


def activity_days(settings: dict, errors: Iterable[dict], language: str, tz_offset_min: int = 0) -> Set[date]:
    """Local days with any study activity for this language."""
    settings = settings or {}
    days: Set[date] = set()
    for step in STEP_LABEL_RU:
        for rec in (settings.get(step) or {}).values():
            d = _local_day((rec or {}).get("at"), tz_offset_min)
            if d:
                days.add(d)
    for key, n in ((settings.get("srs_log") or {}).get(language) or {}).items():
        try:
            if int(n) > 0:
                days.add(date.fromisoformat(key))
        except (TypeError, ValueError):
            continue
    for e in _errors_for(errors, language):
        d = _local_day(e.get("created_at"), tz_offset_min)
        if d:
            days.add(d)
    for unit in ((settings.get("free_use") or {}).get(language) or {}).values():
        for rec in (unit or {}).values():
            d = _local_day((rec or {}).get("last_at"), tz_offset_min)
            if d:
                days.add(d)
    return days


def session_on(day: date, settings: dict, errors: Iterable[dict], language: str,
               titles: Dict[str, str], tz_offset_min: int = 0) -> dict:
    """What the learner did on one local day."""
    settings = settings or {}
    steps = []
    for step, label in STEP_LABEL_RU.items():
        for unit_id, rec in (settings.get(step) or {}).items():
            if _local_day((rec or {}).get("at"), tz_offset_min) == day:
                tried = step == "roleplay" and not rec.get("outcome_reached")
                steps.append({"unit": unit_id, "title_ru": titles.get(unit_id, unit_id), "step": step,
                              "label_ru": label + (" (начата)" if tried else ""), "at": rec.get("at")})
    steps.sort(key=lambda s: s["at"] or "")
    reviews = int(((settings.get("srs_log") or {}).get(language) or {}).get(day.isoformat(), 0) or 0)
    counts: Dict[str, int] = {}
    for e in _errors_for(errors, language):
        if _local_day(e.get("created_at"), tz_offset_min) == day:
            counts[e["error_category"]] = counts.get(e["error_category"], 0) + 1
    hard = sorted(counts, key=lambda c: (-counts[c], c))[:2]
    return {"day": day.isoformat(), "steps": steps, "reviews": reviews,
            "hard": [{"category": c, "label_ru": CATEGORY_RU.get(c, c), "count": counts[c]} for c in hard]}


def memory(settings: dict, errors: Iterable[dict], language: str, titles: Dict[str, str],
           *, today: date, tz_offset_min: int = 0) -> dict:
    """Last study day before today (what was done, what was hard) + what is already done today."""
    days = activity_days(settings, errors, language, tz_offset_min)
    before = sorted(d for d in days if d < today)
    last = None
    if before:
        d = before[-1]
        last = {**session_on(d, settings, errors, language, titles, tz_offset_min),
                "day_ru": day_ru(d, today), "days_ago": (today - d).days}
    done_today = session_on(today, settings, errors, language, titles, tz_offset_min) if today in days else None
    return {"last": last, "today": done_today, "study_days_total": len(days)}


def _queue(unit_ids: List[str], steps_by_unit: Dict[str, List[dict]], current: Optional[str],
           known: Iterable[str], titles: Dict[str, str]) -> List[dict]:
    """Remaining steps in lesson order: the current unit, then later units in course order, then
    earlier unfinished ones; units the placement test marked as known are skipped."""
    known = set(known or [])
    if current in unit_ids:
        i = unit_ids.index(current)
        order = [current] + unit_ids[i + 1:] + unit_ids[:i]
    else:
        order = list(unit_ids)
    out = []
    for u in order:
        if u != current and u in known:
            continue
        for s in steps_by_unit.get(u, []):
            if s["status"] != "done":
                out.append({"kind": "step", "unit": u, "title_ru": titles.get(u, u), "step": s["step"],
                            "label_ru": s["label_ru"], "minutes": s["minutes"]})
    return out


def week_plan(unit_ids: List[str], steps_by_unit: Dict[str, List[dict]], current: Optional[str],
              settings: dict, errors: Iterable[dict], language: str, titles: Dict[str, str], *,
              today: date, tz_offset_min: int = 0, minutes_today: int = 0,
              review_unit: Optional[dict] = None) -> dict:
    """Sessions left this week (Mon–Sun) with whole lesson steps; each reaches the daily goal."""
    settings = settings or {}
    goal = int(settings.get("daily_goal_minutes") or 10)
    per_week = int(settings.get("sessions_per_week") or DEFAULT_SESSIONS_PER_WEEK)
    per_week = min(max(per_week, 1), 7)
    week_start = today - timedelta(days=today.weekday())
    days = activity_days(settings, errors, language, tz_offset_min)
    done_before = sorted(d for d in days if week_start <= d < today)
    goal_met_today = minutes_today >= goal
    days_left = 7 - today.weekday() - (1 if goal_met_today else 0)   # today counts if not finished
    n_sessions = max(0, min(days_left, per_week - len(done_before) - (1 if goal_met_today else 0)))
    plannable = _queue(unit_ids, steps_by_unit, current,
                       ((settings.get("placement") or {}).get("suggested_known") or []), titles)
    if review_unit and review_unit.get("unit") != current:
        relearn = review_unit.get("kind") == "relearn"
        plannable.insert(0, {"kind": "review", "unit": review_unit["unit"],
                             "title_ru": titles.get(review_unit["unit"], review_unit.get("title_ru")),
                             "step": "input" if relearn else "roleplay",
                             "label_ru": "Повторить урок" if relearn else "Повторить в ролевой игре",
                             "minutes": ROLEPLAY_MINUTES})
    sessions = []
    first_is_today = not goal_met_today and n_sessions > 0
    for i in range(n_sessions):
        if not plannable:
            break
        budget = max(1, goal - minutes_today) if (i == 0 and first_is_today) else goal
        items, used = [], 0
        while plannable and used < budget:
            last_unit = next((it["unit"] for it in reversed(items) if it["kind"] == "step"), None)
            if last_unit and plannable[0]["unit"] != last_unit:
                break   # a session ends with its unit (same as lesson_flow: the next unit is a new lesson)
            used += plannable[0]["minutes"]
            items.append(plannable.pop(0))
        sessions.append({"index": i + 1, "today": i == 0 and first_is_today, "items": items, "minutes": used})
    planned_units = [it["unit"] for s in sessions for it in s["items"] if it["kind"] == "step"]
    left_units = {it["unit"] for it in plannable if it["kind"] == "step"}
    finishes = [u for u in dict.fromkeys(planned_units) if u not in left_units]
    return {"week_start": week_start.isoformat(), "sessions_per_week": per_week, "daily_goal": goal,
            "study_days_this_week": len(done_before) + (1 if today in days else 0),
            "goal_met_today": goal_met_today, "sessions": sessions,
            "finishes": [{"unit": u, "title_ru": titles.get(u, u)} for u in finishes],
            "units": list(dict.fromkeys(planned_units)), "remaining_steps": len(plannable)}


def snapshot(settings: dict, language: str, plan: dict, now_iso: str) -> bool:
    """Store the week's first proposed plan once (in place), so the weekly report (5.2) can compare
    plan vs done. Returns True if something was written."""
    weeks = settings.setdefault("week_plan", {}).setdefault(language, {})
    if plan["week_start"] in weeks:
        return False
    weeks[plan["week_start"]] = {"created_at": now_iso, "sessions": len(plan["sessions"]),
                                 "sessions_per_week": plan["sessions_per_week"], "units": plan["units"],
                                 "finishes": [f["unit"] for f in plan["finishes"]]}
    return True
