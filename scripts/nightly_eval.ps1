# LingMate: weekly model comparison on Roman's Windows computer (roadmap 5.6).
# Run by Windows Task Scheduler (see scripts/README.md). Uses the local .env
# (Gemini key) and the local Ollama; keys never leave this computer.
# Output: eval/reports/*.json + *.md, and eval/reports/nightly-<date>.log.

param(
    [string[]]$GeminiModels = @("gemini-flash-lite-latest", "gemini-3.1-flash-lite"),
    [string[]]$OllamaModels = @(),  # empty = every model from `ollama list`
    # Each model runs once per profile: "" = no profile (legacy prompts), "roman" =
    # eval/profiles/roman.json (profile context + transfer hints), so the report shows
    # whether the hints help (docs/feedback/2026-11-11).
    [string[]]$Profiles = @("", "roman"),
    # LanguageTool (rule-based checker, docs/feedback/2026-11-14 §2): one run alone, then
    # eval.hybrid combines it with every LLM report of the night (no extra model calls).
    # Uses $env:LANGUAGETOOL_URL if set (local server), else the public API (~2 min).
    [switch]$NoLanguageTool,
    # Stop starting new model runs after this many hours, so compare/hybrid still run
    # and the night ends cleanly (15.11: the 3 h Task Scheduler limit killed the run
    # mid-model). Keep it below the task's own "stop the task if it runs longer than".
    [double]$MaxHours = 9,
    # Missing candidates are pulled at the START of the night (Roman 2026-12-27): with the
    # compat providers the night got long and the end-of-night pull was never reached,
    # so gemma4:e2b-it-qat waited three Sundays. Only missing models are pulled (usually
    # none, a few seconds); the 9 h -MaxHours budget absorbs a one-off download.
    # -PullLast restores the old order (evaluate what is installed, pull at the end).
    [switch]$PullLast
)

$ErrorActionPreference = "Continue"
$env:PYTHONIOENCODING = "utf-8"   # Windows console is cp1251; eval prints Spanish text
$env:PYTHONUTF8 = "1"
Set-Location (Join-Path $PSScriptRoot "..")
$date = Get-Date -Format "yyyy-MM-dd"   # one date for the whole night, even past midnight
$start = Get-Date
New-Item -ItemType Directory -Force -Path "eval\reports" | Out-Null
$log = "eval\reports\nightly-$date.log"
function Log($msg) { "$(Get-Date -Format 'HH:mm:ss') $msg" | Out-File -Append -Encoding utf8 $log }
function OverBudget() { ((Get-Date) - $start).TotalHours -ge $MaxHours }
function RunEval($provider, $model) {
    foreach ($p in $Profiles) {
        if (OverBudget) { Log "SKIP $provider $model profile=$(if ($p) { $p } else { 'none' }): over the $MaxHours h budget"; continue }
        $extra = @()
        if ($p) { $extra = @("--profile", $p) }
        Log "$provider $model profile=$(if ($p) { $p } else { 'none' })"
        & $py -m eval.run --provider $provider --model $model --date $date @extra 2>&1 | Out-File -Append -Encoding utf8 $log
    }
}

Log "start"
git fetch origin 2>&1 | Out-Null
git checkout agent/dev 2>&1 | Out-File -Append -Encoding utf8 $log
# Reports from earlier runs are committed to agent/dev by the pickup PRs; the local
# untracked copies would block `git pull` ("untracked files would be overwritten").
# Move ONLY the untracked reports that agent/dev already has (= already picked up).
# Reports not picked up yet stay where the pickup looks for them, whatever their date
# (docs/feedback/2026-11-16 §4: a run past midnight or a re-run the next day used to
# archive the previous night's reports before the pickup copied them).
$archive = "eval\reports\_local_archive"
New-Item -ItemType Directory -Force -Path $archive | Out-Null
$pickedUp = @(git ls-tree -r --name-only origin/agent/dev eval/reports)
git ls-files --others --exclude-standard eval/reports | ForEach-Object {
    if ($pickedUp -contains $_) { Move-Item -Force $_ (Join-Path $archive (Split-Path $_ -Leaf)) }
}
$headBefore = (git rev-parse HEAD)
git pull --ff-only 2>&1 | Out-File -Append -Encoding utf8 $log
if ($LASTEXITCODE -ne 0) { Log "ERROR: git pull failed - running OLD code; see lines above"; }
Log ("code: " + (git log --oneline -1))
# PowerShell has already parsed THIS file before the pull, so a pulled change to the
# script itself would only work next week (22.11: the new LanguageTool / pull-at-the-end
# steps were skipped, the old script ran). If the pull changed the script, start the new
# version once with the same parameters and stop this one.
$headAfter = (git rev-parse HEAD)
if ($headBefore -ne $headAfter -and -not $env:LINGMATE_NIGHTLY_RESTARTED) {
    $changed = @(git diff --name-only $headBefore $headAfter -- scripts/nightly_eval.ps1)
    if ($changed.Count -gt 0) {
        Log "nightly_eval.ps1 changed in the pull - restarting with the new version"
        $env:LINGMATE_NIGHTLY_RESTARTED = "1"
        & $PSCommandPath @PSBoundParameters
        exit $LASTEXITCODE
    }
}

$py = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) { Log "no .venv found, stopping"; exit 1 }
& $py -m pip install -q -r requirements.txt 2>&1 | Out-File -Append -Encoding utf8 $log
# Eval-only packages (GECToR: onnxruntime, tokenizers, huggingface_hub; scouting 2026-12-12).
& $py -m pip install -q -r requirements-eval.txt 2>&1 | Out-File -Append -Encoding utf8 $log

foreach ($m in $GeminiModels) {
    RunEval "gemini" $m
}

# Roadmap 5.8: every OpenAI-compatible endpoint configured in .env (OPENAI_COMPAT_<NAME>_*).
# Only with the "roman" profile: free tiers allow ~100 requests a day per model, and the app on
# Render may share the same key, so one pass (~45 cases) instead of two.
$compat = @(& $py -m eval.run --list-compat 2>$null | Where-Object { $_ -like "compat:*" })
foreach ($c in $compat) {
    if (OverBudget) { Log "SKIP ${c} - over the $MaxHours h budget"; continue }
    Log "$c profile=roman"
    & $py -m eval.run --provider $c --profile roman --date $date 2>&1 | Out-File -Append -Encoding utf8 $log
}

if (-not $NoLanguageTool) {
    Log "languagetool $(if ($env:LANGUAGETOOL_URL) { $env:LANGUAGETOOL_URL } else { 'public API' })"
    & $py -m eval.run --provider languagetool --date $date 2>&1 | Out-File -Append -Encoding utf8 $log
}

# GECToR (proofbird/gector-bert-es, ONNX on CPU, ~1 min): runs once alone like LanguageTool;
# eval.hybrid --checker gector combines it with every LLM report. The model files (~440 MB,
# models\gector-bert-es or $env:GECTOR_MODEL_DIR) are downloaded at the end of the night.
$gectorDir = if ($env:GECTOR_MODEL_DIR) { $env:GECTOR_MODEL_DIR } else { "models\gector-bert-es" }
$haveGector = Test-Path (Join-Path $gectorDir "model.onnx")
if ($haveGector) {
    Log "gector $gectorDir"
    & $py -m eval.run --provider gector --date $date 2>&1 | Out-File -Append -Encoding utf8 $log
} else { Log "gector: model files not there yet (downloaded at the end of the night)" }

# Make sure Ollama is up.
try { Invoke-RestMethod http://127.0.0.1:11434/api/tags -TimeoutSec 5 | Out-Null }
catch { Log "starting ollama"; Start-Process ollama -ArgumentList "serve" -WindowStyle Hidden; Start-Sleep 15 }

# Candidate list maintained by the agent (roadmap 5.7). Downloads are a separate step
# (scripts\pull_candidates.ps1, at the start unless -PullLast); then we evaluate what is installed.
$cand = "eval\model_candidates.txt"
if ($OllamaModels.Count -eq 0 -and (Test-Path $cand)) {
    if (-not $PullLast) {
        Log "pull missing candidates (see pull-$date.log)"
        & (Join-Path $PSScriptRoot "pull_candidates.ps1") -Log "eval\reports\pull-$date.log"
    }
    $OllamaModels = Get-Content $cand | ForEach-Object { ($_ -split "#")[0].Trim() } | Where-Object { $_ }
    try { $have = (Invoke-RestMethod http://127.0.0.1:11434/api/tags -TimeoutSec 10).models.name } catch { $have = @() }
    $OllamaModels = @($OllamaModels | Where-Object {
        if ($have -contains $_ -or $have -contains "${_}:latest") { $true }
        else { Log "not installed yet: $_ (pull failed or skipped, see pull-$date.log)"; $false }
    })
}
if ($OllamaModels.Count -eq 0 -and -not (Test-Path $cand)) {
    try { $OllamaModels = (Invoke-RestMethod http://127.0.0.1:11434/api/tags -TimeoutSec 10).models.name }
    catch { Log "ollama not reachable, skipping local models" }
}
foreach ($m in $OllamaModels) {
    if ($m -match "embed") { continue }
    RunEval "ollama" $m
}
Log "compare (no profile vs profile)"
& $py -m eval.compare --date $date --out "eval\reports\compare-$date.md" 2>&1 | Out-File -Append -Encoding utf8 $log
if (-not $NoLanguageTool) {
    Log "hybrid (LLM alone vs LLM + LanguageTool)"
    & $py -m eval.hybrid --date $date --out "eval\reports\hybrid-$date.md" 2>&1 | Out-File -Append -Encoding utf8 $log
}
if ($haveGector) {
    Log "hybrid (LLM alone vs LLM + GECToR)"
    & $py -m eval.hybrid --checker gector --date $date --out "eval\reports\hybrid-gector-$date.md" 2>&1 | Out-File -Append -Encoding utf8 $log
}
# -PullLast: downloads at the end, ready for next week. Separate log: pull-<date>.log.
if ($PullLast) {
    Log "pull missing candidates (see pull-$date.log)"
    & (Join-Path $PSScriptRoot "pull_candidates.ps1") -Log "eval\reports\pull-$date.log"
}
if (-not $haveGector) {
    Log "gector: downloading the model files"
    & $py -m core.checkers.gector --download 2>&1 | Out-File -Append -Encoding utf8 $log
}
Log "done"
