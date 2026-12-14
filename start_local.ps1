param(
    [switch]$Production
)

$ErrorActionPreference = "Stop"
$pgBin = "$env:LOCALAPPDATA\PostgreSQL\pgsql\bin"
$pgData = "$env:LOCALAPPDATA\PostgreSQL\data"
$pgLog = "$env:LOCALAPPDATA\PostgreSQL\postgres.log"

if (Test-Path "$pgBin\pg_ctl.exe") {
    $statusOut = & "$pgBin\pg_ctl.exe" -D $pgData status 2>&1
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Starting PostgreSQL 17 on port 5432..."
        & "$pgBin\pg_ctl.exe" -D $pgData -l $pgLog -o "-p 5432" start
    } else {
        Write-Host "PostgreSQL 17 is already running."
    }
}

.\.venv\Scripts\python.exe manage.py migrate

if ($Production) {
    .\.venv\Scripts\python.exe manage.py collectstatic --noinput
    Write-Host "Serving LongDriveGo with Waitress on http://127.0.0.1:8000 ..."
    .\.venv\Scripts\python.exe -m waitress --host=127.0.0.1 --port=8000 LongDriveGo.wsgi:application
} else {
    Write-Host "Starting LongDriveGo development server on http://127.0.0.1:8000 ..."
    .\.venv\Scripts\python.exe manage.py runserver 8000
}
