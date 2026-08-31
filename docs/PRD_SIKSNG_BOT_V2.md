# PRD - BOT AUTOMATION SCRAPING SIKS-NG V2

**Versi:** 2.2 | **Tanggal:** 30 Agustus 2026 | **Status:** Approved - Update Captcha + Export
**Source Legacy:** `ROBOT_FINAL_V10.py` (254 lines, Selenium attach mode)
**Author:** DesaAI Team | **Platform:** Laptop (Windows/Linux) - Playwright Python
**Changelog V2.2:** + Jeda captcha per halaman, + Total Bantuan card, + Export 1 backup overwrite, + Naming DDMMYYYY_HHMM_TOTAL, + Dialog row-click

---

## 1. Executive Summary

### 1.1 Latar Belakang
`ROBOT_FINAL_V10.py` sudah **usang** karena tampilan web SIKS-NG berubah drastis. Selector seperti `//th[contains(., 'Hubungan Keluarga')]/ancestor::table[1]` (`ROBOT_FINAL_V10.py:116`), `MuiAlert-message` (`ROBOT_FINAL_V10.py:201`), dan `span[aria-label='Lihat Detail']` (`ROBOT_FINAL_V10.py:185`) tidak lagi valid. Bot sering berhenti karena error baru dari web.

### 1.2 Tujuan V2
Membangun bot scraping **resilient, maintainable, data-akurat** yang menggantikan V10 dengan:
- Tetap **manual login** (2x CAPTCHA + OTP Telegram tidak bisa diotomasi)
- **Attach mode** via Chrome Debugging Port `127.0.0.1:9222` (`ROBOT_FINAL_V10.py:155`)
- Migrasi **Selenium → Playwright** untuk stabilitas React/MUI tabs
- Prioritas **Data Real > Speed**: NIK harus `16 digit` tanpa `320729******`, bukan `fast` tapi sensor
- Output dual: `Excel 2 Sheet` (kompatibel V10) + `CSV`
- Resilience: checkpoint resume, retry, screenshot, logging

### 1.3 Prinsip Desain
- **Manual Pre-Bot:** User login + navigasi ke tabel manual, baru `ENTER` start bot (`ROBOT_FINAL_V10.py:161`)
- **Laptop Only:** Tidak deploy VPS (VPS sering stop ketemu error web)
- **Selector Isolation:** Semua XPath/CSS di `selectors.yaml`, bukan hardcode di `.py`
- **No Scheduler:** Karena CAPTCHA/OTP, tidak ada cron otomatis

---

## 2. Stakeholder & User Journey

### 2.1 Stakeholder
- **Operator Desa:** Input & jalanin bot, butuh progress bar & resume jika mati lampu
- **Admin/Data:** Butuh Excel/CSV bersih untuk olah DTKS/Desil
- **Auditor:** Butuh log + screenshot bukti error per NIK

### 2.2 User Journey (SOP)
```
1. Buka Chrome dengan port: google-chrome --remote-debugging-port=9222 --user-data-dir=/tmp/siksng
2. Login SIKS-NG manual (CAPTCHA 1) -> Dashboard -> (CAPTCHA 2 + OTP Telegram)
3. Navigasi ke menu: DTKS -> Data Warga -> Tabel Daftar (semua data)
4. Pastikan tabel `table tbody tr` sudah muncul dengan data
5. Jalankan bot: python main.py (bot auto attach ke 127.0.0.1:9222)
6. Tekan [ENTER] untuk MULAI -> Bot loop pagination + modal detail
7. Monitoring progress di terminal (rich progress bar) + log file
8. Jika error/stop: jalankan lagi dengan --resume (lanjut dari last index)
9. Hasil: DATA_WARGA_V2.xlsx + data_utama.csv + anggota.csv di ./output
```

---

## 3. Scope

### 3.1 In Scope (V2 Must Have)
- [x] Attach ke Chrome existing via CDP `127.0.0.1:9222`
- [x] Scrap **semua data** pagination `while True` (`ROBOT_FINAL_V10.py:169`) sampai `next button disabled` (`ROBOT_FINAL_V10.py:242`)
- [x] Per warga: Klik `Lihat Detail` (`ROBOT_FINAL_V10.py:185`) -> Tunggu loading `memroses/memuat` (`ROBOT_FINAL_V10.py:19`)
- [x] Header: NO KK, NAMA KEPALA KELUARGA, NIK KEPALA KELUARGA, ALAMAT (`ROBOT_FINAL_V10.py:25`), Desil Nasional (`ROBOT_FINAL_V10.py:201`)
- [x] Anggota Keluarga: Tabel `Hubungan Keluarga` (`ROBOT_FINAL_V10.py:116`), 8 kolom `th`, hover NIK unmask (`ROBOT_FINAL_V10.py:134`), validasi `*`
- [x] Bansos: Riwayat Bansos -> PKH, SEMBAKO, BLT KESRA, PBI (`ROBOT_FINAL_V10.py:214`) dengan cek `Tidak Ada Riwayat` (`ROBOT_FINAL_V10.py:58`)
- [x] Close modal `ESC ESC` (`ROBOT_FINAL_V10.py:225`)
- [x] Storage dual: Excel 2 sheet (`ROBOT_FINAL_V10.py:250`) + CSV 2 file
- [x] Checkpoint resume per-row (SQLite + state.json), backup rotasi
- [x] Observability: loguru, screenshot on fail, metrics

### 3.2 Out of Scope (V2)
- [ ] Bypass CAPTCHA/OTP otomatis
- [ ] Auto-login SIKS-NG
- [ ] Write/update data ke SIKS-NG
- [ ] Scheduler cron (tidak relevan karena manual login)
- [ ] Deploy VPS/headless 24 jam
- [ ] Web UI dashboard

### 3.3 Future (V3 - Diskusi Lanjut)
- Filter by Desil/Kecamatan
- Google Sheet sync
- Telegram notifikasi selesai
- Enkripsi NIK at-rest

---

## 4. Functional Requirements

### F1 - Browser Manager (CDP Attach)
- **Legacy:** `opt.add_experimental_option("debuggerAddress", "127.0.0.1:9222")` (`ROBOT_FINAL_V10.py:155`)
- **V2:** Playwright `playwright.chromium.connect_over_cdp("http://127.0.0.1:9222")`
- **Fallback:** Jika CDP gagal, instruksi user buka Chrome dengan port
- **Config:** `chrome_port`, `chrome_user_data_dir` di `config.yaml`

### F2 - Navigator & Pagination (V2.2 Update Captcha)
- **Legacy:** `while True` + `len(rows)` (`ROBOT_FINAL_V10.py:170`), `button[title='Go to next page']` (`ROBOT_FINAL_V10.py:241`), re-query `rows = driver.find_elements` (`ROBOT_FINAL_V10.py:179`) anti-stale
- **V2.1 New UI:** Playwright `locator("table tbody tr").count()` `100 rows` `1–100 of 1170` `button[title='Go to next page']` `aria-label` `MuiTablePagination-root` `Rows per page:100`
- **V2.2 Captcha:** Tiap `100 row` / `1 halaman` butuh captcha matematika pengurangan/penambahan -> bot **jeda manual** `console print "Sudah terexport 100 row di halaman X ... kalau mau lanjut silahkan pindahkan ke halaman berikutnya (selesaikan captcha) kalau sudah tekan [ENTER]"` via `ThreadPoolExecutor input` async, bukan auto `nxt.click()`. Deteksi halaman terakhir: `jumlah_baris < 100` atau `next disabled` -> prompt `Halaman terakhir N row, selesai!` `break`.
- **Config:** `max_pages: null` = semua (1170, 5000 berapapun) sampai `next disabled` atau user `Enter` per halaman

### F3 - Header Parser
- **Legacy:** `ambil_data_header(label)` XPath `//*[contains(text(), label)]/following-sibling::*[1]` (`ROBOT_FINAL_V10.py:27`), Desil `//div[contains(@class, 'MuiAlert-message')]//div[text()='Nasional']/following-sibling::div[1]` (`ROBOT_FINAL_V10.py:201`)
- **V2:** `selectors.yaml` -> `header.no_kk`, `header.nama_kepala`, etc. Playwright `locator(xpath).first().text_content()`, fallback 2 XPath
- **Validation:** `No KK` 16 digit, `NIK` 16 digit, strip()

### F4 - Anggota Keluarga Parser (Kritis - NIK Unmask)
- **Legacy:** Anchor `//th[contains(., 'Hubungan Keluarga')]/ancestor::table[1]` (`ROBOT_FINAL_V10.py:116`), `WebDriverWait 5s` (`ROBOT_FINAL_V10.py:119`), `cols = row.find_elements(By.TAG_NAME, "th")` 8 cols (`ROBOT_FINAL_V10.py:131`), `ActionChains.move_to_element(sel_nik).perform()` + `sleep 0.3` (`ROBOT_FINAL_V10.py:134`)
- **V2 Upgrade:**
  - Playwright `locator("th:has-text('Hubungan Keluarga')").locator("xpath=ancestor::table[1]")`
  - `locator("tbody tr")` -> `locator("th")` / `locator("td")` auto-detect
  - **Hover:** `locator.hover()` + `dispatchEvent('mouseover')` fallback + `sleep 500ms`
  - **Verifikasi:** `assert len(nik)==16 and "***" not in nik`, retry hover 3x jika masih `****`
  - **Data:** NIK Anggota, Nama Anggota, Hubungan Keluarga, Lapangan Usaha, Status Pekerjaan, Status Keaktifan (`ROBOT_FINAL_V10.py:137-143`)
  - **Print:** `print(f"({len(rows)} anggota).. ")` (`ROBOT_FINAL_V10.py:126`) jadi `rich` progress

### F5 - Bansos Parser
- **Legacy:** `klik_tab_by_role(keyword)` cari `[role='tab']` contains keyword (`ROBOT_FINAL_V10.py:39`), `execute_script click` (`ROBOT_FINAL_V10.py:47`), `Tidak Ada Riwayat` -> `-` (`ROBOT_FINAL_V10.py:58`), parse `table tbody tr` cols 2=periode,5=atas_nama,6=nominal,7=status (`ROBOT_FINAL_V10.py:66-72`), PBI khusus loop 5x cek header `NOMINAL/KARTU` (`ROBOT_FINAL_V10.py:86`), skip `No. Kartu` header (`ROBOT_FINAL_V10.py:66`)
- **V2:** Playwright `get_by_role("tab", name=re.compile(keyword, re.I)).click()`, `locator("text=Tidak Ada Riwayat").count()>0`, `locator("table tbody tr")` parse, PBI wait until header stable tanpa `NOMINAL`
- **Output Format:** `[periode] status - Rp nominal (a.n atas_nama)` join ` | ` (`ROBOT_FINAL_V10.py:72`), PBI `[{nama}] Awal: {awal} | Akhir: {akhir}` (`ROBOT_FINAL_V10.py:104`)

### F6 - Modal Control
- **Legacy:** `driver.execute_script click` tombol detail (`ROBOT_FINAL_V10.py:188`), `tunggu_loading_hilang` (`ROBOT_FINAL_V10.py:189`), close `ActionChains ESC ESC` + `sleep 1` (`ROBOT_FINAL_V10.py:225`)
- **V2:** `locator("span[aria-label='Lihat Detail'] button").click()`, `expect(locator("text=memroses").or("text=memuat")).toBeHidden(timeout=15000)`, close `page.keyboard.press("Escape")` 2x

### F7 - Storage (V2.2 Update 1 File + Overwrite Backup)
- **Legacy:** Backup tiap 5 data `Backup_Data_Warga.xlsx` (`ROBOT_FINAL_V10.py:229`), final `DATA_WARGA_V10_2SHEET.xlsx` 2 sheet (`ROBOT_FINAL_V10.py:250`), `pd.ExcelWriter`
- **V2.2:**
  - **Checkpoint:** Tiap sukses row -> `SQLite` + `state.json` (last_page, last_index, total_data_diambil)
  - **Resume:** `python main_new.py --resume` baca state, skip done rows, `hasil_utama` di memory rebuild dari `checkpoint` jika perlu
  - **Backup Overwrite 1 File:** Tiap akhir halaman (`jumlah_baris` rows selesai) `save_output(overwrite_backup=True)` -> `output/DATA_WARGA_V2_backup.xlsx` + `data_utama_backup.csv` + `anggota_backup.csv` (overwrite, bukan banyak file per 10). Crash -> tidak hilang semua, resume dari backup.
  - **Output Final 1 File:** `save_final_with_datetime` -> `./output/DATA_WARGA_V2_DDMMYYYY_HHMM_TOTAL.xlsx` contoh `DATA_WARGA_V2_31082026_2253_1170.xlsx` (DDMMYYYY_HHMM_TOTALROWS) 2 sheet + `data_utama_DDMMYYYY_HHMM_TOTAL.csv` + `anggota_*.csv` (utf-8-sig). Tidak lagi `backup_10/20` banyak file.
  - **V2.1 Card Total Bantuan:** Tambah kolom `Total Bantuan Tahun Ini (Rp)` `Total Sembako (Rp)` `Total PKH (Rp)` string `Rp 1.800.000` dari dialog card `Total Bantuan Tahun Ini` `h4` + `p.css-xalyus`

### F8 - Observability
- **Legacy:** `print` (`ROBOT_FINAL_V10.py:153,172,177`), `Error: {e}` (`ROBOT_FINAL_V10.py:236`)
- **V2:** `loguru` file rotasi `./logs/bot_YYYYMMDD.log`, `rich` progress bar + table metrics (total/sukses/gagal/skip), screenshot `./logs/error_YYYYMMDD_HHMMSS.png` on exception, `except: pass` (`ROBOT_FINAL_V10.py:23`) jadi log warning

### F9 - CLI
- `python main.py --port 9222 --output ./output --resume --max-pages 10 --headless false`
- `python inspector.py` -> dump HTML + screenshot untuk audit selector baru

---

## 5. Non-Functional Requirements

| Aspek | Target | Mitigasi |
|-------|--------|----------|
| **Reliability** | 95% sukses per row dengan retry 3x | `tenacity` retry + `WebDriverWait` auto-wait, bukan `time.sleep` hardcode |
| **Data Accuracy** | NIK 16 digit valid 100% (no `****`) | Hover verifikasi + retry + log warning jika gagal |
| **Speed vs Stealth** | Delay random 0.8-2s per row (prioritas real) | `time.sleep(random.uniform(0.8,2.0))` anti rate-limit, bukan fast 0.3s |
| **Maintainability** | Selector change cukup edit YAML | `selectors.yaml` isolasi, POM pattern, `inspector.py` |
| **Security** | NIK tidak log plaintext | Mask log `320729****xxxx`, file output chmod 600, hapus setelah serah |
| **Compatibility** | Chrome 150+`, Playwright 1.40+` | `playwright install chromium --with-deps` |
| **Laptop Resource** | RAM <500MB, CPU low | Playwright single browser, headless optional, no parallel |

---

## 6. Arsitektur V2

```
config.yaml + selectors.yaml + .env
         |
    [ CLI (argparse) ]
         |
    [ BrowserManager ] --connect_over_cdp--> Chrome :9222 (manual login)
         |
    [ Navigator ] -> Pagination Controller (while True + next check)
         |
    [ DetailScraper ] -> HeaderParser | AnggotaParser (hover) | BansosParser
         |
    [ Validator (Pydantic) ] -> NIK 16 digit check
         |
    [ StateManager (SQLite + state.json) ] <-> [ Storage (Excel 2 sheet + CSV) ]
         |
    [ Logger (loguru) + Screenshot + Rich Progress ]
```

**Stack:**
- Python 3.12, Playwright Python, pandas, openpyxl, xlsxwriter, pydantic, loguru, rich, tenacity, pyyaml

**Struktur Folder:**
```
SIKS-NG/
├── PRD_SIKSNG_BOT_V2.md
├── ROBOT_FINAL_V10.py (legacy)
├── requirements.txt
├── config.yaml
├── selectors.yaml
├── main.py
├── inspector.py
├── src/
│   ├── browser.py
│   ├── navigator.py
│   ├── parsers.py
│   └── storage.py
├── output/
├── logs/
└── venv/
```

---

## 7. Data Model

```python
# Pydantic
class WargaUtama(BaseModel):
    no_urut: int
    no_kk: str  # 16 digit
    nama_kepala: str
    nik_kepala: str  # 16 digit
    alamat: str
    desil: str  # 1-5 / -
    pkh: str  # "[periode] status - Rp nominal (a.n ...)" | "-"
    sembako: str
    blt_kesra: str
    pbi: str  # "[nama] Awal: ... | Akhir: ..." | "-"
    scraped_at: datetime

class Anggota(BaseModel):
    no_kk: str  # FK ke WargaUtama
    nama_kepala_kk: str
    nik_anggota: str  # 16 digit, validated no ****
    nama_anggota: str
    hubungan_keluarga: str
    lapangan_usaha: str
    status_pekerjaan: str
    status_keaktifan: str
```

**Excel Output (2 Sheet):**
- Sheet1 `Data Utama`: columns WargaUtama
- Sheet2 `Anggota Keluarga`: columns Anggota

**CSV Output:**
- `data_utama.csv`, `anggota.csv` (utf-8-sig, comma)

---

## 8. Risiko & Mitigasi Perubahan Masa Depan

| # | Risiko | Dampak V10 | Mitigasi V2 (Terstruktur) |
|---|--------|------------|---------------------------|
| R1 | **HTML berubah drastis** (sudah terjadi) | `SKIP (Tab Tdk Ketemu)` (`ROBOT_FINAL_V10.py:56`), `ERROR: Tabel Macet` (`ROBOT_FINAL_V10.py:94`) | `selectors.yaml` + `inspector.py` dump HTML/screenshot. Update YAML tanpa code. Versioning selector `v2.1` |
| R2 | Loading text `memroses/memuat` berubah | `tunggu_loading_hilang` (`ROBOT_FINAL_V10.py:19`) gagal, data kosong | Selector loading di YAML array `["memroses","memuat","loading"]`, timeout fallback 15s |
| R3 | NIK hover tidak unmask (****) | Data `320729******` tidak real | Validasi `***` + retry 3x hover + JS `mouseover` + warning log + flag `nik_valid=false` di CSV |
| R4 | Tab Bansos nama berubah (PKH->Program Keluarga Harapan) | `klik_tab_by_role` (`ROBOT_FINAL_V10.py:36`) fail | Keyword array di YAML `pkh: ["PKH","KELUARGA HARAPAN"]`, regex case-insensitive |
| R5 | Pagination button selector berubah | `while True` infinite, tidak next page (`ROBOT_FINAL_V10.py:241`) | Multi-strategy: `title='Go to next page'`, `aria-label`, `text='Next'`, `get_by_role` |
| R6 | Tabel Anggota kolom `th` -> `td` | `cols = find_elements(By.TAG_NAME, "th")` (`ROBOT_FINAL_V10.py:131`) kosong | Auto-detect: coba `th` jika 0 coba `td`, log warning |
| R7 | Chrome update break CDP | `debuggerAddress` (`ROBOT_FINAL_V10.py:155`) fail | `playwright install` pin, test pre-run `connect_over_cdp`, instruksi update |
| R8 | Web rate-limit / block | Bot stop, IP block | Delay random 0.8-2s, single thread, laptop only, no parallel |
| R9 | Session expired tengah jalan | Modal tidak buka | Deteksi `redirect to login` -> pause & instruksi re-login manual -> resume |
| R10 | Legalitas NIK | Bocor PII | Mask log, chmod 600, README disclaimer, hapus file setelah serah |

---

## 9. Acceptance Criteria (Definition of Done)

- [ ] `python inspector.py` berhasil dump HTML tabel baru & screenshot di `./logs/inspect.png`
- [ ] `selectors.yaml` terisi selector baru valid (terverifikasi via inspector)
- [ ] Scrap 5 data test: NIK 16 digit tanpa `*`, Bansos terparse `|`, Desil terambil
- [ ] Scrap 1 halaman full (10-20 data) tanpa crash, progress bar jalan
- [ ] Resume test: kill di data 7, `python main.py --resume` lanjut dari 8
- [ ] Output: `DATA_WARGA_V2_*.xlsx` 2 sheet + `*.csv` terbaca benar di Excel
- [ ] Log file ada, screenshot error ada jika ada fail row
- [ ] SOP Chrome port terdokumentasi & tested di laptop

---

## 10. SOP Chrome Debugging Port (Untuk Login Manual)

**Script V10 memakai Chrome Port** (`ROBOT_FINAL_V10.py:155`):
```python
opt.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
```

**V2 juga pakai Port (Playwright CDP):**
```python
browser = playwright.chromium.connect_over_cdp("http://127.0.0.1:9222")
```

**Cara Buka Chrome Port (Pilih salah satu):**

**Linux (env ini):**
```bash
# Tutup Chrome dulu
pkill chrome
# Buka dengan port
google-chrome --remote-debugging-port=9222 --user-data-dir=/tmp/siksng --no-first-run --no-default-browser-check &
# Verifikasi
curl http://127.0.0.1:9222/json/version
```

**Windows (laptop Anda):**
```bat
# Tutup Chrome dulu via Task Manager
# Buka CMD
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="%TEMP%\siksng"
# Atau buat shortcut dengan target tambah --remote-debugging-port=9222
```

**Verifikasi Port Aktif:**
- Buka `http://127.0.0.1:9222/json` di browser -> JSON list tabs jika OK
- Bot akan `connect_over_cdp` tanpa buka browser baru

**Alternatif Jika Tidak Mau Port:**
- Bot bisa launch Chrome biasa `playwright.chromium.launch(headless=False)` tapi **harus login CAPTCHA/OTP tiap run** (tidak disarankan). Port mode lebih stabil karena login sekali, bot attach.

---

## 11. Timeline & Next Step (Diskusikan Lanjut)

| Fase | Task | Estimasi |
|------|------|----------|
| Fase 0 | Setup env `pip+venv+playwright` | 1 hari |
| Fase 1 | `inspector.py` + audit selector baru (butuh Anda login & dump HTML) | 1-2 hari |
| Fase 2 | `BrowserManager` + `Navigator` + `HeaderParser` | 2 hari |
| Fase 3 | `AnggotaParser` hover fix + `BansosParser` | 2 hari |
| Fase 4 | `Storage` Excel+CSV + `StateManager` resume | 1 hari |
| Fase 5 | Testing 5 & full page + logging | 1 hari |

**Next Step Sekarang:**
1. PRD ini di-approve (done)
2. Setup alat (pip+playwright) di laptop/env
3. Anda buka Chrome port & login SIKS-NG, saya jalankan `inspector.py` untuk mapping selector baru

---

## 12. Perubahan Kedepan - Cara Update Terstruktur (V2.2 Pembaruan)

**Log Pembaruan V2.2 (30 Agustus 2026):**
1. **UI Baru Dialog Row-Click:** `span[aria-label='Lihat Detail'] button` -> `table tbody tr` click, `MuiDialog-root` `40K html` `YAYAT HIDAYAT` `No KK` hover `3207290801950001` `Desil 1` `PBI JKN AGUSTUS 2026` DataGrid `P` `3207290801950001` `PeopleAltOutlined`.
2. **Captcha Pagination:** Tiap `100 rows` `1 halaman` muncul captcha matematika -> ganti `auto nxt.click()` jadi jeda `input "Sudah terexport 100 row ... pindahkan ... tekan ENTER"` + deteksi `jumlah_baris <100` halaman terakhir.
3. **Card Total Bantuan:** Tambah grid `Total Bantuan Tahun Ini Rp 0` `Sembako Rp 0` `PKH Rp 0` `h4` + `p.css-xalyus` simpan string `Rp 1.800.000`.
4. **Export 1 File:** `backup_every 10` banyak file -> `overwrite 1 backup` `DATA_WARGA_V2_backup.xlsx` tiap halaman + final `DATA_WARGA_V2_DDMMYYYY_HHMM_TOTAL.xlsx`.
5. **Test:** `main_new.py --test20` `20 rows` `42 anggota` `Rp` OK, `--test3` OK.

**SOP Update Saat Error Baru:**
1. Jalankan `inspector.py` / `python -m playwright` dump `dialog.html` `png` -> update `selectors.yaml` `header` `anggota` `bansos` `loading` tanpa ubah code.
2. Test 5 data `python main_new.py --test3` verifikasi `NIK` `16 digit` `Desil` `Bansos` `Total Bantuan`.
3. Bump `PRD_SIKSNG_BOT_V2.md` versi `2.x` + `CHANGELOG.md` + `git tag`.
4. Log error baru di `## 8 Risiko` `R11 Captcha Math`, `R12 Total Bantuan Card`, `R13 Pagination 5000`.

**Next:** `TUTORIAL.md` + `.exe` Windows `pyinstaller` besok.

---

**Approved:** Operator Desa | **Next:** TUTORIAL + Launching Full 1170/5000
