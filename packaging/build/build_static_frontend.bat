@echo off
setlocal
cd /d "%~dp0..\.."
poetry run python scripts/build_static_frontend.py %*
exit /b %ERRORLEVEL%
