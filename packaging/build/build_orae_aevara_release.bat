@echo off
setlocal
cd /d "%~dp0..\.."
poetry run python scripts/build_orae_aevara_release.py %*
exit /b %ERRORLEVEL%
