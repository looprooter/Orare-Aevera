@echo off
setlocal
cd /d "%~dp0..\.."
poetry run python scripts/build_embedded_python.py %*
exit /b %ERRORLEVEL%
