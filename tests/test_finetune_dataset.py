"""Roadmap L.8 (a): dataset builder for a small on-device correction model."""
import json
import re

import pytest

from core.feedback import ERROR_CATEGORIES, normalize_correction
from finetune import dataset
from finetune.injectors import INJECTORS, inject

_BY_ID = {i.id: i for i in INJECTORS}


@pytest.fixture(scope="module")
def rows():
    return dataset.build(dataset.curriculum_sentences(), dataset.heldout_keys())


def test_every_injector_uses_a_known_category_and_rule():
    for inj in INJECTORS:
        assert inj.category in ERROR_CATEGORIES
        assert inj.rule_id is None or inj.rule_id in dataset.RULES, inj.id
        if inj.rule_id is None:
            assert all(inj.note), inj.id
    assert len({i.id for i in INJECTORS}) == len(INJECTORS)


@pytest.mark.parametrize("inj_id, right, wrong", [
    ("ru-article-after-prep", "Busco piso cerca de la universidad.", "Busco piso cerca de universidad."),
    ("ru-article-after-prep", "Vuelvo al piso a las ocho.", "Vuelvo a piso a las ocho."),
    ("ru-gender-ma", "Tengo un problema con el sistema.", "Tengo una problema con el sistema."),
    ("ru-gender-la-el", "¿Pones la calefacción?", "¿Pones el calefacción?"),
    ("ru-estar-ser", "Estoy muy cansado.", "Soy muy cansado."),
    ("ru-miedo-de", "Tengo miedo de los perros grandes.", "Tengo miedo los perros grandes."),
    ("ru-hablar-bajo", "Habla más bajo, que está durmiendo.", "Habla más silencioso, que está durmiendo."),
    ("en-cola-linea", "¿Estás en la cola?", "¿Estás en la línea?"),
    ("en-mas-que-number", "No quiero pagar más de 700 euros.", "No quiero pagar más que 700 euros."),
    ("it-mas-que-de", "Este piso es más grande que el otro.", "Este piso es más grande del otro."),
    ("any-accent", "¿Me pones un café?", "¿Me pones un cafe?"),
    ("any-inverted-question", "¿Me pones un café?", "Me pones un café?"),
    ("any-adj-agreement", "La semana pasada fui a Bilbao.", "La semana pasado fui a Bilbao."),
])
def test_injector_makes_one_learner_like_error(inj_id, right, wrong):
    assert inject(_BY_ID[inj_id], right) == wrong


def test_injector_without_its_pattern_returns_none():
    assert inject(_BY_ID["ru-miedo-de"], "Hola, ¿qué tal?") is None
    assert inject(_BY_ID["ru-estar-ser"], "¿Ya está lista?") is None   # ser listo = clever: not this error


def test_eval_cases_are_held_out(rows):
    heldout = dataset.heldout_keys()
    assert "habla mas silencioso que el bebe esta durmiendo" in heldout   # Notion 27.12 case
    for r in rows:
        assert dataset._key(r["original"]) not in heldout
        assert dataset._key(r["acceptable"][0]) not in heldout


def test_split_is_by_sentence(rows):
    split_of = {}
    for r in rows:
        assert split_of.setdefault(r["acceptable"][0], r["split"]) == r["split"]
    assert {"train", "dev"} == set(split_of.values())


def test_rows_follow_the_correction_contract(rows):
    errors = [r for r in rows if r["correction"]]
    assert errors and len(rows) - len(errors) >= len(errors) * 0.5   # clean examples against false positives
    for r in errors[:300]:
        c = r["correction"]
        assert c["original"] and c["corrected"] and c["original"] != c["corrected"]
        assert c["original"] in r["original"] and c["corrected"] in r["acceptable"][0]
        assert c["explanation"]
        norm = normalize_correction(c)
        assert norm["error_category"] == c["error_category"] and norm["is_transfer"] == c["is_transfer"]


def test_transfer_errors_cover_three_languages_and_roman(rows):
    sources = {r["correction"]["transfer_source"] for r in rows if r["correction"]}
    assert {"ru", "en", "it", None} <= sources
    # an English calque is also written for Roman (RU L1 who knows English), explained in Russian
    roman = [r for r in rows if r["injector"].startswith("en-") and r["native_language"] == "ru"]
    assert roman and all(r["correction"]["transfer_source"] == "en" for r in roman)
    assert all(re.search("[а-я]", r["correction"]["explanation"]) for r in roman)


def test_no_contradicting_labels_for_one_learner(rows):
    seen = {}
    for r in rows:
        key = (r["original"], r["native_language"])
        assert key not in seen, r["original"]
        seen[key] = r


def test_chat_export_is_valid_json(rows):
    ex = dataset.to_chat(next(r for r in rows if r["correction"]))
    assert [m["role"] for m in ex["messages"]] == ["system", "user", "assistant"]
    assert "CORRECTION" in ex["messages"][0]["content"]
    assert json.loads(ex["messages"][2]["content"])["correction"]["error_category"]
    assert json.loads(ex["messages"][1]["content"])["message"]


def test_cli_writes_jsonl_and_stats(tmp_path, capsys):
    out = tmp_path / "es.jsonl"
    assert dataset.main(["--out", str(out)]) == 0
    lines = out.read_text(encoding="utf-8").splitlines()
    assert lines and json.loads(lines[0])["id"] == "ft-00000"
    printed = capsys.readouterr().out
    assert "| Category |" in printed and "not checked yet" in printed
