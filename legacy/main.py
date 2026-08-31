"""Main Bot SIKS-NG V2 - Playwright attach mode"""
import asyncio
import random
import yaml
from rich.console import Console
from rich.progress import track
from loguru import logger
from src.browser import BrowserManager
from src.parsers import ambil_data_header, ambil_anggota_keluarga, ambil_bansos_umum, ambil_bansos_pbi, wait_loading_hidden, klik_tab_by_role
from src.storage import save_output, save_checkpoint, load_checkpoint

console = Console()
logger.add("logs/bot_{time:YYYYMMDD}.log", rotation="10 MB")

with open("config.yaml") as f:
    CFG = yaml.safe_load(f)
with open("selectors.yaml") as f:
    SEL = yaml.safe_load(f)

async def main():
    resume = "--resume" in __import__("sys").argv
    state = load_checkpoint() if resume else None
    start_page = state["page"] if state else 1
    start_idx = state["row_idx"] if state else 0
    print(f"[Resume] {state}" if state else "[Start] Fresh")

    bm = BrowserManager()
    page = await bm.connect()

    console.print("[bold green]ROBOT SIKS-NG V2 (Playwright)[/bold green]")
    input("Tekan [ENTER] untuk MEMULAI (pastikan sudah di tabel)...")

    hasil_utama = []
    hasil_anggota = []
    total_data_diambil = state["total"] if state else 0
    halaman_ke = start_page

    while True:
        rows = page.locator(SEL["table"]["row_selector"])
        jumlah_baris = await rows.count()
        console.print(f"\n--- Halaman {halaman_ke} ({jumlah_baris} data) ---")

        for i in range(start_idx, jumlah_baris):
            total_data_diambil += 1
            print(f"[{total_data_diambil}] ", end="")

            # re-query row
            row = page.locator(SEL["table"]["row_selector"]).nth(i)
            # klik detail
            try:
                btn = None
                for sel in SEL["table"]["detail_button_selectors"]:
                    loc = row.locator(sel)
                    if await loc.count() > 0:
                        btn = loc.first
                        break
                if not btn:
                    btn = row.locator("button").first
                await btn.click()
                await wait_loading_hidden(page, timeout=CFG["bot"]["timeout_loading"])
            except Exception as e:
                logger.error(f"Gagal klik detail row {i}: {e}")
                await page.screenshot(path=f"logs/error_click_{total_data_diambil}.png")
                continue

            # ambil header
            data_utama = {
                "No Urut": total_data_diambil,
                "No KK": await ambil_data_header(page, "NO KK"),
                "Nama Kepala": await ambil_data_header(page, "NAMA KEPALA KELUARGA"),
                "NIK Kepala": await ambil_data_header(page, "NIK KEPALA KELUARGA"),
                "Alamat": await ambil_data_header(page, "ALAMAT"),
                "Desil": "-"
            }
            # desil
            for xp in SEL["header"]["desil"]:
                try:
                    loc = page.locator(f"xpath={xp}")
                    if await loc.count() > 0:
                        data_utama["Desil"] = (await loc.first.inner_text()).strip()
                        break
                except:
                    pass
            print(f"{data_utama['Nama Kepala']} -> ", end="")

            # anggota
            anggota = await ambil_anggota_keluarga(page, data_utama["No KK"], data_utama["Nama Kepala"])
            if anggota:
                hasil_anggota.extend(anggota)

            # bansos
            print("Bansos..", end="")
            if await klik_tab_by_role(page, "Riwayat Bansos") or await klik_tab_by_role(page, "BANSOS"):
                data_utama["PKH"] = await ambil_bansos_umum(page, "PKH")
                data_utama["SEMBAKO"] = await ambil_bansos_umum(page, "SEMBAKO")
                data_utama["BLT KESRA"] = await ambil_bansos_umum(page, "BLT")
                data_utama["PBI"] = await ambil_bansos_pbi(page)
            print("OK")
            hasil_utama.append(data_utama)

            # close modal ESC ESC
            await page.keyboard.press("Escape")
            await page.wait_for_timeout(SEL["modal"]["close_delay_ms"])
            await page.keyboard.press("Escape")
            await page.wait_for_timeout(1000)
            # random delay anti rate-limit
            await page.wait_for_timeout(random.randint(int(CFG["bot"]["delay_min"]*1000), int(CFG["bot"]["delay_max"]*1000)))

            # checkpoint
            save_checkpoint(halaman_ke, i+1, total_data_diambil)
            if total_data_diambil % CFG["scrape"]["backup_every"] == 0:
                print(f"   [Backup] {total_data_diambil} data")
                save_output(hasil_utama, hasil_anggota, suffix=f"backup_{total_data_diambil}")

        # next page
        start_idx = 0  # reset untuk halaman berikutnya
        try:
            nxt = None
            for sel in SEL["table"]["next_button_selectors"]:
                loc = page.locator(sel).first
                if await loc.count() > 0:
                    nxt = loc
                    break
            if not nxt or not await nxt.is_enabled():
                console.print("[Selesai] Next disabled / tidak ketemu")
                break
            await nxt.click()
            await wait_loading_hidden(page)
            halaman_ke += 1
        except Exception as e:
            console.print(f"[Selesai] Gagal next page: {e}")
            break

    save_output(hasil_utama, hasil_anggota)
    console.print("[bold green]SELESAI![/bold green]")
    await bm.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
