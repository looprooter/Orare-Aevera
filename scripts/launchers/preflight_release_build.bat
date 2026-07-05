@echo off
setlocal EnableExtensions
cd /d "%~dp0\..\.."

echo.
echo Orae Aevara - release build preflight
echo.

if exist "embedded_python\python.exe" (
  embedded_python\python.exe scripts\preflight_release_build.py %*
) else (
  poetry run python scripts\preflight_release_build.py %*
)
set EXITCODE=%ERRORLEVEL%

if not "%EXITCODE%"=="0" (
  echo.
  echo Preflight failed. Resolve locks above, then run build_project.py.
  pause
)

exit /b %EXITCODE%
