"""Information-gap scenarios (roadmap 4.4, slice 1). Pure functions, no I/O.

morphosyntax §3 (Long; Swain; García Mayo & Lázaro Ibarrola 2015): information-gap tasks create
clarification requests and confirmation checks naturally → the role holds facts the learner must
find out. Before the task the learner sees *what* to find out (never the values); the model gets the
values and reveals each only when asked; after the task the learner answers short questions about
them, checked without an LLM (a non-linguistic outcome: did the information get across?).
Each fact has several values; the run number picks one, so a repeat (3.4) has new facts.
Templates per scenario id, like core/task_cycle.TASKS.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Dict, List, Optional

GAPS: Dict[str, List[dict]] = {
    "coffee_shop_es": [
        {"id": "price", "find_ru": "сколько стоит твой заказ", "question_ru": "Сколько стоил заказ (в евро)?",
         "values": [["1,80", "1.80", "1,8"], ["2,20", "2.20", "2,2"], ["3,50", "3.50", "3,5"]],
         "fact": "The order costs {v} euros."},
        {"id": "milk", "find_ru": "какое растительное молоко у них есть", "question_ru": "Какое растительное молоко у них есть?",
         "values": [["soja", "de soja"], ["almendra", "de almendra", "almendras"], ["avena", "de avena"]],
         "fact": "The only plant milk they have today is leche de {v}."},
    ],
    "hotel_checkin_es": [
        {"id": "room", "find_ru": "номер комнаты", "question_ru": "Какой у тебя номер комнаты?",
         "values": [["214"], ["305"], ["118"]], "fact": "The guest's room is number {v}."},
        {"id": "breakfast", "find_ru": "до скольких завтрак", "question_ru": "До скольких завтрак?",
         "values": [["10", "10:00", "las diez", "diez"], ["10:30", "10.30", "diez y media"], ["11", "11:00", "las once", "once"]],
         "fact": "Breakfast is served until {v}."},
    ],
    "airport_checkin_es": [
        {"id": "gate", "find_ru": "номер выхода на посадку", "question_ru": "Какой выход на посадку?",
         "values": [["B12"], ["A7"], ["C3"]], "fact": "The boarding gate is {v}."},
        {"id": "boarding", "find_ru": "во сколько посадка", "question_ru": "Во сколько посадка?",
         "values": [["13:40", "13.40", "1:40"], ["9:15", "9.15", "09:15"], ["18:05", "18.05"]],
         "fact": "Boarding starts at {v}."},
    ],
    "small_talk_es": [
        {"id": "from", "find_ru": "откуда собеседник", "question_ru": "Откуда собеседник?",
         "values": [["Valencia"], ["Sevilla"], ["Bilbao"]], "fact": "You are from {v}."},
        {"id": "studies", "find_ru": "что он(а) изучает", "question_ru": "Что изучает собеседник?",
         "values": [["Medicina", "medicina"], ["Historia", "historia"], ["Derecho", "derecho"]],
         "fact": "You study {v}."},
    ],
}


def _fold(text: str) -> str:
    text = unicodedata.normalize("NFD", (text or "").lower())
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return " ".join(re.sub(r"[^\w\s:.,]", " ", text).split()).strip(" .")


def prepare(lesson: dict, scenario_id: str, run: int = 0) -> Optional[List[dict]]:
    """Pick the facts for this run, tell the model (in place) and return the learner's «find out» list."""
    gaps = GAPS.get(scenario_id)
    if not gaps:
        return None
    chosen = []
    for g in gaps:
        accept = g["values"][run % len(g["values"])]
        chosen.append({"id": g["id"], "find_ru": g["find_ru"], "question_ru": g["question_ru"],
                       "answer": accept[0], "accept": accept})
    facts = " ".join(g["fact"].format(v=c["answer"]) for g, c in zip(gaps, chosen))
    lesson["gap"] = chosen
    lesson["teacher_notes"] = (lesson.get("teacher_notes", "")
                               + f" INFORMATION GAP — facts only you know: {facts} Reveal each one only when the"
                               " learner asks for it (in any words); never volunteer them. If the learner's question"
                               " is unclear, ask them to rephrase.")
    return [{"id": c["id"], "find_ru": c["find_ru"]} for c in chosen]


def questions(lesson: dict) -> List[dict]:
    return [{"id": g["id"], "question_ru": g["question_ru"]} for g in lesson.get("gap") or []]


def check(lesson: dict, answers: Dict[str, str]) -> dict:
    """Did the information get across? Lenient on case, accents and «a las»; strict on the value."""
    items = []
    for g in lesson.get("gap") or []:
        got = _fold(str(answers.get(g["id"]) or ""))
        got = re.sub(r"^(a las|las|a la|la|el|de)\s+", "", got)
        ok = bool(got) and any(got == _fold(a) or (len(_fold(a)) >= 3 and _fold(a) in got.split())
                               for a in g["accept"])
        items.append({"id": g["id"], "question_ru": g["question_ru"], "answer": g["answer"], "correct": ok})
    found = sum(i["correct"] for i in items)
    return {"items": items, "found": found, "total": len(items)}
