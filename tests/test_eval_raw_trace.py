"""Eval raw-answer trace (scouting 2026-12-12): why a model left a turn without a correction."""
import json

from core.llm.base import LLMProvider
from eval import run as runner

ERR = {"id": "e", "original": "No estoy en la línea.", "acceptable": ["No estoy en la cola."],
       "error_categories": ["lexical"], "is_transfer": True, "transfer_source": "en"}
CLEAN = {"id": "c", "original": "¿Me pones una caña?", "acceptable": ["¿Me pones una caña?"],
         "error_categories": [], "is_transfer": False, "expect_correction": False}


class FixedProvider(LLMProvider):
    name = "ollama"
    model_name = "mock:3b"

    def __init__(self, answers):
        self.answers = answers

    def is_configured(self):
        return True

    def generate_json(self, system_prompt, user_prompt):
        return self.answers[json.loads(user_prompt)["message"]]


def test_diagnosis_kinds():
    assert runner.raw_diagnosis({"reply": "Hola"}, None) == "no_correction_key"
    assert runner.raw_diagnosis("plain text", None) == "no_correction_key"
    assert runner.raw_diagnosis({"reply": "x", "correction": None}, None) == "null"
    assert runner.raw_diagnosis({"reply": "x", "correction": "null"}, None) == "null"
    assert runner.raw_diagnosis({"correction": {"foo": 1}}, None) == "dropped"
    assert runner.raw_diagnosis({"correction": {"corrected": "a"}}, {"corrected": "a"}) is None
    assert runner.raw_diagnosis(None, None) is None


def test_run_keeps_raw_answer_only_for_turns_without_correction():
    answers = {
        ERR["original"]: {"reply": "¡Claro! Estás en la cola.", "feedback": "línea → cola"},
        CLEAN["original"]: {"reply": "¡Marchando!", "correction": None, "vocab": []},
    }
    report = runner.run([ERR, CLEAN], FixedProvider(answers), retry_delay=0)
    err, clean = report["cases"]
    assert err["no_correction_reason"] == "no_correction_key"
    assert "Estás en la cola" in err["raw_answer"] and "feedback" in err["raw_answer"]
    assert clean["no_correction_reason"] == "null"
    assert report["summary"]["no_correction_reasons"] == {"no_correction_key": 1, "null": 1, "dropped": 0}

    md = runner.to_markdown({**report, "meta": {"date": "2026-12-12", "provider": "ollama", "model": "mock:3b"}})
    assert "1 answers had no `correction` key" in md
    assert "no_correction_key; raw:" in md and "feedback" in md


def test_dropped_correction_is_reported():
    # The learner already wrote the "corrected" form: the phantom guard drops it.
    answers = {ERR["original"]: {"reply": "Vale.", "correction": {
        "original": "la línea", "corrected": "la línea", "error_category": "lexical"}}}
    report = runner.run([ERR], FixedProvider(answers), retry_delay=0)
    assert report["cases"][0]["no_correction_reason"] == "dropped"
    assert report["summary"]["no_correction_reasons"]["dropped"] == 1


def test_raw_answer_is_truncated_and_correct_turns_stay_small():
    long = {"reply": "x" * 1000}
    report = runner.run([ERR], FixedProvider({ERR["original"]: long}), retry_delay=0)
    assert len(report["cases"][0]["raw_answer"]) <= runner.RAW_EXCERPT_CHARS + 1

    good = {ERR["original"]: {"reply": "Vale.", "correction": {
        "original": "la línea", "corrected": "la cola", "error_category": "lexical"}}}
    row = runner.run([ERR], FixedProvider(good), retry_delay=0)["cases"][0]
    assert "raw_answer" not in row and "no_correction_reason" not in row


def test_rule_baseline_has_no_trace():
    report = runner.run([ERR], runner.RuleProvider(), retry_delay=0)
    assert "no_correction_reasons" not in report["summary"]
    assert "raw_answer" not in report["cases"][0]
