"""Roadmap L.8 (a) slice 2: COWS-L2H importer (real learner errors). A tiny CSV in the corpus'
format stands in for the clone, so the test needs no network and no corpus."""
import csv

import pytest

from core.feedback import ERROR_CATEGORIES, normalize_correction
from finetune import cows_l2h, dataset

FIELDS = ["", "id", "prompt", "quarter", "course", "age", "gender", "l1 language", "essay", "corrected1"]


def _write(tmp_path, essays):
    (tmp_path / "csv").mkdir()
    with (tmp_path / "csv" / "famous.F17.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for n, (course, l1, essay, corrected) in enumerate(essays):
            w.writerow({"": n, "id": 1000 + n, "prompt": "famous", "quarter": "F17", "course": course,
                        "age": "19", "gender": "Female", "l1 language": l1, "essay": essay, "corrected1": corrected})
    return tmp_path


ESSAY = ("Mi mama es muy simpática. Ella es en Madrid ahora. Tengo una hijo pequeño. "
         "La casa es muy bonito. Voy a la playa con mi familia. Pienso en la universidad cada día. "
         "Ella vive en *CITY* con su perro. Mi hermano es simpatico pero es en casa. "
         "Me gusta mucho hablar con ella todos los días por la noche.")
CORRECTED = ("Mi mamá es muy simpática. Está en Madrid ahora. Tengo un hijo pequeño. "
             "La casa es muy bonita. Voy a la playa con mi familia. Pienso en la universidad todos los días. "
             "Ella vive en *CITY* con su perro. Mi hermano es simpático pero está en casa. "
             "Me gusta mucho hablar con ella todas las noches.")


@pytest.mark.parametrize("wrong, right, category", [
    (["mama"], ["mamá"], "spelling_accent"),
    (["es"], ["está"], "ser_estar"),
    (["Soy"], ["Estoy"], "ser_estar"),
    (["una"], ["un"], "gender"),
    (["el"], ["un"], "article"),
    (["la"], [], "article"),
    (["bonito"], ["bonita"], "agreement"),
    (["en"], ["con"], "preposition"),
    ([], ["a"], "preposition"),
    (["se"], ["le"], "clitic"),
    (["comenzaba"], ["comenzó"], "tense_aspect"),
    (["me"], ["le"], None),             # who is meant changed: content, not an error
    (["gana"], ["ganó"], None),         # tense, not agreement
    (["viajaría"], ["viajaré"], None),  # conditional → future: not past aspect
    (["Ella", "es"], ["Es"], None),     # dropped subject pronoun: style
    (["casa"], ["piso"], None),         # word choice may be style
    (["Ella"], ["ella"], None),         # case only
])
def test_classify(wrong, right, category):
    assert cows_l2h.classify(wrong, right) == category


def test_alignment_skips_rewritten_and_merged_sentences():
    src = ["Hola, me llamo Ana.", "Es un día muy bonito y hace sol.", "Me gusta.", "Adiós a todos."]
    tgt = ["Hola, me llamo Ana.", "Hoy el tiempo es excelente.", "Me gusta.", "Adiós a todos."]
    assert cows_l2h.align(src, tgt) == [(src[0], tgt[0]), (src[2], tgt[2]), (src[3], tgt[3])]


def test_build_keeps_only_single_classified_edits(tmp_path):
    root = _write(tmp_path, [("SPA 2", "English", ESSAY, CORRECTED),
                             ("SPA 31", "Spanish", ESSAY, CORRECTED),       # heritage: skipped
                             ("SPA 3", "Korean", ESSAY, CORRECTED)])        # L1 not English: skipped
    rows, counts = cows_l2h.build(cows_l2h.load_essays(root), heldout=set())
    errors = {r["correction"]["original"]: r for r in rows if r["correction"]}
    assert set(errors) == {"mama", "una", "bonito"}
    assert errors["mama"]["correction"]["corrected"] == "mamá"
    assert errors["una"]["error_categories"] == ["gender"]
    assert counts["essays used"] == 1 and counts["essays skipped: not L2 or L1 not English"] == 2
    assert counts["dropped: anonymised placeholder"] == 1
    # Ella es → Está (dropped pronoun), cada día → todos los días, todos los días por la noche → todas las noches
    assert counts["dropped: edit not classified (style, word choice, pronoun …)"] == 3
    assert counts["dropped: more than one edit"] == 1                                    # simpatico … es en casa
    clean = [r for r in rows if r["correction"] is None]
    assert [r["original"] for r in clean] == ["Voy a la playa con mi familia."]      # never more clean than errors
    assert all(r["original"] in ESSAY for r in clean)
    for r in rows:
        assert r["source"].startswith("cows-l2h:famous.F17#1000.s")
        assert set(r) >= {"native_language", "known", "split", "acceptable", "situation"}
        assert "age" not in r and "gender" not in r
        if r["correction"]:
            assert r["correction"]["error_category"] in ERROR_CATEGORIES
            assert r["correction"]["is_transfer"] is False
            norm = normalize_correction(r["correction"])
            assert norm and norm["error_category"] == r["correction"]["error_category"]
            assert r["correction"]["explanation"] == cows_l2h.EXPLANATIONS[r["error_categories"][0]][
                0 if r["native_language"] == "ru" else 1]
    assert len({r["split"] for r in rows}) == 1          # split by essay: one essay never on both sides


def test_eval_cases_are_held_out(tmp_path):
    root = _write(tmp_path, [("SPA 2", "English", ESSAY, CORRECTED)])
    held = {cows_l2h._key("Tengo un hijo pequeño.")}
    rows, counts = cows_l2h.build(cows_l2h.load_essays(root), heldout=held)
    assert counts["dropped: eval case"] == 1
    assert all("hijo" not in r["original"] for r in rows)


def test_cli_merges_corpus_rows_and_marks_the_source_used(tmp_path, capsys):
    root = _write(tmp_path, [("SPA 2", "English", ESSAY, CORRECTED)])
    out = tmp_path / "out.jsonl"
    assert dataset.main(["--cows", str(root), "--out", str(out)]) == 0
    report = capsys.readouterr().out
    assert "COWS-L2H: what the rules could use" in report
    assert "| COWS-L2H (UC Davis, essays + corrections + error tags) | Apache-2.0" in report
    assert report.split("COWS-L2H (UC Davis")[1].split("\n")[0].rstrip().endswith("| yes |")
    lines = out.read_text(encoding="utf-8").splitlines()
    ids = [line.split('"id": "')[1].split('"')[0] for line in lines]
    assert len(ids) == len(set(ids))
    assert sum('"injector": "cows-l2h"' in line for line in lines) == 4


def test_cli_without_a_clone_explains(tmp_path, capsys):
    assert dataset.main(["--cows", str(tmp_path)]) == 2
    assert "ucdaviscl/cowsl2h" in capsys.readouterr().err
