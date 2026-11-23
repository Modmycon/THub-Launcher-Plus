@echo off
chcp 65001 >nul
title THub Launcher - Build from Source
echo ========================================================
echo   🚀 THub Launcher: Build from Source (.exe)
echo ========================================================
echo.

where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Python not found in PATH!
    echo Please install Python 3.10+ and make sure "Add Python to PATH" is checked.
    echo Download: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [1/3] Checking and installing dependencies from requirements.txt...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [WARNING] Some dependencies failed to install. Attempting to build anyway...
)

echo.
echo [2/3] Compiling THub Launcher with PyInstaller...
python build_release_2.0.py
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Build failed! Please review the error log above.
    pause
    exit /b 1
)

echo.
echo ========================================================
echo   🎉 [3/3] Build completed successfully!
echo   Executable created at: dist\THub\THub.exe
echo ========================================================
echo.
pause
