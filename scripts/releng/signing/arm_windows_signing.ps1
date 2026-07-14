# PUB-2 — Arm Windows Authenticode (local only; never commit secrets)
#
# Usage (PowerShell, current session):
#   . .\scripts\releng\signing\arm_windows_signing.ps1
#   $env:ORAE_WIN_CERT_PASSWORD = Read-Host -AsSecureString | # prefer manual set:
#   Or:  setx is avoided — use process env only.
#
# Expected external cert:
#   C:\Users\Omar\Code\Secrets\Rootlooper-CodeSigning.pfx

$ErrorActionPreference = "Stop"

$env:ORAE_WIN_CERT_PFX = "C:\Users\Omar\Code\Secrets\Rootlooper-CodeSigning.pfx"

$signtool = "C:\Program Files (x86)\Windows Kits\10\bin\10.0.19041.0\x64\signtool.exe"
if (-not (Test-Path $signtool)) {
  $found = Get-ChildItem "C:\Program Files (x86)\Windows Kits\10\bin" -Recurse -Filter signtool.exe -ErrorAction SilentlyContinue |
    Where-Object { $_.FullName -match '\\x64\\signtool\.exe$' } |
    Select-Object -First 1 -ExpandProperty FullName
  if (-not $found) { throw "signtool.exe not found under Windows Kits" }
  $signtool = $found
}
$env:ORAE_WIN_SIGNTOOL = $signtool

if (-not $env:ORAE_WIN_TIMESTAMP_URL) {
  $env:ORAE_WIN_TIMESTAMP_URL = "http://timestamp.digicert.com"
}

if (-not (Test-Path $env:ORAE_WIN_CERT_PFX)) {
  throw "PFX missing: $($env:ORAE_WIN_CERT_PFX)"
}

$pwdSet = -not [string]::IsNullOrWhiteSpace($env:ORAE_WIN_CERT_PASSWORD)
Write-Host "ORAE_WIN_CERT_PFX=set"
Write-Host "ORAE_WIN_SIGNTOOL=$env:ORAE_WIN_SIGNTOOL"
Write-Host "ORAE_WIN_CERT_PASSWORD set=$pwdSet"
if (-not $pwdSet) {
  Write-Host "WARNING: Set ORAE_WIN_CERT_PASSWORD in this session before REL signing."
}
