"""Roadmap 4.6 slice 1: content mode — graded texts on the learner's interests."""
import importlib

from core import content_mode as cm


def test_texts_are_short_and_ranked_by_interests():
    cs = cm.content_for("es")
    for t in cs.texts:
        assert len(t.text.split()) <= 80 and t.questions
    r = cm.ranked("es", ["Музыка", "travel"], read=["musica-festivales"])
    assert [x["match"] for x in r[:2]] == [True, True] and r[0]["id"] == "viajes-tren"   # unread first
    assert cm.ranked("xx", ["a"]) == [] and cm.get("es", "nope") is None
    note = cm.chat_note(cm.get("es", "cocina-pintxos"))
    assert "CONTENT MODE" in note and "la barra" in note and cm.chat_note(None) == ""


def test_api_and_chat_context(tmp_path, monkeypatch):
    monkeypatch.setenv("LINGMATE_DB_PATH", str(tmp_path / "api.db"))
    import main
    importlib.reload(main)
    from fastapi.testclient import TestClient
    seen = {}

    class Svc:
        def free_talk(self, **kw):
            seen["note"] = kw.get("policy_note", "")
            return {"reply": "¡Qué bien!", "source": "gemini", "vocab": [], "correction": None}

    client = TestClient(main.app)
    client.post("/api/setup", json={"user_id": "u", "target_language": "es", "level": "A2"})
    assert len(client.get("/api/content/u").json()["texts"]) == len(cm.content_for("es").texts)
    assert client.get("/api/content/u/cine-series").json()["title"].startswith("Ver series")
    assert client.get("/api/content/u/nope").status_code == 404
    main.llm = Svc()
    client.post("/api/chat", json={"user_id": "u", "message": "Veo series con subtítulos.", "content_id": "cine-series"})
    assert "CONTENT MODE" in seen["note"] and "subtítulos" in seen["note"]
    assert main.store.get_settings("u")["content_read"] == ["cine-series"]
    client.post("/api/chat", json={"user_id": "u", "message": "Hola"})
    assert "CONTENT MODE" not in seen["note"]
    listed = client.get("/api/content/u").json()["texts"]
    assert next(x for x in listed if x["id"] == "cine-series")["read"] is True
