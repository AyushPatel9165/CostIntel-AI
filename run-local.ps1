$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $RootDir "backend"
$FrontendDir = Join-Path $RootDir "frontend"
$VenvPython = Join-Path $RootDir ".venv\Scripts\python.exe"
$VenvAlembic = Join-Path $RootDir ".venv\Scripts\alembic.exe"
$PidFile = Join-Path $RootDir ".local-pids.json"

if (-not (Test-Path $VenvPython)) {
    Write-Error "Virtual environment not found at $VenvPython. Create it with: python -m venv .venv && .\.venv\Scripts\pip install -r backend\requirements.txt"
}

if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
    Write-Host "Installing frontend dependencies..."
    npm --prefix $FrontendDir install
}

# Load .env variables if present (without overwriting already-set env vars)
$EnvFile = Join-Path $RootDir ".env"
if (Test-Path $EnvFile) {
    Get-Content $EnvFile | ForEach-Object {
        $line = $_.Trim()
        if ($line -and -not $line.StartsWith("#") -and $line.Contains("=")) {
            $parts = $line.Split("=", 2)
            $key = $parts[0].Trim()
            $val = $parts[1].Trim()
            if (-not [Environment]::GetEnvironmentVariable($key)) {
                [Environment]::SetEnvironmentVariable($key, $val, "Process")
            }
        }
    }
}

# Default to local SQLite if DATABASE_URL is unset
$DataDir = Join-Path $BackendDir "data"
New-Item -ItemType Directory -Path $DataDir -Force | Out-Null
$DefaultSqliteUrl = "sqlite+pysqlite:///" + (Join-Path $DataDir "local.db").Replace("\", "/")

if (-not $env:DATABASE_URL) {
    $env:DATABASE_URL = $DefaultSqliteUrl
} elseif ($env:DATABASE_URL -match "postgresql.*@(localhost|127\.0\.0\.1):5432") {
    $tcp = New-Object System.Net.Sockets.TcpClient
    try {
        $ar = $tcp.BeginConnect("127.0.0.1", 5432, $null, $null)
        $connected = $ar.AsyncWaitHandle.WaitOne(500, $false) -and $tcp.Connected
    } catch {
        $connected = $false
    } finally {
        $tcp.Close()
    }
    if (-not $connected) {
        Write-Host "PostgreSQL on localhost:5432 is not running; falling back to local SQLite."
        $env:DATABASE_URL = $DefaultSqliteUrl
    }
}
if (-not $env:NEXT_PUBLIC_API_URL) {
    $env:NEXT_PUBLIC_API_URL = "http://localhost:8000"
}

Write-Host "Using DATABASE_URL: $($env:DATABASE_URL)"

# Run Alembic migrations
Push-Location $BackendDir
try {
    & $VenvAlembic upgrade head
    if ($LASTEXITCODE -ne 0) {
        throw "Alembic migration failed"
    }

    # Run idempotent seeders
    $env:PYTHONPATH = $BackendDir
    & $VenvPython -c "from app.core.database import SessionLocal; from app.costing.seed import ensure_phase2_seed_data; from app.services.company_seed import ensure_phase5_seed_data; db = SessionLocal(); ensure_phase2_seed_data(db); ensure_phase5_seed_data(db); db.close(); print('Seed complete')"
    if ($LASTEXITCODE -ne 0) {
        throw "Database seeding failed"
    }
} finally {
    Pop-Location
}

# Start Backend (port 8000) and Frontend (port 3000)
$BackendProc = Start-Process -FilePath $VenvPython `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000" `
    -WorkingDirectory $BackendDir `
    -PassThru

$FrontendProc = Start-Process -FilePath "npm.cmd" `
    -ArgumentList "run", "dev" `
    -WorkingDirectory $FrontendDir `
    -PassThru

@{
    backend_pid = $BackendProc.Id
    frontend_pid = $FrontendProc.Id
} | ConvertTo-Json | Set-Content -Path $PidFile -Encoding UTF8

Write-Host "Waiting for backend healthcheck on http://127.0.0.1:8000/api/v1/health ..."
$ready = $false
for ($i = 0; $i -lt 30; $i++) {
    try {
        $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/health" -TimeoutSec 2
        if ($health.status -eq "ok") {
            $ready = $true
            break
        }
    } catch {
        Start-Sleep -Seconds 1
    }
}

if (-not $ready) {
    Write-Warning "Backend did not respond to healthcheck within 30s."
} else {
    Write-Host "CostIntel AI local stack is running!"
    Write-Host "  Frontend: http://localhost:3000"
    Write-Host "  Backend:  http://localhost:8000/docs"
    Write-Host "  Health:   http://localhost:8000/api/v1/health"
    Write-Host "Run .\stop-local.ps1 to stop both processes."
}
