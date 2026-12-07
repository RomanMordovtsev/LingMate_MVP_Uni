"""Verify the model's «influence of <language>» claim before the learner sees it
(docs/feedback/2026-12-05 §1).

Roman saw «род, влияние русского» on *El matemática* (Russian «математика» is feminine
too, so Russian does not explain the error) and «влияние английского» on a word-order
choice Russian shares. Transfer is one source of errors, not the only one: learners
of any L1 also overgeneralise and follow developmental sequences (sla.md §4 Ortega:
transfer *and* overgeneralisation; §9 developmental sequences). So a transfer tag is
shown only with evidence:

- ``gender``: a small noun-gender table (es vs ru / it; English has no grammatical
  gender). Same gender in the claimed language → no transfer from it; a different
  gender in a known language → confirmed from that language.
- every category: a rule of the transfer map (``core/pedagogy/l1_maps``) matches the
  correction (word markers, or a category-level contrast from the L1).
- ``lexical`` without a map rule: the model must name the source-language words the error
  copies (``transfer_evidence``); a false friend is confirmed when the learner's word has
  their form (apply → *aplicar*). Roman 2026-12-06: always check, no «maybe» tags.
- otherwise the flag is removed (``is_transfer`` false, no source); for gender the UI says
  why («не из-за русского: род тот же»).

The result is recorded in ``correction["transfer_check"]``:
``{"status": "confirmed" | "rejected", "basis", "claimed", ...}``.
Pure, no I/O.
"""
import difflib
import re
from typing import Any, Dict, List, Optional

from . import l1_maps

# Folded Spanish noun → gender in es / ru / it ("m", "f", "n"). Only nouns we are sure of;
# an unknown noun falls back to the transfer map. Russian: the everyday translation.
NOUN_GENDER: Dict[str, Dict[str, str]] = {
    # same gender in Russian → a Russian speaker's error here is not Russian transfer
    "matematica": {"es": "f", "ru": "f", "it": "f"},   # математика
    "matematicas": {"es": "f", "ru": "f", "it": "f"},
    "postal": {"es": "f", "ru": "f", "it": "f"},       # открытка, cartolina
    "calle": {"es": "f", "ru": "f", "it": "f"},        # улица, strada
    "sal": {"es": "f", "ru": "f", "it": "m"},          # соль, sale
    "sangre": {"es": "f", "ru": "f", "it": "m"},       # кровь, sangue
    "informacion": {"es": "f", "ru": "f", "it": "f"},  # информация
    "musica": {"es": "f", "ru": "f", "it": "f"},
    "noche": {"es": "f", "ru": "f", "it": "f"},
    "semana": {"es": "f", "ru": "f", "it": "f"},
    "mano": {"es": "f", "ru": "f", "it": "f"},         # рука
    "puerta": {"es": "f", "ru": "f", "it": "f"},       # дверь
    "agua": {"es": "f", "ru": "f", "it": "f"},         # вода (el agua: article only)
    "habitacion": {"es": "f", "ru": "f", "it": "f"},   # комната, camera
    "empresa": {"es": "f", "ru": "f", "it": "f"},      # компания, azienda
    "cola": {"es": "f", "ru": "f", "it": "f"},         # очередь, coda
    "caja": {"es": "f", "ru": "f", "it": "f"},         # касса, cassa
    "cama": {"es": "f", "ru": "f", "it": "m"},         # кровать, letto
    "percha": {"es": "f", "ru": "f", "it": "f"},       # вешалка, gruccia
    "dia": {"es": "m", "ru": "m", "it": "m"},          # день
    "idioma": {"es": "m", "ru": "m", "it": "f"},       # язык, lingua
    "clima": {"es": "m", "ru": "m", "it": "m"},        # климат
    "garaje": {"es": "m", "ru": "m", "it": "m"},       # гараж
    "cero": {"es": "m", "ru": "m", "it": "m"},         # ноль
    "cafe": {"es": "m", "ru": "m", "it": "m"},         # кофе
    "te": {"es": "m", "ru": "m", "it": "m"},           # чай
    "pan": {"es": "m", "ru": "m", "it": "m"},          # хлеб
    "queso": {"es": "m", "ru": "m", "it": "m"},        # сыр
    "banco": {"es": "m", "ru": "m", "it": "f"},        # банк, banca
    "examen": {"es": "m", "ru": "m", "it": "m"},       # экзамен
    "medico": {"es": "m", "ru": "m", "it": "m"},       # врач
    # different gender in Russian → Russian transfer is plausible
    "leche": {"es": "f", "ru": "n", "it": "m"},        # молоко, latte
    "carne": {"es": "f", "ru": "n", "it": "f"},        # мясо
    "miel": {"es": "f", "ru": "m", "it": "m"},         # мёд
    "nariz": {"es": "f", "ru": "m", "it": "m"},        # нос, naso
    "calefaccion": {"es": "f", "ru": "n", "it": "m"},  # отопление, riscaldamento
    "leccion": {"es": "f", "ru": "m", "it": "f"},      # урок
    "clase": {"es": "f", "ru": "n", "it": "f"},        # занятие
    "foto": {"es": "f", "ru": "n", "it": "f"},         # фото
    "ventana": {"es": "f", "ru": "n", "it": "f"},      # окно, finestra
    "cerveza": {"es": "f", "ru": "n", "it": "f"},      # пиво, birra
    "universidad": {"es": "f", "ru": "m", "it": "f"},  # университет
    "ciudad": {"es": "f", "ru": "m", "it": "f"},       # город, città
    "casa": {"es": "f", "ru": "m", "it": "f"},         # дом
    "mesa": {"es": "f", "ru": "m", "it": "m"},         # стол, tavolo
    "silla": {"es": "f", "ru": "m", "it": "f"},        # стул, sedia
    "fruta": {"es": "f", "ru": "m", "it": "f"},        # фрукт
    "mochila": {"es": "f", "ru": "m", "it": "m"},      # рюкзак, zaino
    "asignatura": {"es": "f", "ru": "m", "it": "f"},   # предмет, materia
    "basura": {"es": "f", "ru": "m", "it": "f"},       # мусор, spazzatura
    "cuenta": {"es": "f", "ru": "m", "it": "m"},       # счёт, conto
    "direccion": {"es": "f", "ru": "m", "it": "m"},    # адрес, indirizzo
    "vez": {"es": "f", "ru": "m", "it": "f"},          # раз, volta
    "coche": {"es": "m", "ru": "f", "it": "f"},        # машина, macchina
    "arbol": {"es": "m", "ru": "n", "it": "m"},        # дерево
    "dolor": {"es": "m", "ru": "f", "it": "m"},        # боль
    "viaje": {"es": "m", "ru": "f", "it": "m"},        # поездка
    "problema": {"es": "m", "ru": "f", "it": "m"},     # проблема
    "tema": {"es": "m", "ru": "f", "it": "m"},         # тема
    "sistema": {"es": "m", "ru": "f", "it": "m"},      # система
    "programa": {"es": "m", "ru": "f", "it": "m"},     # программа
    "mapa": {"es": "m", "ru": "f", "it": "f"},         # карта, mappa
    "planeta": {"es": "m", "ru": "f", "it": "m"},      # планета
    "pais": {"es": "m", "ru": "f", "it": "m"},         # страна
    "libro": {"es": "m", "ru": "f", "it": "m"},        # книга
    "trabajo": {"es": "m", "ru": "f", "it": "m"},      # работа, lavoro
    "piso": {"es": "m", "ru": "f", "it": "m"},         # квартира, appartamento
    "vino": {"es": "m", "ru": "n", "it": "m"},         # вино
    "asiento": {"es": "m", "ru": "n", "it": "m"},      # сиденье, sedile
}

# Languages without grammatical gender on nouns: a gender error never comes from them.
GENDERLESS = {"en", "tr"}

_WORD = re.compile(r"[a-zñ]+")


def _gender_noun(original: str, corrected: str) -> Optional[str]:
    """The noun whose gender the correction is about: a table noun in the corrected
    text whose preceding word changed (el → la), else the only table noun there."""
    cor = _WORD.findall(l1_maps.fold(corrected))
    orig = _WORD.findall(l1_maps.fold(original))
    found: List[str] = []
    for i, word in enumerate(cor):
        key = word if word in NOUN_GENDER else (word[:-1] if word.endswith("s") and word[:-1] in NOUN_GENDER else None)
        if not key:
            continue
        found.append(key)
        if word in orig and i > 0:
            j = orig.index(word)
            if j == 0 or orig[j - 1] != cor[i - 1]:
                return key
    return found[0] if len(set(found)) == 1 else None


_CYR = dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюя",
                ["a", "b", "v", "g", "d", "e", "e", "zh", "z", "i", "i", "k", "l", "m", "n", "o", "p", "r", "s",
                 "t", "u", "f", "kh", "ts", "ch", "sh", "sch", "", "y", "", "e", "yu", "ya"]))


def _shape(word: str) -> str:
    """Spelling-neutral form for comparing words across languages (капитальный ~ capital)."""
    w = "".join(_CYR.get(ch, ch) for ch in word)
    for a, b in (("qu", "k"), ("c", "k"), ("x", "ks"), ("z", "s"), ("v", "b"), ("y", "i"), ("j", "i")):
        w = w.replace(a, b)
    return w


def _looks_copied(evidence: str, original: str, corrected: str) -> bool:
    """A word the correction replaced looks like a word of the named source language
    (apply → *aplicar*, line → *línea*, капитальный → *capital*). Only the replaced words
    count; a literal translation with different words (сдавать → *dar*) cannot be confirmed."""
    ev = [_shape(w) for w in re.findall(r"[a-zа-яё]+", l1_maps.fold(evidence))]
    kept = set(_WORD.findall(l1_maps.fold(corrected)))
    changed = [_shape(w) for w in _WORD.findall(l1_maps.fold(original)) if w not in kept]
    for a in (w for w in ev if len(w) >= 4):
        for b in (w for w in changed if len(w) >= 4):
            prefix = next((i for i in range(min(len(a), len(b)), 0, -1) if a[:i] == b[:i]), 0)
            if prefix >= 4 or difflib.SequenceMatcher(None, a, b).ratio() >= 0.6:
                return True
    return False


def _set(correction: Dict[str, Any], source: Optional[str], check: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(correction)
    out["is_transfer"] = bool(source)
    out["transfer_source"] = source
    out["transfer_check"] = check
    return out


def verify_transfer(correction: Optional[Dict[str, Any]],
                    settings: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Return the correction with a checked transfer flag (see module docstring)."""
    if not correction or not correction.get("is_transfer"):
        return correction
    settings = settings or {}
    claimed = correction.get("transfer_source")
    known = l1_maps.repertoire(settings)
    if claimed and claimed not in known and not settings.get("languages"):
        known = known + [claimed]  # no language profile yet: we cannot rule the language out
    # match_rule reads the repertoire from settings: give it the same list.
    settings = dict(settings, languages=[{"code": c, "level": "L1" if i == 0 else "B1"}
                                         for i, c in enumerate(known)])
    category = correction.get("error_category")
    target = str(settings.get("target_language") or "es").lower().split("-")[0]

    if category == "gender" and target == "es":
        noun = _gender_noun(correction.get("original", ""), correction.get("corrected", ""))
        if noun:
            genders = NOUN_GENDER[noun]
            order = ([claimed] if claimed in known else []) + [s for s in known if s != claimed]
            for source in order:
                if source not in GENDERLESS and genders.get(source) and genders[source] != genders["es"]:
                    return _set(correction, source, {"status": "confirmed", "basis": "gender",
                                                     "claimed": claimed, "noun": noun})
            return _set(correction, None, {"status": "rejected", "basis": "gender", "claimed": claimed,
                                           "noun": noun, "reason": "same_gender"})

    rule = l1_maps.match_rule(correction, settings) if claimed in known else None
    if rule is None:  # a rule from another known language (word markers) or the L1's contrast
        rule = l1_maps.match_rule(dict(correction, transfer_source=None), settings)
    if rule is not None and not rule.specific and category == "lexical":
        rule = None  # "a calque from English" restates the model's claim; it is not evidence
    if rule is not None:
        return _set(correction, rule.source, {"status": "confirmed", "basis": "map",
                                              "claimed": claimed, "rule_id": rule.id})
    evidence = str(correction.get("transfer_evidence") or "")
    if category == "lexical" and claimed in known and _looks_copied(evidence, correction.get("original", ""), correction.get("corrected", "")):
        # false friend / cognate: the learner's word has the form of the source-language word
        return _set(correction, claimed, {"status": "confirmed", "basis": "form",
                                          "claimed": claimed, "evidence": evidence})
    return _set(correction, None, {"status": "rejected", "basis": "map", "claimed": claimed,
                                   "reason": "no_rule" if claimed in known else "unknown_language"})
