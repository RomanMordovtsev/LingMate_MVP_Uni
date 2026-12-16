"""Pre-task focus-on-form tip from the learner's own errors (roadmap 3.3)."""
import importlib
import os
import tempfile
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from core import pretask
from core.feedback import ERROR_CATEGORIES

NOW = datetime(2026, 12, 16, 20, 0)


def _e(cat, days_ago, mode="chat", original="", corrected="", lang="es-ES"):
    return {"error_category": cat, "created_at": (NOW - timedelta(days=days_ago)).isoformat(timespec="seconds"),
            "mode": mode, "original": original, "corrected": corrected, "target_language": lang}


def test_no_errors_no_tip():
    assert pretask.pick([], now=NOW) is None
    assert pretask.scenario_tip([], "es", now=NOW) is None


def test_free_production_beats_drill_slips_and_old_errors():
    entries = ([_e("gender", 1, mode="practice")] * 3          # 3 drill slips = 1.5
               + [_e("article", 90)] * 5                         # too old
               + [_e("preposition", 2, original="pienso de ti", corrected="pienso en ti")])
    tip = pretask.pick(entries, now=NOW)
    assert tip["category"] == "preposition" and tip["example"]["corrected"] == "pienso en ti"
    assert tip["reason_ru"] == "Выбрано по твоим ошибкам: 1 раз за последние две недели."


def test_drill_slips_alone_can_clear_the_bar_and_give_an_example():
    entries = [_e("gender", 1, mode="practice", original="el leche", corrected="la leche")] * 4
    tip = pretask.pick(entries, now=NOW)
    assert tip["category"] == "gender" and tip["example"]["original"] == "el leche"
    assert tip["example"]["source"] == "practice"


def test_persistent_category_wins_with_its_recurrent_form():
    persistent = [_e("ser_estar", d, original="soy cansado", corrected="estoy cansado") for d in (20, 12, 3)]
    recent = [_e("article", 1), _e("article", 2)]   # 4.0 vs 2 + 1 + 1 + bonus 5
    tip = pretask.pick(persistent + recent, now=NOW)
    assert tip["category"] == "ser_estar" and tip["persistent"] is True
    assert tip["example"] == {"original": "soy cansado", "corrected": "estoy cansado", "source": "chat"}
    assert "3 разных днях" in tip["reason_ru"]


def test_accents_count_half():
    entries = [_e("spelling_accent", 1)] * 3 + [_e("clitic", 1), _e("clitic", 2)]   # 3.0 vs 4.0
    assert pretask.pick(entries, now=NOW)["category"] == "clitic"


def test_other_target_language_and_category_filter():
    entries = [_e("gender", 1, lang="it")] * 5 + [_e("mood", 1, lang="es")]
    assert pretask.pick(entries, target_language="es-ES", now=NOW)["category"] == "mood"
    assert pretask.pick(entries, target_language="it", now=NOW)["category"] == "gender"
    assert pretask.pick(entries, target_language="es", categories=["article"], now=NOW) is None
    legacy = [{"error_category": "article", "created_at": NOW.isoformat()}]   # no language: kept
    assert pretask.pick(legacy, target_language="es", now=NOW)["category"] == "article"


def test_long_example_is_clipped():
    long = "palabra " * 40
    tip = pretask.pick([_e("lexical", 1, original=long, corrected=long)], now=NOW)
    assert len(tip["example"]["original"]) <= pretask.EXAMPLE_MAX and tip["example"]["original"].endswith("…")


def test_every_category_has_a_spanish_tip_and_the_scenario_tip_uses_it():
    assert set(pretask.CATEGORY_TIP_RU["es"]) == set(ERROR_CATEGORIES)
    tip = pretask.scenario_tip([_e("register", 1)], "es", now=NOW)
    assert tip["label_ru"] == "Регистр" and "usted" in tip["tip_ru"] and tip["from_errors"] is True
    # a language without tips still gets the category and the example
    tip_tr = pretask.scenario_tip([_e("article", 1, lang="tr", original="a", corrected="b")], "tr", now=NOW)
    assert tip_tr["tip_ru"] == "" and tip_tr["example"]["corrected"] == "b"


def test_focus_note():
    assert pretask.focus_note(None) == ""
    assert pretask.focus_note({"from_errors": False}) == ""
    note = pretask.focus_note(pretask.scenario_tip(
        [_e("gender", 1, original="el leche", corrected="la leche")], "es", now=NOW))
    assert "gender" in note and '"el leche"' in note and "elicitation" in note


def test_times_ru():
    assert [pretask._times_ru(n) for n in (1, 2, 5, 11, 12, 21, 22, 25)] == \
        ["1 раз", "2 раза", "5 раз", "11 раз", "12 раз", "21 раз", "22 раза", "25 раз"]


@pytest.fixture()
def client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    import main
    importlib.reload(main)
    return TestClient(main.app)


def test_scenario_start_returns_the_tip_and_stores_the_note(client):
    import main
    store = main.store
    store.save_settings("u1", {"user_id": "u1", "target_language": "es", "level": "A2", "native_language": "ru"})
    intro = client.post("/api/lesson/start", json={"user_id": "u1", "scenario_id": "coffee_shop_es"}).json()
    assert intro["form_tip"] is None and "teacher_notes" not in intro
    store.add_error("u1", {"error_category": "gender", "original": "el leche", "corrected": "la leche",
                           "mode": "chat", "target_language": "es"})
    intro = client.post("/api/lesson/start", json={"user_id": "u1", "scenario_id": "coffee_shop_es"}).json()
    assert intro["form_tip"]["category"] == "gender" and intro["form_tip"]["example"]["original"] == "el leche"
    assert "prompt them to fix it themselves" in store.get_active_lesson("u1")["teacher_notes"]
    # the English café does not show a Spanish error
    intro = client.post("/api/lesson/start", json={"user_id": "u1", "scenario_id": "coffee_shop"}).json()
    assert intro["form_tip"] is None
    # SCENARIOS itself is not mutated
    assert "form_tip" not in main.SCENARIOS["coffee_shop_es"]
