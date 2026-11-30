# Changelog

Semua perubahan penting pada proyek ini dicatat di sini.
Format tanggal: `YYYY-MM-DD`.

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
- `windows/` tidak lagi menjadi sumber kode kedua. Folder tersebut di-gitignore
  dan tidak pernah masuk repositori, sehingga setiap perbaikan cukup dilakukan
  sekali di root.
