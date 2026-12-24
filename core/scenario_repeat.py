"""Scenario repetition with varied details (roadmap 3.4, slice 1). Pure functions, no I/O.

morphosyntax §5 (Calzada & García Mayo 2023; Hidalgo & García Mayo 2021): repeating a task improves
accuracy, and procedural repetition with new content helps too → the same scenario comes back
*days later* with other details. Spacing grows like the SRS (multilingual-education §4):
3 → 7 → 14 → 30 days after each finished run. The state lives in
`settings["scenario_reps"][scenario_id] = {"count", "last", "due"}`.

Details are templates per scenario (`VARIANTS`, target-language text for the model, an RU line for
the learner), so other languages and places plug in the same way; a scenario without variants still
comes back on schedule, just as it was. Follow-up chunks come from Roman's own «couldn't say it»
notes (docs/learner/roman-spanish.md: milk types 07.11, Coca-Cola 31.10, servilletas 07.12).
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Dict, List, Optional

INTERVALS = (3, 7, 14, 30)

VARIANTS: Dict[str, List[dict]] = {
    "coffee_shop_es": [
        {"detail_ru": "ты хочешь кофе на овсяном молоке, а его может не быть",
         "situation": "Hoy quieres un café con leche de avena, pero quizá no les queda.",
         "note": "The barista says they have no oat milk left and offers soy or semidesnatada; the learner must choose."},
        {"detail_ru": "ты заказываешь на двоих: себе кофе, другу Coca-Cola со льдом",
         "situation": "Pides para dos: un café para ti y una Coca-Cola con hielo y limón para un amigo.",
         "note": "Two items; ask about hielo / limón / Zero; expect ¿Me pones...? and para mí / para él."},
        {"detail_ru": "ты берёшь кофе с собой и просишь салфетки",
         "situation": "Tienes prisa: quieres el café para llevar y necesitas servilletas.",
         "note": "Ask ¿Para tomar aquí o para llevar?; the learner should ask for servilletas."},
    ],
    "small_talk_es": [
        {"detail_ru": "новый знакомый — сосед по дому, разговор у лифта",
         "situation": "Esta vez es un vecino nuevo de tu edificio y os encontráis en el ascensor.",
         "note": "Neighbour in the lift: ¿A qué piso vas?, planta baja; tú is fine between young neighbours."},
        {"detail_ru": "одногруппник спрашивает, как у тебя прошли выходные",
         "situation": "Un compañero de clase te pregunta qué tal el fin de semana.",
         "note": "Elicit past narration (pretérito perfecto / indefinido) with a follow-up question."},
        {"detail_ru": "собеседник старше тебя — преподаватель на мероприятии университета",
         "situation": "Hablas con una profesora mayor en un evento de la universidad.",
         "note": "Older stranger in a formal setting: usted is expected; react to tú only if it is clearly off."},
    ],
    "hotel_checkin_es": [
        {"detail_ru": "твоей брони не находят — нужно объяснить, на чьё имя она",
         "situation": "En recepción no encuentran tu reserva a la primera.",
         "note": "The receptionist cannot find the booking; the learner spells the name and gives the dates."},
        {"detail_ru": "в номере не работает отопление",
         "situation": "Ya tienes la habitación, pero la calefacción no funciona y hace frío.",
         "note": "Complaint: La calefacción no funciona / el radiador está frío; ask for another room or a fix."},
        {"detail_ru": "ты приехал(а) раньше времени заселения",
         "situation": "Llegas a las diez de la mañana y la entrada es a las dos.",
         "note": "Early arrival: ask to leave the luggage (¿Puedo dejar la maleta?) and when the room is ready."},
    ],
    "airport_checkin_es": [
        {"detail_ru": "чемодан весит больше нормы",
         "situation": "Tu maleta pesa dos kilos más de lo permitido.",
         "note": "Overweight bag: offer to pay or move things to the hand luggage; numbers and prices."},
        {"detail_ru": "ты хочешь место у окна",
         "situation": "Quieres un asiento de ventanilla, no de pasillo.",
         "note": "Seat request: ventanilla / pasillo (Roman's bus situation 31.10); the agent says only pasillo is left."},
        {"detail_ru": "рейс задерживается — узнай, на сколько и где ждать",
         "situation": "Tu vuelo sale con retraso.",
         "note": "Delay: ask how long, which gate (puerta de embarque) and whether there is a voucher."},
    ],
}


def _date(value: Optional[str]) -> Optional[date]:
    try:
        return date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return None


def record(state: dict, scenario_id: str, today: date) -> dict:
    """One finished run of a scenario (in place). Several runs on one day count once."""
    rec = state.setdefault(scenario_id, {"count": 0})
    if rec.get("last") == today.isoformat():
        return rec
    rec["count"] = rec.get("count", 0) + 1
    step = INTERVALS[min(rec["count"], len(INTERVALS)) - 1]
    rec["last"], rec["due"] = today.isoformat(), (today + timedelta(days=step)).isoformat()
    return rec


def variant_for(scenario_id: str, count: int) -> Optional[dict]:
    """The details for the run after `count` finished ones (none for the first run)."""
    variants = VARIANTS.get(scenario_id) or []
    if count < 1 or not variants:
        return None
    return variants[(count - 1) % len(variants)]


def apply(lesson: dict, scenario_id: str, state: dict) -> Optional[dict]:
    """Add the repeat's details to a rendered lesson (in place); returns the info for the UI or None."""
    count = (state.get(scenario_id) or {}).get("count", 0)
    if count < 1:
        return None
    v = variant_for(scenario_id, count)
    info = {"count": count, "detail_ru": v["detail_ru"] if v else ""}
    note = (f" The learner has done this scenario {count} time(s) before: keep the same goal, expect more"
            " fluency and accuracy, and do not repeat the earlier conversation word for word.")
    if v:
        lesson["situation"] = f"{lesson.get('situation', '')} {v['situation']}".strip()
        note += " New details this time: " + v["note"]
    lesson["teacher_notes"] = lesson.get("teacher_notes", "") + note
    return info


def due(state: dict, scenarios: Dict[str, dict], language: str, today: date) -> List[dict]:
    """Scenarios of this language due for a repeat, the most overdue first."""
    out = []
    for sid, rec in (state or {}).items():
        sc = scenarios.get(sid)
        d = _date(rec.get("due"))
        if not sc or sc.get("target_language") != language or d is None or d > today:
            continue
        v = variant_for(sid, rec.get("count", 0))
        out.append({"scenario_id": sid, "count": rec.get("count", 0), "due": rec["due"],
                    "last": rec.get("last"), "detail_ru": v["detail_ru"] if v else ""})
    return sorted(out, key=lambda x: (x["due"], x["scenario_id"]))
