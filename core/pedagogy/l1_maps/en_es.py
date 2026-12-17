"""English → Spanish transfer map. Many of Roman's real errors come from English (C1),
not Russian (docs/learner/roman-spanish.md: línea for a queue, possible, esforzarse
without por). Calques and false friends are word-level rules; markers run on folded text."""
from .base import TransferRule

_S, _T = "en", "es"


def _ff(word_id, en, en_phrase, es_wrong, es_right, ru_note, markers, corrected=()):
    """False friend / calque rule (lexical)."""
    return TransferRule(
        f"en_es.{word_id}", _S, _T, "lexical", f"Ложный друг: {en} ≠ {es_wrong}",
        en_phrase, es_right, {"ru": ru_note, "en": f"'{es_wrong}' does not mean '{en}': say {es_right}."},
        original_markers=markers, corrected_markers=corrected,
    )


RULES = (
    _ff("linea_cola", "line", "stand in line", "línea", "la cola / hacer cola",
        "Очередь — la cola (hacer cola, ¿quién es el último?). La línea — линия (автобуса, телефона), "
        "это калька с английского line.",
        (r"\blinea\b",), (r"\b(cola|fila)\b",)),
    _ff("embarazada", "embarrassed", "I'm embarrassed", "embarazada", "me da vergüenza / avergonzado",
        "Embarazada — «беременная»! «Мне неловко» — me da vergüenza, estoy avergonzado/a.",
        (r"\bembarazad[oa]s?\b",)),
    _ff("actualmente", "actually", "Actually, I…", "actualmente", "en realidad / de hecho",
        "Actualmente — «в настоящее время», а не «на самом деле». «На самом деле» — en realidad, de hecho.",
        (r"\bactualmente\b",), (r"\b(en realidad|de hecho|la verdad)\b",)),
    _ff("realizar", "realize", "I realized that…", "realizar", "darse cuenta (de)",
        "Realizar — «осуществить, провести». «Понять, осознать» — darse cuenta (de): Me di cuenta de que…",
        (r"\breali[zc]\w*\b",), (r"\bcuenta\b",)),
    _ff("libreria", "library", "the library", "librería", "la biblioteca",
        "Librería — книжный магазин. Библиотека — la biblioteca.",
        (r"\blibreria\b",), (r"\bbiblioteca\b",)),
    _ff("comprometer", "engage", "engage the audience", "comprometer (a la audiencia)",
        "implicar / involucrar al público",
        "Comprometer — «обязать, скомпрометировать», не «вовлечь». Вовлечь аудиторию — implicar / "
        "involucrar al público, captar su atención. Живая аудитория — el público (la audiencia — ТВ, радио).",
        (r"\bcomprometer\w*\b",), (r"\b(implic|involucr|capt)\w*\b",)),
    _ff("presumir", "presume", "I presume / allegedly", "presumir", "suponer / supuestamente / presuntamente",
        "Presumir в быту — «хвастаться» (presumir de coche). «Предполагать» — suponer; «якобы» — "
        "supuestamente, presuntamente (новости), al parecer.",
        (r"\bpresum\w*\b",), (r"\b(supon|supus|supuest|presunt|parec)\w*\b",)),
    TransferRule(
        "en_es.double_consonant", _S, _T, "spelling_accent", "Двойные согласные из английского",
        "possible, professor, communicate", "posible, profesor, comunicar",
        {"ru": "В испанском не бывает ss, mm, ff, pp, tt: posible, profesor, comunicar. "
               "Двойными бывают только rr, ll и cc (acción).",
         "en": "Spanish has no ss/mm/ff/pp/tt: posible, profesor, comunicar (only rr, ll, cc)."},
        "English spelling leaks in: no double ss/mm/ff/pp/tt in Spanish (posible, profesor).",
        original_markers=(r"(ss|mm|ff|pp|tt)",),
    ),
    TransferRule(
        "en_es.ccion", _S, _T, "spelling_accent", "-ction → -cción (две c)",
        "direction, action, connection", "dirección, acción, conexión",
        {"ru": "Английскому -ction в испанском часто соответствует -cción с двумя c и тильдой: "
               "direction → dirección, action → acción (но connection → conexión).",
         "en": "English -ction is often Spanish -cción: dirección, acción."},
        original_markers=(r"[aeiou]cion\b",), corrected_markers=(r"ccion\b",),
    ),
    TransferRule(
        "en_es.esforzarse", _S, _T, "preposition", "make an effort to → esforzarse por/en",
        "I make an effort to practise", "Me esfuerzo por practicar",
        {"ru": "Esforzarse требует предлога: me esfuerzo por / en practicar. "
               "Без предлога: intento / procuro practicar.",
         "en": "esforzarse needs por/en before an infinitive; intentar/procurar take none."},
        corrected_markers=(r"\besf(ue|o)r[cz]\w*\s+(por|en)\b",),
    ),
    TransferRule(
        "en_es.depend_on", _S, _T, "preposition", "depend on → depender de",
        "It depends on the weather", "Depende del tiempo",
        {"ru": "Depender de (не en, хотя по-английски on): Depende del tiempo.",
         "en": "depender de, not en."},
        original_markers=(r"\bdepend\w*\s+(en|sobre)\b",),
    ),
    TransferRule(
        "en_es.think_of", _S, _T, "preposition", "think of/about → pensar en",
        "I'm thinking of moving", "Pienso en mudarme / Pienso mudarme",
        {"ru": "«Думать о» — pensar en (не de/sobre, как think of/about); «собираться» — pensar + инфинитив.",
         "en": "think of/about → pensar en; 'plan to' → pensar + infinitive."},
        original_markers=(r"\b(pens|piens)\w*\s+(de|sobre)\b",),
    ),
    # Unit es-a2-centro-de-salud.
    TransferRule(
        "en_es.body_possessive", _S, _T, "article", "my head hurts → me duele la cabeza",
        "My head hurts. My feet hurt.", "Me duele la cabeza. Me duelen los pies.",
        {"ru": "По-английски с частями тела говорят «мой» (my head); по-испански — артикль, а «чья» "
               "показывает me: me duele la cabeza, me lavo las manos (не mi cabeza, mis manos).",
         "en": "Spanish uses the article, not a possessive, with body parts: me duele la cabeza."},
        original_markers=(r"\b(mi|mis|tu|tus)\s+(cabeza|espalda|garganta|estomago|barriga|tripa|pierna|piernas|brazo|brazos|oido|oidos|muela|muelas|pie|pies|rodilla|rodillas|ojo|ojos|mano|manos)\b",),
        corrected_markers=(r"\b(el|la|los|las)\s+(cabeza|espalda|garganta|estomago|barriga|tripa|pierna|piernas|brazo|brazos|oido|oidos|muela|muelas|pie|pies|rodilla|rodillas|ojo|ojos|mano|manos)\b",),
    ),
    TransferRule(
        "en_es.for_duration", _S, _T, "preposition", "for three days → desde hace tres días",
        "I've had a cough for a week.", "Tengo tos desde hace una semana.",
        {"ru": "Английское for + срок («уже неделю, и до сих пор») — не por / durante: по-испански "
               "настоящее время + desde hace (tengo tos desde hace una semana) или hace … que. "
               "Durante — срок, который закончится или закончился: durante cinco días.",
         "en": "'for' + time up to now is desde hace with the present, not por/durante: tengo tos desde hace una semana."},
        original_markers=(r"\b(por|durante)\s+(un|una|dos|tres|cuatro|cinco|seis|siete|ocho|unos|unas|varios|varias|muchos|muchas)\s+(hora|horas|dia|dias|semana|semanas|mes|meses|ano|anos)\b",),
        corrected_markers=(r"\bdesde hace\b", r"\bhace \w+ \w+ que\b"),
    ),
    TransferRule(
        "en_es.to_be", _S, _T, "ser_estar", "Одно to be → ser и estar",
        "I am tired. I am a student.", "Estoy cansado. Soy estudiante.",
        {"ru": "В английском одно to be. ser — кто/что это по сути; estar — где и в каком состоянии сейчас.",
         "en": "English has one 'to be'. ser: identity, essence; estar: location and current state."},
    ),
    TransferRule(
        "en_es.calque", _S, _T, "lexical", "Калька с английского",
        "make a decision, take a photo", "tomar una decisión, hacer una foto",
        {"ru": "Похоже на дословный перевод с английского. Испанский часто берёт другой глагол или "
               "готовую фразу: tomar una decisión, hacer una foto, hacer cola.",
         "en": "Looks like a word-for-word English calque; Spanish uses its own chunk."},
        "English calques and false friends (línea for a queue, embarazada, actualmente, realizar).",
    ),
    # Unit es-a2-como-llego.
    TransferRule(
        "en_es.return", _S, _T, "lexical", "return → volver / devolver",
        "I'd like to return this ticket.", "Quería devolver este billete.",
        {"ru": "Английское return — и «вернуться», и «вернуть»; по-испански это разные глаголы: "
               "volver — вернуться самому, devolver — вернуть вещь (devolver este billete). "
               "Retornar в быту почти не говорят.",
         "en": "'Return' is two verbs in Spanish: volver (come back), devolver (give something back)."},
        original_markers=(r"\bretorn\w*", r"\b(volver|vuelvo|vuelve|volvi|volvio)\s+(este|esta|estos|estas|el|la|los|las|lo|mi|mis)\b"),
        corrected_markers=(r"\b(devolv|devuelv|devolvi|volv|vuelv)\w*",),
    ),
    # Unit es-a2-busco-piso.
    TransferRule(
        "en_es.more_than", _S, _T, "preposition", "more than 700 → más de 700",
        "I don't want to pay more than 700 euros.", "No quiero pagar más de 700 euros.",
        {"ru": "more than — и «больше чем» в сравнении, и «больше» с числом; по-испански "
               "с числом нужен de: más de 700 euros. Que — только когда сравниваешь две вещи "
               "(más grande que el otro).",
         "en": "With a number Spanish uses más de (más de 700), not más que."},
        original_markers=(r"\b(mas|menos)\s+que\s+(\d|un|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|cien|mil)\w*",),
        corrected_markers=(r"\b(mas|menos)\s+de\b",),
    ),
    TransferRule(
        "en_es.have_to", _S, _T, "lexical", "Как have to + verb",
        "I have to see the flat first.", "Tengo que ver el piso primero.",
        {"ru": "have to see → tengo que ver: «иметь + чтобы сделать», только вместо to — que.",
         "en": "Like have to + verb: tener que + infinitive (tengo que ver)."},
        kind="bridge",
        corrected_markers=(r"\b(tengo|tienes|tiene|tenemos|teneis|tienen)\s+que\b",),
    ),
    # Unit es-b1-secretaria.
    TransferRule(
        "en_es.need_you_to", _S, _T, "mood", "I need you to sign → necesito que firme",
        "I need you to sign this form.", "Necesito que me firme este formulario.",
        {"ru": "I need you to sign — «нужно тебе подписать»; в испанском так нельзя: "
               "кто-то другой → necesito que + subjuntivo (necesito que me firme).",
         "en": "Spanish has no 'need you to + verb': use necesito que + present subjunctive."},
        original_markers=(r"\b(necesit|quier|quer|pid)\w*\s+(a\s+)?(usted|te|le|tu|ti|ella|el|les)\s+(a\s+|que\s+)?\w+(ar|er|ir)\b",),
        corrected_markers=(r"\bque\b",),
    ),
    TransferRule(
        "en_es.by_date", _S, _T, "preposition", "by Friday → para el viernes / antes del viernes",
        "It will be ready by Friday.", "Estará listo para el viernes.",
        {"ru": "by Friday — «к пятнице»: para el viernes (к этому дню) или antes del viernes (раньше). "
               "Por el viernes значит «где-то в пятницу».",
         "en": "'By Friday' is para el viernes / antes del viernes; por el viernes means 'around Friday'."},
        original_markers=(r"\bpor\s+(el\s+)?(lunes|martes|miercoles|jueves|viernes|sabado|domingo|\d+)\b",),
        corrected_markers=(r"\b(para|antes de|antes del|hasta)\s+(el\s+)?(lunes|martes|miercoles|jueves|viernes|sabado|domingo|\d+)\b",),
    ),
    # Unit es-a2-tienda-movil.
    TransferRule(
        "en_es.work", _S, _T, "lexical", "my phone doesn't work → no me funciona el móvil",
        "My phone doesn't work.", "No me funciona el móvil.",
        {"ru": "My phone doesn't work → no me funciona el móvil: work про технику — funcionar, "
               "trabajar — только про людей.",
         "en": "English 'work' for machines is funcionar; trabajar is only for people doing a job."},
        original_markers=(r"\b(no\s+)?(me\s+|te\s+|le\s+)?trabaj(a|an|aba|aban|o)\b",),
        corrected_markers=(r"\bfuncion(a|an|aba|aban|o)\b",),
    ),
)
