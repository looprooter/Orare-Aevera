@echo off
setlocal
cd /d "%~dp0..\..\.."
poetry run python legacy/tools/packaging/build_embedded_python.py %*
exit /b %ERRORLEVEL%
