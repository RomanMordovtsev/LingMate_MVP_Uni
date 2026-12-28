"""Roadmap L.8 (a) slice 3: teacher replies for Yuji (finetune/teacher.py). A fake teacher stands
in for the model, so the test needs no network and no key."""
import json

import pytest

from finetune import teacher

CORR = {"original": "una", "corrected": "un", "error_category": "gender", "cf_type": "recast",
        "is_transfer": False, "transfer_source": None, "transfer_evidence": None,
        "explanation": "Род: у этого существительного другой род."}


def _rows():
    return [
        {"id": "ft-00001", "split": "train", "original": "Tengo una hijo pequeño.", "situation": "Texto: descríbete",
         "native_language": "ru", "known": ["en", "it"], "correction": CORR, "error_categories": ["gender"]},
        {"id": "ft-00002", "split": "dev", "original": "Voy a la playa con mi familia.", "situation": "",
         "native_language": "en", "known": [], "correction": None, "error_categories": []},
        {"id": "ft-00003", "split": "train", "original": "Me gusta el café.", "situation": "",
         "native_language": "ru", "known": [], "correction": None, "error_categories": []},
    ]


GOOD = {"reply": "¡Qué bien! Tienes un hijo pequeño. ¿Cuántos años tiene?", "vocab": ["pequeño"],
        "encouragement": "Ты сам рассказал о семье — отличная тема."}


def test_teacher_prompt_gives_the_gold_correction_and_asks_only_for_the_reply():
    system, user = teacher.teacher_prompts(_rows()[0])
    assert "ALREADY decided" in system and "keys: reply, vocab, encouragement" in system
    assert "PERSONA" in system and "CORRECTION (" not in system     # no correction contract for the teacher
    data = json.loads(user)
    assert data["message"] == "Tengo una hijo pequeño." and data["correction"]["corrected"] == "un"


def test_app_prompt_is_the_free_talk_prompt_with_the_contract():
    prompt = teacher.app_system_prompt(_rows()[0])
    assert prompt.startswith("You are Yuji") and "The learner studies es and speaks ru." in prompt
    assert "CORRECTION" in prompt and "PERSONA" in prompt


@pytest.mark.parametrize("answer, reason", [
    ({"reply": ""}, "no reply"),
    ({"reply": "¿Y qué tal? " * 40, "vocab": []}, "reply too long"),
    ({"reply": "Хорошо, ¿y tu hijo?", "vocab": []}, "Cyrillic in the Spanish reply"),
    ({"reply": "Nice, how old is he?", "vocab": []}, "reply does not look Spanish"),
    ({"reply": "Tu error: es un hijo. ¿Qué edad tiene?", "vocab": []}, "reply talks about the error"),
    ({"reply": "¡Qué bien! ¿Cuántos años tiene?", "vocab": "pequeño"}, "vocab is not a list of strings"),
    ({"reply": "Estoy contenta de saberlo. ¿Cuántos años tiene?", "vocab": []}, "tone: self_gender"),
])
def test_check_rejects(answer, reason):
    assert reason in teacher.check(answer, _rows()[0])


def test_check_accepts_a_good_answer():
    assert teacher.check(GOOD, _rows()[0]) == []


def test_run_keeps_the_gold_correction_resumes_and_stops_on_quota(tmp_path):
    out = tmp_path / "replies.jsonl"
    calls = []

    def ask(system, user):
        calls.append(json.loads(user)["message"])
        if len(calls) == 2:
            return {"reply": "Wrong", "vocab": []}                         # rejected, asked again next run
        if len(calls) == 3:
            raise RuntimeError("compat:cf HTTP 429: daily free allocation of neurons used")
        return {**GOOD, "correction": {"original": "x", "corrected": "y"}}   # teacher's own correction ignored

    sleeps = []
    counts = teacher.run(_rows(), out, ask, pace=7, sleep=sleeps.append, model="m")
    assert counts["accepted"] == 1 and counts["rejected"] == 1 and counts["stopped: quota"] == 1
    assert sleeps == [7, 7]
    saved = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
    assert saved[0]["id"] == "ft-00001" and saved[0]["teacher"] == "m"
    assert saved[0]["answer"]["correction"] == CORR                            # gold, not the teacher's
    assert set(saved[0]["answer"]) == {"reply", "correction", "vocab", "encouragement"}

    calls.clear()
    counts = teacher.run(_rows(), out, lambda s, u: (calls.append(1), GOOD)[1], limit=1)
    assert counts["already done"] == 1 and counts["accepted"] == 1 and len(calls) == 1   # --limit


def test_export_chat_builds_app_shaped_examples(tmp_path):
    rows = _rows()
    replies = [{"id": "ft-00001", "teacher": "m", "answer": teacher.target(rows[0], GOOD)}]
    path = tmp_path / "chat.jsonl"
    assert teacher.export_chat(rows, replies, path) == 1
    ex = json.loads(path.read_text(encoding="utf-8"))
    roles = [m["role"] for m in ex["messages"]]
    assert roles == ["system", "user", "assistant"] and ex["split"] == "train"
    assistant = json.loads(ex["messages"][2]["content"])
    assert assistant["correction"]["error_category"] == "gender" and assistant["reply"].startswith("¡Qué bien!")
    assert json.loads(ex["messages"][1]["content"]) == {"history": [], "progress": {},
                                                         "message": "Tengo una hijo pequeño."}


def test_cli_explains_missing_setup(tmp_path, monkeypatch, capsys):
    rows = tmp_path / "rows.jsonl"
    rows.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in _rows()), encoding="utf-8")
    for key in ("OPENAI_COMPAT_CF_BASE_URL", "OPENAI_COMPAT_CF_API_KEY", "OPENAI_COMPAT_CF_MODEL"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.chdir(tmp_path)                                   # no .env here
    assert teacher.main([str(rows), "--out", str(tmp_path / "r.jsonl")]) == 2
    assert "OPENAI_COMPAT_<NAME>_BASE_URL" in capsys.readouterr().err
    chat = tmp_path / "chat.jsonl"
    chat.write_text(json.dumps({"id": "x", "messages": []}), encoding="utf-8")
    assert teacher.main([str(chat), "--out", str(tmp_path / "r.jsonl")]) == 2
