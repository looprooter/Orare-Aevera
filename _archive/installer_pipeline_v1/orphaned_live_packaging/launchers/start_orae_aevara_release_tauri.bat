@echo off
setlocal EnableExtensions
set ORAE_UI_MODE=tauri
set ORAE_PRODUCT_RUNTIME=release
cd /d "%~dp0\..\.."

echo.
echo Orae Aevara — Release mode (sealed Tauri binary, WASM-only)
echo.

set "EXE="
set "LOCK="

if exist "dist\artifacts\desktop\tauri\OraeAevara.exe" (
  set "EXE=dist\artifacts\desktop\tauri\OraeAevara.exe"
  set "LOCK=dist\artifacts\desktop\release.lock.json"
) else if exist "dist\desktop-tauri\tauri\OraeAevara.exe" (
  set "EXE=dist\desktop-tauri\tauri\OraeAevara.exe"
  set "LOCK=dist\desktop-tauri\release.lock.json"
) else if exist "tauri\OraeAevara.exe" (
  set "EXE=tauri\OraeAevara.exe"
  set "LOCK=release.lock.json"
)

if not defined EXE (
  echo.
  echo Release startup failed: bundled Tauri binary not found.
  echo Build with:
  echo   poetry run python scripts/build/build_project.py
  pause
  exit /b 1
)

if not exist "%LOCK%" (
  echo.
  echo Release startup failed: release.lock.json not found at %LOCK%
  echo Build with:
  echo   poetry run python scripts/build/build_project.py
  pause
  exit /b 1
)

echo Verifying release lock before launch...
poetry run python scripts/audit/verify_release_lock.py --exe "%EXE%" --lock "%LOCK%"
if errorlevel 1 (
  echo.
  echo Release startup refused: release lock verification failed.
  pause
  exit /b 1
)

echo Launching %EXE% ...
start "" "%EXE%"
exit /b 0
