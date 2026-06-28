@echo off
setlocal EnableExtensions
cd /d "%~dp0\..\.."

echo.
echo Starting Orae Aevara...
echo.

if exist "embedded_python\python.exe" (
  embedded_python\python.exe scripts\orae_aevara_launcher.py start
) else (
  poetry run python scripts/orae_aevara_launcher.py start
)
set EXITCODE=%ERRORLEVEL%

if not "%EXITCODE%"=="0" (
  echo.
  echo Startup failed. See messages above or README_FIRST_RUN.md
  pause
)

exit /b %EXITCODE%
