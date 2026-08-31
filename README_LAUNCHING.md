# Launching Checklist - SIKS-NG Bot V2.2

**File utama:** `main_new.py` -> auto scrape semua rows (1170, 5000, berapapun) tanpa `--test` flag.
- `config.yaml` `max_pages: null` = semua halaman, `backup_every: 10` (overwrite 1 file)
- `main_new.py` tanpa flag: `max_i = jumlah_baris` (100/halaman) loop pagination `Go to next page` sampai disabled
- **V2.2:** Jeda captcha per 100 row (`Sudah terexport 100 row ... pindahkan ... ENTER`) + halaman terakhir `<100` otomatis selesai

**Test:** `main_new.py --test20` hanya halaman 1, `main_new.py --test3` 3 KK, `main_new.py --resume` lanjut dari `state.json`.

**Hasil:** `output/DATA_WARGA_V2_DDMMYYYY_HHMM_1170.xlsx` (2 sheet: Data Utama + Anggota) + `data_utama_*.csv` `anggota_*.csv` + `DATA_WARGA_V2_backup.xlsx` (1 file overwrite per halaman). `Total Bantuan Tahun Ini (Rp)` string + hover NIK 16 digit.

---

## Cara Pakai (Linux / Server)
1. Pastikan `venv` ada: `python3 -m venv venv` + `pip install -r requirements.txt`
2. Buka Chrome port 9222: `bash /home/kaper/DesaAI/SIKS-NG/start_chrome.sh` -> `curl http://127.0.0.1:9222/json/version` (harus `{"Browser":"Chrome/150..."}`)
3. Di Chrome port 9222 login `https://siks.kemensos.go.id/data-bnba-dtsen` (2x CAPTCHA + OTP Telegram) -> `DTKS -> Data Warga -> Tabel Daftar` (100 rows `1-100 of 1170`)
4. `venv/bin/python main_new.py` -> tekan `[ENTER]` -> bot jalan, jeda captcha per 100 row -> `ENTER` sampai halaman terakhir
5. Hasil: `output/DATA_WARGA_V2_*.xlsx` (2 sheet) + CSV (`Rp` string Total Bantuan)

---

## Step Build (untuk Creator / Anda)
- `BUILD_EXE.bat` double-click di Windows ~10 menit -> `dist\SIKSNG_Bot_V2.exe` `~80MB` (otomatis `playwright install chromium`)
- ZIP ulang `windows\` + `dist\` -> upload Drive `SIKSNG_Bot_Windows_Matang.zip` `~90MB`
- `BUILD_EXE.bat` hanya men-bundle kode Python + `src/` + `config.yaml`/`selectors.yaml` (bukan browser binary)

---

## Troubleshooting
| Masalah | Solusi |
|---------|--------|
| `ECONNREFUSED 127.0.0.1:9222` | Chrome belum `start_chrome.sh` -> `bash start_chrome.sh` |
| `playwright install chromium timeout` | Ulangi `venv/bin/playwright install chromium` manual (internet stabil) |
| `api-ms-win-core-path-l1-1-0.dll missing` | Install `VC_redist.x64.exe` https://aka.ms/vs/17/release/vc_redist.x64.exe |
| Dialog count 0 | Belum login ke tabel `data-bnba-dtsen` |
| NIK masih `****` | Cek `logs/dialog_sample.png` |

**Next:** Upload `SIKSNG_Bot_Windows_V2.2_31082026.zip` / `SIKSNG_Bot_Windows_Matang.zip` ke YouTube + link.
