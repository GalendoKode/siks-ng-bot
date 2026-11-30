"""Scraper Opsi 3 - Riwayat Bansos (V3.2).
Sumber: https://siks.kemensos.go.id/data-bnba-dtsen (seperti Opsi 1).
Per baris: klik row -> dialog "Informasi Keluarga" -> scroll -> klik
"Lihat Riwayat Bansos" -> dialog "Riwayat Bansos" (8 tab program) -> baca tabel
per tab. Pagination manual seperti Opsi 1 (pindah halaman + captcha + ENTER).
Output 2 sheet: "Data Utama" (1 baris/KK) + "Riwayat Bansos" (1 baris per
program per KK).
"""
import random
import sys
import yaml
from rich.console import Console
from loguru import logger
from src.browser import BrowserManager
from src.dialog import tutup_semua_dialog
from src.parsers_v2 import ambil_data_header_new, wait_loading_hidden
from src.parsers_riwayat import (
    open_dialog_detail,
    buka_riwayat_bansos,
    ambil_nik_kepala,
    ambil_rows_tab,
    bersihkan_overlay,
    bersihkan_alert_kesalahan,
    scroll_dialog_keposisi_atas,
    tutup_semua_dialog_rajin,
)
from src.storage import save_riwayat, save_final_riwayat, save_checkpoint, load_checkpoint

console = Console()
logger.add("logs/bot_{time:YYYYMMDD}.log", rotation="10 MB")

with open("config.yaml") as f:
    CFG = yaml.safe_load(f)
with open("selectors.yaml") as f:
    SEL = yaml.safe_load(f)

RWT = SEL["riwayat_bantuan"]
RIW = CFG["riwayat"]
STATE_FILE = CFG["storage"]["riwayat_state_file"]


async def proses_satu_row(page, i, total_data_diambil):
    """Scrape satu baris -> (dict_data_utama, list_row_riwayat) atau None."""
    row = page.locator(SEL["table"]["row_selector"]).nth(i)
    d0 = None
    try:
        d0 = await open_dialog_detail(page, row)
    except Exception as e:
        logger.error(f"Gagal buka dialog row {total_data_diambil}: {e}")
        await tutup_semua_dialog_rajin(page)
        return None
    if d0 is None:
        console.print(f"[bold red]Skip row {total_data_diambil} (dialog tak terbuka)[/bold red]")
        await tutup_semua_dialog_rajin(page)
        return None

    try:
        # 1. header dialog (d0) - BACA DULU (top) sebelum scroll ke bawah:
        #    dialog ter-virtualisasi, posisi bawah bikin p-index berubah.
        h = await ambil_data_header_new(page)
        if h.get("Nama Kepala", "-") in ("-", ""):
            await scroll_dialog_keposisi_atas(page, d0)
            await page.wait_for_timeout(600)
            h = await ambil_data_header_new(page)
        no_kk = h.get("No KK", "-")
        utama = {
            "No Urut": total_data_diambil,
            "No KK": no_kk,
            "Nama Kepala": h.get("Nama Kepala", "-"),
            "NIK Kepala": await ambil_nik_kepala(page, d0),
            "Alamat": h.get("Alamat", "-"),
            "Provinsi": h.get("Provinsi", "-"),
            "Kabupaten": h.get("Kabupaten", "-"),
            "Kecamatan": h.get("Kecamatan", "-"),
            "Kelurahan": h.get("Kelurahan", "-"),
            "RT": h.get("RT", "-"),
            "RW": h.get("RW", "-"),
            "Desil": h.get("Desil", "-"),
            "Total Bantuan Tahun Ini": h.get("Total Bantuan Tahun Ini", "-"),
            "Total Sembako": h.get("Total Sembako", "-"),
            "Total PKH": h.get("Total PKH", "-"),
        }
    except Exception as e:
        logger.error(f"Gagal baca header row {total_data_diambil}: {e}")
        utama = {"No Urut": total_data_diambil, "No KK": "-", "Nama Kepala": "-",
                 "NIK Kepala": "-", "Alamat": "-", "Provinsi": "-", "Kabupaten": "-",
                 "Kecamatan": "-", "Kelurahan": "-", "RT": "-", "RW": "-", "Desil": "-",
                 "Total Bantuan Tahun Ini": "-", "Total Sembako": "-", "Total PKH": "-"}
    no_kk = utama["No KK"]

    # 2. buka modal riwayat bansos (d1) & baca tiap tab program
    hasil_riwayat = []
    try:
        d1 = await buka_riwayat_bansos(page, d0, curr_total=total_data_diambil)
        if d1 is not None:
            for tabname in RWT["tabs"]:
                rows_tab = await ambil_rows_tab(page, d1, tabname, tab_delay=RIW["tab_delay_ms"])
                if not rows_tab:
                    continue
                for r in rows_tab:
                    rec = {"No KK": no_kk, "Nama Kepala": utama["Nama Kepala"], "Program": tabname}
                    rec.update(r)
                    hasil_riwayat.append(rec)
    except Exception as e:
        logger.error(f"Gagal baca riwayat row {total_data_diambil}: {e}")
    finally:
        await bersihkan_overlay(page)
        await tutup_semua_dialog_rajin(page)

    return utama, hasil_riwayat


async def run():
    resume = "--resume" in sys.argv
    test_mode = "--test3" in sys.argv
    test20_mode = "--test20" in sys.argv

    bm = BrowserManager()
    if not await bm.ensure_chrome("https://siks.kemensos.go.id/data-bnba-dtsen"):
        raise RuntimeError("Chrome tidak siap, bot dihentikan.")
    page = await bm.connect()

    if RIW["url_substr"] not in page.url:
        console.print(f"[bold red]Lokasi: tidak menemukan URL mengandung '{RIW['url_substr']}'.[/bold red]")
        console.print("[bold yellow]Buka menu DTSEN -> data-bnba-dtsen di tab ini, lalu jalankan ulang.[/bold yellow]")
        input("Tekan [ENTER] untuk keluar...")
        sys.exit(1)

    console.print("[bold green]ROBOT SIKS-NG [Opsi 3] Riwayat Bansos (KK + riwayat per program)[/bold green]")
    if test_mode:
        print("TEST3 mode: scrape 3 rows only")
    elif test20_mode:
        print("TEST20 mode: scrape 20 rows saja tanpa menu")
    else:
        print("=" * 62)
        print("  PERINGATAN: Pastikan sudah LOGIN di Chrome!")
        print("  - Login: 2x CAPTCHA + OTP Telegram")
        print("  - Jika belum login, bot akan gagal di halaman login")
        print("=" * 62)
        input("Tekan [ENTER] untuk MEMULAI (pastikan sudah di tabel data-bnba-dtsen)...")

    state = load_checkpoint(STATE_FILE) if resume else None
    total_data_diambil = state["total"] if state else 0
    halaman_ke = state["page"] if state else 1
    start_idx = state["row_idx"] if state else 0

    hasil_utama = []
    hasil_riwayat = []

    while True:
        await bersihkan_alert_kesalahan(page)
        await tutup_semua_dialog_rajin(page)
        rows = page.locator(SEL["table"]["row_selector"])
        jumlah_baris = await rows.count()
        console.print(f"\n--- Halaman {halaman_ke} ({jumlah_baris} data) ---")

        if test_mode:
            max_i = min(jumlah_baris, start_idx + 3)
        elif test20_mode:
            max_i = min(jumlah_baris, start_idx + 20)
        else:
            max_i = jumlah_baris

        for i in range(start_idx, max_i):
            total_data_diambil += 1
            print(f"[{total_data_diambil}] ", end="")
            try:
                res = await proses_satu_row(page, i, total_data_diambil)
            except Exception as e:
                logger.error(f"Error row {total_data_diambil}: {e}")
                console.print(f"[bold red]Skip row {total_data_diambil} (error)[/bold red]")
                await tutup_semua_dialog_rajin(page)
                res = None
            if res:
                utama, riw = res
                hasil_utama.append(utama)
                hasil_riwayat.extend(riw)
                print(f"{utama['Nama Kepala']} (Desil {utama['Desil']}, {len(riw)} riwayat) OK")
                await page.wait_for_timeout(random.randint(int(CFG["bot"]["delay_min"] * 1000),
                                                          int(CFG["bot"]["delay_max"] * 1000)))
                save_checkpoint(halaman_ke, i + 1, total_data_diambil, state_file=STATE_FILE)

        # backup tiap akhir halaman (overwrite 1 file)
        if hasil_utama:
            print(f"   [Backup] Halaman {halaman_ke} ({len(hasil_utama)} KK) -> backup overwrite")
            save_riwayat(hasil_utama, hasil_riwayat, overwrite_backup=True)

        if test_mode or test20_mode:
            suffix = "TEST3" if test_mode else "TEST20"
            console.print(f"[{suffix} selesai] Simpan output test...")
            save_riwayat(hasil_utama, hasil_riwayat, suffix=suffix)
            try:
                import pandas as pd
                df = pd.DataFrame(hasil_utama)
                cols = [c for c in ["No Urut", "No KK", "Nama Kepala", "NIK Kepala", "Desil",
                                    "Total Bantuan Tahun Ini", "Total Sembako", "Total PKH"] if c in df.columns]
                console.print(df[cols].to_string())
            except Exception:
                pass
            break

        start_idx = 0
        # Deteksi halaman terakhir: jika jumlah_baris < 100 maka terakhir
        if jumlah_baris < 100:
            console.print(f"[bold yellow]Halaman terakhir {jumlah_baris} row, selesai![/bold yellow]")
            break

        console.print(f"[bold cyan]Sudah terexport {total_data_diambil} row di halaman {halaman_ke} ({jumlah_baris} rows).[/bold cyan]")
        try:
            nxt = None
            for s in SEL["table"]["next_button_selectors"]:
                loc = page.locator(s).first
                if await loc.count() > 0:
                    nxt = loc
                    break
            dg_next = page.locator("button[aria-label='Go to next page']").first
            if await dg_next.count() > 0:
                nxt = dg_next
            if nxt and not await nxt.is_enabled():
                console.print(f"[bold yellow]Halaman terakhir {jumlah_baris} row, selesai! (next disabled)[/bold yellow]")
                break
        except:
            pass
        console.print(f"[bold green]Kalau mau lanjut silahkan pindahkan ke halaman berikutnya (selesaikan captcha) kalau sudah tekan [ENTER][/bold green]")
        input("Tekan [ENTER] setelah pindah halaman + captcha selesai...")
        await page.wait_for_timeout(2500)
        await wait_loading_hidden(page, timeout=CFG["bot"]["timeout_loading"])
        halaman_ke += 1

    save_final_riwayat(hasil_utama, hasil_riwayat)
    console.print(f"[bold green]SELESAI! File: DATA_RIWAYAT_DDMMYYYY_HHMM_{len(hasil_utama)}.xlsx[/bold green]")
    await bm.disconnect()