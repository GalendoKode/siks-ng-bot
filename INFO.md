# INFO - SIKS-NG Bot

## Deskripsi Proyek

Bot otomatis scraping data kemasyarakatan dari website **SIKS-NG** (Sistem Informasi Kesejahteraan Sosial Next Generation) milik Kemensos RI — `https://siks.kemensos.go.id`. **V3.3** punya 3 opsi scraping via menu (`[1]` Data Warga: seluruh KK + Anggota + Bantuan; `[2]` Verifikasi Komitmen PKH: `bnba-pendamping-verifikasi-komitmen` 243 row; `[3]` Riwayat Bansos: `data-bnba-dtsen` per-program) secara otomatis via Chrome DevTools Protocol (CDP).

---

## Teknologi yang Digunakan

### 1. Python 3.12.3
- **Bahasa pemrograman utama** seluruh bot
- Digunakan untuk: logika scraping, parsing data, manipulasi Excel, checkpoint/resume, logika pagination
- Python tidak perlu di-install pengikut jika pakai `dist\SIKSNG_Bot_V3.exe` (exe bundle)

### 2. Playwright 1.62.0
- **Library browser automation utama** (menggantikan Selenium V10 legacy)
- Fungsi:
  - **`connect_over_cdp`**: Menghubungkan bot ke instance Chrome yang sudah berjalan di port 9222 (Chrome DevTools Protocol)
  - **`page.locator()`**: Menemukan elemen HTML di halaman web (table row, dialog, tombol)
  - **`row.click()`**: Mengklik baris tabel untuk membuka detail KK
  - **`page.keyboard.press("Escape")`**: Menutup dialog yang terbuka
  - **`page.hover()`**: Meng-hover NIK untuk mengungkap nilai penuh (unmask `32**************` → `32**************`)
  - **`page.mouse.wheel()` / scroll**: `scroll_datagrid_kumpulkan_rows()` memindai DataGrid virtual-scroll **vertikal + horizontal penuh** lalu menggabungkan baris unik (Opsi 2)
  - **`wait_loading_hidden()`**: Menunggu loading indicator hilang sebelum klik
- Keunggulan vs Selenium:
  - Mendukung **asyncio** (non-blocking, lebih cepat)
  - Lebih stabil dengan **auto-wait** (tidak perlu `time.sleep` manual)
  - **Retry mechanism** bawaan (`tenacity`)
  - Mendukung **CDP directly** (bukan WebDriver)

### 3. Google Chrome 150.0.7871.124
- **Browser yang digunakan** untuk connect ke SIKS-NG
- Chrome berjalan dengan flag `--remote-debugging-port=9222` agar Playwright bisa connect via CDP
- Chrome bukan headless — jendela Chrome terlihat normal di desktop (DISPLAY=:0)
- User data dir: `/tmp/siksng` (Linux) atau `%TEMP%\siksng` (Windows)
- **CATATAN**: Chrome harus sudah login ke `https://siks.kemensos.go.id` sebelum bot jalan (CAPTCHA + OTP Telegram tetap manual, tidak bisa diotomasi)

### 4. Chrome DevTools Protocol (CDP) — Port 9222
- **Protokol komunikasi** antara Playwright dan Chrome
- Bot tidak mengontrol browser dari dalam, tapi **menyambung ke Chrome yang sudah berjalan** via `http://127.0.0.1:9222`
- Keuntungan:
  - Tidak perlu browser binary di dalam eksekusi
  - Login CAPTCHA/OTP tetap bisa dilakukan manual di jendela Chrome
  - Multi-tab support
- `start_chrome.sh` / `start_chrome.bat` membuka Chrome dengan port ini
- `BrowserManager.connect()` di `src/browser.py` menangani koneksi CDP

### 5. PyInstaller
- **Tool pembuat `.exe`** dari script Python
- Menjadi `dist\SIKSNG_Bot_V3.exe` (~80MB, `--onefile`)
- Bundle: `main_new.py` + `src/` + `playwright` + semua dependencies ke 1 file
- `--add-data "config.yaml;."` + `--add-data "selectors.yaml;."` + `--add-data "src;src"` → eksternal, bisa diedit tanpa rebuild
- **Catatan**: PyInstaller bundle **tidak** termasuk Chromium browser — browser diinstal via `playwright install chromium` terpisah

### 6. pandas 3.0.5 + openpyxl 3.1.5 + xlsxwriter 3.2.9
- **Pustaka manipulasi data Excel**
- `pandas`: Menyusun DataFrame dari hasil scrape (2 sheet: Data Utama + Anggota Keluarga)
- `openpyxl`: Engine baca/tulis `.xlsx`
- `xlsxwriter`: Engine penulisan Excel dengan formatting (digunakan oleh `pd.ExcelWriter`)
- Output Opsi 1: `output/DATA_WARGA_V2_DDMMYYYY_HHMM_TOTAL.xlsx` (2 sheet)
  - Sheet 1: `Data Utama` (No KK, Nama, NIK, Alamat, Desil, Total Bantuan Tahun Ini Rp, Total Sembako Rp, Total PKH Rp, Bansos)
  - Sheet 2: `Anggota Keluarga` (No KK, Nama Kepala KK, NIK Anggota, Nama Anggota, Hubungan, Pekerjaan, Status)
- Output Opsi 2: `output/DATA_VERKOM_DDMMYYYY_HHMM_TOTAL.xlsx` (2 sheet)
  - Sheet 1: `Data Pengurus` (No Urut, NIK Pengurus, No KK, Nama, Kelurahan, Alamat, RT, RW, Status Verifikasi, Status Komitmen, Periode Bansos)
  - Sheet 2: `Daftar Komponen PKH` (No KK, Nama Pengurus, NIK Penerima, Nama Penerima, Komponen, Bulan Ke-1/2/3, Status, Detail Heading/1/2, Status Komitmen, Tanggal Kegiatan, Catatan Laporan)

### 7. numpy 2.5.2
- **Library komputasi numerik** (dependency pandas)
- Mendukung operasi array dan mathematical operations di balik pandas

### 8. pydantic 2.13.5
- **Library validasi data** (dependency playwright)
- Validasi tipe data dan konfigurasi di dalam stack Playwright
- Memastikan parameter yang diterima sesuai tipe

### 9. loguru 0.7.3
- **Library logging** canggih
- File: `logs/bot_YYYYMMDD.log` (rotasi 10 MB per file)
- Level: INFO (jalannya bot), ERROR (gagal klik row, timeout, browser closed)
- Format: timestamp | level | module:function:line - pesan error detail

### 10. rich 15.0.0
- **Library output terminal berwarna dan formatting**
- `console.print("[bold green]SELESAI!...[/bold green]")` → teks hijau tebal
- `console.print(f"[bold red]Skip row {i}[/bold red]")` → teks merah tebal
- `console.print(pd.DataFrame(...).to_string())` → preview tabel di terminal
- `console.print("[TEST20 selesai]...")` → indikasi mode test
- Membuat terminal output lebih mudah dibaca dibanding `print` biasa

### 11. tenacity 9.1.4
- **Library retry/decorator** (dependency playwright)
- Otomatis retry operasi Playwright yang gagal (timeout, connection error)
- Mengurangi kegagalan karena jaringan tidak stabil atau loading lambat

### 12. pyyaml 6.0.3
- **Library parsing YAML** (configuration file)
- Membaca `config.yaml` dan `selectors.yaml` ke dalam dict Python
- `yaml.safe_load(f)` → parsing aman tanpa eksekusi kode sembarang

### 13. pyee 13.0.1 + greenlet 3.5.5
- **Library async event emitters** (dependency playwright)
- Mendukung event-driven architecture di dalam Playwright
- `greenlet`: Micro-threading untuk asyncio (co-routine scheduling)
- `pyee`: Event emitter yang kompatibel dengan asyncio loop

### 14. sqlite3 (builtin Python)
- **Database checkpoint** (built-in Python, tanpa install tambahan)
- File: `output/checkpoint.db`
- Tabel: `checkpoint (id, page, row_idx, total, at)`
- Fungsi: `save_checkpoint()`, `load_checkpoint()` — untuk resume jika bot mati
- `state.json` (JSON) sebagai checkpoint utama + `checkpoint.db` sebagai backup SQLite

### 15. YAML (Configuration)
- **Format konfigurasi** terpusat: `config.yaml`, `selectors.yaml`
- `config.yaml`:
  ```yaml
  chrome.port: 9222, cdp_url, user_data_dir
  bot.delay_min, delay_max, retry_attempts, timeout_loading, timeout_selector
  scrape.max_pages: null (semua halaman), output_dir, logs_dir, backup_every
  komitmen.datagrid.scroller/row/pagination/next_page_btn; komponen.dialog/table/detail_btn_in_bulan/komponen_yang_dimodal; laporan.batal_btn/simpan_btn
  storage.excel_filename, excel_sheets, komitmen_filename, state_file, db_file
  ```
- `selectors.yaml`:
  ```yaml
  loading.xpaths (loading indicators)
  table.row_selector, click_mode, next_button_selectors, detail_dialog_selector
  header.dialog_selector, desil.xpaths, total_bantuan selectors
  anggota.dialog_selector, row_selector, col_tag, hover_delay_ms
  bansos.tab_role, tab_keywords
  verifikasi_komitmen.datagrid.scroller/row/cell/detail_btn/verified_icon_index/next_page_btn; komponen.col_nik..col_status; laporan.batal_btn
  modal.close_keys, close_delay_ms
  ```
- **Keuntungan**: Jika web SIKS berubah, update `selectors.yaml` saja tanpa ubah kode Python

---

## Arsitektur Sistem

```
main_new.py (entry point - dispatcher menu [1] Data Warga / [2] Verifikasi Komitmen / [3] Riwayat Bansos / [0] Keluar)
├── config.yaml / selectors.yaml (konfigurasi)
├── src/
│   ├── browser.py        → BrowserManager (connect_over_cdp ke Chrome 9222)
│   ├── dialog.py         → tutup_semua_dialog, klik_dan_tunggu_modal, scroll_datagrid_kumpulkan_rows, info_pagination_datagrid, unmask_cell/unmask_text_element, first_row_id, klik_next_page
│   ├── scraper_warga.py  → Opsi 1 (Data Warga: header + anggota + bansos, jeda captcha per 100)
│   ├── scraper_komitmen.py → Opsi 2 (Verifikasi Komitmen: DataGrid scroll penuh, modal komponen, laporan SEKOLAH/LANSIA, auto next page)
│   ├── parsers_riwayat.py → Opsi 3 (dialog riwayat: reset scroll atas, alert error server auto-dismiss + retry tab, tutup dialog X/button)
│   ├── scraper_riwayat.py → Opsi 3 (Riwayat Bansos: buka d0 header -> d1 8 tab per program)
│   ├── parsers_v2.py     → ambil_data_header_new(), ambil_anggota_keluarga_new(), ambil_bansos_dialog(), wait_loading_hidden()
│   └── storage.py        → save_output(), save_checkpoint(), load_checkpoint(), save_final_with_datetime(), save_komitmen(), save_final_komitmen(), save_riwayat(), save_final_riwayat()
├── logs/                 → bot_YYYYMMDD.log, error_click_*.png
├── output/               → DATA_WARGA_V2_*.xlsx, DATA_VERKOM_*.xlsx, DATA_RIWAYAT_*.xlsx, *_backup.xlsx, checkpoint.db, state.json, state_riwayat.json
└── venv/                 → Python environment (requirements.txt)
```

---

## Alur Kerja Bot

1. **Start**: `main_new.py` → menu `[1]` Data Warga / `[2]` Verifikasi Komitmen / `[3]` Riwayat Bansos / `[0]` Keluar (`--opsi1`/`--opsi2`/`--opsi3`/`--test3`/`--test20` bypass menu)
2. **Input**: Pengguna tekan `[ENTER]` untuk memulai (kecuali mode test)
3. **Opsi 1 - Data Warga**:
   - Baca `table tbody tr` → jumlah baris per halaman; untuk setiap baris: tutup dialog, klik row → dialog detail, `ambil_data_header_new()`, `ambil_anggota_keluarga_new()` (hover NIK unmask), `ambil_bansos_dialog()`, tutup dialog, `save_checkpoint()`
   - Jika halaman terakhir (`jumlah_baris < 100`): selesai; jika tidak: prompt pindah halaman + captcha → `ENTER`
4. **Opsi 2 - Verifikasi Komitmen**:
   - `scroll_datagrid_kumpulkan_rows()` → kumpulkan 10 baris (scroll vertikal + horizontal penuh)
   - Tiap baris: unmask NIK/NoKK (hover) + 11 kolom (termasuk `STATUS VERIFIKASI`/`STATUS KOMITMEN`/`PERIODE BANSOS` di kanan)
   - Klik ikon detail → modal `Daftar Komponen PKH No KK` → komponen `SEKOLAH`/`LANSIA` → buka `Form Upload Laporan` (Bulan Ke-1) → baca Data Sekolah/kelas + Status + Tanggal + Catatan → **Batal**
   - Auto next page: `klik_next_page` (fallback JS click) → verifikasi footer & `first_row_id` benar-benar berpindah → halaman berpindah tanpa captcha
5. **Opsi 3 - Riwayat Bansos** (`data-bnba-dtsen`):
   - Klik row → dialog `Informasi Keluarga` (d0) → baca header (NIK/NoKK unmask hover, Desil, Total Bantuan/Sembako/PKH) di posisi TOP (dialog virtualized, scroll di-reset atas dulu)
   - Scroll d0 ke `Program Bansos Aktif` → klik `Lihat Riwayat Bansos` → dialog `Riwayat Bansos` (d1) 8 tab: `PKH, SEMBAKO, PBI, YAPI, BLTS KESRA, ATENSI, PPSE, RST`
   - Tiap tab: klik tab → baca tabel (kolom runtime union); alert error server (`Terjadi kesalahan ... Silakan coba`) di-dismiss otomatis + retry tab; tab kosong (`Tidak Ada Riwayat Penerimaan Bansos.`) = 0 program
   - Tutup d1/d0 via tombol X/`Tutup` (bukan Escape) tiap baris; pagination manual (captcha + ENTER) seperti Opsi 1
6. **Final**: file `DATA_WARGA_V2_*`, `DATA_VERKOM_*`, atau `DATA_RIWAYAT_*` via `save_final_*` + `input("Tekan ENTER untuk keluar")`

---

## Teknologi yang Tidak Dipakai (Legacy)

| Teknologi | Status | Catatan |
|-----------|--------|---------|
| **Selenium** | **Tidak dipakai** | `legacy/ROBOT_FINAL_V10.py` dan `legacy/main.py` — V10 legacy, obsolete |
| **WebDriver** | **Tidak dipakai** | Selenium WebDriver digantikan Playwright CDP |
| **Requests/BeautifulSoup** | **Tidak dipakai** | Tidak ada scraping HTTP langsung, semua via browser automation |
| **Flask/FastAPI** | **Tidak dipakai** | Tidak ada web server, bot CLI |

---

## Struktur File Proyek

```
SIKS-NG/                          # Root (Linux/dev)
├── main_new.py                   # Entry point utama
├── config.yaml                   # Konfigurasi bot
├── selectors.yaml                # Selector CSS/XPath terpusat
├── requirements.txt              # Daftar Python package
├── README.md, README_LAUNCHING.md, README_WINDOWS.md, TUTORIAL.md, PRD_SIKSNG_BOT_V2.md
├── src/                          # Source modules
│   ├── __init__.py
│   ├── browser.py                # BrowserManager (CDP connect)
│   ├── dialog.py                 # Helper dialog/DataGrid/unmask/pagination (V3.1)
│   ├── scraper_warga.py          # Opsi 1 Data Warga (V3.1)
│   ├── scraper_komitmen.py       # Opsi 2 Verifikasi Komitmen (V3.1)
│   ├── parsers_riwayat.py        # Opsi 3 Riwayat Bansos: dialog detail + 8 tab program (V3.2)
│   ├── scraper_riwayat.py        # Opsi 3 Riwayat Bansos (V3.2)
│   ├── parsers_v2.py             # Parser dialog row-click
│   └── storage.py                # Excel/CSV/checkpoint (+ save_komitmen)
├── scripts/                      # Helper build
│   ├── BUILD_EXE.bat             # Build .exe Windows
│   ├── start_chrome.bat          # Helper Chrome Windows
│   └── start_chrome.sh           # Helper Chrome Linux
├── windows/                      # Windows distribution copy
│   ├── main_new.py
│   ├── src/                      # browser.py, parsers_v2.py, storage.py
│   ├── BUILD_EXE.bat, RUN_WINDOWS.bat, start_chrome.bat
│   ├── config.yaml, selectors.yaml, requirements.txt
│   └── output/, logs/            # Hasil scrape
├── legacy/                       # File legacy (Selenium V10)
│   ├── ROBOT_FINAL_V10.py
│   └── main.py
├── output/                       # Hasil Excel/CSV/checkpoint
├── logs/                         # Bot log + error screenshots
├── inspector.py                  # Audit selector
├── .github/                      # CI/CD GitHub Actions
│   └── workflows/ci.yml
└── venv/                         # Python virtual environment
```

---

## Distribusi

### Linux/Dev
- `venv/bin/python main_new.py` (via terminal)
- `bash start_chrome.sh` (buka Chrome port 9222)

### Windows (Pengikut)
- **Exe**: `dist\SIKSNG_Bot_V3.exe` (PyInstaller `--onefile`) + `start_chrome.bat` + `config.yaml` + `selectors.yaml`
- **RUN_WINDOWS.bat**: venv + `python main_new.py` (tanpa exe)
- ZIP: `SIKSNG_Bot_Windows_Matang.zip` (~90MB dengan exe, ~5MB tanpa exe)

---

## Referensi

- **Proyek**: `https://github.com/GalendoKode/siks-ng-bot`
- **Playwright docs**: `https://playwright.dev/python/`
- **Chrome CDP**: `http://127.0.0.1:9222/json/version`
- **SIKS-NG website**: `https://siks.kemensos.go.id`
- **Target halaman Opsi 1**: `/data-bnba-dtsen` → DTKS → Data Warga → Tabel Daftar
- **Target halaman Opsi 2**: `/pkh/bnba-pendamping-verifikasi-komitmen` → tabel verifikasi komitmen

---

## Versi

- **V3.3** (30 November 2026): Perbaikan stabilitas & distribusi Windows. (1) Timeout loading 15 detik per KK hilang — selector `contains(text(),'loading')` false-positive ke ikon `downloading` yang selalu ada di halaman; diganti `Sedang memuat`, terukur 15.000 ms → 20–70 ms per KK. (2) Crash export Excel (`KeyError: 'csv_utama'`) diperbaiki — sisa baris CSV yang terlewat saat commit `212f9a7`. (3) `main_new.py` bootstrap path: `.exe` bisa dijalankan dari folder mana pun, membuat `logs/` + `output/`, dan menyalin `config.yaml` + `selectors.yaml` ke samping `.exe` sekali agar bisa diedit tanpa build ulang. (4) Build `.exe` otomatis via GitHub Actions di `windows-latest` saat push tag `v*`; hasilnya dilampirkan ke GitHub Release. (5) Bersihkan PII (NIK + nama warga) dari dokumentasi sehingga CI lulus; CI dipindah ke Python 3.12.
- **V3.2** (27 September 2026): Opsi baru `[3]` Riwayat Bansos (`/data-bnba-dtsen`) — klik baris KK → dialog "Informasi Keluarga" → "Lihat Riwayat Bansos" → 8 tab program (PKH, SEMBAKO, PBI, YAPI, BLTS KESRA, ATENSI, PPSE, RST). Output `DATA_RIWAYAT_*.xlsx` 2 sheet ("Data Utama" 1 baris/KK + "Riwayat Bansos" 1 baris per program). Tahan dialog virtualized (reset scroll ke atas), mengganti banyak tab dengan auto-dismiss alert "Terjadi kesalahan pada server" + retry, dan penutupan dialog via tombol X/button. Flag: `--opsi3`/`--riwayat`, `--test3`, `--test20`, `--resume` (checkpoint `state_riwayat.json`)
- **V3.1** (5 September 2026): Menu opsi `[1]` Data Warga / `[2]` Verifikasi Komitmen PKH / `[0]` Keluar; Opsi 2 (DataGrid scroll vertikal+horizontal penuh, unmask NIK/NoKK hover, modal komponen + laporan SEKOLAH/LANSIA via Batal, auto next page tanpa captcha dengan verifikasi halaman); modul baru `dialog.py`, `scraper_warga.py`, `scraper_komitmen.py`; output `DATA_VERKOM_*.xlsx` (2 sheet)
- **V2.2** (31 Agustus 2026): Dialog row-click (`MuiDialog-root`), hover NIK 16 digit, Total Bantuan Tahun Ini Rp card, jeda captcha per 100 row + halaman terakhir auto selesai, export 1 file `DDMMYYYY_HHMM_TOTAL.xlsx`, 1 backup overwrite, `Skip row` dialog interceptor, `input()` pause di akhir
- **V2.1** (30 Agustus 2026): Dialog row-click, row click mode
- **V1.0**: Legacy Selenium (`ROBOT_FINAL_V10.py`) — obsolete
