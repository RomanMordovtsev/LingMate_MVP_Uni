"""Mastery and progression (roadmap C.4, slice 1). Pure functions, no LLM, no I/O.

A unit counts as *mastered* only on evidence (sla §6: progress is measured on free production,
not on drills; Macaro & Masterman 2006):
- the can-do task was done: the unit's role-play reached its non-linguistic outcome (C.3 slice 3);
- every grammar point of the unit was used correctly in **free production** (unit role-play or free
  chat — Roman 2026-12-03: chat counts) on MASTERY_REPS spaced occasions, scheduled like SRS cards
  (Roman 2026-12-03: «как в Anki, много повторений с растущим интервалом»; multilingual-education
  §4 spacing; morphosyntax §10: per-form accuracy over time);
- no *persistent* error (1.6) in the unit's error categories (sla §5: fossilization risk).
Lesson steps done (dialogue → practice → role-play) ≠ mastered: drills never count here.

Evidence per message: the unit role-play targets (surface patterns per grammar point, matched
without an LLM) say a form was *used*; the turn's structured correction says whether it was
*correct* — a correction in one of the grammar point's error categories = used with an error.
With the offline fallback there is no checker, so a use is stored as `unchecked` and never counts
as correct. Limitation: the model returns one correction per turn, so a second error in the same
message can be missed (live check with a real LLM: Roman).

Spiral review follows the same SRS schedule: a mastered unit is shown as `review` when one of its
forms is due by its interval (use it again in a role-play / chat), or as `review` of kind `relearn`
when a structure was forgotten — the latest use had an error or the category became persistent —
and then the lesson is repeated (Roman 2026-12-03: «если структура не усвоена или забыта, повторный
урок по ней»). The same applies to a lesson done but not acquired (error in free production).
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Dict, Iterable, List, Optional

MASTERY_REPS = 3   # spaced correct uses per form: first use, ≥ 1 day later, ≥ 3 days after that

STATUS_RU = {"not_started": "не начат", "in_progress": "в процессе", "lesson_done": "урок пройден",
             "mastered": "освоен", "review": "повторить"}
CATEGORY_RU = {"article": "артикль", "gender": "род", "agreement": "согласование", "ser_estar": "ser / estar",
               "tense_aspect": "время / вид", "mood": "наклонение", "preposition": "предлог",
               "clitic": "местоимение", "word_order": "порядок слов", "lexical": "слово",
               "spelling_accent": "орфография / ударение", "register": "регистр"}


def _cats_ru(cats: Iterable[str]) -> str:
    return ", ".join(CATEGORY_RU.get(c, c) for c in cats)


def _day_ru(due: Optional[str], today: date) -> str:
    if not due:
        return "сегодня"
    d = date.fromisoformat(due)
    if d <= today:
        return "сегодня"
    return "завтра" if (d - today).days == 1 else d.strftime("%d.%m")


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
    """Add one free-production use per grammar point to `evidence[unit_id][grammar_id]` (in place).

    Each grammar point is scheduled like an SRS card (Roman 2026-12-03: «как в Anki»): a correct
    use on or after its due day = a successful review (interval 1 → 3 → ×ease days); a correct use
    before the due day is counted but does not advance (massed practice, multilingual-education §4);
    a use with an error = lapse (interval reset, due today)."""
    from core.srs import schedule  # same SM-2-lite as the warm-up cards
    cats = {g.id: set(g.error_categories) for g in unit.grammar}
    at, today = now.isoformat(timespec="seconds"), now.date()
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
        state = rec.get("srs")
        if outcome == "error":
            rec["srs"] = schedule(state, "again", today)
        else:
            rec["last_clean_at"] = at
            if not state or today >= date.fromisoformat(state["due"]):
                rec["srs"] = schedule(state, "good", today)
    return evidence


def grammar_status(rec: Optional[dict], today: Optional[date] = None) -> str:
    """not_yet | unchecked | error (lapse) | learning | due | strong — SRS state of one form."""
    if not rec:
        return "not_yet"
    if rec.get("last") == "error":
        return "error"
    state = rec.get("srs")
    if rec.get("last") != "clean" or not state:
        return "unchecked" if rec.get("unchecked") else "not_yet"
    if int(state.get("reps", 0)) < MASTERY_REPS:
        return "learning"
    if today and today >= date.fromisoformat(state["due"]):
        return "due"
    return "strong"


def unit_mastery(unit, steps: List[dict], roleplay_rec: Optional[dict], evidence_unit: Optional[dict],
                 persistent_categories: Iterable[str], mastered_at: Optional[str], now: datetime) -> dict:
    """Status of one unit with the evidence behind it and what is still missing (Russian lines)."""
    evidence_unit = evidence_unit or {}
    today = now.date()
    persistent = [c for c in unit.error_categories if c in set(persistent_categories)]
    grammar = []
    for g in unit.grammar:
        rec = evidence_unit.get(g.id) or {}
        st = rec.get("srs") or {}
        grammar.append({"id": g.id, "label_ru": g.label_ru, "status": grammar_status(rec or None, today),
                        "reps": int(st.get("reps", 0)), "due": st.get("due")})
    can_do = bool(roleplay_rec and roleplay_rec.get("outcome_reached"))
    by = lambda *sts: [g for g in grammar if g["status"] in sts]  # noqa: E731
    missing: List[str] = []
    if not can_do:
        missing.append("выполнить задачу ролевой игры")
    if by("not_yet"):
        missing.append("сказать самому в разговоре: " + "; ".join(g["label_ru"] for g in by("not_yet")))
    if by("unchecked"):
        missing.append("сказал, но без ИИ-собеседника правильность не проверить (офлайн): "
                       + "; ".join(g["label_ru"] for g in by("unchecked")))
    if by("learning"):
        missing.append("закрепить с интервалами (как карточки): " + "; ".join(
            f"{g['label_ru']} — {g['reps']} из {MASTERY_REPS}, следующий раз с {_day_ru(g['due'], today)}"
            for g in by("learning")))
    if by("error"):
        missing.append("в последний раз с ошибкой — нужен повторный урок: " + "; ".join(g["label_ru"] for g in by("error")))
    if persistent:
        missing.append("ошибка возвращается: " + _cats_ru(persistent))

    reasons: List[str] = []
    kind = None
    newly = False
    if mastered_at:
        if by("error") or persistent:
            kind = "relearn"
            if by("error"):
                reasons.append("структура забылась (ошибка): " + "; ".join(g["label_ru"] for g in by("error")))
            if persistent:
                reasons.append("ошибка возвращается: " + _cats_ru(persistent))
        elif by("due", "learning"):
            kind = "review"
            reasons.append("пора повторить по интервалу: " + "; ".join(g["label_ru"] for g in by("due", "learning")))
        status = "review" if kind else "mastered"
    elif can_do and grammar and all(g["status"] in ("strong", "due") for g in grammar) and not persistent:
        status, newly = "mastered", True
    elif steps and all(s.get("status") == "done" for s in steps):
        status = "lesson_done"
        if by("error"):
            kind = "relearn"
            reasons.append("структура не усвоена (ошибка): " + "; ".join(g["label_ru"] for g in by("error")))
    elif any(s.get("status") in ("done", "tried") for s in steps or []):
        status = "in_progress"
    else:
        status = "not_started"
    return {"unit": unit.id, "status": status, "status_ru": STATUS_RU[status], "can_do": can_do,
            "grammar": grammar, "persistent": persistent, "missing_ru": [] if status == "mastered" else missing,
            "review_ru": reasons, "review_kind": kind, "mastered_at": mastered_at, "new": newly}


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
    """One earlier unit to revisit, in course order: a forgotten / not acquired structure first
    (kind `relearn` → repeat the lesson), else a form due by its interval (kind `review` → use it
    again in a role-play or chat). None if nothing is due."""
    for kind in ("relearn", "review"):
        for u in units:
            m = result.get(u.id)
            if m and m.get("review_kind") == kind:
                return {"unit": u.id, "title_ru": u.title_ru, "kind": kind, "reasons_ru": m["review_ru"]}
    return None
