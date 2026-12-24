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


def test_unseen_calques_get_only_a_slow_judgement():
    assert calques.cards("es", {}) == []
    cards = calques.cards("es", {"es-a2-en-el-bar": D})
    cs = calques.calques_for("es")
    kinds = [c["kind"] for c in cards]
    assert kinds.count("judge") == len(cs.calques) and kinds.count("calque") == 0   # nothing seen yet
    assert kinds.count("pair") == len(cs.pairs)
    intros = sorted(c["intro"] for c in cards)
    assert intros[0] == D + timedelta(days=1) and len(set(intros)) == len(intros)    # one a day


def test_seen_calques_come_first_with_production():
    state = {}
    assert calques.record_turn(state, "Perdón, no estoy en la línea.", None, "es", D + timedelta(days=3)) == ["cola"]
    calques.record_turn(state, "Otra vez no estoy en la línea", None, "es", D + timedelta(days=4))
    assert state["seen"]["cola"] == {"count": 2, "first": "2026-12-23", "last": "2026-12-24"}
    cards = {c["id"]: c for c in calques.cards("es", {"es-a2-en-el-bar": D}, state)}
    assert cards["judge:cola"]["intro"] == D + timedelta(days=3)
    assert cards["calque:cola"]["intro"] == D + timedelta(days=5)
    assert "было в твоей речи" in cards["calque:cola"]["tag_ru"]
    assert "calque:llueve" not in cards and "judge:llueve" in cards


def test_judge_and_production_checks():
    state = {"seen": {"ducharse": {"count": 1, "first": "2026-12-21"}}}
    cards = {c["id"]: c for c in calques.cards("es", {"es-a2-en-el-bar": D}, state)}
    j = cards["judge:llueve"]
    assert j["prompt"] == "«Va la lluvia.»" and srs.check(j, "нет")["result"] == "correct"
    wrong = srs.check(j, "да")
    assert wrong["result"] == "wrong" and "Está lloviendo" in wrong["explain_ru"]
    assert srs.check(cards["judge:hacer-foto"], "да")["result"] == "correct"        # shared: it IS said
    p = cards["calque:ducharse"]
    assert srs.check(p, "Me ducho por la mañana.")["result"] == "correct"
    assert srs.check(p, "Por la mañana acepto una ducha.")["explain_ru"].startswith("Не «acepto una ducha»")
    assert srs.check(cards["pair:tarde-o-temprano"], "temprano o tarde")["result"] == "wrong"
    assert srs.public(j)["tag_ru"] == "калька с русского" and "answer" not in srs.public(j)


def test_model_found_calques_become_personal_cards():
    state = {}
    corr = {"original": "aplicar para el trabajo", "corrected": "solicitar el trabajo", "error_category": "lexical",
            "is_transfer": True, "transfer_source": "en", "explanation": "Apply → solicitar.",
            "transfer_check": {"status": "confirmed"}}
    keys = calques.record_turn(state, "Quiero aplicar para el trabajo.", corr, "es", D)
    assert len(keys) == 1 and state["personal"][keys[0]]["right"] == "solicitar el trabajo"
    # not a calque: no transfer, a grammar category, or rejected by the transfer check
    for bad in ({**corr, "is_transfer": False}, {**corr, "error_category": "gender"},
                {**corr, "transfer_check": {"status": "rejected"}}):
        assert calques.record_turn({}, "x", bad, "es", D) == []
    cards = {c["id"]: c for c in calques.cards("es", {"es-a2-en-el-bar": D}, state)}
    mine = cards[f"calque:me:{keys[0]}"]
    assert mine["front_ru"] == "Ты говорил(а): «aplicar para el trabajo». Как правильно?"
    assert "калька с английского" in mine["tag_ru"] and srs.check(mine, "solicitar el trabajo")["result"] == "correct"
    assert cards[f"judge:me:{keys[0]}"]["answer"] == "нет"
    assert calques.match_personal("Voy a aplicar para el trabajo", state)["right"] == "solicitar el trabajo"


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
    assert main.store.get_settings("u")["calques"]["seen"]["cola"]["count"] == 1   # tracked from speech
