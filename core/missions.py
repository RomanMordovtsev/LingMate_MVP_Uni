"""«Do it in real life» missions (roadmap 4.8, slice 1). Pure functions, no I/O.

multilingual-education §3 (Isabelli-García et al. 2018; Housen 2012): being abroad is not enough —
gains depend on real contact → prepare in the app, do the real task, debrief afterwards.
engagement.md rule 5: celebrate real-life wins, not points. After a scenario or a unit role-play is
finished, one mission is offered; «Сегодня» shows the open one with «Сделал(а)» / «Пока не вышло»;
«Сделал(а)» opens a short debrief (two questions + a Spanish starter for the chat with Yuji).
State: settings["missions"][key] = {"status": open | done | not_yet, "offered_at", "done_at"?}.
Templates per scenario / unit id, so other places plug in the same way.
"""
from __future__ import annotations

from datetime import datetime
from typing import Dict, Optional

MISSIONS: Dict[str, dict] = {
    "coffee_shop_es": {"task_ru": "Закажи в настоящем баре кофе через «¿Me pones…?» и уточни молоко.",
                       "phrase": "¿Me pones un café con leche de avena?",
                       "starter": "Hoy en el bar he pedido "},
    "small_talk_es": {"task_ru": "Заговори с одногруппником или соседом и спроси, давно ли он здесь.",
                      "phrase": "¿Cuánto tiempo llevas aquí?",
                      "starter": "Hoy he hablado con "},
    "hotel_checkin_es": {"task_ru": "Спроси на ресепшене или в любом офисе, до скольких они работают.",
                         "phrase": "Perdone, ¿hasta qué hora está abierto?",
                         "starter": "Hoy he preguntado "},
    "airport_checkin_es": {"task_ru": "На вокзале или в аэропорту спроси, с какого пути / выхода отправление.",
                           "phrase": "Perdone, ¿de qué vía sale el tren a Bilbao?",
                           "starter": "Hoy en la estación he preguntado "},
    "unit:es-a2-en-el-bar": {"task_ru": "В баре закажи напиток и попроси счёт: «¿Me cobras?»",
                             "phrase": "¿Me cobras, por favor?",
                             "starter": "Hoy en el bar he pedido "},
    "unit:es-a2-centro-de-salud": {"task_ru": "В аптеке спроси что-нибудь от головной боли или от горла.",
                                   "phrase": "¿Tiene algo para el dolor de garganta?",
                                   "starter": "Hoy en la farmacia he preguntado "},
    "unit:es-a2-como-llego": {"task_ru": "Спроси у прохожего дорогу к месту, которое ты и так знаешь, — и сверь ответ.",
                              "phrase": "Perdone, ¿cómo llego a la estación?",
                              "starter": "Hoy le he preguntado a una persona "},
    "unit:es-a2-tienda-movil": {"task_ru": "Зайди в салон связи и спроси, сколько стоит тариф в месяц.",
                                "phrase": "¿Cuánto cuesta la tarifa al mes?",
                                "starter": "Hoy en la tienda de móviles he preguntado "},
    "unit:es-a2-tramites": {"task_ru": "Продиктуй где-нибудь свой адрес или почту по-испански (банк, магазин, доставка).",
                            "phrase": "Mi correo es ana punto garcía arroba gmail punto com.",
                            "starter": "Hoy he dado mis datos en "},
}

DEBRIEF_RU = ["Что тебе ответили?", "Какое слово или фразу не хватило?"]


def offer(state: dict, key: str, now: datetime) -> Optional[dict]:
    """Offer the mission for a finished task (in place). An open or done one is not offered again."""
    if key not in MISSIONS:
        return None
    rec = state.get(key)
    if rec and rec.get("status") in ("open", "done"):
        return None
    state[key] = {"status": "open", "offered_at": now.isoformat(timespec="seconds")}
    return public(key, state[key])


def mark(state: dict, key: str, outcome: str, now: datetime) -> dict:
    if key not in MISSIONS or outcome not in ("done", "not_yet"):
        raise ValueError("unknown mission or outcome")
    rec = state.setdefault(key, {"offered_at": now.isoformat(timespec="seconds")})
    rec["status"] = outcome
    if outcome == "done":
        rec["done_at"] = now.isoformat(timespec="seconds")
    out = public(key, rec)
    if outcome == "done":
        out["debrief_ru"] = DEBRIEF_RU
        out["starter"] = MISSIONS[key]["starter"]
    return out


def public(key: str, rec: dict) -> dict:
    m = MISSIONS[key]
    return {"key": key, "task_ru": m["task_ru"], "phrase": m["phrase"], "status": rec.get("status")}


def today_view(state: dict) -> dict:
    """The latest open mission (if any) and the count of real-life wins."""
    open_ = [(r.get("offered_at", ""), k) for k, r in (state or {}).items()
             if r.get("status") == "open" and k in MISSIONS]
    wins = sum(1 for r in (state or {}).values() if r.get("status") == "done")
    latest = max(open_)[1] if open_ else None
    return {"open": public(latest, state[latest]) if latest else None, "wins": wins}
