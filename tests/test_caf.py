"""Roadmap 5.9 slice 1: written CAF trends + feature-switch log."""
import importlib
from datetime import date

from core import caf

TODAY = date(2026, 12, 24)    # Thursday, week of 21.12


def test_indices():
    assert caf.words("¡Hola! ¿Qué tal, Ana?") == ["hola", "qué", "tal", "ana"]
    assert caf.subordinators("Creo que sí porque llueve, aunque para que lo sepas…") == 4
    assert caf.subordinators("Hola, ¿qué tal?") == 0          # «qué» with accent is a question word
    assert caf.mattr(["a", "b", "a"]) == 0.67 and caf.mattr([]) is None
    long_text = ["w%d" % (i % 10) for i in range(100)]
    assert caf.mattr(long_text) == round(10 / 30, 2)        # window keeps it independent of length


def test_weekly_rows_and_checked_base():
    msgs = [{"sender": "user", "mode": "free_talk", "timestamp": "2026-12-22T10:00:00",
             "message": "Ayer fui al bar porque quería un café con leche de avena."},
            {"sender": "user", "mode": "lesson", "timestamp": "2026-12-23T10:00:00", "message": "Tengo la problema."},
            {"sender": "bot", "mode": "free_talk", "timestamp": "2026-12-23T10:00:00", "message": "x " * 50},
            {"sender": "user", "mode": "free_talk", "timestamp": "2026-12-10T10:00:00", "message": "Hola."}]
    errors = [{"created_at": "2026-12-23T10:00:05", "mode": "lesson"},
              {"created_at": "2026-12-23T10:00:06", "mode": "practice"}]
    out = caf.weekly(msgs, errors, {"2026-12-22": 12, "2026-12-23": 3}, TODAY, weeks=3,
                     feature_log={"3.2": "2026-12-24", "3.4": "2026-11-01"})
    w = out["weeks"]
    assert [r["week_start"] for r in w] == ["2026-12-07", "2026-12-14", "2026-12-21"]
    last = w[-1]
    assert last["messages"] == 2 and last["words"] == 15 and last["mlu"] == 7.5
    assert last["subordination_per_100"] == round(100 / 15, 1)
    assert last["errors_per_100"] is None                       # 15 checked words < minimum
    assert [f["id"] for f in last["features"]] == ["3.2"] and w[1]["messages"] == 0
    out = caf.weekly(msgs, errors, {"2026-12-22": 40}, TODAY, weeks=1)
    assert out["weeks"][0]["errors_per_100"] == 2.5           # 1 free-production error / 40 checked words


def test_feature_log_and_api(tmp_path, monkeypatch):
    s = {}
    assert caf.log_features(s, TODAY) == list(caf.FEATURES) and caf.log_features(s, TODAY) == []
    monkeypatch.setenv("LINGMATE_DB_PATH", str(tmp_path / "api.db"))
    import main
    importlib.reload(main)
    from fastapi.testclient import TestClient

    class Svc:
        def free_talk(self, **kw):
            return {"reply": "Vale.", "source": "gemini", "vocab": [], "correction": None}

    client = TestClient(main.app)
    client.post("/api/setup", json={"user_id": "u", "target_language": "es", "level": "A2"})
    main.llm = Svc()
    client.post("/api/chat", json={"user_id": "u", "message": "Hoy he ido al mercado porque necesitaba fruta."})
    st = main.store.get_settings("u")
    assert sum(st["checked_words"].values()) == 8 and "3.2" in st["feature_log"]
    weeks = client.get("/api/caf/u?weeks=2").json()["weeks"]
    assert weeks[-1]["messages"] == 1 and weeks[-1]["subordination_per_100"] > 0
