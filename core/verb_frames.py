"""Polysemous verbs through their main frames (roadmap 3.6, slice 1): warm-up cards from
curriculum/<lang>/drills/verb-frames.yaml.

Each card carries the three meaning sources of semantic-analysis §1: the L1 meaning of the frame
(front + gloss), its company — all main frames of the verb, shown after the attempt so the frames
are learnt side by side (§3) — and a short usage situation. The card asks for the whole example
chunk (§2), strictly checked like the other cards (core/srs.check). A verb enters the deck once
its unit was met — a day after the unit's own chunks — and verbs are spread one per day so the deck does not jump by 18 cards at once.
"""
from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
from typing import List, Optional

import yaml
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent / "curriculum"


class Frame(BaseModel):
    frame: str
    ru: str
    example: str
    example_ru: str
    situation_ru: str = Field(min_length=5)
    source: Optional[str] = Field(default=None, alias="from")


class Verb(BaseModel):
    verb: str = Field(pattern=r"^[a-zñ]+$")
    unit: str
    level: str
    frames: List[Frame] = Field(min_length=2, max_length=4)

    def grid_ru(self) -> str:
        return f"{self.verb}: " + "; ".join(f"{f.frame} — {f.ru}" for f in self.frames)


class FrameSet(BaseModel):
    language: str
    verbs: List[Verb] = Field(min_length=1)


@lru_cache(maxsize=None)
def frames_for(language: str) -> FrameSet | None:
    path = ROOT / language / "drills" / "verb-frames.yaml"
    if not path.exists():
        return None
    fs = FrameSet(**yaml.safe_load(path.read_text(encoding="utf-8")))
    verbs = [v.verb for v in fs.verbs]
    if len(verbs) != len(set(verbs)):
        raise ValueError("duplicate verbs")
    return fs


def card_id(verb: str, i: int) -> str:
    return f"frame:{verb}:{i}"


def cards(language: str, met_day: dict) -> List[dict]:
    """`met_day[unit_id]` = local day the learner met that unit (None if not yet)."""
    fs = frames_for(language)
    if not fs:
        return []
    out, k = [], 0
    for v in fs.verbs:
        met = met_day.get(v.unit)
        if not met:
            continue
        # the day after the unit's own chunks enter (they come first), then one verb per day
        intro = met + timedelta(days=1 + k) if isinstance(met, date) else met
        k += 1
        for i, f in enumerate(v.frames):
            out.append({"id": card_id(v.verb, i), "kind": "frame", "unit": v.unit, "level": v.level,
                        "unit_title_ru": f"Частый глагол {v.verb}",
                        "front_ru": f.example_ru, "prompt": f"{v.verb} · {f.ru}", "answer": f.example,
                        "verb": v.verb, "frame": f.frame,
                        "explain_ru": f"{v.grid_ru()}. Где: {f.situation_ru}", "intro": intro})
    return out
