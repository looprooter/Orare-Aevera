@echo off
setlocal EnableExtensions
title Orae Aevara v{PRODUCT_VERSION}
cd /d "%~dp0"

set ORAE_PRODUCT_RUNTIME=release
set ORAE_UI_MODE=tauri
set ORAE_PACKAGE_ROOT=%~dp0

echo.
echo Starting Orae Aevara (offline WASM desktop)...
echo.

start "" "%~dp0tauri\{WINDOWS_EXE_NAME}"
exit /b 0
