"""Role-play variants by learner goal: «planning to move» (roadmap 4.3 slice 1)."""
import pytest
from pydantic import ValidationError

from core.curriculum import get_unit
from core.roleplay import RoleplaySet, build_lesson, public_intro, roleplay_for

UNITS = ("es-a2-busco-piso", "es-a2-tramites", "es-b1-secretaria")


@pytest.mark.parametrize("uid", UNITS)
def test_planning_move_variant_changes_the_framing_not_the_language_work(uid):
    rp, u = roleplay_for("es", uid), get_unit("es", uid)
    base = build_lesson(rp, u, {"goal": "relocated", "city": "Vitoria-Gasteiz"})
    move = build_lesson(rp, u, {"goal": "planning_move", "city": "Vitoria-Gasteiz"})
    assert "variant" not in base and move["variant"] == "planning_move" and move["variant_ru"]
    assert "extranjero" in move["situation"] and "Vitoria-Gasteiz" in move["situation"]
    assert move["goal"] != base["goal"] and move["outcome"] != base["outcome"]
    assert move["key_phrases"] == base["key_phrases"] and move["targets"] == base["targets"]
    pub = public_intro(move)
    assert pub["variant_ru"] == move["variant_ru"] and "teacher_notes" not in pub


def test_facts_are_added_or_replaced():
    piso = build_lesson(roleplay_for("es", "es-a2-busco-piso"), get_unit("es", "es-a2-busco-piso"),
                        {"goal": "planning_move"})
    assert "750 euros" in piso["teacher_notes"] and "videollamada" in piso["teacher_notes"]   # added
    bank = build_lesson(roleplay_for("es", "es-a2-tramites"), get_unit("es", "es-a2-tramites"),
                        {"goal": "planning_move"})
    assert "no residente" in bank["teacher_notes"] and "menos de 30 años" in bank["teacher_notes"]
    assert "Para abrir la cuenta hace falta el pasaporte o el NIE" not in bank["teacher_notes"]   # replaced


def test_unknown_goal_in_a_file_is_rejected_and_no_goal_means_base():
    rp = roleplay_for("es", "es-a2-busco-piso")
    data = rp.model_dump()
    data["variants"] = {"astronaut": data["variants"]["planning_move"]}
    with pytest.raises(ValidationError):
        RoleplaySet.model_validate(data)
    assert rp.for_goal(None) is rp and rp.for_goal("hobby") is rp
