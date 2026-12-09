# Launching Checklist - SIKS-NG Bot V3.5 (Windows & Linux)

## File Utama

| File | Fungsi |
|------|--------|
| `main_new.py` | File utama bot - menu `[1]` Data Warga, `[2]` Verifikasi Komitmen PKH, `[3]` Riwayat Bansos, `[0]` Keluar |
| `src/` | Source (dialog.py, scraper_warga.py, scraper_komitmen.py, parsers_riwayat.py, scraper_riwayat.py, browser.py, parsers_v2.py, storage.py) |
| `start_chrome.bat` / `start_chrome.sh` | Auto buka Chrome port 9222 + verifikasi (Windows / Linux) |
| `config.yaml` | Port 9222, delay 0.8-2s, backup overwrite, section `komitmen` + `riwayat` |
| `selectors.yaml` | Selector terpusat (edit jika web SIKS berubah tanpa rebuild) |
| `requirements.txt` | `playwright==1.62.0`, `pandas`, `openpyxl`, dll |
| `.github/workflows/build-release.yml` | Build `.exe` otomatis di mesin Windows GitHub |

**Hasil scrape:**
- Opsi 1: `output/DATA_WARGA_V2_*.xlsx` (2 sheet: Data Utama + Anggota) + `DATA_WARGA_V2_backup.xlsx` (1 file overwrite per halaman). `Total Bantuan Tahun Ini (Rp)` string + hover NIK 16 digit.
- Opsi 2: `output/DATA_VERKOM_*.xlsx` (2 sheet: Data Pengurus + Daftar Komponen PKH) + `DATA_VERKOM_backup.xlsx`.
- Opsi 3: `output/DATA_RIWAYAT_*.xlsx` (2 sheet: Data Utama + Riwayat Bansos) + `DATA_RIWAYAT_backup.xlsx` (overwrite per halaman).

**V3.3 fitur:** `.exe` bisa dijalankan dari folder mana pun (bootstrap path otomatis), timeout loading 15 detik/KK hilang, crash export Excel diperbaiki.

**V3.2 fitur (Opsi 3):** Dari tabel `data-bnba-dtsen`, klik baris KK -> dialog "Informasi Keluarga" -> "Lihat Riwayat Bansos" -> 8 tab program (PKH, SEMBAKO, PBI, YAPI, BLTS KESRA, ATENSI, PPSE, RST). Tiap KK: No KK/NIK unmask hover, Desil, Total Bantuan/Sembako/PKH + riwayat per program. Tahan dialog virtualized (reset scroll atas), alert error server di-dismiss otomatis + retry tab, manual pagination (captcha + ENTER) seperti Opsi 1.

**V3.1 fitur (Opsi 2):** Scroll DataGrid vertikal+horizontal penuh, unmask NIK/NoKK via hover, modal `Daftar Komponen PKH`, laporan SEKOLAH/LANSIA dibaca lalu ditutup via **Batal** (tidak pernah Simpan), auto next page tanpa captcha dengan verifikasi halaman berpindah.

**Opsi 1 (Data Warga):** Jeda captcha per 100 row + halaman terakhir `<100` otomatis selesai + `Skip row` jika dialog interceptor + `Tekan ENTER untuk keluar` di akhir.

---

## Rilis Versi Baru (untuk Creator / Anda)

Cukup dari perangkat Linux ini. **Tidak perlu laptop Windows.**

```bash
cd /home/kaper/DesaAI/SIKS-NG
git add .
git commit -m "feat: deskripsi perubahan"
git push origin main

git tag v3.5          # ganti nomor versi
git push origin v3.5
```

Yang terjadi otomatis:
1. GitHub Actions menyalakan mesin **Windows** milik GitHub (`windows-latest`).
2. Install `requirements.txt` + `pyinstaller`, lalu build `SIKSNG_Bot_V3.exe` (~69 MB).
3. `.exe` dilampirkan ke **GitHub Release** untuk tag tersebut.

Pantau prosesnya:
```bash
gh run list --workflow=build-release.yml --limit 3
gh run watch <run-id>          # lihat progres real-time
gh release view v3.5           # cek aset .exe sudah terlampir
```

Untuk uji coba **tanpa** membuat release (hanya artifact):
```bash
gh workflow run build-release.yml --ref main
gh run list --workflow=build-release.yml --limit 1
```

---

## Cara Pakai untuk Pengguna Windows (Tanpa Python)

1. Buka halaman **[Releases](../../releases)** dan unduh `SIKSNG_Bot_V3.exe` terbaru.
2. Simpan di satu folder (mis. `C:\SIKS-NG\`), lalu **double-click** `.exe`.
3. Bot otomatis membuka Chrome di port 9222 dan menuju halaman SIKS.
   - Chrome dicari di lokasi standar; jika tidak ada, bot memberi pesan jelas.
   - Profil terpisah dipakai (`%LOCALAPPDATA%\SIKS-NG\chrome-profile`), jadi Chrome pribadi tidak terganggu.
4. Di jendela Chrome, **login manual** (2x CAPTCHA + OTP Telegram).
5. Kembali ke jendela bot, tekan **ENTER** — scraping mulai berjalan.
   - **Opsi 1 (Data Warga):** navigasi `DTKS -> Data Warga -> Tabel Daftar` di menu pilih `[1]`
     - `Tekan [ENTER] untuk MEMULAI`
     - Bot auto scrape per baris + hover NIK 16 digit unmask
     - **Jeda captcha per 100 row**: `Sudah terexport 100 row ... pindahkan ke halaman berikutnya ... [ENTER]`
       - Klik `Go to next page` + selesaikan `captcha matematika` -> `ENTER`
     - **Halaman terakhir `<100`**: auto selesai (`Halaman terakhir X row, selesai!`)
     - `SELESAI! File: DATA_WARGA_V2_DDMMYYYY_HHMM_TOTAL.xlsx`
   - **Opsi 2 (Verifikasi Komitmen):** navigasi `pkh -> bnba-pendamping-verifikasi-komitmen` di menu pilih `[2]`
     - Bot auto scroll tabel penuh, unmask NIK/NoKK, baca komponen + laporan (Batal), auto next page tanpa captcha
     - `SELESAI! File: DATA_VERKOM_DDMMYYYY_HHMM_TOTAL.xlsx`
   - **Opsi 3 (Riwayat Bansos):** pilih `[3]`
   - `Tekan [ENTER] untuk keluar`
6. Hasil ada di folder `output\` **di samping `.exe`**.

Saat pertama dijalankan, `.exe` otomatis membuat `output\`, `logs\`, dan menyalin `config.yaml` + `selectors.yaml` ke sampingnya. **Tidak perlu membuat folder apa pun secara manual.**

### Kalau Ingin Buka Chrome Manual (Opsional)
Masih tersedia `start_chrome.bat` di repo untuk pengguna advanced:
```bat
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir=%LOCALAPPDATA%\SIKS-NG\chrome-profile
```

### Update Versi (Pengguna Windows)
Unduh `.exe` baru dari Releases, lalu **timpa** file lama. File `output\`, `logs\`, `config.yaml`, dan `selectors.yaml` tidak tersentuh.

---

## Cara Pakai untuk Pengguna Linux (Butuh Python)

```bash
git clone https://github.com/GalendoKode/siks-ng-bot.git
cd siks-ng-bot
python3 -m venv venv
venv/bin/pip install -r requirements.txt
venv/bin/python -m playwright install chromium   # ~115 MB

./start_chrome.sh
# login manual di https://siks.kemensos.go.id/data-bnba-dtsen
venv/bin/python main_new.py
```

Update versi: `git pull origin main`.

---

## Catatan Penting

- `.exe` **tidak** menyertakan browser. Bot memakai Chrome milik pengguna lewat port 9222 — jadi Chrome harus terpasang dan dibuka dengan flag di atas.
- `config.yaml` dan `selectors.yaml` berada **di luar** `.exe`. Jika web SIKS berubah, cukup edit `selectors.yaml` di samping `.exe` — tidak perlu build ulang.
- `VC Redist 2015-2022` diperlukan jika muncul `api-ms-win-core-path-l1-1-0.dll missing` (install `https://aka.ms/vs/17/release/vc_redist.x64.exe`).

---

## Troubleshooting

| Masalah | Penyebab | Solusi |
|---------|----------|--------|
| `ECONNREFUSED 127.0.0.1:9222` | Chrome belum dibuka dengan flag | Jalankan `start_chrome.bat` / `start_chrome.sh`, tunggu `Chrome port OK` |
| `api-ms-win-core-path-l1-1-0.dll missing` | VC Redist belum install | Install `VC_redist.x64.exe` https://aka.ms/vs/17/release/vc_redist.x64.exe |
| `Gagal klik row: dialog/interceptor` | Dialog peringatan web SIKS ("melebihi batas waktu") | Bot auto tutup dialog + retry. Jika masih gagal, skip row + log `Skip row` |
| `Target page, context or browser has been closed` | Browser terputus | Tutup Chrome, jalankan `start_chrome.bat` lagi, login ulang |
| `Dialog count 0` | Belum login ke halaman tujuan | Opsi 1: tabel `data-bnba-dtsen` 100 rows. Opsi 2: tabel `bnba-pendamping-verifikasi-komitmen` |
| `NIK masih ****` | Hover NIK gagal | Cek `logs/error_click_*.png` |
| `Tombol next tidak ber-ubah` | DataGrid loading / halaman terakhir | Bot otomatis cek ulang lalu berhenti (Opsi 2) |
| Bot auto-close tanpa prompt | `input()` di akhir belum jalan | Pastikan `input("\nTekan [ENTER] untuk keluar...")` ada di `main_new.py` |
| `Permintaan melebihi batas waktu` | Web SIKS rate-limit | Tunggu sebentar, jalankan lagi |
| `.exe` langsung tertutup | Crash saat start | Jalankan dari `cmd` supaya pesan error terlihat: `cd C:\SIKS-NG && SIKSNG_Bot_V3.exe` |
| Build GitHub Actions gagal | Dependency tidak cocok Python | Cek log `gh run view <id> --log`, pastikan `python-version: '3.12'` |

---

## Next: Upload YouTube
- Arahkan penonton ke halaman **Releases** repo (bukan ZIP Drive lagi)
- Pengikut tinggal unduh `.exe` → `start_chrome.bat` → `SIKSNG_Bot_V3.exe`
- Tidak perlu install Python
