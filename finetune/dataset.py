"""
Roadmap L.8 (a): training data for a small on-device correction model.

    python -m finetune.dataset                          # stats only (Markdown)
    python -m finetune.dataset --out finetune/data/es.jsonl
    python -m finetune.dataset --out finetune/data/es-chat.jsonl --chat
    python -m finetune.dataset --cows D:\\data\\cowsl2h --out ...   # + real learner errors (finetune/cows_l2h.py)

Every correct Spanish sentence of the reviewed curriculum (unit chunks, grammar examples,
input dialogues) becomes:
- one clean example (correction null) — the false-positive target is ≤ 5 %, so the model must
  see as many correct sentences as wrong ones;
- one example per injector that applies (finetune/injectors.py), with the correction in the
  app's contract (core.feedback.CORRECTION_CONTRACT) and the transfer-map note as explanation.
A transfer error is written for a learner whose L1 is the transfer source and, when that is
not Russian, also for Roman's profile (RU L1 who knows EN / IT): many of his errors come from
English (docs/learner/roman-spanish.md).

Held out (research-methods: never evaluate on what the model trained on): every sentence of
eval/cases/*.jsonl (original and acceptable, folded) is dropped, and the train / dev split is by
clean sentence, so one sentence never sits on both sides. Output is deterministic and is not
committed (.gitignore); Roman builds it locally for step (b).
"""
import argparse
import hashlib
import json
import re

import yaml
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from core.curriculum import load_units
from core.feedback import correction_contract
from core.lesson_input import input_for
from core.pedagogy.l1_maps import _PAIRS, fold
from finetune.injectors import INJECTORS, Injector, inject

ROOT = Path(__file__).resolve().parent.parent
EVAL_CASES = ROOT / "eval" / "cases"
CURRICULUM = ROOT / "curriculum"

# Every source of sentences, with its licence; a corpus is added only after its licence is checked.
SOURCES = (
    {"id": "curriculum", "name": "LingMate curriculum es (units, input and speech-act dialogues, content texts)",
     "licence": "own content of the project", "used": True},
    # docs/models/learner-corpora-2026-12-27.md
    {"id": "cows-l2h", "name": "COWS-L2H (UC Davis, essays + corrections + error tags)",
     "licence": "Apache-2.0 (LICENSE in the repository; keep it + attribution when sharing data or a model)",
     "used": False},   # True when --cows is given
    {"id": "cedel2", "name": "CEDEL2 (Univ. Granada, incl. L1 Russian)",
     "licence": "CC BY-NC-ND 3.0 ES: no commercial use, no derivatives - never for training", "used": False},
)
RULES = {r.id: r for rules in _PAIRS.values() for r in rules}
ROMAN = {"native_language": "ru", "known": ["en", "it"]}
DEV_EVERY = 10   # 1 clean sentence in 10 (by hash) goes to dev


def _key(text: str) -> str:
    return re.sub(r"[^\w]+", " ", fold(text)).strip()


def heldout_keys(cases_dir: Path = EVAL_CASES) -> Set[str]:
    keys: Set[str] = set()
    for path in sorted(cases_dir.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                case = json.loads(line)
                for text in [case.get("original", "")] + list(case.get("acceptable") or []):
                    keys.add(_key(text))
    keys.discard("")
    return keys


def curriculum_sentences(language: str = "es") -> List[Tuple[str, str, str]]:
    """(sentence, source ref, situation) for every reviewed sentence, de-duplicated, stable order."""
    out, seen = [], set()

    def add(text: str, ref: str, situation: str) -> None:
        text = (text or "").strip()
        if len(text.split()) >= 2 and _key(text) not in seen:
            seen.add(_key(text))
            out.append((text, ref, situation))

    for unit in load_units(language):
        for i, chunk in enumerate(unit.chunks):
            add(chunk.es, f"curriculum:{unit.id}#chunk{i}", unit.title_target)
        for g in unit.grammar:
            for i, ex in enumerate(g.examples):
                add(ex, f"curriculum:{unit.id}#{g.id}.{i}", unit.title_target)
        inp = input_for(language, unit.id)
        for i, line in enumerate(inp.lines if inp else []):
            add(line.es, f"curriculum:input/{unit.id}#line{i}", unit.title_target)
    base = CURRICULUM / language
    for path in sorted((base / "speech-acts").glob("*.yaml")):   # dialogues only: ranking options are weak on purpose
        act = yaml.safe_load(path.read_text(encoding="utf-8"))
        for d, dialogue in enumerate(act.get("dialogues") or []):
            for i, line in enumerate(dialogue.get("lines") or []):
                add(line.get("text", ""), f"curriculum:speech-acts/{act['id']}#d{d}.{i}", act["id"])
    content = base / "content.yaml"
    if content.exists():
        for text in yaml.safe_load(content.read_text(encoding="utf-8")).get("texts") or []:
            for i, sent in enumerate(re.split(r"(?<=[.!?])\s+", text.get("text", ""))):
                add(sent, f"curriculum:content/{text['id']}#s{i}", text.get("title", ""))
    return out


def _span(wrong: str, right: str) -> Tuple[str, str]:
    """The differing words (one word of context when a word was only added or dropped)."""
    a, b = wrong.split(), right.split()
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    j = 0
    while j < min(len(a), len(b)) - i and a[-1 - j] == b[-1 - j]:
        j += 1
    lo, hi_a, hi_b = i, len(a) - j, len(b) - j
    if lo == hi_a or lo == hi_b:          # pure insertion / deletion → widen by one word
        lo, hi_a, hi_b = max(0, lo - 1), min(len(a), hi_a + 1), min(len(b), hi_b + 1)
    return " ".join(a[lo:hi_a]), " ".join(b[lo:hi_b])


def _explanation(inj: Injector, lang: str) -> str:
    if inj.rule_id:
        note = RULES[inj.rule_id].note
        return note.get(lang) or note.get("en") or ""
    return inj.note[0] if lang == "ru" else inj.note[1]


def correction(inj: Injector, wrong: str, right: str, lang: str) -> Dict[str, Any]:
    original, corrected = _span(wrong, right)
    return {"original": original, "corrected": corrected, "error_category": inj.category, "cf_type": "recast",
            "is_transfer": inj.rule_id is not None, "transfer_source": inj.source,
            "transfer_evidence": None, "explanation": _explanation(inj, lang)}


def _learners(inj: Injector, sentence: str) -> List[Dict[str, Any]]:
    if inj.source is None:   # universal slips are frequent: one learner each, so they do not swamp transfer
        return [ROMAN if _hash(sentence + inj.id) % 2 else {"native_language": "en", "known": []}]
    first = {"native_language": inj.source, "known": []}
    return [first] if inj.source == "ru" else [first, ROMAN]


def _hash(text: str) -> int:
    return int(hashlib.sha1(_key(text).encode()).hexdigest()[:8], 16)


def _split(sentence: str) -> str:
    return "dev" if _hash(sentence) % DEV_EVERY == 0 else "train"


def build(sentences: Iterable[Tuple[str, str, str]], heldout: Set[str]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for sentence, ref, situation in sentences:
        if _key(sentence) in heldout:
            continue
        base = {"source": ref, "situation": situation, "target": "es-ES", "split": _split(sentence),
                "acceptable": [sentence]}
        for learner in ({"native_language": "ru", "known": ["en", "it"]}, {"native_language": "en", "known": []}):
            rows.append({**base, "injector": "clean", "rule_id": None, **learner, "original": sentence,
                         "error_categories": [], "correction": None})
        done = set()   # (wrong sentence, learner): ru- and en-estar-ser may give the same error to Roman
        for inj in INJECTORS:
            wrong = inject(inj, sentence)
            if not wrong or _key(wrong) in heldout:
                continue
            for learner in _learners(inj, sentence):
                if (_key(wrong), learner["native_language"]) in done:
                    continue
                done.add((_key(wrong), learner["native_language"]))
                rows.append({**base, "injector": inj.id, "rule_id": inj.rule_id, **learner, "original": wrong,
                             "error_categories": [inj.category],
                             "correction": correction(inj, wrong, sentence, learner["native_language"])})
    for n, row in enumerate(rows):
        row["id"] = f"ft-{n:05d}"
    return rows


SYSTEM = ("You check one message of a Spanish learner. Answer with JSON only: {{\"correction\": <object or null>}}.\n"
          "{contract}")


def to_chat(row: Dict[str, Any]) -> Dict[str, Any]:
    """Correction-only chat example (system / user / assistant) for LoRA tools."""
    settings = {"target_language": "es", "native_language": row["native_language"]}
    user = {"message": row["original"], "situation": row["situation"], "native_language": row["native_language"],
            "other_languages": row["known"], "level": "A2"}
    return {"id": row["id"], "split": row["split"], "messages": [
        {"role": "system", "content": SYSTEM.format(contract=correction_contract(settings))},
        {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
        {"role": "assistant", "content": json.dumps({"correction": row["correction"]}, ensure_ascii=False)}]}


def stats(rows: List[Dict[str, Any]], cows_counts: Optional[Counter] = None) -> str:
    def table(title: str, counter: Counter) -> List[str]:
        return [f"| {title} | n |", "|---|---|"] + [f"| {k} | {v} |" for k, v in sorted(counter.items())] + [""]

    clean = sum(r["correction"] is None for r in rows)
    lines = ["# L.8 (a) dataset", "", f"Rows: {len(rows)} (clean {clean}, with an error {len(rows) - clean}); "
             f"train {sum(r['split'] == 'train' for r in rows)}, dev {sum(r['split'] == 'dev' for r in rows)}.", ""]
    lines += table("Category", Counter(c for r in rows for c in r["error_categories"]))
    lines += table("Transfer source", Counter((r["correction"] or {}).get("transfer_source") or "—"
                                              for r in rows if r["correction"]))
    lines += table("Injector", Counter(r["injector"] for r in rows))
    lines += table("Learner L1 (explanation language)", Counter(r["native_language"] for r in rows))
    if cows_counts is not None:
        lines += table("COWS-L2H: what the rules could use", cows_counts)
    used = {"curriculum": True, "cows-l2h": cows_counts is not None}
    lines += ["| Source | Licence | Used |", "|---|---|---|"]
    lines += [f"| {s['name']} | {s['licence']} | {'yes' if used.get(s['id']) else 'no'} |" for s in SOURCES]
    return "\n".join(lines) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, help="write JSONL here (otherwise only stats)")
    ap.add_argument("--chat", action="store_true", help="system / user / assistant messages instead of rows")
    ap.add_argument("--cows", type=Path, metavar="DIR", help="local clone of github.com/ucdaviscl/cowsl2h")
    args = ap.parse_args(argv)
    heldout = heldout_keys()
    rows = build(curriculum_sentences(), heldout)
    cows_counts = None
    if args.cows:
        if not (args.cows / "csv").is_dir():
            print(f"No csv/ folder in {args.cows}: clone https://github.com/ucdaviscl/cowsl2h first.", file=sys.stderr)
            return 2
        from finetune.cows_l2h import build as build_cows, load_essays
        cows_rows, cows_counts = build_cows(load_essays(args.cows), heldout, dev_every=DEV_EVERY)
        rows += cows_rows
        for n, row in enumerate(rows):
            row["id"] = f"ft-{n:05d}"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(to_chat(row) if args.chat else row, ensure_ascii=False) + "\n")
    sys.stdout.reconfigure(encoding="utf-8")
    print(stats(rows, cows_counts))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
