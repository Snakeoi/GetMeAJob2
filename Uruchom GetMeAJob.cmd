@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" -m getmeajob
if errorlevel 1 pause
