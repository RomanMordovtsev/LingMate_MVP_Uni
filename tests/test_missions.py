"""Roadmap 4.8 slice 1: real-life missions after a finished task."""
import importlib
from datetime import datetime

from core import missions as ms
from core.curriculum import curriculum
from core.scenarios import SCENARIOS

NOW = datetime(2026, 12, 24, 12, 0)


def test_templates_point_to_real_tasks():
    units = {u.id for u in curriculum("es")}
    for key, m in ms.MISSIONS.items():
        if key.startswith("unit:"):
            assert key[5:] in units
        else:
            assert SCENARIOS[key]["target_language"] == "es"
        assert m["task_ru"] and m["phrase"] and m["starter"].strip()


def test_offer_mark_and_view():
    st = {}
    assert ms.offer(st, "coffee_shop", NOW) is None                # no template → nothing
    first = ms.offer(st, "coffee_shop_es", NOW)
    assert first["status"] == "open" and ms.offer(st, "coffee_shop_es", NOW) is None   # not twice
    ms.offer(st, "unit:es-a2-en-el-bar", NOW.replace(hour=13))
    view = ms.today_view(st)
    assert view["open"]["key"] == "unit:es-a2-en-el-bar" and view["wins"] == 0    # the latest open
    done = ms.mark(st, "unit:es-a2-en-el-bar", "done", NOW)
    assert done["debrief_ru"] and done["starter"].startswith("Hoy")
    ms.mark(st, "coffee_shop_es", "not_yet", NOW)
    assert ms.today_view(st) == {"open": None, "wins": 1}
    assert ms.offer(st, "coffee_shop_es", NOW)["status"] == "open"       # «not yet» comes back
    assert ms.offer(st, "unit:es-a2-en-el-bar", NOW) is None            # done stays done
    try:
        ms.mark(st, "coffee_shop_es", "maybe", NOW)
        assert False
    except ValueError:
        pass


def test_api(tmp_path, monkeypatch):
    monkeypatch.setenv("LINGMATE_DB_PATH", str(tmp_path / "api.db"))
    import main
    importlib.reload(main)
    from fastapi.testclient import TestClient

    class Svc:
        def lesson_turn(self, **kw):
            return {"roleplay_reply": "¡Adiós!", "source": "gemini", "vocab": [], "should_finish": True,
                    "progress_note": "", "correction": None}

    client = TestClient(main.app)
    client.post("/api/setup", json={"user_id": "u", "target_language": "es", "level": "A2"})
    client.post("/api/lesson/start", json={"user_id": "u", "scenario_id": "coffee_shop_es"})
    main.llm = Svc()
    done = client.post("/api/lesson/message", json={"user_id": "u", "message": "Gracias, adiós."}).json()
    assert done["mission"]["key"] == "coffee_shop_es"
    flow = client.get("/api/lesson-flow/u").json()["missions"]
    assert flow["open"]["key"] == "coffee_shop_es"
    r = client.post("/api/missions/u", json={"key": "coffee_shop_es", "outcome": "done"}).json()
    assert r["wins"] == 1 and r["debrief_ru"]
    assert client.post("/api/missions/u", json={"key": "nope", "outcome": "done"}).status_code == 400
    assert client.get("/api/lesson-flow/u").json()["missions"] == {"open": None, "wins": 1}
