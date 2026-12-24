"""«¿Cómo se dice…?» / repertoire drop-in inside the chat (roadmap 3.5, slice 1). Pure, no I/O.

morphosyntax §9 (Ellis, Basturkmen & Loewen 2012): learner-initiated focus on form is mostly lexical
and its uptake is higher, so a question about a word gets a direct answer *inline*, before the
conversation goes on. morphosyntax §8 (Azkarai & García Mayo 2015): the L1 serves word search —
«Quiero un пододеяльник» gets the Spanish word without breaking the talk. multilingual-education §1:
any language of the repertoire may be used, and the answer may draw on the closest known language
(IT↔ES for Roman).

`detect` finds the question without an LLM (so the prompt can ask for the answer in a separate
field); the model fills `say` = {term, answer, example, note}; `normalize_say` keeps the UI safe.
"""
from __future__ import annotations

import re
from typing import Any, Dict, Optional

# (kind, pattern) — the term is group "t". Quotes and trailing ? are stripped afterwards.
_ASK = [
    ("how_to_say", r"(?:¿\s*)?c[oó]mo se dice\s+(?:en (?:espa[nñ]ol|castellano)\s+)?(?P<t>[^?¿]+)"),
    ("how_to_say", r"как (?:сказать|будет|по-испански|называется)\s+(?:по-испански\s+)?(?P<t>[^?]+)"),
    ("how_to_say", r"how (?:do you|do i|to) say\s+(?P<t>[^?]+)"),
    ("meaning", r"(?:¿\s*)?qu[eé] (?:significa|quiere decir)\s+(?P<t>[^?¿]+)"),
    ("meaning", r"что (?:значит|означает)\s+(?P<t>[^?]+)"),
    ("meaning", r"what does\s+(?P<t>.+?)\s+mean"),
]
_CYRILLIC = re.compile(r"[А-Яа-яЁё][А-Яа-яЁё\- ]*[А-Яа-яЁё]|[А-Яа-яЁё]")
_LATIN = re.compile(r"[A-Za-zÁÉÍÓÚÑáéíóúñü]{2,}")
_MAX_TERM = 60


def _clean(term: str) -> str:
    term = term.strip().strip("«»\"'“”„.,:;!¡¿?").strip()
    term = re.sub(r"\s+(?:en|in|по)\s+(?:espa[nñ]ol|castellano|spanish|испанском)$", "", term, flags=re.I)
    return term.strip()


def _source(term: str) -> Optional[str]:
    return "ru" if _CYRILLIC.search(term) else None


def detect(message: str, target_language: Optional[str] = "es") -> Optional[Dict[str, Any]]:
    """{"kind": how_to_say | meaning | dropin, "term", "source"} or None.

    A drop-in is a Cyrillic word inside a message that is otherwise in the (Latin-script) target
    language; a message wholly in Russian is not a drop-in (that is just talking Russian)."""
    text = (message or "").strip()
    if not text:
        return None
    for kind, pattern in _ASK:
        m = re.search(pattern, text, flags=re.I)
        if m:
            term = _clean(m.group("t"))
            if term and len(term) <= _MAX_TERM:
                return {"kind": kind, "term": term, "source": _source(term)}
    if (target_language or "es").split("-")[0] in ("ru", "uk", "be"):
        return None
    cyr = _CYRILLIC.findall(text)
    rest = _CYRILLIC.sub(" ", text)
    if cyr and len(_LATIN.findall(rest)) >= 2:
        term = max((c.strip() for c in cyr), key=len)
        if len(term) <= _MAX_TERM:
            return {"kind": "dropin", "term": term, "source": "ru"}
    return None


def prompt_note(ask: Optional[Dict[str, Any]], settings: Dict[str, Any]) -> str:
    """Extra system-prompt lines for this turn (empty without a question)."""
    if not ask:
        return ""
    target, native = settings.get("target_language", "es"), settings.get("native_language", "ru")
    what = {"how_to_say": f'asks how to say "{ask["term"]}" in {target}',
            "meaning": f'asks what "{ask["term"]}" means',
            "dropin": f'used the word "{ask["term"]}" from another language because they did not know it in {target}'}
    return (f"\nWORD QUESTION (roadmap 3.5): in this message the learner {what[ask['kind']]}. "
            "Answer it directly and briefly in an extra JSON key \"say\": "
            f'{{"term": "<their word>", "answer": "<the word or chunk in {target}, with the article for nouns; '
            f'for a meaning question: the meaning in {native}>", "example": "<one short natural sentence in {target}>", '
            f'"note": "<optional, one short sentence in {native}: a usage tip, a false friend, or the similar word in '
            'another language the learner knows>" or null}. '
            "This is NOT an error: correction stays null for the word question. Then continue the conversation "
            "normally in the reply (you may use the new word once).\n")


def normalize_say(raw: Any, ask: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, str]]:
    """The model's `say` as {term, answer, example, note} with short strings, or None."""
    if isinstance(raw, list):
        raw = next((r for r in raw if isinstance(r, dict)), None)
    if not isinstance(raw, dict):
        return None

    def s(key: str, limit: int) -> str:
        v = raw.get(key)
        return str(v).strip()[:limit] if v not in (None, "", "null") else ""

    answer = s("answer", 120)
    if not answer:
        return None
    term = s("term", _MAX_TERM) or (ask or {}).get("term", "")
    return {"term": term, "answer": answer, "example": s("example", 200), "note": s("note", 240),
            "kind": (ask or {}).get("kind", "how_to_say")}
