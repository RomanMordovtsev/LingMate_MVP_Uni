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


def test_lexical_needs_a_map_rule_or_a_copied_form():
    r = verify_transfer(_corr("la línea", "la cola", "lexical", "en"), ROMAN)
    assert r["transfer_check"]["status"] == "confirmed" and r["transfer_source"] == "en"
    # not in the map: confirmed only when the learner's word has the form of the named source word
    c = dict(_corr("asistir a mi amigo", "ayudar a mi amigo", "lexical", "en"), transfer_evidence="assist my friend")
    r = verify_transfer(c, ROMAN)
    assert r["transfer_check"]["basis"] == "form" and r["transfer_source"] == "en"
    # no evidence, or evidence that does not match the learner's words → no tag (Roman 2026-12-06: no «maybe»)
    assert verify_transfer(_corr("asistir a mi amigo", "ayudar a mi amigo", "lexical", "en"), ROMAN)["is_transfer"] is False
    c = dict(_corr("tomar una decisión rápida", "decidir rápido", "lexical", "en"), transfer_evidence="quick")
    assert verify_transfer(c, ROMAN)["is_transfer"] is False
    # Russian: a cognate calque is confirmed by transliteration, a literal translation is not
    c = dict(_corr("una reparación capital", "una reforma integral", "lexical", "ru"), transfer_evidence="капитальный ремонт")
    assert verify_transfer(c, ROMAN)["transfer_check"]["basis"] == "form"
    c = dict(_corr("dar un examen", "hacer un examen", "lexical", "ru"), transfer_evidence="сдавать экзамен")
    assert verify_transfer(c, ROMAN)["is_transfer"] is False
    # a language the learner does not know (profile says so) cannot be the source
    c = dict(_corr("aplicar al trabajo", "solicitar el trabajo", "lexical", "de"), transfer_evidence="applizieren")
    r = verify_transfer(c, ROMAN)
    assert r["is_transfer"] is False and r["transfer_check"]["reason"] == "unknown_language"
    # no language profile yet: the claim is checked against the maps, not rejected outright
    assert verify_transfer(_corr("la línea", "la cola", "lexical", "en"), RU_ONLY)["transfer_source"] == "en"


def test_evidence_kept_by_normaliser():
    from core.feedback import normalize_correction
    c = normalize_correction({"original": "aplicar", "corrected": "solicitar", "error_category": "lexical",
                              "is_transfer": True, "transfer_source": "en", "transfer_evidence": "apply"})
    assert c["transfer_evidence"] == "apply"
    assert normalize_correction({"corrected": "x", "transfer_evidence": "apply"})["transfer_evidence"] is None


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


def test_salfetki_wet_wipes_is_confirmed_russian_transfer():
    """Notion 07.12 «Салфетки»: one Russian word for servilleta / pañuelo / toallitas."""
    r = verify_transfer(_corr("¿Tiene servilletas húmedas para el bebé?", "¿Tiene toallitas para el bebé?",
                              "lexical", "ru"), ROMAN)
    assert r["is_transfer"] and r["transfer_check"]["rule_id"] == "ru_es.salfetki"


def test_tikho_voice_is_confirmed_russian_transfer():
    """Notion 27.12 «тихо»: one Russian word for silencioso / tranquilo / bajo."""
    r = verify_transfer(_corr("Habla más silencioso, que el bebé está durmiendo.",
                              "Habla más bajo, que el bebé está durmiendo.", "lexical", "ru"), ROMAN)
    assert r["is_transfer"] and r["transfer_check"]["rule_id"] == "ru_es.tikho"


def test_aunque_future_is_russian_transfer():
    """Unit es-b1-aunque: RU «даже если будет» → *aunque hará* instead of aunque haga."""
    r = verify_transfer(_corr("Aunque hará frío, voy en bici.", "Aunque haga frío, voy en bici.", "mood", "ru"),
                        ROMAN)
    assert r["is_transfer"] and r["transfer_check"]["rule_id"] == "ru_es.aunque_futuro"


def test_aunque_indicative_for_even_if_is_italian_transfer():
    """IT anche se + indicativo also for a hypothesis → *aunque llueve mañana*."""
    r = verify_transfer(_corr("Mañana voy aunque llueve.", "Mañana voy aunque llueva.", "mood", "it"), ROMAN)
    assert r["is_transfer"] and r["transfer_check"]["rule_id"] in {"it_es.anche_se", "it_es.congiuntivo"}


def test_dropped_object_pronoun_is_russian_transfer():
    """Unit es-a2-me-lo-llevo: RU «Беру!» without an object → *Sí, compro* instead of Sí, la compro."""
    r = verify_transfer(_corr("Sí, compro.", "Sí, la compro.", "clitic", "ru"), ROMAN)
    assert r["is_transfer"] and r["transfer_check"]["rule_id"] == "ru_es.clitic"


def test_health_unit_english_rules_need_evidence():
    """Unit es-a2-centro-de-salud: EN «my head hurts» / «for a week» are English transfer only when the
    learner's text has the English shape."""
    r = verify_transfer(_corr("Mi cabeza duele.", "Me duele la cabeza.", "article", "en"), ROMAN)
    assert r["is_transfer"] and r["transfer_check"]["rule_id"] == "en_es.body_possessive"
    r = verify_transfer(_corr("Tengo tos por una semana.", "Tengo tos desde hace una semana.", "preposition", "en"), ROMAN)
    assert r["is_transfer"] and r["transfer_check"]["rule_id"] == "en_es.for_duration"
    # durante for a finished period is right Spanish: a «correction» to it has no English evidence
    r = verify_transfer(_corr("Estuve en Madrid tres días.", "Estuve en Madrid durante tres días.", "preposition", "en"), ROMAN)
    assert r["is_transfer"] is False


def test_notion_11_12_words_are_confirmed_transfer():
    """Notion 11.12 + unit es-a2-como-llego: EN return → volver/devolver, RU «боюсь собак» without
    a preposition, RU «прямо напротив» → justo enfrente."""
    r = verify_transfer(_corr("Quería volver este billete.", "Quería devolver este billete.", "lexical", "en"), ROMAN)
    assert r["is_transfer"] and r["transfer_check"]["rule_id"] == "en_es.return"
    r = verify_transfer(_corr("Tengo miedo los perros grandes.", "Tengo miedo de los perros grandes.",
                              "preposition", "ru"), ROMAN)
    assert r["is_transfer"] and r["transfer_check"]["rule_id"] == "ru_es.miedo"
    r = verify_transfer(_corr("Está recto enfrente del bar.", "Está justo enfrente del bar.", "lexical", "ru"), ROMAN)
    assert r["is_transfer"] and r["transfer_check"]["rule_id"] == "ru_es.pryamo"
    # «vuelvo a casa» is not a «return a thing» error
    r = verify_transfer(_corr("Vuelvo a la casa.", "Vuelvo a casa.", "lexical", "en"), ROMAN)
    assert not (r["transfer_check"] or {}).get("rule_id") == "en_es.return"


def test_renting_unit_rules_need_evidence():
    """Unit es-a2-busco-piso: RU «есть» → hay / está, «более лучше», «надо» without que;
    EN more than + number; IT più … di. Correct Spanish is never «confirmed» as transfer."""
    r = verify_transfer(_corr("Está un supermercado al lado.", "Hay un supermercado al lado.", "ser_estar", "ru"), ROMAN)
    assert r["is_transfer"] and r["transfer_check"]["rule_id"] == "ru_es.est_hay"
    r = verify_transfer(_corr("Hay el metro cerca.", "El metro está cerca.", "ser_estar", "ru"), ROMAN)
    assert r["transfer_check"]["rule_id"] == "ru_es.est_hay"
    r = verify_transfer(_corr("Es más mejor.", "Es mejor.", "lexical", "ru"), ROMAN)
    assert r["transfer_check"]["rule_id"] == "ru_es.mas_mejor"
    r = verify_transfer(_corr("Tengo pagar la fianza.", "Tengo que pagar la fianza.", "lexical", "ru"), ROMAN)
    assert r["transfer_check"]["rule_id"] == "ru_es.nado"
    r = verify_transfer(_corr("No quiero pagar más que 700 euros.", "No quiero pagar más de 700 euros.",
                              "preposition", "en"), ROMAN)
    assert r["transfer_check"]["rule_id"] == "en_es.more_than"
    r = verify_transfer(_corr("Es más grande del otro.", "Es más grande que el otro.", "preposition", "it"), ROMAN)
    assert r["transfer_check"]["rule_id"] == "it_es.piu_di"
    # «más cerca del centro» is right Spanish: no Italian rule for it
    r = verify_transfer(_corr("Está más cerca del centro.", "Está más cerca del centro que el otro.",
                              "preposition", "it"), ROMAN)
    assert (r["transfer_check"] or {}).get("rule_id") != "it_es.piu_di"
    # «tengo hambre» is not a missing que
    r = verify_transfer(_corr("Tengo hambre mucho.", "Tengo mucha hambre.", "lexical", "ru"), ROMAN)
    assert (r["transfer_check"] or {}).get("rule_id") != "ru_es.nado"


def test_secretariat_unit_rules_need_evidence():
    """Unit es-b1-secretaria: RU «дайте / хочу» → ¿podría?, «чтобы подписали» (past) → subjuntivo,
    «через» + time → dentro de; EN need you to, by Friday; IT fra + time. Right Spanish is never
    confirmed as transfer."""
    r = verify_transfer(_corr("Quiero un certificado de matrícula.", "¿Me podría dar un certificado de matrícula?",
                              "register", "ru"), ROMAN)
    assert r["is_transfer"] and r["transfer_check"]["rule_id"] == "ru_es.dayte"
    r = verify_transfer(_corr("Necesito que me firmó este papel.", "Necesito que me firme este papel.", "mood", "ru"), ROMAN)
    assert r["transfer_check"]["rule_id"] == "ru_es.chtoby_past"
    r = verify_transfer(_corr("Estará listo a través de tres días.", "Estará listo dentro de tres días.",
                              "preposition", "ru"), ROMAN)
    assert r["transfer_check"]["rule_id"] == "ru_es.cherez"
    r = verify_transfer(_corr("Necesito usted firmar.", "Necesito que usted firme.", "mood", "en"), ROMAN)
    assert r["transfer_check"]["rule_id"] == "en_es.need_you_to"
    r = verify_transfer(_corr("Estará listo por el viernes.", "Estará listo para el viernes.", "preposition", "en"), ROMAN)
    assert r["transfer_check"]["rule_id"] == "en_es.by_date"
    r = verify_transfer(_corr("Vendrá entre dos días.", "Vendrá dentro de dos días.", "preposition", "it"), ROMAN)
    assert r["transfer_check"]["rule_id"] == "it_es.fra"
    # «entre el lunes y el viernes» is right Spanish: no Italian rule for it
    r = verify_transfer(_corr("Abre entre el lunes y viernes.", "Abre entre el lunes y el viernes.", "article", "it"), ROMAN)
    assert (r["transfer_check"] or {}).get("rule_id") != "it_es.fra"
    # a subjunctive the learner already used is not «чтобы + past»
    r = verify_transfer(_corr("Necesito que me firme este papel.", "Necesito que me firme el papel.", "mood", "ru"), ROMAN)
    assert (r["transfer_check"] or {}).get("rule_id") != "ru_es.chtoby_past"


def test_phone_shop_unit_rules_need_evidence():
    """Unit es-a2-tienda-movil: RU / EN «работать / work» for machines → funcionar, RU impersonal
    «можно / нужно» without se, RU «в месяц» → al mes. Right Spanish is never confirmed as transfer."""
    r = verify_transfer(_corr("Mi móvil no trabaja.", "Mi móvil no funciona.", "lexical", "ru"), ROMAN)
    assert r["is_transfer"] and r["transfer_check"]["rule_id"] == "ru_es.rabotat"
    r = verify_transfer(_corr("My internet no trabaja.", "No me funciona internet.", "lexical", "en"), ROMAN)
    assert r["transfer_check"]["rule_id"] == "en_es.work"
    r = verify_transfer(_corr("¿Puede pagar con tarjeta?", "¿Se puede pagar con tarjeta?", "clitic", "ru"), ROMAN)
    assert r["transfer_check"]["rule_id"] == "ru_es.mozhno"
    r = verify_transfer(_corr("¿Qué necesita para el contrato?", "¿Qué se necesita para el contrato?", "clitic", "ru"), ROMAN)
    assert r["transfer_check"]["rule_id"] == "ru_es.mozhno"
    r = verify_transfer(_corr("Cuesta quince euros en mes.", "Cuesta quince euros al mes.", "preposition", "ru"), ROMAN)
    assert r["transfer_check"]["rule_id"] == "ru_es.v_mesyac"
    # a person who works is right Spanish: no «работать» rule without funcionar in the fix
    r = verify_transfer(_corr("Mi hermano trabaja en una tienda.", "Mi hermano trabaja en la tienda.", "lexical", "ru"), ROMAN)
    assert (r["transfer_check"] or {}).get("rule_id") != "ru_es.rabotat"
    # «se puede» already there is not a missing se
    r = verify_transfer(_corr("¿Se puede pagar con tarjeta, por favor?", "¿Se puede pagar con tarjeta?", "clitic", "ru"), ROMAN)
    assert (r["transfer_check"] or {}).get("rule_id") != "ru_es.mozhno"
