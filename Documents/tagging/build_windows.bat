@echo off
echo ============================================
echo  Data Tags Creator Tool - Windows EXE Build
echo  Author: Christo Todorov
echo ============================================
echo.

:: Check Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found. Please install Python 3.x from https://python.org
    pause
    exit /b 1
)

echo [1/3] Installing PyInstaller...
pip install pyinstaller --quiet
if errorlevel 1 (
    echo ERROR: Failed to install PyInstaller.
    pause
    exit /b 1
)

echo [2/3] Building DataTagsCreator.exe...
pyinstaller --onefile --windowed --name DataTagsCreator DataTagsCreator.py
if errorlevel 1 (
    echo ERROR: Build failed.
    pause
    exit /b 1
)

echo.
echo [3/3] Done!
echo.
echo  The EXE is at:  dist\DataTagsCreator.exe
echo.
pause
