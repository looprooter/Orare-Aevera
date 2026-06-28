@echo off
setlocal EnableExtensions
set ORAE_UI_MODE=tauri
set ORAE_PRODUCT_RUNTIME=release
cd /d "%~dp0"

echo.
echo Orae Aevara — Release mode (embedded engine, no FastAPI)
echo.

if exist "embedded_python\python.exe" (
  embedded_python\python.exe scripts\orae_aevara_launcher.py start
) else (
  poetry run python scripts\orae_aevara_launcher.py start
)
set EXITCODE=%ERRORLEVEL%

if not "%EXITCODE%"=="0" (
  echo.
  echo Release startup failed. Build static UI with:
  echo   poetry run python scripts/build_static_frontend.py --runtime-mode release
  pause
)

exit /b %EXITCODE%
