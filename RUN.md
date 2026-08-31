# Cara Jalanin Bot SIKS-NG V2

## 1. Buka Chrome Port 9222 (WAJIB sebelum login)

**Windows (laptop Anda):**
```bat
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="%TEMP%\siksng"
```
> Tutup semua Chrome dulu via Task Manager > End Task

**Verifikasi:** buka `http://127.0.0.1:9222/json` -> muncul JSON = OK

## 2. Login Manual
- Buka `https://siks-ng.kemensos.go.id` di Chrome port tersebut
- Lewati CAPTCHA 1 + CAPTCHA 2 + OTP Telegram manual
- Navigasi ke `DTKS -> Data Warga -> Tabel Daftar` sampai `table tbody tr` muncul (semua data)

## 3. Jalankan Inspector (WAJIB pertama kali karena web berubah drastis)
```bash
venv/bin/python inspector.py
# Tekan ENTER jika sudah di tabel
# Cek ./logs/inspect_tabel_*.png dan modal_detail_*.html
# Kirim file tersebut untuk update selectors.yaml jika selector fail
```

## 4. Jalankan Bot Utama
```bash
# Fresh start
venv/bin/python main.py

# Resume jika mati lampu / error di tengah
venv/bin/python main.py --resume
```

## 5. Hasil
- `output/DATA_WARGA_V2_*.xlsx` (2 sheet)
- `output/data_utama_*.csv` + `output/anggota_*.csv`
- `logs/bot_YYYYMMDD.log`
- Checkpoint: `output/state.json` + `output/checkpoint.db`

## 6. Jika NIK masih ****
- Bot sudah hover + JS mouseover 3x retry. Jika masih ****, cek `./logs/error_*.png`
- Update `selectors.yaml` -> `anggota.col_tag` coba ganti `th` -> `td` atau hover_delay

## Troubleshooting
- `Failed to connect CDP`: Chrome belum dibuka dengan --remote-debugging-port=9222
- `No browser context`: Chrome tidak ada tab terbuka
- `Selector tidak ketemu`: Jalankan `inspector.py` lagi, update `selectors.yaml`

## Install (sekali saja, sudah selesai di env ini)
```bash
python3 -m venv venv
venv/bin/pip install -r requirements.txt
# Playwright chromium optional: venv/bin/playwright install chromium
# Di env ini pakai Chrome sistem 150.0.7871.124 via CDP, tidak perlu install chromium
```
