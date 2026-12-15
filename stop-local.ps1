$ErrorActionPreference = "SilentlyContinue"

$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PidFile = Join-Path $RootDir ".local-pids.json"

if (Test-Path $PidFile) {
    $pids = Get-Content $PidFile | ConvertFrom-Json
    foreach ($p in @($pids.backend_pid, $pids.frontend_pid)) {
        if ($p) {
            Write-Host "Stopping process tree PID $p ..."
            & taskkill.exe /PID $p /T /F | Out-Null
        }
    }
    Remove-Item $PidFile -Force
    Write-Host "Local CostIntel AI processes stopped."
} else {
    Write-Host "No .local-pids.json found. Checking ports 8000 and 3000..."
    foreach ($port in @(8000, 3000)) {
        $conns = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
        foreach ($c in $conns) {
            & taskkill.exe /PID $c.OwningProcess /T /F | Out-Null
        }
    }
    Write-Host "Done."
}
