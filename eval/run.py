"""
Correction eval harness (roadmap 1.3a).

    python -m eval.run --provider ollama --model qwen2.5:7b-instruct
    python -m eval.run --provider gemini --model gemini-2.5-flash
    python -m eval.run --provider rule            # baseline, no model
    python -m eval.run --provider gemini --sleep 6   # slower, for free-tier limits
    python -m eval.run --provider gemini --model gemini-2.5-flash --profile roman
    python -m eval.run --provider languagetool                 # LanguageTool alone, no LLM
    python -m eval.run --provider ollama --model gemma4:e2b --precheck languagetool
    python -m eval.run --provider gector                       # Spanish GECToR tagger alone (core/checkers/gector.py)

--provider languagetool scores LanguageTool's own correction (rule-based, no
LLM; LANGUAGETOOL_URL, default the public API). --precheck languagetool runs it
next to the LLM: the LLM's correction wins, LanguageTool fills the turns where
the LLM gave none (core/checkers/languagetool.combine, policy "fill"); the
report counts how many turns it filled (docs/feedback/2026-11-14 §2).

--profile <name> loads eval/profiles/<name>.json (a LearnerProfile) and runs every
case as that learner: the prompts then include the profile context and the
transfer-map hints (roadmap 1.2 + 1.5), as in the app after onboarding. Without
it the prompts are the legacy ones (no profile). The report and its file name
say which profile was used (docs/feedback/2026-11-11).

Runs every case in eval/cases/*.jsonl through LLMService.free_talk (same
prompts and normaliser as the app), scores the structured correction
(eval/scoring.py) and writes eval/reports/<date>-<provider>-<model>.json + .md.

Keys come only from the environment / local .env (GEMINI_API_KEY); they are
never written to reports or printed.

Free-tier rate limits (429/503): the runner waits --sleep seconds between
cases (default 4 s for gemini, 0 otherwise) and retries with a longer backoff
(EVAL_RETRY_DELAYS). Cases that still fail are counted as provider failures and
excluded from the quality metrics (docs/feedback/2026-11-08 §2).
A quota that resets in hours (e.g. Gemini free tier: 20 requests/day/model)
is not retried: the run stops calling the model, marks the remaining cases as
skipped failures and the report says so (PR #8, nightly eval 2026-11-09).
"""

import argparse
import copy
import datetime as dt
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from core.checkers.gector import GectorChecker
from core.checkers.languagetool import CheckerError, LanguageToolChecker, combine
from core.llm.base import LLMProvider
from core.llm_service import LLMService
from core.persona import turn_tone_issues
from eval.scoring import aggregate, score_case

ROOT = Path(__file__).resolve().parent
CASES_DIR = ROOT / "cases"
PROFILES_DIR = ROOT / "profiles"
REPORTS_DIR = ROOT / "reports"
PROGRESS = {"mistakes": [], "vocabulary": [], "completed_scenarios": []}
EVAL_RETRY_DELAYS = [5.0, 15.0, 30.0]   # waits before retries 2..4 on 429/503
TAG_RU = {"variety": "other varieties (4.12)", "code_switch": "code-switching (4.13)",
          "asr": "voice transcripts (4.13)"}
DEFAULT_SLEEP_S = {"gemini": 4.0}   # LanguageTool paces itself (min_interval_s)


class RuleProvider(LLMProvider):
    """Never configured → LLMService uses its rule-based fallback (baseline)."""
    name = "rule"
    model_name = None

    def is_configured(self) -> bool:
        return False

    def generate_json(self, system_prompt, user_prompt):  # pragma: no cover
        raise RuntimeError("rule provider has no model")


class CheckerProvider(LLMProvider):
    """A non-LLM checker scored as its own "provider" (no LLMService call)."""

    def __init__(self, checker):
        self.checker = checker
        self.name = checker.name
        self.model_name = checker.model_name

    def is_configured(self) -> bool:
        return self.checker.is_configured()

    def generate_json(self, system_prompt, user_prompt):  # pragma: no cover
        raise RuntimeError("checker provider has no model")


RAW_EXCERPT_CHARS = 300


class _RawRecorder:
    """Keeps the model's last raw JSON answer, before the app's normaliser (scouting 2026-12-12).

    granite4.2:3b and aya-expanse:8b scored 0% on all 43 cases on 06.12 with no provider
    failure: the report could not say whether the model left out the ``correction`` key,
    sent null, or sent something the normaliser dropped. The recorder wraps the provider's
    ``generate_json`` on the instance; nothing changes for the app.
    """

    def __init__(self, provider: LLMProvider):
        self.last: Any = None
        inner = provider.generate_json

        def recording(system_prompt, user_prompt):
            self.last = None
            out = inner(system_prompt, user_prompt)
            self.last = copy.deepcopy(out)   # the service rewrites the dict in place
            return out

        provider.generate_json = recording


def raw_diagnosis(raw: Any, final: Optional[Dict[str, Any]]) -> Optional[str]:
    """Why an answered turn has no correction: ``no_correction_key`` (the model ignored the
    schema), ``null`` (the model saw no error), ``dropped`` (the model sent a correction that
    the normaliser / phantom guard removed). None when there is a correction or no raw answer."""
    if final is not None or raw is None:
        return None
    if not isinstance(raw, dict) or "correction" not in raw:
        return "no_correction_key"
    value = raw.get("correction")
    if value in (None, False, "", [], {}) or (isinstance(value, str) and value.strip().lower() in {"null", "none"}):
        return "null"
    return "dropped"


def _excerpt(raw: Any) -> str:
    text = json.dumps(raw, ensure_ascii=False) if not isinstance(raw, str) else raw
    return text if len(text) <= RAW_EXCERPT_CHARS else text[:RAW_EXCERPT_CHARS] + "…"


CHECKERS = {"languagetool": LanguageToolChecker, "gector": GectorChecker}
CHECKER_HINTS = {"languagetool": "network access to LANGUAGETOOL_URL (default: the public API)",
                 "gector": "the model files (python -m core.checkers.gector --download) and "
                           "pip install -r requirements-eval.txt"}


def _lt_args(case: Dict[str, Any]) -> Dict[str, Any]:
    return {"target": case.get("target", "es"), "mother_tongue": case.get("l1")}


def load_cases(paths: Iterable[Path], ids: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    cases = []
    for path in sorted(paths):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                case = json.loads(line)
                if not ids or case["id"] in ids:
                    cases.append(case)
    return cases


def make_provider(name: str, model: Optional[str]) -> LLMProvider:
    if name == "rule":
        return RuleProvider()
    if name == "gemini":
        from core.llm.gemini_provider import GeminiProvider
        if model:
            os.environ["GEMINI_MODEL"] = model
        return GeminiProvider()
    if name in CHECKERS:
        return CheckerProvider(CHECKERS[name]())
    if name == "ollama":
        from core.llm.ollama_provider import OllamaProvider
        if model:
            os.environ["OLLAMA_MODEL"] = model
        return OllamaProvider()
    if name.startswith("compat:"):  # roadmap 5.8: an OpenAI-compatible endpoint from .env
        from core.llm.openai_compat_provider import OpenAICompatProvider
        return OpenAICompatProvider(name.split(":", 1)[1], model=model)
    raise ValueError(f"unknown provider {name!r}")


def load_profile(name_or_path: str) -> Dict[str, Any]:
    """Profile fixture → app settings (validated like the onboarding form).
    Accepts a name from eval/profiles/ or a path to a JSON file."""
    from core.profile import LearnerProfile
    path = Path(name_or_path)
    if not path.suffix:
        path = PROFILES_DIR / f"{name_or_path}.json"
    if not path.is_file():
        names = sorted(p.stem for p in PROFILES_DIR.glob("*.json"))
        raise FileNotFoundError(f"profile {name_or_path!r} not found (available: {', '.join(names) or 'none'})")
    data = json.loads(path.read_text(encoding="utf-8"))
    settings = LearnerProfile(**data).to_settings()
    settings["profile_name"] = path.stem
    return settings


def settings_for(case: Dict[str, Any], profile: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    target = case.get("target", "es").split("-")[0]
    if profile and profile.get("target_language") == target:
        return profile
    return {"target_language": case.get("target", "es").split("-")[0],
            "native_language": case.get("l1", "ru"), "level": case.get("level", "A2"),
            "interests": []}


def _scrub(text: str) -> str:
    key = os.getenv("GEMINI_API_KEY", "").strip()
    return text.replace(key, "***") if key else text


def run(cases: List[Dict[str, Any]], provider: LLMProvider, *, retry_delay: float = 1.5,
        retry_delays: Optional[List[float]] = None, sleep: float = 0.0,
        sleeper=time.sleep, clock=time.perf_counter, progress=None,
        profile: Optional[Dict[str, Any]] = None, precheck=None) -> Dict[str, Any]:
    svc = LLMService(provider=provider)
    svc.retry_delay = retry_delay
    svc.retry_delays = retry_delays
    expect_model = provider.name != "rule"
    recorder = None if isinstance(provider, (CheckerProvider, RuleProvider)) else _RawRecorder(provider)
    filled = 0
    rows, latencies = [], []
    quota_stop: Optional[str] = None
    for i, case in enumerate(cases):
        if quota_stop:
            row = score_case(case, None)
            row.update({"latency_s": 0.0, "source": "skipped", "provider_failed": True,
                        "correction": None, "error": "skipped: provider quota exhausted"})
            rows.append(row)
            continue
        if i and sleep > 0:
            sleeper(sleep)
        start = clock()
        if recorder:
            recorder.last = None
        error, lt_error, lt_filled = None, None, False
        try:
            if isinstance(provider, CheckerProvider):
                out = {"correction": provider.checker.check(case["original"], **_lt_args(case)),
                       "source": provider.name}
            else:
                out = svc.free_talk(settings=settings_for(case, profile), progress=PROGRESS,
                                    history=[], message=case["original"])
        except Exception as e:  # keep going: one bad case must not kill the run
            out, error = {"correction": None, "source": "error"}, _scrub(f"{type(e).__name__}: {e}")
        if precheck is not None and error is None and out.get("source") != "fallback":
            try:
                lt = precheck.check(case["original"], **_lt_args(case))
            except CheckerError as e:
                lt, lt_error = None, str(e)[:300]
            out["correction"], lt_filled = combine(out.get("correction"), lt)
            filled += lt_filled
        elapsed = clock() - start
        failed = error is not None or (expect_model and out.get("source") == "fallback")
        row = score_case(case, out.get("correction"))
        row.update({"latency_s": round(elapsed, 3), "source": out.get("source"),
                    "provider_failed": failed, "correction": out.get("correction"),
                    # Yuji's voice (roadmap C.6): rule-based, only clear breaches of the guide.
                    "tone_issues": [] if failed else turn_tone_issues(out)})
        if error:
            row["error"] = error
        why = None if failed or recorder is None else raw_diagnosis(recorder.last, out.get("correction"))
        if why:
            # Only turns without a correction keep the raw answer: enough to tell a schema
            # problem from a model that saw no error, without bloating the report.
            row["no_correction_reason"] = why
            row["raw_answer"] = _scrub(_excerpt(recorder.last))
        if precheck is not None:
            row["precheck_filled"] = lt_filled
            if lt_error:
                row["precheck_error"] = lt_error
        rows.append(row)
        if not failed:
            latencies.append(elapsed)
        if progress:
            mark = "FAIL" if failed else ("ok" if row["category_hit"] or not (row["expected_correction"] or row["false_positive"]) else "miss")
            progress(f"[{len(rows)}/{len(cases)}] {case['id']}: {mark} ({elapsed:.1f}s)")
        blocked = svc.quota_exhausted.get(provider.name)
        if blocked:
            quota_stop = _scrub(blocked[1])[:300]
            if progress:
                progress(f"quota exhausted after {len(rows)} cases: skipping the remaining "
                         f"{len(cases) - len(rows)} (retry another day or with fewer cases)")
    summary = aggregate(rows, latencies)
    summary["quota_stopped"] = quota_stop
    if recorder is not None:
        reasons = [r.get("no_correction_reason") for r in rows if r.get("no_correction_reason")]
        summary["no_correction_reasons"] = {k: reasons.count(k) for k in ("no_correction_key", "null", "dropped")}
    if precheck is not None:
        summary["precheck_filled"] = filled
        summary["precheck_errors"] = sum(1 for r in rows if r.get("precheck_error"))
    if profile:
        target = profile.get("target_language")
        summary["profile_cases"] = sum(1 for c in cases if c.get("target", "es").split("-")[0] == target)
    return {"summary": summary, "cases": rows}


def _pct(x: Optional[float]) -> str:
    return "—" if x is None else f"{x * 100:.0f}%"


def _tone(s: Dict[str, Any]) -> str:
    if s.get("tone_flagged") is None:
        return "—"
    return f"{s['tone_flagged']} turns ({_pct(s.get('tone_flagged_rate'))})"


def to_markdown(report: Dict[str, Any]) -> str:
    s, meta = report["summary"], report["meta"]
    lines = [
        f"# Eval {meta['date']} — {meta['provider']} / {meta['model'] or '-'}"
        + (f" — profile {meta['profile']}" if meta.get("profile") else "")
        + (f" + {meta['precheck']}" if meta.get("precheck") else ""),
        "",
        (f"Profile: **{meta['profile']}** (prompts include the profile context and transfer hints; "
         f"{s.get('profile_cases', s['cases'])}/{s['cases']} cases match its target language)."
         if meta.get("profile") else "Profile: none (legacy prompts, no profile context or transfer hints)."),
        "",
        *([f"Pre-check: **{meta['precheck']}** (policy \"fill\": the LLM's correction wins, the "
           f"checker fills turns without one): filled {s.get('precheck_filled', 0)} turns, "
           f"checker errors {s.get('precheck_errors', 0)}.", ""] if meta.get("precheck") else []),
        f"Cases: {s['cases']}, answered: {s['answered']} ({s['error_cases']} with errors, "
        f"{s['clean_cases']} correct). Provider failures: {s['provider_failures']} "
        "(excluded from the metrics below).",
        "",
    ]
    if s.get("quota_stopped"):
        lines += [f"**Stopped early: provider quota exhausted** after "
                  f"{sum(1 for r in report['cases'] if r.get('source') != 'skipped')} cases; "
                  "the rest were skipped. Compare this model on another day or with fewer cases.", ""]
    why = s.get("no_correction_reasons")
    if why and why.get("no_correction_key", 0) + why.get("dropped", 0):
        lines += [f"Turns without a correction: {why['null']} model said null, "
                  f"**{why['no_correction_key']} answers had no `correction` key** (schema not followed), "
                  f"{why['dropped']} corrections dropped by the normaliser. Raw answers are under Misses.", ""]
    lines += [
        "| Metric | Value |", "|---|---|",
        f"| Detection (error cases) | {_pct(s['detection_rate'])} |",
        f"| Category recall | {_pct(s['category_recall'])} |",
        f"| Category precision | {_pct(s['category_precision'])} |",
        f"| Corrected text matches gold | {_pct(s['text_match_rate'])} |",
        f"| False positives on correct input | {_pct(s['false_positive_rate'])} |",
        *[f"| … of them: {TAG_RU.get(t, t)} | {_pct(v)} |" for t, v in (s.get("false_positive_by_tag") or {}).items()],
        f"| Transfer source right | {_pct(s['transfer_accuracy'])} |",
        f"| Transfer flagged (gold transfer, detected) | {_pct(s['transfer_flagged_rate'])} |",
        f"| Transfer claimed where gold has none (lower is better) | {_pct(s.get('false_transfer_rate'))} |",
        f"| transfer_source filled when flagged | {_pct(s['transfer_source_filled'])} |",
        f"| Tone issues (Yuji guide, C.6) | {_tone(s)} |",
        f"| Latency mean / median / max, s | {s['latency_s']['mean']} / {s['latency_s']['median']} / {s['latency_s']['max']} |",
        "", "## Per category", "", "| Category | P | R | tp | fp | fn |", "|---|---|---|---|---|---|",
    ]
    for cat, m in s["per_category"].items():
        lines.append(f"| {cat} | {_pct(m['precision'])} | {_pct(m['recall'])} | {m['tp']} | {m['fp']} | {m['fn']} |")
    misses = [r for r in report["cases"] if not r.get("provider_failed")
              and (r["expected_correction"] and not (r["category_hit"] and r["text_match"])) or r["false_positive"]]
    if misses:
        lines += ["", "## Misses", ""]
        for r in misses:
            c = r.get("correction") or {}
            got = f"{c.get('original', '')} → {c.get('corrected', '')} [{c.get('error_category')}]" if c else "no correction"
            if not c and r.get("no_correction_reason") in ("no_correction_key", "dropped"):
                got += f" ({r['no_correction_reason']}; raw: `{r['raw_answer'][:160].replace('`', chr(39))}`)"
            lines.append(f"- `{r['id']}` gold {r['gold_categories'] or 'none'}: {got}")
    toned = [r for r in report["cases"] if r.get("tone_issues")]
    if toned:
        lines += ["", "## Tone issues (docs/persona-yuji.md)", ""]
        lines += [f"- `{r['id']}`: " + ", ".join(f"{i['kind']} «{i['match']}»" for i in r["tone_issues"])
                  for r in toned]
    failed = [r for r in report["cases"] if r.get("provider_failed")]
    if failed:
        lines += ["", "## Provider failures (not scored)", ""]
        lines += [f"- `{r['id']}`: {r.get('error') or r.get('source')}" for r in failed]
    return "\n".join(lines) + "\n"


def _slug(text: str) -> str:
    # ":" and "/" (ollama tags, org/model) become "-"; dots stay ("gemini-2.5-flash").
    return re.sub(r"[^A-Za-z0-9._-]+", "-", text).strip("-.") or "default"


def report_stem(meta: Dict[str, Any]) -> str:
    stem = f"{meta['date']}-{_slug(meta['provider'])}-{_slug(meta['model'] or 'none')}"
    if meta.get("precheck"):
        stem += "-lt" if meta["precheck"] == "languagetool" else f"-{_slug(meta['precheck'])}"
    return f"{stem}-{_slug(meta['profile'])}" if meta.get("profile") else stem


def write_report(report: Dict[str, Any], out_dir: Path) -> Path:
    # Append extensions as text: Path.with_suffix would cut "gemini-2.5-flash" at
    # the first dot and let models overwrite each other (docs/feedback/2026-11-08 §1).
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = report_stem(report["meta"])
    json_path, md_path = out_dir / f"{stem}.json", out_dir / f"{stem}.md"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(to_markdown(report), encoding="utf-8")
    return json_path


def _utf8_stdio() -> None:
    """Windows consoles are cp1251: never crash on Spanish text (feedback 2026-11-08 §4)."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="LingMate correction eval (roadmap 1.3a)")
    ap.add_argument("--provider", required=True,
                    help="gemini | ollama | rule | compat:<name> (OPENAI_COMPAT_<NAME>_* in .env) | "
                         + " | ".join(CHECKERS))
    ap.add_argument("--list-compat", action="store_true",
                    help="print the OpenAI-compatible endpoints configured in .env and exit")
    ap.add_argument("--model", help="model name (default: provider env default)")
    ap.add_argument("--cases", nargs="*", type=Path, help="jsonl files (default: eval/cases/*.jsonl)")
    ap.add_argument("--id", action="append", dest="ids", help="run only this case id (repeatable)")
    ap.add_argument("--out", type=Path, default=REPORTS_DIR)
    ap.add_argument("--sleep", type=float, default=None,
                    help="seconds between cases (default: 4 for gemini, 0 otherwise)")
    ap.add_argument("--profile", help="learner profile from eval/profiles/ (e.g. roman) or a JSON path; "
                                      "default: no profile (legacy prompts)")
    ap.add_argument("--precheck", choices=list(CHECKERS),
                    help="run a non-LLM checker next to the LLM (its correction fills turns the LLM left uncorrected)")
    ap.add_argument("--date", type=dt.date.fromisoformat,
                    help="report date YYYY-MM-DD (default: today). The nightly script passes the "
                         "night's start date so a run that crosses midnight keeps one date.")
    if "--list-compat" in (sys.argv[1:] if argv is None else argv):
        try:
            from dotenv import load_dotenv
            load_dotenv()
        except Exception:
            pass
        from core.llm.openai_compat_provider import configured_endpoints
        print("\n".join(f"compat:{n}" for n in configured_endpoints()))
        return 0
    args = ap.parse_args(argv)
    known = {"gemini", "ollama", "rule", *CHECKERS}
    if args.provider not in known and not args.provider.startswith("compat:"):
        print(f"unknown provider {args.provider!r}", file=sys.stderr)
        return 2
    if args.precheck and (args.provider in CHECKERS or args.provider == "rule"):
        print("--precheck needs an LLM provider (gemini or ollama)", file=sys.stderr)
        return 2
    _utf8_stdio()

    profile = None
    if args.profile:
        try:
            profile = load_profile(args.profile)
        except Exception as e:
            print(f"bad profile: {e}", file=sys.stderr)
            return 2

    try:
        from dotenv import load_dotenv
        load_dotenv()
    except Exception:
        pass

    provider = make_provider(args.provider, args.model)
    if args.provider != "rule" and not provider.is_configured():
        hint = {"gemini": "GEMINI_API_KEY in .env", "ollama": "a running Ollama with the model pulled",
                **CHECKER_HINTS}.get(args.provider, "OPENAI_COMPAT_<NAME>_BASE_URL / _API_KEY / _MODEL in .env")
        print(f"{args.provider} is not configured (need {hint}).", file=sys.stderr)
        return 2
    precheck = None
    if args.precheck:
        precheck = CHECKERS[args.precheck]()
        if not precheck.is_configured():
            print(f"{args.precheck} is not configured (need {CHECKER_HINTS[args.precheck]}).", file=sys.stderr)
            return 2

    cases = load_cases(args.cases or CASES_DIR.glob("*.jsonl"), args.ids)
    if not cases:
        print("no cases found", file=sys.stderr)
        return 2
    # Free OpenAI-compatible tiers allow ~10–30 requests a minute (Groq free: 10 RPM).
    sleep = args.sleep if args.sleep is not None else DEFAULT_SLEEP_S.get(
        args.provider, 7.0 if args.provider.startswith("compat:") else 0.0)
    report = run(cases, provider, sleep=sleep,
                 retry_delays=EVAL_RETRY_DELAYS if args.provider != "rule" else None,
                 progress=lambda line: print(line, file=sys.stderr, flush=True), profile=profile,
                 precheck=precheck)
    report["meta"] = {"date": (args.date or dt.date.today()).isoformat(), "provider": args.provider,
                      "model": getattr(provider, "model_name", None), "sleep_s": sleep,
                      "profile": profile["profile_name"] if profile else None,
                      "precheck": args.precheck,
                      "case_files": sorted({p.name for p in (args.cases or CASES_DIR.glob('*.jsonl'))})}
    path = write_report(report, args.out)
    print(to_markdown(report))
    print(f"report: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
