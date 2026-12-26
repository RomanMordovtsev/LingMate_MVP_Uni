# LingMate: run the eval NOW on every free cloud model (roadmap 5.8), on Roman's computer.
# Uses the OPENAI_COMPAT_<NAME>_* endpoints from the local .env (keys never leave this computer)
# and tries several models per provider. Each model = one pass of all eval cases with the
# "roman" profile (~65 requests), so a free tier's daily limit (Groq: 100 requests a day per
# model since Dec 2026, confirmed on console.groq.com/docs/rate-limits) is enough - but on that
# day the app's Groq fallback (gpt-oss-120b) has only ~35 requests left. At the end: eval\reports\compare-<date>.md (all models of the day side by side).
#
#   powershell -ExecutionPolicy Bypass -File scripts\compare_free_models.ps1
#   powershell -ExecutionPolicy Bypass -File scripts\compare_free_models.ps1 -Only groq
#
# Model ids checked on the providers' pages on 2026-12-23 (docs/models/free-providers-2026-12-23.md);
# a model the provider no longer serves just fails in its report — the others still run.

param(
    [string]$Only = "",          # run only this endpoint name (e.g. groq)
    [switch]$Gemini              # also run the Gemini models from .env (counts against the Gemini quota)
)

$ErrorActionPreference = "Continue"
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
Set-Location (Join-Path $PSScriptRoot "..")
$py = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) { Write-Host "Нет .venv — сначала: python -m venv .venv; .\.venv\Scripts\pip install -r requirements.txt"; exit 1 }
$date = Get-Date -Format "yyyy-MM-dd"
New-Item -ItemType Directory -Force -Path "eval\reports" | Out-Null
$log = "eval\reports\free-models-$date.log"
function Log($msg) { $line = "$(Get-Date -Format 'HH:mm:ss') $msg"; Write-Host $line; $line | Out-File -Append -Encoding utf8 $log }

# Models per endpoint NAME (the <NAME> in OPENAI_COMPAT_<NAME>_BASE_URL, lower case).
# The endpoint's own _MODEL is always run first; these are extra models on the same key.
$extra = @{
    # Model ids from the providers' own /models lists on Roman's keys, 2026-12-24
    # (scripts\list_compat_models.py). Groq no longer serves Llama chat models on the free plan.
    "groq"       = @("openai/gpt-oss-20b", "qwen/qwen3.8-27b")
    # Cloudflare: one daily budget (10 000 neurons) for ALL models - small ones first, so the
    # big runs at the end may stop early on quota (that shows in their report).
    # Scouting 2026-12-26: only the 5 models the 24.12 run never reached (quota ran out);
    # glm-4.7-flash (44 %) and mistral-small-3.1 (32 % false positives) were measured and are out.
    "cf"         = @("@cf/openai/gpt-oss-120b", "@cf/qwen/qwen3.8-27b", "@cf/utter-project/eurollm-9b-it",
                     "@cf/deepseek-ai/deepseek-v4.1-flash-1214", "@cf/zai-org/glm-5.3")
    # OpenRouter free models: shared pool, 6/63 answered on 24.12 (429 upstream) -> not run any more.
    "openrouter" = @()
    # NVIDIA build.nvidia.com: only the endpoint's own model (qwen/qwen4-35b-a3b, background
    # analyses). 24.12: glm-5.3-flash 8/63 at 137 s, minimax / kimi / nemotron-ultra / step-5
    # hit the 180 s timeout -> dropped (scouting 2026-12-26).
    "nvidia"     = @()
}

$endpoints = @(& $py -m eval.run --list-compat 2>$null | Where-Object { $_ -like "compat:*" } | ForEach-Object { $_.Substring(7) })
if ($Only) { $endpoints = @($endpoints | Where-Object { $_ -eq $Only }) }
if (-not $endpoints.Count) { Log "В .env нет ни одной точки OPENAI_COMPAT_* (см. docs/models/free-providers-2026-12-23.md)"; exit 1 }
Log "endpoints: $($endpoints -join ', ')"
$done = @{}   # the same model on the same base URL (e.g. groq + groqoss) runs once

foreach ($e in $endpoints) {
    $own = (Get-Content .env | Where-Object { $_ -match "^OPENAI_COMPAT_$($e.ToUpper())_MODEL=" } | ForEach-Object { ($_ -split "=", 2)[1].Trim() })
    $models = @($own) + @($extra[$e]) | Where-Object { $_ } | Select-Object -Unique
    $base = (Get-Content .env | Where-Object { $_ -match "^OPENAI_COMPAT_$($e.ToUpper())_BASE_URL=" } | ForEach-Object { ($_ -split "=", 2)[1].Trim() })
    foreach ($m in $models) {
        if ($done.ContainsKey("$base|$m")) { Log "skip compat:$e $m (already run)"; continue }
        $done["$base|$m"] = 1
        Log "compat:$e $m"
        & $py -m eval.run --provider "compat:$e" --model $m --profile roman --date $date 2>&1 | Out-File -Append -Encoding utf8 $log
    }
}
if ($Gemini) {
    foreach ($m in @("gemini-3.1-flash-lite", "gemini-flash-lite-latest")) {
        Log "gemini $m"
        & $py -m eval.run --provider gemini --model $m --profile roman --date $date 2>&1 | Out-File -Append -Encoding utf8 $log
    }
}
& $py -m eval.compare --date $date --out "eval\reports\compare-$date.md" 2>&1 | Out-File -Append -Encoding utf8 $log
Log "готово: eval\reports\compare-$date.md (отчёты по моделям рядом). Отправь их агенту: git add eval/reports; или просто напиши в чат."
