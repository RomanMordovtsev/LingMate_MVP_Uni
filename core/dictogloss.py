"""Dictogloss (roadmap 4.7, slice 1). Pure functions, no LLM.

morphosyntax §1 (Long & Robinson 1998): meaning first, short focus-on-form episodes inside meaningful
work; §6 (Luquin & García Mayo 2023): the unit's target forms are highlighted. A dictogloss: the
learner listens twice to a short passage they already met (the unit's input dialogue, C.3 slice 2),
notes key words, rebuilds the text in their own words, then compares. Feedback, meaning first: which
lines they got across (similarity of the best-matching sentence), then the forms of the unit
(the dialogue's `notice` spans) they used or missed, each line with a word diff.
"""
from __future__ import annotations

import difflib
import re
import unicodedata
from typing import Dict, List, Optional

from core.feedback import correction_diff

MAX_LINES = 5
GOT_IT = 0.55      # similarity of a line to the best learner sentence that counts as «передано»


def _fold(text: str) -> str:
    text = unicodedata.normalize("NFD", (text or "").lower())
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return " ".join(re.sub(r"[^\w\s]", " ", text).split())


def passage(input_set) -> Optional[dict]:
    """The first lines of the unit's dialogue (up to MAX_LINES, preferring lines with target forms)."""
    if input_set is None:
        return None
    lines = list(input_set.lines)[:MAX_LINES]
    return {"lines": [{"who": ln.who, "es": ln.es, "forms": [n.text for n in ln.notice]} for ln in lines],
            "text": " ".join(ln.es for ln in lines)}


def _sentences(text: str) -> List[str]:
    parts = re.split(r"(?<=[.!?…])\s+|\n+", (text or "").strip())
    return [p.strip() for p in parts if p.strip()]


def compare(ps: dict, attempt: str) -> dict:
    raw = _sentences(attempt)
    # windows of 1–3 consecutive sentences: one dialogue line often has two sentences
    sents = [" ".join(raw[i:i + k]) for k in (1, 2, 3) for i in range(len(raw) - k + 1)]
    folded = [_fold(s) for s in sents]
    text_f = " " + " ".join(_fold(s) for s in raw) + " "
    rows, got, forms_used, forms_all = [], 0, [], []
    for ln in ps["lines"]:
        target = _fold(ln["es"])
        best_i, best = None, 0.0
        for i, f in enumerate(folded):
            r = difflib.SequenceMatcher(None, target.split(), f.split()).ratio()
            if r > best:
                best_i, best = i, r
        ok = best >= GOT_IT
        got += ok
        forms = []
        for fm in ln["forms"]:
            used = f" {_fold(fm)} " in text_f
            forms.append({"form": fm, "used": used})
            forms_all.append(fm)
            if used:
                forms_used.append(fm)
        rows.append({"who": ln["who"], "es": ln["es"], "got": ok, "similarity": round(best, 2),
                     "yours": sents[best_i] if ok else "",
                     "diff": correction_diff(sents[best_i], ln["es"]) if ok else [],
                     "forms": forms})
    return {"lines": rows, "got": got, "total": len(rows), "forms_used": forms_used,
            "forms_missed": [f for f in forms_all if f not in forms_used], "words": len(_fold(attempt).split())}
