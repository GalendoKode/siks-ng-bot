"""Scraper Opsi 2 - Verifikasi Komitmen PKH (V3.1).
Sumber: https://siks.kemensos.go.id/pkh/bnba-pendamping-verifikasi-komitmen
MUI DataGrid virtual scroll (scrollbar ganda: halaman + scroller tabel).
Tabel DIANGGAP HABIS hanya setelah ksroll vertikal penuh + horizontal penuh,
baru lalu pindah halaman (klik Go to next page).
Sheet 1: Data Pengurus (tabel 11 kolom). Sheet 2: Daftar Komponen PKH per KK
+ detail laporan komponen (SEKOLAH/LANSIA) dari tombol upload Bulan Ke-1.
"""
import random
import sys
import time
import yaml
from rich.console import Console
from loguru import logger
from src.browser import BrowserManager
from src.dialog import (
    tutup_semua_dialog,
    scroll_datagrid_kumpulkan_rows,
    info_pagination_datagrid,
    unmask_cell,
    unmask_text_element,
    klik_next_page,
    first_row_id,
)
from src.parsers_v2 import wait_loading_hidden
from src.storage import save_komitmen, save_final_komitmen, save_checkpoint

console = Console()
logger.add("logs/bot_{time:YYYYMMDD}.log", rotation="10 MB")

with open("config.yaml") as f:
    CFG = yaml.safe_load(f)
with open("selectors.yaml") as f:
    SEL = yaml.safe_load(f)

KOM = CFG["komitmen"]
DIALOG_SEL = "div.MuiDialog-root.MuiModal-root"

VK = SEL["verifikasi_komitmen"]   # struktur: datagrid, komponen (kolom), laporan
KDG = KOM["datagrid"]             # scroller, row, pagination, next_page_btn
KCP = KOM["komponen"]             # dialog, table, detail_btn_in_bulan, komponen_yang_dimodal


def field_first_line(text):
    return (text or "").split("\n")[0].strip()


# teks ikon Material yang bocor ke innerText cell (bukan data)
ICON_ONLY = {"file_upload_icon", "content_copy", "verified_icon", "summarize_icon", "cloud_upload", "content_cop"}


async def pastikan_di_halaman_verkom(page):
    if "verifikasi-komitmen" not in page.url:
        console.print("[bold red]Lokasi: tidak menemukan URL verifikasi-komitmen.[/bold red]")
        console.print("[bold yellow]Buka menu PKH -> bnba-pendamping-verifikasi-komitmen di tab ini, lalu jalankan ulang.[/bold yellow]")
        input("Tekan [ENTER] untuk keluar...")
        sys.exit(1)


async def tunggu_komponen_dialog(page, timeout_ms=8000):
    """Tunggu dialog 'Daftar Komponen PKH' muncul. Return locator dialog atau None."""
    dlg = page.locator(f"{DIALOG_SEL}:has-text('Daftar Komponen PKH')")
    try:
        await dlg.first.wait_for(state="visible", timeout=timeout_ms)
        return dlg.first
    except:
        return None


async def baca_komponen_table(page, dialog):
    """Parse tabel 'Daftar Komponen PKH' -> list baris: {nik,nama,komponen,bulan1..3,status}"""
    c = VK["komponen"]
    rows = await dialog.locator(KCP["table"] + " tbody tr").evaluate_all(
        "els => els.map(tr => [...tr.querySelectorAll('th,td')].map(x => (x.innerText||'').trim()))"
    )
    hasil = []
    for idx, cells in enumerate(rows):
        if len(cells) < 7:
            continue
        rec = {
            "_tr_idx": idx,
            "nik": field_first_line(cells[c["col_nik"]]),
            "nama": field_first_line(cells[c["col_nama"]]),
            "komponen": field_first_line(cells[c["col_komponen"]]),
            "bulan1": field_first_line(cells[c["col_bulan1"]]),
            "bulan2": field_first_line(cells[c["col_bulan2"]]),
            "bulan3": field_first_line(cells[c["col_bulan3"]]),
            "status": field_first_line(cells[c["col_status"]]),
        }
        if rec["bulan1"] in ICON_ONLY:
            rec["bulan1"] = "-"
        if rec["bulan2"] in ICON_ONLY:
            rec["bulan2"] = "-"
        if rec["bulan3"] in ICON_ONLY:
            rec["bulan3"] = "-"
        rec["bulan1"] = rec["bulan1"] or "-"
        rec["bulan2"] = rec["bulan2"] or "-"
        rec["bulan3"] = rec["bulan3"] or "-"
        hasil.append(rec)

    # unmask NIK penerima (th scope=row, hover)
    for rec in hasil:
        if "****" in rec["nik"] or "***" in rec["nik"]:
            try:
                th = dialog.locator(KCP["table"] + " tbody tr").nth(rec["_tr_idx"]).locator("th").first
                nik = await unmask_text_element(page, th)
                if nik and "****" not in nik and "***" not in nik:
                    rec["nik"] = nik
            except:
                pass
    return hasil


async def klik_detail_komponen(page, dialog, tr_idx):
    """Klik tombol upload di kolom Bulan Ke-1 untuk baris komponen tr_idx.
    Return locator dialog laporan (anak) atau None."""
    col_bulan1 = VK["komponen"]["col_bulan1"]
    try:
        btn = dialog.locator(KCP["table"] + " tbody tr").nth(tr_idx).locator("td").nth(col_bulan1)
        btn = btn.locator(KCP["detail_btn_in_bulan"]).first
        if await btn.count() == 0:
            return None
        await btn.click(timeout=5000)
        try:
            await page.locator(f"{DIALOG_SEL}").last.wait_for(state="visible", timeout=5000)
        except:
            pass
        await page.wait_for_timeout(1200)
        await wait_loading_hidden(page, timeout=10_000)
        # dialog laporan = dialog terakhir
        laporan = page.locator(DIALOG_SEL).last
        if await laporan.count() > 0:
            return laporan
    except Exception as e:
        logger.error(f"Gagal klik detail Bulan Ke-1 baris {tr_idx}: {e}")
    return None


async def baca_laporan(page, laporan):
    """Baca nilai form 'Form Upload Laporan Komponen ...' (hanya baca, tidak simpan)."""
    data = {
        "Detail Heading": "-", "Detail 1": "-", "Detail 2": "-",
        "Status Komitmen": "-", "Tanggal Kegiatan": "-", "Catatan Laporan": "-",
    }
    try:
        # Info block (mis. "Data Sekolah") -> h6 subtitle1 SELAIN "Status Komitmen".
        # Retry beberapa kali: konten async bisa tampil setelah klik.
        for attempt in range(6):
            h6 = laporan.locator("xpath=.//h6[contains(@class,'MuiTypography-subtitle1')]")
            ps = laporan.locator("xpath=.//p[contains(@class,'MuiTypography-body2')]")
            hn = await h6.count()
            pn = await ps.count()
            heading = "-"
            for i in range(hn):
                t = (await h6.nth(i).inner_text()).strip()
                if "Status Komitmen" not in t and not t.startswith("Form Upload"):
                    heading = t
                    break
            if heading != "-" and pn >= 1:
                data["Detail Heading"] = heading
                data["Detail 1"] = (await ps.nth(0).inner_text()).strip()
                if pn >= 2:
                    data["Detail 2"] = (await ps.nth(1).inner_text()).strip()
                break
            await page.wait_for_timeout(300)
    except:
        pass
    # Status Komitmen (radio yang terpilih)
    try:
        lbls = laporan.locator("label.MuiFormControlLabel-root")
        n = await lbls.count()
        for i in range(n):
            if await lbls.nth(i).locator("span.Mui-checked, input:checked").count() > 0:
                data["Status Komitmen"] = (await lbls.nth(i).inner_text()).strip()
                break
    except:
        pass
    # Tanggal Kegiatan
    try:
        tg = laporan.locator(
            "xpath=.//label[contains(text(),'Tanggal Kegiatan KPM')]"
            "/ancestor::div[contains(@class,'MuiTextField-root')][1]//input"
        ).first
        if await tg.count() > 0:
            data["Tanggal Kegiatan"] = await tg.input_value() or "-"
    except:
        pass
    # Catatan Laporan
    try:
        ta = laporan.locator("textarea").first
        if await ta.count() > 0:
            data["Catatan Laporan"] = (await ta.input_value()) or "-"
    except:
        pass
    return data


async def tutup_laporan(page, laporan):
    """Tutup dialog laporan via tombol Batal (jangan pernah Simpan)."""
    try:
        batal = laporan.locator(KOM["laporan"]["batal_btn"]).first
        if await batal.count() > 0:
            await batal.click(timeout=3000)
            await page.wait_for_timeout(800)
            return
    except:
        pass
    # fallback: ESC pada dialog anak / tutup semua
    await tutup_semua_dialog(page, attempts=2)


async def proses_satu_row(page, row_sel, total_data_diambil):
    """Scrape satu baris DataGrid: Sheet1 + modal Daftar Komponen PKH + laporan SEKOLAH/LANSIA.
    Return (dict_pengurus, list_komponen) atau None jika gagal."""
    v = SEL["verifikasi_komitmen"]["datagrid"]
    # Sheet 1: unmask NIK & NoKK
    nik = await unmask_cell(page, row_sel, "nik_pengurus")
    nokk = await unmask_cell(page, row_sel, "nokk")

    pengurus = {
        "No Urut": total_data_diambil,
        "NIK Pengurus": nik,
        "No KK": nokk,
        "Nama Pengurus": "-", "Kelurahan": "-", "Alamat": "-",
        "RT": "-", "RW": "-", "Status Verifikasi": "-", "Status Komitmen": "-",
        "Periode Bansos": "-",
    }
    # kolom lain (tanpa aksi): ambil langsung
    for f, key in [
        ("nama_pengurus", "Nama Pengurus"), ("kelurahan", "Kelurahan"),
        ("alamat", "Alamat"), ("rt", "RT"), ("rw", "RW"),
        ("status", "Status Verifikasi"), ("verkom", "Status Komitmen"),
        ("periode_bansos", "Periode Bansos"),
    ]:
        loc = page.locator(f"{row_sel} [data-field='{f}']").first
        try:
            pengurus[key] = field_first_line(await loc.inner_text())
        except:
            pengurus[key] = "-"
    # baca ulang setelah hover unmask (data mungkin berubah DOM)
    # Buka modal Daftar Komponen PKH (tombol biru ke-0 / verified_icon)
    try:
        btn = page.locator(f"{row_sel} {v['detail_btn']}").nth(v["verified_icon_index"])
        try:
            await btn.click(timeout=5000)
        except:
            # retry sekali setelah tutup dialog interceptor
            await tutup_semua_dialog(page)
            await btn.click(timeout=5000)
    except Exception as e:
        logger.error(f"Gagal klik detail row {total_data_diambil}: {e}")
        console.print(f"[bold red]Skip row {total_data_diambil} (detail gagal)[/bold red]")
        return None

    dialog = await tunggu_komponen_dialog(page)
    if not dialog:
        logger.error("Dialog 'Daftar Komponen PKH' tidak muncul")
        console.print(f"[bold red]Skip row {total_data_diambil} (dialog komponen tak muncul)[/bold red]")
        await tutup_semua_dialog(page, attempts=2)
        return None

    komponen_rows = await baca_komponen_table(page, dialog)
    hasil_komponen = []
    komponen_target = [k.upper() for k in KOM["komponen"]["komponen_yang_dimodal"]]
    for rec in komponen_rows:
        sheet2 = {
            "No KK": pengurus["No KK"],
            "Nama Pengurus": pengurus["Nama Pengurus"],
            "NIK Penerima": rec["nik"],
            "Nama Penerima": rec["nama"],
            "Komponen": rec["komponen"],
            "Bulan Ke-1": rec["bulan1"], "Bulan Ke-2": rec["bulan2"], "Bulan Ke-3": rec["bulan3"],
            "Status": rec["status"],
            "Detail Heading": "-", "Detail 1": "-", "Detail 2": "-",
            "Status Komitmen": "-", "Tanggal Kegiatan": "-", "Catatan Laporan": "-",
        }
        # detail laporan utk komponen SEKOLAH / LANSIA via tombol Bulan Ke-1
        if any(k in rec["komponen"].upper() for k in komponen_target):
            laporan = await klik_detail_komponen(page, dialog, rec["_tr_idx"])
            if laporan:
                det = await baca_laporan(page, laporan)
                sheet2.update(det)
                await tutup_laporan(page, laporan)
                await wait_loading_hidden(page, timeout=10_000)
        hasil_komponen.append(sheet2)

    # tutup dialog komponen
    await tutup_semua_dialog(page, attempts=2)
    return pengurus, hasil_komponen


async def run():
    resume = "--resume" in sys.argv
    test_mode = "--test3" in sys.argv
    test20_mode = "--test20" in sys.argv

    bm = BrowserManager()
    if not await bm.ensure_chrome("https://siks.kemensos.go.id/pkh/bnba-pendamping-verifikasi-komitmen"):
        raise RuntimeError("Chrome tidak siap, bot dihentikan.")
    page = await bm.connect()
    await pastikan_di_halaman_verkom(page)

    console.print("[bold green]ROBOT SIKS-NG [Opsi 2] Verifikasi Komitmen PKH[/bold green]")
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
        input("Tekan [ENTER] untuk MEMULAI (pastikan sudah di tabel verifikasi-komitmen)...")

    hasil_pengurus = []
    hasil_komponen = []
    total_data_diambil = 0
    halaman_ke = 1
    max_row_global = 3 if test_mode else (20 if test20_mode else None)

    while True:
        await tutup_semua_dialog(page)
        console.print(f"\n--- Halaman {halaman_ke} ---")

        # 1. Kumpulkan semua row (scroll vertikal + horizontal penuh)
        rows = await scroll_datagrid_kumpulkan_rows(
            page, KOM["datagrid"]["scroller"], KOM["datagrid"]["row"]
        )
        info = await info_pagination_datagrid(page, KOM["datagrid"]["pagination"])
        if info:
            expected = info["end"] - info["start"] + 1
            if len(rows) < expected:
                console.print(f"[yellow]Baris terkumpul {len(rows)} < harapan {expected}, scroll ulang...[/yellow]")
                rows = await scroll_datagrid_kumpulkan_rows(
                    page, KOM["datagrid"]["scroller"], KOM["datagrid"]["row"], step_px=60, delay_ms=180
                )
            console.print(f"[cyan]Halaman {halaman_ke}: {info['start']}-{info['end']} of {info['total']} ({len(rows)} baris ditangkap)[/cyan]")
        else:
            console.print(f"[cyan]Halaman {halaman_ke}: {len(rows)} baris ditangkap[/cyan]")

        # 2. Proses tiap row (anchor data-rowindex, scroll into view dulu)
        for idx in range(len(rows)):
            if max_row_global is not None and len(hasil_pengurus) >= max_row_global:
                break
            total_data_diambil += 1
            print(f"[{total_data_diambil}] ", end="")
            row_sel = f"{KOM['datagrid']['row']}[data-rowindex=\"{idx}\"]"
            try:
                loc = page.locator(row_sel)
                await loc.scroll_into_view_if_needed(timeout=3000)
            except:
                pass
            await page.wait_for_timeout(300)
            try:
                res = await proses_satu_row(page, row_sel, total_data_diambil)
            except Exception as e:
                logger.error(f"Error row {total_data_diambil}: {e}")
                console.print(f"[bold red]Skip row {total_data_diambil} (error)[/bold red]")
                await tutup_semua_dialog(page, attempts=2)
                res = None
            if res:
                pengurus, komp = res
                hasil_pengurus.append(pengurus)
                hasil_komponen.extend(komp)
                print(f"{pengurus['Nama Pengurus']} ({len(komp)} komponen) OK")
                # delay acak anti-ratelimit
                await page.wait_for_timeout(random.randint(int(CFG["bot"]["delay_min"]*1000), int(CFG["bot"]["delay_max"]*1000)))
                save_checkpoint(halaman_ke, idx+1, total_data_diambil)

        # backup tiap akhir halaman
        if hasil_pengurus:
            print(f"   [Backup] Halaman {halaman_ke} -> backup overwrite")
            save_komitmen(hasil_pengurus, hasil_komponen, overwrite_backup=True)

        if test_mode:
            console.print("[TEST selesai] Simpan output test...")
            save_komitmen(hasil_pengurus, hasil_komponen, suffix="TEST")
            break
        if max_row_global is not None and len(hasil_pengurus) >= max_row_global:
            console.print(f"[yellow]Batas test {max_row_global} row tercapai[/yellow]")
            break

        # 3. Pindah halaman (auto) - tabel sudah di-scroll habis (vertikal+horizontal)
        #    Strategi: klik next -> verifikasi benar-benar berpindah (footer & baris pertama).
        #    Tidak mengandalkan deteksi disabled (fluktuatif saat DataGrid loading).
        next_btn_sel = f"button[aria-label='{KDG['next_page_btn']}']"
        before_info = await info_pagination_datagrid(page, KDG["pagination"])
        before_first = await first_row_id(page, KDG["row"])

        console.print("[bold green]Pindah ke halaman berikutnya (auto, tanpa captcha)...[/bold green]")
        if not await klik_next_page(page, next_btn_sel):
            console.print(f"[bold yellow]Tombol next tidak ter-klik, anggap halaman terakhir.[/bold yellow]")
            break
        await page.wait_for_timeout(2500)
        await wait_loading_hidden(page, timeout=15_000)

        def sama_dengan_sebelumnya(info, first):
            kembali = False
            if info and before_info and info["start"] == before_info["start"] and info["end"] == before_info["end"]:
                kembali = True
            if first and before_first and first == before_first:
                kembali = True
            return kembali

        after_info = await info_pagination_datagrid(page, KDG["pagination"])
        after_first = await first_row_id(page, KDG["row"])
        if sama_dengan_sebelumnya(after_info, after_first):
            # mungkin loading transien: coba sekali lagi setelah jeda
            await page.wait_for_timeout(3000)
            await klik_next_page(page, next_btn_sel)
            await page.wait_for_timeout(2500)
            after_info = await info_pagination_datagrid(page, KDG["pagination"])
            after_first = await first_row_id(page, KDG["row"])
            if sama_dengan_sebelumnya(after_info, after_first):
                console.print(f"[bold yellow]Halaman terakhir tercapai, selesai![/bold yellow]")
                break
        halaman_ke += 1

    save_final_komitmen(hasil_pengurus, hasil_komponen)
    console.print(f"[bold green]SELESAI! File: DATA_VERKOM_DDMMYYYY_HHMM_{len(hasil_pengurus)}.xlsx[/bold green]")
    await bm.disconnect()