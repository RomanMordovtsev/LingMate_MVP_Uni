"""Roadmap 4.5 slice 1: multi-day mini-project with a real product."""
import importlib
from datetime import date, datetime

import pytest

from core import projects as pj

P = pj.projects_for("es")["carta-casero"]
D1 = datetime(2026, 12, 24, 10)


def test_check_step_parts():
    step = P.steps[0]
    r = pj.check_step(step, "Hola Javier. Le escribo porque la calefacción NO FUNCIONA.")
    assert r["ok"] and r["missing_ru"] == []
    r = pj.check_step(step, "La calefacción está mal.")
    assert not r["ok"] and set(r["missing_ru"]) == {"приветствие", "зачем пишешь", "что сломалось"}


def test_one_step_a_day_and_product():
    st = {}
    assert pj.status(P, st, D1.date())["open"] == "modelo"
    bad = pj.submit(P, st, "modelo", "hola", D1)
    assert not bad["ok"] and bad["status"]["open"] == "modelo"          # not done → stays open
    ok = pj.submit(P, st, "modelo", "Hola Javier: le escribo porque la calefacción no funciona.", D1)
    assert ok["ok"] and ok["status"]["open"] is None and ok["status"]["steps"][1]["status"] == "tomorrow"
    with pytest.raises(ValueError):
        pj.submit(P, st, "peticion", "¿Podría venir mañana?", D1)       # same day → closed
    d2 = datetime(2026, 12, 25, 9)
    assert pj.submit(P, st, "peticion", "¿Podría venir mañana por la tarde?", d2)["ok"]
    final = ("Hola Javier: la calefacción no funciona desde el lunes. ¿Podría venir alguien esta semana? "
             "Estoy en casa por las tardes. Muchas gracias. Un saludo, Roman")
    out = pj.submit(P, st, "final", final, datetime(2026, 12, 26, 9))
    assert out["ok"] and out["status"]["done"] and out["status"]["product"] == final


def test_api(tmp_path, monkeypatch):
    monkeypatch.setenv("LINGMATE_DB_PATH", str(tmp_path / "api.db"))
    import main
    importlib.reload(main)
    from fastapi.testclient import TestClient
    client = TestClient(main.app)
    client.post("/api/setup", json={"user_id": "u", "target_language": "es", "level": "A2"})
    pr = client.get("/api/projects/u").json()["projects"][0]
    assert pr["id"] == "carta-casero" and pr["open"] == "modelo"
    step = client.get("/api/projects/u/carta-casero/modelo").json()
    assert "calefacción" in step["model"] and step["parts_ru"]
    r = client.post("/api/projects/u/carta-casero/modelo",
                    json={"text": "Hola: le escribo porque la calefacción no funciona."}).json()
    assert r["ok"]
    assert client.post("/api/projects/u/carta-casero/peticion", json={"text": "¿Podría venir?"}).status_code == 400
    assert client.get("/api/projects/u/carta-casero/modelo").json()["draft"].startswith("Hola")
