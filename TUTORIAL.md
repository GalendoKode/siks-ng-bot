# Tutorial Bot SIKS-NG V2.2 - Dari Nol Sampai Launching

> **V2.2 Update 31 Agustus 2026** - Bot auto ambil **semua data** KK + Anggota + Bantuan (total 1170, 5000, berapapun) via Chrome Port `9222`. **Jeda captcha per halaman** + **Total Bantuan Tahun Ini** + **Export 1 file final**.

## File Mana Yang Dijalankan?

| File | Fungsi |
|------|--------|
| **`main_new.py`** | **FILE UTAMA LAUNCHING** - scrape semua data. Auto `100 rows/halaman` `1–100 of 1170` sampai halaman terakhir `70 rows`. |
| `main_new.py --test3` | Test 3 KK saja (cepat cek NIK 16 digit) |
| `main_new.py --test20` | Test 20 KK halaman 1 |
| `main_new.py --resume` | Resume jika mati lampu/error (`output/state.json`) |
| `ROBOT_FINAL_V10.py` | **OBSOLETE** Selenium web lama |
| `main.py` | Legacy V2.0 obsolete |
| `inspector.py` | Opsional audit selector jika web berubah |
| `start_chrome.sh` / `start_chrome.bat` | Helper auto buka Chrome port 9222 |

---

## Langkah 1 - Install (Sekali Saja, 5 Menit)

### Windows
```bat
:: 1. Install Python 3.10+ dari python.org (centang Add to PATH)
python --version

:: 2. Extract ZIP bot ke C:\SIKS-NG\
:: Jika pakai windows.zip (V2.2): extract windows\ ke C:\SIKS-NG\

:: 3. Buat venv & install (atau pakai RUN_WINDOWS.bat one-click)
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```
`requirements.txt` V2.2 (sinkron 1.62.0):
```
playwright==1.62.0
pandas==3.0.5
numpy==2.5.2
openpyxl==3.1.5
xlsxwriter==3.2.9
pydantic==2.13.5
loguru==0.7.3
rich==15.0.0
tenacity==9.1.4
pyyaml==6.0.3
pyee==13.0.1
greenlet==3.5.5
```
**Catatan:** `playwright==1.62.0` butuh browser binary `Chromium` (~115MB). `RUN_WINDOWS.bat` / `BUILD_EXE.bat` auto jalankan `playwright install chromium` setelah install `requirements.txt`.

### Linux (dev)
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

---

## Langkah 2 - Buka Chrome Port 9222 (WAJIB Sebelum Login)

Bot `attach` `127.0.0.1:9222` (`config.yaml` `cdp_url`), jadi Chrome harus dibuka dengan `--remote-debugging-port=9222`.

### Windows - Otomatis (Recommended)
**Opsi A - Via `windows\` Folder (Untuk Subscriber YouTube):**
1. Extract `SIKSNG_Bot_Windows_V2.2_31082026.zip` ke `C:\SIKS-NG\`
2. Double-click `windows\start_chrome.bat`:
```bat
@echo off
echo Menutup Chrome lama...
taskkill /F /IM chrome.exe 2>nul
timeout /t 2
echo Membuka Chrome port 9222...
start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="%TEMP%\siksng" --no-first-run --no-default-browser-check
echo Verifikasi http://127.0.0.1:9222/json/version
pause
```
3. Verifikasi manual: buka `http://127.0.0.1:9222/json/version` -> `{"Browser":"Chrome/150.0.7871.124",...}` = OK

**Opsi B - One-Click `RUN_WINDOWS.bat` (Tanpa Build Exe):**
- Double-click `windows\RUN_WINDOWS.bat` -> auto `venv`, install `requirements.txt`, install `Chromium browser Playwright` (~115MB, bisa timeout jika internet lambat), buka `Chrome port 9222`, verifikasi `python main_new.py`
- Jika `playwright install chromium` timeout: ulangi manual `venv\Scripts\playwright install chromium`, atau pakai `RUN_WINDOWS.bat` sekali lagi (butuh koneksi internet stabil)
- Cocok untuk yang tidak mau build `exe`.

**Opsi C - Pakai `exe` Matang (Tanpa Install Python):**
- Anda (creator) di Windows: `windows\BUILD_EXE.bat` double-click `~10 menit` -> `dist\SIKSNG_Bot_V2.exe` `~80MB`
- `BUILD_EXE.bat` juga auto jalankan `playwright install chromium` (~115MB) sebelum build (butuh internet stabil)
- ZIP ulang `windows\` + `dist\` -> upload Drive `SIKSNG_Bot_Windows_Matang.zip` `~90MB`
- Subscriber: `start_chrome.bat` -> `dist\SIKSNG_Bot_V2.exe` double-click (butuh `VC Redist 2015-2022` jika `api-ms-win...dll missing` -> install `https://aka.ms/vs/17/release/vc_redist.x64.exe`)
- **Catatan:** `exe` tetap butuh `Chromium browser` Playwright yang sudah terinstall; jika `playwright install chromium` gagal waktu build, subscriber perlu menjalankannya manual.

Jika Chrome di `Program Files (x86)`, edit path di `.bat`.

### Linux - Dev
```bash
chmod +x /home/kaper/DesaAI/SIKS-NG/start_chrome.sh
bash /home/kaper/DesaAI/SIKS-NG/start_chrome.sh
# Isi: pkill chrome; sleep 2; nohup google-chrome --remote-debugging-port=9222 --user-data-dir=/tmp/siksng ... > /tmp/chrome.log & curl http://127.0.0.1:9222/json/version
```
Cara manual:
```bash
pkill chrome
google-chrome --remote-debugging-port=9222 --user-data-dir=/tmp/siksng --no-first-run &
curl http://127.0.0.1:9222/json/version
```

---

## Langkah 3 - Login Manual (2x CAPTCHA + OTP Telegram)

1. Di **Chrome port 9222** yang baru terbuka, buka `https://siks.kemensos.go.id/data-bnba-dtsen`
2. Login `CAPTCHA 1` + `CAPTCHA 2` + `OTP Telegram` **manual**
3. Navigasi `DTKS -> Data Warga -> Tabel Daftar (semua data)` sampai tabel `NO. KARTU KELUARGA | KEPALA KELUARGA | ALAMAT | DESIL | STATUS` `100 rows` `1–100 of 1170`
4. Jangan tutup Chrome, biarkan open selama bot jalan.

---

## Langkah 4 - Jalankan Bot

### Test Dulu (Recommended)
```bat
:: Windows windows\ folder
windows\venv\Scripts\python windows\main_new.py --test3
:: Output: windows\output\DATA_WARGA_V2_TEST3.xlsx (3 KK)

:: Linux
venv/bin/python main_new.py --test3
venv/bin/python main_new.py --test20  # 20 KK halaman 1
```

### Launching Full Auto Semua Data (1170, 5000, berapapun) - V2.2 Jeda Captcha

**Windows:**
```bat
:: Via venv (tanpa exe)
venv\Scripts\python main_new.py
:: Via exe matang
dist\SIKSNG_Bot_V2.exe
```

**Linux:**
```bash
venv/bin/python main_new.py
# atau
./venv/bin/python main_new.py --test20
```

**Alur V2.2:**
- Prompt `Tekan [ENTER] untuk MEMULAI` -> `Enter`
- Loop: `Halaman 1 (100 data) [1] YAYAT HIDAYAT (Desil 1) -> (3 anggota).. Bansos..OK` tiap row `0.8-2s` + hover NIK unmask `3207290801****** -> 3207290801950001`
- **Tiap 100 row (1 halaman) selesai:** Backup overwrite `output/DATA_WARGA_V2_backup.xlsx` (1 file, bukan banyak `backup_10`)
- **Jeda Captcha:** `Sudah terexport 100 row di halaman 1 ... kalau mau lanjut silahkan pindahkan ke halaman berikutnya (selesaikan captcha matematika) kalau sudah tekan [ENTER]` -> Anda klik `Go to next page` + selesaikan `captcha pengurangan/penambahan` -> `ENTER` -> lanjut `Halaman 2`
- **Halaman terakhir <100 (misal 70):** `Halaman terakhir 70 row, selesai!` `break` -> `SELESAI! File: DATA_WARGA_V2_31082026_0835_1170.xlsx`

**Auto pagination:** `Rows per page: 100` `1–100 of 1170` auto detect `jumlah_baris <100` atau `next disabled`. Tidak perlu set `max_pages`, `config.yaml` `max_pages: null`.

### Jika Mati Lampu / Error Web
```bash
venv/bin/python main_new.py --resume
# Lanjut dari output/state.json {"page":1,"row_idx":4,"total":4}
# Windows: venv\Scripts\python main_new.py --resume
# Exe: dist\SIKSNG_Bot_V2.exe --resume
```

---

## Langkah 5 - Ambil Hasil - V2.2 Export 1 File

- `output/DATA_WARGA_V2_31082026_0835_1170.xlsx` (contoh `DDMMYYYY_HHMM_TOTAL`) - **1 file final** (bukan banyak `backup_10`)
  - Sheet `Data Utama`: `No Urut, No KK (16 digit), Nama Kepala, NIK Kepala (16 digit), Alamat, Provinsi, Kabupaten, Kecamatan, Kelurahan, RT, RW, Desil, Total Bantuan Tahun Ini (Rp), Total Sembako (Rp), Total PKH (Rp), Bansos (DataGrid PBI/SEMBAKO/PKH)`
  - Sheet `Anggota Keluarga`: `No KK, Nama Kepala KK, NIK Anggota (16 digit hover), Nama Anggota, Hubungan Keluarga, Pekerjaan Utama, Status Keaktifan`
- `output/DATA_WARGA_V2_backup.xlsx` (1 file overwrite tiap halaman, untuk resume jika crash)
- `output/data_utama_31082026_0835_1170.csv` `anggota_31082026_0835_1170.csv` (utf-8-sig)
- `logs/bot_YYYYMMDD.log` + `logs/error_click_*.png` jika row gagal

Contoh 20 test V2.2:
```
YAYAT HIDAYAT Desil 1 Rp 0 | KUSMANA Desil 1 Rp 1.800.000 Sembako | IIM JAELANI Rp 1.725.000 (600k Sembako + 1.125k PKH)
Anggota: 42 rows, NIK 3207290801950001 AKTIF
```

---

## Langkah 6 - Troubleshooting

| Masalah | Solusi |
|---------|--------|
| `ECONNREFUSED 127.0.0.1:9222` | Chrome belum `start_chrome.sh/bat` -> `bash start_chrome.sh` atau `start_chrome.bat` + `curl http://127.0.0.1:9222/json/version` |
| `Failed to connect CDP` | Chrome port 9222 belum login tabel `data-bnba-dtsen` |
| `Dialog count 0` | Belum di tabel, login belum sampai |
| `Locator.click Timeout intercepts pointer events` | Dialog masih open, bot auto `ESC 2x` |
| `NIK ****` | Hover `300ms` auto `3207290801****** -> 3207290801950001`, cek `logs/dialog_sample.png` |
| `Go to next page` tidak jalan | V2.2 sudah jeda manual captcha per halaman, klik Next + captcha manual -> ENTER |
| `api-ms-win-core-path-l1-1-0.dll missing` (exe) | Install `VC_redist.x64.exe` https://aka.ms/vs/17/release/vc_redist.x64.exe |
| Web SIKS berubah lagi | `venv/bin/python inspector.py` -> kirim `logs/dialog_sample.html` update `selectors.yaml` |

---

## Windows vs Linux - Perbedaan V2.2

| Aspek | Windows | Linux Dev |
|-------|---------|-----------|
| Helper Chrome | `windows\start_chrome.bat` `taskkill` `start chrome.exe` | `start_chrome.sh` `pkill` `google-chrome` |
| Python | `venv\Scripts\python` | `venv/bin/python` |
| One-Click | `windows\RUN_WINDOWS.bat` (venv) | `bash start_chrome.sh` + `venv/bin/python` |
| Exe | `windows\BUILD_EXE.bat` -> `dist\SIKSNG_Bot_V2.exe` (butuh `VC Redist`) | `pyinstaller` menghasilkan Linux ELF, tidak untuk Windows |
| Zip Upload | `SIKSNG_Bot_Windows_V2.2_31082026.zip` `~5MB` tanpa exe, `~90MB` dengan exe | `windows/` deprecated di GitHub, Drive terpisah |
| Verifikasi Port | `powershell Invoke-WebRequest http://127.0.0.1:9222/json/version` | `curl http://127.0.0.1:9222/json/version` |

**Kapan Buat .exe?**
- `windows\BUILD_EXE.bat` double-click di Windows `~10 menit` `dist\SIKSNG_Bot_V2.exe` `~80MB` (otomatis install `playwright chromium`). Linux tidak bisa build `exe` Windows (harus di Windows).

---

## Checklist Launching V2.2 Beres

- [x] `venv` `requirements.txt 1.62.0` `Chrome 150`
- [x] `start_chrome.bat/sh` helper port 9222 + verifikasi
- [x] `main_new.py` row-click dialog `MuiDialog-root` + hover NIK 16 digit
- [x] `Total Bantuan Tahun Ini Rp` card `Sembako` `PKH` string
- [x] Jeda captcha per 100 `Sudah terexport 100 row ... pindahkan ... ENTER` + halaman terakhir `70 row`
- [x] Export 1 file `DATA_WARGA_V2_DDMMYYYY_HHMM_TOTAL.xlsx` + 1 backup overwrite `DATA_WARGA_V2_backup.xlsx`
- [x] `windows\` `RUN_WINDOWS.bat` `BUILD_EXE.bat` siap upload YouTube
- [x] `TUTORIAL.md` V2.2 ini

Jalankan `main_new.py` tanpa flag untuk launching full `1170`/`5000`!

### Cara Buka Chrome di Dev Linux
```bash
chmod +x /home/kaper/DesaAI/SIKS-NG/start_chrome.sh
bash /home/kaper/DesaAI/SIKS-NG/start_chrome.sh
# curl http://127.0.0.1:9222/json/version -> {"Browser":"Chrome/150..."}
```
