# Windows source-checkout entry point. The packaged application exposes the same setup in Import laboratory.
param([string]$Python = (Join-Path $PSScriptRoot '../.venv/Scripts/python.exe'))
$ErrorActionPreference = 'Stop'
Push-Location (Join-Path $PSScriptRoot '..')
try {
    & $Python -B -m booklab.docling_setup
    if ($LASTEXITCODE) {throw "Docling setup exited $LASTEXITCODE"}
} finally { Pop-Location }

