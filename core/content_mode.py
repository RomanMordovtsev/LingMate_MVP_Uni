"""Content mode (roadmap 4.6, slice 1): curriculum/<lang>/content.yaml.

syllabus-design §7 (CLIL / CBI): learn content through the language; for learners without a
relocation goal (and for everyone on a free evening). A short graded text on a topic the learner
cares about (profile interests first), 3 glossed words, two opinion questions; «Обсудить с Юдзи»
starts the normal chat with the text as context, so corrections, the error log and mastery all
work as usual. The model gets a short teacher note with the text (`chat_note`).
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Dict, Iterable, List, Optional

import yaml
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent / "curriculum"


class Gloss(BaseModel):
    es: str
    ru: str


class Text(BaseModel):
    id: str = Field(pattern=r"^[a-z-]+$")
    title: str
    tags: List[str] = Field(min_length=1)
    text: str = Field(min_length=100, max_length=600)
    glossary: List[Gloss] = Field(min_length=2, max_length=4)
    questions: List[str] = Field(min_length=1, max_length=3)


class ContentSet(BaseModel):
    language: str
    level: str
    texts: List[Text] = Field(min_length=1)


@lru_cache(maxsize=None)
def content_for(language: str) -> Optional[ContentSet]:
    path = ROOT / language / "content.yaml"
    if not path.exists():
        return None
    return ContentSet(**yaml.safe_load(path.read_text(encoding="utf-8")))


def ranked(language: str, interests: Iterable[str], read: Iterable[str] = ()) -> List[dict]:
    """Texts for the learner: matching interests first, unread before read."""
    cs = content_for(language)
    if not cs:
        return []
    wants = [i.lower() for i in interests or []]
    read = set(read)

    def match(t: Text) -> bool:
        return any(w in tag.lower() or tag.lower() in w for w in wants for tag in t.tags)

    order = sorted(cs.texts, key=lambda t: (not match(t), t.id in read))
    return [{"id": t.id, "title": t.title, "match": match(t), "read": t.id in read} for t in order]


def get(language: str, text_id: str) -> Optional[Text]:
    cs = content_for(language)
    return next((t for t in cs.texts if t.id == text_id), None) if cs else None


def chat_note(t: Optional[Text]) -> str:
    if t is None:
        return ""
    return (f"\nCONTENT MODE (roadmap 4.6): the learner has just read this short text: «{t.text}» "
            f"Talk about its content and ask for their opinion and experience (e.g. {t.questions[0]}); "
            f"use the words {', '.join(g.es for g in t.glossary)} naturally once; keep it a conversation, "
            "not a comprehension test.\n")
