$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Project = Join-Path $Root 'collector\src\Collector.csproj'
$Output = Join-Path $Root 'collector\bin'
dotnet build $Project --configuration Release --output $Output
if ($LASTEXITCODE -ne 0) { throw 'Collector build failed.' }
Write-Host "Collector built: $Output"
Write-Host 'Download Deucalion 1.5.1 separately from the official release, verify SHA-256, and follow README.md.'
