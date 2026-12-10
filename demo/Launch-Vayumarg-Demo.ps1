# Launch-Vayumarg-Demo.ps1
# Saturday-demo launcher: offline-first, no MOSDAC, no network required.
#
# Usage (from repository root):
#   powershell -ExecutionPolicy Bypass -File demo\Launch-Vayumarg-Demo.ps1
#   powershell -ExecutionPolicy Bypass -File demo\Launch-Vayumarg-Demo.ps1 -NoBrowser
#   powershell -ExecutionPolicy Bypass -File demo\Launch-Vayumarg-Demo.ps1 -Port 8010
#
# Delegates to the repository's own validated launcher with demo-safe flags so
# there is a single source of truth for startup. Performs no production-modifying
# action: no downloads, no model writes, no git operation.

param(
    [switch]$NoBrowser,
    [int]$Port = 8000,
    [switch]$Detach
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Launcher = Join-Path $ProjectRoot 'start_vayumarg.ps1'

if (-not (Test-Path $Launcher)) {
    Write-Host "[FAIL] Repository launcher not found: $Launcher" -ForegroundColor Red
    exit 1
}

Write-Host '=== VAYUMARG Saturday demo launcher ===' -ForegroundColor Cyan
Write-Host "Worktree : $ProjectRoot"
Write-Host 'Mode     : OFFLINE CACHE (no MOSDAC, no network required)'
Write-Host "Launcher : $Launcher"
Write-Host ''

$free = (Get-PSDrive C).Free / 1GB
if ($free -lt 5) {
    Write-Host ("[WARN] Low disk space: {0:N1} GiB free." -f $free) -ForegroundColor Yellow
}

$launcherArgs = @{}
if ($NoBrowser) { $launcherArgs['NoBrowser'] = $true }
if ($Detach) { $launcherArgs['Detach'] = $true }
if ($Port -ne 8000) { $launcherArgs['Port'] = $Port }

& $Launcher @launcherArgs
$code = $LASTEXITCODE

if ($code -eq 0) {
    Write-Host ''
    Write-Host '[DEMO] Application is up. Suggested route order:' -ForegroundColor Green
    Write-Host '       1. CYCLONE EXPLORER    - pick DANA, then AMPHAN'
    Write-Host '       2. SATELLITE LABORATORY - switch channels TIR-1 / WV / TIR-2 / MIR'
    Write-Host '       3. MODEL OBSERVATORY   - recorded cross-sensor inference result'
    Write-Host '       4. TRAJECTORY STUDIO   - observed track + forecast'
    Write-Host '       5. SCIENTIFIC EVIDENCE - pipeline, limitations, provenance'
} else {
    Write-Host "[DEMO] Launch failed with exit code $code." -ForegroundColor Red
    Write-Host '[DEMO] Recovery: run the repository launcher directly to see the full log,' -ForegroundColor Yellow
    Write-Host '        then re-run with -NoBrowser and read the console output.'
}

exit $code
