"""Roadmap 3.5 slice 1: «¿Cómo se dice…?» and L1 drop-ins answered inline."""
import json

import pytest

from core.llm.base import LLMProvider
from core.llm_service import LLMService
from core.repertoire import detect, normalize_say, prompt_note


@pytest.mark.parametrize("msg,kind,term", [
    ("¿Cómo se dice «пододеяльник»?", "how_to_say", "пододеяльник"),
    ("como se dice overhaul en español?", "how_to_say", "overhaul"),
    ("Как сказать «салфетки»?", "how_to_say", "салфетки"),
    ("как будет по-испански отопление", "how_to_say", "отопление"),
    ("How do you say allegedly?", "how_to_say", "allegedly"),
    ("¿Qué significa chaval?", "meaning", "chaval"),
    ("Что значит «fíjate»?", "meaning", "fíjate"),
    ("Quiero un пододеяльник para la cama.", "dropin", "пододеяльник"),
    ("Ayer fui al банк y estaba cerrado.", "dropin", "банк"),
])
def test_detect(msg, kind, term):
    ask = detect(msg, "es-ES")
    assert ask["kind"] == kind and ask["term"] == term
    assert ask["source"] == ("ru" if any("а" <= c.lower() <= "я" for c in term) else None)


@pytest.mark.parametrize("msg", [
    "No estoy en la cola.", "¿Cómo se llama tu hermano?", "Привет, как дела?", "Me llamo Roman.", "", "Да",
    "¿Cómo se dice " + "x" * 80 + "?",
])
def test_no_question(msg):
    assert detect(msg, "es") is None


def test_russian_target_has_no_dropin_and_note_mentions_term():
    assert detect("Я хочу кофе", "ru") is None
    note = prompt_note(detect("¿Cómo se dice «справка»?", "es"), {"target_language": "es", "native_language": "ru"})
    assert '"справка"' in note and '"say"' in note and "correction stays null" in note
    assert prompt_note(None, {}) == ""


def test_normalize_say():
    ask = {"kind": "how_to_say", "term": "салфетки"}
    out = normalize_say({"answer": "las servilletas", "example": "¿Me pasas una servilleta?", "note": None}, ask)
    assert out == {"term": "салфетки", "answer": "las servilletas", "example": "¿Me pasas una servilleta?",
                   "note": "", "kind": "how_to_say"}
    assert normalize_say({"answer": ""}, ask) is None and normalize_say("las servilletas", ask) is None
    assert normalize_say([{"answer": "x" * 500}], ask)["answer"] == "x" * 120


class FakeProvider(LLMProvider):
    name = "fake"

    def __init__(self, payload):
        self.payload, self.system = payload, None

    def is_configured(self):
        return True

    def generate_json(self, system_prompt, user_prompt):
        self.system = system_prompt
        return dict(self.payload)


def test_free_talk_asks_model_and_keeps_answer_in_vocab():
    prov = FakeProvider({"reply": "¡Claro! ¿Para la cama nueva?", "correction": None, "vocab": ["cama"],
                         "encouragement": "",
                         "say": {"term": "пододеяльник", "answer": "la funda nórdica",
                                 "example": "Necesito una funda nórdica.", "note": "В Испании одеяло — el nórdico."}})
    svc = LLMService(provider=prov)
    settings = {"target_language": "es", "native_language": "ru", "level": "A2"}
    out = svc.free_talk(settings=settings, progress={}, history=[], message="Quiero un пододеяльник.")
    assert "WORD QUESTION" in prov.system
    assert out["say"]["answer"] == "la funda nórdica" and out["say"]["kind"] == "dropin"
    assert out["vocab"][0] == "la funda nórdica — пододеяльник" and "cama" in out["vocab"]
    # no question → no note in the prompt, no say even if the model sends one
    out2 = svc.free_talk(settings=settings, progress={}, history=[], message="Hoy hace frío.")
    assert "WORD QUESTION" not in prov.system and out2["say"] is None
    assert json.dumps(out2)
