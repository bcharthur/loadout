@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Start-Loadout.ps1" -Mode Menu -CloseSteam
if errorlevel 1 pause
