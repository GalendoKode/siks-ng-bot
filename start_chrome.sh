#!/bin/bash
# Helper auto buka Chrome port 9222 untuk SIKS-NG Bot V2.1 - Linux
set -e
echo "=========================================="
echo "SIKS-NG Bot - Buka Chrome Port 9222"
echo "=========================================="
echo "Menutup Chrome lama..."
pkill chrome 2>/dev/null || true
sleep 2
echo "Membuka Chrome port 9222..."
nohup google-chrome --remote-debugging-port=9222 --user-data-dir=/tmp/siksng --no-first-run --no-default-browser-check --remote-allow-origins=* > /tmp/chrome.log 2>&1 &
sleep 3
echo "Verifikasi http://127.0.0.1:9222/json/version"
curl -s http://127.0.0.1:9222/json/version | head -c 500
echo ""
echo "Chrome terbuka. Jangan tutup, lanjut buka https://siks.kemensos.go.id/data-bnba-dtsen di Chrome tersebut"
echo "Log: /tmp/chrome.log"
