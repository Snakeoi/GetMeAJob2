@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist ".venv\Scripts\python.exe" (
    echo Brak interpretera w .venv. Sprawdz instrukcje instalacji w README.md.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m getmeajob %*
if errorlevel 1 (
    pause
    exit /b 1
)
