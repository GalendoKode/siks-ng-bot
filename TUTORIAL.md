# Tutorial Bot SIKS-NG V2.1 - Dari Nol Sampai Launching

> Bot auto ambil **semua data** KK + Anggota + Bantuan (total 1170, 5000, berapapun) via Chrome Port `9222`. Test 20 hanya untuk testing, yang launching adalah `main_new.py` tanpa flag (auto pagination sampai habis).

## File Mana Yang Dijalankan?

| File | Fungsi |
|------|--------|
| **`main_new.py`** | **FILE UTAMA LAUNCHING** - scrape semua data. Auto `100 rows/halaman` `1-100 of 1170` sampai `next disabled`. |
| `main_new.py --test3` | Test 3 KK saja (cepat cek NIK) |
| `main_new.py --test20` | Test 20 KK halaman 1 (seperti yang kita test) |
| `main_new.py --resume` | Resume jika mati lampu/error di tengah (lanjut dari `output/state.json`) |
| `ROBOT_FINAL_V10.py` | **OBSOLETE** jangan dipakai (Selenium, web lama) |
| `main.py` | Legacy V2.0 (tab PKH/Sembako) obsolete, pakai `main_new.py` |
| `inspector.py` | Opsional: audit selector jika web berubah lagi |
| `start_chrome.bat` / `start_chrome.sh` | Helper auto buka Chrome port 9222 |

---

## Langkah 1 - Install (Sekali Saja, 5 Menit)

### Windows
```bat
:: 1. Install Python 3.10+ dari python.org (centang Add to PATH)
python --version

:: 2. Extract ZIP bot ke C:\SIKS-NG\
cd C:\SIKS-NG

:: 3. Buat venv & install
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### Linux (sudah terinstall di server ini)
```bash
python3 -m venv venv
source venv/bin/activate
./venv/bin/pip install -r requirements.txt
```

Isi `requirements.txt`:
```
playwright==1.62.0
pandas==3.0.5
openpyxl==3.1.5
xlsxwriter==3.2.9
pydantic==2.13.5
loguru==0.7.3
rich==15.0.0
tenacity==9.1.4
pyyaml==6.0.3
```

---

## Langkah 2 - Buka Chrome Port 9222 (WAJIB Sebelum Login)

Bot memakai `attach` mode `127.0.0.1:9222` (`config.yaml` `cdp_url`), jadi Chrome harus dibuka dengan port remote debugging.

### Windows - Otomatis (Recommended)
Double-click `start_chrome.bat` di folder bot:
```bat
@echo off
echo Menutup Chrome lama...
taskkill /F /IM chrome.exe 2>nul
timeout /t 2
echo Membuka Chrome port 9222...
start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="%TEMP%\siksng" --no-first-run --no-default-browser-check
echo Chrome terbuka, verifikasi http://127.0.0.1:9222/json/version
pause
```
Jika Chrome di `Program Files (x86)`, edit path di `.bat`.

### Windows - Manual
1. Tutup semua Chrome (Task Manager > End Task Chrome)
2. `Win+R` > `cmd` > paste:
```
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="%TEMP%\siksng"
```
3. Verifikasi: buka `http://127.0.0.1:9222/json/version` di Chrome port tersebut -> muncul `{"Browser":"Chrome/150.0.7871.124","Protocol-Version":"1.3",...}` = OK
4. Jika tidak muncul, port belum aktif -> ulangi.

### Linux
```bash
pkill chrome
google-chrome --remote-debugging-port=9222 --user-data-dir=/tmp/siksng --no-first-run &
curl http://127.0.0.1:9222/json/version
```

> **Apakah auto membuka `http://127.0.0.1:9222/json/version` saat start?** Tidak, helper `.bat` hanya membuka Chrome + pause. Anda verifikasi manual buka URL tersebut. Nanti bisa tambah `start http://127.0.0.1:9222/json/version` di `.bat` jika mau auto.

---

## Langkah 3 - Login Manual (2x CAPTCHA + OTP Telegram)

1. Di **Chrome port 9222** yang baru terbuka, buka `https://siks.kemensos.go.id/data-bnba-dtsen`
2. Login seperti biasa (CAPTCHA 1 + CAPTCHA 2 + OTP Telegram) **manual tidak bisa diotomati**
3. Navigasi `DTKS -> Data Warga -> Tabel Daftar (semua data)` sampai tabel muncul `NO. KARTU KELUARGA | KEPALA KELUARGA | ALAMAT | DESIL | STATUS` `100 rows` `1–100 of 1170`
4. Jangan tutup Chrome ini, biarkan tetap open.

---

## Langkah 4 - Jalankan Bot

### Test Dulu (Recommended)
```bat
:: Test 3 KK cepat (2 menit)
venv\Scripts\python main_new.py --test3
:: Output: output/DATA_WARGA_V2_TEST3.xlsx (3 KK, 6-8 anggota) cek NIK 16 digit tanpa ****

:: Test 20 KK halaman 1 (10 menit) - seperti yang sudah kita test 20
venv\Scripts\python main_new.py --test20
:: Output: output/DATA_WARGA_V2_TEST20.xlsx + CSV, preview Total Bantuan Tahun Ini Rp
```

### Launching Full Auto Semua Data (1170, 5000, berapapun)
```bat
venv\Scripts\python main_new.py
:: Akan tanya Tekan [ENTER] untuk MEMULAI -> Enter
:: Auto loop:
:: Halaman 1 (100 data) [1] YAYAT HIDAYAT (Desil 1) -> (3 anggota).. Bansos..OK
:: Halaman 2 (100 data) ...
:: sampai Go to next page disabled -> SELESAI!
:: Output: output/DATA_WARGA_V2_20260831_xxxx.xlsx (2 sheet) + data_utama_*.csv + anggota_*.csv
:: Backup tiap 10: output/DATA_WARGA_V2_backup_10.xlsx
```

**Auto pagination:** Bot baca `Rows per page: 100` `1–100 of 1170` klik `button[title='Go to next page']` otomatis sampai `1170` atau `5000`. Anda tidak perlu set `max_pages`, `config.yaml` `max_pages: null` = semua.

### Jika Mati Lampu / Error Web
```bat
venv\Scripts\python main_new.py --resume
:: Lanjut dari output/state.json {"page":1,"row_idx":4,"total":4}
```

---

## Langkah 5 - Ambil Hasil

- `output/DATA_WARGA_V2_20260831_xxxx.xlsx`
  - Sheet `Data Utama`: `No Urut, No KK (16 digit), Nama Kepala, NIK Kepala (16 digit), Alamat, Provinsi, Kabupaten, Kecamatan, Kelurahan, RT, RW, Desil, Total Bantuan Tahun Ini (Rp), Total Sembako (Rp), Total PKH (Rp), Bansos (DataGrid PBI/SEMBAKO/PKH)`
  - Sheet `Anggota Keluarga`: `No KK, Nama Kepala KK, NIK Anggota (16 digit hover unmask), Nama Anggota, Hubungan Keluarga, Pekerjaan Utama, Status Keaktifan`
- `output/data_utama_*.csv` `anggota_*.csv` (utf-8-sig, koma)
- `logs/bot_YYYYMMDD.log` + `logs/error_click_*.png` jika ada row gagal

Contoh 20 yang sudah test:
```
YAYAT HIDAYAT Desil 1 Rp 0 | KUSMANA Desil 1 Rp 1.800.000 Sembako | IIM JAELANI Rp 1.725.000 (600k Sembako + 1.125k PKH)
Anggota: 42 rows, NIK 3207290801950001 AKTIF (bukan ****)
```

---

## Langkah 6 - Troubleshooting

| Masalah | Solusi |
|---------|--------|
| `Failed to connect CDP http://127.0.0.1:9222` | Chrome belum dibuka dengan `--remote-debugging-port=9222` -> jalankan `start_chrome.bat` |
| `Dialog count 0` | Belum di tabel `data-bnba-dtsen`, login belum sampai tabel |
| `Locator.click Timeout ... intercepts pointer events` | Dialog masih open, bot auto `ESC` 2x, jika masih klik manual `ESC` |
| `NIK ****` | Hover `300ms` sudah auto `3207290801****** -> 3207290801950001`, jika masih `****` cek `logs/dialog_sample.png` |
| `Go to next page disabled` tidak lanjut | Sampai halaman terakhir, jika masih ada data cek `selectors.yaml` `next_button_selectors` |
| Web SIKS berubah lagi | Jalankan `venv\Scripts\python inspector.py` -> kirim `logs/dialog_sample.html` untuk update `selectors.yaml` |

---

## Kapan Buat .exe?

- Sekarang pakai `Linux`, tidak ada perangkat Windows -> `.exe` via `pyinstaller` butuh Windows builder. Tutorial `.exe` dijadwal **besok** setelah ada Windows.
- Untuk sekarang launching via `venv\Scripts\python main_new.py` sudah auto semua (berapapun rows).
- Nanti `.exe` akan auto: buka Chrome port `9222` + verifikasi `http://127.0.0.1:9222/json/version` + GUI tombol `MULAI`.

---

## Checklist Launching Beres

- [x] `venv` `requirements.txt` `Chrome 150`
- [x] `start_chrome.bat` `start_chrome.sh` helper port 9222
- [x] `main_new.py` row-click `dialog` `1170` auto pagination `5000`
- [x] `Total Bantuan Tahun Ini` `Rp` string `Total Sembako` `Total PKH`
- [x] `NIK` 16 digit hover `Desil` `Bansos` `Anggota`
- [x] `TUTORIAL.md` ini
- [ ] `.exe` besok

Jalankan `main_new.py` tanpa flag untuk launching full!
