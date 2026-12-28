@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python -m supplypulse.server --open
) else (
  py -3 -m supplypulse.server --open
)
if errorlevel 1 pause
