@echo off
setlocal EnableExtensions
set ORAE_UI_MODE=tauri
set ORAE_PRODUCT_RUNTIME=release
cd /d "%~dp0\..\.."

echo.
echo Orae Aevara — Release mode (sealed Tauri binary, WASM-only)
echo.

if exist "tauri\OraeAevara.exe" (
  start "" "tauri\OraeAevara.exe"
  exit /b 0
)

if exist "dist\desktop-tauri\tauri\OraeAevara.exe" (
  start "" "dist\desktop-tauri\tauri\OraeAevara.exe"
  exit /b 0
)

echo.
echo Release startup failed: bundled Tauri binary not found.
echo Build with:
echo   poetry run python scripts/build_tauri_release.py
echo   poetry run python scripts/build_orae_aevara_package.py
pause
exit /b 1
