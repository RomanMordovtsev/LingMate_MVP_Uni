"""Day wrap-up: 1 highlight + 1 thing to remember (roadmap 2.2; engagement.md rule 6, rule 3).

The highlight reacts to **effort and own production**, not only to correctness (engagement rule 3):
a form of the curriculum said right in free speech today beats a finished step, which beats
warm-up cards, which beat simply talking. The thing to remember is the most recent correction of
the day (the learner's own sentence → the right one, noticing first: morphosyntax §2, sla §5); with
no correction, a key phrase of the unit worked on today. Pure, derived from stored records.
"""
from __future__ import annotations

from datetime import date
from typing import Callable, Dict, List, Optional

STEP_RU = {"input": "Диалог", "practice": "Упражнения", "roleplay": "Ролевая игра"}


def _plural(n: int, one: str, few: str, many: str) -> str:
    m10, m100 = n % 10, n % 100
    if m10 == 1 and m100 != 11:
        return one
    if 2 <= m10 <= 4 and not 12 <= m100 <= 14:
        return few
    return many


def day_wrapup(*, today: date, local_day: Callable[[Optional[str]], Optional[date]],
               steps_by_unit: Dict[str, List[dict]], unit_titles: Dict[str, str],
               free_use: Dict[str, Dict[str, dict]], grammar_labels: Dict[tuple, str],
               errors: List[dict], reviews_today: int, messages_today: int,
               unit_chunks: Dict[str, List[str]]) -> Optional[dict]:
    """None when nothing was done today. Otherwise
    {"highlight_ru": str, "remember": {"original", "corrected", "explanation"} | {"chunk"} | None}."""
    clean = [(rec.get("last_clean_at") or "", unit, gid)
             for unit, points in (free_use or {}).items() for gid, rec in points.items()
             if local_day(rec.get("last_clean_at")) == today]
    steps = [(s.get("at") or "", unit, s["step"]) for unit, sts in steps_by_unit.items() for s in sts
             if s.get("status") in ("done", "tried") and local_day(s.get("at")) == today]
    todays_errors = [e for e in errors if local_day(e.get("created_at")) == today]
    if not (clean or steps or reviews_today or messages_today):
        return None

    if clean:
        _, unit, gid = max(clean)
        label = grammar_labels.get((unit, gid), gid)
        highlight = f"Сегодня в твоей речи без подсказки и без ошибки прозвучало: {label}. Так форма и закрепляется ✓"
    elif steps:
        _, unit, step = max(steps)
        highlight = f"Сегодня пройден шаг «{STEP_RU.get(step, step)}» в уроке «{unit_titles.get(unit, unit)}»."
        if len(steps) > 1:
            highlight += f" Всего шагов за день: {len(steps)}."
    elif reviews_today:
        highlight = (f"Сегодня в разминке: {reviews_today} "
                     f"{_plural(reviews_today, 'карточка', 'карточки', 'карточек')} — так фразы и остаются в памяти.")
    else:
        highlight = (f"Сегодня в разговоре с Юдзи: {messages_today} "
                     f"{_plural(messages_today, 'сообщение', 'сообщения', 'сообщений')} — это живая практика.")

    remember = None
    if todays_errors:
        e = todays_errors[-1]
        remember = {"original": e.get("original", ""), "corrected": e.get("corrected", ""),
                    "explanation": e.get("explanation", "")}
    else:
        unit = (max(steps)[1] if steps else (max(clean)[1] if clean else None))
        chunks = unit_chunks.get(unit) or []
        if chunks:
            remember = {"chunk": chunks[0]}
    return {"highlight_ru": highlight, "remember": remember}
