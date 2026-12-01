@echo off
setlocal
cd /d "%~dp0"
set "PY_EXE=python"
if exist "%~dp0.venv-pack\Scripts\python.exe" set "PY_EXE=%~dp0.venv-pack\Scripts\python.exe"

"%PY_EXE%" "%~dp0scripts\launcher.py" stop
echo.
pause
