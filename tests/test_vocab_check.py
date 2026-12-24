"""Roadmap 3.9 slice 1: receptive vocabulary coverage check (yes/no + pseudowords)."""
import importlib
from datetime import date, datetime

from core import vocab_check as vc


def test_content_and_fixed_order():
    cs = vc.check_for("es")
    items = cs.items()
    assert len(items) == 3 * 20 + 12 and len(set(items)) == len(items)
    assert items[:3] == ["cambio", "suelo", "bajar"] and items[5] in cs.pseudowords
    assert cs.items() == items                       # same order every time (research-methods §14)
    assert vc.check_for("xx") is None


def test_score_corrects_for_guessing():
    cs = vc.check_for("es")
    all_real = [w for b in cs.bands for w in b.words]
    perfect = vc.score(cs, all_real, at=datetime(2026, 12, 24))
    assert perfect["estimate"] == 3000 and perfect["false_alarms"] == 0 and perfect["reliable"]
    one_band = vc.score(cs, cs.bands[0].words)
    assert [b["estimate"] for b in one_band["bands"]] == [1000, 0, 0]
    # ticking everything (pseudowords too) gives nothing and is flagged
    everything = vc.score(cs, cs.items())
    assert everything["estimate"] == 0 and not everything["reliable"]
    # half of band 1 + 3 of 12 pseudowords: (0.5 − 0.25) / 0.75 ≈ 0.33 → 330
    some = vc.score(cs, cs.bands[0].words[:10] + cs.pseudowords[:3])
    assert some["bands"][0]["estimate"] == 330 and some["reliable"]


def test_status_repeats_after_two_months():
    assert vc.status([], date(2026, 12, 24))["due"] is True
    r = [{"at": "2026-12-24T10:00:00", "estimate": 1500}]
    st = vc.status(r, date(2027, 1, 10))
    assert st["due"] is False and st["next_on"] == "2027-02-22"
    assert vc.status(r, date(2027, 2, 22))["due"] is True
    assert vc.status([{**r[0], "reliable": False}], date(2027, 1, 10))["due"] is True   # redo a guessed one


def test_api(tmp_path, monkeypatch):
    monkeypatch.setenv("LINGMATE_DB_PATH", str(tmp_path / "api.db"))
    import main
    importlib.reload(main)
    from fastapi.testclient import TestClient
    client = TestClient(main.app)
    client.post("/api/setup", json={"user_id": "u", "target_language": "es", "level": "A2"})
    got = client.get("/api/vocab-check/u").json()
    assert got["available"] and got["due"] and len(got["items"]) == 72
    cs = vc.check_for("es")
    out = client.post("/api/vocab-check/u", json={"language": "es", "known": cs.bands[0].words}).json()
    assert out["result"]["estimate"] == 1000 and out["due"] is False
    assert client.get("/api/vocab-check/u").json()["last"]["estimate"] == 1000
    assert main.store.get_settings("u")["level"] == "A2"          # other settings kept
    assert client.post("/api/vocab-check/u", json={"language": "es"}).status_code == 400
    assert client.get("/api/vocab-check/u?language=tr").json() == {"available": False}
