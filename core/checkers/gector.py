"""
GECToR tagger for Spanish (``proofbird/gector-bert-es``) as a second non-LLM
pre-check next to LanguageTool (roadmap 5.7, scouting 2026-12-12; Roman
2026-12-12: «пробуй»).

The model tags every word with ONE edit (``$KEEP``, ``$DELETE``, ``$REPLACE_x``,
``$APPEND_x``, ``$TRANSFORM_DIA_…`` accents, ``$TRANSFORM_SUF_old_new`` endings,
``$TRANSFORM_VERB_P3P_P3S`` person/number, ``$TRANSFORM_CASE_…``) and runs up to
five passes. BETO encoder, ONNX, CPU only, CC BY 4.0. Trained on synthetic errors
(Wikipedia + Tatoeba), never measured on learner text by its author → our eval is
the measurement. Used only by the eval harness, like LanguageTool.

Decoding follows the model's ``quickstart.py`` (v2.1.1): one label per word, read
at its first sub-token; the ``[CLS]`` token is the ``$START`` word (it can only
APPEND, e.g. ``¿``); a label counts when its probability ≥ ``min_error_prob``; the
whole sentence is kept when no word's "incorrect" probability reaches it. The
guard rules of the author's app (``gector-guards.json``) are not applied.

Files (pinned revision, ~440 MB) in ``GECTOR_MODEL_DIR`` (default
``models/gector-bert-es`` in the repo, git-ignored)::

    python -m core.checkers.gector --download     # once; needs requirements-eval.txt

Extra packages (not needed by the app): ``onnxruntime``, ``tokenizers``,
``huggingface_hub`` — see ``requirements-eval.txt``.
"""

import argparse
import difflib
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .languagetool import _PRIORITY, _RU_LABEL, CheckerError, classify
from .languagetool import _words as _lt_words

REPO_ID = "proofbird/gector-bert-es"
# 2.1.0 (run 2026-12-07-2005): model + vocabulary; later commits changed only the card.
REVISION = "245adb8f0fdbb7b850dee888d1474d5d23fa614f"
DEFAULT_DIR = Path(__file__).resolve().parents[2] / "models" / "gector-bert-es"
FILES = ["model.onnx", "config.json", "gector-meta.json", "tokenizer.json",
         "verb-form-vocab.txt", "language-rules.json", "LICENSE", "NOTICE"]
MAX_CHARS = 2000
MAX_PASSES = 5

WORD = re.compile(r"\w+(?:'\w+)?|[^\w\s]")
OPENING = set("¿¡([{“«")
CLOSING = set(".,;:!?)]}%»”")
_TERMINATOR = re.compile(r"^(.*?)([.!?]+)\s*$", re.S)


def model_dir() -> Path:
    return Path(os.getenv("GECTOR_MODEL_DIR") or DEFAULT_DIR)


def words(text: str) -> List[str]:
    return WORD.findall(text)


def spans(text: str) -> List[Tuple[int, int]]:
    return [(m.start(), m.end()) for m in WORD.finditer(text)]


# ---------------------------------------------------------------- edits

def _base(ch: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", ch.lower()) if not unicodedata.combining(c))


def apply_diacritics(word: str, spec: str) -> str:
    """``1ó2é``: the n-th letter whose base letter matches gets that accent (case kept)."""
    items = re.findall(r"(\d+)(\D)", spec)
    if not items or "".join(n + c for n, c in items) != spec:
        return word
    chars = list(word)
    for n, accented in items:
        want, seen = _base(accented), 0
        for i, ch in enumerate(chars):
            if _base(ch) == want:
                seen += 1
                if seen == int(n):
                    chars[i] = accented.upper() if ch.isupper() else accented
                    break
        else:
            return word   # bad item: leave the word unchanged (as quickstart)
    return "".join(chars)


def apply_edit(word: str, label: str, verbs: Dict[str, str]) -> str:
    """One word + its label → replacement text ("" = deleted; may hold two words)."""
    if label.startswith("$APPEND_"):
        return f"{word} {label[len('$APPEND_'):]}"
    if word == "$START" or label in ("$KEEP", "@@UNKNOWN@@"):
        return word
    if label.startswith("$REPLACE_"):
        return label[len("$REPLACE_"):]
    if label == "$DELETE":
        return ""
    if label.startswith("$TRANSFORM_SUF_"):
        old, _, new = label[len("$TRANSFORM_SUF_"):].partition("_")
        return word[: len(word) - len(old)] + new if word.endswith(old) else word
    if label.startswith("$TRANSFORM_DIA_"):
        return apply_diacritics(word, label[len("$TRANSFORM_DIA_"):])
    if label.startswith("$TRANSFORM_VERB_"):
        return verbs.get(f"{word}_{label[len('$TRANSFORM_VERB_'):]}", word)
    if label == "$TRANSFORM_CASE_CAPITAL":
        return word[:1].upper() + word[1:].lower()
    if label == "$TRANSFORM_CASE_LOWER":
        return word.lower()
    if label == "$TRANSFORM_CASE_UPPER":
        return word.upper()
    return word


def load_verbs(lines: Sequence[str]) -> Dict[str, str]:
    """``verb-form-vocab.txt`` lines ``son_es:P3P_P3S`` → ``{"son_P3P_P3S": "es"}``."""
    out: Dict[str, str] = {}
    for line in lines:
        pair, _, tags = line.strip().partition(":")
        w1, _, w2 = pair.partition("_")
        if w1 and w2 and tags:
            out.setdefault(f"{w1}_{tags}", w2)
    return out


def correct_words(ws: List[str], tag_fn, verbs: Dict[str, str], *, max_passes: int = MAX_PASSES
                  ) -> Tuple[List[str], List[str]]:
    """Run up to ``max_passes`` tagging passes. Returns (words, labels used, in order)."""
    used: List[str] = []
    for _ in range(max_passes):
        tags = tag_fn(ws)
        edited = [apply_edit(w, label, verbs) for w, label in zip(["$START"] + ws, tags)]
        used += [label for label in tags if label not in ("$KEEP", "@@UNKNOWN@@")]
        tokens = [t for t in " ".join(e for e in edited if e).split() if t != "$START"]
        new = [x for t in tokens for x in words(t)]
        if new == ws:
            break
        ws = new
    return ws, used


def _join(ws: Sequence[str]) -> str:
    out = ""
    for w in ws:
        if out and not (w in CLOSING or out[-1] in OPENING):
            out += " "
        out += w
    return out


def suggestions(text: str, new: List[str]) -> List[Dict[str, Any]]:
    """Word-level diff of the original text against the corrected words, as LanguageTool-like
    matches (offset / length in the ORIGINAL text, one replacement)."""
    old, sp = words(text), spans(text)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(a=old, b=new, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        rep = _join(new[j1:j2])
        if i1 == i2:                                  # insertion
            if i1 < len(sp):
                start, length = sp[i1][0], 0
                rep = rep if new[j2 - 1] in OPENING else rep + " "
            else:
                start, length = sp[-1][1] if sp else 0, 0
                rep = rep if rep and rep[0] in CLOSING else " " + rep
        else:
            start, end = sp[i1][0], sp[i2 - 1][1]
            if not rep:                               # deletion takes one neighbouring space
                if end < len(text) and text[end] == " ":
                    end += 1
                elif start > 0 and text[start - 1] == " ":
                    start -= 1
            length = end - start
        out.append({"offset": start, "length": length, "replacements": [{"value": rep}],
                    "original": text[start:start + length]})
    return out


_SER = {"soy", "eres", "es", "somos", "sois", "son", "era", "eras", "eran", "fue", "fueron", "sea", "sean"}
_ESTAR = {"estoy", "estas", "esta", "estamos", "estais", "estan", "estaba", "estaban", "este", "esten"}


def _category(fragment: str, replacement: str, labels: Sequence[str],
              mother_tongue: Optional[str]) -> str:
    cat, _ = classify({"rule": {"id": "GECTOR"}}, fragment, replacement, mother_tongue)
    if cat == "ser_estar":
        a, b = set(_lt_words(fragment)), set(_lt_words(replacement))
        if (a | b) <= _SER or (a | b) <= _ESTAR:
            return "agreement"       # son → es: same verb, other person (not a ser / estar choice)
    if cat:
        return cat
    if any(lb.startswith(("$TRANSFORM_VERB_", "$TRANSFORM_SUF_")) for lb in labels):
        return "agreement"
    if any(lb.startswith(("$TRANSFORM_DIA_", "$TRANSFORM_CASE_")) for lb in labels):
        return "spelling_accent"
    return "lexical"


def to_correction(text: str, new: List[str], labels: Sequence[str],
                  mother_tongue: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Corrected words → ONE correction in the contract of core/feedback.py, or None."""
    matches = [m for m in suggestions(text, new) if m["original"] != m["replacements"][0]["value"]]
    if not matches:
        return None
    corrected = text
    for m in sorted(matches, key=lambda m: m["offset"], reverse=True):
        corrected = corrected[:m["offset"]] + m["replacements"][0]["value"] + corrected[m["offset"] + m["length"]:]
    cats = [_category(m["original"], m["replacements"][0]["value"], labels, mother_tongue) for m in matches]
    main = min(cats, key=lambda c: _PRIORITY.index(c) if c in _PRIORITY else len(_PRIORITY))
    return {"original": text, "corrected": corrected, "error_category": main, "cf_type": "explicit",
            "is_transfer": False, "transfer_source": None,
            "explanation": _RU_LABEL.get(main, "Ошибка") + " (GECToR)"}


# ---------------------------------------------------------------- model

class OnnxTagger:
    """``tokenizer.json`` + ``model.onnx`` → one label per word (quickstart v2.1.1)."""

    def __init__(self, directory: Path, *, session=None, tokenizer=None,
                 min_error_prob: Optional[float] = None, keep_confidence: Optional[float] = None):
        config = json.loads((directory / "config.json").read_text(encoding="utf-8"))
        meta_path = directory / "gector-meta.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
        defaults = {**(config.get("defaults") or {}), **(meta.get("defaults") or {})}
        id2label = config["id2label"]
        self.labels = [id2label[str(i)] for i in range(len(id2label))]
        self.keep = self.labels.index(config.get("keep_label", "$KEEP"))
        d_labels = config.get("d_id2label") or {"0": "$CORRECT", "1": "$INCORRECT"}
        self.incorrect = int(next(k for k, v in d_labels.items() if v == config.get("incorrect_label", "$INCORRECT")))
        self.min_error_prob = float(defaults.get("min_error_prob", 0.0) if min_error_prob is None else min_error_prob)
        self.keep_confidence = float(defaults.get("keep_confidence", 0.0) if keep_confidence is None else keep_confidence)
        if tokenizer is None:
            from tokenizers import Tokenizer   # optional dependency (requirements-eval.txt)
            tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
        if session is None:
            import onnxruntime as ort          # optional dependency (requirements-eval.txt)
            session = ort.InferenceSession(str(directory / "model.onnx"), providers=["CPUExecutionProvider"])
        self.tokenizer, self.session = tokenizer, session

    def __call__(self, ws: List[str]) -> List[str]:
        import numpy as np
        enc = self.tokenizer.encode(ws, is_pretokenized=True)
        ids = np.array([enc.ids], dtype=np.int64)
        logits, logits_d = self.session.run(["logits_labels", "logits_d"],
                                            {"input_ids": ids, "attention_mask": np.ones_like(ids)})

        def softmax(x):
            e = np.exp(x - x.max(axis=-1, keepdims=True))
            return e / e.sum(axis=-1, keepdims=True)

        probs = softmax(logits[0])
        probs[:, self.keep] += self.keep_confidence
        wrong = softmax(logits_d[0])[:, self.incorrect]
        rows: List[Tuple[str, float, float]] = []   # (label, its prob, prob word is incorrect)
        seen = set()
        for t, w in enumerate(enc.word_ids):
            word = 0 if t == 0 else (None if w is None else w + 1)
            if word is None or word in seen:
                continue
            seen.add(word)
            best = int(probs[t].argmax())
            label = self.labels[best] if probs[t, best] >= self.min_error_prob else "$KEEP"
            rows.append((label, float(probs[t, best]), float(wrong[t])))
        rows += [("$KEEP", 0.0, 0.0)] * (len(ws) + 1 - len(rows))    # words cut by the tokenizer
        if max(r[2] for r in rows) < self.min_error_prob:
            return ["$KEEP"] * len(rows)
        return [r[0] for r in rows]


class GectorChecker:
    name = "gector"
    model_name = "bert-es"

    def __init__(self, directory: Optional[Path] = None, *, tagger=None, verbs: Optional[Dict[str, str]] = None,
                 strip_terminator: Optional[bool] = None):
        self.directory = Path(directory) if directory else model_dir()
        self._tagger, self._verbs, self._strip = tagger, verbs, strip_terminator

    def is_configured(self) -> bool:
        if self._tagger is not None:
            return True
        if not (self.directory / "model.onnx").exists():
            return False
        try:
            import onnxruntime  # noqa: F401
            import tokenizers  # noqa: F401
        except ImportError:
            return False
        return True

    def _load(self):
        if self._tagger is None:
            try:
                self._tagger = OnnxTagger(self.directory)
            except Exception as e:   # missing files / packages
                raise CheckerError(f"gector: {type(e).__name__}: {e}") from e
        if self._verbs is None:
            path = self.directory / "verb-form-vocab.txt"
            self._verbs = load_verbs(path.read_text(encoding="utf-8").splitlines()) if path.exists() else {}
        if self._strip is None:
            path = self.directory / "language-rules.json"
            rules = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
            self._strip = bool(rules.get("stripTrailingTerminator", False))

    def check(self, text: str, target: str = "es", mother_tongue: Optional[str] = None) -> Optional[Dict[str, Any]]:
        text = (text or "").strip()
        if not text or len(text) > MAX_CHARS or not (target or "es").startswith("es"):
            return None
        self._load()
        core, tail = text, ""
        m = _TERMINATOR.match(text) if self._strip else None
        if m and m.group(1).strip():
            core, tail = m.group(1).rstrip(), m.group(2)
        plain = core.replace("’", "'")
        try:
            new, labels = correct_words(words(plain), self._tagger, self._verbs)
        except Exception as e:
            raise CheckerError(f"gector: {type(e).__name__}: {e}") from e
        corr = to_correction(plain, new, labels, mother_tongue)
        if corr and tail:
            corr["original"] += tail
            corr["corrected"] += tail
        return corr


def download(directory: Path, revision: str = REVISION) -> Path:
    from huggingface_hub import hf_hub_download   # optional dependency (requirements-eval.txt)
    directory.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        try:
            hf_hub_download(REPO_ID, name, revision=revision, local_dir=str(directory))
        except Exception as e:
            if name in ("model.onnx", "config.json", "tokenizer.json"):
                raise
            print(f"skip {name}: {type(e).__name__}", file=sys.stderr)
    return directory


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Spanish GECToR pre-check (proofbird/gector-bert-es)")
    ap.add_argument("--download", action="store_true", help="fetch the pinned model files into GECTOR_MODEL_DIR")
    ap.add_argument("text", nargs="?", help="a sentence to check")
    args = ap.parse_args(argv)
    if args.download:
        if (model_dir() / "model.onnx").exists():
            print(f"already there: {model_dir()}")
        else:
            print(f"downloaded to {download(model_dir())}")
    if args.text:
        print(json.dumps(GectorChecker().check(args.text), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
