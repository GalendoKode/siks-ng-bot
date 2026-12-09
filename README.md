# SIKS-NG Bot V3.5 - DesaAI

**Bot Automation Scraping SIKS-NG (Sistem Informasi Kesejahteraan Sosial Next Generation) - Playwright Python**

[![Versi](https://img.shields.io/badge/versi-3.5-blue)]() [![Playwright](https://img.shields.io/badge/playwright-1.62.0-green)]() [![Python](https://img.shields.io/badge/python-3.12%2B-yellow)]() [![Lisensi](https://img.shields.io/badge/lisensi-MIT-lightgrey)]()

> **Bahasa Indonesia** - Untuk operator desa, pendamping PKH, pegiat DesaAI. Bot ini menggantikan `ROBOT_FINAL_V10.py` (Selenium) yang sudah usang karena tampilan SIKS-NG berubah drastis 2026.

---

## ⚠️ Disclaimer Legal & Privasi

- Bot **hanya scraping data yang sudah Anda punya akses sah** sebagai operator desa (login manual `2x CAPTCHA + OTP Telegram`). **Jangan bypass login**.
- **NIK 16 digit adalah PII**: File `output/*.xlsx` `*.csv` berisi NIK lengkap hasil hover unmask. **Jangan upload ke GitHub**. Repo ini `.gitignore` `output/*` `logs/*`. Simpan `chmod 600`, hapus setelah serah-terima, enkripsi jika perlu.
- Mask log: `320729****xxxx` di `logs/bot_*.log`.
- Gunakan sesuai regulasi Kemensos & UU PDP.

---

## ✨ Fitur V3.5 (9 Desember 2026)
- **Desil Nasional terisi kembali** - selector baru mengikuti kartu "Desil Nasional" (angka 1–10 di `<p>` sebelum label, bukan `h4`). Sebelumnya kolom ini selalu kosong setelah pembaruan tampilan SIKS-NG
- **Potensi Desil** - rentang kesejahteraan per KK (`1-5` / `6-10`) dari kartu "Potensi Desil"
- **Status Perlinsos** - status kelayakan program perlindungan sosial (`Sudah Pendaftaran` / `Belum Pendaftaran`)
- **Total PBI** - melengkapi Total Sembako & Total PKH pada kartu Total Bantuan Tahun Ini
- **Header dibaca berbasis label** - tidak lagi bergantung urutan elemen, jadi tahan saat SIKS menambah kartu baru

- **Auto-launch Chrome** - bot membuka Chrome sendiri di port `9222` dengan profil terpisah (`%LOCALAPPDATA%\SIKS-NG\chrome-profile`), lalu langsung ke halaman SIKS. Cukup 1 file `.exe`, tanpa `start_chrome.bat`
- **Pesan error jelas** - jika Chrome tidak terpasang, bot menampilkan langkah perbaikan (bukan `ECONNREFUSED` mentah)
- **Retry CDP** 3x + peringatan login sebelum scraping di opsi 1/2/3
- **Attach Chrome** `127.0.0.1:9222` - login manual, bot `connect_over_cdp` tidak perlu `headless`
- **New UI Dialog Row-Click**: Klik `table tbody tr` langsung buka `MuiDialog-root` (bukan `Lihat Detail` button lama)
- **Data Lengkap**:
  - `KK`: `No KK` 16 digit (hover `32**************`), `Nama Kepala`, `Alamat` `Provinsi/Kabupaten/Kecamatan/Kelurahan/RT/RW`, `Desil Nasional 1-10`
  - `Anggota Keluarga`: `Nama Lengkap`, `Hubungan`, `NIK 16 digit` hover `300ms` `32**************` `AKTIF`, `Pekerjaan Utama`
  - `Bantuan`: `Total Bantuan Tahun Ini Rp` `Total Sembako Rp` `Total PKH Rp` (card `Rp 1.800.000`) + DataGrid `Program Bansos Aktif` `PBI JKN AGUSTUS 2026` `PBI` `SEMBAKO JUL-SEPT Rp 600.000`
- **Pagination Captcha**: Tiap `100 rows` halaman butuh captcha matematika -> bot jeda `Sudah terexport 100 row ... pindahkan ke halaman berikutnya (selesaikan captcha) tekan ENTER`
- **Storage**: `output/DATA_WARGA_V2_DDMMYYYY_HHMM_TOTAL.xlsx` 2 sheet `Data Utama` `Anggota Keluarga` (1 file final + `1 backup overwrite` tiap halaman `DATA_WARGA_V2_backup.xlsx` agar crash tidak hilang)
- **Resume**: `state.json` `checkpoint.db` tiap row -> `python main_new.py --resume`
- **Selector Terpusat**: `selectors.yaml` edit jika web berubah, `inspector.py` dump `dialog.html` `png`

---

## 📦 Struktur

```
SIKS-NG/
├── main_new.py          # FILE UTAMA - jalankan ini
├── config.yaml          # port 9222, delay 0.8-2s, backup
├── selectors.yaml       # selector terpusat (edit di sini jika web berubah)
├── requirements.txt
├── start_chrome.sh/bat  # helper buka Chrome port 9222
├── src/browser.py, parsers_v2.py, scraper_warga.py, storage.py
├── inspector.py         # dump HTML/screenshot audit
├── .github/workflows/
│   └── build-release.yml  # build .exe otomatis di Windows (GitHub Actions)
├── CHANGELOG.md         # riwayat perubahan tiap versi
├── TUTORIAL.md          # panduan langkah demi langkah
├── output/.gitkeep      # hasil Excel (jangan push - berisi NIK)
├── logs/.gitkeep        # log bot
└── legacy/              # arsip ROBOT_FINAL_V10.py + main.py
```

**Sumber kode hanya satu: folder root ini.** Folder `windows/` di-gitignore dan
tidak dipakai lagi — build `.exe` ditangani GitHub Actions (lihat
`.github/workflows/build-release.yml`).

---

## 🚀 Quickstart (Linux & Windows)

### 1. Install
```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Buka Chrome Port 9222
**Linux:**
```bash
./start_chrome.sh
# atau
google-chrome --remote-debugging-port=9222 --user-data-dir=/tmp/siksng &
curl http://127.0.0.1:9222/json/version  # harus {"Browser":"Chrome/150..."}
```
**Windows:**
```bat
start_chrome.bat
# verifikasi http://127.0.0.1:9222/json/version -> {"Browser":"Chrome/..."}
```

### 3. Login Manual
Di Chrome port 9222 buka `https://siks.kemensos.go.id/data-bnba-dtsen` -> `2x CAPTCHA + OTP Telegram` -> `DTKS -> Data Warga -> Tabel Daftar` `100 rows` `1–100 of 1170`.

### 4. Jalankan Bot
```bash
# Test 3 KK dulu
python main_new.py --test3
# Test 20 halaman 1
python main_new.py --test20
# Full semua (1170, 5000 berapapun) - auto jeda per 100 + captcha
python main_new.py
# Jika mati lampu/error
python main_new.py --resume
```

Output: `output/DATA_WARGA_V2_DDMMYYYY_HHMM_TOTAL.xlsx` (2 sheet: **Data Utama** + **Anggota Keluarga**).

---

## 🪟 Untuk Pengguna Windows (tanpa install Python)

Cukup unduh **1 file** dari halaman [Releases](../../releases):

1. Unduh `SIKSNG_Bot_V3.exe` (versi terbaru), simpan di satu folder (mis. `C:\SIKS-NG\`).
2. Double-click `SIKSNG_Bot_V3.exe`.
3. Bot otomatis membuka Chrome di port 9222 dan langsung menuju halaman SIKS.
   - Jika Chrome belum terpasang, bot memberi pesan yang jelas.
   - Tidak perlu menjalankan `start_chrome.bat` lagi.
4. Di jendela Chrome yang terbuka, **login manual** (2x CAPTCHA + OTP Telegram).
5. Kembali ke jendela bot, tekan **ENTER** — scraping mulai berjalan.

Tidak perlu Python, tidak perlu `pip install`, tidak perlu `venv`.

- `config.yaml` dan `selectors.yaml` otomatis disalin ke samping `.exe` saat
  pertama dijalankan. Jika web SIKS berubah, cukup edit `selectors.yaml` di
  situ — tidak perlu build ulang.
- Sesi login disimpan di profil terpisah
  (`%LOCALAPPDATA%\SIKS-NG\chrome-profile`), jadi tidak mengganggu Chrome
  pribadi Anda dan tidak perlu login ulang setiap kali.
- **Update versi:** unduh `.exe` baru dan timpa yang lama. File `output/`,
  `logs/`, `config.yaml`, dan `selectors.yaml` tetap aman.

Lihat [CHANGELOG.md](CHANGELOG.md) untuk daftar perubahan tiap versi.

---

## 🔄 Jika Web SIKS Berubah Lagi

```bash
python inspector.py
# Tekan ENTER saat di tabel -> cek logs/dialog_sample.html + png
# Edit selectors.yaml -> test python main_new.py --test3 -> PR
```

---

## 🤝 Kontribusi

Baca `CONTRIBUTING.md` `CODE_OF_CONDUCT.md`.

- **Branch:** `main` protected <- `dev` <- `feature/*` `fix/selector-*`
- **Issue:** Label `bug` `selector-update` `enhancement` `windows` - template minta `inspector.py` html/png + `selectors.yaml` versi
- **PR:** `feat:` `fix(selector):` `docs:` - update `selectors.yaml` + `PRD` `CHANGELOG.md` + test `--test3`
- **Rilis:** `git tag v3.5` lalu `git push origin v3.5` -> GitHub Actions build `.exe` otomatis dan lampirkan ke Release

**Windows Build `exe`:** Otomatis lewat GitHub Actions (`.github/workflows/build-release.yml`) di mesin `windows-latest` — **tidak perlu laptop Windows**. Hasil `.exe` (~69 MB) terlampir di GitHub Release. Pengguna cukup unduh dan jalankan (butuh `VC Redist 2015-2022` jika `api-ms-win...dll missing`).

---

## 📄 Lisensi

`MIT` - `LICENSE` DesaAI. Bebas pakai, modifikasi, upload YouTube dengan atribusi.

---

## 📺 Tutorial YouTube

Lihat `TUTORIAL.md` untuk panduan langkah demi langkah, `CHANGELOG.md` untuk riwayat versi, dan `PRD_SIKSNG_BOT_V2.md` untuk detail teknis.

**Siap launching!** `Senin 31 Agustus 2026 08:35`
