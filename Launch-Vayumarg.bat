@echo off
REM ============================================================================
REM  VAYUMARG 3.0 - one-click launcher (canonical)
REM
REM  Double-click this file to start VAYUMARG.
REM
REM  Project-root resolution: the canonical copy of this file lives in the
REM  project root, so %~dp0 is the root. A copy placed elsewhere (for example
REM  on the Desktop) would make %~dp0 point at that other folder, so a short
REM  candidate search is used as a fallback before giving up. No Windows
REM  username or absolute project path is hardcoded.
REM
REM  All runtime setup is delegated to the repository's verified PowerShell
REM  launcher, which is the single source of truth for startup:
REM      demo\Launch-Vayumarg-Demo.ps1  ->  start_vayumarg.ps1
REM
REM  No downloads, no model training, no package updates, no Git operations.
REM  No administrator privileges required.
REM ============================================================================

setlocal enableextensions
chcp 65001 >nul 2>&1

REM --- 1. Resolve the project root -------------------------------------------
REM  Candidate 1 is this file's own directory (correct for the canonical copy).
REM  The remaining candidates only matter if the file was copied elsewhere.
set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"

set "PS_LAUNCHER=%ROOT%\demo\Launch-Vayumarg-Demo.ps1"

if not exist "%PS_LAUNCHER%" (
    REM Fallback A: one level up (if this file was placed in a subfolder).
    for %%D in ("%ROOT%\..") do set "CAND=%%~fD"
    if exist "%CAND%\demo\Launch-Vayumarg-Demo.ps1" (
        set "ROOT=%CAND%"
        set "PS_LAUNCHER=%CAND%\demo\Launch-Vayumarg-Demo.ps1"
    )
)

if not exist "%PS_LAUNCHER%" (
    REM Fallback B: the directory containing this batch file (%~dp0)
    for %%D in ("%~dp0") do set "CAND=%%~fD"
    if exist "%CAND%\demo\Launch-Vayumarg-Demo.ps1" (
        set "ROOT=%CAND%"
        set "PS_LAUNCHER=%CAND%\demo\Launch-Vayumarg-Demo.ps1"
    )
)

if not exist "%PS_LAUNCHER%" (
    REM Fallback C: the directory this command was invoked from.
    if exist "%CD%\demo\Launch-Vayumarg-Demo.ps1" (
        set "ROOT=%CD%"
        set "PS_LAUNCHER=%CD%\demo\Launch-Vayumarg-Demo.ps1"
    )
)

if not exist "%PS_LAUNCHER%" (
    echo.
    echo   [ERROR] VAYUMARG launcher not found.
    echo.
    echo   This file was run from: %ROOT%
    echo   Expected the PowerShell launcher at:
    echo       %ROOT%\demo\Launch-Vayumarg-Demo.ps1
    echo.
    echo   This usually means a COPY of Launch-Vayumarg.bat was run from another
    echo   folder. Run the canonical file inside the project instead, or use the
    echo   "VAYUMARG 3.0" desktop shortcut, which sets the correct working
    echo   directory automatically.
    echo.
    echo   Locations searched:
    echo       %ROOT%
    echo       %ROOT%\..
    echo       %~dp0
    echo       %CD%
    echo.
    pause
    exit /b 1
)

REM --- 2. Is VAYUMARG already running? ---------------------------------------
REM     A healthy instance is reused; a second server is never started.
set "PORT=8000"
set "URL=http://127.0.0.1:%PORT%/"

powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='SilentlyContinue'; try { $h = Invoke-RestMethod -Uri '%URL%api/health' -TimeoutSec 2; if ($h.status -eq 'OPERATIONAL') { exit 0 } } catch {}; exit 1" >nul 2>&1

if %ERRORLEVEL%==0 (
    echo.
    echo   VAYUMARG is already running.
    echo   Opening the existing dashboard: %URL%
    echo.
    powershell -NoProfile -Command "Start-Process '%URL%'" >nul 2>&1
    exit /b 0
)

REM --- 3. Start VAYUMARG ------------------------------------------------------
REM     -ExecutionPolicy Bypass applies to this invocation only; the machine
REM     policy is never changed. -Detach keeps the backend alive independently
REM     of this window once the browser is open.
echo.
echo   Starting VAYUMARG 3.0 ...
echo   Project: %ROOT%
echo.

powershell -NoProfile -ExecutionPolicy Bypass -File "%PS_LAUNCHER%" -Detach
set "RC=%ERRORLEVEL%"

if not "%RC%"=="0" (
    echo.
    echo   [ERROR] VAYUMARG failed to start ^(exit code %RC%^).
    echo.
    echo   To see the full output, run:
    echo       powershell -ExecutionPolicy Bypass -File "%PS_LAUNCHER%" -NoBrowser
    echo.
    echo   Recovery:
    echo     1. Make sure port %PORT% is free. The launcher reports an unrelated
    echo        process holding it and will not terminate that process.
    echo     2. Try an alternate port by editing the PORT line in this file.
    echo     3. Check that the Python environment is intact in .venv.
    echo.
    pause
    exit /b %RC%
)

REM --- 4. Done ----------------------------------------------------------------
REM     The PowerShell launcher waited for real /api/health readiness and opened
REM     the browser itself, so the dashboard is only ever shown when the
REM     application is actually serving. The detached backend keeps running.
echo.
echo   VAYUMARG is starting. If the browser did not open automatically, visit:
echo       %URL%
echo.
echo   The backend keeps running after this window closes.
echo   To stop it:  powershell -ExecutionPolicy Bypass -File "%ROOT%\scripts\stop_vayumarg.ps1"
echo.
timeout /t 4 /nobreak >nul 2>&1
exit /b 0
