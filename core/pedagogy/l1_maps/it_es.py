"""Italian ↔ Spanish map. Italian is close to Spanish (psychotypology, sla.md §4), so it
is mostly a *bridge*: explain a Spanish form via the Italian one the learner knows
(multilingual-education.md §1). A few false friends are negative rules."""
from .base import TransferRule

_S, _T = "it", "es"

RULES = (
    TransferRule(
        "it_es.burro", _S, _T, "lexical", "Ложный друг: burro ≠ масло",
        "il burro", "la mantequilla",
        {"ru": "Итальянское burro (масло) по-испански la mantequilla; el burro — осёл.",
         "en": "Italian burro (butter) is mantequilla; Spanish burro is a donkey."},
        original_markers=(r"\bburro\b",), corrected_markers=(r"\bmantequilla\b",),
    ),
    TransferRule(
        "it_es.salir", _S, _T, "lexical", "Ложный друг: salire ≠ salir",
        "salire le scale", "subir las escaleras",
        {"ru": "Итальянское salire — подниматься (по-испански subir); испанское salir — выходить (= uscire).",
         "en": "Italian salire is subir; Spanish salir means 'go out' (uscire)."},
        original_markers=(r"\bsal\w*\b",), corrected_markers=(r"\bsub\w*\b",),
    ),
    # --- bridges (positive transfer) ---------------------------------------
    TransferRule(
        "it_es.stare", _S, _T, "ser_estar", "Как итальянское stare",
        "Sto bene. Come stai?", "Estoy bien. ¿Cómo estás?",
        {"ru": "Estar похож на stare (sto bene → estoy bien), но шире: "
               "в испанском estar ещё и для места (Estoy en casa — в итальянском Sono a casa).",
         "en": "Like Italian stare (sto bene → estoy bien), but Spanish estar also covers location."},
        "Italian bridge: estar ≈ stare (but also location).", kind="bridge",
    ),
    TransferRule(
        "it_es.articoli", _S, _T, "article", "Как артикли в итальянском",
        "Mi piace il caffè", "Me gusta el café",
        {"ru": "Артикли работают почти так же — il caffè → el café, "
               "un amico → un amigo.",
         "en": "Articles work almost like Italian: il caffè → el café."},
        kind="bridge",
    ),
    TransferRule(
        "it_es.congiuntivo", _S, _T, "mood", "Как congiuntivo",
        "Voglio che tu venga", "Quiero que vengas",
        {"ru": "voglio che tu venga → quiero que vengas: subjuntivo ставят там же, где congiuntivo.",
         "en": "Like the Italian congiuntivo: voglio che tu venga → quiero que vengas."},
        kind="bridge",
    ),
    TransferRule(
        "it_es.anche_se", _S, _T, "mood", "anche se + indicativo ≠ aunque «даже если»",
        "Anche se piove, esco.", "Aunque llueva, salgo.",
        {"ru": "В итальянском anche se почти всегда с indicativo; испанское aunque в значении «даже если» "
               "(не знаешь, будет ли так) требует subjuntivo: aunque llueva. С indicativo aunque значит «хотя» (факт).",
         "en": "Italian anche se takes the indicative; Spanish aunque meaning 'even if' takes the subjunctive."},
        original_markers=(r"\baunque\b",),
    ),
    TransferRule(
        "it_es.imperfetto", _S, _T, "tense_aspect", "Как imperfetto / passato",
        "Leggevo un libro / Ho letto il libro", "Leía un libro / Leí el libro",
        {"ru": "Imperfecto ≈ imperfetto (фон, привычка), "
               "законченное событие — как passato prossimo/remoto.",
         "en": "imperfecto ≈ imperfetto; a completed event ≈ passato prossimo/remoto."},
        kind="bridge",
    ),
    TransferRule(
        "it_es.pronomi", _S, _T, "clitic", "Как местоимения в итальянском",
        "Dammelo. Lo vedo.", "Dámelo. Lo veo.",
        {"ru": "Местоимения ставятся так же — dammelo → dámelo, lo vedo → lo veo.",
         "en": "Clitics go like Italian: dammelo → dámelo."},
        kind="bridge",
    ),
    # Unit es-a2-centro-de-salud.
    TransferRule(
        "it_es.fare_male", _S, _T, "agreement", "Как mi fa male / mi fanno male",
        "Mi fa male la testa. Mi fanno male i piedi.", "Me duele la cabeza. Me duelen los pies.",
        {"ru": "mi fa male la testa → me duele la cabeza, mi fanno male i piedi → "
               "me duelen los pies — то, что болит, подлежащее, и артикль вместо «мой».",
         "en": "Like Italian mi fa male / mi fanno male: me duele la cabeza, me duelen los pies."},
        kind="bridge",
        corrected_markers=(r"\bme duel(e|en)\b",),
    ),
    TransferRule(
        "it_es.da_tre_giorni", _S, _T, "preposition", "Как da tre giorni",
        "Ho la tosse da una settimana.", "Tengo tos desde hace una semana.",
        {"ru": "da + срок с настоящим временем: ho la tosse da una settimana → "
               "tengo tos desde hace una semana (не de una semana).",
         "en": "Like Italian da + time with the present: tengo tos desde hace una semana."},
        kind="bridge",
        corrected_markers=(r"\bdesde hace\b",),
    ),
    # Unit es-a2-como-llego.
    TransferRule(
        "it_es.dritto", _S, _T, "lexical", "Как sempre dritto ≠ a destra",
        "Vai sempre dritto e poi gira a destra.", "Sigue todo recto y luego gira a la derecha.",
        {"ru": "sempre dritto → todo recto, gira a destra → gira a la derecha: «прямо» и «направо» — "
               "разные слова (dritto ≠ destra, recto ≠ derecha).",
         "en": "Like Italian sempre dritto / a destra: todo recto / a la derecha."},
        kind="bridge",
        corrected_markers=(r"\btodo recto\b",),
    ),
    # Unit es-a2-busco-piso.
    TransferRule(
        "it_es.piu_di", _S, _T, "preposition", "più grande di → más grande que",
        "Questo appartamento è più grande dell'altro.", "Este piso es más grande que el otro.",
        {"ru": "più grande di te — две вещи сравнивают через di, а в испанском через que: "
               "más grande que tú. De остаётся только перед числом: más de 700 (как più di 700).",
         "en": "Italian compares with di (più grande di te); Spanish uses que (más grande que tú), "
               "de only before numbers."},
        original_markers=(r"\b(mas|menos)\s+(?!cerca\b|lejos\b|antes\b|despues\b|delante\b|detras\b|dentro\b|fuera\b|encima\b|debajo\b)\w+\s+(de|del)\s+(?!\d)\w+",),
        corrected_markers=(r"\bque\b",),
    ),
    # Unit es-b1-secretaria.
    TransferRule(
        "it_es.potrebbe", _S, _T, "register", "Как Potrebbe…? / Vorrei…",
        "Potrebbe darmi un certificato? Vorrei chiedere un'informazione.",
        "¿Podría darme un certificado? Quería / Me gustaría pedir información.",
        {"ru": "Potrebbe…? → ¿Podría…?: condicional смягчает просьбу так же. "
               "Только vorrei по-испански чаще quería или me gustaría, а quisiera — совсем вежливо.",
         "en": "Like Italian Potrebbe…? → ¿Podría…?; vorrei is usually quería / me gustaría."},
        kind="bridge",
        corrected_markers=(r"\b(podria|queria|quisiera|gustaria)\b",),
    ),
    TransferRule(
        "it_es.fra", _S, _T, "preposition", "fra tre giorni → dentro de tres días",
        "Sarà pronto fra tre giorni.", "Estará listo dentro de tres días.",
        {"ru": "Итальянское fra / tra tre giorni (через три дня) — по-испански dentro de tres días; "
               "entre — только «между»: entre el lunes y el viernes.",
         "en": "Italian fra / tra + time is dentro de; Spanish entre only means 'between'."},
        original_markers=(r"\bentre\s+(un|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|quince|veinte|\d+)\s+(dia|dias|semana|semanas|mes|meses|hora|horas|minuto|minutos|ano|anos)\b",),
        corrected_markers=(r"\b(dentro de|en)\s+(un|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|quince|veinte|\d+)\s+(dia|dias|semana|semanas|mes|meses|hora|horas|minuto|minutos|ano|anos)\b",),
    ),
    # Unit es-a2-tienda-movil.
    TransferRule(
        "it_es.funziona", _S, _T, "lexical", "Как Non mi funziona…",
        "Non mi funziona il telefono.", "No me funciona el móvil.",
        {"ru": "Non mi funziona il telefono → No me funciona el móvil: та же конструкция и тот же глагол.",
         "en": "Like Italian non mi funziona → no me funciona: same verb, same construction."},
        kind="bridge",
        corrected_markers=(r"\b(me|te|le|nos)\s+funcion(a|an)\b",),
    ),
    TransferRule(
        "it_es.si_puo", _S, _T, "clitic", "Как Si può…?",
        "Si può pagare con la carta?", "¿Se puede pagar con tarjeta?",
        {"ru": "Si può pagare…? → ¿Se puede pagar…?: безличное si = испанское se, и глагол так же в 3-м лице.",
         "en": "Italian impersonal si può → se puede: same construction."},
        kind="bridge",
        corrected_markers=(r"\bse\s+(puede|necesita|necesitan)\b",),
    ),
)
