# scripts

## nightly_eval.ps1 — weekly model comparison (Windows)
Runs `python -m eval.run` for the Gemini models and every local Ollama model and
writes reports to `eval/reports/`. Needs the folder's `.venv`, `.env` (Gemini key)
and Ollama installed. Manual run (PowerShell, in the repo folder):

    powershell -NoProfile -ExecutionPolicy Bypass -File scripts\nightly_eval.ps1

Every model runs twice: without a profile (legacy prompts) and with `--profile roman`
(profile context + transfer hints). At the end `python -m eval.compare` writes
`eval/reports/compare-<date>.md` (without → with, per model: detection, text match,
false positives, transfer source, `lexical` and `register` recall). Put that table into
the Monday report. Only one variant: `-Profiles ""` or `-Profiles roman`.
Note: gemini-2.5-flash free tier (20 requests/day) cannot finish even one run; the
second run stops at once on the quota (no wasted retries).

Scheduled: Windows Task Scheduler task "LingMate nightly eval", Sunday 19:00.
A Claude scheduled task bound to Roman's computer then picks up the new reports
and opens a PR into `agent/dev`.

### Time limit, downloads, dates (docs/feedback/2026-11-16)
- **Time budget.** `-MaxHours 9` (default): after 9 h no new model run starts; the
  night still writes `compare-`/`hybrid-` and ends cleanly. In Task Scheduler set
  "Stop the task if it runs longer than" **above** it (10 h). With the old 3 h limit
  pass `-MaxHours 2.5`.
- **Downloads first (Roman 2026-12-27).** The nightly starts by calling
  `scripts\pull_candidates.ps1`: it downloads the candidates from `eval/model_candidates.txt`
  on `origin/agent/dev` that are not installed yet (usually none, a few seconds), so a new
  candidate is evaluated the same Sunday. Before, the pull ran at the very end and was
  not reached on long nights (`gemma4:e2b-it-qat` waited three Sundays). A model that
  still could not be pulled shows as `not installed yet` in the log. You can also run it
  by hand any time:

      powershell -NoProfile -ExecutionPolicy Bypass -File scripts\pull_candidates.ps1

  Log: `eval/reports/pull-<date>.log`, progress bars stripped (`python -m eval.logfilter`).
  `-PullLast` on the nightly restores the old "evaluate, then pull at the end" order.
- **One date per night.** Every report, `compare-` and `hybrid-` gets the start date
  (`eval.run --date`), even when the run crosses midnight.
- **Archive.** Before `git pull` only the untracked reports that `agent/dev` already has
  are moved to `_local_archive`; reports not picked up yet stay in `eval/reports/`
  whatever their date, so the pickup finds them after a late or repeated run.

## GECToR and removing dropped models (2026-12-12)
- `nightly_eval.ps1` installs `requirements-eval.txt` (onnxruntime, tokenizers, huggingface_hub), runs
  `eval.run --provider gector` once when `models\gector-bert-es\model.onnx` (or `$env:GECTOR_MODEL_DIR`)
  exists, then `eval.hybrid --checker gector` → `hybrid-gector-<date>.md`. If the files are missing it
  downloads them at the end of the night (~440 MB, Hugging Face, pinned revision).
- `pull_candidates.ps1` now also **removes** installed models that `eval/model_candidates.txt` marks as
  dropped or replaced (comment lines with `ollama rm <tag>`), unless the tag is a candidate again.
  The log says `rm <tag>`.

## backup_db.ps1 — copy of the hosted database (roadmap C.8 c)
Copies the Neon database into `backups\lingmate-<date>.sqlite3` (newest 14 kept, log
`backups\backup.log`). Needs `LINGMATE_BACKUP_DATABASE_URL=<Neon address>` in `.env`
(not `LINGMATE_DATABASE_URL`, so the local app keeps its own SQLite). Neon's free plan
restores only the last 6 hours, so this file is the real backup.

    powershell -NoProfile -ExecutionPolicy Bypass -File scripts\backup_db.ps1

Open a backup locally: `$env:LINGMATE_DB_PATH="backups\lingmate-2026-12-19.sqlite3"; python main.py`.
Put it back after a loss: `python -m core.migrate_pg --from backups\lingmate-<date>.sqlite3 --to <Neon address>`.
