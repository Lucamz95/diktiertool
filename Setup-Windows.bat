@echo off
rem Doppelklick: richtet das Diktiertool ein / Double-click: sets up the dictation tool
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\setup_windows.ps1" %*
echo.
pause
