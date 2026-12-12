"""Spanish GECToR pre-check (core/checkers/gector.py). No model files, no onnxruntime:
fake taggers / a fake ONNX session stand in for the model."""
import json
from types import SimpleNamespace

import numpy as np

from core.checkers import gector as g
from eval import hybrid
from eval import run as runner


def test_edits():
    verbs = g.load_verbs(["son_es:P3P_P3S", "bad line", "tiene_tienen:P3S_P3P"])
    assert verbs == {"son_P3P_P3S": "es", "tiene_P3S_P3P": "tienen"}
    assert g.apply_edit("son", "$TRANSFORM_VERB_P3P_P3S", verbs) == "es"
    assert g.apply_edit("bonito", "$TRANSFORM_SUF_o_a", verbs) == "bonita"
    assert g.apply_edit("casa", "$TRANSFORM_SUF__s", verbs) == "casas"
    assert g.apply_edit("casa", "$TRANSFORM_SUF_o_a", verbs) == "casa"        # suffix not there
    assert g.apply_edit("esta", "$TRANSFORM_DIA_1á", verbs) == "está"
    assert g.apply_edit("Esta", "$TRANSFORM_DIA_1É", verbs) == "Ésta"
    assert g.apply_edit("cancion", "$TRANSFORM_DIA_1ó", verbs) == "canción"
    assert g.apply_edit("xyz", "$TRANSFORM_DIA_1á", verbs) == "xyz"            # bad item → unchanged
    assert g.apply_edit("objetos", "$REPLACE_cosas", verbs) == "cosas"
    assert g.apply_edit("perdón", "$DELETE", verbs) == ""
    assert g.apply_edit("$START", "$APPEND_¿", verbs) == "$START ¿"
    assert g.apply_edit("$START", "$DELETE", verbs) == "$START"
    assert g.apply_edit("vitoria", "$TRANSFORM_CASE_CAPITAL", verbs) == "Vitoria"
    assert g.apply_edit("x", "@@UNKNOWN@@", verbs) == "x"


def table_tagger(table):
    """Labels per (sentence, word) from a dict: {"words joined": [labels for $START + words]}."""
    calls = []

    def tag(ws):
        calls.append(list(ws))
        return table.get(" ".join(ws), ["$KEEP"] * (len(ws) + 1))
    tag.calls = calls
    return tag


def test_two_passes_and_stop():
    tag = table_tagger({
        "La casa son muy bonito": ["$KEEP", "$KEEP", "$KEEP", "$TRANSFORM_VERB_P3P_P3S", "$KEEP", "$KEEP"],
        "La casa es muy bonito": ["$KEEP", "$KEEP", "$KEEP", "$KEEP", "$KEEP", "$TRANSFORM_SUF_o_a"],
    })
    new, used = g.correct_words("La casa son muy bonito".split(), tag, {"son_P3P_P3S": "es"})
    assert new == "La casa es muy bonita".split()
    assert used == ["$TRANSFORM_VERB_P3P_P3S", "$TRANSFORM_SUF_o_a"]
    assert len(tag.calls) == 3          # third pass changes nothing → stop


def test_correction_contract_and_spans():
    text = "La casa son muy bonito"
    corr = g.to_correction(text, "La casa es muy bonita".split(), ["$TRANSFORM_VERB_P3P_P3S"])
    assert corr["corrected"] == "La casa es muy bonita"
    assert corr["original"] == text and corr["cf_type"] == "explicit" and not corr["is_transfer"]
    assert corr["error_category"] == "agreement"          # son → es is person, not ser / estar
    swap = g.to_correction("Soy cansado", ["Estoy", "cansado"], ["$REPLACE_Estoy"])
    assert swap["error_category"] == "ser_estar"
    assert "GECToR" in corr["explanation"]
    assert g.to_correction(text, text.split(), []) is None


def test_insert_question_mark_and_delete_word():
    assert g.to_correction("Dónde está la parada?", ["¿", "Dónde", "está", "la", "parada", "?"],
                           ["$APPEND_¿"])["corrected"] == "¿Dónde está la parada?"
    deleted = g.to_correction("Perdón, podéis pasar", ["podéis", "pasar"], ["$DELETE"])
    assert deleted["corrected"] == "podéis pasar"
    accent = g.to_correction("No esta aqui", ["No", "está", "aquí"], ["$TRANSFORM_DIA_1á"])
    assert accent["corrected"] == "No está aquí" and accent["error_category"] == "spelling_accent"
    lexical = g.to_correction("Solo tenéis dos objetos", ["Solo", "tenéis", "dos", "cosas"], ["$REPLACE_cosas"])
    assert lexical["error_category"] == "lexical"


def test_checker_strips_terminator_and_skips_other_languages():
    tag = table_tagger({"No esta aqui": ["$KEEP", "$KEEP", "$TRANSFORM_DIA_1á", "$TRANSFORM_DIA_1í"]})
    chk = g.GectorChecker(tagger=tag, verbs={}, strip_terminator=True)
    assert chk.is_configured()
    corr = chk.check("No esta aqui.", target="es-ES", mother_tongue="ru")
    assert corr["original"] == "No esta aqui." and corr["corrected"] == "No está aquí."
    assert chk.check("I am here.", target="en") is None
    assert chk.check("Todo bien.") is None          # all $KEEP


def test_not_configured_without_model_files(tmp_path):
    assert not g.GectorChecker(tmp_path).is_configured()


# ---------------------------------------------------------------- ONNX tagger with fakes

LABELS = ["$KEEP", "$DELETE", "@@UNKNOWN@@", "$TRANSFORM_VERB_P3P_P3S", "$TRANSFORM_SUF_o_a"]


def model_files(tmp_path, min_error_prob=0.5):
    (tmp_path / "config.json").write_text(json.dumps({
        "id2label": {str(i): lb for i, lb in enumerate(LABELS)}, "d_id2label": {"0": "$CORRECT", "1": "$INCORRECT"},
        "keep_label": "$KEEP", "incorrect_label": "$INCORRECT", "defaults": {"min_error_prob": 0.0}}))
    (tmp_path / "gector-meta.json").write_text(json.dumps({"defaults": {"min_error_prob": min_error_prob,
                                                                        "keep_confidence": 0.0}}))
    return tmp_path


class FakeTokenizer:
    """[CLS] w1 w2a w2b ... [SEP]: the second word is split into two sub-tokens."""

    def encode(self, ws, is_pretokenized=True):
        word_ids = [None]
        for i, _ in enumerate(ws):
            word_ids += [i] * (2 if i == 1 else 1)
        word_ids.append(None)
        return SimpleNamespace(ids=list(range(len(word_ids))), word_ids=word_ids)


class FakeSession:
    def __init__(self, rows, wrong):
        self.rows, self.wrong = rows, wrong

    def run(self, names, feeds):
        t = feeds["input_ids"].shape[1]
        assert feeds["input_ids"].dtype == np.int64 and feeds["attention_mask"].shape == (1, t)
        logits = np.full((1, t, len(LABELS)), -5.0)
        logits[0, :, 0] = 5.0
        for tok, label in self.rows.items():
            logits[0, tok] = -5.0
            logits[0, tok, LABELS.index(label)] = 5.0
        d = np.zeros((1, t, 2))
        d[0, :, 0] = 5.0
        for tok in self.wrong:
            d[0, tok] = [-5.0, 5.0]
        return logits, d


def test_onnx_tagger_first_subtoken_and_thresholds(tmp_path):
    files = model_files(tmp_path)
    # words: La casa son → tokens: 0 [CLS], 1 La, 2-3 casa, 4 son, 5 [SEP]
    tagger = g.OnnxTagger(files, session=FakeSession({3: "$DELETE", 4: "$TRANSFORM_VERB_P3P_P3S"}, [4]),
                          tokenizer=FakeTokenizer())
    assert tagger.min_error_prob == 0.5                       # meta overrides config
    assert tagger(["La", "casa", "son"]) == ["$KEEP", "$KEEP", "$KEEP", "$TRANSFORM_VERB_P3P_P3S"]
    # second sub-token of "casa" (token 3) is ignored; no word "incorrect" → whole sentence kept
    calm = g.OnnxTagger(files, session=FakeSession({4: "$TRANSFORM_VERB_P3P_P3S"}, []), tokenizer=FakeTokenizer())
    assert calm(["La", "casa", "son"]) == ["$KEEP"] * 4


def test_checker_end_to_end_with_fake_model(tmp_path):
    files = model_files(tmp_path)
    (files / "verb-form-vocab.txt").write_text("son_es:P3P_P3S\n", encoding="utf-8")
    (files / "language-rules.json").write_text(json.dumps({"stripTrailingTerminator": True}))
    tagger = g.OnnxTagger(files, session=FakeSession({4: "$TRANSFORM_VERB_P3P_P3S"}, [4]), tokenizer=FakeTokenizer())
    calls = {"n": 0}

    def once(ws):          # the fake model would tag "son" forever; later passes see "es"
        calls["n"] += 1
        return tagger(ws) if calls["n"] == 1 else ["$KEEP"] * (len(ws) + 1)
    chk = g.GectorChecker(files, tagger=once)
    assert chk.check("La casa son.")["corrected"] == "La casa es."


# ---------------------------------------------------------------- eval wiring

CASE = {"id": "acc", "original": "No esta aqui.", "acceptable": ["No está aquí."],
        "error_categories": ["spelling_accent"], "is_transfer": False}


def test_eval_scores_gector_as_its_own_provider():
    chk = g.GectorChecker(tagger=table_tagger({"No esta aqui": ["$KEEP", "$KEEP", "$TRANSFORM_DIA_1á",
                                                                "$TRANSFORM_DIA_1í"]}),
                          verbs={}, strip_terminator=True)
    report = runner.run([CASE], runner.CheckerProvider(chk), retry_delay=0)
    s = report["summary"]
    assert s["detection_rate"] == s["category_recall"] == s["text_match_rate"] == 1.0
    assert "gector" in runner.CHECKERS and runner.make_provider("gector", None).name == "gector"


def test_main_refuses_gector_without_files(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("GECTOR_MODEL_DIR", str(tmp_path))
    assert runner.main(["--provider", "gector", "--out", str(tmp_path)]) == 2
    assert "core.checkers.gector --download" in capsys.readouterr().err


def test_hybrid_table_uses_the_named_checker():
    cases = {CASE["id"]: CASE}
    llm = {"meta": {"date": "2026-12-13", "provider": "ollama", "model": "m", "profile": None},
           "summary": runner.aggregate([runner.score_case(CASE, None)]),
           "cases": [{"id": "acc", "correction": None}]}
    fix = {"original": "No esta aqui.", "corrected": "No está aquí.", "error_category": "spelling_accent"}
    gec = {"meta": {"date": "2026-12-13", "provider": "gector", "model": "bert-es"},
           "summary": runner.aggregate([runner.score_case(CASE, fix)]),
           "cases": [{"id": "acc", "correction": fix}]}
    md = hybrid.hybrid_table([llm, gec], cases, "gector")
    assert "# LLM + GECToR 2026-12-13" in md and "| ollama/m | none | 1 | 0% → 100%" in md
    assert "No LanguageTool report" in hybrid.hybrid_table([llm, gec], cases)
