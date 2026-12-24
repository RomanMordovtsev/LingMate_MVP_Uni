"""Intro pronunciation lessons (roadmap 6.0, slice 1): curriculum/<lang>/pronunciation.yaml.

phonetics §2: perception before production — each lesson ends with a listening quiz on its minimal
pairs («which word did you hear?», the browser's es-ES voice says one of the two). phonetics §1/§3:
the RU→ES priority sounds (unstressed vowels, tap / trill, approximant b d g, θ / s, no palatalisation).
§4: the goal is intelligibility. Progress: settings["pronunciation"][sound] = {"right", "total", "at"}.
No recording or acoustic analysis here (6.2 needs Parselmouth, approved separately).
"""
from __future__ import annotations

from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Literal

import yaml
from pydantic import BaseModel, Field, field_validator

ROOT = Path(__file__).resolve().parent.parent / "curriculum"
PLACES = ("vowel", "alveolar", "lips", "teeth", "teeth_stop")


class Word(BaseModel):
    es: str
    ru: str


class Sound(BaseModel):
    id: str = Field(pattern=r"^[a-z-]+$")
    title_ru: str
    symbol: str
    place: Literal["vowel", "alveolar", "lips", "teeth", "teeth_stop"]
    what_ru: str = Field(min_length=20)
    how_ru: str = Field(min_length=20)
    l1_ru: str
    pairs: List[List[Word]] = Field(min_length=2)

    @field_validator("pairs")
    @classmethod
    def _pairs(cls, v):
        for p in v:
            if len(p) != 2 or p[0].es.lower() == p[1].es.lower():
                raise ValueError("a minimal pair = two different words")
        return v


class SoundSet(BaseModel):
    language: str
    sounds: List[Sound] = Field(min_length=1)


@lru_cache(maxsize=None)
def sounds_for(language: str) -> Dict[str, Sound]:
    path = ROOT / language / "pronunciation.yaml"
    if not path.exists():
        return {}
    return {s.id: s for s in SoundSet(**yaml.safe_load(path.read_text(encoding="utf-8"))).sounds}


def overview(language: str, settings: dict) -> List[dict]:
    prog = settings.get("pronunciation") or {}
    return [{"id": s.id, "title_ru": s.title_ru, "symbol": s.symbol, **(prog.get(s.id) or {})}
            for s in sounds_for(language).values()]


def record(settings: dict, sound_id: str, right: int, total: int, now: datetime) -> dict:
    if total <= 0 or not 0 <= right <= total or total > 50:
        raise ValueError("bad result")
    rec = {"right": right, "total": total, "at": now.isoformat(timespec="seconds")}
    settings.setdefault("pronunciation", {})[sound_id] = rec
    return rec
