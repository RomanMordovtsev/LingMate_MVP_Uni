# LingMate: copy the hosted database (Neon) into a local SQLite file (roadmap C.8 c).
# Neon's free plan keeps only a 6-hour restore window, so this is our own daily backup.
# Needs LINGMATE_BACKUP_DATABASE_URL in .env (the same Neon address as on Render).
# Writes backups\lingmate-<date>.sqlite3, keeps the newest 14. Log: backups\backup.log
# Run by hand or as a Windows Task Scheduler task (e.g. daily, or before the Sunday eval):
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\backup_db.ps1

param(
    [string]$Out = "backups",
    [int]$Keep = 14
)

$ErrorActionPreference = "Continue"
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
Set-Location (Join-Path $PSScriptRoot "..")
New-Item -ItemType Directory -Force -Path $Out | Out-Null
$py = ".\.venv\Scripts\python.exe"
& $py -m core.export_db --out $Out --keep $Keep 2>&1 |
    ForEach-Object { "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $_" } |
    Out-File -Append -Encoding utf8 (Join-Path $Out "backup.log")
exit $LASTEXITCODE
