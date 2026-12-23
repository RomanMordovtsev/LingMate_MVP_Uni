# LingMate: run the eval NOW on every free cloud model (roadmap 5.8), on Roman's computer.
# Uses the OPENAI_COMPAT_<NAME>_* endpoints from the local .env (keys never leave this computer)
# and tries several models per provider. Each model = one pass of all eval cases with the
# "roman" profile (~65 requests), so a free tier's daily limit (Groq: ~100 requests a day per
# model) is enough. At the end: eval\reports\compare-<date>.md (all models of the day side by side).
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
    "groq"       = @("llama-3.3-70b-versatile", "openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b",
                     "meta-llama/llama-4-scout-17b-16e-instruct")
    # Cloudflare: one daily budget (10 000 neurons) for ALL models — cheap ones first, so the
    # 70B / 120B runs at the end may stop early on «quota» (that shows in their report).
    "cf"         = @("@cf/qwen/qwen3-30b-a3b-fp8", "@cf/google/gemma-3-12b-it",
                     "@cf/mistralai/mistral-small-3.1-24b-instruct", "@cf/meta/llama-4-scout-17b-16e-instruct",
                     "@cf/meta/llama-3.3-70b-instruct-fp8-fast", "@cf/openai/gpt-oss-120b")
    "openrouter" = @("meta-llama/llama-3.3-70b-instruct:free", "z-ai/glm-5.3:free")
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
