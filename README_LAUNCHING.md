# Launching Checklist

**File utama:** `main_new.py` -> auto scrape semua rows (1170, 5000, berapapun) tanpa --test flag.
- `config.yaml` max_pages: null = semua halaman, backup_every: 10
- `main_new.py` tanpa flag: `max_i = jumlah_baris` (100/halaman) loop pagination `Go to next page` sampai disabled

**Test:** `main_new.py --test20` hanya halaman 1, `main_new.py` full semua halaman.

**Helper Windows:** `start_chrome.bat` auto buka `chrome.exe --remote-debugging-port=9222 --user-data-dir="%TEMP%\siksng"` + verifikasi `http://127.0.0.1:9222/json/version`

**Besok .exe:** butuh Windows builder, sekarang Linux, tutorial via venv.
