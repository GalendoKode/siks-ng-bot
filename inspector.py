"""
Inspector SIKS-NG - Audit selector baru setelah web berubah drastis
Pakai Playwright connect_over_cdp ke Chrome port 9222 (manual login dulu)
Dump HTML + screenshot untuk update selectors.yaml tanpa tebak-tebakan
"""
import asyncio
import os
import yaml
from datetime import datetime
from playwright.async_api import async_playwright

CDP_URL = "http://127.0.0.1:9222"
OUTPUT_DIR = "./logs"
os.makedirs(OUTPUT_DIR, exist_ok=True)

async def main():
    print("="*60)
    print("INSPECTOR SIKS-NG V2")
    print("Pastikan Chrome sudah dibuka dengan:")
    print('  google-chrome --remote-debugging-port=9222 --user-data-dir=/tmp/siksng')
    print("Dan Anda sudah login + berada di tabel daftar warga")
    print("="*60)
    input("Tekan [ENTER] jika sudah siap di tabel...")

    async with async_playwright() as p:
        print(f"[1] Connect ke {CDP_URL} ...")
        try:
            browser = await p.chromium.connect_over_cdp(CDP_URL)
        except Exception as e:
            print(f"[ERROR] Gagal connect CDP: {e}")
            print("Pastikan Chrome port 9222 aktif: curl http://127.0.0.1:9222/json/version")
            return

        # Ambil context & page aktif (yg sudah login)
        contexts = browser.contexts
        if not contexts:
            print("[ERROR] Tidak ada context. Pastikan Chrome punya tab terbuka.")
            return
        context = contexts[0]
        page = context.pages[0] if context.pages else await context.new_page()
        print(f"[OK] Connected. URL aktif: {page.url}")

        # 1. Screenshot full halaman tabel
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        screenshot_path = f"{OUTPUT_DIR}/inspect_tabel_{ts}.png"
        await page.screenshot(path=screenshot_path, full_page=True)
        print(f"[2] Screenshot tabel: {screenshot_path}")

        # 2. Dump info tabel daftar
        try:
            rows = await page.locator("table tbody tr").count()
            print(f"[3] Jumlah baris tabel daftar: {rows}")
            # ambil outerHTML 1 row sample
            if rows > 0:
                html_row = await page.locator("table tbody tr").first.inner_html()
                with open(f"{OUTPUT_DIR}/sample_row_{ts}.html", "w", encoding="utf-8") as f:
                    f.write(html_row)
                print(f"    Sample row HTML saved: sample_row_{ts}.html")
                # coba deteksi tombol detail
                btns = await page.locator("span[aria-label='Lihat Detail'] button, button[aria-label='Lihat Detail'], table tbody tr button").count()
                print(f"    Tombol detail terdeteksi: {btns}")
        except Exception as e:
            print(f"[WARN] Gagal dump tabel: {e}")

        # 3. Coba klik detail pertama & dump modal
        try:
            print("[4] Mencoba klik Detail pertama untuk audit modal...")
            # pakai selector dari selectors.yaml fallback
            detail_btn = page.locator("span[aria-label='Lihat Detail'] button, button[aria-label='Lihat Detail'], table tbody tr button").first
            if await detail_btn.count() > 0:
                await detail_btn.click()
                await page.wait_for_timeout(2000)
                # dump modal HTML
                modal_html = await page.content()
                with open(f"{OUTPUT_DIR}/modal_detail_{ts}.html", "w", encoding="utf-8") as f:
                    f.write(modal_html)
                print(f"    Modal HTML saved: modal_detail_{ts}.html ({len(modal_html)} chars)")

                # screenshot modal
                await page.screenshot(path=f"{OUTPUT_DIR}/inspect_modal_{ts}.png", full_page=True)
                print(f"    Modal screenshot: inspect_modal_{ts}.png")

                # audit header selectors
                for label in ["NO KK", "NAMA KEPALA KELUARGA", "NIK KEPALA", "ALAMAT", "Desil", "Nasional"]:
                    els = await page.locator(f"xpath=//*[contains(text(), '{label}')]").count()
                    print(f"    Header '{label}': {els} matches")

                # audit anggota table anchor
                anchor = await page.locator("xpath=//th[contains(., 'Hubungan Keluarga')]/ancestor::table[1]").count()
                print(f"    Anggota table anchor 'Hubungan Keluarga': {anchor}")
                if anchor == 0:
                    fallback = await page.locator("text=Hubungan Keluarga").count()
                    print(f"    Fallback text 'Hubungan Keluarga': {fallback}")

                # audit bansos tabs
                tabs = await page.locator("[role='tab']").count()
                print(f"    Tabs [role='tab']: {tabs}")
                if tabs > 0:
                    for i in range(min(tabs, 10)):
                        txt = await page.locator("[role='tab']").nth(i).inner_text()
                        print(f"      Tab[{i}]: {txt!r}")

                # close modal ESC ESC
                await page.keyboard.press("Escape")
                await page.wait_for_timeout(500)
                await page.keyboard.press("Escape")
                print("    Modal closed (ESC ESC)")
            else:
                print("    [SKIP] Tidak ada tombol detail")
        except Exception as e:
            print(f"[WARN] Gagal audit modal: {e}")
            import traceback
            traceback.print_exc()

        # 4. Dump full page HTML
        full_html = await page.content()
        with open(f"{OUTPUT_DIR}/full_page_{ts}.html", "w", encoding="utf-8") as f:
            f.write(full_html)
        print(f"[5] Full page HTML: full_page_{ts}.html")

        # Jangan close browser (karena attach mode, biar Chrome tetap hidup)
        print("\n[SELESAI] Cek folder ./logs untuk HTML & screenshot")
        print("Kirim file modal_detail_*.html & screenshot ke dev untuk update selectors.yaml")
        # disconnect saja
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
