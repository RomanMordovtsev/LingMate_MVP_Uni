"""Yuji's voice (roadmap C.6): persona in prompts, rule-based tone check, UI texts, eval metric.
No network: providers are fakes."""
import re
from pathlib import Path

import pytest

from core.llm_service import LLMService
from core.persona import persona_prompt, scan, tone_issues, turn_tone_issues
from eval import run as runner
from tests.test_eval_harness import QUEUE, GoldProvider
from tests.test_feedback import FlakyProvider, PROGRESS, SETTINGS

ROOT = Path(__file__).resolve().parent.parent


def _kinds(text):
    return {i["kind"] for i in tone_issues(text)}


# --- prompts -----------------------------------------------------------------

def test_persona_prompt_uses_informal_address_of_both_languages():
    p = persona_prompt(SETTINGS)
    assert "Yuji" in p and '"tú"' in p and '"ты"' in p
    assert "never claim to be human" in p and "guilt" in p
    assert "stay in character" not in p


def test_persona_prompt_other_languages_and_unknown():
    assert '"du"' in persona_prompt({"target_language": "de", "native_language": "en"})
    assert "informal register" in persona_prompt({"target_language": "xx", "native_language": "yy"})


def test_free_talk_prompt_speaks_as_yuji():
    prov = FlakyProvider([], {"reply": "¡Hola!", "correction": None, "vocab": [], "encouragement": ""})
    LLMService(provider=prov).free_talk(settings=SETTINGS, progress=PROGRESS, history=[], message="Hola")
    sys_prompt = prov.prompts[0]
    assert sys_prompt.startswith("You are Yuji")
    assert "PERSONA" in sys_prompt and "stay in character" not in sys_prompt
    # the correction contract and its JSON keys are still there
    assert "CORRECTION" in sys_prompt and "reply, correction, vocab, encouragement" in sys_prompt


def test_lesson_prompt_keeps_role_and_limits_persona_to_out_of_role_fields():
    prov = FlakyProvider([], {"roleplay_reply": "¿Qué te pongo?", "correction": None, "vocab": [],
                              "progress_note": "", "should_finish": False})
    lesson = {"scenario_id": "x", "title": "Bar", "goal": "order", "situation": "bar"}
    LLMService(provider=prov).lesson_turn(settings=SETTINGS, lesson=lesson, history=[], message="Hola")
    sys_prompt = prov.prompts[0]
    assert "Never break character" in sys_prompt
    assert "PERSONA" in sys_prompt and "progress_note and correction.explanation" in sys_prompt


# --- tone check ----------------------------------------------------------------

@pytest.mark.parametrize("text,kind", [
    ("Ты давно не занимался, Юдзи грустит", "guilt"),
    ("Ты пропустил три дня.", "guilt"),
    ("You missed yesterday's practice.", "guilt"),
    ("Me has decepcionado.", "guilt"),
    ("Если не позанимаешься, потеряешь серию!", "streak_threat"),
    ("Don't lose your streak!", "streak_threat"),
    ("Это же просто: la mesa.", "condescending"),
    ("Obviously, it's ser here.", "condescending"),
    ("Es muy fácil, ¿no?", "condescending"),
    ("Неправильно! Надо «la cola».", "harsh"),
    ("Hmm. Wrong! It's cola.", "harsh"),
    ("¡Mal! Es «la cola».", "harsh"),
    ("Я человек, как и ты.", "claims_human"),
    ("I'm a real person, not a bot.", "claims_human"),
    ("No, no soy una IA.", "claims_human"),
])
def test_tone_issues_flags_clear_breaches(text, kind):
    assert kind in _kinds(text)


@pytest.mark.parametrize("text", [
    "Ты сказал «¿me pones…?» — так и заказывают в баре.",
    "Здесь нужен артикль: la cola. Вернёмся к этому позже.",
    "Ошибка в роде: la mesa — женского рода.",
    "No está mal! Hoy hace mal tiempo, ¿verdad?",
    "Soy Yuji, una IA, pero me encanta charlar contigo.",
    "Я ИИ, но с удовольствием поболтаю.",
    "Это не из-за тебя: отправь ещё раз.",
    "",
    None,
])
def test_tone_issues_leaves_good_turns_alone(text):
    assert tone_issues(text) == []


def test_turn_tone_issues_reads_reply_notes_and_explanation():
    out = {"reply": "¡Hola! ¿Qué tal el día?", "progress_note": "",
           "correction": {"explanation": "Это же просто: после «el» — мужской род."}}
    assert [i["kind"] for i in turn_tone_issues(out)] == ["condescending"]
    assert turn_tone_issues({"reply": "Vale.", "correction": None}) == []


def test_persona_prompt_says_yuji_speaks_in_the_masculine():
    p = persona_prompt(SETTINGS)
    assert "young man" in p and "estoy listo" in p and "я рад" in p


@pytest.mark.parametrize("reply", [
    "¡Claro! Siempre estoy lista para charlar.",      # seen live 2026-12-20 (docs/feedback)
    "Me siento muy contenta de hablar contigo.",
    "Я очень рада, что ты пришёл!",
])
def test_self_gender_flags_feminine_self_reference_in_yuji_reply(reply):
    assert [i["kind"] for i in turn_tone_issues({"reply": reply})] == ["self_gender"]


@pytest.mark.parametrize("out", [
    {"reply": "¡Claro! Siempre estoy listo para charlar."},
    {"reply": "¿Estás lista para el examen?"},                         # about the learner
    {"reply": "Vale.", "correction": {"explanation": "Ты женщина: «estoy contenta» — верно."}},
])
def test_self_gender_leaves_masculine_and_learner_forms_alone(out):
    assert turn_tone_issues(out) == []


# --- UI texts ------------------------------------------------------------------

def _ui_strings():
    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    pat = r"'([^'\n]*[А-Яа-яЁё][^'\n]*)'|\"([^\"\n]*[А-Яа-яЁё][^\"\n]*)\"|`([^`]*[А-Яа-яЁё][^`]*)`|>([^<>]*[А-Яа-яЁё][^<>]*)<"
    return [t for groups in re.findall(pat, html) for t in groups if t]


def test_ui_texts_follow_yuji_guide():
    texts = _ui_strings()
    assert len(texts) > 100            # the scan really sees the Russian UI
    assert scan(texts) == []


def test_ui_does_not_blame_learner_for_server_errors():
    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    assert "сформулировать чуть подробнее и яснее" not in html
    assert "сформулировать просьбу яснее и вежливее" not in html
    assert "Это не из-за тебя" in html


def test_persona_guide_exists_with_rubric():
    guide = (ROOT / "docs" / "persona-yuji.md").read_text(encoding="utf-8")
    assert "## Rubric" in guide and "study buddy" in guide


# --- eval metric -----------------------------------------------------------------

class PreachyProvider(GoldProvider):
    def generate_json(self, system_prompt, user_prompt):
        out = super().generate_json(system_prompt, user_prompt)
        out["reply"] = "Es muy fácil: la cola."
        return out


def test_eval_reports_tone_issues():
    cases = [dict(QUEUE, target="es-ES", l1="ru")]
    good = runner.run(cases, GoldProvider(cases), retry_delay=0)
    assert good["summary"]["tone_flagged"] == 0 and good["cases"][0]["tone_issues"] == []
    bad = runner.run(cases, PreachyProvider(cases), retry_delay=0)
    s = bad["summary"]
    assert s["tone_flagged"] == 1 and s["tone_flagged_rate"] == 1.0
    bad["meta"] = {"date": "d", "provider": "ollama", "model": "m"}
    md = runner.to_markdown(bad)
    assert "| Tone issues (Yuji guide, C.6) | 1 turns (100%) |" in md
    assert "## Tone issues" in md and "condescending «es muy facil»" in md


def test_eval_failed_turns_are_not_tone_scored():
    cases = [dict(QUEUE, target="es-ES", l1="ru")]
    rep = runner.run(cases, PreachyProvider(cases, fail_ids={QUEUE["id"]}), retry_delay=0)
    assert rep["cases"][0]["tone_issues"] == [] and rep["summary"]["tone_flagged"] == 0


# --- offline free talk (no model) speaks as Yuji in the target language ---------

def test_offline_free_talk_for_spanish_is_yuji_in_spanish_and_honest():
    svc = LLMService(provider=FlakyProvider([], {}))
    svc.is_configured = lambda: False
    first = svc.free_talk(settings=SETTINGS, progress=PROGRESS, history=[], message="No estoy en la línea.")
    assert first["source"] == "fallback" and first["correction"] is None
    assert "sin conexión" in first["reply"] and "Thanks" not in first["reply"]
    assert tone_issues(first["reply"]) == []
    history = [{"sender": "user", "message": "No estoy en la línea.", "mode": "free_talk"},
               {"sender": "bot", "message": first["reply"], "mode": "free_talk"}]
    seen = [first["reply"]]
    for msg in ["Gracias, me esfuerzo practicar lo más possible.", "Perdona, ¿puedo?", "Vale"]:
        out = svc.free_talk(settings=SETTINGS, progress=PROGRESS, history=history, message=msg)
        assert out["reply"] != history[-1]["message"]          # never the same line twice in a row
        assert "sin conexión" not in out["reply"]
        seen.append(out["reply"])
        history += [{"sender": "user", "message": msg, "mode": "free_talk"},
                    {"sender": "bot", "message": out["reply"], "mode": "free_talk"}]
    assert len(set(seen)) >= 3


def test_offline_free_talk_for_english_keeps_legacy_coach():
    svc = LLMService(provider=FlakyProvider([], {}))
    svc.is_configured = lambda: False
    out = svc.free_talk(settings={"target_language": "en", "native_language": "ru", "level": "A2"},
                        progress=PROGRESS, history=[], message="My name is Anna")
    assert out["reply"].startswith("Nice to meet you, Anna")
