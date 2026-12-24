"""Roadmap 4.7 slice 1: dictogloss on a unit dialogue the learner has met."""
import importlib

from core import dictogloss as dg
from core.lesson_input import input_for

UNIT = "es-a2-ayer-en-el-taller"


def test_passage_and_compare_meaning_first():
    ps = dg.passage(input_for("es", UNIT))
    assert 2 <= len(ps["lines"]) <= dg.MAX_LINES and ps["lines"][0]["forms"] == ["dejé"]
    attempt = ("Buenos días. Ayer dejé una mochila para arreglar. ¿A qué hora vino? "
               "Vine por la tarde. Se rompe la cremallera.")
    r = dg.compare(ps, attempt)
    assert r["total"] == len(ps["lines"]) and r["got"] >= 3
    assert "dejé" in r["forms_used"] and "rompió" in r["forms_missed"]
    third = r["lines"][2]                     # two sentences in one line → a window of two
    assert third["got"] and third["yours"] == "Vine por la tarde. Se rompe la cremallera."
    assert third["diff"] and r["lines"][3]["yours"] == "" and r["lines"][4]["yours"] == ""   # not got → no diff
    empty = dg.compare(ps, "")
    assert empty["got"] == 0 and empty["words"] == 0 and all(not ln["yours"] for ln in empty["lines"])
    assert dg.passage(None) is None


def test_api(tmp_path, monkeypatch):
    monkeypatch.setenv("LINGMATE_DB_PATH", str(tmp_path / "api.db"))
    import main
    importlib.reload(main)
    from fastapi.testclient import TestClient
    client = TestClient(main.app)
    client.post("/api/setup", json={"user_id": "u", "target_language": "es", "level": "A2"})
    assert client.get("/api/dictogloss/u").json()["units"] == []          # no dialogue met yet
    s = main.store.get_settings("u")
    s["input"] = {UNIT: {"at": "2026-12-20T10:00:00+00:00"}}
    main.store.save_settings("u", s)
    units = client.get("/api/dictogloss/u").json()["units"]
    assert [u["unit"] for u in units] == [UNIT]
    g = client.get(f"/api/dictogloss/u/{UNIT}").json()
    assert g["text"].startswith("Buenos días")
    r = client.post(f"/api/dictogloss/u/{UNIT}", json={"text": g["text"]}).json()
    assert r["got"] == r["total"] and not r["forms_missed"]
    assert client.get("/api/dictogloss/u").json()["units"][0]["done"] is True
    assert client.get("/api/dictogloss/u/nope").status_code == 404
