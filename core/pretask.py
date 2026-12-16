"""Pre-task focus-on-form tip from the learner's own errors (roadmap 3.3). Pure, no I/O, no LLM.

Before a task (a unit role-play or a free scenario) the learner gets one 30-second tip about the
error category that matters most for *them* right now, with one of their own sentences as the
example (morphosyntax §5: brief pre-task focus on form improves use of target forms, tied to the
learner's recurrent errors; syllabus-design §3: every scenario's pre-task has one form tip).

Which category: the error log (1.6) weighted by
- free production over drill slips (sla §6: progress and problems show in free production; a slip
  in a gap-fill is a weaker signal), recent over old (an error not seen for two months may be gone);
- persistent categories first (sla §5, Han 2004: escalate errors that persist over weeks);
- spelling / accents count half: the tip is read before a speaking task, where morphosyntax and
  word choice matter more than written accents (Roman still sees every accent slip in feedback).
Only categories relevant to the task are considered (a unit: its grammar points' categories).
Entries of other target languages are ignored.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Dict, Iterable, List, Optional

from core.error_log import _parse_ts, summarize
from core.mastery import CATEGORY_RU

RECENT_DAYS = 14          # "recent" window (same as error_log.PERSISTENT_RECENT_DAYS)
OLD_DAYS = 60             # free-production errors older than this no longer pick the tip
PERSISTENT_BONUS = 5.0
MIN_SCORE = 2.0           # one recent free-production error, or several drill slips
LOW_PRIORITY = {"spelling_accent": 0.5}
EXAMPLE_MAX = 120

# One short tip per category for Spanish (shown when the task has no grammar point of its own,
# e.g. free scenarios). Contrasts from morphosyntax §7 (RU→ES difficulty map).
CATEGORY_TIP_RU: Dict[str, Dict[str, str]] = {
    "es": {
        "article": "Перед существительным почти всегда нужен артикль: el / la — «тот самый», un / una — «какой-то». "
                   "В русском артиклей нет, поэтому их легко пропустить.",
        "gender": "Род испанского слова часто не совпадает с русским (la leche, el problema). "
                  "Учи слово сразу с артиклем.",
        "agreement": "Артикль, прилагательное и глагол согласуются с существительным в роде и числе: "
                     "las casas bonitas, la gente es…",
        "ser_estar": "ser — что это / какое по сути (soy estudiante); estar — где и в каком состоянии сейчас "
                     "(estoy cansado, está en el centro).",
        "tense_aspect": "Закончилось — indefinido / perfecto (fui, he ido); фон и привычка — imperfecto (iba, estaba). "
                        "Русский вид глагола тут не подсказка.",
        "mood": "После желания, просьбы и «чтобы» (quiero que, para que, espero que) — subjuntivo: "
                "quiero que vengas.",
        "preposition": "Предлоги не переводятся один к одному: pensar en, depender de, ir a, en casa. "
                       "Запоминай глагол вместе с предлогом.",
        "clitic": "Местоимение-дополнение стоит перед спрягаемым глаголом (lo tengo, me lo das) "
                  "и пишется слитно с инфинитивом и повелительным (dámelo).",
        "word_order": "Вопрос часто начинается с глагола: ¿Dónde está la parada?; "
                      "прилагательное обычно после существительного.",
        "lexical": "Если не знаешь слово, лучше опиши его простыми словами, чем калькировать с русского или английского.",
        "spelling_accent": "Ударение на письме меняет смысл: está ≠ esta, qué в вопросе.",
        "register": "С незнакомыми и в учреждениях — usted (¿Me deja pasar?), с ровесниками и в баре — tú.",
    },
}


def _lang(code: Optional[str]) -> str:
    return (code or "").split("-")[0].lower()


def _times_ru(n: int) -> str:
    if n % 10 == 1 and n % 100 != 11:
        return f"{n} раз"
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return f"{n} раза"
    return f"{n} раз"


def _clip(text: str) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= EXAMPLE_MAX else text[:EXAMPLE_MAX - 1].rstrip() + "…"


def relevant_entries(entries: Iterable[dict], target_language: Optional[str]) -> List[dict]:
    """Entries of this target language (legacy entries without a language are kept)."""
    lang = _lang(target_language)
    return [e for e in entries
            if not lang or not e.get("target_language") or _lang(e.get("target_language")) == lang]


def score_categories(entries: Iterable[dict], *, now: Optional[datetime] = None,
                     categories: Optional[Iterable[str]] = None) -> Dict[str, Dict[str, Any]]:
    """Per category: weighted score, recent free-production count, persistence, the learner's example."""
    now = now or datetime.now()
    allowed = set(categories) if categories is not None else None
    entries = [e for e in entries if e.get("error_category") and (allowed is None or e["error_category"] in allowed)]
    summary = summarize(entries, now=now)
    persistent = {p["category"]: p for p in summary["persistent"]}
    recent_start, old_start = now - timedelta(days=RECENT_DAYS), now - timedelta(days=OLD_DAYS)

    out: Dict[str, Dict[str, Any]] = {}
    for e in entries:
        ts = _parse_ts(e.get("created_at"))
        if ts is None or ts < old_start:
            continue
        cat = e["error_category"]
        c = out.setdefault(cat, {"category": cat, "score": 0.0, "recent": 0, "free_example": None,
                                 "practice_example": None})
        free = e.get("mode") != "practice"
        weight = (2.0 if ts >= recent_start else 1.0) if free else (0.5 if ts >= recent_start else 0.0)
        c["score"] += weight * LOW_PRIORITY.get(cat, 1.0)
        if ts >= recent_start:
            c["recent"] += 1
        if e.get("original") and e.get("corrected"):
            key = "free_example" if free else "practice_example"
            c[key] = {"original": _clip(e["original"]), "corrected": _clip(e["corrected"]),
                      "source": "chat" if free else "practice"}  # latest wins
    for cat, p in persistent.items():
        c = out.setdefault(cat, {"category": cat, "score": 0.0, "recent": 0, "free_example": None,
                                 "practice_example": None})
        c["score"] += PERSISTENT_BONUS * LOW_PRIORITY.get(cat, 1.0)
        c["persistent"] = True
        c["days_seen"] = p["days_seen"]
        if p["recurrent_forms"]:
            f = max(p["recurrent_forms"], key=lambda x: x["days"])
            c["free_example"] = {"original": _clip(f["original"]), "corrected": _clip(f["corrected"]),
                                 "source": "chat"}
    for c in out.values():
        c.setdefault("persistent", False)
        c["example"] = c.pop("free_example") or c.pop("practice_example", None)
        c.pop("practice_example", None)
    return out


def reason_ru(c: Dict[str, Any]) -> str:
    if c.get("persistent"):
        return f"Эта ошибка встречалась уже в {c.get('days_seen', 3)} разных днях — сегодня поймаем её вместе."
    if c.get("recent"):
        return f"Выбрано по твоим ошибкам: {_times_ru(c['recent'])} за последние две недели."
    return "Выбрано по твоим ошибкам."


def pick(entries: Iterable[dict], *, target_language: Optional[str] = None,
         categories: Optional[Iterable[str]] = None, now: Optional[datetime] = None) -> Optional[Dict[str, Any]]:
    """The category to remind about before the task, or None when nothing clears the bar."""
    scored = score_categories(relevant_entries(entries, target_language), now=now, categories=categories)
    best = sorted(scored.values(), key=lambda c: (-c["score"], c["category"]))
    if not best or best[0]["score"] < MIN_SCORE:
        return None
    c = best[0]
    return {"category": c["category"], "category_ru": CATEGORY_RU.get(c["category"], c["category"]),
            "persistent": c["persistent"], "recent": c["recent"], "score": round(c["score"], 2),
            "example": c["example"], "reason_ru": reason_ru(c)}


def scenario_tip(entries: Iterable[dict], target_language: Optional[str], *,
                 now: Optional[datetime] = None) -> Optional[Dict[str, Any]]:
    """Tip for a free scenario (no grammar points): the learner's top category, if any."""
    chosen = pick(entries, target_language=target_language, now=now)
    if not chosen:
        return None
    tip = CATEGORY_TIP_RU.get(_lang(target_language), {}).get(chosen["category"], "")
    return {**chosen, "label_ru": chosen["category_ru"].capitalize(), "tip_ru": tip, "from_errors": True}


def focus_note(tip: Optional[Dict[str, Any]]) -> str:
    """One sentence for the model's teacher notes: prompt self-repair on the reminded category
    (morphosyntax §2: prompts for forms the learner was just reminded of; sla §5)."""
    if not tip or not tip.get("from_errors"):
        return ""
    note = (f" Before the task the learner was reminded about this error type: {tip['category']}"
            f" ({tip.get('label_ru', '')}).")
    ex = tip.get("example")
    if ex:
        note += f" They once wrote \"{ex['original']}\" instead of \"{ex['corrected']}\"."
    return note + (" If they make this error again, prompt them to fix it themselves (cf_type elicitation or "
                   "metalinguistic, one short hint) instead of a recast; do not lecture, stay in the role.")
