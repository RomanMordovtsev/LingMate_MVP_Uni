"""Calque traps and fixed-order pairs (roadmap 3.7, slice 1): warm-up cards from
curriculum/<lang>/drills/calques-ru.yaml.

semantic-analysis §9: calques survive immersion, so they get explicit negative evidence —
a production card «not X but Y» and an acceptability judgement («Так говорят?» → да / нет);
items that work as in Russian (`shared`) only get a judgement (little drilling). The tutor always
corrects a known calque explicitly (`match`, used by the feedback policy, 3.2).
semantic-analysis §10: fixed pairs are tested in production (the learner types the order).
Strict check as for all cards (core/srs.check). Slice 2 (Roman 2026-12-24): the deck follows the
learner's own speech — calques they produced come first (both cards), unseen ones only as a slow
judgement, and calques the model finds in their messages become personal cards (`record_turn`).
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


def _key(wrong: str, right: str) -> str:
    import hashlib
    return hashlib.sha256(f"{_fold(wrong)}|{_fold(right)}".encode("utf-8")).hexdigest()[:8]


def record_turn(state: dict, message: str, correction: Optional[dict], language: Optional[str],
                today: date) -> List[str]:
    """Slice 2 (Roman 2026-12-24: «модель пусть отслеживает, какие кальки встречаются»): which calques
    the learner actually produced, in place in `state` = settings["calques"] = {"seen", "personal"}.
    - a listed calque found in the message (no LLM) → seen[id];
    - a correction the model marked as transfer (lexical / preposition, not rejected by the transfer
      check) that is not a listed calque → personal[key] = the learner's own calque.
    Returns the ids / keys recorded."""
    out: List[str] = []
    day = today.isoformat()

    def bump(rec: dict) -> dict:
        rec["count"] = rec.get("count", 0) + 1
        rec.setdefault("first", day)
        rec["last"] = day
        return rec

    c = match(message, language)
    if c:
        bump(state.setdefault("seen", {}).setdefault(c.id, {}))
        out.append(c.id)
    corr = correction if isinstance(correction, dict) else {}
    wrong, right = (corr.get("original") or "").strip(), (corr.get("corrected") or "").strip()
    if (not c and corr.get("is_transfer") and corr.get("error_category") in ("lexical", "preposition")
            and wrong and right and (corr.get("transfer_check") or {}).get("status") != "rejected"
            and len(wrong.split()) <= 8):
        k = _key(wrong, right)
        rec = state.setdefault("personal", {}).setdefault(k, {"wrong": wrong, "right": right})
        rec["explain"] = corr.get("explanation") or rec.get("explain", "")
        rec["source"] = corr.get("transfer_source") or rec.get("source")
        bump(rec)
        out.append(k)
    return out


def match_personal(text: str, state: Optional[dict]) -> Optional[dict]:
    t = f" {_fold(text)} "
    for rec in ((state or {}).get("personal") or {}).values():
        if f" {_fold(rec.get('wrong', ''))} " in t:
            return rec
    return None


def _day(value) -> Optional[date]:
    try:
        return date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return None


def cards(language: str, met_day: dict, state: Optional[dict] = None) -> List[dict]:
    """`met_day[unit_id]` = local day the learner met that unit; `state` = settings["calques"].

    Priority by the learner's own speech (Roman 2026-12-24): a listed calque the learner produced
    gets the judgement on the day it was seen and the production card «не X, а Y» two days later;
    calques never seen get only a judgement, one a day (recognition, low weight); the learner's own
    calques found by the model get both cards; fixed pairs come one a day."""
    cs = calques_for(language)
    if not cs:
        return []
    days = [met_day.get(u) for u in cs.after_units if met_day.get(u)]
    if not days or not isinstance(min(days), date):
        return []
    met, start = min(days), min(days) + timedelta(days=1)
    seen = (state or {}).get("seen") or {}
    base = {"unit": cs.after_units[0], "level": "A2", "unit_title_ru": "Кальки и устойчивые пары"}
    out: List[dict] = []
    slow = 0   # one new low-priority card a day

    def judge(cid: str, sentence: str, yes: bool, right: str, explain: str, tag: str, tag_ru: str, intro: date):
        out.append({**base, "id": f"judge:{cid}", "kind": "judge", "front_ru": "Так говорят по-испански?",
                    "prompt": f"«{_sentence(sentence)}»", "answer": "да" if yes else "нет",
                    "accept": JUDGE_YES if yes else JUDGE_NO, "tag": tag, "tag_ru": tag_ru,
                    "explain_ru": (f"Да, так говорят: «{right.rstrip('.')}». " if yes else
                                   f"Нет — правильно: «{right.rstrip('.')}». ") + explain, "intro": intro})

    for c in cs.calques:
        rec = seen.get(c.id)
        first = _day((rec or {}).get("first"))
        if c.wrong and first:
            tag_ru = TAG_RU[c.tag] + " · было в твоей речи"
            judge(c.id, c.wrong, False, c.right, c.explain_ru, c.tag, tag_ru, max(first, met))
            out.append({**base, "id": f"calque:{c.id}", "kind": "calque", "front_ru": c.ru, "answer": c.right,
                        "accept": [c.right] + c.accept, "tag": c.tag, "tag_ru": tag_ru,
                        "explain_ru": f"Не «{c.wrong}», а «{c.right.rstrip('.')}». {c.explain_ru}",
                        "intro": max(first, met) + timedelta(days=2)})
        else:
            judge(c.id, c.wrong or c.right, c.wrong is None, c.right, c.explain_ru, c.tag, TAG_RU[c.tag],
                  start + timedelta(days=slow))
            slow += 1
    for k, rec in ((state or {}).get("personal") or {}).items():
        first = max(_day(rec.get("first")) or met, met)
        src = {"en": "калька с английского", "ru": "калька с русского"}.get(rec.get("source") or "", "калька")
        tag_ru = src + " · из твоей речи"
        explain = (rec.get("explain") or "").strip()
        judge("me:" + k, rec["wrong"], False, rec["right"], explain, "personal", tag_ru, first)
        out.append({**base, "id": f"calque:me:{k}", "kind": "calque",
                    "front_ru": f"Ты говорил(а): «{rec['wrong']}». Как правильно?", "answer": rec["right"],
                    "tag": "personal", "tag_ru": tag_ru,
                    "explain_ru": f"Не «{rec['wrong']}», а «{rec['right'].rstrip('.')}». {explain}".strip(),
                    "intro": first + timedelta(days=2)})
    for p in cs.pairs:
        out.append({**base, "id": f"pair:{p.id}", "kind": "pair", "front_ru": p.ru, "answer": p.right,
                    "tag": "pair", "tag_ru": "порядок не как в русском" if p.reversed else "устойчивая пара",
                    "explain_ru": p.explain_ru, "intro": start + timedelta(days=slow)})
        slow += 1
    return out
