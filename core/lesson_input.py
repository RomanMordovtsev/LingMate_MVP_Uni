"""Input + noticing step of a curriculum lesson (roadmap C.3, slice 2). Pure, no LLM, no I/O
except loading `curriculum/<lang>/input/<unit-id>.yaml`.

One file per unit: a short dialogue in context (read + listened to with browser TTS), the spans
of the unit's target forms inside it, one meaning question and 1–2 form questions, and which
transfer-map rules (1.5) explain the unit's grammar points for learners of each known language.

Lesson order inside the step (the UI follows it):
1. Meaning first — listen / read, answer one comprehension question (morphosyntax §1: the
   input stays communicative; syllabus-design §3: pre-task input in context).
2. Noticing — the target forms are highlighted in the same dialogue (textual enhancement,
   morphosyntax §6, Luquin & García Mayo 2023), with a short rule card in the learner's L1 and
   the contrast with the languages they know (morphosyntax §6–7, sla §4, multilingual-education §1).
3. Form questions — "which form did they use / why" (noticing → awareness, syllabus-design §5).
Then on to controlled practice (slice 1). Comprehension answers are not errors: nothing goes
into the error log here (the log is for the learner's own production, 1.6).
"""
from __future__ import annotations

import hashlib
import re
import random
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Dict, Iterable, List, Literal, Optional

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from core.curriculum import CURRICULUM_DIR, Unit
from core.pedagogy.l1_maps import _PAIRS, _as_dict, fold, repertoire

SHUFFLE_SALT = "lingmate-input-v1"
ALL_RULES = {r.id: r for rules in _PAIRS.values() for r in rules}


class Notice(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1)   # exact substring of the line
    grammar: str                      # grammar point id of the unit


class Line(BaseModel):
    model_config = ConfigDict(extra="forbid")
    who: str = Field(min_length=1)
    es: str = Field(min_length=2)     # target-language text (key kept short; any target language)
    ru: str = Field(min_length=2)     # UI-language translation, hidden by default
    notice: List[Notice] = []

    @model_validator(mode="after")
    def _spans(self):
        for n in self.notice:
            if n.text not in self.es:
                raise ValueError(f"notice «{n.text}» is not in the line «{self.es}»")
        if sum(len(p["text"]) for p in self.parts() if "grammar" in p) != sum(len(n.text) for n in self.notice):
            raise ValueError(f"notices overlap or repeat in «{self.es}»")
        return self

    def parts(self) -> List[dict]:
        """The line split into segments, highlighted ones carry their grammar id (no HTML)."""
        spans, pos = [], 0
        for n in sorted(self.notice, key=lambda n: self.es.find(n.text)):
            start = self.es.find(n.text, pos)
            if start < 0:
                continue
            if start > pos:
                spans.append({"text": self.es[pos:start]})
            spans.append({"text": n.text, "grammar": n.grammar})
            pos = start + len(n.text)
        if pos < len(self.es):
            spans.append({"text": self.es[pos:]})
        return spans


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^[a-z0-9-]+$")
    focus: Literal["meaning", "form"]
    grammar: Optional[str] = None     # required for form questions
    question_ru: str = Field(min_length=5)
    options: List[str] = Field(min_length=2)
    answer: str
    explain_ru: str = Field(min_length=5)

    @model_validator(mode="after")
    def _shape(self):
        if self.answer not in self.options:
            raise ValueError(f"{self.id}: the answer is not among the options")
        if len(set(self.options)) != len(self.options):
            raise ValueError(f"{self.id}: duplicate options")
        if self.focus == "form" and not self.grammar:
            raise ValueError(f"{self.id}: a form question needs its grammar point")
        return self

    def shown_options(self) -> List[str]:
        opts = list(self.options)
        random.Random(int(hashlib.sha256(f"{SHUFFLE_SALT}:{self.id}".encode()).hexdigest(), 16)).shuffle(opts)
        return opts

    def public(self) -> dict:
        return {"id": self.id, "focus": self.focus, "grammar": self.grammar,
                "question_ru": self.question_ru, "options": self.shown_options()}


class InputSet(BaseModel):
    model_config = ConfigDict(extra="forbid")
    unit: str
    setting_ru: str = Field(min_length=10)   # who, where, why: the context before listening
    lines: List[Line] = Field(min_length=4, max_length=12)
    questions: List[Question] = Field(min_length=2, max_length=4)
    transfer: Dict[str, List[str]] = {}      # grammar id → transfer rule ids (1.5)

    def by_id(self) -> Dict[str, Question]:
        return {q.id: q for q in self.questions}


class InputError(ValueError):
    pass


def _chunk_variants(chunk: str) -> List[str]:
    """«¿Subes? / ¿Bajas?» → both; punctuation, case and accents ignored; «…» placeholders dropped."""
    out = []
    for part in chunk.split(" / "):
        words = fold(part).replace("…", " ").translate(str.maketrans("", "", "¿¡?!.,;:")).split()
        if words:
            out.append(" ".join(words))
    return out


def chunks_used(inp: InputSet, unit: Unit) -> List[str]:
    text = " ".join(fold(l.es).translate(str.maketrans("", "", "¿¡?!.,;:")) for l in inp.lines)
    text = " " + " ".join(text.split()) + " "
    return [c.es for c in unit.chunks if any(f" {v} " in text for v in _chunk_variants(c.es))]


_WORD = re.compile(r"\w+")


_CLITIC = {"la": "lo", "los": "lo", "las": "lo"}   # me lo llevo = me la llevo: the same chunk, another object


MAX_GAP = 4   # «Mi correo es… arroba… punto com.»: up to 4 words where the chunk has «…»


def _segments(chunk: str) -> List[List[List[str]]]:
    """Per « / » variant, the word segments between «…» placeholders (folded, clitics unified)."""
    out = []
    for part in chunk.split(" / "):
        segs = [[_CLITIC.get(w, w) for w in _WORD.findall(fold(seg))] for seg in part.split("…")]
        segs = [sg for sg in segs if sg]
        if segs:
            out.append(segs)
    return out


def _find_chunk(line: str, chunk: str) -> Optional[tuple]:
    """(start, end) in `line` of the first occurrence of the chunk (case, accents and punctuation
    ignored; lo / la / los / las count as one; «…» = a gap of 1–MAX_GAP words), or None."""
    toks = [(m.start(), m.end(), _CLITIC.get(fold(m.group()), fold(m.group()))) for m in _WORD.finditer(line)]
    words = [t[2] for t in toks]

    def match(segs, at, first):
        if not segs:
            return at
        seg, rest = segs[0], segs[1:]
        starts = [at] if first else range(at + 1, min(at + MAX_GAP, len(words)) + 1)
        for st in starts:
            if words[st:st + len(seg)] == seg:
                end = match(rest, st + len(seg), False)
                if end is not None:
                    return end
        return None

    for segs in _segments(chunk):
        for i in range(len(words)):
            end = match(segs, i, True)
            if end is not None:
                return toks[i][0], toks[end - 1][1]
    return None


def chunk_encounters(inp: InputSet, unit: Unit) -> List[dict]:
    """3.11 slice 5 (semantic-analysis §22, Macis et al. 2021): the unit's key chunks are made
    noticeable after the meaning question — each with how often it occurs in the dialogue and the
    dialogue lines it occurs in, the chunk marked (`parts` with `chunk: true`); a chunk the dialogue
    does not use is listed with its meaning only."""
    out = []
    for c in unit.chunks:
        lines = []
        for l in inp.lines:
            span = _find_chunk(l.es, c.es)
            if span:
                a, b = span
                parts = [p for p in ({"text": l.es[:a]}, {"text": l.es[a:b], "chunk": True}, {"text": l.es[b:]}) if p["text"]]
                lines.append({"who": l.who, "text": l.es, "parts": parts})
        out.append({"es": c.es, "ru": c.ru, "times": len(lines), "lines": lines})
    return out


def validate_set(inp: InputSet, unit: Unit) -> InputSet:
    grammar = {g.id for g in unit.grammar}
    used = {n.grammar for l in inp.lines for n in l.notice}
    if used - grammar:
        raise InputError(f"{inp.unit}: unknown grammar point highlighted: {sorted(used - grammar)}")
    if grammar - used:
        raise InputError(f"{inp.unit}: grammar points never highlighted: {sorted(grammar - used)}")
    ids = [q.id for q in inp.questions]
    if len(set(ids)) != len(ids):
        raise InputError(f"{inp.unit}: duplicate question ids")
    if inp.questions[0].focus != "meaning" or sum(q.focus == "meaning" for q in inp.questions) != 1:
        raise InputError(f"{inp.unit}: exactly one meaning question, and it comes first")
    bad = [q.id for q in inp.questions if q.grammar and q.grammar not in grammar]
    if bad:
        raise InputError(f"{inp.unit}: unknown grammar point in questions {bad}")
    for g, rule_ids in inp.transfer.items():
        if g not in grammar:
            raise InputError(f"{inp.unit}: transfer for unknown grammar point {g}")
        missing = [r for r in rule_ids if r not in ALL_RULES]
        if missing:
            raise InputError(f"{inp.unit}: unknown transfer rules {missing}")
    if len(chunks_used(inp, unit)) < 2:
        raise InputError(f"{inp.unit}: the dialogue should use at least 2 of the unit's chunks")
    return inp


def load_set(language: str, unit: Unit, root: Path = CURRICULUM_DIR) -> Optional[InputSet]:
    path = root / language / "input" / f"{unit.id}.yaml"
    if not path.is_file():
        return None
    try:
        inp = InputSet.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")) or {})
    except ValueError as e:
        raise InputError(f"{path.name}: {e}") from e
    if inp.unit != unit.id:
        raise InputError(f"{path.name}: unit {inp.unit} != {unit.id}")
    return validate_set(inp, unit)


@lru_cache(maxsize=32)
def input_for(language: str, unit_id: str) -> Optional[InputSet]:
    from core.curriculum import get_unit
    unit = get_unit(language, unit_id)
    return load_set(language, unit) if unit else None


def grammar_cards(inp: InputSet, unit: Unit, settings: Optional[dict] = None) -> List[dict]:
    """Rule cards for the noticing step: the unit's tip + the contrast with each language the
    learner knows (only rules whose source language is in their repertoire), note in their L1."""
    langs = repertoire(settings)
    native = langs[0] if langs else "ru"
    cards, shown = [], set()
    for g in unit.grammar:
        # a contrast shared by several grammar points is shown once, on the first card
        rules = [ALL_RULES[r] for r in inp.transfer.get(g.id, [])
                 if ALL_RULES[r].source in langs and r not in shown]
        shown.update(r.id for r in rules)
        rules.sort(key=lambda r: langs.index(r.source))
        cards.append({"id": g.id, "label_ru": g.label_ru, "tip_ru": g.tip_ru, "examples": g.examples,
                      "transfer": [_as_dict(r, native) for r in rules]})
    return cards


def public(inp: InputSet, unit: Unit, settings: Optional[dict] = None) -> dict:
    """Everything the client needs, without the answer key."""
    return {"unit": unit.id, "title_ru": unit.title_ru, "title_target": unit.title_target,
            "variant": unit.variant, "setting_ru": inp.setting_ru,
            "lines": [{"who": l.who, "text": l.es, "ru": l.ru, "parts": l.parts()} for l in inp.lines],
            "questions": [q.public() for q in inp.questions],
            "grammar": grammar_cards(inp, unit, settings),
            "chunks": chunk_encounters(inp, unit)}


def check(q: Question, choice: Optional[str]) -> dict:
    """One attempt per question: comprehension is not graded, the answer is always shown."""
    ok = (choice or "") == q.answer
    return {"question_id": q.id, "correct": ok, "answer": q.answer, "explain_ru": q.explain_ru,
            "note_ru": None if ok or q.focus == "form" else "Ничего страшного — послушай диалог ещё раз, уже зная ответ."}


def summarize(inp: InputSet, results: Iterable[dict]) -> dict:
    by_id = inp.by_id()
    seen = {r["question_id"]: bool(r.get("correct")) for r in results if r.get("question_id") in by_id}
    meaning = [q.id for q in inp.questions if q.focus == "meaning"]
    form = [q.id for q in inp.questions if q.focus == "form"]
    return {"unit": inp.unit, "answered": len(seen), "total": len(inp.questions),
            "meaning_ok": all(seen.get(i, False) for i in meaning),
            "form_right": sum(seen.get(i, False) for i in form), "form_total": len(form),
            "status": "listened",
            "next_ru": "Теперь закрепим эти формы в упражнениях."}


def record(summary: dict, now: Optional[datetime] = None) -> dict:
    return {**{k: summary[k] for k in ("answered", "total", "meaning_ok", "form_right", "form_total", "status")},
            "at": (now or datetime.now(timezone.utc)).isoformat(timespec="seconds")}
