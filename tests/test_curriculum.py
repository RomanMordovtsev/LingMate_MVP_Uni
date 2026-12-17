"""Curriculum map (roadmap C.1): unit schema, cross-unit checks, links to scenarios / learner
situations / error categories, next-unit logic and API. No network."""
import json
import re
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from core.curriculum import (CURRICULUM_DIR, CurriculumError, Unit, load_units, next_units,
                             units_for_category, validate_units)
from core.feedback import ERROR_CATEGORIES
from core.scenarios import SCENARIOS

ROOT = Path(__file__).resolve().parent.parent
UNITS = load_units("es")


def _raw(**over):
    data = yaml.safe_load((CURRICULUM_DIR / "es/units/01-a2-en-el-bar.yaml").read_text(encoding="utf-8"))
    data.update(over)
    return data


def test_es_units_load_in_order():
    assert len(UNITS) >= 5
    assert [u.order for u in UNITS] == sorted(u.order for u in UNITS)
    assert UNITS[0].id == "es-a2-en-el-bar"
    assert {u.level for u in UNITS} <= {"A2", "B1"}  # Roman's path first (C.1: start with A2 → B1)


def test_every_unit_is_a_full_task_unit():
    for u in UNITS:
        assert 1 <= len(u.can_do) <= 3, u.id                 # syllabus-design §8
        assert 3 <= len(u.chunks) <= 8, u.id                 # §3: key chunks
        assert all(g.tip_ru for g in u.grammar), u.id        # §3: one form tip
        assert u.situations.scenarios or u.situations.learner or u.situations.seeds, u.id
        assert u.culture_ru, u.id                            # multilingual-education §2
        assert set(u.error_categories) <= set(ERROR_CATEGORIES)


def test_linked_scenarios_exist_and_match_language():
    for u in UNITS:
        for sid in u.situations.scenarios:
            assert sid in SCENARIOS, (u.id, sid)
            assert SCENARIOS[sid]["target_language"] == u.language


def test_learner_situations_point_to_real_entries():
    headings = [line[4:] for line in (ROOT / "docs/learner/roman-spanish.md").read_text(encoding="utf-8").splitlines()
                if line.startswith("### ")]
    for u in UNITS:
        for ref in u.situations.learner:
            assert any(h.startswith(ref) for h in headings), (u.id, ref)


def test_pcic_numbers_only_when_verified():
    with pytest.raises(ValueError):
        Unit.model_validate(_raw(pcic=[{"inventory": "gramatica", "band": "A1-A2", "title": "Presente", "section": "9.1"}]))
    for u in UNITS:
        for ref in u.pcic:
            assert ref.section is None or ref.verified
            if ref.section:
                assert re.fullmatch(r"\d+(\.\d+)*", ref.section)


def test_sources_doc_lists_every_verified_section():
    sources = (CURRICULUM_DIR / "es/SOURCES.md").read_text(encoding="utf-8")
    for u in UNITS:
        for ref in u.pcic:
            if ref.verified:
                assert f"{ref.section} *" in sources, (u.id, ref.section)


@pytest.mark.parametrize("over", [
    {"id": "Bar"},                                   # bad id shape
    {"id": "es-b1-en-el-bar"},                       # id says B1, level says A2
    {"level": "Z9"},
    {"can_do": []},
    {"chunks": [{"es": "Hola", "ru": "Привет"}]},    # < 3 chunks
    {"grammar": [{"id": "x", "label_ru": "abc", "tip_ru": "достаточно длинный совет", "examples": ["a"],
                  "error_categories": ["spelling"]}]},  # unknown category
])
def test_schema_rejects_bad_units(over):
    with pytest.raises(ValueError):
        Unit.model_validate(_raw(**over))


def test_cross_unit_checks():
    a = Unit.model_validate(_raw())
    b = Unit.model_validate(_raw(id="es-a2-otra", order=2, prerequisites=["es-a2-en-el-bar"]))
    assert [u.id for u in validate_units([b, a])] == ["es-a2-en-el-bar", "es-a2-otra"]
    with pytest.raises(CurriculumError):
        validate_units([a, Unit.model_validate(_raw(order=2))])                         # duplicate id
    with pytest.raises(CurriculumError):
        validate_units([a, Unit.model_validate(_raw(id="es-a2-otra", order=1))])        # duplicate order
    with pytest.raises(CurriculumError):
        validate_units([a, Unit.model_validate(_raw(id="es-a2-otra", order=2, prerequisites=["es-a2-nada"]))])
    with pytest.raises(CurriculumError):  # prerequisite later in the course (also rules out cycles)
        validate_units([Unit.model_validate(_raw(prerequisites=["es-a2-otra"])),
                        Unit.model_validate(_raw(id="es-a2-otra", order=2))])
    with pytest.raises(CurriculumError):  # B1 unit cannot be a prerequisite of an A2 one
        validate_units([Unit.model_validate(_raw(id="es-b1-x", level="B1")),
                        Unit.model_validate(_raw(id="es-a2-otra", order=2, prerequisites=["es-b1-x"]))])


def test_load_units_from_other_folder(tmp_path):
    folder = tmp_path / "it" / "units"
    folder.mkdir(parents=True)
    (folder / "u.yaml").write_text(yaml.safe_dump(_raw(id="it-a2-al-bar", language="it", variant="it-IT")),
                                   encoding="utf-8")
    assert [u.id for u in load_units("it", root=tmp_path)] == ["it-a2-al-bar"]
    assert load_units("fr", root=tmp_path) == []
    (folder / "bad.yaml").write_text(yaml.safe_dump(_raw()), encoding="utf-8")  # language es in folder it
    with pytest.raises(CurriculumError):
        load_units("it", root=tmp_path)


def test_next_units_follow_prerequisites_and_level():
    first = [u.id for u in next_units(UNITS, [])]
    assert "es-a2-en-el-bar" in first and "es-a2-ayer-en-el-taller" not in first
    after = [u.id for u in next_units(UNITS, ["es-a2-hoy-he-hecho"])]
    assert "es-a2-ayer-en-el-taller" in after and "es-a2-hoy-he-hecho" not in after
    # an A1 learner is not offered B1 units yet (morphosyntax §10: up to the next stage)
    assert all(u.level != "B1" for u in next_units(UNITS, ["es-a2-en-el-bar"], level="A1"))
    assert any(u.level == "B1" for u in next_units(UNITS, ["es-a2-en-el-bar"], level="A2"))


def test_units_for_error_category():
    assert "es-b1-buenos-deseos" in [u.id for u in units_for_category(UNITS, "mood")]


def test_slice2_units_ser_estar_and_tramites():
    """C.1 slice 2: ser/estar and the first relocation unit (personal data, address) are on the
    A2 path before the B1 unit; the relocation unit is linked to the 23.11 «Адрес» situation."""
    ids = [u.id for u in UNITS]
    assert ids.index("es-a2-como-esta") < ids.index("es-b1-buenos-deseos")
    assert ids.index("es-a2-tramites") < ids.index("es-b1-buenos-deseos")
    assert all(u.level == "A2" for u in UNITS[:ids.index("es-b1-buenos-deseos")])  # A2 before B1
    assert "es-a2-como-esta" in [u.id for u in units_for_category(UNITS, "ser_estar")]
    tramites = next(u for u in UNITS if u.id == "es-a2-tramites")
    assert "register" in tramites.error_categories
    assert any(s.startswith("23.11.2026") for s in tramites.situations.learner)
    # ser/estar opens after «En casa»; trámites only needs the bar unit (tú/usted)
    assert "es-a2-como-esta" not in [u.id for u in next_units(UNITS, ["es-a2-en-el-bar"])]
    assert "es-a2-como-esta" in [u.id for u in next_units(UNITS, ["es-a2-en-el-bar", "es-a2-en-casa"])]
    assert "es-a2-tramites" in [u.id for u in next_units(UNITS, ["es-a2-en-el-bar"])]


@pytest.fixture
def client():
    import main
    return TestClient(main.app)


def test_api_curriculum(client):
    r = client.get("/api/curriculum/es")
    assert r.status_code == 200
    body = r.json()
    assert body["units"][0]["id"] == "es-a2-en-el-bar"
    assert {"title_ru", "can_do", "grammar", "error_categories", "prerequisites"} <= set(body["units"][0])
    assert "es-a2-ayer-en-el-taller" not in body["next"]
    r = client.get("/api/curriculum/es", params={"done": "es-a2-hoy-he-hecho", "level": "A2"})
    assert "es-a2-ayer-en-el-taller" in r.json()["next"]
    assert client.get("/api/curriculum/xx").json()["units"] == []


def test_api_unit(client):
    r = client.get("/api/curriculum/es/units/es-a2-en-casa")
    assert r.status_code == 200
    assert r.json()["chunks"][0]["es"]
    assert client.get("/api/curriculum/es/units/es-a2-nada").status_code == 404


def test_c1_slice3_imperfecto_indefinido_unit():
    """C.1 slice 3: imperfecto vs indefinido (Notion 03.12 «Я выходил выбросить мусор»). Roman
    2026-12-07: order and level follow PCIC / textbooks / developmental stages → A2, after both
    pretérito units and before the subjunctive of wishes (B1). The RU round-trip trap («выходил» =
    he salido / fui) is its own grammar point; every point is diagnosable at A2 in the placement test."""
    from core.lesson_input import input_for, public
    from core.placement import bank
    ids = [u.id for u in UNITS]
    unit = next(u for u in UNITS if u.id == "es-a2-estaba-cuando")
    assert unit.level == "A2"
    assert ids.index("es-a2-ayer-en-el-taller") < ids.index("es-a2-estaba-cuando") < ids.index("es-b1-buenos-deseos")
    assert {g.id for g in unit.grammar} == {"imperfecto_fondo", "ida_y_vuelta", "imperfecto_habito"}
    assert unit.error_categories == ["tense_aspect"]
    assert any(s.startswith("03.12.2026") for s in unit.situations.learner)
    opened = [u.id for u in next_units(UNITS, ["es-a2-hoy-he-hecho", "es-a2-ayer-en-el-taller"], level="A2")]
    assert "es-a2-estaba-cuando" in opened
    assert "es-a2-estaba-cuando" not in [u.id for u in next_units(UNITS, ["es-a2-hoy-he-hecho"], level="A2")]
    linked = {i.grammar for i in bank("es").items if i.level == "A2"}
    assert {"imperfecto_fondo", "ida_y_vuelta", "imperfecto_habito"} <= linked
    # the rule card for a Russian speaker names the round-trip trap
    cards = public(input_for("es", unit.id), unit, {"native_language": "ru", "target_language": "es"})
    assert "сходил и вернулся" in json.dumps(cards, ensure_ascii=False)


def test_c1_slice4_aunque_unit():
    """C.1 slice 4: aunque + subjuntivo / indicativo (Notion 15.11 «even if it's 0 degrees»): B1, after
    the first subjunctive unit (needs the present subjunctive forms), every grammar point probed in
    the placement test, RU «даже если будет» shown on the rule card."""
    from core.lesson_input import input_for, public
    from core.placement import bank
    unit = next(u for u in UNITS if u.id == "es-b1-aunque")
    assert unit.level == "B1" and unit.prerequisites == ["es-b1-buenos-deseos"]
    assert {g.id for g in unit.grammar} == {"aunque_subjuntivo", "aunque_indicativo", "incluso_si"}
    assert any(s.startswith("15.11.2026") for s in unit.situations.learner)
    ids = [u.id for u in UNITS]
    assert ids.index("es-b1-buenos-deseos") < ids.index("es-b1-aunque")
    assert "es-b1-aunque" not in [u.id for u in next_units(UNITS, [], level="B1")]
    linked = {i.grammar for i in bank("es").items if i.level == "B1"}
    assert {"aunque_subjuntivo", "aunque_indicativo", "incluso_si"} <= linked
    cards = public(input_for("es", unit.id), unit, {"native_language": "ru", "target_language": "es"})
    assert "aunque haga" in json.dumps(cards, ensure_ascii=False)


def test_c1_slice5_object_pronouns_unit():
    """C.1 slice 5: object pronouns lo / la / le and fixed me lo chunks (Notion 23.11 «Адрес», 13.11
    «La percha», 13.11 «les dejé una mochila»): A2, before the subjunctive units; se lo (le → se) stays
    B1 as in the placement item; every grammar point probed at A2; the RU rule card names the dropped
    object («Беру!»)."""
    from core.lesson_input import input_for, public
    from core.placement import bank
    unit = next(u for u in UNITS if u.id == "es-a2-me-lo-llevo")
    assert unit.level == "A2" and set(unit.prerequisites) == {"es-a2-en-el-bar", "es-a2-ayer-en-el-taller"}
    assert {g.id for g in unit.grammar} == {"od_lo_la", "oi_le_les", "me_lo_chunk"}
    ids = [u.id for u in UNITS]
    assert ids.index("es-a2-ayer-en-el-taller") < ids.index("es-a2-me-lo-llevo") < ids.index("es-b1-buenos-deseos")
    assert [u.level for u in UNITS] == sorted((u.level for u in UNITS), key=["A1", "A2", "B1", "B2"].index)
    a2 = {i.grammar for i in bank("es").items if i.level == "A2"}
    assert {"od_lo_la", "oi_le_les", "me_lo_chunk"} <= a2
    se_lo = next(i for i in bank("es").items if i.id == "b1-se-lo")
    assert se_lo.level == "B1" and not se_lo.grammar  # le → se is not part of this A2 unit
    cards = public(input_for("es", unit.id), unit, {"native_language": "ru", "target_language": "es"})
    text = json.dumps(cards, ensure_ascii=False)
    assert "Беру!" in text and "la alfombra" in text


def test_c1_slice6_health_centre_unit():
    """C.1 slice 6: relocation unit «centro de salud» (roadmap 4.3 seed): A2, after the trámites and
    ¿cómo está? units, before the subjunctive units; every grammar point probed at A2; rule cards
    by repertoire (RU bridge «у меня болит», EN contrast «my head hurts»)."""
    from core.lesson_input import input_for, public
    from core.placement import COVER_MAX, bank
    unit = next(u for u in UNITS if u.id == "es-a2-centro-de-salud")
    assert unit.level == "A2" and set(unit.prerequisites) == {"es-a2-tramites", "es-a2-como-esta"}
    assert {g.id for g in unit.grammar} == {"me_duele", "tengo_estoy", "desde_hace"}
    ids = [u.id for u in UNITS]
    assert ids.index("es-a2-tramites") < ids.index("es-a2-centro-de-salud") < ids.index("es-b1-buenos-deseos")
    assert [u.level for u in UNITS] == sorted((u.level for u in UNITS), key=["A1", "A2", "B1", "B2"].index)
    assert COVER_MAX == 9  # Roman 2026-12-10: from the 10th unit of a level the test samples units
    a2 = {i.grammar for i in bank("es").items if i.level == "A2"}
    assert {"me_duele", "tengo_estoy", "desde_hace"} <= a2
    text = json.dumps(public(input_for("es", unit.id), unit,
                             {"native_language": "ru", "target_language": "es",
                              "languages": [{"code": "ru", "level": "L1"}, {"code": "en", "level": "C1"}]}),
                      ensure_ascii=False)
    assert "у меня болит" in text and "my head" in text


def test_c1_slice7_directions_unit():
    """C.1 slice 7: «¿Cómo llego a la estación?» (Notion 11.12 «прямо», «обратно»; roadmap 4.3 seed
    tickets): A2, last A2 unit before the subjunctive units; A2 now has more units than COVER_MAX,
    so the placement test samples them (Roman 2026-12-10); rule cards by repertoire."""
    from core.lesson_input import input_for, public
    from core.placement import COVER_MAX, bank
    unit = next(u for u in UNITS if u.id == "es-a2-como-llego")
    assert unit.level == "A2" and unit.prerequisites == ["es-a2-en-el-bar"]
    assert {g.id for g in unit.grammar} == {"imperativo_indicaciones", "recto_derecha", "volver_devolver"}
    ids = [u.id for u in UNITS]
    assert ids.index("es-a2-centro-de-salud") < ids.index("es-a2-como-llego") < ids.index("es-b1-buenos-deseos")
    assert sum(u.level == "A2" for u in UNITS) > COVER_MAX
    a2 = {i.grammar for i in bank("es").items if i.level == "A2"}
    assert {"imperativo_indicaciones", "recto_derecha", "volver_devolver"} <= a2
    text = json.dumps(public(input_for("es", unit.id), unit,
                             {"native_language": "ru", "target_language": "es",
                              "languages": [{"code": "ru", "level": "L1"}, {"code": "en", "level": "C1"},
                                            {"code": "it", "level": "A1"}]}),
                      ensure_ascii=False)
    assert "justo" in text and "return" in text and "dritto" in text


def test_c1_slice8_renting_unit():
    """C.1 slice 8: «Busco piso» (Notion 06.11 calefacción incluida, 22.11 reformado, 11.12 comparar;
    roadmap 4.3 seed renting): A2, last A2 unit before the subjunctive units; every grammar point is
    diagnosable in placement; rule cards by repertoire (RU hay/está, EN more than, IT più di)."""
    from core.lesson_input import input_for, public
    from core.placement import bank
    unit = next(u for u in UNITS if u.id == "es-a2-busco-piso")
    assert unit.level == "A2" and unit.prerequisites == ["es-a2-en-casa", "es-a2-tramites"]
    assert {g.id for g in unit.grammar} == {"hay_esta", "comparar", "hay_que_tener_que"}
    ids = [u.id for u in UNITS]
    assert ids.index("es-a2-como-llego") < ids.index("es-a2-busco-piso") < ids.index("es-b1-buenos-deseos")
    assert any(s.startswith("06.11.2026") for s in unit.situations.learner)
    a2 = {i.grammar for i in bank("es").items if i.level == "A2"}
    assert {"hay_esta", "comparar", "hay_que_tener_que"} <= a2
    text = json.dumps(public(input_for("es", unit.id), unit,
                             {"native_language": "ru", "target_language": "es",
                              "languages": [{"code": "ru", "level": "L1"}, {"code": "en", "level": "C1"},
                                            {"code": "it", "level": "A1"}]}),
                      ensure_ascii=False)
    assert "hay el metro" in text and "más de 700" in text and "più grande di" in text
    # a learner without Italian gets no Italian card
    ru_only = json.dumps(public(input_for("es", unit.id), unit,
                                {"native_language": "ru", "target_language": "es",
                                 "languages": [{"code": "ru", "level": "L1"}]}), ensure_ascii=False)
    assert "più" not in ru_only


def test_c1_slice9_secretariat_unit():
    """C.1 slice 9: «En la secretaría» (roadmap 4.3 seed university secretariat; Notion-linked 05.12
    classes, 31.10 bus request): B1 right after buenos-deseos (same que + subjuntivo mechanism),
    before aunque; every grammar point diagnosable in placement; rule cards by repertoire."""
    from core.lesson_input import input_for, public
    from core.placement import bank
    unit = next(u for u in UNITS if u.id == "es-b1-secretaria")
    assert unit.level == "B1" and unit.prerequisites == ["es-a2-tramites", "es-b1-buenos-deseos"]
    assert {g.id for g in unit.grammar} == {"podria_cortesia", "necesito_que", "plazos"}
    ids = [u.id for u in UNITS]
    assert ids.index("es-b1-buenos-deseos") < ids.index("es-b1-secretaria") < ids.index("es-b1-aunque")
    assert ids[-1] == "es-b1-aunque"
    b1 = {i.grammar for i in bank("es").items if i.level == "B1"}
    assert {"podria_cortesia", "necesito_que", "plazos"} <= b1
    full = {"native_language": "ru", "target_language": "es",
            "languages": [{"code": "ru", "level": "L1"}, {"code": "en", "level": "C1"}, {"code": "it", "level": "A1"}]}
    text = json.dumps(public(input_for("es", unit.id), unit, full), ensure_ascii=False)
    assert "a través de" in text and "need you to" in text and "Potrebbe" in text
    ru_only = json.dumps(public(input_for("es", unit.id), unit,
                                {"native_language": "ru", "target_language": "es",
                                 "languages": [{"code": "ru", "level": "L1"}]}), ensure_ascii=False)
    assert "Potrebbe" not in ru_only and "need you to" not in ru_only


def test_c1_slice10_phone_shop_unit():
    """C.1 slice 10: «En la tienda de móviles» (roadmap 4.3 seed phone / SIM shop): last A2 unit,
    before the B1 units; every grammar point diagnosable in placement; rule cards by repertoire."""
    from core.lesson_input import input_for, public
    from core.placement import bank
    unit = next(u for u in UNITS if u.id == "es-a2-tienda-movil")
    assert unit.level == "A2" and unit.prerequisites == ["es-a2-tramites", "es-a2-centro-de-salud"]
    assert {g.id for g in unit.grammar} == {"funcionar", "se_impersonal", "precio_al_mes"}
    ids = [u.id for u in UNITS]
    assert ids.index("es-a2-busco-piso") < ids.index("es-a2-tienda-movil") < ids.index("es-b1-buenos-deseos")
    assert [u.order for u in UNITS] == sorted(u.order for u in UNITS)
    a2 = {i.grammar for i in bank("es").items if i.level == "A2"}
    assert {"funcionar", "se_impersonal", "precio_al_mes"} <= a2
    full = {"native_language": "ru", "target_language": "es",
            "languages": [{"code": "ru", "level": "L1"}, {"code": "en", "level": "C1"}, {"code": "it", "level": "A1"}]}
    text = json.dumps(public(input_for("es", unit.id), unit, full), ensure_ascii=False)
    assert "работает" in text and "phone doesn" in text and "Si può" in text
    ru_only = json.dumps(public(input_for("es", unit.id), unit,
                                {"native_language": "ru", "target_language": "es",
                                 "languages": [{"code": "ru", "level": "L1"}]}), ensure_ascii=False)
    assert "Si può" not in ru_only and "phone doesn" not in ru_only
