@echo off
title StudySupporter v4.1

:: Projenin bulundugu dizine gec
cd /d "%~dp0"

echo [StudySupporter] Altyapi hazirlaniyor, lutfen bekleyin...
echo ----------------------------------------------------

:: Mevcut venv (sanal ortam) var mi kontrol et
if exist "venv\Scripts\python.exe" (
    echo [StudySupporter] Sanal ortam algilandi.
    call venv\Scripts\activate.bat
    python main.py
) else (
    echo [StudySupporter] Sanal ortam bulunamadi!
    echo [StudySupporter] Otomatik kurulum baslatiliyor...
    powershell -ExecutionPolicy Bypass -File setup.ps1
    if exist "venv\Scripts\python.exe" (
        call venv\Scripts\activate.bat
        python main.py
    ) else (
        echo [Hata] Kurulum basarisiz oldu. Lutfen Python'un kurulu oldugundan emin olun.
        pause
    )
)
