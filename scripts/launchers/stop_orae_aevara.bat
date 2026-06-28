@echo off
setlocal EnableExtensions
cd /d "%~dp0\..\.."

if exist "embedded_python\python.exe" (
  embedded_python\python.exe scripts\orae_aevara_launcher.py stop
) else (
  poetry run python scripts\orae_aevara_launcher.py stop
)
pause
