"""Roadmap 3.7 slice 1: calque traps (negative evidence + judgements) and fixed-order pairs."""
import importlib
from datetime import date, timedelta

from core import calques, srs
from core import feedback_policy as fp
from core.curriculum import curriculum

D = date(2026, 12, 20)


def test_content_valid():
    cs = calques.calques_for("es")
    assert set(cs.after_units) <= {u.id for u in curriculum("es")}
    assert any(c.tag == "shared" for c in cs.calques) and any(p.reversed for p in cs.pairs)
    for c in cs.calques:
        if c.wrong:
            assert calques._fold(c.wrong) not in calques._fold(c.right)
    assert calques.calques_for("fr") is None


def test_cards_judgement_first_spread_over_days():
    assert calques.cards("es", {}) == []
    cards = calques.cards("es", {"es-a2-en-el-bar": D})
    kinds = [c["kind"] for c in cards]
    cs = calques.calques_for("es")
    assert kinds.count("judge") == len(cs.calques)
    assert kinds.count("calque") == sum(1 for c in cs.calques if c.wrong) and kinds.count("pair") == len(cs.pairs)
    assert kinds[:len(cs.calques)] == ["judge"] * len(cs.calques)
    assert cards[0]["intro"] == D + timedelta(days=1)
    per_day = {}
    for c in cards:
        per_day.setdefault(c["intro"], []).append(c["id"].split(":")[1])
    assert max(len(v) for v in per_day.values()) == calques.CARDS_PER_DAY
    assert all(len(set(v)) == len(v) for v in per_day.values())       # never both cards of an item on one day


def test_judge_and_production_checks():
    cards = {c["id"]: c for c in calques.cards("es", {"es-a2-en-el-bar": D})}
    j = cards["judge:llueve"]
    assert j["prompt"] == "«Va la lluvia.»" and srs.check(j, "нет")["result"] == "correct"
    wrong = srs.check(j, "да")
    assert wrong["result"] == "wrong" and "Está lloviendo" in wrong["explain_ru"]
    assert srs.check(cards["judge:hacer-foto"], "да")["result"] == "correct"        # shared: it IS said
    assert "calque:hacer-foto" not in cards
    p = cards["calque:ducharse"]
    assert srs.check(p, "Me ducho por la mañana.")["result"] == "correct"
    assert srs.check(p, "Por la mañana acepto una ducha.")["explain_ru"].startswith("Не «acepto una ducha»")
    assert srs.check(cards["pair:tarde-o-temprano"], "temprano o tarde")["result"] == "wrong"
    assert srs.public(j)["tag_ru"] == "калька с русского" and "answer" not in srs.public(j)


def test_match_and_policy_always_explicit():
    assert calques.match("Perdón, no estoy en la línea.", "es-ES").id == "cola"
    assert calques.match("Estoy en la cola.", "es") is None and calques.match("x", "fr") is None
    c = {"original": "la línea", "corrected": "la cola", "error_category": "lexical"}
    out = fp.decide(c, learner_level="A2", language="es", known=["lexical"], seen=["lexical"], calque=True)
    assert out["mode"] == "explicit" and out["reason"] == "calque"


def test_chat_marks_calque_explicit(tmp_path, monkeypatch):
    monkeypatch.setenv("LINGMATE_DB_PATH", str(tmp_path / "api.db"))
    import main
    importlib.reload(main)
    from fastapi.testclient import TestClient

    class Svc:
        def free_talk(self, **kw):
            return {"reply": "Vale.", "source": "gemini", "vocab": [],
                    "correction": {"original": "la línea", "corrected": "la cola", "error_category": "lexical",
                                   "explanation": "Cola.", "diff": []}}

    client = TestClient(main.app)
    client.post("/api/setup", json={"user_id": "u", "target_language": "es", "level": "A2"})
    main.llm = Svc()
    client.post("/api/chat", json={"user_id": "u", "message": "Hola"})
    out = client.post("/api/chat", json={"user_id": "u", "message": "No estoy en la línea."}).json()
    assert out["correction"]["policy"]["reason"] == "calque"
