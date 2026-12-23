"""Reminder schedule + settings (roadmap 2.4 slice a: pure logic, no sending yet).

Roman's decision (2026-11-01): web → browser push (3–4 gentle reminders spread over the day,
skipped once the daily goal is done); both web and app → **one email a day** at a time the
learner picks (default options ~15:00 after lunch or ~20:00 at home). Settings: on/off per channel,
quiet hours, times. Tone: engagement.md rule 3–4 (refer to the learner's own goal and next task,
never guilt) — the texts are checked with ``persona.scan`` in the tests.

Opt-in: every channel is off until the learner turns it on (engagement rule 4: opt-in, easy to snooze).
Times are the learner's local "HH:MM"; the caller passes local time (tz offset as elsewhere).
"""
from __future__ import annotations

from datetime import date, datetime, time
from typing import Dict, List, Optional

DEFAULTS = {
    "push": {"enabled": False, "times": ["10:00", "13:30", "17:30", "20:30"]},
    "email": {"enabled": False, "time": "20:00"},
    "quiet": {"start": "22:00", "end": "08:00"},
    "snooze_until": None,          # ISO date: no reminders up to and including this day
}
EMAIL_TIME_OPTIONS = ["15:00", "20:00"]
MAX_PUSH = 4
MIN_GAP_MIN = 90                   # pushes at least 1.5 h apart


def _hm(text: str) -> time:
    h, m = str(text).split(":")
    t = time(int(h), int(m))
    return t


def _minutes(t: time) -> int:
    return t.hour * 60 + t.minute


def in_quiet(t: time, quiet: dict) -> bool:
    start, end = _minutes(_hm(quiet["start"])), _minutes(_hm(quiet["end"]))
    now = _minutes(t)
    if start == end:
        return False
    return start <= now < end if start < end else (now >= start or now < end)


class ReminderError(ValueError):
    pass


def normalize(raw: Optional[dict]) -> dict:
    """Merge with defaults and validate; raises ReminderError with a Russian message."""
    raw = raw or {}
    out = {"push": {**DEFAULTS["push"], **(raw.get("push") or {})},
           "email": {**DEFAULTS["email"], **(raw.get("email") or {})},
           "quiet": {**DEFAULTS["quiet"], **(raw.get("quiet") or {})},
           "snooze_until": raw.get("snooze_until", DEFAULTS["snooze_until"])}
    try:
        times = sorted({_hm(t) for t in out["push"]["times"]})
        _hm(out["email"]["time"]), _hm(out["quiet"]["start"]), _hm(out["quiet"]["end"])
        if out["snooze_until"]:
            date.fromisoformat(out["snooze_until"])
    except (ValueError, TypeError, AttributeError):
        raise ReminderError("Время в формате ЧЧ:ММ, например 20:00.")
    if len(times) > MAX_PUSH:
        raise ReminderError(f"Не больше {MAX_PUSH} напоминаний в день.")
    for a, b in zip(times, times[1:]):
        if _minutes(b) - _minutes(a) < MIN_GAP_MIN:
            raise ReminderError("Между напоминаниями — хотя бы полтора часа.")
    out["push"]["times"] = [t.strftime("%H:%M") for t in times]
    out["push"]["enabled"] = bool(out["push"]["enabled"])
    out["email"]["enabled"] = bool(out["email"]["enabled"])
    return out


def day_plan(prefs: dict, day: date) -> Dict[str, List[str]]:
    """The day's slots per channel (quiet hours and snooze removed), before the goal check."""
    if prefs.get("snooze_until") and day <= date.fromisoformat(prefs["snooze_until"]):
        return {"push": [], "email": []}
    quiet = prefs["quiet"]
    push = [t for t in prefs["push"]["times"] if prefs["push"]["enabled"] and not in_quiet(_hm(t), quiet)]
    email = [prefs["email"]["time"]] if prefs["email"]["enabled"] and not in_quiet(_hm(prefs["email"]["time"]), quiet) else []
    return {"push": push, "email": email}


def due(prefs: dict, now_local: datetime, *, goal_met: bool, sent: Dict[str, List[str]]) -> List[dict]:
    """What to send now: [{"channel", "slot"}]. A slot is due once its time has passed (latest
    missed slot only — no burst after the server slept), never after the daily goal is done, and
    never twice (`sent` = slots already sent today per channel)."""
    if goal_met:
        return []
    plan = day_plan(prefs, now_local.date())
    now = _minutes(now_local.time())
    out = []
    for channel, slots in plan.items():
        passed = [s for s in slots if _minutes(_hm(s)) <= now]
        if passed and passed[-1] not in (sent or {}).get(channel, []):
            out.append({"channel": channel, "slot": passed[-1]})
    return out


def message_ru(*, goal_minutes: int, minutes_today: int, next_task: Optional[str], streak_current: int = 0) -> str:
    """Short, kind, about the learner's own goal and next task (engagement rules 3–4)."""
    left = max(0, goal_minutes - minutes_today)
    if minutes_today and left:
        text = f"Ещё ~{left} мин — и твоя цель на сегодня готова."
    else:
        text = f"Найдётся {goal_minutes} мин для Юдзи?"
    if next_task:
        text += f" Дальше: {next_task}."
    if streak_current >= 3:
        text += f" Серия уже {streak_current} дн. — Юдзи на месте."
    return text


def mark_sent(log: Optional[dict], day: date, channel: str, slot: str) -> dict:
    """Today's sent slots {"day", "push": [...], "email": [...]}; a new day starts empty."""
    log = dict(log or {})
    if log.get("day") != day.isoformat():
        log = {"day": day.isoformat(), "push": [], "email": []}
    if slot not in log.setdefault(channel, []):
        log[channel] = log[channel] + [slot]
    return log
