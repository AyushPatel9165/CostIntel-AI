param(
    [string]$BackupDir = ".\backups",
    [string]$ContainerName = "costintel-postgres",
    [string]$DbUser = "costintel",
    [string]$DbName = "costintel",
    [switch]$DryRun,
    [switch]$WhatIf
)
$ErrorActionPreference = "Stop"

function Write-Info { param([string]$Message) Write-Host "[INFO] $Message" -ForegroundColor Cyan }
function Write-Warn { param([string]$Message) Write-Host "[WARN] $Message" -ForegroundColor Yellow }
function Write-ErrorMsg { param([string]$Message) Write-Host "[ERROR] $Message" -ForegroundColor Red }

if ($DryRun -or $WhatIf) {
    Write-Warn "DRY RUN / WHAT-IF MODE: No actual backup will be performed."
}

# Validate container exists
$containerCheck = docker ps -a --filter "name=^/$ContainerName$" --format "{{.Names}}"
if (-not $containerCheck) {
    Write-ErrorMsg "Container '$ContainerName' not found. Available containers:"
    docker ps -a --format "table {{.Names}}\t{{.Status}}"
    exit 1
}

$containerStatus = docker inspect -f '{{.State.Status}}' $ContainerName 2>$null
if ($containerStatus -ne "running") {
    Write-Warn "Container '$ContainerName' is not running (status: $containerStatus). Backup may fail."
}

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$targetDir = Join-Path $BackupDir $stamp

if (-not $DryRun -and -not $WhatIf) {
    New-Item -ItemType Directory -Path $targetDir -Force | Out-Null
} else {
    Write-Info "Would create backup directory: $targetDir"
}

Write-Info "Backing up PostgreSQL from container $ContainerName..."
$pgDumpCmd = "docker exec $ContainerName pg_dump -U $DbUser --clean --if-exists --format=plain $DbName"
if ($DryRun -or $WhatIf) {
    Write-Info "Would run: $pgDumpCmd"
    Write-Info "Would save to: $(Join-Path $targetDir 'postgres.dump')"
} else {
    try {
        Invoke-Expression $pgDumpCmd | Set-Content -LiteralPath (Join-Path $targetDir "postgres.dump") -Encoding utf8
        Write-Info "PostgreSQL dump completed."
    } catch {
        Write-ErrorMsg "pg_dump failed: $_"
        exit 1
    }
}

$uploadsPath = ".\backend\data\uploads"
if (Test-Path $uploadsPath) {
    Write-Info "Archiving private uploads from $uploadsPath..."
    $zipPath = Join-Path $targetDir "private_uploads.zip"
    if ($DryRun -or $WhatIf) {
        Write-Info "Would create archive: $zipPath"
    } else {
        try {
            Compress-Archive -Path $uploadsPath -DestinationPath $zipPath -Force
            Write-Info "Uploads archive completed."
        } catch {
            Write-Warn "Failed to archive uploads: $_"
        }
    }
} else {
    Write-Warn "Uploads path not found: $uploadsPath (skipping)"
}

if (-not $DryRun -and -not $WhatIf) {
    Write-Info "Backup complete: $targetDir"
} else {
    Write-Info "Dry run complete. No files were written."
}
