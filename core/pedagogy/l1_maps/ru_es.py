"""Russian → Spanish transfer map (morphosyntax.md §7: articles, ser/estar, gender
mismatches, preterite vs imperfect, subjunctive, clitic order).
Markers run on folded text (lower case, no accents)."""
from .base import TransferRule

_S, _T = "ru", "es"

RULES = (
    # --- specific (word-level) rules first --------------------------------
    TransferRule(
        "ru_es.gender_ma", _S, _T, "gender", "Род: слова на -ma мужского рода",
        "эта проблема, новая система", "el problema, el sistema nuevo",
        {"ru": "Большинство слов на -ma греческого происхождения в испанском мужского рода, "
               "хотя в русском они женского: el problema, el tema, el sistema, el programa, el mapa.",
         "en": "Most Greek-origin nouns in -ma are masculine in Spanish: el problema, el tema, el sistema."},
        "Gender of nouns differs from Russian: el problema/tema/sistema/programa, la leche, la carne, el coche.",
        corrected_markers=(r"\b(el|un|este|ese|aquel|del|al)\s+(problema|tema|sistema|programa|mapa|planeta)\b",),
    ),
    TransferRule(
        "ru_es.gender_mismatch", _S, _T, "gender", "Род не совпадает с русским",
        "молоко (ср. р.), машина (ж. р.)", "la leche, el coche",
        {"ru": "Род в испанском не всегда совпадает с русским: la leche (молоко — ср. р.), "
               "la carne (мясо), la nariz (нос), el coche (машина), el árbol (дерево).",
         "en": "Gender often differs from Russian: la leche, la carne, la nariz, el coche."},
        corrected_markers=(r"\b(la|una|esta|esa)\s+(leche|miel|nariz|carne|calefaccion|leccion|ventana|cerveza)\b",
                           r"\b(el|un|este|ese)\s+(coche|arbol|dolor|viaje|libro|piso)\b"),
    ),
    TransferRule(
        "ru_es.gender_numbers_floors", _S, _T, "gender", "Род числа и этажа",
        "на нулевой / на первый (этаж)", "al cero (botón) / a la baja, a la primera (planta)",
        {"ru": "Числа как названия — мужского рода: el cero, al tres (про кнопку). С порядковыми "
               "подразумевается planta → женский род: a la primera, a la baja. И счёт другой: "
               "planta baja = русский 1-й этаж, primera = 2-й.",
         "en": "Numbers used as nouns are masculine (al cero, al tres); ordinals imply planta → "
               "a la primera; planta baja is the ground floor (RU 1st floor)."},
        original_markers=(r"\ba la (cero|uno|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez)\b",),
        corrected_markers=(r"\b(planta baja|a la baja|al (cero|uno|dos|tres|cuatro|cinco))\b",),
    ),
    TransferRule(
        "ru_es.adverb_primero", _S, _T, "agreement", "«первыми» → primero (наречие не меняется)",
        "Можете оплатить первыми", "Podéis pagar primero / Pasad delante",
        {"ru": "«Первыми, первой» после глагола — это наречие primero «сначала», оно не согласуется: "
               "podéis pagar primero (не primeros). Primeros/as — только с артиклем или существительным: "
               "los primeros días, ser los primeros.",
         "en": "After a verb, 'first' is the adverb primero and never agrees: podéis pagar primero."},
        original_markers=(r"\b(pag|pas|entr|sal|lleg|habl|empez|termin|com|vay|id)\w*\s+primer(os|as|a)\b",),
    ),
    TransferRule(
        "ru_es.adj_after_noun", _S, _T, "word_order", "«очень хороший преподаватель» → un profesor muy bueno",
        "очень хороший преподаватель", "un profesor muy bueno",
        {"ru": "В русском (и в английском) определение стоит перед существительным; в испанском "
               "прилагательное с muy обычно после него: un profesor muy bueno.",
         "en": "Spanish puts most adjectives, especially with muy, after the noun: un profesor muy bueno."},
        original_markers=(r"\b(un|una|unos|unas|el|la|los|las|mi|mis)\s+muy\s+\w+\s+\w+",),
        corrected_markers=(r"\b\w+\s+muy\s+\w+",),
    ),
    TransferRule(
        "ru_es.absolutamente_no", _S, _T, "word_order", "«абсолютно не интересные» → nada interesantes",
        "абсолютно не интересные вещи", "cosas que no son nada interesantes",
        {"ru": "«Абсолютно / совсем не …» по-испански — no … nada: no son nada interesantes, "
               "no me gusta nada. «Absolutamente no» звучит как дословный перевод.",
         "en": "'Not … at all' is no … nada: no son nada interesantes."},
        original_markers=(r"\b(absolutamente|totalmente|completamente)\s+no\b",),
        corrected_markers=(r"\bno\b.*\b(nada|ningun\w*)\b",),
    ),
    TransferRule(
        "ru_es.salfetki", _S, _T, "lexical", "«салфетки» → servilletas / pañuelos / toallitas",
        "влажные салфетки, бумажная салфетка (для носа)", "las toallitas (húmedas), un pañuelo (de papel)",
        {"ru": "Русское «салфетка» — одно слово на всё; в испанском разные: la servilleta — столовая, "
               "el pañuelo (de papel) — для носа, las toallitas (húmedas) — влажные, el papel de cocina — "
               "бумажные полотенца.",
         "en": "Russian 'salfetka' covers several Spanish words: servilleta (table napkin), pañuelo "
               "(tissue), toallitas (wet wipes)."},
        original_markers=(r"\bservilletas?\s+(humedas?|mojadas?|de papel para)\b",),
    ),
    TransferRule(
        "ru_es.tikho", _S, _T, "lexical", "«тихий / тихо» → silencioso / tranquilo / bajo / sin hacer ruido",
        "Говори тише. Тихая улица. Я тихо зашёл.", "Habla más bajo. Una calle tranquila. Entré sin hacer ruido.",
        {"ru": "Русское «тихий / тихо» — одно слово на всё; в испанском по смыслу: silencioso — не шумит "
               "(мотор, стиралка), tranquilo — спокойный (улица, город), callado — молчаливый (человек), "
               "bajo / bajito — о голосе (habla más bajo), sin hacer ruido — «тихо» как сделать.",
         "en": "Russian 'tikhiy / tikho' covers several Spanish words: silencioso (no noise), tranquilo (calm), "
               "callado (quiet person), bajo (voice: habla más bajo), sin hacer ruido (quietly)."},
        original_markers=(r"\b(habl|dec|dij|cant)\w*\s+(mas\s+)?silencios\w*\b",),
    ),
    TransferRule(
        "ru_es.pensar_en", _S, _T, "preposition", "думать о → pensar en",
        "Я думаю о тебе", "Pienso en ti",
        {"ru": "«Думать о ком-то» — pensar en (не de/sobre): Pienso en ti. "
               "Pensar de = иметь мнение: ¿Qué piensas de esto?",
         "en": "'Think about someone' is pensar en, not de/sobre."},
        original_markers=(r"\b(pens|piens)\w*\s+(de|sobre)\b",), corrected_markers=(r"\b(pens|piens)\w*\s+en\b",),
    ),
    TransferRule(
        "ru_es.meal_verbs", _S, _T, "preposition", "ужинать чем → cenar algo",
        "Сегодня ужинаю пастой", "Esta noche ceno pasta",
        {"ru": "Cenar, comer, desayunar берут еду без предлога: ceno pasta (не «ceno con pasta»). "
               "Con — только «с кем»: ceno con amigos.",
         "en": "Meal verbs take the food directly: ceno pasta (con is for people)."},
        original_markers=(r"\b(cen|desayun|com|almuer[cz]|almorz|merend)\w*\s+con\b",),
    ),
    # --- category-level rules ----------------------------------------------
    TransferRule(
        "ru_es.article", _S, _T, "article", "Артикли: в русском их нет",
        "Мне нравится кофе. Я купил машину.", "Me gusta el café. Compré un coche.",
        {"ru": "В русском нет артиклей, поэтому их легко пропустить. el/la — «тот самый» или вещь "
               "вообще (me gusta el café), un/una — «какой-то, один» (compré un coche).",
         "en": "Russian has no articles. el/la: known or generic (me gusta el café); un/una: new, one of many."},
        "Russian has no articles: watch for missing or wrong el/la/un/una (me gusta el café).",
    ),
    TransferRule(
        "ru_es.ser_estar", _S, _T, "ser_estar", "Один глагол «быть» → ser и estar",
        "Я устал. Он врач. Я в Витории.", "Estoy cansado. Es médico. Estoy en Vitoria.",
        {"ru": "В русском одно «быть» (часто пропускается). ser — что это, кто это, какое по сути; "
               "estar — где и в каком состоянии сейчас.",
         "en": "Russian has one 'to be'. ser: identity, essence; estar: location and current state."},
        "Russian has one (often omitted) 'to be': watch ser vs estar.",
    ),
    TransferRule(
        "ru_es.aspect", _S, _T, "tense_aspect", "Вид глагола ≠ pretérito / imperfecto",
        "Я читал книгу (долго) / Я прочитал книгу", "Leía un libro / Leí el libro",
        {"ru": "Похоже на совершенный/несовершенный вид, но не 1:1: imperfecto — фон, привычка, описание "
               "в прошлом; indefinido — законченное событие, даже долгое (Viví dos años en Madrid). "
               "«Ходил, выходил» в смысле «сходил и вернулся» — тоже законченное: fui, he bajado (не iba, bajaba).",
         "en": "Like Russian aspect but not 1:1: imperfecto = background/habit; indefinido = completed event."},
        "Russian aspect does not map 1:1 onto pretérito indefinido vs imperfecto.",
    ),
    TransferRule(
        "ru_es.aunque_futuro", _S, _T, "mood", "«даже если будет» → aunque + subjuntivo",
        "Даже если будет холодно, я поеду.", "Aunque haga frío, voy.",
        {"ru": "В русском «даже если будет / пойдёт» — будущее время; в испанском после aunque в значении "
               "«даже если» — presente de subjuntivo: aunque haga, aunque llueva (не aunque hará, lloverá). "
               "Если это факт («хотя») — indicativo: aunque hace frío.",
         "en": "Russian uses the future after 'dazhe esli'; Spanish uses aunque + present subjunctive."},
        original_markers=(r"\baunque\s+(no\s+)?(hara|sera|estara|llovera|nevara|tendra|habra|podra|vendra|saldra|ira|hare|tendre|podre)\b",),
    ),
    TransferRule(
        "ru_es.subjunctive", _S, _T, "mood", "«чтобы + прошедшее» → que + subjuntivo",
        "Хочу, чтобы ты пришёл. Надеюсь, что ты придёшь.", "Quiero que vengas. Espero que vengas.",
        {"ru": "Где в русском «чтобы» или пожелание, в испанском que + subjuntivo: Quiero que vengas, "
               "¡Que aproveche! После esperar que, para que, cuando (о будущем) — тоже subjuntivo.",
         "en": "Where Russian uses 'chtoby' or a wish, Spanish uses que + subjunctive."},
        "Russian has no subjunctive forms: watch que + subjuntivo after querer/esperar/para que/cuando.",
    ),
    TransferRule(
        "ru_es.clitic", _S, _T, "clitic", "lo / la / le: у глагола и не пропускать",
        "Я его видел. Дай мне его.", "Lo vi. Dámelo.",
        {"ru": "В русском местоимение может стоять где угодно, а уже названную вещь часто пропускают "
               "(«Беру!», «Видел»); в испанском её называют lo/la/los/las — по роду испанского слова "
               "(la alfombra → la) — и ставят прямо перед спрягаемым глаголом (lo vi, me lo llevo) или "
               "слитно после инфинитива/императива (dámelo, quiero verlo). «Кому» — le/les, «что» — lo/la.",
         "en": "Clitics go right before the finite verb (lo vi) or attached to infinitive/imperative (dámelo); "
               "a mentioned object is not dropped: Me lo llevo."},
        "Clitic placement and lo/la/le differ from Russian free pronoun order; Russian drops known objects "
        "(«Беру!») where Spanish needs lo/la.",
    ),
    # Unit es-a2-centro-de-salud: Russian helps here (bridges, specific markers only).
    TransferRule(
        "ru_es.bolit", _S, _T, "agreement", "«у меня болит / болят» → me duele / me duelen",
        "У меня болит голова. У меня болят ноги.", "Me duele la cabeza. Me duelen las piernas.",
        {"ru": "me — «у меня», а то, что болит, — подлежащее, и глагол "
               "согласуется с ним: болит голова → me duele la cabeza, болят ноги → me duelen las piernas. "
               "«Мой» тоже не нужен, как в «у меня болит голова»: la cabeza, не mi cabeza.",
         "en": "Like Russian «у меня болит»: me = 'to me', the aching part is the subject: me duelen los pies."},
        kind="bridge",
        corrected_markers=(r"\bme duel(e|en)\b",),
    ),
    TransferRule(
        "ru_es.uzhe_present", _S, _T, "tense_aspect", "«болит уже три дня» → настоящее + desde hace",
        "Горло болит уже три дня.", "Me duele la garganta desde hace tres días.",
        {"ru": "Если началось раньше и продолжается сейчас — настоящее время "
               "(«болит уже три дня» → me duele desde hace tres días). «Уже … дня» = desde hace; "
               "просто hace = «назад»: empezó hace tres días.",
         "en": "As in Russian, an ongoing state takes the present: me duele desde hace tres días."},
        kind="bridge",
        corrected_markers=(r"\bdesde hace\b", r"\bhace \w+ \w+ que\b"),
    ),
    # Positive transfer: Russian ты/вы matches tú/usted (bridge for register errors).
    TransferRule(
        "ru_es.tu_usted", _S, _T, "register", "ты / вы → tú / usted",
        "Простите, вы не пропустите?", "Perdone, ¿me deja pasar?",
        {"ru": "«Ты / вы» → tú / usted: с пожилыми незнакомыми и официально — usted (perdone, ¿me deja…?), "
               "с барменом и сверстниками в Испании — tú.",
         "en": "Like Russian ty/vy: usted with older strangers and officials, tú with peers."},
        kind="bridge",
    ),
    # Unit es-a2-como-llego + Notion 11.12 («прямо», «обратно», «бояться»).
    TransferRule(
        "ru_es.pryamo", _S, _T, "lexical", "«прямо» → todo recto / justo / directamente",
        "Иди прямо. Это прямо напротив бара.", "Sigue todo recto. Está justo enfrente del bar.",
        {"ru": "Русское «прямо» — три испанских слова: вперёд по дороге — todo recto; точно в этом месте — "
               "justo (justo enfrente, justo ahora); напрямую — directamente. «Recto / directo enfrente» "
               "звучит как дословный перевод.",
         "en": "Russian 'pryamo' is todo recto (straight on), justo (right in front, right now) or "
               "directamente (directly)."},
        original_markers=(r"\b(recto|derecho|directo|directamente)\s+(enfrente|delante|al lado|ahora)\b",),
        corrected_markers=(r"\bjusto\b",),
    ),
    TransferRule(
        "ru_es.miedo", _S, _T, "preposition", "«боюсь собак» → tengo miedo de los perros",
        "Я боюсь больших собак.", "Tengo miedo de los perros grandes. / Me dan miedo los perros grandes.",
        {"ru": "«Бояться чего-то» — tener miedo de / a (Tengo miedo de las arañas) или dar miedo, как gustar: "
               "me dan miedo los perros. Без предлога, как русское «боюсь собак», нельзя.",
         "en": "Tener miedo needs de / a: tengo miedo de los perros (or me dan miedo los perros)."},
        original_markers=(r"\b(tengo|tienes|tiene|tenemos|teneis|tienen)\s+miedo\s+(?!de\b|del\b|a\b|al\b|que\b)\w+",),
        corrected_markers=(r"\bmiedo\s+(de|del|a|al)\b", r"\bdan?\s+miedo\b"),
    ),
    TransferRule(
        "ru_es.vernut", _S, _T, "lexical", "вернуться / вернуть → volver / devolver",
        "Я вернусь в восемь. Хочу вернуть этот билет.", "Vuelvo a las ocho. Quiero devolver este billete.",
        {"ru": "тоже два слова: «вернуться» → volver, «вернуть» → devolver; в русском разницу "
               "даёт -ся, в испанском — приставка de-.",
         "en": "Like Russian vernut'sya / vernut': volver (come back), devolver (give back)."},
        kind="bridge",
        corrected_markers=(r"\b(devolv|devuelv|devolvi)\w*",),
    ),
    # Unit es-a2-busco-piso + Notion 06.11 / 11.12 («отопление входит в аренду?», «сравнивать»).
    TransferRule(
        "ru_es.est_hay", _S, _T, "ser_estar", "«есть / находится» → hay / está",
        "Рядом есть супермаркет. Метро — в пяти минутах.", "Hay un supermercado al lado. El metro está a cinco minutos.",
        {"ru": "«Рядом супермаркет» обходится без глагола, а в испанском его выбирают: "
               "есть ли вообще (новое, un / una) — hay: hay un supermercado; где находится известное "
               "(el / la) — está: el metro está al lado. Не «hay el metro», не «está un supermercado».",
         "en": "Russian often drops 'there is'; Spanish needs hay (+ un / una) for existence and "
               "está (+ el / la) for location."},
        original_markers=(r"\b(esta|estan)\s+(un|una|unos|unas|muchos|muchas)\b",
                          r"\bhay\s+(el|la|los|las|mi|tu|su|este|esta)\b"),
        corrected_markers=(r"\bhay\b", r"\b(esta|estan)\b"),
    ),
    TransferRule(
        "ru_es.mas_mejor", _S, _T, "lexical", "«более лучший» → mejor (без más)",
        "Эта квартира более лучше.", "Este piso es mejor.",
        {"ru": "mejor / peor / mayor / menor уже значат «лучше / хуже / больше / меньше» — más перед ними "
               "не ставят, как не говорят «более лучше».",
         "en": "Mejor, peor, mayor, menor are already comparatives: no más before them."},
        original_markers=(r"\bmas\s+(mejor|peor|mayor|menor)\w*",),
        corrected_markers=(r"\b(mejor|peor|mayor|menor)\w*",),
    ),
    TransferRule(
        "ru_es.nado", _S, _T, "lexical", "«мне надо / нужно» → tengo que / hay que + инфинитив",
        "Мне надо посмотреть квартиру. Что нужно заплатить?", "Tengo que ver el piso. ¿Qué hay que pagar?",
        {"ru": "«Надо / нужно» — безличное слово, в испанском его роль играет глагол: кому-то конкретно — "
               "tener que (tengo que ver, не «tengo ver»), всем как правило — hay que (hay que pagar la fianza).",
         "en": "Obligation is tener que + infinitive (que is required) or impersonal hay que."},
        original_markers=(r"\b(tengo|tienes|tiene|tenemos|teneis|tienen)\s+(?!que\b)\w+(ar|er|ir)\b",
                          r"\bhay\s+(?!que\b)\w+(ar|er|ir)\b"),
        corrected_markers=(r"\b(tengo|tienes|tiene|tenemos|teneis|tienen|hay)\s+que\b",),
    ),
    # Unit es-b1-secretaria (roadmap 4.3 seed «university secretariat»).
    TransferRule(
        "ru_es.dayte", _S, _T, "register", "«Дайте / я хочу справку» → ¿Podría…? / Quería…",
        "Дайте справку. Я хочу справку о зачислении.", "¿Me podría dar un certificado? Quería pedir un certificado.",
        {"ru": "По-русски «Дайте…» и «Я хочу…» в окошке звучат нормально, а в испанском офисе "
               "Deme… и Quiero… звучат как требование — нужна смягчённая форма.",
         "en": "Russian service requests are direct (imperative, «I want»); Spanish offices expect "
               "¿Podría…? / Quería… / Me gustaría…."},
        original_markers=(r"\b(quiero|deme|dame|necesito)\b",),
        corrected_markers=(r"\b(podria|podrias|queria|quisiera|gustaria)\b",),
    ),
    TransferRule(
        "ru_es.chtoby_past", _S, _T, "mood", "«нужно, чтобы подписали» → necesito que firme",
        "Мне нужно, чтобы вы подписали заявление.", "Necesito que me firme la solicitud.",
        {"ru": "В русском после «чтобы» глагол в прошедшем (чтобы подписали), а в испанском после "
               "necesito / pido / quiero que — presente de subjuntivo: necesito que me firme, а не «firmó». "
               "Если делаешь сам — инфинитив: necesito firmar.",
         "en": "Russian «чтобы» takes a past-tense form; Spanish necesito que takes the present subjunctive."},
        original_markers=(r"\b(necesit|pid|ped|quier|quer)\w*\s+que\s+(me\s+|te\s+|le\s+|nos\s+|les\s+|lo\s+|la\s+)?\w+(o|aste|io|aron|ieron|aba|ia)\b",),
        corrected_markers=(r"\bque\b",),
    ),
    TransferRule(
        "ru_es.cherez", _S, _T, "preposition", "«через неделю» → dentro de una semana",
        "Будет готово через три дня.", "Estará listo dentro de tres días.",
        {"ru": "Русское «через» во времени — dentro de (или en): dentro de tres días. A través de — "
               "«сквозь, через» в пространстве: a través de la ventana.",
         "en": "Russian «через» + time is dentro de / en, not a través de (= through, across)."},
        original_markers=(r"\ba traves de\s+(un|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|quince|veinte|\d+)\s+(dia|dias|semana|semanas|mes|meses|hora|horas|minuto|minutos|ano|anos)\b", r"\bpor\s+(un|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|quince|veinte|\d+)\s+(dia|dias|semana|semanas|mes|meses|hora|horas|minuto|minutos|ano|anos)\b"),
        corrected_markers=(r"\b(dentro de|en)\s+(un|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|quince|veinte|\d+)\s+(dia|dias|semana|semanas|mes|meses|hora|horas|minuto|minutos|ano|anos)\b",),
    ),
    # Unit es-a2-tienda-movil (roadmap 4.3 seed «phone / SIM shop»).
    TransferRule(
        "ru_es.rabotat", _S, _T, "lexical", "«не работает» (техника) → no funciona",
        "У меня не работает интернет.", "No me funciona internet.",
        {"ru": "Про технику — funcionar: no me funciona el móvil. Trabajar — только про людей и их работу, "
               "хотя по-русски в обоих случаях «работает».",
         "en": "Russian «работать» covers people and machines; Spanish machines funcionan, "
               "people trabajan."},
        original_markers=(r"\b(no\s+)?(me\s+|te\s+|le\s+)?trabaj(a|an|aba|aban|o)\b",),
        corrected_markers=(r"\bfuncion(a|an|aba|aban|o)\b",),
    ),
    TransferRule(
        "ru_es.mozhno", _S, _T, "clitic", "«можно заплатить?» → ¿se puede pagar?",
        "Можно заплатить картой? Что нужно для договора?", "¿Se puede pagar con tarjeta? ¿Qué se necesita?",
        {"ru": "Безличные «можно / нужно» по-русски без местоимения; в испанском нужно se: "
               "¿se puede pagar…?, ¿qué se necesita…? Без se ¿puede pagar? — «Вы можете заплатить?».",
         "en": "Russian impersonal «можно / нужно» has no pronoun; Spanish needs se: ¿se puede…?"},
        original_markers=(r"(?<!\bse )\b(puede|necesita|necesitan)\s+(pagar|hacer|cambiar|usar|ver|entrar|aparcar|firmar|traer|para)\b",
                          r"^[^a-z]*(que|que cosa)\s+necesita\b"),
        corrected_markers=(r"\bse\s+(puede|necesita|necesitan|paga)\b",),
    ),
    TransferRule(
        "ru_es.v_mesyac", _S, _T, "preposition", "«15 евро в месяц» → quince euros al mes",
        "Тариф стоит 15 евро в месяц.", "La tarifa cuesta quince euros al mes.",
        {"ru": "«В месяц / в день / в неделю» про цену или частоту — al mes, al día, a la semana "
               "(можно por mes), а не en mes: en un mes — «за месяц, в течение месяца».",
         "en": "Russian «в месяц» is al mes / por mes in Spanish, not en mes."},
        original_markers=(r"\b(euros?|centimos?|gigas?|veces)\s+(en|a)\s+(el\s+|un\s+)?(mes|dia|semana|ano)\b",),
        corrected_markers=(r"\b(al|por)\s+(mes|dia|ano)\b", r"\b(a la|por)\s+semana\b"),
    ),
)
