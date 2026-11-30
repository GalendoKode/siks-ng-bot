# Tutorial Bot SIKS-NG V3.3 - Dari Nol Sampai Launching

> **V3.3 Update 30 November 2026** - Menu opsi: `[1] Data Warga (KK + Anggota + Bantuan)` + `[2] Verifikasi Komitmen PKH` + `[3] Riwayat Bansos` (`data-bnba-dtsen`: klik baris KK → "Informasi Keluarga" → "Lihat Riwayat Bansos" → 8 tab program) via Chrome Port `9222`. **Opsi 2 auto next page tanpa captcha**, Opsi 1 & 3 tetap jeda captcha per halaman. V3.3 memperbaiki timeout loading 15 detik/KK, crash export Excel, dan menambahkan build `.exe` otomatis via GitHub Actions.

## File Mana Yang Dijalankan?

| File | Fungsi |
|------|--------|
| **`main_new.py`** | **FILE UTAMA** - tampilkan menu: `[1]` Data Warga, `[2]` Verifikasi Komitmen PKH, `[3]` Riwayat Bansos, `[0]` Keluar |
| `main_new.py --opsi2` atau `--komitmen` | Langsung Opsi 2 tanpa menu |
| `main_new.py --opsi3` atau `--riwayat` | Langsung Opsi 3 tanpa menu |
| `main_new.py --test3 [--opsi2/--opsi3]` | Test 3 row (default Opsi 1) |
| `main_new.py --test20 [--opsi2/--opsi3]` | Test 20 row (Opsi 2/3 melewati batas halaman) |
| `main_new.py --resume` | Resume Opsi 1 jika mati lampu/error (`output/state.json`) |
| `main_new.py --resume --opsi3` | Resume Opsi 3 (`output/state_riwayat.json`) |
| `main.py` | Legacy V2.0 obsolete |
| `start_chrome.sh` / `start_chrome.bat` | Helper auto buka Chrome port 9222 |

---

## Langkah 1 - Install (Sekali Saja, 5 Menit)

### Windows
```bat
:: 1. Install Python 3.10+ dari python.org (centang Add to PATH)
python --version

:: 2. Extract ZIP bot ke C:\SIKS-NG\

:: 3. Buat venv & install
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```
`requirements.txt` V3.3:
```
playwright==1.62.0
pandas==3.0.5
numpy>=2.3,<3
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
**Catatan:** `playwright==1.62.0` butuh browser binary `Chromium` (~115MB). Jalankan `python -m playwright install chromium` setelah install `requirements.txt`. **Pengguna file `.exe` tidak perlu ini** — bot memakai Chrome milik mereka lewat port 9222.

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
**Opsi A - Buka Chrome Port 9222:**
1. Unduh `start_chrome.bat` dari repo (atau buat sendiri dengan isi di bawah)
2. Double-click `start_chrome.bat`:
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

**Opsi B - Pakai `.exe` Matang (Tanpa Install Python):**
- Buka halaman **GitHub Releases** repo, unduh `SIKSNG_Bot_V3.exe` (~69 MB)
- Simpan di satu folder (mis. `C:\SIKS-NG\`), lalu double-click `start_chrome.bat`
- Double-click `SIKSNG_Bot_V3.exe` — tidak butuh Python, `pip`, atau `venv`
- `.exe` otomatis membuat `output\` + `logs\` dan menyalin `config.yaml` + `selectors.yaml` ke sampingnya saat pertama dijalankan
- **Update versi:** unduh `.exe` baru dari Releases, timpa yang lama. File data tidak tersentuh
- Butuh `VC Redist 2015-2022` jika muncul `api-ms-win...dll missing` -> install `https://aka.ms/vs/17/release/vc_redist.x64.exe`

**Opsi C - Build `.exe` Sendiri (untuk Creator):**
- Buat tag versi dan push dari Linux — **tidak perlu perangkat Windows:**
  ```bash
  git tag v3.4
  git push origin v3.4
  ```
- GitHub Actions menyalakan mesin `windows-latest`, install dependency, build `.exe`, lalu melampirkannya ke GitHub Release
- Pantau: `gh run list --workflow=build-release.yml`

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
3. Ke halaman tujuan:
   - **Opsi 1:** `DTKS -> Data Warga -> Tabel Daftar (semua data)` sampai tabel `NO. KARTU KELUARGA | KEPALA KELUARGA | ALAMAT | DESIL | STATUS` `100 rows` `1–100 of 1170`
   - **Opsi 2:** `pkh -> bnba-pendamping-verifikasi-komitmen` sampai tabel `NAMA PENGURUS | NO KK | KELURAHAN ...` `1–10 of 243`
4. Jangan tutup Chrome, biarkan open selama bot jalan.

---

## Langkah 4 - Jalankan Bot

### Menu Utama V3.1
```bat
:: Windows
venv\Scripts\python main_new.py
:: Linux
venv/bin/python main_new.py
::
:: Tampil menu:
::   [1] Data Warga (KK + Anggota + Bantuan)
::   [2] Verifikasi Komitmen PKH
::   [3] Riwayat Bansos (data-bnba-dtsen)
::   [0] Keluar
:: Pilih 1, 2, atau 3 lalu ENTER.
```

### Test Dulu (Recommended)
```bat
:: Test Opsi 1 (Data Warga) - 3 & 20 KK
venv\Scripts\python main_new.py --test3
venv\Scripts\python main_new.py --test20

:: Test Opsi 2 (Verifikasi Komitmen) - 3 & 20 row (20 = 2 halaman)
venv\Scripts\python main_new.py --test3 --opsi2
venv\Scripts\python main_new.py --test20 --opsi2
:: Output Opsi 2: output\DATA_VERKOM_TEST.xlsx (saat --test) & output\DATA_VERKOM_..._20.xlsx
```

## Opsi 1 - Data Warga (KK + Anggota + Bantuan) - V2.2 Jeda Captcha

**Alur Opsi 1:**
- Prompt `Tekan [ENTER] untuk MEMULAI` -> `Enter`
- Loop: `Halaman 1 (100 data) [1] CONTOH NAMA (Desil 1) -> (3 anggota).. Bansos..OK` tiap row `0.8-2s` + hover NIK unmask `32************** -> 32**************`
- **Tiap 100 row (1 halaman) selesai:** Backup overwrite `output/DATA_WARGA_V2_backup.xlsx` (1 file, bukan banyak `backup_10`)
- **Jeda Captcha:** `Sudah terexport 100 row di halaman 1 ... kalau mau lanjut silahkan pindahkan ke halaman berikutnya (selesaikan captcha matematika) kalau sudah tekan [ENTER]` -> Anda klik `Go to next page` + selesaikan `captcha pengurangan/penambahan` -> `ENTER` -> lanjut `Halaman 2`
- **Halaman terakhir <100 (misal 70):** `Halaman terakhir 70 row, selesai!` `break` -> `SELESAI! File: DATA_WARGA_V2_31082026_0835_1170.xlsx`

**Auto pagination Opsi 1:** `Rows per page: 100` `1–100 of 1170` auto detect `jumlah_baris <100` atau `next disabled`. Tidak perlu set `max_pages`, `config.yaml` `max_pages: null`.

## Opsi 2 - Verifikasi Komitmen PKH (V3.1, Auto Next Page Tanpa Captcha)

**Alur Opsi 2:**
- Prompt `Tekan [ENTER] untuk MEMULAI` -> `Enter` (skip prompt saat `--test`)
- Loop: `Halaman 1` -> scroll tabel **vertikal + horizontal penuh** (untuk kolom tersembunyi `STATUS VERIFIKASI`, `STATUS KOMITMEN`, `PERIODE BANSOS`) -> kumpulkan 10 row
- Tiap row: unmask `NIK/NoKK` via hover, baca 11 kolom -> buka modal `Daftar Komponen PKH No KK` -> tambah komponen `SEKOLAH` & `LANSIA` -> buka `Form Upload Laporan Komponen ...` (Bulan Ke-1) -> baca `Data Sekolah`/kelas + `Status Komitmen` + `Tanggal Kegiatan` + `Catatan` -> **Batal** (tidak pernah Simpan)
- **Auto next page:** setelah tabel ke-scroll habis, klik `Go to next page` tanpa captcha, **verifikasi footer & baris pertama benar-benar berpindah** (robust terhadap loading DataGrid)
- Setiap halaman: backup overwrite `output/DATA_VERKOM_backup.xlsx`
- **Selesai:** `DATA_VERKOM_DDMMYYYY_HHMM_TOTAL.xlsx` (Sheet `Data Pengurus` + `Daftar Komponen PKH`)

### Jika Mati Lampu / Error Web
```bash
venv/bin/python main_new.py --resume
# Lanjut dari output/state.json {"page":1,"row_idx":4,"total":4}
# Windows: venv\Scripts\python main_new.py --resume
# Exe: dist\SIKSNG_Bot_V2.exe --resume
```

## Opsi 3 - Riwayat Bansos (V3.2, data-bnba-dtsen)

**Navigasi:** menu `data-bnba-dtsen` (tabel 100 row DTKS) → prompt `Tekan [ENTER] untuk MEMULAI`.

**Alur Opsi 3:**
- Loop tiap baris: klik row → dialog `Informasi Keluarga` → baca header (No KK/NIK unmask hover, Desil, Total Bantuan/Sembako/PKH) → scroll ke `Program Bansos Aktif` → klik `Lihat Riwayat Bansos` → dialog `Riwayat Bansos` 8 tab: `PKH, SEMBAKO, PBI, YAPI, BLTS KESRA, ATENSI, PPSE, RST`
- Setiap tab: klik tab → baca tabel riwayat (kolom runtime union). Tab kosong → `Tidak Ada Riwayat Penerimaan Bansos.` (di-skip)
- **Robust:** dialog virtualized → scroll di-reset ke atas sebelum baca header; alert error server (`Terjadi kesalahan pada server`) di-dismiss otomatis + tab diklik ulang sekali; dialog ditutup via tombol X/`Tutup` di tiap baris
- **Pagination:** sama seperti Opsi 1 → manual (selesaikan captcha + ENTER) tiap halaman
- Setiap halaman: backup overwrite `output/DATA_RIWAYAT_backup.xlsx`
- **Selesai:** `DATA_RIWAYAT_DDMMYYYY_HHMM_TOTAL.xlsx` (Sheet `Data Utama` 1 baris/KK + `Riwayat Bansos` 1 baris per program per KK)

```bat
:: Test Opsi 3 (Riwayat Bansos) - 3 & 20 row
venv\Scripts\python main_new.py --test3 --opsi3
venv\Scripts\python main_new.py --test20 --opsi3
:: Resume Opsi 3: venv\Scripts\python main_new.py --resume --opsi3 (state_riwayat.json)
```

---

## Langkah 5 - Ambil Hasil - Export 1 File Final

**Opsi 1 (Data Warga):**
- `output/DATA_WARGA_V2_31082026_0835_1170.xlsx` (contoh `DDMMYYYY_HHMM_TOTAL`) - **1 file final**
  - Sheet `Data Utama`: `No Urut, No KK (16 digit), Nama Kepala, NIK Kepala (16 digit), Alamat, Provinsi, Kabupaten, Kecamatan, Kelurahan, RT, RW, Desil, Total Bantuan Tahun Ini (Rp), Total Sembako (Rp), Total PKH (Rp), Bansos (DataGrid PBI/SEMBAKO/PKH)`
  - Sheet `Anggota Keluarga`: `No KK, Nama Kepala KK, NIK Anggota (16 digit hover), Nama Anggota, Hubungan Keluarga, Pekerjaan Utama, Status Keaktifan`
- `output/DATA_WARGA_V2_backup.xlsx` (1 file overwrite tiap halaman, untuk resume jika crash)

**Opsi 3 (Riwayat Bansos):**
- `output/DATA_RIWAYAT_DDMMYYYY_HHMM_TOTAL.xlsx` - **1 file final**
  - Sheet `Data Utama`: `No Urut, No KK, Nama Kepala, NIK Kepala, Alamat, Provinsi..RW, Desil, Total Bantuan Tahun Ini, Total Sembako, Total PKH`
  - Sheet `Riwayat Bansos`: `No KK, Nama Kepala, Program + kolom per tab` (PBI: `Nama, Periode Awal, Periode Akhir`; BLTS KESRA: `No. Kartu, Bansos, Periode, Penyalur, No. Rekening, Atas Nama, Nominal, Status Transaksi`; dst)

**Opsi 2 (Verifikasi Komitmen PKH):**
- `output/DATA_VERKOM_DDMMYYYY_HHMM_TOTAL.xlsx` - file final
  - Sheet `Data Pengurus`: `No Urut, NIK Pengurus, No KK, Nama Pengurus, Kelurahan, Alamat, RT, RW, Status Verifikasi, Status Komitmen, Periode Bansos`
  - Sheet `Daftar Komponen PKH`: `No KK, Nama Pengurus, NIK Penerima, Nama Penerima, Komponen, Bulan Ke-1/2/3, Status, Detail Heading (mis. Data Sekolah), Detail 1 (Nama Sekolah), Detail 2 (Kelas), Status Komitmen, Tanggal Kegiatan, Catatan Laporan`
- `output/DATA_VERKOM_backup.xlsx` (1 file overwrite tiap halaman)
- `logs/bot_YYYYMMDD.log` + `logs/error_click_*.png` jika row gagal

Contoh 20 test Opsi 2:
```
ARMI | NARMI | NINDI ... (10/halaman, auto next) ...
Detail SEKOLAH: Data Sekolah / SMP AL MUTTAQIN / Kelas 7 | Tanggal 01/08/2026
```

---

## Langkah 6 - Troubleshooting

| Masalah | Solusi |
|---------|--------|
| `ECONNREFUSED 127.0.0.1:9222` | Chrome belum `start_chrome.sh/bat` -> `bash start_chrome.sh` atau `start_chrome.bat` + `curl http://127.0.0.1:9222/json/version` |
| `Failed to connect CDP` | Chrome port 9222 belum login tabel `data-bnba-dtsen` |
| `Dialog count 0` | Belum di tabel, login belum sampai |
| `Locator.click Timeout intercepts pointer events` | Dialog masih open, bot auto `ESC 2x` |
| `NIK ****` | Hover `300ms` auto `32************** -> 32**************`, cek `logs/dialog_sample.png` |
| `Go to next page` tidak jalan | V2.2 sudah jeda manual captcha per halaman, klik Next + captcha manual -> ENTER |
| `api-ms-win-core-path-l1-1-0.dll missing` (exe) | Install `VC_redist.x64.exe` https://aka.ms/vs/17/release/vc_redist.x64.exe |
| Web SIKS berubah lagi | `venv/bin/python inspector.py` -> kirim `logs/dialog_sample.html` update `selectors.yaml` |

---

## Windows vs Linux - Perbedaan V3.3

| Aspek | Windows | Linux Dev |
|-------|---------|-----------|
| Helper Chrome | `start_chrome.bat` `taskkill` `start chrome.exe` | `start_chrome.sh` `pkill` `google-chrome` |
| Python | `venv\Scripts\python` | `venv/bin/python` |
| Cara pakai | Unduh `.exe` dari **GitHub Releases** (tanpa Python) | `bash start_chrome.sh` + `venv/bin/python main_new.py` |
| Build `.exe` | GitHub Actions, mesin `windows-latest` otomatis | Buat tag `v*` lalu push — **tidak perlu Windows** |
| Distribusi | 1 file `.exe` dari Releases | `git pull origin main` |
| Verifikasi Port | `powershell Invoke-WebRequest http://127.0.0.1:9222/json/version` | `curl http://127.0.0.1:9222/json/version` |

**Kapan Buat .exe?**
- Setiap ada perubahan yang perlu dirasakan pengguna Windows:
  ```bash
  git tag v3.4
  git push origin v3.4
  ```
- Build berjalan ±2 menit di mesin GitHub, hasilnya otomatis terlampir di Release.

---

## Checklist V3.3

- [x] Fix timeout loading 15 detik/KK (`wait_loading_hidden` 15.000ms → 20–70ms)
- [x] Fix crash export Excel (`KeyError: 'csv_utama'`)
- [x] Bootstrap path `.exe` (jalan dari folder mana pun, auto `output/` + `logs/`)
- [x] GitHub Actions build `.exe` di `windows-latest` saat tag `v*`
- [x] PII bersih di dokumentasi, CI lulus (Python 3.12)
- [x] Folder `windows/` dihapus — satu sumber kode

## Checklist V3.1

- [x] `venv` `requirements.txt 1.62.0` `Chrome 150`
- [x] `start_chrome.bat/sh` helper port 9222 + verifikasi
- [x] Menu `[1]` Data Warga / `[2]` Verifikasi Komitmen / `[0]` Keluar (`main_new.py`)
- [x] Opsi 2: scroll DataGrid vertikal+horizontal penuh + unmask NIK/NoKK hover
- [x] Opsi 2: modal `Daftar Komponen PKH` + laporan SEKOLAH/LANSIA (Batal, tidak Simpan)
- [x] Opsi 2: auto next page tanpa captcha + verifikasi halaman berpindah (`--test20` = 2 halaman sukses)
- [x] Opsi 1: jeda captcha per 100 + export 1 file `DATA_WARGA_V2_...TOTAL.xlsx` + backup overwrite
- [x] Opsi 2: export `DATA_VERKOM_...TOTAL.xlsx` (2 sheet) + backup overwrite
- [x] Distribusi: `.exe` dari GitHub Releases (build otomatis GitHub Actions)

## Checklist V3.2 (Opsi 3 - Riwayat Bansos)

- [x] Menu `[3]` Riwayat Bansos (`--opsi3`/`--riwayat`, `--test3`/`--test20`, `--resume` state_riwayat.json)
- [x] Buka dialog `Informasi Keluarga` d0 → header (NIK/NoKK unmask, Desil, Total Bantuan/Sembako/PKH) dibaca di posisi top (dialog virtualized: reset scroll atas)
- [x] `Lihat Riwayat Bansos` → d1 8 tab program (PKH, SEMBAKO, PBI, YAPI, BLTS KESRA, ATENSI, PPSE, RST) + tabel per tab (kolom runtime union)
- [x] Alert error server (`Terjadi kesalahan ... Silakan coba`) auto-dismiss + retry tab; dialog ditutup via X/`Tutup` tiap baris
- [x] Test 20 row tanpa skip (20/20, 1 baris header "-" sembuh dengan re-baca header)
- [x] Pagination manual (captcha + ENTER) + backup overwrite + export `DATA_RIWAYAT_...TOTAL.xlsx` (2 sheet)

Jalankan `main_new.py` tanpa flag lalu pilih opsi untuk launching full!

### Cara Buka Chrome di Dev Linux
```bash
chmod +x /home/kaper/DesaAI/SIKS-NG/start_chrome.sh
bash /home/kaper/DesaAI/SIKS-NG/start_chrome.sh
# curl http://127.0.0.1:9222/json/version -> {"Browser":"Chrome/150..."}
```
