param(
    [Parameter(Mandatory = $true)]
    [string]$BackupFolder,
    [string]$ContainerName = "costintel-postgres-prod",
    [string]$DbUser = "costintel",
    [string]$DbName = "costintel"
)
$ErrorActionPreference = "Stop"

$dumpFile = Join-Path $BackupFolder "postgres.dump"
if (-not (Test-Path $dumpFile)) {
    throw "postgres.dump not found in $BackupFolder"
}

Write-Host "Restoring PostgreSQL into container $ContainerName..."
Get-Content -LiteralPath $dumpFile -Raw |
    docker exec -i $ContainerName psql -U $DbUser -d $DbName --set ON_ERROR_STOP=1

$uploadsZip = Join-Path $BackupFolder "private_uploads.zip"
if (Test-Path $uploadsZip) {
    Write-Host "Restoring private uploads..."
    Expand-Archive -Path $uploadsZip -DestinationPath ".\backend\data" -Force
}

Write-Host "Restore complete from $BackupFolder"
