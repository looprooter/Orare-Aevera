@echo off
setlocal EnableExtensions
set ORAE_UI_MODE=tauri
cd /d "%~dp0"
call start_orae_aevara.bat %*
