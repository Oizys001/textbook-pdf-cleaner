@echo off
chcp 936 >nul
cd /d "%~dp0"
if "%~1"=="" (
    echo ================================
    echo  考研教材 PDF 去水印工具
    echo ================================
    echo.
    echo  直接把 PDF 文件拖到这个图标上松开
    echo.
    pause
    exit /b
)
python cleaner.py "%~1"
pause