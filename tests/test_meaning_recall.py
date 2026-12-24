"""Meaning recall step of the chunk ladder, judged by the LLM (roadmap 3.11 slice 3, Roman 2026-12-24)."""
import importlib
import os
import tempfile

import pytest
from fastapi.testclient import TestClient

from core import srs
from core.curriculum import get_unit

UNIT = get_unit("es", "es-a2-en-el-bar")
ES, RU = "¿Me cobras, por favor?", "Можно рассчитаться?"


def _card():
    return {"id": srs.chunk_card_id(UNIT.id, ES), "kind": "chunk", "unit": UNIT.id, "level": "A2",
            "front_ru": RU, "answer": ES, "siblings": ["x", "y"]}


def test_meaning_step_shows_spanish_and_hides_the_meaning():
    s = srs.staged(_card(), {"stage": "meaning", "reps": 1})
    pub = srs.public(s)
    assert pub["prompt"] == ES and pub["front_ru"] == srs.MEANING_FRONT_RU and RU not in str(pub)
    assert srs.check(s, "можно рассчитаться")["grade"] == "good"
    r = srs.check(s, "Посчитайте меня, пожалуйста")
    assert r["result"] == "wrong" and r["phrase"] == ES and "diff" not in r and srs.needs_judge(s, r)
    assert srs.check(s, "")["grade"] == "again"


def test_judged_meaning():
    res = {"result": "wrong", "grade": "again", "answer": RU}
    assert srs.judged(res, None, meaning=True)["grade"] is None
    ok = srs.judged(res, {"acceptable": True, "reason_ru": "Тот же смысл."}, meaning=True)
    assert (ok["result"], ok["grade"], ok["note_ru"]) == ("alternative", "good", "Смысл верный!")
    assert srs.judged(res, {"acceptable": False, "reason_ru": "Не то."}, meaning=True)["grade"] == "again"


class _Judge:
    def __init__(self, ok):
        self.ok, self.calls = ok, []

    def is_configured(self):
        return True

    def generate_json(self, system_prompt, user_prompt):
        self.calls.append(user_prompt)
        return {"acceptable": self.ok, "reason_ru": "Смысл тот же."}


@pytest.fixture
def client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    import main
    importlib.reload(main)
    return TestClient(main.app), main


def _seed(main, stage="meaning"):
    cid = srs.chunk_card_id(UNIT.id, ES)
    main.store.save_settings("u1", {"user_id": "u1", "target_language": "es",
                                    "input": {UNIT.id: {"at": "2026-11-01T10:00:00+00:00"}},
                                    "srs": {"es": {cid: {"stage": stage, "reps": 1, "interval": 1, "due": "2026-11-05"}}}})
    return cid


def test_api_meaning_judged_by_the_model(client, monkeypatch):
    c, main = client
    cid = _seed(main)
    judge = _Judge(True)
    monkeypatch.setattr(main.llm, "_try_chain", lambda s, u: (judge.generate_json(s, u), None))
    monkeypatch.setattr(main.llm, "is_configured", lambda: True)
    q = c.get("/api/srs/u1?language=es&limit=50").json()
    card = next(x for x in q["cards"] if x["id"] == cid)
    assert card["stage"] == "meaning" and card["prompt"] == ES
    r = c.post("/api/srs/u1/review", json={"card_id": cid, "response": "Посчитайте меня"}).json()
    assert (r["result"], r["grade"], r["state"]["stage"]) == ("alternative", "good", "hint")
    assert ES in judge.calls[0] and RU in judge.calls[0]


def test_api_without_model_the_meaning_step_becomes_the_hint(client, monkeypatch):
    c, main = client
    cid = _seed(main)
    monkeypatch.setattr(main.llm, "is_configured", lambda: False)
    card = next(x for x in c.get("/api/srs/u1?language=es&limit=50").json()["cards"] if x["id"] == cid)
    assert card["stage"] == "hint" and card["hint"] == srs.first_letters(ES)
    r = c.post("/api/srs/u1/review", json={"card_id": cid, "response": ES}).json()
    assert r["grade"] == "good" and r["state"]["stage"] == "recall"
    pack = c.get("/api/srs/u1/offline-pack?language=es").json()["cards"]
    assert all(x.get("stage") != "meaning" for x in pack)
