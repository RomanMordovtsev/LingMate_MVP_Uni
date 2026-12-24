"""Calque traps and fixed-order pairs (roadmap 3.7, slice 1): warm-up cards from
curriculum/<lang>/drills/calques-ru.yaml.

semantic-analysis §9: calques survive immersion, so they get explicit negative evidence —
a production card «not X but Y» and an acceptability judgement («Так говорят?» → да / нет);
items that work as in Russian (`shared`) only get a judgement (little drilling). The tutor always
corrects a known calque explicitly (`match`, used by the feedback policy, 3.2).
semantic-analysis §10: fixed pairs are tested in production (the learner types the order).
Strict check as for all cards (core/srs.check). New cards are spread CARDS_PER_DAY a day, starting
the day after the first unit in `after_units` was met.
"""
from __future__ import annotations

import unicodedata
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
from typing import List, Literal, Optional

import yaml
from pydantic import BaseModel, Field, model_validator

ROOT = Path(__file__).resolve().parent.parent / "curriculum"
CARDS_PER_DAY = 4
JUDGE_YES, JUDGE_NO = ["да", "yes", "sí", "si"], ["нет", "no"]
TAG_RU = {"russian_calque": "калька с русского", "english_calque": "калька с английского",
          "shared": "как по-русски"}


class Calque(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9-]+$")
    tag: Literal["russian_calque", "english_calque", "shared"]
    ru: str
    right: str
    wrong: Optional[str] = None
    accept: List[str] = []
    explain_ru: str = Field(min_length=10)
    source: Optional[str] = Field(default=None, alias="from")

    @model_validator(mode="after")
    def _wrong_for_calques(self):
        if self.tag != "shared" and not self.wrong:
            raise ValueError(f"{self.id}: a calque needs `wrong`")
        return self


class Pair(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9-]+$")
    ru: str
    right: str
    reversed: bool
    explain_ru: str
    source: Optional[str] = Field(default=None, alias="from")


class CalqueSet(BaseModel):
    language: str
    after_units: List[str] = Field(min_length=1)
    calques: List[Calque] = Field(min_length=1)
    pairs: List[Pair] = []


@lru_cache(maxsize=None)
def calques_for(language: str) -> CalqueSet | None:
    path = ROOT / language / "drills" / "calques-ru.yaml"
    if not path.exists():
        return None
    cs = CalqueSet(**yaml.safe_load(path.read_text(encoding="utf-8")))
    ids = [c.id for c in cs.calques] + [p.id for p in cs.pairs]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate calque ids")
    return cs


def _fold(text: str) -> str:
    text = unicodedata.normalize("NFD", (text or "").lower())
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return " ".join("".join(ch if ch.isalnum() or ch == " " else " " for ch in text).split())


def _sentence(text: str) -> str:
    text = text.strip()
    if text.startswith("¿"):
        return "¿" + text[1:2].upper() + text[2:]
    text = text[:1].upper() + text[1:]
    return text if text[-1:] in ".?!" else text + "."


def match(text: str, language: Optional[str]) -> Optional[Calque]:
    """A known calque (its `wrong` form) inside the learner's text, or None."""
    cs = calques_for((language or "").split("-")[0])
    if not cs or not text:
        return None
    t = f" {_fold(text)} "
    return next((c for c in cs.calques if c.wrong and f" {_fold(c.wrong)} " in t), None)


def cards(language: str, met_day: dict) -> List[dict]:
    """`met_day[unit_id]` = local day the learner met that unit (None if not yet)."""
    cs = calques_for(language)
    if not cs:
        return []
    days = [met_day.get(u) for u in cs.after_units if met_day.get(u)]
    if not days or not isinstance(min(days), date):
        return []
    start = min(days) + timedelta(days=1)
    base = {"unit": cs.after_units[0], "level": "A2", "unit_title_ru": "Кальки и устойчивые пары"}
    raw: List[dict] = []
    for c in cs.calques:
        tag = TAG_RU[c.tag]
        if c.wrong:
            raw.append({"id": f"calque:{c.id}", "kind": "calque", "front_ru": c.ru, "answer": c.right,
                        "accept": [c.right] + c.accept, "tag": c.tag, "tag_ru": tag,
                        "explain_ru": f"Не «{c.wrong}», а «{c.right.rstrip('.')}». {c.explain_ru}"})
        sentence = _sentence(c.wrong or c.right)
        yes = c.wrong is None
        raw.append({"id": f"judge:{c.id}", "kind": "judge", "front_ru": "Так говорят по-испански?",
                    "prompt": f"«{sentence}»", "answer": "да" if yes else "нет",
                    "accept": JUDGE_YES if yes else JUDGE_NO, "tag": c.tag, "tag_ru": tag,
                    "explain_ru": (f"Да, так говорят: «{c.right.rstrip('.')}». " if yes else
                                   f"Нет — правильно: «{c.right.rstrip('.')}». ") + c.explain_ru})
    for p in cs.pairs:
        raw.append({"id": f"pair:{p.id}", "kind": "pair", "front_ru": p.ru, "answer": p.right,
                    "tag": "pair", "tag_ru": "порядок не как в русском" if p.reversed else "устойчивая пара",
                    "explain_ru": p.explain_ru})
    # judgements first (the feedback gives the negative evidence), production of the same items
    # days later — never both cards of one item on the same day
    order = sorted(range(len(raw)), key=lambda i: (raw[i]["kind"] != "judge", i))
    out = []
    for n, i in enumerate(order):
        out.append({**base, **raw[i], "intro": start + timedelta(days=n // CARDS_PER_DAY)})
    return out
