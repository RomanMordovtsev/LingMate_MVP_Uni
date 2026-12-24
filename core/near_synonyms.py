"""Near-synonym pairs with a feature grid (roadmap 3.10, slice 1): warm-up cards from
curriculum/<lang>/drills/near-synonyms.yaml.

semantic-analysis §17 (Valenzuela 2020): Russian speakers' near-synonym pairs get a small grid
(features × words, ✓ per word, one collocation each) plus a choice in context. Each card is a gap
sentence with its Russian meaning; the learner types the right verb form (strict check, core/srs),
and the grid comes after the attempt, right or wrong. A pair enters the day after its unit was met,
one pair a day.
"""
from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
from typing import List

import yaml
from pydantic import BaseModel, Field, field_validator

ROOT = Path(__file__).resolve().parent.parent / "curriculum"
GAP = "___"


class Row(BaseModel):
    feature_ru: str
    marks: List[bool]
    example: str


class Item(BaseModel):
    ru: str
    prompt: str
    answers: List[str] = Field(min_length=1)

    @field_validator("prompt")
    @classmethod
    def _one_gap(cls, v: str) -> str:
        if v.count(GAP) != 1:
            raise ValueError("prompt needs exactly one ___")
        return v


class Pair(BaseModel):
    id: str = Field(pattern=r"^[a-z-]+$")
    words: List[str] = Field(min_length=2, max_length=3)
    unit: str
    grid: List[Row] = Field(min_length=2)
    items: List[Item] = Field(min_length=2)

    def grid_ru(self) -> str:
        rows = []
        for r in self.grid:
            yes = [w for w, m in zip(self.words, r.marks) if m]
            rows.append(f"{r.feature_ru} → {' / '.join(yes)} ({r.example})")
        return " · ".join(rows)


class PairSet(BaseModel):
    language: str
    pairs: List[Pair] = Field(min_length=1)


@lru_cache(maxsize=None)
def pairs_for(language: str) -> PairSet | None:
    path = ROOT / language / "drills" / "near-synonyms.yaml"
    if not path.exists():
        return None
    ps = PairSet(**yaml.safe_load(path.read_text(encoding="utf-8")))
    for p in ps.pairs:
        if any(len(r.marks) != len(p.words) for r in p.grid):
            raise ValueError(f"{p.id}: one mark per word in every grid row")
    return ps


def cards(language: str, met_day: dict) -> List[dict]:
    ps = pairs_for(language)
    if not ps:
        return []
    out, k = [], 0
    for p in ps.pairs:
        met = met_day.get(p.unit)
        if not isinstance(met, date):
            continue
        intro = met + timedelta(days=1 + k)
        k += 1
        title = " / ".join(p.words)
        for i, it in enumerate(p.items):
            full = [it.prompt.replace(GAP, a) for a in it.answers]
            out.append({"id": f"syn:{p.id}:{i}", "kind": "synonym", "unit": p.unit, "level": "A2",
                        "unit_title_ru": f"Похожие слова: {title}", "pair_ru": title,
                        "front_ru": it.ru, "prompt": it.prompt.replace(GAP, "…") + f"  ({title})",
                        "template": it.prompt, "answer": full[0], "accept": full + list(it.answers),
                        "explain_ru": f"{title}: {p.grid_ru()}", "intro": intro})
    return out
