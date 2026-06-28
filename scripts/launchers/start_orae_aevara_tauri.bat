@echo off
setlocal EnableExtensions
set ORAE_UI_MODE=tauri
cd /d "%~dp0\..\.."

echo.
echo Orae Aevara — Tauri desktop shell
echo.

if not exist "tauri\package.json" (
  echo error: tauri\ project not found.
  exit /b 1
)

where npm >nul 2>&1
if errorlevel 1 (
  echo error: npm not found. Install Node.js 18+ from https://nodejs.org/
  pause
  exit /b 1
)

if not exist "tauri\node_modules\.bin\tauri.cmd" (
  echo First run: installing Tauri CLI in tauri\ ...
  pushd tauri
  call npm install --no-audit --no-fund
  if errorlevel 1 (
    echo error: npm install failed in tauri\
    popd
    pause
    exit /b 1
  )
  popd
)

call "%~dp0start_orae_aevara.bat" %*
