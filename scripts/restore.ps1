$ErrorActionPreference = "Stop"
param(
    [Parameter(Mandatory = $true)]
    [string]$BackupFolder,
    [string]$ContainerName = "costintel-postgres-prod",
    [string]$DbUser = "costintel",
    [string]$DbName = "costintel"
)

$dumpFile = Join-Path $BackupFolder "postgres.dump"
if (-not (Test-Path $dumpFile)) {
    throw "postgres.dump not found in $BackupFolder"
}

Write-Host "Restoring PostgreSQL into container $ContainerName..."
Get-Content -Encoding Byte -ReadCount 0 $dumpFile | docker exec -i $ContainerName pg_restore -U $DbUser -d $DbName --clean --if-exists

$uploadsZip = Join-Path $BackupFolder "private_uploads.zip"
if (Test-Path $uploadsZip) {
    Write-Host "Restoring private uploads..."
    Expand-Archive -Path $uploadsZip -DestinationPath ".\backend\data" -Force
}

Write-Host "Restore complete from $BackupFolder"
