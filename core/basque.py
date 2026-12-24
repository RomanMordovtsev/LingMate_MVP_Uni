"""Basque layer for learners in the Basque Country (roadmap 4.11, slice 1).

multilingual-education §11: Spanish stays the target; Basque is shown as a respected local language
(signage, forms, greetings, school models) for recognition only. Shown only when the learner's city
is in the Basque Country and the target is Spanish.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Optional

import yaml

PATH = Path(__file__).resolve().parent.parent / "curriculum" / "es" / "local" / "basque.yaml"


@lru_cache(maxsize=None)
def layer() -> dict:
    return yaml.safe_load(PATH.read_text(encoding="utf-8"))


def applies(settings: Optional[dict]) -> bool:
    s = settings or {}
    if (s.get("target_language") or "").split("-")[0] != "es":
        return False
    city = (s.get("city") or "").strip().lower()
    return bool(city) and city in layer()["cities"]


def for_learner(settings: Optional[dict]) -> Optional[dict]:
    if not applies(settings):
        return None
    data = layer()
    return {"intro_ru": data["intro_ru"], "groups": data["groups"], "schools_ru": data["schools_ru"]}
