"""
Roadmap L.8 (a) slice 3: Yuji's replies for the training data, written by a teacher model.

    python -m finetune.dataset --cows D:\\data\\cowsl2h --out finetune/data/es.jsonl
    python -m finetune.teacher finetune/data/es.jsonl --out finetune/data/replies.jsonl      # resumable
    python -m finetune.teacher finetune/data/es.jsonl --out finetune/data/replies.jsonl --chat finetune/data/es-yuji.jsonl

Roman 2026-12-27: the on-device model does what the model on the computer does — Yuji's reply +
correction. Roman 2026-12-28 left the teacher to the agent; choice (docs/models/teacher-2026-12-28.md):
**Gemma 4 26B-A4B (Apache 2.0) on the Cloudflare Workers AI free tier**, Kaggle as the fallback.
Gemini is out: its API terms forbid developing competing models.

The teacher does NOT correct: the correction comes from our labelled rows (COWS-L2H, injectors),
so the teacher's own correction mistakes never reach the data. It writes only `reply`, `vocab`,
`encouragement` for the learner message, told what the correction is so the reply can model the
right form. Each reply is checked without an LLM (Spanish, length, no Cyrillic, Yuji's tone rules
from core/persona.py, masculine self-reference); rejected replies are counted and asked again on
the next run. One line per row id in --out, so a stopped run (daily quota) continues where it ended.
"""
import argparse
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

from core.feedback import correction_contract
from core.llm_service import SYSTEM_FREE_TALK
from core.persona import persona_prompt, self_gender_issues, tone_issues

DEFAULT_PROVIDER, DEFAULT_MODEL = "compat:cf", "@cf/google/gemma-4-26b-a4b-it"
MAX_REPLY = 320           # characters: the app's replies are 1–3 short sentences

TEACHER_NOTE = """
TEACHER MODE — you write training data for a small model that will play Yuji.
- The correction of the learner's message is ALREADY decided and given in "correction" (null = the message is correct). Do not look for other errors and do not output a correction.
- If there is a correction, use the corrected form naturally once in your reply (a recast), without words like "error", "mistake", "wrong", "incorrecto".
- reply: 1–3 short sentences in Spanish at level A2–B1, informal (tú), react to the content and ask one follow-up question about it.
- vocab: 0–2 useful words FROM YOUR OWN reply, plain strings; empty is fine.
- encouragement: one short sentence in {native_language} that names something concrete the learner did well, or "" if nothing fits.
- Return ONE JSON object with keys: reply, vocab, encouragement.
"""


def settings_for(row: Dict[str, Any]) -> Dict[str, Any]:
    native = row.get("native_language", "ru")
    return {"target_language": "es", "native_language": native, "level": "A2",
            "known": row.get("known") or []}


def app_system_prompt(row: Dict[str, Any]) -> str:
    """The free-talk system prompt the app sends (core.llm_service.LLMService.free_talk) without the
    learner-profile parts: the on-device model learns the same task it will get."""
    s = settings_for(row)
    return SYSTEM_FREE_TALK.format(**s) + persona_prompt(s) + correction_contract(s)


def teacher_prompts(row: Dict[str, Any]) -> Tuple[str, str]:
    s = settings_for(row)
    system = SYSTEM_FREE_TALK.format(**s) + persona_prompt(s) + TEACHER_NOTE.format(native_language=s["native_language"])
    user = json.dumps({"situation": row.get("situation", ""), "message": row["original"],
                       "correction": row.get("correction")}, ensure_ascii=False)
    return system, user


def check(out: Any, row: Dict[str, Any]) -> List[str]:
    """Reasons to reject a teacher answer; empty = accepted."""
    if not isinstance(out, dict):
        return ["not an object"]
    reply = out.get("reply")
    if not isinstance(reply, str) or not reply.strip():
        return ["no reply"]
    problems = []
    if len(reply) > MAX_REPLY:
        problems.append("reply too long")
    if re.search(r"[А-Яа-яЁё]", reply):
        problems.append("Cyrillic in the Spanish reply")
    if not re.search(r"[¿¡ñáéíóú]|\b(que|qué|de|el|la|y|es|tu|tú)\b", reply.lower()):
        problems.append("reply does not look Spanish")
    if re.search(r"\b(error|errores|incorrect[oa]|mistake|wrong)\b", reply.lower()):
        problems.append("reply talks about the error")
    texts = [reply, out.get("encouragement") if isinstance(out.get("encouragement"), str) else ""]
    for issue in [i for t in texts for i in tone_issues(t) + self_gender_issues(t)]:
        problems.append(f"tone: {issue['kind']}")
    vocab = out.get("vocab", [])
    if not isinstance(vocab, list) or not all(isinstance(v, str) for v in vocab):
        problems.append("vocab is not a list of strings")
    return problems


def target(row: Dict[str, Any], out: Dict[str, Any]) -> Dict[str, Any]:
    """The app's free-talk answer: teacher's reply + our gold correction."""
    vocab = [v.strip() for v in out.get("vocab") or [] if v.strip()][:2]
    enc = out.get("encouragement") if isinstance(out.get("encouragement"), str) else ""
    return {"reply": out["reply"].strip(), "correction": row.get("correction"), "vocab": vocab,
            "encouragement": enc.strip()}


def to_chat(row: Dict[str, Any], answer: Dict[str, Any]) -> Dict[str, Any]:
    user = {"history": [], "progress": {}, "message": row["original"]}
    return {"id": row["id"], "split": row["split"], "messages": [
        {"role": "system", "content": app_system_prompt(row)},
        {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
        {"role": "assistant", "content": json.dumps(answer, ensure_ascii=False)}]}


def _read_jsonl(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _daily_quota(err: Exception) -> bool:
    text = str(err).lower()
    return "429" in text or "per day" in text or "quota" in text or "neurons" in text


def run(rows: Iterable[Dict[str, Any]], out_path: Path, ask: Callable[[str, str], Dict[str, Any]],
        limit: Optional[int] = None, pace: float = 0.0, sleep: Callable[[float], None] = time.sleep,
        model: str = "") -> Counter:
    """Ask the teacher for every row not yet in out_path; append accepted answers. Stops on a
    daily-quota error (the next run continues)."""
    done = {r["id"] for r in _read_jsonl(out_path)}
    counts: Counter = Counter()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("a", encoding="utf-8") as f:
        for row in rows:
            if row["id"] in done:
                counts["already done"] += 1
                continue
            if limit is not None and counts["asked"] >= limit:
                break
            if counts["asked"] and pace:
                sleep(pace)
            counts["asked"] += 1
            try:
                answer = ask(*teacher_prompts(row))
            except Exception as e:  # noqa: BLE001 — one bad call must not lose the run
                if _daily_quota(e):
                    counts["stopped: quota"] += 1
                    break
                counts["failed: provider error"] += 1
                continue
            problems = check(answer, row)
            if problems:
                counts["rejected"] += 1
                for p in problems:
                    counts[f"rejected: {p}"] += 1
                continue
            f.write(json.dumps({"id": row["id"], "teacher": model, "answer": target(row, answer)},
                               ensure_ascii=False) + "\n")
            f.flush()
            counts["accepted"] += 1
    return counts


def export_chat(rows: List[Dict[str, Any]], replies: List[Dict[str, Any]], path: Path) -> int:
    by_id = {r["id"]: r for r in rows}
    path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with path.open("w", encoding="utf-8") as f:
        for rep in replies:
            if rep["id"] in by_id:
                f.write(json.dumps(to_chat(by_id[rep["id"]], rep["answer"]), ensure_ascii=False) + "\n")
                n += 1
    return n


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("rows", type=Path, help="JSONL from python -m finetune.dataset --out (rows, not --chat)")
    ap.add_argument("--out", type=Path, required=True, help="replies JSONL (appended, resumable)")
    ap.add_argument("--provider", default=DEFAULT_PROVIDER, help="compat:<endpoint> from .env (default compat:cf)")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--limit", type=int, help="ask at most N rows this run")
    ap.add_argument("--pace", type=float, default=7.0, help="seconds between calls (free tiers)")
    ap.add_argument("--chat", type=Path, help="also write free-talk chat examples for LoRA tools here")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    rows = _read_jsonl(args.rows)
    if not rows or "messages" in rows[0]:
        print("Нужен файл строк из `python -m finetune.dataset --out …` (без --chat).", file=sys.stderr)
        return 2
    if not args.provider.startswith("compat:"):
        print("Пока поддержан только --provider compat:<endpoint> (OpenAI-совместимый).", file=sys.stderr)
        return 2
    from dotenv import load_dotenv
    load_dotenv()
    from core.llm.openai_compat_provider import OpenAICompatProvider
    provider = OpenAICompatProvider(args.provider.split(":", 1)[1], model=args.model)
    if not provider.is_configured():
        print(f"{args.provider} не настроен: нужны OPENAI_COMPAT_<NAME>_BASE_URL и _API_KEY в .env.", file=sys.stderr)
        return 2
    counts = run(rows, args.out, provider.generate_json, limit=args.limit, pace=args.pace, model=args.model)
    print("| | n |\n|---|---|\n" + "\n".join(f"| {k} | {v} |" for k, v in sorted(counts.items())))
    total = len(_read_jsonl(args.out))
    print(f"\nГотово ответов: {total} из {len(rows)}.")
    if counts["stopped: quota"]:
        print("Дневная квота кончилась — запусти ту же команду завтра, она продолжит с места остановки.")
    if args.chat:
        print(f"Примеров для обучения: {export_chat(rows, _read_jsonl(args.out), args.chat)} → {args.chat}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
