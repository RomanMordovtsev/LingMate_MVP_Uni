"""«Influence of X» only with evidence; vocab never shown as raw JSON (docs/feedback/2026-12-05 §1–2)."""
import json

from core.feedback import normalize_vocab
from core.llm_service import LLMService
from core.pedagogy.transfer_check import NOUN_GENDER, verify_transfer
from tests.test_feedback import FlakyProvider, _svc
from tests.test_transfer_maps import ROMAN, RU_ONLY, _corr


def test_same_gender_in_russian_is_not_russian_transfer():
    r = verify_transfer(_corr("El matematica", "La matemática", "gender", "ru"), ROMAN)
    assert r["is_transfer"] is False and r["transfer_source"] is None
    assert r["transfer_check"] == {"status": "rejected", "basis": "gender", "claimed": "ru",
                                   "noun": "matematica", "reason": "same_gender"}
    assert verify_transfer(_corr("Vivo en el calle Mayor", "Vivo en la calle Mayor", "gender", "ru"),
                           ROMAN)["is_transfer"] is False


def test_different_gender_is_confirmed_and_english_never_explains_gender():
    r = verify_transfer(_corr("El leche está fría", "La leche está fría", "gender", "ru"), ROMAN)
    assert r["transfer_source"] == "ru" and r["transfer_check"]["basis"] == "gender"
    # model blamed English (no grammatical gender) → re-attributed to the language that differs
    r = verify_transfer(_corr("la problema", "el problema", "gender", "en"), ROMAN)
    assert r["transfer_source"] == "ru"
    # «calefacción»: Russian отопление is neuter → Russian transfer plausible
    assert verify_transfer(_corr("El calefacción", "La calefacción", "gender", "ru"), ROMAN)["is_transfer"]


def test_word_order_shared_with_russian_goes_to_russian_not_english():
    r = verify_transfer(_corr("cosas que son absolutamente no interesantes",
                              "cosas que no son nada interesantes", "word_order", "en"), ROMAN)
    assert r["transfer_source"] == "ru" and r["transfer_check"]["rule_id"] == "ru_es.absolutamente_no"
    # no rule in any map → no source at all (a developmental question-order error)
    r = verify_transfer(_corr("¿Dónde la parada está?", "¿Dónde está la parada?", "word_order", "en"), ROMAN)
    assert r["is_transfer"] is False and r["transfer_check"]["reason"] == "no_rule"


def test_map_confirms_and_lexical_without_rule_is_unverified():
    r = verify_transfer(_corr("la línea", "la cola", "lexical", "en"), ROMAN)
    assert r["transfer_check"]["status"] == "confirmed" and r["transfer_source"] == "en"
    r = verify_transfer(_corr("aplicar al trabajo", "solicitar el trabajo", "lexical", "en"), ROMAN)
    assert r["transfer_check"]["status"] == "unverified" and r["transfer_source"] == "en"
    # a language the learner does not know (profile says so) cannot be the source
    r = verify_transfer(_corr("aplicar al trabajo", "solicitar el trabajo", "lexical", "de"), ROMAN)
    assert r["is_transfer"] is False and r["transfer_check"]["reason"] == "unknown_language"
    # no language profile yet: the claim is checked against the maps, not rejected outright
    assert verify_transfer(_corr("la línea", "la cola", "lexical", "en"), RU_ONLY)["transfer_source"] == "en"


def test_untouched_when_no_transfer_claimed():
    c = _corr("Quiero un cafe", "Quiero un café", "spelling_accent")
    assert verify_transfer(c, ROMAN) is c and "transfer_check" not in c


def test_gender_table_is_consistent():
    for noun, g in NOUN_GENDER.items():
        assert set(g) == {"es", "ru", "it"} and g["es"] in "mf", noun
        assert all(v in ("m", "f", "n") for v in g.values()), noun


def test_service_removes_unfounded_flag_end_to_end():
    svc = _svc(FlakyProvider([], {"reply": "Vale.", "vocab": [], "encouragement": "",
                                  "correction": {"original": "El matematica", "corrected": "La matemática",
                                                 "error_category": "gender", "is_transfer": True,
                                                 "transfer_source": "ru", "explanation": "matemática — ж. р."}}))
    r = svc.free_talk(settings=ROMAN, progress={}, history=[], message="El matematica es difícil")
    assert r["correction"]["is_transfer"] is False and r["correction"]["transfer_source"] is None
    assert r["correction"]["transfer_check"]["status"] == "rejected"


def test_contract_says_transfer_needs_a_real_difference():
    from core.feedback import correction_contract
    text = correction_contract(ROMAN)
    assert "ONLY when that language really works differently" in text and "el matemática" in text


def test_vocab_json_strings_become_readable():
    raw = ['{"term":"asignatura","translation":"предмет (в учебе)"}',
           '{"term":"aburrido","translation":"скучный"}']
    assert normalize_vocab(raw) == ["asignatura — предмет (в учебе)", "aburrido — скучный"]
    # several objects in one string, as in Roman's screenshot
    one = '{"term":"asignatura","translation":"предмет"}, {"term":"aburrido","translation":"скучный"}'
    assert normalize_vocab([one]) == ["asignatura — предмет", "aburrido — скучный"]
    assert normalize_vocab(one) == ["asignatura — предмет", "aburrido — скучный"]


def test_vocab_plain_objects_and_junk():
    assert normalize_vocab(["cansado", "clases", "intenso"]) == ["cansado", "clases", "intenso"]
    assert normalize_vocab([{"word": "la cola"}, {"translation": "без термина"}, None, "", "La Cola"]) == ["la cola"]
    assert normalize_vocab(None) == [] and normalize_vocab(42) == []
    assert normalize_vocab("{broken json") == ["{broken json"]
    assert len(normalize_vocab([f"w{i}" for i in range(20)])) == 6


def test_service_normalises_vocab():
    svc = _svc(FlakyProvider([], {"reply": "Vale.", "correction": None, "encouragement": "",
                                  "vocab": ['{"term":"asignatura","translation":"предмет"}']}))
    r = svc.free_talk(settings=ROMAN, progress={}, history=[], message="Hola")
    assert r["vocab"] == ["asignatura — предмет"]
    json.dumps(r)  # API-serialisable
    assert isinstance(svc, LLMService)
