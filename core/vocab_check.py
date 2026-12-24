"""Receptive vocabulary coverage check (roadmap 3.9, slice 1). Pure functions + YAML loading.

A yes/no checklist (curriculum/<lang>/vocab-check.yaml): the learner marks the words whose meaning
they know; pseudowords catch guessing. Per band, the hit rate is corrected for false alarms
(h − f) / (1 − f) and scaled to the band size → «знаешь примерно N из 3000 самых частых слов».
research-methods §14: same items, same order each time (fixed conditions), repeated about every
two months, reported as coverage, never as a level; the result is marked unreliable when the
learner ticked many pseudowords. semantic-analysis §12: the coverage bar.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Dict, Iterable, List, Optional

import yaml
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent / "curriculum"
REPEAT_DAYS = 60
UNRELIABLE_FALSE_ALARMS = 0.25   # more than 3 of 12 pseudowords ticked


class Band(BaseModel):
    id: str
    words: List[str] = Field(min_length=10)


class CheckSet(BaseModel):
    language: str
    version: int
    band_size: int
    bands: List[Band] = Field(min_length=1)
    pseudowords: List[str] = Field(min_length=6)

    def items(self) -> List[str]:
        """Fixed order: the bands interleaved word by word, a pseudoword after every 5 words."""
        words: List[str] = []
        longest = max(len(b.words) for b in self.bands)
        for i in range(longest):
            words += [b.words[i] for b in self.bands if i < len(b.words)]
        out, ps = [], list(self.pseudowords)
        for n, w in enumerate(words, 1):
            out.append(w)
            if n % 5 == 0 and ps:
                out.append(ps.pop(0))
        return out + ps


@lru_cache(maxsize=None)
def check_for(language: str) -> CheckSet | None:
    path = ROOT / language / "vocab-check.yaml"
    if not path.exists():
        return None
    cs = CheckSet(**yaml.safe_load(path.read_text(encoding="utf-8")))
    all_words = [w for b in cs.bands for w in b.words] + cs.pseudowords
    if len(all_words) != len(set(all_words)):
        raise ValueError("duplicate words in the vocabulary check")
    return cs


def score(cs: CheckSet, known: Iterable[str], *, at: Optional[datetime] = None) -> Dict:
    """The result for the set of words the learner marked as known."""
    marked = {w.strip().lower() for w in known if w}
    fa = sum(1 for p in cs.pseudowords if p in marked) / len(cs.pseudowords)
    bands, total = [], 0
    for b in cs.bands:
        h = sum(1 for w in b.words if w in marked) / len(b.words)
        corrected = max(0.0, (h - fa) / (1 - fa)) if fa < 1 else 0.0
        est = int(round(corrected * cs.band_size, -1))
        total += est
        bands.append({"band": b.id, "hits": round(h, 2), "estimate": est})
    return {"version": cs.version, "at": (at or datetime.now()).isoformat(timespec="seconds"),
            "bands": bands, "false_alarms": round(fa, 2), "estimate": total,
            "of": cs.band_size * len(cs.bands), "reliable": fa <= UNRELIABLE_FALSE_ALARMS}


def status(results: List[Dict], today: date) -> Dict:
    """Last result, the change since the one before, and whether a new check is due."""
    if not results:
        return {"last": None, "previous": None, "due": True, "next_on": None}
    last = results[-1]
    last_day = datetime.fromisoformat(last["at"]).date()
    nxt = last_day + timedelta(days=REPEAT_DAYS)
    return {"last": last, "previous": results[-2] if len(results) > 1 else None,
            # an unreliable result (many pseudowords ticked) can be redone at once
            "due": today >= nxt or not last.get("reliable", True), "next_on": nxt.isoformat()}
