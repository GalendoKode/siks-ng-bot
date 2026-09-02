"""Main Bot SIKS-NG V2.1 - New UI dialog row-click 2026-08-30"""
import asyncio
import random
import yaml
from rich.console import Console
from loguru import logger
from src.browser import BrowserManager
from src.parsers_v2 import ambil_data_header_new, ambil_anggota_keluarga_new, ambil_bansos_dialog, wait_loading_hidden
from src.storage import save_output, save_checkpoint, load_checkpoint, save_final_with_datetime

console = Console()
logger.add("logs/bot_{time:YYYYMMDD}.log", rotation="10 MB")

with open("config.yaml") as f:
    CFG = yaml.safe_load(f)
with open("selectors.yaml") as f:
    SEL = yaml.safe_load(f)

async def main():
    resume = "--resume" in __import__("sys").argv
    test_mode = "--test3" in __import__("sys").argv
    test20_mode = "--test20" in __import__("sys").argv
    if test20_mode:
        test_mode = True  # also test mode
    state = load_checkpoint() if resume else None
    start_page = state["page"] if state else 1
    start_idx = state["row_idx"] if state else 0
    print(f"[Resume] {state}" if state else "[Start] Fresh")
    if test20_mode:
        print("TEST20 mode: scrape 20 rows halaman 1 only")

    bm = BrowserManager()
    page = await bm.connect()

    console.print("[bold green]ROBOT SIKS-NG V2.1 (Dialog Row-Click)[/bold green]")
    if not test_mode:
        input("Tekan [ENTER] untuk MEMULAI (pastikan sudah di tabel data-bnba-dtsen)...")
    else:
        print("TEST3 mode: scrape 3 rows only")

    hasil_utama = []
    hasil_anggota = []
    total_data_diambil = state["total"] if state else 0
    halaman_ke = start_page

    while True:
        rows = page.locator(SEL["table"]["row_selector"])
        jumlah_baris = await rows.count()
        console.print(f"\n--- Halaman {halaman_ke} ({jumlah_baris} data) ---")

        if test20_mode:
            max_i = min(jumlah_baris, start_idx+20)
        elif test_mode:
            max_i = min(jumlah_baris, start_idx+3)
        else:
            max_i = jumlah_baris
        for i in range(start_idx, max_i):
            total_data_diambil += 1
            print(f"[{total_data_diambil}] ", end="")

            # tutup semua dialog yang terbuka sebelum klik row (termasuk peringatan)
            for _ in range(3):
                try:
                    semua_dialog = page.locator("div.MuiDialog-root.MuiModal-root")
                    if await semua_dialog.count() > 0:
                        for d in range(await semua_dialog.count()):
                            if await semua_dialog.nth(d).is_visible():
                                await page.keyboard.press("Escape")
                                await page.wait_for_timeout(500)
                        await page.mouse.click(10, 10)
                        await page.wait_for_timeout(300)
                except:
                    pass
            await page.wait_for_timeout(500)

            # row click (NEW UI tidak ada button)
            row = page.locator(SEL["table"]["row_selector"]).nth(i)
            try:
                await row.click(timeout=5000)
                # tunggu dialog muncul
                try:
                    await dialog.first.wait_for(state="visible", timeout=CFG["bot"]["timeout_selector"])
                except:
                    await page.wait_for_timeout(2000)
                await wait_loading_hidden(page, timeout=CFG["bot"]["timeout_loading"])
            except Exception as e:
                logger.error(f"Gagal klik row {i}: {e}")
                # jika dialog interceptor, tutup dan retry sekali
                try:
                    semua_dialog = page.locator("div.MuiDialog-root.MuiModal-root")
                    if await semua_dialog.count() > 0:
                        await page.keyboard.press("Escape")
                        await page.wait_for_timeout(1000)
                        await page.mouse.click(10, 10)
                        await page.wait_for_timeout(500)
                        await row.click(timeout=5000)
                        await wait_loading_hidden(page, timeout=CFG["bot"]["timeout_loading"])
                except:
                    pass
                try:
                    await page.screenshot(path=f"logs/error_click_{total_data_diambil}.png", timeout=5000)
                except:
                    pass
                try:
                    await page.keyboard.press("Escape")
                    await page.wait_for_timeout(800)
                except:
                    pass
                console.print(f"[bold red]Skip row {i} (dialog/interceptor)[/bold red]")
                continue

            # ambil header new
            header = await ambil_data_header_new(page)
            data_utama = {
                "No Urut": total_data_diambil,
                "No KK": header.get("No KK","-"),
                "Nama Kepala": header.get("Nama Kepala","-"),
                "NIK Kepala": header.get("NIK Kepala","-"),
                "Alamat": header.get("Alamat","-"),
                "Provinsi": header.get("Provinsi","-"),
                "Kabupaten": header.get("Kabupaten","-"),
                "Kecamatan": header.get("Kecamatan","-"),
                "Kelurahan": header.get("Kelurahan","-"),
                "RT": header.get("RT","-"),
                "RW": header.get("RW","-"),
                "Desil": header.get("Desil","-"),
                "Total Bantuan Tahun Ini": header.get("Total Bantuan Tahun Ini","-"),
                "Total Sembako": header.get("Total Sembako","-"),
                "Total PKH": header.get("Total PKH","-"),
            }
            print(f"{data_utama['Nama Kepala']} (Desil {data_utama['Desil']}) -> ", end="")

            # anggota new
            anggota = await ambil_anggota_keluarga_new(page, data_utama["No KK"], data_utama["Nama Kepala"])
            if anggota:
                # isi NIK Kepala dari anggota pertama jika Kepala Keluarga
                for ag in anggota:
                    if "Kepala Keluarga" in ag.get("Hubungan Keluarga",""):
                        data_utama["NIK Kepala"] = ag.get("NIK Anggota","-")
                        break
                hasil_anggota.extend(anggota)

            # bansos dialog (PBI etc)
            print("Bansos..", end="")
            data_utama["Bansos"] = await ambil_bansos_dialog(page)
            # Pisah PBI etc kalau mau, tapi sekarang jadi 1 field Bansos
            print("OK")
            hasil_utama.append(data_utama)

            # close dialog ESC (semua dialog termasuk peringatan)
            for _ in range(3):
                try:
                    semua_dialog = page.locator("div.MuiDialog-root.MuiModal-root")
                    if await semua_dialog.count() > 0:
                        for d in range(await semua_dialog.count()):
                            if await semua_dialog.nth(d).is_visible():
                                await page.keyboard.press("Escape")
                                await page.wait_for_timeout(500)
                        await page.mouse.click(10, 10)
                        await page.wait_for_timeout(300)
                except:
                    pass
            await page.wait_for_timeout(random.randint(int(CFG["bot"]["delay_min"]*1000), int(CFG["bot"]["delay_max"]*1000)))

            save_checkpoint(halaman_ke, i+1, total_data_diambil)
            # overwrite 1 backup tiap halaman (bukan per 10) - agar crash tidak hilang
            if (i+1) == jumlah_baris:  # akhir halaman, overwrite backup
                print(f"   [Backup] Halaman {halaman_ke} ({jumlah_baris} rows) -> backup overwrite")
                save_output(hasil_utama, hasil_anggota, overwrite_backup=True)

        if test20_mode:
            console.print("[TEST20 selesai] Simpan output test 20...")
            save_output(hasil_utama, hasil_anggota, suffix="TEST20")
            # also show preview
            import pandas as pd
            console.print(pd.DataFrame(hasil_utama)[["No Urut","No KK","Nama Kepala","Desil","Total Bantuan Tahun Ini","Total Sembako","Total PKH"]].to_string())
            break
        if test_mode:
            console.print("[TEST3 selesai] Simpan output test...")
            save_output(hasil_utama, hasil_anggota, suffix="TEST3")
            break

        start_idx = 0
        # Deteksi halaman terakhir: jika jumlah_baris < 100 maka terakhir
        if jumlah_baris < 100:
            console.print(f"[bold yellow]Halaman terakhir {jumlah_baris} row, selesai![/bold yellow]")
            break

        # Jeda manual per 100 total - captcha matematika
        console.print(f"[bold cyan]Sudah terexport {total_data_diambil} row di halaman {halaman_ke} ({jumlah_baris} rows).[/bold cyan]")
        # Cek apakah ada next page disabled (halaman terakhir meski 100)
        try:
            nxt = None
            for sel in SEL["table"]["next_button_selectors"]:
                loc = page.locator(sel).first
                if await loc.count() > 0:
                    nxt = loc
                    break
            dg_next = page.locator("button[aria-label='Go to next page']").first
            if await dg_next.count()>0:
                nxt = dg_next
            if nxt and not await nxt.is_enabled():
                console.print(f"[bold yellow]Halaman terakhir {jumlah_baris} row, selesai! (next disabled)[/bold yellow]")
                break
        except:
            pass
        # Prompt user untuk pindah halaman manual + captcha
        console.print(f"[bold green]Kalau mau lanjut silahkan pindahkan ke halaman berikutnya (selesaikan captcha) kalau sudah tekan [ENTER][/bold green]")
        input("Tekan [ENTER] setelah pindah halaman + captcha selesai...")
        # tunggu halaman baru load
        await page.wait_for_timeout(2000)
        await wait_loading_hidden(page)
        halaman_ke += 1

    save_final_with_datetime(hasil_utama, hasil_anggota)
    console.print("[bold green]SELESAI! File: DATA_WARGA_V2_DDMMYYYY_HHMM_TOTAL.xlsx[/bold green]")
    await bm.disconnect()
    input("\nTekan [ENTER] untuk keluar...")

if __name__ == "__main__":
    asyncio.run(main())
