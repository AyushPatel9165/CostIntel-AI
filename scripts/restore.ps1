param(
    [Parameter(Mandatory = $true)]
    [string]$BackupFolder,
    [string]$ContainerName = "costintel-postgres",
    [string]$DbUser = "costintel",
    [string]$DbName = "costintel",
    [switch]$DryRun,
    [switch]$WhatIf,
    [switch]$Force
)
$ErrorActionPreference = "Stop"

function Write-Info { param([string]$Message) Write-Host "[INFO] $Message" -ForegroundColor Cyan }
function Write-Warn { param([string]$Message) Write-Host "[WARN] $Message" -ForegroundColor Yellow }
function Write-ErrorMsg { param([string]$Message) Write-Host "[ERROR] $Message" -ForegroundColor Red }

if ($DryRun -or $WhatIf) {
    Write-Warn "DRY RUN / WHAT-IF MODE: No actual restore will be performed."
}

if (-not (Test-Path $BackupFolder)) {
    Write-ErrorMsg "Backup folder not found: $BackupFolder"
    exit 1
}

$dumpFile = Join-Path $BackupFolder "postgres.dump"
if (-not (Test-Path $dumpFile)) {
    Write-ErrorMsg "postgres.dump not found in $BackupFolder"
    exit 1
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
    Write-ErrorMsg "Container '$ContainerName' is not running (status: $containerStatus). Restore requires a running container."
    exit 1
}

# Safety confirmation for destructive operation
if (-not $Force -and -not $DryRun -and -not $WhatIf) {
    $confirm = Read-Host "⚠ This will OVERWRITE the database '$DbName' in container '$ContainerName'. Type 'YES' to confirm"
    if ($confirm -ne "YES") {
        Write-Warn "Restore cancelled by user."
        exit 0
    }
}

Write-Info "Restoring PostgreSQL into container $ContainerName..."
$psqlCmd = "docker exec -i $ContainerName psql -U $DbUser -d $DbName --set ON_ERROR_STOP=1"
if ($DryRun -or $WhatIf) {
    Write-Info "Would run: Get-Content '$dumpFile' -Raw | $psqlCmd"
    Write-Info "Database '$DbName' would be overwritten."
} else {
    try {
        Get-Content -LiteralPath $dumpFile -Raw | Invoke-Expression $psqlCmd
        Write-Info "PostgreSQL restore completed."
    } catch {
        Write-ErrorMsg "psql restore failed: $_"
        exit 1
    }
}

$uploadsZip = Join-Path $BackupFolder "private_uploads.zip"
if (Test-Path $uploadsZip) {
    Write-Info "Restoring private uploads from $uploadsZip..."
    $destPath = ".\backend\data"
    if ($DryRun -or $WhatIf) {
        Write-Info "Would extract to: $destPath"
    } else {
        if (Test-Path $destPath -and -not $Force) {
            $confirm = Read-Host "⚠ Destination '$destPath' exists. Overwrite? Type 'YES' to confirm"
            if ($confirm -ne "YES") {
                Write-Warn "Uploads restore skipped by user."
            } else {
                try {
                    Expand-Archive -Path $uploadsZip -DestinationPath $destPath -Force
                    Write-Info "Uploads restore completed."
                } catch {
                    Write-ErrorMsg "Failed to extract uploads: $_"
                    exit 1
                }
            }
        } else {
            try {
                Expand-Archive -Path $uploadsZip -DestinationPath $destPath -Force
                Write-Info "Uploads restore completed."
            } catch {
                Write-ErrorMsg "Failed to extract uploads: $_"
                exit 1
            }
        }
    }
} else {
    Write-Warn "No private_uploads.zip found in backup folder (skipping)"
}

if (-not $DryRun -and -not $WhatIf) {
    Write-Info "Restore complete from $BackupFolder"
} else {
    Write-Info "Dry run complete. No changes were made."
}
