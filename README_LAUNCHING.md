# Launching Checklist - SIKS-NG Bot V3.2 (Windows)

## File Utama

| File | Fungsi |
|------|--------|
| `main_new.py` | File utama bot - menu `[1]` Data Warga, `[2]` Verifikasi Komitmen PKH, `[3]` Riwayat Bansos, `[0]` Keluar |
| `src/` | Source (dialog.py, scraper_warga.py, scraper_komitmen.py, parsers_riwayat.py, scraper_riwayat.py, browser.py, parsers_v2.py, storage.py) |
| `BUILD_EXE.bat` | Build `.exe` onefile (`dist\SIKSNG_Bot_V3.exe` ~80MB) |
| `RUN_WINDOWS.bat` | One-click launch tanpa exe (venv + browser + bot) |
| `start_chrome.bat` | Auto buka Chrome port 9222 + verifikasi |
| `config.yaml` | Port 9222, delay 0.8-2s, backup overwrite, section `komitmen` + `riwayat` |
| `selectors.yaml` | Selector terpusat (edit jika web SIKS berubah tanpa rebuild) |
| `requirements.txt` | `playwright==1.62.0`, `pandas`, `openpyxl`, dll |

**Hasil scrape:**
- Opsi 1: `output/DATA_WARGA_V2_*.xlsx` (2 sheet: Data Utama + Anggota) + `DATA_WARGA_V2_backup.xlsx` (1 file overwrite per halaman). `Total Bantuan Tahun Ini (Rp)` string + hover NIK 16 digit.
- Opsi 2: `output/DATA_VERKOM_*.xlsx` (2 sheet: Data Pengurus + Daftar Komponen PKH) + `DATA_VERKOM_backup.xlsx`.
- Opsi 3: `output/DATA_RIWAYAT_*.xlsx` (2 sheet: Data Utama + Riwayat Bansos) + `DATA_RIWAYAT_backup.xlsx` (overwrite per halaman).

**V3.2 fitur (Opsi 3):** Dari tabel `data-bnba-dtsen`, klik baris KK -> dialog "Informasi Keluarga" -> "Lihat Riwayat Bansos" -> 8 tab program (PKH, SEMBAKO, PBI, YAPI, BLTS KESRA, ATENSI, PPSE, RST). Tiap KK: No KK/NIK unmask hover, Desil, Total Bantuan/Sembako/PKH + riwayat per program. Tahan dialog virtualized (reset scroll atas), alert error server di-dismiss otomatis + retry tab, manual pagination (captcha + ENTER) seperti Opsi 1.

**V3.1 fitur (Opsi 2):** Scroll DataGrid vertikal+horizontal penuh, unmask NIK/NoKK via hover, modal `Daftar Komponen PKH`, laporan SEKOLAH/LANSIA dibaca lalu ditutup via **Batal** (tidak pernah Simpan), auto next page tanpa captcha dengan verifikasi halaman berpindah.

**Opsi 1 (Data Warga):** Jeda captcha per 100 row + halaman terakhir `<100` otomatis selesai + `Skip row` jika dialog interceptor + `Tekan ENTER untuk keluar` di akhir.

---

## Step Build (untuk Creator / Anda)

### 1. Persiapan
- Pastikan Windows punya **Python 3.10+** (centang "Add to PATH" saat install)
- Pastikan **internet stabil** (butuh download `Chromium browser` ~115MB)
- Folder harus lengkap: `main_new.py`, `src/`, `config.yaml`, `selectors.yaml`, `requirements.txt`, `BUILD_EXE.bat`, `RUN_WINDOWS.bat`, `start_chrome.bat`

### 2. Build Exe
1. Double-click `BUILD_EXE.bat`
2. Proses:
   - Buat venv (jika belum)
   - Install `requirements.txt` + `pyinstaller`
   - **Auto install Chromium browser Playwright** (~115MB, internet stabil)
   - Jika `playwright install chromium` gagal/timeout: ulangi manual `venv\Scripts\playwright install chromium`, atau jalankan `RUN_WINDOWS.bat` dulu lalu build lagi
   - Build `dist\SIKSNG_Bot_V3.exe` (~80MB)
3. Bersih otomatis: folder `build/` dan `dist/` lama dihapus, `SIKSNG_Bot_V3.spec` di-del
4. Hasil: `dist\SIKSNG_Bot_V3.exe`

### 3. Packaging untuk Distribusi
ZIP file-file ini:
```
SIKSNG_Bot_Windows_Matang.zip (~90MB)
├── dist\SIKSNG_Bot_V3.exe
├── start_chrome.bat
├── config.yaml
├── selectors.yaml
├── RUN_WINDOWS.bat
├── README_LAUNCHING.md
└── README_WINDOWS.md
```
Upload ke YouTube/Drive, beri link ke pengikut.

---

## Cara Pakai untuk Pengikut (Subscriber)

### Opsi A - Pakai Exe (Recommended, Tanpa Python)
1. Extract ZIP `SIKSNG_Bot_Windows_Matang.zip` ke `C:\SIKS-NG\`
2. Double-click `start_chrome.bat`:
   - Auto tutup Chrome lama, buka Chrome port 9222
   - Verifikasi `http://127.0.0.1:9222/json/version` (harus `{"Browser":"Chrome/150..."}`)
3. Di Chrome port 9222, login `https://siks.kemensos.go.id/data-bnba-dtsen` (2x CAPTCHA + OTP Telegram)
4. Buka halaman tujuan lalu double-click `dist\SIKSNG_Bot_V3.exe`:
   - **Opsi 1 (Data Warga):** navigasi `DTKS -> Data Warga -> Tabel Daftar` (100 rows `1–100 of 1170`) di menu pilih `[1]`
     - `Tekan [ENTER] untuk MEMULAI`
     - Bot auto scrape per baris + hover NIK 16 digit unmask
     - **Jeda captcha per 100 row**: `Sudah terexport 100 row ... pindahkan ke halaman berikutnya ... [ENTER]`
       - Klik `Go to next page` + selesaikan `captcha matematika` -> `ENTER`
     - **Halaman terakhir `<100`**: auto selesai (`Halaman terakhir X row, selesai!`)
     - `SELESAI! File: DATA_WARGA_V2_DDMMYYYY_HHMM_TOTAL.xlsx`
   - **Opsi 2 (Verifikasi Komitmen):** navigasi `pkh -> bnba-pendamping-verifikasi-komitmen` (`1–10 of 243`) di menu pilih `[2]`
     - Bot auto scroll tabel penuh, unmask NIK/NoKK, baca komponen + laporan (Batal), auto next page tanpa captcha
     - `SELESAI! File: DATA_VERKOM_DDMMYYYY_HHMM_TOTAL.xlsx`
   - `Tekan [ENTER] untuk keluar`
6. Hasil: `output\DATA_WARGA_V2_*.xlsx` (Opsi 1) atau `output\DATA_VERKOM_*.xlsx` (Opsi 2)

### Opsi B - Pakai RUN_WINDOWS.bat (Tanpa Build Exe)
1. Extract ZIP, pastikan folder `venv/` ada
2. Double-click `RUN_WINDOWS.bat`:
   - Auto cek venv, install requirements, install Chromium browser (~115MB)
   - Buka Chrome port 9222, verifikasi
   - `Tekan [ENTER]` -> `venv\Scripts\python main_new.py` jalan (menu muncul, pilih 1 atau 2)
3. Login manual di Chrome port 9222 (sama Opsi A)
4. Ikuti prompt di terminal (sama Opsi A)

### Catatan Penting
- **Butuh internet stabil** untuk download Chromium browser (~115MB) saat first run
- `VC Redist 2015-2022` diperlukan jika `api-ms-win-core-path-l1-1-0.dll missing` (install `https://aka.ms/vs/17/release/vc_redist.x64.exe`)
- `selectors.yaml` bisa diedit pengikut jika web SIKS berubah tanpa rebuild exe
- `config.yaml` bisa diedit (ubah port, delay, dll)
- Jika `playwright install chromium` gagal: ulangi `RUN_WINDOWS.bat` atau `venv\Scripts\playwright install chromium` manual

---

## Troubleshooting

| Masalah | Penyebab | Solusi |
|---------|----------|--------|
| `ECONNREFUSED 127.0.0.1:9222` | Chrome belum `start_chrome.bat` | Double-click `start_chrome.bat`, tunggu `Chrome port OK` |
| `playwright install chromium timeout` | Internet lambat | Ulangi `RUN_WINDOWS.bat` atau `venv\Scripts\playwright install chromium` |
| `api-ms-win-core-path-l1-1-0.dll missing` | VC Redist belum install | Install `VC_redist.x64.exe` https://aka.ms/vs/17/release/vc_redist.x64.exe |
| `Gagal klik row: dialog/interceptor` | Dialog peringatan web SIKS ("melebihi batas waktu") | Bot auto tutup dialog + retry. Jika masih gagal, skip row + log `Skip row` |
| `Target page, context or browser has been closed` | Browser terputus | Tutup Chrome, jalankan `start_chrome.bat` lagi, login ulang |
| `Dialog count 0` | Belum login ke halaman tujuan | Opsi 1: tabel `data-bnba-dtsen` 100 rows. Opsi 2: tabel `bnba-pendamping-verifikasi-komitmen` |
| `NIK masih ****` | Hover NIK gagal | Cek `logs/error_click_*.png` |
| `Tombol next tidak ber-ubah` | DataGrid loading / halaman terakhir | Bot otomatis cek ulang lalu berhenti (Opsi 2) |
| Bot auto-close tanpa prompt | `input()` di akhir belum jalan | Pastikan `input("\nTekan [ENTER] untuk keluar...")` ada di `main_new.py` |
| `Permintaan melebihi batas waktu` | Web SIKS rate-limit | Tunggu sebentar, jalankan lagi |
| Exe tidak jalan | `Chromium browser` belum terinstall | Jalankan `RUN_WINDOWS.bat` dulu atau build ulang |

---

## Step Update (setiap ada perbaikan/fitur baru)

1. Perbaiki `main_new.py` / `src/` di dev
2. Salin `main_new.py`, `src/`, `config.yaml`, `selectors.yaml` ke folder `windows\`
3. Hapus `dist\`, `build\`, `venv\` (opsional, biar fresh)
4. Double-click `BUILD_EXE.bat` (pastikan `playwright install chromium` berhasil)
5. ZIP ulang `dist\SIKSNG_Bot_V3.exe` + `start_chrome.bat` + `config.yaml` + `selectors.yaml` + `README_LAUNCHING.md`
6. Upload ZIP baru ke YouTube/Drive, update link untuk pengikut

---

## Next: Upload YouTube
- Upload `SIKSNG_Bot_Windows_Matang.zip` ke YouTube + link
- Pengikut tinggal extract ZIP → `start_chrome.bat` → `dist\SIKSNG_Bot_V3.exe`
- Tidak perlu install Python
