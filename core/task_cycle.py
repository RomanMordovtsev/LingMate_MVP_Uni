"""Task cycle for the free scenarios (roadmap 4.1, slice 1). Pure functions, no I/O.

Unit role-plays already run pre-task → task → post-task (C.3 slice 3). The scenarios in
core/scenarios.py had no outcome and ended with a bare «lesson complete». Now (syllabus-design §3,
morphosyntax §4: tasks with a non-linguistic outcome, not exercises):
- pre-task: goal + key chunks + the natural follow-up chunks the role will ask about
  (docs/feedback/2026-11-05 §6: café → entera / semidesnatada / desnatada / de avena) + form tip (3.3);
- task: the model gets an explicit non-linguistic `outcome` and finishes only when it is reached or
  the learner closes;
- post-task: what the learner said themselves of the key / follow-up chunks, what to try next time,
  and the corrections made during this task (they also feed the error log → SRS error cards, 3.1).
Templates per scenario id (`TASKS`), so other languages and places plug in the same way.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Dict, Iterable, List, Optional

TASKS: Dict[str, dict] = {
    "coffee_shop_es": {
        "outcome": "The order is complete: drink chosen with its milk type, here or to go settled, and paid.",
        "follow_up": [
            {"phrase": "leche entera / semidesnatada / desnatada", "meaning": "цельное / полуобезжиренное / обезжиренное молоко"},
            {"phrase": "¿Con leche fría o caliente?", "meaning": "с холодным или горячим молоком? (спросит бариста)"},
            {"phrase": "¿Me cobras?", "meaning": "можно рассчитаться?"},
        ]},
    "small_talk_es": {
        "outcome": "Both have said where they are from and what they study or do, and agreed on something (see each other again, a plan or contact).",
        "follow_up": [
            {"phrase": "¿Cuánto tiempo llevas aquí?", "meaning": "давно ты здесь?"},
            {"phrase": "¿Quedamos un día?", "meaning": "встретимся как-нибудь?"},
            {"phrase": "¿Me das tu número?", "meaning": "дашь свой номер?"},
        ]},
    "hotel_checkin_es": {
        "outcome": "The guest is checked in: booking confirmed, documents shown, and they know the room number and breakfast or check-out time.",
        "follow_up": [
            {"phrase": "¿A nombre de quién?", "meaning": "на чьё имя? (спросит администратор)"},
            {"phrase": "¿Me deja su DNI o pasaporte?", "meaning": "дайте ваш паспорт"},
            {"phrase": "¿Puedo dejar la maleta?", "meaning": "можно оставить чемодан?"},
        ]},
    "airport_checkin_es": {
        "outcome": "The bag is checked in and the learner has the boarding pass with the gate and boarding time.",
        "follow_up": [
            {"phrase": "¿Lleva líquidos en el equipaje de mano?", "meaning": "есть жидкости в ручной клади? (спросят)"},
            {"phrase": "¿Ventanilla o pasillo?", "meaning": "у окна или у прохода?"},
            {"phrase": "puerta de embarque", "meaning": "выход на посадку"},
        ]},
}


def _fold(text: str) -> str:
    text = unicodedata.normalize("NFD", (text or "").lower())
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return " ".join(re.sub(r"[^\w\s/]", " ", text).split())


def _variants(phrase: str) -> List[str]:
    """«leche entera / semidesnatada / desnatada» → each option; «...» and ellipses dropped."""
    p = _fold(phrase.replace("...", " ").replace("…", " "))
    if "/" not in p:
        return [p]
    parts = [x.strip() for x in p.split("/")]
    head = parts[0].rsplit(" ", 1)[0] if " " in parts[0] else ""
    return [parts[0]] + [(head + " " + x).strip() if head and " " not in x else x for x in parts[1:]]


def prepare(lesson: dict, scenario_id: str) -> dict:
    """Add the follow-up chunks and the outcome to a rendered scenario (in place)."""
    task = TASKS.get(scenario_id)
    lesson["said"] = []
    if not task:
        return lesson
    lesson["outcome"] = task["outcome"]
    lesson["follow_up"] = task["follow_up"]
    lesson["teacher_notes"] = (lesson.get("teacher_notes", "")
                               + f" Task outcome (set should_finish only when it is reached or the learner closes): {task['outcome']}"
                               + " Ask naturally about: " + "; ".join(f["phrase"] for f in task["follow_up"]) + ".")
    return lesson


def _used(phrases: Iterable[dict], said: List[str]) -> List[str]:
    text = " " + " ".join(_fold(s) for s in said) + " "
    out = []
    for p in phrases:
        if any(v and f" {v} " in text for v in _variants(p["phrase"])):
            out.append(p["phrase"])
    return out


def summary(lesson: dict, errors: Iterable[dict], *, finished: bool) -> dict:
    """Post-task card: outcome, own use of the key / follow-up chunks, corrections of this task."""
    said = lesson.get("said") or []
    key = lesson.get("key_phrases") or []
    follow = lesson.get("follow_up") or []
    sid, started = lesson.get("scenario_id"), lesson.get("started_at") or ""
    fixes = [{"original": e.get("original"), "corrected": e.get("corrected"), "category": e.get("error_category")}
             for e in errors
             if e.get("scenario_id") == sid and str(e.get("created_at", "")) >= started
             and e.get("original") and e.get("corrected")]
    used = _used(key + follow, said)
    return {"scenario_id": sid, "outcome_reached": bool(finished), "goal": lesson.get("goal", ""),
            "turns": len(said), "used": used,
            "not_yet": [p["phrase"] for p in key + follow if p["phrase"] not in used],
            "corrections": fixes[-5:]}
