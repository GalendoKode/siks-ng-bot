@echo off
REM Helper auto buka Chrome port 9222 untuk SIKS-NG Bot V2.1
REM Jalankan via double-click sebelum login

echo ==========================================
echo SIKS-NG Bot - Buka Chrome Port 9222
echo ==========================================
echo Menutup Chrome lama...
taskkill /F /IM chrome.exe 2>nul
timeout /t 2 /nobreak >nul

echo Membuka Chrome port 9222...
REM Coba Program Files dulu, fallback ke x86
if exist "C:\Program Files\Google\Chrome\Application\chrome.exe" (
    start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="%TEMP%\siksng" --no-first-run --no-default-browser-check
) else (
    start "" "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="%TEMP%\siksng" --no-first-run --no-default-browser-check
)

echo Chrome terbuka, tunggu 3 detik...
timeout /t 3 /nobreak >nul

echo Verifikasi http://127.0.0.1:9222/json/version
echo Buka URL tersebut di Chrome port ini, harus muncul {"Browser":"Chrome/..."}
echo Jika tidak muncul, ulangi start_chrome.bat
echo.

REM Opsional auto buka verifikasi
REM start http://127.0.0.1:9222/json/version

echo Selesai. Jangan tutup Chrome ini, lanjut buka https://siks.kemensos.go.id/data-bnba-dtsen
pause
