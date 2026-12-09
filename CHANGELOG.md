# Changelog

Semua perubahan penting pada proyek ini dicatat di sini.
Format tanggal: `YYYY-MM-DD`.

## [v3.5] - 2026-12-09

### Diperbaiki
- **Desil kembali terisi (sebelumnya selalu `-`).** Web SIKS-NG (versi 22.0.0)
  memindahkan desil ke kartu **"Desil Nasional"** dengan angka di `<p>` **sebelum**
  label, bukan `<h4>` sesudah label. Selector lama
  `//*[contains(text(),'NASIONAL')]/following::h4[1]` tidak menemukan apa pun.
  Selector baru berbasis label, dan nilainya divalidasi angka **1–10** supaya tidak
  tertukar dengan kartu **"Potensi Desil"** (`1-5` / `6-10`) yang persis di sebelahnya.
- **Header KK dibaca berbasis label, bukan urutan `p`.** `ambil_data_header_new`
  sebelumnya mengambil `p` ke-0…8, sehingga setiap penambahan kartu menggeser semua
  field. Kini nilai diambil dari `<span>` label + `<p>` sibling: Kepala Keluarga,
  No. Kartu Keluarga, Provinsi, Kab/Kota, Kecamatan, Kelurahan, Alamat, RT/RW.
- **Catatan penting soal teks label:** di DOM mentah label berbentuk Title Case
  (`Desil Nasional`, `Kepala Keluarga`), sedangkan di layar tampil uppercase karena
  CSS `text-transform`. XPath yang ditulis uppercase akan gagal.
- **Format kolom `Bansos` dirapikan.** Tidak lagi `Rp Rp 84.000` (nilai grid sudah
  memuat `Rp`) dan tidak lagi menampilkan `[]` untuk baris PBI yang tanpa periode.

### Ditambahkan
- Kolom **Potensi Desil** (rentang, mis. `1-5` / `6-10`).
- Kolom **Status Perlinsos** (`Sudah Pendaftaran` / `Belum Pendaftaran`).
- Kolom **Total PBI** (melengkapi Total Sembako & Total PKH).
- Ketiga kolom ikut tertulis di sheet Excel Opsi 1.

### Catatan
- Opsi 3 (Riwayat Bansos) memakai fungsi header yang sama, sehingga perbaikan
  pembacaan header/desil ikut berlaku di sana.

## [v3.4] - 2026-11-30

### Ditambahkan
- **Auto-launch Chrome.** Bot kini membuka Chrome sendiri dengan port debug 9222
  bila belum terbuka, lalu langsung menuju halaman SIKS yang relevan. Pengguna
  Windows cukup mengunduh **satu file** `.exe` dan double-click — tidak perlu
  lagi menyiapkan `start_chrome.bat` secara terpisah.
  - Mencari `chrome.exe` di lokasi standar (Windows: `Program Files`,
    `Program Files (x86)`, `LocalAppData`; Linux: `google-chrome`/`chromium`;
    macOS: `/Applications`).
  - Memakai profil terpisah (`%LOCALAPPDATA%\SIKS-NG\chrome-profile`) sehingga
    Chrome pribadi pengguna tidak tertutup dan tidak terpengaruh.
  - Menunggu port debug siap maksimal ~20 detik sebelum menyerah.
  - Menampilkan instruksi login yang jelas di jendela bot.
- **Pesan error yang bisa ditindaklanjuti.** Bila Chrome tidak terpasang atau
  port debug gagal dibuka, bot menampilkan langkah perbaikan alih-alih
  `ECONNREFUSED` mentah dari Playwright.
- **Retry koneksi CDP** (3 kali) sebelum menyerah, dengan pesan penyebab error.
- **Peringatan login** sebelum scraping dimulai di ketiga opsi (1/2/3).

### Diubah
- `chrome.user_data_dir` di `config.yaml` kini `null` (dibuat otomatis sesuai
  OS). Sebelumnya berisi `/tmp/siksng` yang hardcoded Linux dan tidak pernah
  dipakai kode.
- `disconnect()` tidak lagi menutup Chrome, supaya sesi login (cookie) tetap
  tersimpan untuk pemakaian berikutnya.

### Catatan rilis
- Pengguna Windows tidak lagi memerlukan `start_chrome.bat`. File tersebut tetap
  tersedia untuk pemakaian manual/advanced.

## [v3.3] - 2026-11-30

### Perbaikan
- **Timeout 15 detik per KK hilang.** Selector loading
  `//*[contains(text(), 'Loading') or contains(text(), 'loading')]` cocok dengan
  ikon `downloading` yang selalu ada di halaman, sehingga bot selalu menunggu
  sampai batas waktu. Diganti menjadi `Sedang memuat`.
  Efek terukur: `wait_loading_hidden` dari **15.000 ms menjadi 20–70 ms** per KK.
- **Export Excel tidak crash lagi.** Sisa baris `csv_utama` / `csv_anggota` di
  `src/storage.py` memicu `KeyError: 'csv_utama'` saat menyimpan hasil, karena
  kedua key tersebut sudah dihapus dari `config.yaml` pada commit `212f9a7`.
- **`.exe` bisa dijalankan dari folder mana pun.** `main_new.py` sekarang
  menyesuaikan diri saat dijalankan sebagai `.exe`: berpindah ke folder exe,
  membuat `logs/` dan `output/`, serta menyalin `config.yaml` dan
  `selectors.yaml` ke samping `.exe` sekali agar pengguna bisa mengeditnya
  tanpa perlu build ulang.

### Ditambahkan
- **Build `.exe` otomatis lewat GitHub Actions** (`.github/workflows/build-release.yml`).
  Dijalankan di mesin `windows-latest` milik GitHub, jadi build tidak perlu
  perangkat Windows. Hasil build dilampirkan ke GitHub Release saat tag `v*`
  di-push, dan tersedia sebagai Artifact saat dijalankan manual.
- `CHANGELOG.md` (file ini).

### Catatan rilis
- Folder `windows/` **dihapus**. Dulu folder itu salinan root yang di-gitignore,
  sehingga setiap perbaikan bisa tidak sinkron. Sekarang hanya ada satu sumber
  kode (root), dan `.exe` dibangun langsung dari situ oleh GitHub Actions.
- Folder `docs/` (salinan duplikat `TUTORIAL.md` + `PRD_SIKSNG_BOT_V2.md`) juga
  dihapus; versi resmi ada di root.
- `scripts/BUILD_EXE.bat` dihapus karena build kini ditangani workflow GitHub.
