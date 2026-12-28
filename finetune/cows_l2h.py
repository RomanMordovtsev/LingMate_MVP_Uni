"""
Roadmap L.8 (a) slice 2: real learner errors from the COWS-L2H corpus (UC Davis, Apache-2.0).

    git clone --depth 1 https://github.com/ucdaviscl/cowsl2h.git D:\\data\\cowsl2h
    python -m finetune.dataset --cows D:\\data\\cowsl2h --out finetune/data/es.jsonl

The corpus has short essays of university learners with a holistic correction by an instructor
(`essay` / `corrected1` in csv/*.csv). Roman 2026-12-27: more data from learner corpora, not
generated sentences. This module turns an essay and its correction into sentence pairs:

- sentences are aligned in order (best similarity in a small window, ≥ 0.6);
- a pair whose only difference is ONE word-level edit becomes an error example, if the edit can be
  put into a category of the correction contract without an LLM (accent, article, gender, agreement,
  ser / estar, preposition, clitic, preterite / imperfect). Anything else — rewrites, dropped subject
  pronouns, word swaps that may be style, punctuation only — is dropped and counted, never guessed:
  the false-positive target (≤ 5 %) needs clean labels more than many labels;
- an unchanged sentence of an essay the instructor did correct is a clean example (correction null).

Only L2 learners (courses SPA 1–24) with English as L1 are used: their L1 is known and their
errors are relevant to Roman, whose errors often come from English (docs/learner/roman-spanish.md).
The example goes to an English-L1 learner or to Roman's profile (RU L1 who knows EN), by hash.
`is_transfer` stays false: the corpus does not say why an error was made.
Nothing of the corpus is committed: Roman clones it locally; when a dataset or model built from it
is shared, the Apache-2.0 licence and the attribution go with it (docs/models/learner-corpora-2026-12-27.md).
No metadata beyond course and L1 is read (no age, gender, home languages).
"""
import csv
import difflib
import hashlib
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Optional, Set, Tuple

PROMPTS = {
    "famous": "Texto: una persona famosa", "vacation": "Texto: tus vacaciones perfectas",
    "special": "Texto: una persona especial en tu vida", "terrible": "Texto: una historia terrible",
    "yourself": "Texto: descríbete", "beautiful": "Texto: una historia bonita",
    "place_you_dislike": "Texto: un lugar que no te gusta", "chaplin": "Texto: una escena de Chaplin",
}
L2_COURSES = range(1, 25)          # SPA 1–24 = L2 learners; 31–33 = heritage speakers
MIN_WORDS, MAX_WORDS = 3, 40
ROMAN = {"native_language": "ru", "known": ["en", "it"]}
ENGLISH_L1 = {"native_language": "en", "known": []}

_SER = {"ser", "soy", "eres", "es", "somos", "sois", "son", "era", "eras", "éramos", "eran", "fue", "fui", "fuiste",
        "fueron", "fuimos", "sea", "sean", "sido", "siendo"}
_ESTAR = {"estar", "estoy", "estás", "está", "estamos", "estáis", "están", "estaba", "estabas", "estábamos",
          "estaban", "estuvo", "estuve", "estuviste", "estuvieron", "esté", "estén", "estado", "estando"}
_PREPOSITIONS = {"a", "al", "ante", "con", "contra", "de", "del", "desde", "durante", "en", "entre", "hacia", "hasta",
                 "para", "por", "sin", "sobre", "tras"}
# article → (definite, feminine, plural); del / al are handled as prepositions
_ARTICLES = {"el": (1, 0, 0), "la": (1, 1, 0), "los": (1, 0, 1), "las": (1, 1, 1),
             "un": (0, 0, 0), "una": (0, 1, 0), "unos": (0, 0, 1), "unas": (0, 1, 1)}
# 3rd-person object pronouns only: me → le or nos → me changes who is meant (content, not an error);
# not la / las, which are also articles
_CLITICS = {"se", "le", "les", "lo", "los"}
_IMPERFECT = re.compile(r"(aba|abas|ábamos|aban|ía|ías|íamos|ían)$")
_CONDITIONAL = re.compile(r"(ar|er|ir)(ía|ías|íamos|ían)$")   # viajaría; also quería (rare loss)
_PRETERITE = re.compile(r"(é|aste|ó|aron|í|iste|ió|ieron|isteis|asteis)$")

EXPLANATIONS = {
    "spelling_accent": ("Ударение или написание: в этом слове нужна другая буква или тильда.",
                        "Spelling or accent: this word needs a different letter or written accent."),
    "article": ("Артикль: здесь нужен другой артикль (или он нужен / не нужен вовсе).",
                "Article: a different article is needed here (or one is missing / not needed)."),
    "gender": ("Род: у этого существительного другой род, артикль меняется вместе с ним.",
               "Gender: this noun has the other gender, so the article changes with it."),
    "agreement": ("Согласование: окончание должно совпадать по роду и числу со словом, к которому оно относится.",
                  "Agreement: the ending must match the noun in gender and number."),
    "ser_estar": ("Ser или estar: ser — что это / какое по сути, estar — где и в каком состоянии.",
                  "Ser or estar: ser for what something is, estar for where it is and how it is now."),
    "preposition": ("Предлог: в этом сочетании по-испански другой предлог.",
                    "Preposition: Spanish uses a different preposition in this phrase."),
    "clitic": ("Местоимение: здесь нужна другая форма (lo / le / se …).",
               "Pronoun: a different object pronoun is needed here (lo / le / se …)."),
    "tense_aspect": ("Вид в прошлом: законченное действие — indefinido, фон или привычка — imperfecto.",
                     "Past aspect: a completed event takes the preterite, background or habit the imperfect."),
}


def fold(text: str) -> str:
    text = unicodedata.normalize("NFD", text.lower())
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


def _key(text: str) -> str:
    return re.sub(r"[^\w]+", " ", fold(text)).strip()


def _hash(text: str) -> int:
    return int(hashlib.sha1(text.encode("utf-8")).hexdigest()[:8], 16)


def sentences(text: str) -> List[str]:
    text = re.sub(r"\s+", " ", (text or "").replace("\u00a0", " ").replace("\ufeff", "")).strip()
    parts = re.split(r"(?<=[.!?])\s+(?=[¿¡\"«(]?[A-ZÁÉÍÓÚÑ])", text)
    return [p.strip() for p in parts if p.strip()]


def align(src: List[str], tgt: List[str], window: int = 2, min_ratio: float = 0.6) -> List[Tuple[str, str]]:
    """Monotonic sentence alignment: each source sentence takes the most similar of the next
    `window` + 1 target sentences; sentences without a match (merged, split, rewritten) are skipped."""
    pairs, j = [], 0
    for s in src:
        best, best_k = 0.0, -1
        for k in range(j, min(len(tgt), j + window + 1)):
            r = difflib.SequenceMatcher(None, s, tgt[k], autojunk=False).ratio()
            if r > best:
                best, best_k = r, k
        if best_k >= 0 and best >= min_ratio:
            pairs.append((s, tgt[best_k]))
            j = best_k + 1
    return pairs


def _words(text: str) -> List[str]:
    return re.findall(r"\w+", text)


def edits(wrong: str, right: str) -> List[Tuple[List[str], List[str], str, str]]:
    """Word-level edits: (wrong words, right words, shown original, shown correction). Punctuation is
    ignored; when a word is only added or dropped, the shown span takes one word of context."""
    a, b = _words(wrong), _words(right)
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        lo_a, hi_a, lo_b, hi_b = i1, i2, j1, j2
        if i1 == i2 or j1 == j2:
            if i1 > 0:
                lo_a, lo_b = i1 - 1, j1 - 1
            else:
                hi_a, hi_b = i2 + 1, j2 + 1
        out.append((a[i1:i2], b[j1:j2], " ".join(a[lo_a:hi_a]), " ".join(b[lo_b:hi_b])))
    return out


def classify(wrong: List[str], right: List[str], *_: Any) -> Optional[str]:
    """Contract category of one edit, or None when it cannot be told without an LLM."""
    a, b = [w.lower() for w in wrong], [w.lower() for w in right]
    if len(a) > 2 or len(b) > 2:
        return None
    if a and b and len(a) == len(b) and [fold(w) for w in a] == [fold(w) for w in b]:
        return "spelling_accent" if a != b else None          # case only → not an error we teach
    if len(a) == 1 and len(b) == 1:
        x, y = a[0], b[0]
        if (x in _SER and y in _ESTAR) or (x in _ESTAR and y in _SER):
            return "ser_estar"
        if x in _ARTICLES and y in _ARTICLES:
            ax, ay = _ARTICLES[x], _ARTICLES[y]
            return "gender" if ax[0] == ay[0] and ax[2] == ay[2] else "article"
        if x in _PREPOSITIONS and y in _PREPOSITIONS:
            return "preposition"
        if x in _CLITICS and y in _CLITICS:
            return "clitic"
        fx, fy = fold(x), fold(y)
        if any(_CONDITIONAL.search(w) for w in (x, y)):
            return None                                         # viajaría → viajaré: not past aspect
        ends = re.compile(r"[oa]s?$")
        if (min(len(fx), len(fy)) > 3 and not any(re.search(r"[áéíóú]$", w) for w in (x, y)) and ends.search(fx) and ends.search(fy)
                and ends.sub("", fx) == ends.sub("", fy)):
            return "agreement"                                  # bonito → bonita, nuevos → nuevas
        if len(fx) > 4 and len(fy) > 4 and fx[:3] == fy[:3] and (
                (_IMPERFECT.search(x) and _PRETERITE.search(y) and not _IMPERFECT.search(y)) or
                (_IMPERFECT.search(y) and _PRETERITE.search(x) and not _IMPERFECT.search(x))):
            return "tense_aspect"
        return None
    one = a or b
    if len(one) == 1 and not (a and b):                       # a word added or dropped
        w = one[0]
        if w in _ARTICLES:
            return "article"
        if w in _PREPOSITIONS:
            return "preposition"
    return None


def _course(text: str) -> Optional[int]:
    m = re.search(r"(\d+)", text or "")
    return int(m.group(1)) if m else None


def load_essays(root: Path) -> Iterator[Dict[str, str]]:
    """Essays with an instructor correction from csv/*.csv; only course, L1, prompt and the texts."""
    csv.field_size_limit(10 ** 8)
    for path in sorted((Path(root) / "csv").glob("*.csv")):
        with path.open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                essay, corrected = (row.get("essay") or "").strip(), (row.get("corrected1") or "").strip()
                if essay and corrected:
                    yield {"id": str(row.get("id") or ""), "prompt": row.get("prompt") or path.name.split(".")[0],
                           "quarter": row.get("quarter") or "", "course": row.get("course") or "",
                           "l1": (row.get("l1 language") or "").strip().lower(), "essay": essay,
                           "corrected": corrected}


def build(essays: Iterable[Dict[str, str]], heldout: Set[str], dev_every: int = 10,
          clean_per_error: float = 1.0) -> Tuple[List[Dict[str, Any]], Counter]:
    """Rows in the schema of finetune.dataset.build (ids are given by the caller) + counts of what
    was kept and dropped, so the report shows how much of the corpus the rules can use."""
    errors, cleans, seen = [], [], set()
    counts: Counter = Counter()
    for essay in essays:
        counts["essays"] += 1
        course = _course(essay["course"])
        if course not in L2_COURSES or essay["l1"] != "english":
            counts["essays skipped: not L2 or L1 not English"] += 1
            continue
        counts["essays used"] += 1
        split = "dev" if _hash(essay["id"] or essay["essay"]) % dev_every == 0 else "train"
        base_ref = f"cows-l2h:{essay['prompt']}.{essay['quarter']}#{essay['id']}"
        situation = PROMPTS.get(essay["prompt"], essay["prompt"])
        for n, (wrong, right) in enumerate(align(sentences(essay["essay"]), sentences(essay["corrected"]))):
            counts["sentence pairs"] += 1
            if not MIN_WORDS <= len(wrong.split()) <= MAX_WORDS or _key(wrong) in seen:
                counts["dropped: length or duplicate"] += 1
                continue
            if "*" in wrong + right:                                  # anonymised *CITY*, *NAME* …
                counts["dropped: anonymised placeholder"] += 1
                continue
            if _key(wrong) in heldout or _key(right) in heldout:
                counts["dropped: eval case"] += 1
                continue
            seen.add(_key(wrong))
            base = {"source": f"{base_ref}.s{n}", "situation": situation, "target": "es", "split": split,
                    "acceptable": [right], "injector": "cows-l2h", "rule_id": None, "course": essay["course"]}
            found = edits(wrong, right)
            if not found:
                if wrong == right:
                    cleans.append({**base, "original": wrong, "error_categories": [], "correction": None})
                else:
                    counts["dropped: punctuation or spacing only"] += 1
                continue
            if len(found) > 1:
                counts["dropped: more than one edit"] += 1
                continue
            category = classify(*found[0])
            if category is None:
                counts["dropped: edit not classified (style, word choice, pronoun …)"] += 1
                continue
            learner = ROMAN if _hash(wrong) % 2 else ENGLISH_L1
            lang = 0 if learner["native_language"] == "ru" else 1
            original, corrected = found[0][2], found[0][3]
            errors.append({**base, **learner, "original": wrong, "error_categories": [category], "correction": {
                "original": original, "corrected": corrected, "error_category": category, "cf_type": "recast",
                "is_transfer": False, "transfer_source": None, "transfer_evidence": None,
                "explanation": EXPLANATIONS[category][lang]}})
    # clean examples: as many as errors (by hash, deterministic), each for both profiles' languages by hash
    cleans.sort(key=lambda r: _hash(r["original"]))
    cleans = cleans[:int(len(errors) * clean_per_error)]
    for r in cleans:
        r.update(ROMAN if _hash(r["original"] + "p") % 2 else ENGLISH_L1)
    counts["error examples"], counts["clean examples"] = len(errors), len(cleans)
    return errors + sorted(cleans, key=lambda r: r["source"]), counts
