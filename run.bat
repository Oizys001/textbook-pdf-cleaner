@echo off
chcp 936 >nul 2>&1
cd /d "%~dp0"
python cleaner.py %*
if %ERRORLEVEL% NEQ 0 (
    py cleaner.py %*
)