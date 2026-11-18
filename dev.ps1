<#
.SYNOPSIS
    Prepare a development checkout and start the app.

.DESCRIPTION
    Runs, in order:
      1. uv sync                  - dependencies from uv.lock
      2. migrate                  - backing up db.sqlite3 first if anything is pending
      3. compilemessages          - only if gettext is installed (the .mo files are
                                    committed, so a machine without it still works)
      4. collectstatic            - a prerequisite of runserver *and* pytest, because
                                    the manifest storage is used in every mode
      5. seed_demo                - only on a database with no accounts yet, or with -Seed
      6. runserver

    db.sqlite3 is never deleted or replaced. The backup made before migrating goes
    to backups/ under DATA_DIR, which is gitignored.

.EXAMPLE
    .\dev.ps1
.EXAMPLE
    .\dev.ps1 -Port 8100 -NoReload     # templates and catalogues cached per process
.EXAMPLE
    .\dev.ps1 -Fast                    # skip uv sync and compilemessages
#>
[CmdletBinding()]
param(
    [int]$Port = 8000,
    [switch]$NoReload,
    [switch]$Seed,
    [switch]$Fast
)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

function Step([string]$text) { Write-Host "`n==> $text" -ForegroundColor Cyan }

function Invoke-Checked {
    # Native commands do not throw on a non-zero exit code in Windows PowerShell 5.1.
    & $args[0] $args[1..($args.Count - 1)]
    if ($LASTEXITCODE -ne 0) { throw "Failed ($LASTEXITCODE): $($args -join ' ')" }
}

function Manage { Invoke-Checked uv run python manage.py @args }

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    throw "uv is not on PATH. Install it: winget install astral-sh.uv"
}

# gettext is installed per user; a shell opened before the install does not see it.
$gettextBin = Join-Path $env:LOCALAPPDATA 'Programs\gettext-iconv\bin'
if ((Test-Path $gettextBin) -and -not (Get-Command msgfmt -ErrorAction SilentlyContinue)) {
    $env:PATH = "$gettextBin;$env:PATH"
}

$dataDir = if ($env:TIMETRACK_DATA_DIR) { $env:TIMETRACK_DATA_DIR } else { $PSScriptRoot }
$db = Join-Path $dataDir 'db.sqlite3'

if (-not $Fast) {
    Step 'Syncing dependencies'
    Invoke-Checked uv sync
}

Step 'Applying migrations'
$pending = uv run python manage.py showmigrations --plan | Select-String '^\[ \]'
if ($LASTEXITCODE -ne 0) { throw 'showmigrations failed' }
if ($pending -and (Test-Path $db)) {
    $backupDir = Join-Path $dataDir 'backups'
    New-Item -ItemType Directory -Force $backupDir | Out-Null
    $backup = Join-Path $backupDir ("db-{0:yyyyMMdd-HHmmss}.sqlite3" -f (Get-Date))
    # Through SQLite's own backup API, so a WAL that has not been checkpointed is included.
    Invoke-Checked uv run python -c "import sqlite3,sys; s=sqlite3.connect(sys.argv[1]); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" $db $backup
    Write-Host "$($pending.Count) pending - database backed up to $backup"
}
Manage migrate

if (-not $Fast) {
    Step 'Compiling translations'
    if (Get-Command msgfmt -ErrorAction SilentlyContinue) {
        Manage compilemessages -l de --ignore=.venv
    } else {
        Write-Host 'gettext not found - using the committed .mo files (winget install mlocati.GetText)' -ForegroundColor Yellow
    }
}

Step 'Collecting static files'
Manage collectstatic --noinput -v 0

$hasAccounts = uv run python manage.py shell -c "from django.contrib.auth import get_user_model; print(get_user_model().objects.exists())"
if ($Seed -or ($hasAccounts -match 'False')) {
    Step 'Seeding demo data'
    Manage seed_demo
}

# Which demo accounts exist and still have the demo password - one changed by
# hand is not listed, because the banner would be printing a wrong password.
$devPassword = 'timetracking-dev-pass'
$devUsers = @(uv run python manage.py shell -c @"
from django.contrib.auth import get_user_model
for u in get_user_model().objects.filter(username__in=['anna', 'ben', 'admin']).order_by('username'):
    if u.check_password('$devPassword'):
        print('DEVUSER', u.username, 'staff' if u.is_staff else '')
"@ | Select-String '^DEVUSER' | ForEach-Object { $_.Line })

Step 'Starting the server'
$url = "http://127.0.0.1:$Port/"
$serverArgs = "run python manage.py runserver 127.0.0.1:$Port"
if ($NoReload) { $serverArgs += ' --noreload' }
$server = Start-Process uv -ArgumentList $serverArgs -NoNewWindow -PassThru

# Wait until it answers, then say where it is. Ctrl+C stops the server.
$up = $false
for ($i = 0; $i -lt 120 -and -not $server.HasExited; $i++) {
    try {
        Invoke-WebRequest "$($url)accounts/login/" -UseBasicParsing -TimeoutSec 2 | Out-Null
        $up = $true; break
    } catch { Start-Sleep -Milliseconds 500 }
}

if ($up) {
    Write-Host ''
    Write-Host '  ------------------------------------------------' -ForegroundColor Green
    Write-Host "  Time Tracking is running at $url" -ForegroundColor Green
    if ($devUsers.Count) {
        Write-Host ''
        Write-Host '  Dev accounts:'
        foreach ($line in $devUsers) {
            $parts = $line -split ' '
            $note = if ($parts[2]) { ' (administrator)' } else { '' }
            Write-Host ("    {0,-8} / {1}{2}" -f $parts[1], $devPassword, $note)
        }
    } else {
        Write-Host '  No demo accounts with the dev password (.\dev.ps1 -Seed creates them).' -ForegroundColor Yellow
    }
    Write-Host '  Stop with Ctrl+C.'
    Write-Host '  ------------------------------------------------' -ForegroundColor Green
    Write-Host ''
}

$server.WaitForExit()
exit $server.ExitCode
