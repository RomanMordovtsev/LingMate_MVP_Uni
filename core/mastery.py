"""Mastery and progression (roadmap C.4, slice 1). Pure functions, no LLM, no I/O.

A unit counts as *mastered* only on evidence (sla §6: progress is measured on free production,
not on drills; Macaro & Masterman 2006):
- the can-do task was done: the unit's role-play reached its non-linguistic outcome (C.3 slice 3);
- every grammar point of the unit was used in **free production** (unit role-play or free chat)
  and the latest checked use was correct — "sometimes correct" means the form is there and needs
  automatisation, not re-explanation (morphosyntax §10, Missing Surface Inflection);
- no *persistent* error (1.6) in the unit's error categories (sla §5: fossilization risk).
Lesson steps done (dialogue → practice → role-play) ≠ mastered: drills never count here.

Evidence per message: the unit role-play targets (surface patterns per grammar point, matched
without an LLM) say a form was *used*; the turn's structured correction says whether it was
*correct* — a correction in one of the grammar point's error categories = used with an error.
With the offline fallback there is no checker, so a use is stored as `unchecked` and never counts
as correct. Limitation: the model returns one correction per turn, so a second error in the same
message can be missed (live check with a real LLM: Roman).

Spiral review: a unit mastered earlier is shown as `review` when the error comes back (persistent
category or the latest use was wrong) or when no correct free use was seen for SPIRAL_DAYS
(multilingual-education §4: spacing). A correct use in a new role-play or chat clears it.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Dict, Iterable, List, Optional

SPIRAL_DAYS = 21

STATUS_RU = {"not_started": "не начат", "in_progress": "в процессе", "lesson_done": "урок пройден",
             "mastered": "освоен", "review": "повторить"}
CATEGORY_RU = {"article": "артикль", "gender": "род", "agreement": "согласование", "ser_estar": "ser / estar",
               "tense_aspect": "время / вид", "mood": "наклонение", "preposition": "предлог",
               "clitic": "местоимение", "word_order": "порядок слов", "lexical": "слово",
               "spelling_accent": "орфография / ударение", "register": "регистр"}


def _cats_ru(cats: Iterable[str]) -> str:
    return ", ".join(CATEGORY_RU.get(c, c) for c in cats)


def _ts(value) -> Optional[datetime]:
    try:
        ts = datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None
    return ts.replace(tzinfo=None)


def hits_by_unit(message: str, roleplays: Dict[str, object]) -> Dict[str, List[str]]:
    """Grammar point ids of each unit whose role-play targets occur in the message."""
    from core.roleplay import targets_in  # local import: keeps this module free of YAML loading
    out: Dict[str, List[str]] = {}
    for unit_id, rp in roleplays.items():
        if rp is None:
            continue
        hit = set(targets_in(message, rp.targets))
        grammar = [t.grammar for t in rp.targets if t.id in hit]
        if grammar:
            out[unit_id] = list(dict.fromkeys(grammar))
    return out


def record_use(evidence: dict, unit, grammar_ids: Iterable[str], correction_category: Optional[str],
               *, checked: bool, now: datetime, mode: str) -> dict:
    """Add one free-production use per grammar point to `evidence[unit_id][grammar_id]` (in place)."""
    cats = {g.id: set(g.error_categories) for g in unit.grammar}
    at = now.isoformat(timespec="seconds")
    for gid in grammar_ids:
        if gid not in cats:
            continue
        rec = evidence.setdefault(unit.id, {}).setdefault(gid, {"clean": 0, "error": 0, "unchecked": 0})
        if not checked:
            rec["unchecked"] += 1
            continue
        outcome = "error" if correction_category in cats[gid] else "clean"
        rec[outcome] += 1
        rec["last"], rec["last_at"], rec["last_mode"] = outcome, at, mode
        if outcome == "clean":
            rec["last_clean_at"] = at
    return evidence


def grammar_status(rec: Optional[dict]) -> str:
    """correct | error | unchecked | not_yet — by the latest *checked* use."""
    if not rec:
        return "not_yet"
    if rec.get("last") in ("clean", "error"):
        return "correct" if rec["last"] == "clean" else "error"
    return "unchecked" if rec.get("unchecked") else "not_yet"


def unit_mastery(unit, steps: List[dict], roleplay_rec: Optional[dict], evidence_unit: Optional[dict],
                 persistent_categories: Iterable[str], mastered_at: Optional[str], now: datetime) -> dict:
    """Status of one unit with the evidence behind it and what is still missing (Russian lines)."""
    evidence_unit = evidence_unit or {}
    persistent = [c for c in unit.error_categories if c in set(persistent_categories)]
    grammar = [{"id": g.id, "label_ru": g.label_ru, "status": grammar_status(evidence_unit.get(g.id))}
               for g in unit.grammar]
    can_do = bool(roleplay_rec and roleplay_rec.get("outcome_reached"))
    all_correct = all(g["status"] == "correct" for g in grammar)
    missing: List[str] = []
    if not can_do:
        missing.append("выполнить задачу ролевой игры")
    not_used = [g["label_ru"] for g in grammar if g["status"] == "not_yet"]
    unchecked = [g["label_ru"] for g in grammar if g["status"] == "unchecked"]
    wrong = [g["label_ru"] for g in grammar if g["status"] == "error"]
    if not_used:
        missing.append("сказать самому в разговоре: " + "; ".join(not_used))
    if unchecked:
        missing.append("сказал, но без ИИ-собеседника правильность не проверить (офлайн): " + "; ".join(unchecked))
    if wrong:
        missing.append("в последний раз с ошибкой: " + "; ".join(wrong))
    if persistent:
        missing.append("ошибка возвращается: " + _cats_ru(persistent))

    reasons: List[str] = []
    newly = False
    if mastered_at:
        if wrong:
            reasons.append("в последний раз с ошибкой: " + "; ".join(wrong))
        if persistent:
            reasons.append("ошибка возвращается: " + _cats_ru(persistent))
        clean_times = [_ts(r.get("last_clean_at")) for r in evidence_unit.values()]
        clean_times = [t for t in clean_times if t]
        if not clean_times or now.replace(tzinfo=None) - max(clean_times) > timedelta(days=SPIRAL_DAYS):
            reasons.append(f"давно не использовал (больше {SPIRAL_DAYS} дн.)")
        status = "review" if reasons else "mastered"
    elif can_do and all_correct and not persistent:
        status, newly = "mastered", True
    elif steps and all(s.get("status") == "done" for s in steps):
        status = "lesson_done"
    elif any(s.get("status") in ("done", "tried") for s in steps or []):
        status = "in_progress"
    else:
        status = "not_started"
    return {"unit": unit.id, "status": status, "status_ru": STATUS_RU[status], "can_do": can_do,
            "grammar": grammar, "persistent": persistent, "missing_ru": [] if status == "mastered" else missing,
            "review_ru": reasons, "mastered_at": mastered_at, "new": newly}


def overview(units: List, steps_by_unit: Dict[str, List[dict]], settings: dict, language: str,
             persistent_categories: Iterable[str], now: datetime) -> Dict[str, dict]:
    """Mastery of every unit of a language from stored settings (read-only)."""
    settings = settings or {}
    evidence = ((settings.get("free_use") or {}).get(language) or {})
    stamps = ((settings.get("mastery") or {}).get(language) or {})
    roleplays = settings.get("roleplay") or {}
    persistent_categories = list(persistent_categories)
    return {u.id: unit_mastery(u, steps_by_unit.get(u.id, []), roleplays.get(u.id), evidence.get(u.id),
                               persistent_categories, (stamps.get(u.id) or {}).get("mastered_at"), now)
            for u in units}


def stamp_new(settings: dict, language: str, result: Dict[str, dict], now: datetime) -> List[str]:
    """Write `mastered_at` for units mastered for the first time (in place); returns their ids."""
    new = [u for u, m in result.items() if m["new"]]
    if new:
        stamps = settings.setdefault("mastery", {}).setdefault(language, {})
        for u in new:
            stamps[u] = {"mastered_at": now.isoformat(timespec="seconds")}
    return new


def review_suggestion(units: List, result: Dict[str, dict]) -> Optional[dict]:
    """One earlier unit to revisit (spiral review), in course order; None if nothing is due."""
    for u in units:
        m = result.get(u.id)
        if m and m["status"] == "review":
            return {"unit": u.id, "title_ru": u.title_ru, "reasons_ru": m["review_ru"]}
    return None
