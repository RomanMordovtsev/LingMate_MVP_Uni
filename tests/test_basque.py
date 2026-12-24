"""Roadmap 4.11 slice 1: Basque layer for the Basque Country."""
import importlib

from core import basque


def test_applies_only_in_the_basque_country_for_spanish():
    assert basque.applies({"target_language": "es", "city": "Vitoria-Gasteiz"})
    assert basque.applies({"target_language": "es-ES", "city": " Bilbao "})
    assert not basque.applies({"target_language": "es", "city": "Madrid"})
    assert not basque.applies({"target_language": "it", "city": "Vitoria-Gasteiz"})
    assert not basque.applies({"target_language": "es"}) and not basque.applies(None)


def test_content():
    l = basque.for_learner({"target_language": "es", "city": "vitoria-gasteiz"})
    eus = [it["eu"] for g in l["groups"] for it in g["items"]]
    assert "Udaletxea / Udala" in eus and "Bultza / Tira" in eus and "Sarrera / Irteera" in eus and "Eskerrik asko" in eus   # §11 design rule
    assert any("Модель D" in t for t in l["schools_ru"]) and any("Ikastola" in t for t in l["schools_ru"])
    for g in l["groups"]:
        for it in g["items"]:
            assert it["eu"] and it["es"] and it["ru"]


def test_api(tmp_path, monkeypatch):
    monkeypatch.setenv("LINGMATE_DB_PATH", str(tmp_path / "api.db"))
    import main
    importlib.reload(main)
    from fastapi.testclient import TestClient
    client = TestClient(main.app)
    client.post("/api/setup", json={"user_id": "u", "target_language": "es", "level": "A2"})
    assert client.get("/api/lesson-flow/u").json()["basque"] is False
    s = main.store.get_settings("u")
    s["city"] = "Vitoria-Gasteiz"
    main.store.save_settings("u", s)
    assert client.get("/api/lesson-flow/u").json()["basque"] is True
    assert client.get("/api/basque/u").json()["layer"]["groups"]
