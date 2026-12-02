"""Spaced repetition: lesson items into review cards + warm-up queue (roadmap C.3 slice 5 = 3.1 slice 1).

Cards are *derived* from the stored curriculum content; only their review state is stored, in
settings["srs"][language][card_id] (additive, no schema change). Two card sources:
- `chunk`: every key chunk of a unit (RU → ES recall) once the learner has met the unit in a lesson
  step (dialogue, practice or role-play). semantic-analysis §1: cards are multi-word chunks with
  their grammar, not isolated lemmas.
- `exercise`: a practice exercise the learner did not get right at the first try (with a hint or
  revealed) — targeted re-practice of their own weak spots (morphosyntax §10, sla §5).

A card enters the deck on the day its source step was done and is first due the *next* local day
(multilingual-education §4: spacing beats cramming; a same-day re-test would be massed practice).
Scheduling is SM-2-lite with three grades (again / hard / good), local days only. The grade is set by
the server from the learner's typed or spoken answer (Roman 2026-12-02: strict check, no self-grading).
Feedback follows the learner's stage (morphosyntax §10, sla §5–6: correct what they are ready for):
a card of the learner's level or below gets the full explanation; a card above it still marks the
error, but says the topic is studied properly later in the course (Roman 2026-12-02).
Warm-up = the first WARMUP_SIZE due cards (engagement.md rule 6: 1–2 min); it is not a cap — the
learner can always ask for more due cards (Roman 2026-12-01: the daily goal is a minimum).
Pure functions, no I/O except loading the curriculum content through its own loaders.
"""
from __future__ import annotations

import hashlib
import math
from datetime import date, timedelta
from typing import Dict, Iterable, List, Optional

from core.feedback import correction_diff
from core.lesson_flow import _local_day
from core.practice import GAP, _strip_marks, normalize

GRADES = ("again", "hard", "good")
START_EASE = 2.5
MIN_EASE = 1.3
WARMUP_SIZE = 5            # ≈ 1–2 min (engagement.md rule 6)
SECONDS_PER_CARD = 20
SOURCE_STEPS = ("input", "practice", "roleplay")
LEVELS = ("A1", "A2", "B1", "B2", "C1", "C2")
OPTIONAL_TAIL = ("por favor",)   # a polite tail the card may or may not have is not an error


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]


def chunk_card_id(unit_id: str, es: str) -> str:
    return f"chunk:{unit_id}:{_sha(normalize(es))}"


def unit_cards(unit, practice_set, settings: dict, tz_offset_min: int = 0) -> List[dict]:
    """Cards of one unit that are in the learner's deck, each with `intro` = local day it entered."""
    met = [_local_day((settings.get(s) or {}).get(unit.id, {}).get("at"), tz_offset_min) for s in SOURCE_STEPS]
    met = [d for d in met if d]
    if not met:
        return []
    first = min(met)
    base = {"unit": unit.id, "level": unit.level, "unit_title_ru": unit.title_ru}
    cards = [{**base, "id": chunk_card_id(unit.id, c.es), "kind": "chunk",
              "front_ru": c.ru, "answer": c.es, "intro": first} for c in unit.chunks]
    prec = (settings.get("practice") or {}).get(unit.id) or {}
    missed = prec.get("missed") or []
    pday = _local_day(prec.get("at"), tz_offset_min)
    if practice_set and pday:
        by_id = practice_set.by_id()
        for ex_id in missed:
            ex = by_id.get(ex_id)
            if not ex:
                continue
            front = ex.prompt if ex.kind == "order" else ex.prompt.replace(GAP, "…")
            g = next(g for g in unit.grammar if g.id == ex.grammar)
            cards.append({**base, "id": f"ex:{unit.id}:{ex.id}", "kind": "exercise",
                          "grammar_ru": g.label_ru, "tip_ru": g.tip_ru,
                          "front_ru": ex.instruction_ru, "prompt": front,
                          "answer": ex.full(ex.answers[0]),
                          "template": ex.prompt if ex.kind in ("gap", "choose") else None,
                          "accept": [ex.full(a) for a in ex.answers] + (list(ex.answers) if ex.kind in ("gap", "choose") else []),
                          "explain_ru": ex.explain_ru, "intro": pday})
    # a chunk with the same sentence as one of the learner's missed exercises is covered by that card
    ex_answers = {normalize(c["answer"]) for c in cards if c["kind"] == "exercise"}
    return [c for c in cards if c["kind"] == "exercise" or normalize(c["answer"]) not in ex_answers]


def due_day(card: dict, state: Optional[dict]) -> date:
    if state and state.get("due"):
        return date.fromisoformat(state["due"])
    return card["intro"] + timedelta(days=1)


def schedule(state: Optional[dict], grade: str, today: date) -> dict:
    """SM-2-lite. again: relearn (due today, interval reset, ease −0.2); hard: ×1.2 (ease −0.15);
    good: 1 → 3 days, then ×ease. Intervals in whole local days."""
    if grade not in GRADES:
        raise ValueError(f"unknown grade {grade}")
    s = {"reps": 0, "lapses": 0, "interval": 0, "ease": START_EASE, **(state or {})}
    ease, interval, reps = float(s["ease"]), int(s["interval"]), int(s["reps"])
    if grade == "again":
        ease, interval, reps = ease - 0.2, 0, 0
        s["lapses"] = int(s["lapses"]) + 1
    elif grade == "hard":
        ease, interval = ease - 0.15, max(1, round(interval * 1.2))
    else:
        interval = 1 if reps == 0 else 3 if reps == 1 else max(interval + 1, round(interval * ease))
        reps += 1
    return {**s, "ease": round(max(MIN_EASE, ease), 2), "interval": interval, "reps": reps,
            "due": (today + timedelta(days=interval)).isoformat(), "last": today.isoformat(),
            "last_grade": grade}


def queue(cards: Iterable[dict], states: Dict[str, dict], today: date) -> List[dict]:
    """Due cards: most overdue first; within a day, the learner's own slips before chunks;
    cards marked «again» today come last (relearn at the end of the session)."""
    due = [c for c in cards if due_day(c, states.get(c["id"])) <= today]

    def key(c):
        st = states.get(c["id"]) or {}
        again_today = st.get("last") == today.isoformat() and st.get("last_grade") == "again"
        return (again_today, due_day(c, st), c["kind"] != "exercise", c["id"])
    return sorted(due, key=key)


def public(card: dict) -> dict:
    """What the client shows before the attempt: the front only (the answer comes with the check)."""
    out = {k: card[k] for k in ("id", "kind", "unit", "level", "front_ru") if k in card}
    if card.get("prompt"):
        out["prompt"] = card["prompt"]
    return out


def _core(text: str) -> str:
    t = normalize(text)
    for tail in OPTIONAL_TAIL:
        t = " ".join(t.replace(tail, " ").split())
    return t


def level_rank(level: Optional[str]) -> int:
    return LEVELS.index(level) if level in LEVELS else -1


def stage_feedback(card: dict, learner_level: Optional[str]) -> dict:
    """Full explanation for a card at or below the learner's level; above it, a short «later» note
    (the error is still shown: serious errors are pointed out, the rule is studied later)."""
    ahead = level_rank(learner_level) >= 0 and level_rank(card.get("level")) > level_rank(learner_level)
    if ahead:
        return {"stage": "later",
                "stage_note_ru": f"Это тема уровня {card['level']} — пока запомни фразу целиком. "
                                 f"Подробно разберём позже в курсе, в уроке «{card.get('unit_title_ru', '')}»."}
    out = {"stage": "now"}
    for k in ("explain_ru", "grammar_ru", "tip_ru"):
        if card.get(k):
            out[k] = card[k]
    return out


def check(card: dict, response: Optional[str], mode: str = "typed",
          learner_level: Optional[str] = None) -> dict:
    """Strict check of a typed or spoken recall; the server sets the grade (Roman 2026-12-02).
    typed: exact → good, accent / tilde only → hard (in Spanish they change the word), else again.
    spoken: speech recognition writes accents itself, so an accent-only mismatch counts as right;
    it checks that a recogniser understood the phrase, not fine phonetics (that is roadmap 6.2).
    Empty answer («не помню») → again, the answer is shown."""
    response = (response or "").strip()
    answer = card["answer"]
    accept = card.get("accept") or [answer]
    out = {"answer": answer, "mode": mode, "response": response}
    if not response:
        return {**out, "result": "unknown", "grade": "again", **stage_feedback(card, learner_level)}
    got = _core(response)
    if any(got == _core(a) for a in accept):
        return {**out, "result": "correct", "grade": "good"}
    near = next((a for a in accept if _strip_marks(got) == _strip_marks(_core(a))), None)
    tpl = card.get("template")
    fixed = normalize(tpl.replace(GAP, " ")).split() if tpl else []
    if tpl and not all(w in got.split() for w in fixed):    # only the gap was typed: diff the whole sentence
        response = tpl.replace(GAP, response)
        if near and not all(w in _core(near).split() for w in fixed):
            near = tpl.replace(GAP, near)
    if near and mode == "spoken":
        return {**out, "result": "correct", "grade": "good"}
    if near:
        return {**out, "result": "accent", "grade": "hard",
                "note_ru": "Почти! Ударение или тильда не на месте — в испанском они меняют слово.",
                "diff": correction_diff(response, near)}
    note = ("Распознано не так — попробуй сказать ещё раз чётче или напиши." if mode == "spoken"
            else "Пока не совсем так — сравни со своим вариантом.")
    return {**out, "result": "wrong", "grade": "again", "note_ru": note,
            "diff": correction_diff(response, answer), **stage_feedback(card, learner_level)}


def minutes_for_reviews(n: int) -> int:
    return math.ceil(n * SECONDS_PER_CARD / 60) if n else 0


def summary(cards: List[dict], states: Dict[str, dict], today: date, reviewed_today: int = 0) -> dict:
    """`reviewed_today` = reviews logged today (settings.srs_log), counted toward the daily goal."""
    q = queue(cards, states, today)
    out = {"deck": len(cards), "due": len(q), "warmup": min(WARMUP_SIZE, len(q)),
            "warmup_minutes": max(1, round(min(WARMUP_SIZE, len(q)) * SECONDS_PER_CARD / 60)) if q else 0,
            "reviewed_today": reviewed_today, "minutes_today": minutes_for_reviews(reviewed_today),
            "next_due": min((due_day(c, states.get(c["id"])) for c in cards), default=None)}
    if out["next_due"]:
        out["next_due"] = out["next_due"].isoformat()
    return out
