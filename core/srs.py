"""Spaced repetition: lesson items into review cards + warm-up queue (roadmap C.3 slice 5 = 3.1 slice 1).

Cards are *derived* from the stored curriculum content; only their review state is stored, in
settings["srs"][language][card_id] (additive, no schema change). Two card sources:
- `chunk`: every key chunk of a unit (RU → ES recall) once the learner has met the unit in a lesson
  step (dialogue, practice or role-play). semantic-analysis §1: cards are multi-word chunks with
  their grammar, not isolated lemmas.
- `exercise`: a practice exercise the learner did not get right at the first try (with a hint or
  revealed) — targeted re-practice of their own weak spots (morphosyntax §10, sla §5).
- `error`: the learner's own phrase from free production (chat / role-play) in an error category the
  error log marks as *persistent* (1.6: several days over ≥ 1 week, or the same form on ≥ 2 days).
  sla §5 (Han 2004): persistent errors → escalate with explicit feedback + targeted practice + pushed
  output; the card shows the learner's sentence and asks for the fixed one (output, not recognition),
  the feedback is the diff «not X but Y» (negative evidence, sla §9). At most ERROR_CARDS_PER_CATEGORY
  forms per category (recurrent forms first, then the most recent). Drill slips never make a card here
  (they already have `exercise` cards). A correction can be wrong (it comes from an LLM), so the learner
  can remove such a card («Это не ошибка»): the state keeps `suspended`, the card leaves the queue.
  The stored correction is one right version, not the only one (Roman 2026-12-15, option b): an
  answer that does not match is judged by the LLM (`judged`); an accepted variant is stored in the
  card's state (`accepted`) and counts as right without a new call; without a model it is not graded.

A card enters the deck on the day its source step was done and is first due the *next* local day
(multilingual-education §4: spacing beats cramming; a same-day re-test would be massed practice).
Scheduling is SM-2-lite with three grades (again / hard / good), local days only. The grade is set by
the server from the learner's typed or spoken answer (Roman 2026-12-02: strict check, no self-grading).
Feedback follows the learner's stage (morphosyntax §10, sla §5–6: correct what they are ready for):
a card of the learner's level or below gets the full explanation; a card above it still marks the
error, but says the topic is studied properly later in the course (Roman 2026-12-02).
Warm-up = the first WARMUP_SIZE due cards (engagement.md rule 6: 1–2 min); it is not a cap — the
learner can always ask for more due cards (Roman 2026-12-01: the daily goal is a minimum).
Offline warm-up (roadmap C.8 slice e): while online the page keeps a small `offline_pack` of the cards
due in the next days (front + answer, shown only after the attempt); answers given offline are queued
on the device and graded here on reconnect (`sync_day` + the same strict `check`), on the local day
they were given, so the schedule and the daily goal count that day. The grade is never set by the client.
Recall ladder for lesson chunks (3.11 slice 1, semantic-analysis §21): recognition is not recall, so a
chunk card climbs the steps — `choose` (multiple choice among the unit's chunks, only the first step
for a new item), `hint` (form recall with the first letter of every word, as in Macis et al.'s
*a d___ silence*), `recall` (form recall, no help). Between the choice and the hint comes `meaning`
(meaning recall, McLean 2021: the Spanish chunk is shown, the learner writes what it means in Russian or
English); a free translation cannot be checked strictly by string, so an answer that is not the stored
meaning is judged by the LLM (Roman 2026-12-24: spending quota on it is fine); without a model it is
not graded («unverified»), as with error cards. A right answer moves one step up, a wrong one
(«again») one step down; the step is kept in the card's state (`stage`). A chunk counts as known
(«держится» in the weekly report) only at the `recall` step. Cards reviewed before the ladder existed
have no `stage` and stay at `recall` (they were already typed from memory).
Learning burden (3.11 slice 2, semantic-analysis §23): a chunk tagged `cognate` skips the choice and
starts at `hint`; `false_friend` and `opaque` chunks are heavier — their intervals grow more slowly
(HEAVY_FACTOR), so they come back more often; a false friend shows its note after every answer.
Pure functions, no I/O except loading the curriculum content through its own loaders.
"""
from __future__ import annotations

import hashlib
import math
import re
from datetime import date, datetime, timedelta
from typing import Dict, Iterable, List, Optional

from core.feedback import correction_diff
from core.lesson_flow import _local_day
from core.error_log import summarize
from core.mastery import CATEGORY_RU
from core.practice import GAP, _strip_marks, normalize

GRADES = ("again", "hard", "good")
START_EASE = 2.5
MIN_EASE = 1.3
WARMUP_SIZE = 5            # ≈ 1–2 min (engagement.md rule 6)
SECONDS_PER_CARD = 20
SOURCE_STEPS = ("input", "practice", "roleplay")
LEVELS = ("A1", "A2", "B1", "B2", "C1", "C2")
OPTIONAL_TAIL = ("por favor",)   # a polite tail the card may or may not have is not an error
ERROR_CARDS_PER_CATEGORY = 3
ERROR_SENTENCE_MAX_WORDS = 16
OFFLINE_PACK_SIZE = 20           # cards kept on the device for a warm-up without internet
OFFLINE_DAYS_AHEAD = 3           # cards due up to 3 days ahead (a weekend trip without data)
OFFLINE_MAX_AGE_DAYS = 14        # older queued answers are dropped on sync (the schedule moved on)
STAGES = ("choose", "meaning", "hint", "recall")   # 3.11: recognition → meaning recall → form recall (hint) → form recall
STAGE_RU = {"choose": "шаг 1 из 4: узнай", "meaning": "шаг 2 из 4: что значит", "hint": "шаг 3 из 4: по первым буквам",
            "recall": "шаг 4 из 4: по памяти"}
MEANING_FRONT_RU = "Что значит эта фраза? Напиши по-русски (можно и по-английски)."
HEAVY = ("false_friend", "opaque")
HEAVY_FACTOR = 0.7                       # interval growth of heavy chunks vs a regular one
BURDEN_RU = {"cognate": "похоже на знакомое слово", "false_friend": "ложный друг"}
SYNC_KEEP_IDS = 300              # ids of synced offline answers kept to ignore a repeated upload    # longer sentences: the card shows only the corrected fragment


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
              "front_ru": c.ru, "answer": c.es, "intro": first,
              "siblings": [o.es for o in unit.chunks if o.es != c.es],
              **({"burden": c.burden} if c.burden else {}),
              **({"tag_ru": BURDEN_RU[c.burden]} if c.burden in BURDEN_RU else {}),
              **({"explain_ru": c.burden_ru} if c.burden_ru else {})} for c in unit.chunks]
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


def _parse_day(value) -> Optional[date]:
    try:
        return datetime.fromisoformat(str(value)).date()
    except (TypeError, ValueError):
        return None


def _sentence_with(message: str, original: str) -> Optional[str]:
    """The sentence of `message` that contains `original` (case-insensitive), if short enough."""
    for sent in re.split(r"(?<=[.!?])\s+", (message or "").strip()):
        if original.lower() in sent.lower():
            return sent if len(sent.split()) <= ERROR_SENTENCE_MAX_WORDS else None
    return None


def _fix_sentence(sentence: str, original: str, corrected: str) -> str:
    i = sentence.lower().index(original.lower())
    return sentence[:i] + corrected + sentence[i + len(original):]


def error_cards(entries: List[dict], language: str, now: Optional[datetime] = None) -> List[dict]:
    """Cards from the learner's own free-production errors in persistent categories (see module doc).
    `intro` = the day the form was first seen, so a card is due at once when the category becomes
    persistent (the form is at least a day old), else the next day."""
    entries = [e for e in entries if (e.get("target_language") or language) == language]
    persistent = {p["category"]: p for p in summarize(entries, now=now)["persistent"]}
    free = [e for e in entries if e.get("mode") != "practice" and e.get("error_category") in persistent
            and (e.get("original") or "").strip() and (e.get("corrected") or "").strip()
            and _parse_day(e.get("created_at"))]
    cards: List[dict] = []
    for cat, p in persistent.items():
        recurrent = {(f["original"].strip().lower(), f["corrected"].strip().lower()) for f in p["recurrent_forms"]}
        forms: Dict[tuple, List[dict]] = {}
        for e in free:
            if e["error_category"] == cat:
                forms.setdefault((e["original"].strip().lower(), e["corrected"].strip().lower()), []).append(e)
        # recurrent forms first, then the most recently seen
        order = sorted(forms, key=lambda k: (k not in recurrent, -max(_parse_day(e["created_at"]).toordinal()
                                                                     for e in forms[k])))
        for key in order[:ERROR_CARDS_PER_CATEGORY]:
            seen = forms[key]
            last = max(seen, key=lambda e: str(e["created_at"]))
            original, corrected = last["original"].strip(), last["corrected"].strip()
            sentence = _sentence_with(last.get("message") or "", original)
            prompt, answer = original, corrected
            if sentence and normalize(sentence) != normalize(original):
                prompt, answer = sentence, _fix_sentence(sentence, original, corrected)
            cards.append({"id": f"err:{cat}:{_sha(normalize(original) + '→' + normalize(corrected))}",
                          "kind": "error", "category": cat, "category_ru": CATEGORY_RU.get(cat, cat),
                          "front_ru": f"Фраза из твоего разговора. Как сказать правильно? Тема: {CATEGORY_RU.get(cat, cat)}.",
                          "prompt": prompt, "answer": answer, "accept": list(dict.fromkeys([answer, corrected])),
                          "explain_ru": last.get("explanation") or "", "times": len(seen),
                          "intro": min(_parse_day(e["created_at"]) for e in seen)})
    return cards


def active(cards: Iterable[dict], states: Dict[str, dict]) -> List[dict]:
    """Cards the learner has not removed («Это не ошибка»)."""
    return [c for c in cards if not (states.get(c["id"]) or {}).get("suspended")]


def with_state(card: dict, state: Optional[dict]) -> dict:
    """Variants the LLM accepted earlier for this learner's error card count as right answers."""
    extra = (state or {}).get("accepted") or []
    return {**card, "accept": list(dict.fromkeys((card.get("accept") or [card["answer"]]) + extra))} if extra else card


def needs_judge(card: dict, res: dict) -> bool:
    """A typed / spoken answer to an error card that is neither right nor an accent slip,
    or a meaning (3.11 `meaning` step) that is not the stored one word for word."""
    return (card.get("kind") == "error" or card.get("stage") == "meaning") and res.get("result") == "wrong"


def judged(res: dict, verdict: Optional[dict], meaning: bool = False) -> dict:
    """Merge the LLM verdict into a check result. None (no model) → `unverified`, not graded."""
    if meaning:
        if verdict is None:
            return {**res, "result": "unverified", "grade": None,
                    "note_ru": "Не совпало с переводом, который у меня записан, а проверить твой вариант сейчас "
                               "не могу: модель недоступна. Карточка не засчитана — вернётся позже."}
        if verdict["acceptable"]:
            return {**res, "result": "alternative", "grade": "good", "note_ru": "Смысл верный!",
                    "reason_ru": verdict.get("reason_ru", "")}
        return {**res, "reason_ru": verdict.get("reason_ru", "")}
    if verdict is None:
        return {**res, "result": "unverified", "grade": None, "diff": None,
                "note_ru": "Не совпало с исправлением, которое я сохранил, а проверить другой вариант сейчас не "
                           "могу: модель недоступна. Карточка не засчитана ни так, ни так — вернётся позже."}
    if verdict["acceptable"]:
        return {**res, "result": "alternative", "grade": "good", "diff": None,
                "note_ru": "Тоже правильно! Я раньше исправил по-другому — оба варианта годятся.",
                "reason_ru": verdict.get("reason_ru", "")}
    return {**res, "reason_ru": verdict.get("reason_ru", "")}


def stage_of(card: dict, state: Optional[dict]) -> Optional[str]:
    """The ladder step of a chunk card (None for other kinds). No state = a new card → `choose`;
    a state from before the ladder (no `stage`) → `recall`."""
    if card.get("kind") != "chunk":
        return None
    if not state:
        return "hint" if card.get("burden") == "cognate" else STAGES[0]
    return state.get("stage") if state.get("stage") in STAGES else "recall"


def first_letters(text: str) -> str:
    """«¿Me pones una caña?» → «¿M… p… u… c…?»: the first letter of every word, punctuation kept."""
    return re.sub(r"(\w)\w*", lambda m: m.group(1) + "…", text)


def staged(card: dict, state: Optional[dict], meaning_ok: bool = True) -> dict:
    """The card as shown at its ladder step: `choose` adds up to 3 options (the answer + 2 other chunks
    of the same unit, fixed order per card), `hint` adds the first letters, `recall` adds nothing."""
    stage = stage_of(card, state)
    if stage is None:
        return card
    if stage == "meaning" and not meaning_ok:   # no model / daily limit: a free translation cannot be judged
        stage = "hint"
    out = {**card, "stage": stage, "stage_ru": STAGE_RU[stage]}
    if stage == "choose":
        others = sorted(card.get("siblings") or [], key=lambda o: _sha(card["id"] + o))[:2]
        if not others:            # nothing to choose from: start with the hint
            return staged(card, {**(state or {}), "stage": "hint"}, meaning_ok)
        out["options"] = sorted([card["answer"]] + others, key=lambda o: _sha(card["id"] + "·" + o))
    elif stage == "meaning":
        out.update({"front_ru": MEANING_FRONT_RU, "prompt": card["answer"], "phrase": card["answer"],
                    "answer": card["front_ru"], "accept": [card["front_ru"]]})
    elif stage == "hint":
        out["hint"] = first_letters(card["answer"])
    return out


def advance(state: dict, stage: Optional[str], grade: str) -> dict:
    """Move a chunk card one ladder step up (good / hard) or down (again); other kinds unchanged."""
    if stage is None:
        return state
    i = STAGES.index(stage)
    i = max(0, i - 1) if grade == "again" else min(len(STAGES) - 1, i + 1)
    return {**state, "stage": STAGES[i]}


def stage_note(old: Optional[str], new: Optional[str]) -> Optional[str]:
    """One line for the learner after the answer: what the next review of this chunk looks like."""
    if old is None or new is None:
        return None
    if new == "recall" and old == "recall":
        return None
    if STAGES.index(new) > STAGES.index(old):
        return {"meaning": "В следующий раз покажу испанскую фразу — напишешь, что она значит.",
                "hint": "В следующий раз напишешь сам(а) — с первыми буквами как подсказкой.",
                "recall": "В следующий раз — по памяти, без подсказки. Тогда фраза будет считаться выученной."}[new]
    if STAGES.index(new) < STAGES.index(old):
        return {"choose": "Вернёмся к выбору из вариантов — сначала узнать, потом вспомнить.",
                "meaning": "В следующий раз — снова: что значит эта фраза.",
                "hint": "В следующий раз дам первые буквы как подсказку."}[new]
    return None


def is_heavy(card: dict) -> bool:
    return card.get("kind") == "chunk" and card.get("burden") in HEAVY


def is_known(state: Optional[dict]) -> bool:
    """A card holds (weekly report): interval ≥ 7 days, not removed, and — for a chunk — at `recall`."""
    return (isinstance(state, dict) and int(state.get("interval") or 0) >= 7 and not state.get("suspended")
            and state.get("stage", "recall") == "recall")


def due_day(card: dict, state: Optional[dict]) -> date:
    if state and state.get("due"):
        return date.fromisoformat(state["due"])
    return card["intro"] + timedelta(days=1)


def schedule(state: Optional[dict], grade: str, today: date, heavy: bool = False) -> dict:
    """SM-2-lite. again: relearn (due today, interval reset, ease −0.2); hard: ×1.2 (ease −0.15);
    good: 1 → 3 days, then ×ease. Intervals in whole local days. `heavy` (false friend / opaque
    chunk): good grows 1 → 2 days, then ×ease×HEAVY_FACTOR."""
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
        growth = ease * (HEAVY_FACTOR if heavy else 1)
        interval = 1 if reps == 0 else (2 if heavy else 3) if reps == 1 else max(interval + 1, round(interval * growth))
        reps += 1
    return {**s, "ease": round(max(MIN_EASE, ease), 2), "interval": interval, "reps": reps,
            "due": (today + timedelta(days=interval)).isoformat(), "last": today.isoformat(),
            "last_grade": grade}


def queue(cards: Iterable[dict], states: Dict[str, dict], today: date) -> List[dict]:
    """Due cards: most overdue first; within a day, the learner's own slips before chunks;
    cards marked «again» today come last (relearn at the end of the session)."""
    due = [c for c in active(cards, states) if due_day(c, states.get(c["id"])) <= today]

    def key(c):
        st = states.get(c["id"]) or {}
        again_today = st.get("last") == today.isoformat() and st.get("last_grade") == "again"
        return (again_today, due_day(c, st), c["kind"] == "chunk", c["id"])
    return sorted(due, key=key)


def public(card: dict) -> dict:
    """What the client shows before the attempt: the front only (the answer comes with the check)."""
    out = {k: card[k] for k in ("id", "kind", "unit", "level", "front_ru", "category_ru", "timeline_ru", "tag_ru",
                                "say", "options", "stage", "stage_ru", "hint", "phrase") if k in card}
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
    if card.get("stage") == "meaning":   # 3.11: a translation — exact match, else the LLM judges (main)
        ok = any(got == _core(a) for a in accept)
        return {**out, "result": "correct" if ok else "wrong", "grade": "good" if ok else "again",
                "phrase": card["phrase"], **({"explain_ru": card["explain_ru"]} if card.get("explain_ru") else {})}
    if card.get("kind") in ("judge", "listen") or card.get("stage") == "choose":
        # 3.7 да / нет, 6.1 which word, 3.11 first step of a chunk — a choice, no diff
        ok = any(got == _core(a) for a in accept)
        return {**out, "result": "correct" if ok else "wrong", "grade": "good" if ok else "again",
                **({"explain_ru": card["explain_ru"]} if card.get("explain_ru") else {})}
    if any(got == _core(a) for a in accept):
        # 3.6 / 3.10: frame and near-synonym cards always show their grid (semantic-analysis §1, §3, §17).
        # 3.11: a false friend's note too (semantic-analysis §23).
        extra = ({"explain_ru": card["explain_ru"]}
                 if card.get("kind") in ("frame", "synonym", "sense", "word") or (card.get("kind") == "chunk" and card.get("explain_ru"))
                 else {})
        return {**out, "result": "correct", "grade": "good", **extra}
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
    cards = active(cards, states)
    q = queue(cards, states, today)
    out = {"deck": len(cards), "due": len(q), "errors": sum(c["kind"] == "error" for c in cards), "warmup": min(WARMUP_SIZE, len(q)),
            "warmup_minutes": max(1, round(min(WARMUP_SIZE, len(q)) * SECONDS_PER_CARD / 60)) if q else 0,
            "reviewed_today": reviewed_today, "minutes_today": minutes_for_reviews(reviewed_today),
            "next_due": min((due_day(c, states.get(c["id"])) for c in cards), default=None)}
    if out["next_due"]:
        out["next_due"] = out["next_due"].isoformat()
    return out


def offline_pack(cards: List[dict], states: Dict[str, dict], today: date,
                 size: int = OFFLINE_PACK_SIZE, days_ahead: int = OFFLINE_DAYS_AHEAD) -> List[dict]:
    """Cards due today or in the next `days_ahead` days, in queue order, with the answer and the due
    day: the page shows the answer only after the learner's attempt (retrieval first) and grades nothing."""
    horizon = today + timedelta(days=days_ahead)
    out = []
    for c in queue(cards, states, horizon)[:size]:
        c = staged(c, states.get(c["id"]), meaning_ok=False)   # meaning recall needs the model (3.11)
        out.append({**public(c), "answer": c["answer"], "due": due_day(c, states.get(c["id"])).isoformat()})
    return out


def sync_day(value, today: date, max_age: int = OFFLINE_MAX_AGE_DAYS) -> Optional[date]:
    """The learner's local day of an offline answer; None when unreadable, in the future, or too old."""
    d = _parse_day(value)
    if d is None or d > today or d < today - timedelta(days=max_age):
        return None
    return d
