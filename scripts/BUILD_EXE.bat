@echo off
REM Build .exe onefile untuk upload YouTube - Jalankan di laptop Windows
REM Hasil: dist\SIKSNG_Bot_V2.exe (onefile, bundle aman)

echo ==========================================
echo Build SIKSNG_Bot_V2.exe - OneFile Bundle
echo ==========================================

REM Cek venv
if not exist venv\Scripts\python.exe (
    python -m venv venv
)

echo Install requirements + pyinstaller...
venv\Scripts\pip install -r requirements.txt
venv\Scripts\pip install pyinstaller

REM Install browser binary Playwright butuh (~115MB, mungkin timeout jika internet lambat)
echo Install Chromium browser Playwright (butuhkan ~115MB, internet lambat bisa timeout)...
venv\Scripts\playwright install chromium
if errorlevel 1 (
    echo PERINGATAN: playwright install chromium gagal/timeout.
    echo Eksekusi manual nanti: venv\Scripts\playwright install chromium
    echo Atau gunakan RUN_WINDOWS.bat (satu-klik tanpa exe).
    pause
)

echo Bersihkan build lama...
rmdir /s /q build 2>nul
rmdir /s /q dist 2>nul
del SIKSNG_Bot_V2.spec 2>nul

echo Build onefile...
REM --onefile = 1 file exe (~80MB) mudah upload YouTube
REM --add-data config.yaml;. dan selectors.yaml;. external biar subscriber bisa edit tanpa rebuild (aman, tidak ada secret)
REM --add-data src;src untuk parsers
REM --console = tampil terminal (biar lihat progress), --name
venv\Scripts\pyinstaller --onefile --console --name SIKSNG_Bot_V2 --add-data "config.yaml;." --add-data "selectors.yaml;." --add-data "src;src" main_new.py

echo.
echo Selesai! File: dist\SIKSNG_Bot_V2.exe
echo Cara pakai exe:
echo 1. start_chrome.bat
echo 2. dist\SIKSNG_Bot_V2.exe  (tidak perlu python)
echo 3. Atau RUN_WINDOWS.bat (pakai venv, tidak perlu exe)
echo.
echo Untuk upload YouTube: ZIP folder windows\ (include dist\SIKSNG_Bot_V2.exe + config.yaml + selectors.yaml + output\ logs\ + start_chrome.bat + README)
echo Aman: exe bundle tidak ada NIK/hardcode secret, hanya code bot. Subscriber bisa edit selectors.yaml jika web berubah tanpa rebuild.
pause
