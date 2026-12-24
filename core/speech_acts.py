"""Speech-act lessons (roadmap 4.10, slice 1): curriculum/<lang>/speech-acts/*.yaml.

pragmatics §5 sequence (Martínez-Flor & Usó-Juan 2006): (1) how the learner would do it in their
L1 → (2) two Spanish dialogues with different distance / power / imposition (pragmatics §3) →
(3) a ranking task, auto-checked, no LLM → (4) role-play (next slice) → (5) feedback that names
the strategy parts present or missing (§4: «you refused without a reason or thanks») and the likely
effect on a Spanish hearer, never «who to be» (§6). Each lesson stores a strategy set (§4), not one
fixed phrase. Results: settings["speech_acts"][lesson_id] = {ranking_id: {"score", "at"}}.
"""
from __future__ import annotations

from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Literal

import yaml
from pydantic import BaseModel, Field, model_validator

ROOT = Path(__file__).resolve().parent.parent / "curriculum"
Scale = Literal["low", "medium", "high", "equal"]


class Strategy(BaseModel):
    id: str
    label_ru: str
    examples: List[str] = Field(min_length=1)


class Line(BaseModel):
    speaker: str
    text: str


class Dialogue(BaseModel):
    setting_ru: str
    distance: Scale
    power: Scale
    imposition: Scale
    lines: List[Line] = Field(min_length=2)
    uses: List[str]


class Option(BaseModel):
    text: str
    uses: List[str]


class Ranking(BaseModel):
    id: str
    situation_ru: str
    options: List[Option] = Field(min_length=3, max_length=5)   # in the right order, best first
    effect_ru: str


class Lesson(BaseModel):
    id: str = Field(pattern=r"^[a-z-]+$")
    act_ru: str
    level: str
    l1_question_ru: str
    strategies: List[Strategy] = Field(min_length=3, max_length=6)
    dialogues: List[Dialogue] = Field(min_length=2)
    rankings: List[Ranking] = Field(min_length=1)

    @model_validator(mode="after")
    def _known_strategies(self):
        ids = {s.id for s in self.strategies}
        used = [u for d in self.dialogues for u in d.uses] + [u for r in self.rankings for o in r.options for u in o.uses]
        bad = sorted(set(used) - ids)
        if bad:
            raise ValueError(f"{self.id}: unknown strategies {bad}")
        return self


@lru_cache(maxsize=None)
def lessons_for(language: str) -> Dict[str, Lesson]:
    folder = ROOT / language / "speech-acts"
    if not folder.is_dir():
        return {}
    out = {}
    for path in sorted(folder.glob("*.yaml")):
        les = Lesson(**yaml.safe_load(path.read_text(encoding="utf-8")))
        out[les.id] = les
    return out


def shuffled(options: List[Option], seed: str) -> List[int]:
    """A fixed, non-trivial display order (never the answer order)."""
    import hashlib
    order = sorted(range(len(options)), key=lambda i: hashlib.sha256(f"{seed}:{i}".encode()).hexdigest())
    if order == list(range(len(options))):
        order = order[1:] + order[:1]
    return order


def option_key(ranking_id: str, i: int) -> str:
    """Opaque option id for the client (an index would give the answer away)."""
    import hashlib
    return hashlib.sha256(f"opt:{ranking_id}:{i}".encode()).hexdigest()[:6]


def public(les: Lesson) -> dict:
    """The lesson for the client: rankings in display order without the answer."""
    data = les.model_dump()
    for r, rd in zip(les.rankings, data["rankings"]):
        order = shuffled(r.options, r.id)
        rd["options"] = [{"key": option_key(r.id, i), "text": r.options[i].text} for i in order]
        rd.pop("effect_ru")
        for o in rd["options"]:
            o.pop("uses", None)
    return data


def check(les: Lesson, ranking_id: str, keys: List[str]) -> dict:
    """`keys` = option keys best first. Score = pairs in the right relative order (0–1);
    feedback per option: strategies used / missing compared with the best answer."""
    r = next((x for x in les.rankings if x.id == ranking_id), None)
    back = {option_key(ranking_id, i): i for i in range(len(r.options))} if r else {}
    order = [back.get(k) for k in keys]
    n = len(back)
    if r is None or sorted(i for i in order if i is not None) != list(range(n)) or len(order) != n:
        raise ValueError("bad ranking")
    pos = {k: i for i, k in enumerate(order)}
    pairs = [(a, b) for a in range(n) for b in range(a + 1, n)]
    right = sum(1 for a, b in pairs if pos[a] < pos[b])
    labels = {s.id: s.label_ru for s in les.strategies}
    top = set(r.options[0].uses)
    feedback = []
    for i, o in enumerate(r.options):
        missing = [labels[s.id] for s in les.strategies if s.id in top and s.id not in o.uses]
        feedback.append({"key": option_key(ranking_id, i), "text": o.text, "rank": i + 1, "your_rank": pos[i] + 1,
                         "uses_ru": [labels[u] for u in o.uses], "missing_ru": missing})
    return {"ranking": ranking_id, "score": round(right / len(pairs), 2), "exact": order == list(range(n)),
            "options": feedback, "effect_ru": r.effect_ru}


def record(settings: dict, lesson_id: str, result: dict, now: datetime) -> None:
    rec = settings.setdefault("speech_acts", {}).setdefault(lesson_id, {})
    rec[result["ranking"]] = {"score": result["score"], "at": now.isoformat(timespec="seconds")}


def overview(language: str, settings: dict) -> List[dict]:
    done = settings.get("speech_acts") or {}
    return [{"id": les.id, "act_ru": les.act_ru, "level": les.level, "rankings": len(les.rankings),
             "done": len(done.get(les.id) or {})} for les in lessons_for(language).values()]
