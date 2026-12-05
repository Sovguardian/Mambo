@echo off
title Mambo
cd /d "%~dp0"

where python >nul 2>&1
if errorlevel 1 (
    echo Python not found. Install Python 3.10+ and add it to PATH.
    pause
    exit /b 1
)

python -c "import PyQt6, pymumble_rev, sounddevice, pynput, pyrnnoise, PIL, cryptography, keyring" >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    python -m pip install -r requirements.txt
    if errorlevel 1 (
        echo Failed to install dependencies.
        pause
        exit /b 1
    )
)

rem pythonw = no console window. Logs: %USERPROFILE%\.mambo\mambo.log, or Settings > Interface > Show console.
where pythonw >nul 2>&1
if not errorlevel 1 (
    start "" pythonw main.py
    exit /b 0
)

echo Starting Mambo...
python main.py
if errorlevel 1 (
    echo.
    echo Mambo exited with an error.
    pause
)
