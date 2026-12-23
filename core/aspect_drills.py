"""Aspect contrast drills for Russian speakers (roadmap 3.8): warm-up cards from
curriculum/<lang>/drills/aspect-ru.yaml. Strictly checked like the other cards (core/srs.check);
they enter the deck once the learner has met every unit in `after_units` and stay in review at
any level (semantic-analysis §14: «stays in review at B2+»)."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List, Literal

import yaml
from pydantic import BaseModel, Field, field_validator

GAP = "___"
ROOT = Path(__file__).resolve().parent.parent / "curriculum"
TIMELINE_RU = {"closed": "●━━━● законченный отрезок", "single": "● одно событие / опыт",
               "ongoing": "〰〰 шло в тот момент", "repeated": "• • • много раз, привычка"}


class DrillItem(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9-]+$")
    ru: str = Field(min_length=5)
    prompt: str
    answers: List[str] = Field(min_length=1)
    timeline: Literal["closed", "single", "ongoing", "repeated"]
    explain_ru: str = Field(min_length=10)

    @field_validator("prompt")
    @classmethod
    def _one_gap(cls, v: str) -> str:
        if v.count(GAP) != 1:
            raise ValueError("prompt needs exactly one ___")
        return v

    def full(self, answer: str) -> str:
        """The whole sentence; an answer at the start of the sentence gets its capital."""
        head = self.prompt.split(GAP)[0]
        if head.strip("¿¡ ") == "":
            answer = answer[:1].upper() + answer[1:]
        return self.prompt.replace(GAP, answer)


class DrillSet(BaseModel):
    language: str
    after_units: List[str] = Field(min_length=1)
    level: str
    items: List[DrillItem] = Field(min_length=4)


@lru_cache(maxsize=None)
def drills_for(language: str) -> DrillSet | None:
    path = ROOT / language / "drills" / "aspect-ru.yaml"
    if not path.exists():
        return None
    ds = DrillSet(**yaml.safe_load(path.read_text(encoding="utf-8")))
    ids = [i.id for i in ds.items]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate drill ids")
    return ds


def card_id(item_id: str) -> str:
    return "drill:aspect:" + item_id


def cards(language: str, settings: dict, met_day: dict, l1: str | None) -> List[dict]:
    """`met_day[unit_id]` = local day the learner met that unit (None if not yet). Russian L1 only:
    the contrast is built from the Russian aspect mapping."""
    ds = drills_for(language)
    if not ds or (l1 or "ru") != "ru":
        return []
    days = [met_day.get(u) for u in ds.after_units]
    if not all(days):
        return []
    intro = max(days)
    out = []
    for it in ds.items:
        out.append({"id": card_id(it.id), "kind": "drill", "unit": ds.after_units[-1], "level": ds.level,
                    "unit_title_ru": "Виды прошедшего: русский → испанский",
                    "front_ru": it.ru, "prompt": it.prompt.replace(GAP, "…"), "template": it.prompt,
                    "answer": it.full(it.answers[0]),
                    "accept": [it.full(a) for a in it.answers] + list(it.answers),
                    "timeline": it.timeline, "timeline_ru": TIMELINE_RU[it.timeline],
                    "explain_ru": it.explain_ru, "intro": intro})
    return out
