@echo off
setlocal EnableExtensions
taskkill /IM OraeAevara.exe /F >nul 2>&1
taskkill /IM orae-aevara.exe /F >nul 2>&1
echo Orae Aevara stopped.
pause
