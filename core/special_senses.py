"""Everyday words with an administrative / medical sense, "type B" (roadmap 3.11 slice 4): warm-up
cards from curriculum/<lang>/drills/special-senses.yaml.

semantic-analysis §24 (after Nation 2022): a word like *cita* or *baja* looks known by frequency, but
the learner knows its everyday sense, not the one the situation needs; such items get a card for the
special sense. The card asks for the whole example chunk (§2) with the special sense named on the front,
strictly checked like the other cards (core/srs.check); after the attempt it shows both senses side by
side. A sense enters the deck the day after its unit was met, one word per day (like verb frames).
List confirmed by Roman 2026-12-24.
"""
from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
from typing import List

import yaml
from pydantic import BaseModel, Field

from core.curriculum import get_unit

ROOT = Path(__file__).resolve().parent.parent / "curriculum"


class Sense(BaseModel):
    unit: str
    sense_ru: str = Field(min_length=3)
    example: str = Field(min_length=3)
    example_ru: str = Field(min_length=3)
    situation_ru: str = Field(min_length=5)


class Word(BaseModel):
    word: str = Field(pattern=r"^[a-záéíóúñ]+$")
    everyday_ru: str = Field(min_length=3)
    senses: List[Sense] = Field(min_length=1, max_length=3)


class SenseSet(BaseModel):
    language: str
    words: List[Word] = Field(min_length=1)


@lru_cache(maxsize=None)
def senses_for(language: str) -> SenseSet | None:
    path = ROOT / language / "drills" / "special-senses.yaml"
    if not path.exists():
        return None
    ss = SenseSet(**yaml.safe_load(path.read_text(encoding="utf-8")))
    words = [w.word for w in ss.words]
    if len(words) != len(set(words)):
        raise ValueError("duplicate words")
    for w in ss.words:
        for s in w.senses:
            if get_unit(language, s.unit) is None:
                raise ValueError(f"unknown unit {s.unit} for {w.word}")
            if w.word not in s.example.lower():
                raise ValueError(f"example for {w.word} must contain the word")
    return ss


def card_id(word: str, i: int) -> str:
    return f"sense:{word}:{i}"


def cards(language: str, met_day: dict) -> List[dict]:
    """`met_day[unit_id]` = local day the learner met that unit (None if not yet)."""
    ss = senses_for(language)
    if not ss:
        return []
    out, k = [], 0
    for w in ss.words:
        added = False
        for i, s in enumerate(w.senses):
            met = met_day.get(s.unit)
            if not met:
                continue
            intro = met + timedelta(days=1 + k) if isinstance(met, date) else met
            unit = get_unit(language, s.unit)
            out.append({"id": card_id(w.word, i), "kind": "sense", "unit": s.unit, "level": unit.level,
                        "unit_title_ru": unit.title_ru, "front_ru": s.example_ru,
                        "prompt": f"{w.word} — {s.sense_ru}", "answer": s.example, "word": w.word,
                        "explain_ru": f"{w.word}: в быту — {w.everyday_ru}; здесь — {s.sense_ru}. Где: {s.situation_ru}",
                        "intro": intro})
            added = True
        k += added
    return out
