"""Feedback policy engine (roadmap 3.2, slice 1). Pure functions, no LLM, no I/O.

The model finds the error; this module decides *how* LingMate shows it. One decision per
structured correction, from the learner's own data:

1. **Beyond the stage** — the error is in a structure above the learner's next level
   (morphosyntax §10: don't demand structures beyond the current stage). Roman 2026-12-02: check
   strictly, so the error is still shown — the right form only (recast with the diff) and the note
   «разберём это плотно позже в курсе»; no rule explanation now.
1a. **Known calque** (3.7, curriculum/<lang>/drills/calques-ru.yaml) → always explicit
   (semantic-analysis §9: calques survive immersion, give negative evidence).
2. **Persistent** — the error log (1.6) marks the category persistent → metalinguistic: the rule and
   why it matters, said plainly (sla §5, Han 2004: escalate fossilizing errors).
3. **Known form** — the learner already used a form of this category correctly in free production
   (C.4 evidence) → a prompt: the learner fixes it themselves with graded hints — nudge, then
   the rule, then the answer (syllabus-design §5 Lyster: prompts beat recasts for known forms;
   §6 graded hints; morphosyntax §10: performance slip → practice, not re-explanation).
4. **Transfer** (verified by the transfer check, 1.5) → metalinguistic: the L1/L2 contrast
   (sla §4, §6: some contrasts need negative evidence).
5. **New** — first time in this category → explicit correction with the explanation.
6. Otherwise (seen before, not persistent, not known) → a marked recast; the explanation stays one
   tap away (morphosyntax §2: morphosyntactic recasts must be visibly marked — the diff does that).

Spelling / accents never become a prompt (low cost, the diff is enough) unless persistent.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Dict, Iterable, List, Optional

LEVELS = ("A1", "A2", "B1", "B2", "C1", "C2")

# Lowest CEFR level at which a category is taught in the curriculum (curriculum/es, PCIC order):
# subjunctive B1; past aspect and clitic pronouns A2; the rest from A1.
CATEGORY_LEVEL = {"es": {"mood": "B1", "tense_aspect": "A2", "clitic": "A2"}}

# Surface markers of structures with a higher level than their category (same idea as the avoidance
# targets in core.error_log): a marker in the corrected text but not in the learner's raises the level.
_MARKERS = {"es": [
    ("B1", r"\b(ojala|para que|antes de que|espero que|quiero que|es importante que|no creo que)\b"),
    ("B1", r"\b(hubiera|hubiese|habria)\w*\b"),
    ("B2", r"\bsi (tuviera|fuera|pudiera|supiera|hubiera)\w*\b"),
]}

_CATEGORY_RU = {"article": "артикль", "gender": "род", "agreement": "согласование", "ser_estar": "ser / estar",
                "tense_aspect": "время / вид", "mood": "наклонение", "preposition": "предлог",
                "clitic": "местоимение", "word_order": "порядок слов", "lexical": "слово",
                "spelling_accent": "орфография / ударение", "register": "регистр"}

REASON_RU = {
    "later": "Тема следующих уровней: пока только правильный вариант.",
    "persistent": "Эта ошибка повторяется уже несколько недель — разберём правило.",
    "known": "Раньше ты уже говорил(а) это правильно.",
    "transfer": "Здесь языки устроены по-разному — вот в чём разница.",
    "new": "Новая для тебя ошибка — короткое объяснение.",
    "calque": "Это калька — так по-испански не говорят.",
    "repeat": "",
}


def _fold(text: str) -> str:
    text = unicodedata.normalize("NFD", (text or "").lower())
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn")


def _rank(level: Optional[str]) -> int:
    return LEVELS.index(level) if level in LEVELS else -1


def _lang(code: Optional[str]) -> str:
    return (code or "").split("-")[0].lower()


def error_level(correction: Dict[str, Any], language: Optional[str]) -> str:
    """CEFR level of the structure the correction is about (A1 when nothing says higher)."""
    lang = _lang(language)
    level = CATEGORY_LEVEL.get(lang, {}).get(correction.get("error_category"), "A1")
    fixed, wrote = _fold(correction.get("corrected", "")), _fold(correction.get("original", ""))
    for lvl, pattern in _MARKERS.get(lang, []):
        if _rank(lvl) > _rank(level) and re.search(pattern, fixed) and not re.search(pattern, wrote):
            level = lvl
    return level


def known_categories(free_use: Dict[str, Dict[str, dict]], units: Iterable[Any]) -> set:
    """Error categories of grammar points the learner used correctly at least once in free
    production (C.4 evidence `settings.free_use[lang]`)."""
    cats: set = set()
    by_unit = {u.id: u for u in units}
    for unit_id, recs in (free_use or {}).items():
        unit = by_unit.get(unit_id)
        if unit is None:
            continue
        for g in unit.grammar:
            if (recs.get(g.id) or {}).get("clean", 0) > 0:
                cats.update(g.error_categories)
    return cats


def seen_categories(entries: Iterable[dict], language: Optional[str]) -> set:
    """Categories already in the learner's free-production error log for this language."""
    lang = _lang(language)
    return {e.get("error_category") for e in entries
            if e.get("mode") != "practice" and (not lang or _lang(e.get("target_language")) in ("", lang))}


def _hints(correction: Dict[str, Any]) -> List[str]:
    """Graded hints for a prompt (syllabus-design §6): nudge → rule → answer."""
    cat = _CATEGORY_RU.get(correction.get("error_category"), "")
    wrong = " … ".join(seg["text"].strip() for seg in correction.get("diff") or []
                       if seg.get("op") == "del" and seg.get("text", "").strip())
    original = wrong or correction.get("original") or ""
    first = f"Посмотри ещё раз на «{original}»" if original else "Посмотри ещё раз на свою фразу"
    hints = [first + (f": что-то не так с категорией «{cat}»." if cat else ".")]
    if correction.get("explanation"):
        hints.append(correction["explanation"])
    return hints


def decide(correction: Optional[Dict[str, Any]], *, learner_level: Optional[str],
           language: Optional[str], persistent: Iterable[str] = (), known: Iterable[str] = (),
           seen: Iterable[str] = (), calque: bool = False) -> Optional[Dict[str, Any]]:
    """How to show one correction. `seen` = categories in the error log *before* this turn.

    Returns {"mode": later|metalinguistic|prompt|explicit|recast, "reason", "reason_ru",
    "error_level", "stage_note_ru"?, "hints"?} or None when there is nothing to decide on
    (no correction, legacy string, unknown category)."""
    if not isinstance(correction, dict) or not correction.get("error_category"):
        return None
    cat = correction["error_category"]
    level = error_level(correction, language)
    learner = _rank(learner_level)

    def out(mode: str, reason: str, **extra: Any) -> Dict[str, Any]:
        return {"mode": mode, "reason": reason, "reason_ru": REASON_RU[reason], "error_level": level, **extra}

    if learner >= 0 and _rank(level) > learner + 1:
        return out("later", "later", stage_note_ru=f"Это тема уровня {level} — разберём её плотно позже в курсе. "
                                                   "Пока запомни, как правильно.")
    if calque:   # a known calque is always corrected explicitly (semantic-analysis §9, roadmap 3.7)
        return out("explicit", "calque")
    if cat in set(persistent):
        return out("metalinguistic", "persistent")
    has_answer = bool(correction.get("original") and correction.get("corrected"))
    if cat in set(known) and cat != "spelling_accent" and has_answer:
        return out("prompt", "known", hints=_hints(correction))
    if (correction.get("transfer_check") or {}).get("status") == "confirmed" and correction.get("transfer_note"):
        return out("metalinguistic", "transfer")
    if cat not in set(seen):
        return out("explicit", "new")
    return out("recast", "repeat")


CAT_EN = {"article": "articles", "gender": "noun gender", "agreement": "agreement", "ser_estar": "ser / estar",
          "tense_aspect": "past tenses / aspect", "mood": "subjunctive / mood", "preposition": "prepositions",
          "clitic": "object pronouns", "word_order": "word order", "lexical": "word choice",
          "spelling_accent": "spelling / accents", "register": "tú / usted register"}


def prompt_note(*, known: Iterable[str] = (), persistent: Iterable[str] = ()) -> str:
    """Slice 2: tell the model the policy *before* it answers, so its reply does not recast a form the
    UI will ask the learner to fix themselves (morphosyntax §2: prompts for known forms)."""
    known = [c for c in CAT_EN if c in set(known) and c != "spelling_accent"]
    persistent = [c for c in CAT_EN if c in set(persistent)]
    if not known and not persistent:
        return ""
    lines = ["", "FEEDBACK POLICY (roadmap 3.2):"]
    if known:
        lines.append("- The learner has already used these correctly in free speech: "
                     + ", ".join(CAT_EN[c] for c in known) + ". If the error is in one of them, set cf_type"
                     " \"elicitation\" and do NOT say the corrected form in the reply text (the app asks the"
                     " learner to fix it themselves); the correction object still has the corrected form.")
    if persistent:
        lines.append("- Persistent errors (several weeks): " + ", ".join(CAT_EN[c] for c in persistent)
                     + ". For these, set cf_type \"metalinguistic\" and give the rule in one short sentence"
                     " in explanation.")
    return "\n".join(lines) + "\n"
