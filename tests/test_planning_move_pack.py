"""4.3 slice 2: phone-shop variants (planning_move, travel) and the «before the move» email project."""
import importlib
import os
import tempfile

import pytest
from fastapi.testclient import TestClient

from core import projects
from core.curriculum import get_unit
from core.roleplay import build_lesson, roleplay_for


def test_phone_shop_variants():
    rp, u = roleplay_for("es", "es-a2-tienda-movil"), get_unit("es", "es-a2-tienda-movil")
    move = build_lesson(rp, u, {"goal": "planning_move"})
    trip = build_lesson(rp, u, {"goal": "travel", "city": "Bilbao"})
    assert "eSIM" in move["teacher_notes"] and "extranjero" in move["situation"]
    assert "turistas" in trip["teacher_notes"] and "Bilbao" in trip["situation"]
    assert move["key_phrases"] == trip["key_phrases"]


def test_email_project_model_text_passes_its_own_checks():
    pr = projects.projects_for("es")["carta-piso-antes"]
    model = pr.steps[0].model
    assert projects.check_step(pr.steps[0], model)["ok"]
    assert projects.check_step(pr.steps[1], model)["ok"]
    assert projects.check_step(pr.steps[2], model)["ok"]
    assert projects.check_step(pr.steps[2], "Hola. Gracias.")["missing_ru"]


def test_project_fits_goal():
    pr = projects.projects_for("es")["carta-piso-antes"]
    assert pr.fits("planning_move") and not pr.fits("relocated") and pr.fits("relocated", started=True)
    assert projects.projects_for("es")["carta-casero"].fits("hobby")


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tempfile.mkdtemp(), "t.db"))
    import main
    importlib.reload(main)
    return TestClient(main.app), main


def test_api_lists_the_project_only_for_planners(client):
    c, main = client
    main.store.save_settings("a", {"user_id": "a", "target_language": "es", "goal": "relocated"})
    main.store.save_settings("b", {"user_id": "b", "target_language": "es", "goal": "planning_move"})
    ids = lambda u: [p["id"] for p in c.get(f"/api/projects/{u}?language=es").json()["projects"]]
    assert "carta-piso-antes" not in ids("a") and "carta-casero" in ids("a")
    assert "carta-piso-antes" in ids("b")
