$ErrorActionPreference = "Stop"
param(
    [string]$BackupDir = ".\backups",
    [string]$ContainerName = "costintel-postgres-prod",
    [string]$DbUser = "costintel",
    [string]$DbName = "costintel"
)

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$targetDir = Join-Path $BackupDir $stamp
New-Item -ItemType Directory -Path $targetDir -Force | Out-Null

Write-Host "Backing up PostgreSQL from container $ContainerName..."
docker exec $ContainerName pg_dump -U $DbUser -Fc $DbName > (Join-Path $targetDir "postgres.dump")

$uploadsPath = ".\backend\data\uploads"
if (Test-Path $uploadsPath) {
    Write-Host "Archiving private uploads from $uploadsPath..."
    Compress-Archive -Path $uploadsPath -DestinationPath (Join-Path $targetDir "private_uploads.zip") -Force
}

Write-Host "Backup complete: $targetDir"
