"""Error injectors for the L.8 (a) dataset: turn a correct Spanish sentence into one with ONE
learner-like error. Each injector is tied to a category of the correction contract
(core.feedback.ERROR_CATEGORIES) and, for transfer errors, to a rule of the transfer maps
(core/pedagogy/l1_maps), whose note becomes the explanation. Patterns come from the maps
(morphosyntax.md §7: RU→ES difficulty map), Roman's real errors (docs/learner/roman-spanish.md:
patterns only, his sentences are held out) and universal A2 slips (accents, agreement).

Pure functions: `inject(injector, sentence)` → the erroneous sentence or None (pattern absent).
Only the first match is changed, so every example has exactly one error."""
import re
from dataclasses import dataclass
from typing import Callable, Optional, Tuple, Union

Repl = Union[str, Callable[[re.Match], str]]


@dataclass(frozen=True)
class Injector:
    id: str
    category: str               # core.feedback.ERROR_CATEGORIES
    rule_id: Optional[str]      # transfer-map rule (its source language = transfer_source); None = not transfer
    pattern: str                # regex on the correct sentence
    repl: Repl
    evidence: str               # where the pattern comes from
    flags: int = re.IGNORECASE
    note: Tuple[str, str] = ("", "")   # (ru, en) explanation when rule_id is None

    @property
    def source(self) -> Optional[str]:
        return self.rule_id.split("_", 1)[0] if self.rule_id else None


def _keep_case(word: str, like: str) -> str:
    return word[:1].upper() + word[1:] if like[:1].isupper() else word


def _map(table: dict) -> Callable[[re.Match], str]:
    def repl(m: re.Match) -> str:
        found = m.group(0)
        return _keep_case(table[found.lower()], found)
    return repl


_ESTAR_SER = {"estoy": "soy", "estás": "eres", "está": "es", "estamos": "somos", "estáis": "sois", "están": "son"}
_STATE = r"(?=\s+(?:muy\s+)?(?:en|cansad|enferm|abiert|cerrad|rot|ocupad|lejos|cerca|aquí|allí|bien|mal)\w*)"
_GENDER_MA = {"el": "la", "un": "una", "este": "esta", "del": "de la", "al": "a la"}
_ACCENTED = "áéíóú"
_PLAIN = "aeiou"
_FEM_ADJ = ("nueva", "bonita", "pasada", "pequeña", "rota", "abierta", "cerrada", "buena", "mala", "española",
            "fría", "tranquila", "barata", "cara", "próxima", "sanitaria", "vieja", "limpia")


def _strip_accent(m: re.Match) -> str:
    w = m.group(0)
    return "".join(_PLAIN[_ACCENTED.index(c)] if c in _ACCENTED else c for c in w)


def _fem_to_masc(m: re.Match) -> str:
    return m.group(1) + m.group(2)[:-1] + "o"


INJECTORS: Tuple[Injector, ...] = (
    # --- Russian ------------------------------------------------------------------------------
    Injector("ru-article-after-prep", "article", "ru_es.article",
             r"\b(?:(de|en|a|con|por|para)\s+(el|la|los|las)|(del|al))\s+(?=[a-záéíóúñ])",
             lambda m: (_keep_case({"del": "de", "al": "a"}[m.group(3).lower()], m.group(3)) + " ") if m.group(3)
             else m.group(1) + " ",
             "morphosyntax §7 (no articles in RU); eval syn-article-2"),
    Injector("ru-gender-ma", "gender", "ru_es.gender_ma",
             r"\b(?:el|un|este|del|al)(?=\s+(?:problema|tema|sistema|programa|mapa)\b)", _map(_GENDER_MA),
             "morphosyntax §7 (gender mismatch)"),
    Injector("ru-gender-la-el", "gender", "ru_es.gender_mismatch",
             r"\b(?:la|una)(?=\s+(?:leche|carne|nariz|calefacción)\b)", _map({"la": "el", "una": "un"}),
             "morphosyntax §7; Roman: calefacción 06.11, leche 07.11"),
    Injector("ru-gender-el-la", "gender", "ru_es.gender_mismatch",
             r"\b(?:el|un)(?=\s+(?:coche|árbol|dolor|viaje|piso)\b)", _map({"el": "la", "un": "una"}),
             "morphosyntax §7 (машина ж. р. → el coche)"),
    Injector("ru-estar-ser", "ser_estar", "ru_es.ser_estar",
             r"\b(?:estoy|estás|está|estamos|estáis|están)\b" + _STATE, _map(_ESTAR_SER),
             "morphosyntax §7 (one «быть»)"),
    Injector("ru-miedo-de", "preposition", "ru_es.miedo", r"\b(miedo)\s+(?:de|a)\s+", r"\1 ",
             "Roman 11.12 «бояться»"),
    Injector("ru-pensar-de", "preposition", "ru_es.pensar_en", r"\b((?:pens|piens)\w*)\s+en\b", r"\1 de",
             "transfer map ru_es.pensar_en (думать о)"),
    Injector("ru-duelen", "agreement", "ru_es.bolit", r"\b(me|te|le|nos)\s+duelen\b", r"\1 duele",
             "unit es-a2-centro-de-salud; ru_es.bolit"),
    Injector("ru-devolver", "lexical", "ru_es.vernut", r"\bdevolver\b", "volver", "Roman 11.12 «обратно»"),
    Injector("ru-toallitas", "lexical", "ru_es.salfetki", r"\btoallitas(\s+húmedas)?\b", "servilletas húmedas",
             "Roman 07.12 «салфетки»"),
    Injector("ru-hablar-bajo", "lexical", "ru_es.tikho", r"\b((?:habl|dec)\w*\s+(?:más\s+)?)baj(?:o|ito)\b",
             r"\1silencioso", "Roman 27.12 «тихо»"),
    # --- English ------------------------------------------------------------------------------
    Injector("en-estar-ser", "ser_estar", "en_es.to_be",
             r"\b(?:estoy|estás|está|estamos|estáis|están)\b" + _STATE, _map(_ESTAR_SER), "one 'to be'"),
    Injector("en-cola-linea", "lexical", "en_es.linea_cola", r"\bla\s+cola\b", "la línea", "Roman 2026-10 (queue)"),
    Injector("en-biblioteca", "lexical", "en_es.libreria", r"\bbiblioteca\b", "librería", "false friend library"),
    Injector("en-en-realidad", "lexical", "en_es.actualmente", r"\ben realidad\b", "actualmente", "actually"),
    Injector("en-posible", "spelling_accent", "en_es.double_consonant", r"\bposible\b", "possible",
             "Roman 2026-10 (possible)"),
    Injector("en-pensar-sobre", "preposition", "en_es.think_of", r"\b((?:pens|piens)\w*)\s+en\b", r"\1 sobre",
             "think about"),
    Injector("en-depender-en", "preposition", "en_es.depend_on", r"\b(depend\w*)\s+de\b", r"\1 en", "depend on"),
    Injector("en-mas-que-number", "preposition", "en_es.more_than",
             r"\bmás\s+de(?=\s+(?:\d|dos|tres|cuatro|cinco|seis|diez|cien|mil|media|una?\b))", "más que",
             "more than 700"),
    Injector("en-desde-hace-por", "preposition", "en_es.for_duration", r"\bdesde\s+hace\b", "por",
             "for three days"),
    # --- Italian ------------------------------------------------------------------------------
    Injector("it-mas-que-de", "preposition", "it_es.piu_di", r"\b(más|menos)\s+(\w+)\s+que\b", r"\1 \2 de",
             "più grande di"),
    Injector("it-dentro-de", "preposition", "it_es.fra", r"\bdentro\s+de\b", "entre", "fra tre giorni"),
    # --- any learner (not transfer) ---------------------------------------------------------------
    Injector("any-accent", "spelling_accent", None, r"\b[a-zñ]*[áéíóú][a-zñ]*\b", _strip_accent,
             "contract: missing accents are spelling_accent", flags=0,
             note=("Здесь нужна тильда (ударение на письме).", "This word needs its written accent.")),
    Injector("any-inverted-question", "spelling_accent", None, r"¿", "",
             "contract: missing ¿ counts", flags=0,
             note=("В начале вопроса в испанском ставится ¿.", "Spanish questions open with ¿.")),
    Injector("any-adj-agreement", "agreement", None,
             r"\b((?:la|una|esta)\s+\w+a\s+)(" + "|".join(_FEM_ADJ) + r")\b", _fem_to_masc,
             "A2 agreement slips (any L1)",
             note=("Прилагательное согласуется с существительным в роде: существительное женского рода — "
                   "окончание -a.", "The adjective agrees with the feminine noun: -a.")),
)


def inject(inj: Injector, sentence: str) -> Optional[str]:
    """The sentence with one error from this injector, or None when its pattern is absent."""
    out = re.sub(inj.pattern, inj.repl, sentence, count=1, flags=inj.flags)
    out = re.sub(r"\b([Dd]e|[Aa]) el\b", r"\1l", out)   # de el → del, a el → al
    out = re.sub(r"\s{2,}", " ", out).strip()
    return out if out != sentence else None
