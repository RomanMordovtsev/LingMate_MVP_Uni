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
Scheduling is SM-2-lite with three self-grades (again / hard / good), local days only.
Warm-up = the first WARMUP_SIZE due cards (engagement.md rule 6: 1–2 min); it is not a cap — the
learner can always ask for more due cards (Roman 2026-12-01: the daily goal is a minimum).
Pure functions, no I/O except loading the curriculum content through its own loaders.
"""
from __future__ import annotations

import hashlib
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
    cards = [{"id": chunk_card_id(unit.id, c.es), "kind": "chunk", "unit": unit.id,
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
            cards.append({"id": f"ex:{unit.id}:{ex.id}", "kind": "exercise", "unit": unit.id,
                          "front_ru": ex.instruction_ru, "prompt": front,
                          "answer": ex.full(ex.answers[0]),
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
    """What the client shows: the front, and the answer for self-grading after the attempt."""
    out = {k: card[k] for k in ("id", "kind", "unit", "front_ru", "answer") if k in card}
    for k in ("prompt", "explain_ru"):
        if card.get(k):
            out[k] = card[k]
    return out


def check(card: dict, response: Optional[str]) -> dict:
    """Compare a typed recall with the answer (optional — the learner may just say it aloud).
    Suggests a grade; the learner decides (self-grading)."""
    response = (response or "").strip()
    answer = card["answer"]
    if not response:
        return {"result": "shown", "answer": answer, "suggested": None}
    got = normalize(response)
    accept = card.get("accept") or [answer]
    if any(got == normalize(a) for a in accept):
        return {"result": "correct", "answer": answer, "suggested": "good"}
    near = next((a for a in accept if _strip_marks(got) == _strip_marks(normalize(a))), None)
    if near:
        return {"result": "accent", "answer": answer, "suggested": "good",
                "note_ru": "Почти! Проверь ударение или тильду.",
                "diff": correction_diff(response, near)}
    return {"result": "different", "answer": answer, "suggested": "again",
            "note_ru": "Сравни со своим вариантом. Если смысл тот же и фраза естественная — смело ставь «Помню».",
            "diff": correction_diff(response, answer)}


def summary(cards: List[dict], states: Dict[str, dict], today: date) -> dict:
    q = queue(cards, states, today)
    reviewed_today = sum(1 for s in states.values() if s.get("last") == today.isoformat())
    out = {"deck": len(cards), "due": len(q), "warmup": min(WARMUP_SIZE, len(q)),
            "warmup_minutes": max(1, round(min(WARMUP_SIZE, len(q)) * SECONDS_PER_CARD / 60)) if q else 0,
            "reviewed_today": reviewed_today,
            "next_due": min((due_day(c, states.get(c["id"])) for c in cards), default=None)}
    if out["next_due"]:
        out["next_due"] = out["next_due"].isoformat()
    return out
