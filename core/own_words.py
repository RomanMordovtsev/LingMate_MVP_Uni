"""The learner's own words into review (roadmap 3.5 slice 2). Pure, no I/O.

A «¿Cómo se dice…?» answer in the chat (slice 1, `core/repertoire.py`) is an item the learner asked
for themselves: learner-initiated focus on form has the highest uptake (morphosyntax §9, Ellis,
Basturkmen & Loewen 2012), but one inline answer is a single encounter and is soon forgotten
(semantic-analysis §21–22: an item needs spaced retrieval before it counts as known). The button
«В повторение» turns the answer into a warm-up card, kind `word`, with the learner's own word.

Direction is always *form recall* (L1 cue → Spanish form, checked strictly like every other card,
Roman 2026-12-02): for «как сказать X» the cue is X and the answer is the Spanish word or chunk; for
«что значит X» (X is Spanish) the cue is the meaning and the answer is X. Nouns keep their article
(semantic-analysis §1: the chunk with its grammar; gender is a frequent RU→ES error), and the card
front says so. Several variants «la servilleta / el pañuelo» are all accepted.

Stored: settings["own_words"][language][card_id] = {term, answer, example, note, kind, added}. Only
what the learner chose to keep; the review state lives in settings["srs"] like every card. First due the
next local day (spacing, multilingual-education §4). The learner can remove a card («Убрать
карточку», same `suspended` state as error cards).
"""
from __future__ import annotations

import hashlib
import re
from datetime import date
from typing import Dict, List, Optional

from core.practice import normalize

MAX_WORDS = 300          # per language; when full, adding is refused (never drop the learner's words)
MAX_ANSWER_WORDS = 8     # a card is a word or a short chunk, not a sentence
ARTICLES = ("el", "la", "los", "las", "un", "una", "unos", "unas")
KINDS = ("how_to_say", "meaning", "dropin")


def card_id(cue: str, answer: str) -> str:
    return "word:" + hashlib.sha256(f"{normalize(cue)}→{normalize(answer)}".encode("utf-8")).hexdigest()[:8]


def _variants(text: str) -> List[str]:
    parts = [p.strip().strip(".;!¡¿?").strip() for p in re.split(r"\s*/\s*|\s*;\s*|\s+или\s+|\s+o\s+(?=(?:el|la|los|las|un|una)\b)", text)]
    return [p for p in dict.fromkeys(parts) if p]


def to_entry(say: dict, today: date) -> Optional[dict]:
    """The chat's `say` (normalised by repertoire.normalize_say) → a stored entry, or None if it cannot
    be a card (no term / answer, or the Spanish side is a whole sentence)."""
    if not isinstance(say, dict):
        return None
    term = str(say.get("term") or "").strip()[:60]
    answer = str(say.get("answer") or "").strip()[:120]
    kind = say.get("kind") if say.get("kind") in KINDS else "how_to_say"
    if not term or not answer:
        return None
    spanish = term if kind == "meaning" else answer
    if any(len(v.split()) > MAX_ANSWER_WORDS for v in _variants(spanish)):
        return None
    return {"term": term, "answer": answer, "kind": kind,
            "example": str(say.get("example") or "").strip()[:200], "note": str(say.get("note") or "").strip()[:240],
            "added": today.isoformat()}


def _cue_answer(entry: dict):
    if entry["kind"] == "meaning":
        return entry["answer"], entry["term"]
    return entry["term"], entry["answer"]


def entry_id(entry: dict) -> str:
    cue, answer = _cue_answer(entry)
    return card_id(cue, answer)


def add(store: Dict[str, dict], entry: dict) -> str:
    """Add to the learner's word list for one language (mutates `store`). Returns «added», «exists» or «full»."""
    cid = entry_id(entry)
    if cid in store:
        return "exists"
    if len(store) >= MAX_WORDS:
        return "full"
    store[cid] = entry
    return "added"


def card(cid: str, entry: dict) -> dict:
    cue, answer = _cue_answer(entry)
    variants = _variants(answer) or [answer]
    noun = any(v.split()[0].lower() in ARTICLES for v in variants if v.split())
    front = (f"Какое испанское слово значит «{cue}»?" if entry["kind"] == "meaning"
             else f"Как сказать: «{cue}»?")
    if noun:
        front += " С артиклем."
    explain = " ".join(x for x in (entry.get("example"), entry.get("note")) if x)
    return {"id": cid, "kind": "word", "front_ru": front, "answer": variants[0], "accept": variants,
            "explain_ru": explain, "intro": date.fromisoformat(entry["added"])}


def cards(language: str, settings: dict) -> List[dict]:
    words = ((settings or {}).get("own_words") or {}).get(language) or {}
    out = []
    for cid, entry in words.items():
        try:
            out.append(card(cid, entry))
        except (KeyError, TypeError, ValueError):
            continue   # a damaged entry never breaks the warm-up
    return out
