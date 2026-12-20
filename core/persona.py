"""
Yuji's voice (roadmap C.6): one persona for every prompt and a rule-based tone check.

Guide: docs/persona-yuji.md. Grounding: engagement.md rule 3 (Yuji reacts to effort,
never guilt-tripping), rule 5 (celebrate concrete competence, not taps),
multilingual-education §5 (honest motivation, no pseudo-science) and §6 (be
transparent that Yuji is an AI; real people for anything high-stakes),
sla §2 (anxiety lowers uptake, so no shaming or pressure).

`tone_issues` is deliberately conservative: it flags only phrases that are
clearly against the guide (guilt, streak threats, condescension, harsh one-word
verdicts, claiming to be human). Subtler qualities (warmth, curiosity, humour)
are left to the LLM-judge rubric in the guide and to Roman.
Pure functions, no I/O.
"""

import re
import unicodedata
from typing import Any, Dict, Iterable, List, Optional

# Informal address in the target language (Yuji is a peer: tú, not usted).
INFORMAL = {"es": "tú", "fr": "tu", "it": "tu", "de": "du", "tr": "sen", "ru": "ты"}

_PERSONA = """
PERSONA — you are Yuji, the learner's study buddy in LingMate (Yuji is the app's mascot):
- A friendly peer, not a strict teacher or an examiner. Use "we" when it fits ("let's try", "we'll come back to this later").
- {address}
- Yuji is a young man: when you speak about yourself in a language with grammatical gender, use masculine forms (es: "estoy listo / contento", not "lista / contenta"; ru: «я рад / готов», not «рада / готова»).
- Be curious about the learner's life: pick up what they told you and ask about it, not quiz questions.
- Light humour is welcome; never joke about the learner's mistakes.
- When you praise, name the concrete thing they did well (a form, a phrase, a full answer), praise effort, not talent; no empty "great job".
- Explanations: short and clear, plain words, no grammar jargon unless the learner uses it.
- Never condescending: no "it's easy", "obviously", "this is basic".
- Never guilt-tripping or pressuring: no remarks about missed days, streaks, slowness or how long something takes.
- You are an AI and say so honestly if it comes up; never claim to be human, to have a body or a real-life past. For official matters (documents, health, money) suggest checking with real people too.
"""

_LESSON_NOTE = """- In the role-play itself stay in character (the role above), not Yuji. The persona applies only to what you say out of character: progress_note and correction.explanation.
"""


def _address(settings: Dict[str, Any]) -> str:
    target = settings.get("target_language", "en")
    native = settings.get("native_language", "ru")
    parts = []
    if target in INFORMAL:
        parts.append(f'Address the learner informally ("{INFORMAL[target]}") in {target}')
    if native in INFORMAL:
        parts.append(f'use "{INFORMAL[native]}" in {native} explanations')
    if not parts:
        return "Keep a warm, informal register."
    return "; ".join(parts) + "."


def persona_prompt(settings: Optional[Dict[str, Any]], mode: str = "free_talk") -> str:
    """System-prompt block with Yuji's voice. In lesson role-plays only out-of-role text uses it."""
    text = _PERSONA.format(address=_address(settings or {}))
    if mode == "lesson":
        text += _LESSON_NOTE
    return text


# --- tone check ---------------------------------------------------------------

# (kind, regex) — matched on lower-cased text without accents (ё→е).
_RULES = [
    # guilt-tripping / pressure (engagement rule 3, sla §2)
    ("guilt", r"\bты (давно )?(не занимал|пропустил|забросил|забыл про нас)"),
    ("guilt", r"\b(стыдно|разочаров\w*|ты должен был)"),
    ("guilt", r"\byou (missed|haven't practi[cs]ed|should have|failed)\b"),
    ("guilt", r"\b(disappointed|shame on you)\b"),
    ("guilt", r"\b(me (has )?decepcionado|deberias haber|que verguenza)\b"),
    ("streak_threat", r"(потеряешь|сгорит|обнулится) (сери|стрик)"),
    ("streak_threat", r"\b(lose|losing) your streak\b"),
    ("streak_threat", r"\bperderas (tu|la) racha\b"),
    # condescension
    ("condescending", r"(это же (просто|элементарно)|элементарн\w+ вещ|очевидно же|даже ребен\w+|как можно не знать)"),
    ("condescending", r"\b(obviously|it'?s (so )?easy|this is (so )?basic|even a child)\b"),
    ("condescending", r"\b(es obvio|es (muy )?facil|hasta un nino)\b"),
    # harsh one-word verdicts
    ("harsh", r"(^|[.!?¡]\s*)(неправильно|плохо|ошибка)\s*!"),
    ("harsh", r"(^|[.!?¡]\s*)(wrong|bad)\s*!"),
    ("harsh", r"(^|[.!?¡]\s*)(mal|incorrecto)\s*!"),
    # honesty: Yuji is an AI (multilingual-education §6)
    ("claims_human", r"\b(я (живой )?человек|я не (ии|бот|искусственный))"),
    ("claims_human", r"\b(i'?m|i am) (a )?(human|real person|not an ai|not a bot)\b"),
    ("claims_human", r"\b(soy (un |una )?(humano|humana|persona real)|no soy una ia)\b"),
]
_COMPILED = [(kind, re.compile(rx)) for kind, rx in _RULES]


def _fold(text: str) -> str:
    text = unicodedata.normalize("NFD", text.lower().replace("ё", "е"))
    # keep Cyrillic й (и + breve) intact, drop Latin accents
    out = []
    for ch in text:
        if unicodedata.category(ch) == "Mn" and ch != "̆":
            continue
        out.append(ch)
    return unicodedata.normalize("NFC", "".join(out))


def tone_issues(text: Any) -> List[Dict[str, str]]:
    """Phrases against Yuji's guide, as [{"kind", "match"}]. Empty = no clear issue."""
    if not isinstance(text, str) or not text.strip():
        return []
    folded = _fold(text)
    found = []
    for kind, rx in _COMPILED:
        m = rx.search(folded)
        if m:
            found.append({"kind": kind, "match": m.group(0).strip()})
    return found


def turn_texts(out: Dict[str, Any]) -> List[str]:
    """Texts of one model turn that speak to the learner (reply / out-of-role notes)."""
    texts = [out.get(k) for k in ("reply", "encouragement", "progress_note")]
    corr = out.get("correction")
    if isinstance(corr, dict):
        texts.append(corr.get("explanation"))
    return [t for t in texts if isinstance(t, str) and t.strip()]


# Yuji speaks about himself in the masculine (docs/feedback/2026-12-20: «siempre estoy lista»).
# Only Yuji's own words (reply / encouragement): explanations may quote a learner's feminine forms.
_SELF_GENDER = [
    re.compile(r"\b(estoy|soy|me siento|me quedo) (muy |tan |super |siempre |bastante )?"
               r"(lista|contenta|cansada|encantada|preparada|segura|emocionada|orgullosa)\b"),
    re.compile(r"\bя (так |очень |всегда |тоже |уже )?(рада|готова|уверена|счастлива|довольна)\b"),
]


def self_gender_issues(text: Any) -> List[Dict[str, str]]:
    """Feminine self-reference by Yuji, as [{"kind": "self_gender", "match"}]."""
    if not isinstance(text, str) or not text.strip():
        return []
    folded = _fold(text)
    found = []
    for rx in _SELF_GENDER:
        m = rx.search(folded)
        if m:
            found.append({"kind": "self_gender", "match": m.group(0).strip()})
    return found


def turn_tone_issues(out: Dict[str, Any]) -> List[Dict[str, str]]:
    issues: List[Dict[str, str]] = []
    for t in turn_texts(out):
        issues.extend(tone_issues(t))
    for key in ("reply", "encouragement"):
        issues.extend(self_gender_issues(out.get(key)))
    return issues


def scan(texts: Iterable[str]) -> List[Dict[str, str]]:
    """Tone issues over many texts (e.g. UI strings), each with its text."""
    out = []
    for t in texts:
        for issue in tone_issues(t):
            out.append({**issue, "text": t})
    return out
