"""Roadmap 3.2 slice 1: feedback policy engine (pure) + its use in /api/chat."""
import importlib
from datetime import datetime, timedelta

from core import feedback_policy as fp
from core.curriculum import curriculum
from core.feedback import correction_diff


def corr(category, original="la problema", corrected="el problema", **kw):
    return {"original": original, "corrected": corrected, "error_category": category,
            "explanation": "Problema es masculino.", **kw}


def decide(c, level="A2", **kw):
    return fp.decide(c, learner_level=level, language="es", **kw)


# --- stage -------------------------------------------------------------------
def test_error_level_from_category_and_markers():
    assert fp.error_level(corr("gender"), "es") == "A1"
    assert fp.error_level(corr("mood", "Espero que vas", "Espero que vayas"), "es") == "B1"
    # the marker is in both sentences → the category level stays (lexical A1)
    assert fp.error_level(corr("lexical", "si tuviera dinero compro", "si tuviera dinero compraría"), "es") == "A1"
    # a B2 structure the learner did not attempt
    assert fp.error_level(corr("tense_aspect", "Si tengo tiempo, iba", "Si tuviera tiempo, iría"), "es") == "B2"
    assert fp.error_level(corr("mood"), "fr") == "A1"   # no table for the language → no stage claim


def test_beyond_next_stage_is_shown_with_later_note_not_hidden():
    out = decide(corr("tense_aspect", "Si tengo tiempo, iba", "Si tuviera tiempo, iría"), level="A2")
    assert out["mode"] == "later" and out["error_level"] == "B2"
    assert "плотно позже в курсе" in out["stage_note_ru"]
    # the next stage (B1 for an A2 learner) is taught now
    assert decide(corr("mood", "Espero que vas", "Espero que vayas"), level="A2")["mode"] != "later"
    assert decide(corr("mood", "Espero que vas", "Espero que vayas"), level="A1")["mode"] == "later"
    # unknown learner level → no stage filter
    assert decide(corr("mood", "Espero que vas", "Espero que vayas"), level=None)["mode"] != "later"


# --- CF type -----------------------------------------------------------------
def test_priority_persistent_over_known_over_transfer_over_new():
    transfer = corr("gender", transfer_check={"status": "confirmed"}, transfer_note={"contrast": {}})
    assert decide(transfer, persistent=["gender"], known=["gender"])["reason"] == "persistent"
    assert decide(transfer, known=["gender"], seen=["gender"])["mode"] == "prompt"
    assert decide(transfer, seen=["gender"])["reason"] == "transfer"
    assert decide(corr("gender"))["mode"] == "explicit"                      # first time
    assert decide(corr("gender"), seen=["gender"])["mode"] == "recast"       # seen, nothing else


def test_prompt_has_graded_hints_and_needs_an_answer():
    out = decide(corr("gender"), known=["gender"])
    assert out["hints"][0].startswith("Посмотри ещё раз на «la problema»") and "род" in out["hints"][0]
    assert out["hints"][1] == "Problema es masculino."
    # with the diff only the wrong fragment is named, not the whole sentence
    c = corr("gender", "Tengo la problema.", "Tengo el problema.")
    c["diff"] = correction_diff(c["original"], c["corrected"])
    assert decide(c, known=["gender"])["hints"][0].startswith("Посмотри ещё раз на «la»:")
    # legacy correction with no original → nothing to self-repair → not a prompt
    assert decide(corr("gender", original=""), known=["gender"])["mode"] != "prompt"
    # accents: the diff is enough
    assert decide(corr("spelling_accent", "esta", "está"), known=["spelling_accent"])["mode"] != "prompt"


def test_unverified_transfer_is_not_metalinguistic_and_no_decision_without_category():
    c = corr("gender", is_transfer=True, transfer_check={"status": "rejected"})
    assert decide(c, seen=["gender"])["mode"] == "recast"
    assert decide(None) is None and decide({"explanation": "x", "error_category": None}) is None


def test_known_and_seen_categories_from_learner_data():
    units = curriculum("es")
    free_use = {"es-a2-en-casa": {"genero_no_o_a": {"clean": 1, "error": 0}, "poner_quitar": {"clean": 0}},
                "no-such-unit": {"x": {"clean": 5}}}
    assert fp.known_categories(free_use, units) == {"gender"}
    entries = [{"error_category": "gender", "mode": "free_talk", "target_language": "es"},
               {"error_category": "article", "mode": "practice", "target_language": "es"},
               {"error_category": "lexical", "mode": "lesson", "target_language": "en"}]
    assert fp.seen_categories(entries, "es") == {"gender"}


# --- API ---------------------------------------------------------------------
def test_chat_applies_policy_records_cf_type_and_escalates(tmp_path, monkeypatch):
    monkeypatch.setenv("LINGMATE_DB_PATH", str(tmp_path / "api.db"))
    import main
    importlib.reload(main)
    from fastapi.testclient import TestClient

    class Svc:
        def free_talk(self, **kw):
            c = corr("gender", cf_type="recast")
            c["diff"] = correction_diff(c["original"], c["corrected"])
            return {"reply": "Vale.", "source": "gemini", "vocab": [], "correction": c}

    client = TestClient(main.app)
    client.post("/api/setup", json={"user_id": "u", "target_language": "es", "level": "A2"})
    main.llm = Svc()
    first = client.post("/api/chat", json={"user_id": "u", "message": "Tengo la problema."}).json()
    assert first["correction"]["policy"]["mode"] == "explicit"
    assert first["correction"]["cf_type"] == "explicit" and first["correction"]["cf_type_model"] == "recast"
    assert main.store.get_errors("u")[0]["cf_type"] == "explicit"     # the CF type shown is logged
    second = client.post("/api/chat", json={"user_id": "u", "message": "Tengo la problema."}).json()
    assert second["correction"]["policy"]["mode"] == "recast"

    # the learner used the unit's gender form correctly in free production → prompt next time
    settings = main.store.get_settings("u")
    settings.setdefault("free_use", {})["es"] = {"es-a2-en-casa": {"genero_no_o_a": {"clean": 1}}}
    main.store.save_settings("u", settings)
    third = client.post("/api/chat", json={"user_id": "u", "message": "Tengo la problema."}).json()
    assert third["correction"]["policy"]["mode"] == "prompt" and third["correction"]["cf_type"] == "elicitation"

    # persistent (3 days over ≥ 1 week, recent) → metalinguistic
    now = datetime.now()
    for d in (12, 8, 1):
        main.store.add_error("u", {"error_category": "gender", "original": "la problema",
                                   "corrected": "el problema", "mode": "free_talk", "target_language": "es"},
                           created_at=(now - timedelta(days=d)).isoformat(timespec="seconds"))
    fourth = client.post("/api/chat", json={"user_id": "u", "message": "Tengo la problema."}).json()
    assert fourth["correction"]["policy"]["reason"] == "persistent"


# --- slice 2: the policy goes into the prompt before the turn ----------------
def test_prompt_note():
    assert fp.prompt_note() == ""
    note = fp.prompt_note(known=["gender", "spelling_accent"], persistent=["preposition"])
    assert "noun gender" in note and "spelling" not in note and "elicitation" in note
    assert "do NOT say the corrected form" in note and "prepositions" in note and "metalinguistic" in note


def test_chat_passes_policy_note_to_the_model(tmp_path, monkeypatch):
    monkeypatch.setenv("LINGMATE_DB_PATH", str(tmp_path / "api.db"))
    import main
    importlib.reload(main)
    from fastapi.testclient import TestClient
    seen = {}

    class Svc:
        def free_talk(self, **kw):
            seen["note"] = kw.get("policy_note")
            return {"reply": "Vale.", "source": "gemini", "vocab": [], "correction": None}

    client = TestClient(main.app)
    client.post("/api/setup", json={"user_id": "u", "target_language": "es", "level": "A2"})
    main.llm = Svc()
    client.post("/api/chat", json={"user_id": "u", "message": "Hola"})
    assert seen["note"] == ""
    s = main.store.get_settings("u")
    s["free_use"] = {"es": {"es-a2-en-casa": {"genero_no_o_a": {"clean": 1}}}}
    main.store.save_settings("u", s)
    client.post("/api/chat", json={"user_id": "u", "message": "Hola"})
    assert "noun gender" in seen["note"]


def test_free_talk_prompt_includes_the_note():
    from core.llm.base import LLMProvider
    from core.llm_service import LLMService

    class P(LLMProvider):
        name = "fake"

        def is_configured(self):
            return True

        def generate_json(self, system_prompt, user_prompt):
            self.system = system_prompt
            return {"reply": "Vale.", "correction": None, "vocab": [], "encouragement": ""}

    prov = P()
    LLMService(provider=prov).free_talk(settings={"target_language": "es", "native_language": "ru", "level": "A2"},
                                        progress={}, history=[], message="Hola",
                                        policy_note=fp.prompt_note(known=["gender"]))
    assert "FEEDBACK POLICY" in prov.system
