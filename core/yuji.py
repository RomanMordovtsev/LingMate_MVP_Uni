"""Yuji's reactions (roadmap 2.3): a state + one short line for «Сегодня», tied to effort and
milestones, never guilt (engagement.md rule 3; sla §2: pride moments, no shame for breaks).

States map to badges drawn over the existing face icon (static/yuji/<state>.svg): greeting,
thinking, celebrating, encouraging. Yuji speaks of himself in the masculine (persona guide) and
addresses the learner without gendered past forms. Occasionally (on a greeting) he adds a short
«how languages are learned» fact from the course readings, one per day, rotating.
"""
from __future__ import annotations

from datetime import date
from typing import Optional, Set

STATES = ("greeting", "thinking", "celebrating", "encouraging")
MILESTONES = (3, 7, 14, 30, 50, 100, 200, 365)

# (text, source in docs/research) — short, true to the notes, no numbers we cannot back up.
FACTS = [
    ("Ошибки — нормальная часть пути: промежуточный язык развивается по стадиям, и их нельзя перепрыгнуть.",
     "morphosyntax §10, sla §9"),
    ("Удовольствие и тревога — не две стороны одной шкалы: можно волноваться и всё равно получать радость от занятий.",
     "sla §2"),
    ("Правило, которое ты знаешь, становится навыком только когда ты сам его используешь в речи.",
     "sla §6"),
    ("Слова лучше запоминаются целыми фразами: «me pones un café», а не просто «poner».",
     "semantic-analysis §2"),
    ("Повторение той же задачи через пару дней делает речь заметно свободнее — поэтому я иногда возвращаюсь к старым темам.",
     "morphosyntax §5"),
    ("Когда собеседник понимает с полуслова, ошибки застывают. Поэтому я иногда переспрашиваю — это помогает тебе, а не придирка.",
     "sla §5, morphosyntax §3"),
    ("Твои другие языки — не помеха, а ресурс: многое можно объяснить через английский или итальянский.",
     "sla §4, morphosyntax §8"),
    ("Короткие занятия каждый день работают лучше редких длинных: память любит интервалы.",
     "engagement rule 1, semantic-analysis §12"),
]


def fact_for(day: date) -> dict:
    text, source = FACTS[day.toordinal() % len(FACTS)]
    return {"text_ru": text, "source": source}


def _days_word(n: int) -> str:
    m10, m100 = n % 10, n % 100
    if m10 == 1 and m100 != 11:
        return "день"
    if 2 <= m10 <= 4 and not 12 <= m100 <= 14:
        return "дня"
    return "дней"


def reaction(*, today: date, study_days: Set[date], streak: dict, goal_met: bool,
             mastered_today: bool = False) -> dict:
    """{"state", "text_ru", "fact": {...} | None}. Priority: milestone > mastered > goal > started > greeting."""
    done_today = today in study_days
    current = int(streak.get("current") or 0)
    if done_today and current in MILESTONES:
        return {"state": "celebrating", "fact": None,
                "text_ru": f"{current} {_days_word(current)} подряд с выходными по пути — это уже привычка. Горжусь!"}
    if mastered_today:
        return {"state": "celebrating", "fact": None,
                "text_ru": "Новая тема освоена — теперь это твоё. Отличная работа!"}
    if goal_met:
        return {"state": "celebrating", "fact": None,
                "text_ru": "Цель на сегодня есть ✓ Можно продолжить, а можно и отдохнуть — оба варианта хорошие."}
    if done_today:
        return {"state": "encouraging", "fact": None,
                "text_ru": "Хорошее начало! Каждая фраза сегодня — уже практика."}
    before = [d for d in study_days if d < today]
    if not before:
        return {"state": "greeting", "fact": fact_for(today),
                "text_ru": "Привет! Я Юдзи, буду учиться вместе с тобой. Начнём с короткого шага?"}
    gap = (today - max(before)).days
    if gap >= 3:
        return {"state": "greeting", "fact": fact_for(today),
                "text_ru": "Рад тебя видеть! Всё выученное на месте — начнём с короткой разминки?"}
    return {"state": "greeting", "fact": fact_for(today),
            "text_ru": "Привет! Готов, когда будет удобно — даже пять минут считаются."}
