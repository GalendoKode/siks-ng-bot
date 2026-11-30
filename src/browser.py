"""BrowserManager - Playwright connect_over_cdp ke Chrome port 9222.

Fitur:
- Auto-launch Chrome jika belum terbuka di port 9222 (Windows & Linux & macOS)
- Pesan error yang jelas untuk user
- Retry koneksi CDP
"""
import asyncio
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

import yaml
from playwright.async_api import async_playwright


def _chrome_port_alive(cdp_url: str) -> bool:
    """Cek apakah endpoint CDP sudah hidup (tanpa dependency eksternal).

    Proxy diabaikan: request hanya ke localhost, jadi tidak boleh lewat proxy
    (kalau lewat, Chrome yang sudah hidup bisa dianggap mati).
    """
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(f"{cdp_url}/json/version", timeout=2):
            return True
    except (urllib.error.URLError, OSError, ValueError):
        return False


def _find_chrome() -> str | None:
    """Cari executable Chrome di lokasi umum sesuai OS."""
    if sys.platform == "win32":
        candidates = [
            os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
        ]
        for c in candidates:
            if c and Path(c).exists():
                return c
        return None

    if sys.platform == "darwin":
        c = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
        return c if Path(c).exists() else None

    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            return found
    return None


def _profile_dir(cfg_user_data_dir: str | None) -> Path:
    """Folder profil Chrome terpisah supaya tidak bentrok dengan Chrome pribadi user.

    Kalau `chrome.user_data_dir` di config.yaml diisi, nilai itu yang dipakai.
    Kalau null, dipilih lokasi bawaan sesuai OS.
    """
    if cfg_user_data_dir:
        path = Path(os.path.expandvars(os.path.expanduser(cfg_user_data_dir)))
        path.mkdir(parents=True, exist_ok=True)
        return path

    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        path = base / "SIKS-NG" / "chrome-profile"
    else:
        path = Path.home() / ".siks-ng" / "chrome-profile"
    path.mkdir(parents=True, exist_ok=True)
    return path


class BrowserManager:
    def __init__(self, config_path="config.yaml"):
        with open(config_path) as f:
            cfg = yaml.safe_load(f)
        self.cdp_url = cfg["chrome"]["cdp_url"]
        self.port = cfg["chrome"].get("port", 9222)
        self.user_data_dir = cfg["chrome"].get("user_data_dir")
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None
        self.launched_chrome = None

    async def ensure_chrome(self, start_url: str | None = None) -> bool:
        """Pastikan Chrome dengan port debug terbuka; buka sendiri jika perlu."""
        if _chrome_port_alive(self.cdp_url):
            print(f"[Browser] Chrome sudah terbuka di {self.cdp_url}")
            return True

        print(f"[Browser] Chrome belum terbuka di port {self.port}.")

        chrome = _find_chrome()
        if not chrome:
            print("[Browser] ERROR: Chrome tidak ditemukan.")
            print("[Browser] Install Google Chrome lalu jalankan ulang bot.")
            print("[Browser] Atau buka Chrome manual dengan perintah:")
            print(
                f'  chrome.exe --remote-debugging-port={self.port} '
                f'--user-data-dir="%LOCALAPPDATA%\\SIKS-NG\\chrome-profile"'
            )
            return False

        profile = _profile_dir(self.user_data_dir)
        print(f"[Browser] Membuka Chrome: {chrome}")
        print(f"[Browser] Profil: {profile}")

        args = [
            chrome,
            f"--remote-debugging-port={self.port}",
            f"--user-data-dir={profile}",
            "--no-first-run",
            "--no-default-browser-check",
        ]
        if start_url:
            args.append(start_url)

        kwargs = {}
        if sys.platform == "win32":
            kwargs["creationflags"] = 0x00000008  # DETACHED_PROCESS

        try:
            self.launched_chrome = subprocess.Popen(
                args,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                **kwargs,
            )
        except OSError as e:
            print(f"[Browser] ERROR gagal menjalankan Chrome: {e}")
            return False

        # Tunggu port debug siap (maks ~20 detik)
        for _ in range(40):
            await asyncio.sleep(0.5)
            if _chrome_port_alive(self.cdp_url):
                print(f"[Browser] Chrome siap di port {self.port}.")
                if start_url:
                    print(f"[Browser] Halaman dibuka: {start_url}")
                print()
                print("=" * 62)
                print("  SILAKAN LOGIN DI JENDELA CHROME YANG BARU TERBUKA")
                print("  - Login: 2x CAPTCHA + OTP Telegram")
                print("  - Setelah login, kembali ke sini dan tekan ENTER")
                print("=" * 62)
                print()
                return True

        print("[Browser] ERROR: Chrome dijalankan tapi port debug tidak merespons.")
        print("[Browser] Coba tutup semua Chrome lalu jalankan bot lagi.")
        return False

    async def connect(self):
        self.playwright = await async_playwright().start()
        print(f"[Browser] Connect CDP {self.cdp_url} ...")

        max_retries = 3
        last_err = None
        for attempt in range(1, max_retries + 1):
            try:
                self.browser = await self.playwright.chromium.connect_over_cdp(self.cdp_url)
                contexts = self.browser.contexts
                if not contexts:
                    raise RuntimeError(
                        "Chrome terbuka tapi tidak punya jendela. "
                        "Buka satu tab di Chrome lalu jalankan ulang."
                    )
                self.context = contexts[0]
                self.page = (
                    self.context.pages[0]
                    if self.context.pages
                    else await self.context.new_page()
                )
                print(f"[Browser] Connected: {self.page.url}")
                return self.page
            except Exception as e:  # noqa: BLE001 - pesan ke user
                last_err = e
                if attempt < max_retries:
                    print(f"[Browser] Gagal connect (percobaan {attempt}/{max_retries}), coba lagi...")
                    await asyncio.sleep(2)

        raise RuntimeError(
            f"[Browser] Gagal connect ke Chrome di {self.cdp_url}.\n"
            f"  Penyebab: {last_err}\n"
            "  Solusi: jalankan start_chrome.bat (Windows) / start_chrome.sh (Linux), "
            "lalu jalankan bot lagi."
        )

    async def disconnect(self):
        """Putus koneksi CDP. Chrome TIDAK ditutup agar sesi login tetap tersimpan."""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        # Chrome sengaja dibiarkan terbuka: profil (cookie login) tetap ada
        # sehingga user tidak perlu login ulang di proses berikutnya.
