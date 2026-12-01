@echo off
setlocal
cd /d "%~dp0frontend"
call npm run build
if errorlevel 1 (
    echo.
    echo Build Frontend that bai. Nhan phim bat ky de dong...
    pause >nul
    exit /b 1
)
echo.
echo Build Frontend thanh cong!
pause
