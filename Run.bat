@echo off
cd /d "%~dp0"
python flareon_vault.py
if errorlevel 9009 py flareon_vault.py
echo.
pause
