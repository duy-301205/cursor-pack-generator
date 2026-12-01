@echo off
setlocal
cd /d "%~dp0"
set "PY_EXE=python"
if exist "%~dp0.venv-pack\Scripts\python.exe" set "PY_EXE=%~dp0.venv-pack\Scripts\python.exe"

"%PY_EXE%" "%~dp0scripts\launcher.py" start
if errorlevel 1 (
    echo.
    echo Khoi dong that bai. Nhan phim bat ky de dong cua so...
    pause >nul
    exit /b 1
)
timeout /t 2 >nul
