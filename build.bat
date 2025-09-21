@echo off
echo Building File Commander...
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python 3.8 or later from https://python.org
    pause
    exit /b 1
)

REM Check if pip is available
pip --version >nul 2>&1
if errorlevel 1 (
    echo Error: pip is not available
    echo Please ensure pip is installed with Python
    pause
    exit /b 1
)

REM Install requirements
echo Installing requirements...
pip install -r requirements.txt
if errorlevel 1 (
    echo Error: Failed to install requirements
    pause
    exit /b 1
)

REM Run build script
echo Running build script...
python build_windows.py
if errorlevel 1 (
    echo Error: Build failed
    pause
    exit /b 1
)

echo.
echo Build completed successfully!
echo.
echo Files created:
echo - dist\FileCommander.exe (main executable)
echo - installer\FileCommander.exe (for distribution)
echo - installer\install.bat (installer script)
echo - installer\uninstall.bat (uninstaller script)
echo.
echo You can now run File Commander from dist\FileCommander.exe
echo or use the installer in the installer folder.
echo.
pause






