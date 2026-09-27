"""Parsers Opsi 3 - Riwayat Bansos (V3.2).
Alur per baris: klik row -> dialog "Informasi Keluarga" (d0) -> scroll sampai
section "Program Bansos Aktif" render (lazy) -> klik <p>Lihat Riwayat Bansos</p>
-> dialog "Riwayat Bansos" (d1) -> iterasi 8 tab program, baca tabel per tab.
"""
import yaml
from src.parsers_v2 import wait_loading_hidden
from src.dialog import unmask_text_element

with open("selectors.yaml") as f:
    SEL = yaml.safe_load(f)

DIALOG_SEL = "div.MuiDialog-root.MuiModal-root"
RW = SEL["riwayat_bantuan"]


async def bersihkan_overlay(page):
    """Bersihkan tooltip/mask (hasil hover unmask) sebelum klik.
    HANYA menjauhkan mouse - JANGAN tekan Escape (bakal menutup dialog d0/d1)."""
    try:
        await page.mouse.move(5, 5)
        await page.wait_for_timeout(300)
    except:
        pass


async def bersihkan_alert_kesalahan(page):
    """Tutup alert 'Peringatan: Terjadi kesalahan pada server (kode N). Silakan coba
    beberapa saat lagi.' (dialog tanpa X, hanya tombol 'Tutup').
    Server SIKS-NG flaky (jaringan/load), alert ini macet kalau tidak ditutup dan
    memblokir semua klik berikutnya. Return True jika ada alert yang ditutup."""
    try:
        for _ in range(2):
            dlg = page.locator(DIALOG_SEL)
            cnt = await dlg.count()
            found = False
            for d in range(cnt - 1, -1, -1):
                try:
                    teks = (await dlg.nth(d).inner_text(timeout=1500)) or ""
                except:
                    continue
                if ("Peringatan" in teks or "Terjadi kesalahan" in teks or "coba beberapa saat" in teks):
                    btn = dlg.nth(d).locator("button:visible").first
                    if await btn.count() > 0:
                        try:
                            await btn.click(timeout=2000)
                        except Exception:
                            await dlg.nth(d).locator("button").first.click(force=True)
                        found = True
                        await page.wait_for_timeout(600)
                        break
            if not found:
                break
    except:
        pass


async def klik_js_force(locator, index=-1):
    """Klik elemen via JS (anti-overlay): panggil .click() pada elemen terdekat yg bisa
    menerima klik. Fallback ke klik asli elemen. Return True jika berhasil."""
    try:
        el = locator.nth(index)
        if await el.count() == 0:
            return False
        ok = await el.evaluate(
            """(el) => {
                const target = el.closest('[role=tab],[role=button],button,a') || el;
                target.click();
                return true;
            }"""
        )
        return bool(ok)
    except Exception:
        return False


def bersih_cell(text):
    """Gabungkan baris multi-line dalam satu cell menjadi satu baris."""
    if not text:
        return "-"
    parts = [ln.strip() for ln in str(text).split("\n") if ln.strip()]
    return " | ".join(parts) if parts else "-"


async def scroll_dialog_semua(page, dialog, rounds=5, delay_ms=220):
    """Scroll SEMUA container scrollable di dalam dialog ke posisi terbawah.
    Konten dialog dirender lazy; tanpa scroll section bawah tidak muncul."""
    for _ in range(rounds):
        await dialog.evaluate("""(root) => {
            const els = [root, ...root.querySelectorAll('*')];
            for (const b of els) {
                if (b.scrollHeight - b.clientHeight > 8) b.scrollTop = b.scrollHeight;
                if (b.scrollWidth - b.clientWidth > 8) b.scrollLeft = b.scrollWidth;
            }
        }""")
        await page.wait_for_timeout(delay_ms)


async def scroll_dialog_keposisi_atas(page, dialog):
    """Reset semua container scrollable dialog ke posisi atas.
    WAJIB sebelum baca header: dialog ter-virtualisasi, posisi bawah
    membuat konten header atas di-unmount (header terbaca '-' / 'Rp 0')."""
    await dialog.evaluate("""(root) => {
        const els = [root, ...root.querySelectorAll('*')];
        for (const b of els) {
            if (b.scrollHeight - b.clientHeight > 8) b.scrollTop = 0;
        }
    }""")
    await page.wait_for_timeout(150)


async def tutup_semua_dialog_rajin(page):
    """Tutup semua dialog via tombol close (X) dari belakang ke depan, fallback
    button inner visible (untuk alert 'Peringatan/Terjadi kesalahan' tanpa X),
    lalu Escape. Verifikasi benar-benar nol."""
    for _ in range(4):
        dlg = page.locator(DIALOG_SEL)
        cnt = await dlg.count()
        if cnt == 0:
            break
        for d in range(cnt - 1, -1, -1):
            try:
                x = dlg.nth(d).locator("button[aria-label='close'], button[aria-label='Close']").first
                if await x.count() > 0:
                    await x.click(timeout=2000)
                else:
                    b = dlg.nth(d).locator("button:visible").first
                    if await b.count() > 0:
                        await b.first.click(timeout=2000)
                    else:
                        await page.keyboard.press("Escape")
                await page.wait_for_timeout(350)
            except:
                pass
        try:
            if await page.locator(DIALOG_SEL).count() > 0:
                await page.keyboard.press("Escape")
                await page.wait_for_timeout(400)
        except:
            pass
    await bersihkan_alert_kesalahan(page)
    await page.wait_for_timeout(300)


def field_atau_td(locator):
    """Pilih sel pertama baris (hindari tombol aksi di kanan: Salin No KK/NIK)."""
    return locator.locator("td,th").first


async def scroll_sampai(page, locator_root, target, max_rounds=8):
    """Scroll dialog sampai `target` (locator) muncul di DOM. Return True jika ketemu."""
    for _ in range(max_rounds):
        try:
            if await target.count() > 0:
                return True
        except:
            pass
        await scroll_dialog_semua(page, locator_root)
    try:
        return await target.count() > 0
    except:
        return False


async def open_dialog_detail(page, row_locator):
    """Klik baris -> tunggu dialog "Informasi Keluarga" terbuka.
    Setelah terbuka, scroll container dialog KEMBALI ke atas (posisi bawah dari
    baris sebelumnya membuat header atas di-unmount -> header terbaca '-')."""
    try:
        await row_locator.scroll_into_view_if_needed(timeout=4000)
    except:
        pass
    await bersihkan_alert_kesalahan(page)
    await bersihkan_overlay(page)
    d0 = None
    for attempt in range(2):
        try:
            try:
                await row_locator.click(timeout=6000)
            except Exception:
                # retry: klik sel pertama (hindari tombol aksi di kanan)
                await field_atau_td(row_locator).click(timeout=6000)
            dlg = page.locator(DIALOG_SEL)
            await dlg.first.wait_for(state="visible", timeout=9000)
            d0 = dlg.first
            break
        except Exception:
            # interceptor dialog -> tutup & retry sekali
            try:
                await page.keyboard.press("Escape")
                await page.wait_for_timeout(800)
                await page.mouse.click(10, 10)
                await page.wait_for_timeout(400)
            except:
                pass
            if attempt == 1:
                return None
    try:
        await wait_loading_hidden(page, timeout=15000)
    except:
        pass
    try:
        await scroll_dialog_keposisi_atas(page, d0)
    except:
        pass
    return d0


async def ambil_nik_kepala(page, d0):
    """NIK Kepala Keluarga dari section Anggota Keluarga (hover unmask).
    Scroll d0 sampai row anggota ter-render, lalu baca. Return NIK atau '-'."""
    try:
        rows = d0.locator(RW["row_selector"] + ".MuiTableRow-hover")
        if not await scroll_sampai(page, d0, rows.first, max_rounds=6):
            return "-"
        n = await rows.count()
        for i in range(n):
            row = rows.nth(i)
            try:
                hub = await row.locator("xpath=.//h6[contains(text(),'Hubungan')]/following::p[1]").first.inner_text(timeout=1500)
            except:
                hub = ""
            if "Kepala Keluarga" in hub:
                nik_loc = row.locator("xpath=.//h6[contains(text(),'NIK')]/following::p[1]").first
                if await nik_loc.count() > 0:
                    nik = await unmask_text_element(page, nik_loc)
                    if nik and "***" not in nik:
                        return bersih_cell(nik)
                break
    except Exception:
        pass
    return "-"


async def buka_riwayat_bansos(page, d0, curr_total=0):
    """Scroll d0 ke bawah sampai tombol 'Lihat Riwayat Bansos' muncul lalu klik.
    Klik via JS (anti-overlay tooltip hasil hover unmask). Return locator d1 atau None."""
    btn = d0.locator(f"p:has-text('{RW['button_riwayat_text']}')")
    if not await scroll_sampai(page, d0, btn, max_rounds=8):
        print(f"   [riwayat] tombol '{RW['button_riwayat_text']}' tak muncul (scroll habis) -> 0 riwayat", flush=True)
        return None
    await bersihkan_alert_kesalahan(page)
    await bersihkan_overlay(page)
    if not await klik_js_force(btn):
        try:
            await btn.last.click(timeout=4000, force=True)
        except Exception:
            print(f"   [riwayat] klik tombol gagal -> 0 riwayat", flush=True)
            return None
    await page.wait_for_timeout(2500)
    await wait_loading_hidden(page, timeout=15000)
    n_dialog = await page.locator(DIALOG_SEL).count()
    if n_dialog < 2:
        print(f"   [riwayat] d1 (Riwayat Bansos) tidak terbuka -> 0 riwayat", flush=True)
        try:
            await page.screenshot(path=f"logs/error_riwayat_d1_{curr_total}.png", timeout=5000)
        except:
            pass
        return None
    return page.locator(DIALOG_SEL).last


async def klik_tab_riwayat(page, d1, tabname, tab_delay=1500):
    """Klik tab program di d1 (JS click anti-overlay). Return True jika berhasil."""
    tab = d1.locator(RW["tab_selector"]).filter(has_text=tabname).first
    await bersihkan_overlay(page)
    try:
        if await tab.count() == 0:
            return False
        if not await klik_js_force(tab):
            await tab.click(timeout=4000, force=True)
        await page.wait_for_timeout(tab_delay)
        await wait_loading_hidden(page, timeout=10000)
        return True
    except Exception:
        return False


async def ambil_rows_tab(page, d1, tabname, tab_delay=1500):
    """Baca tabel riwayat pada tab program aktif di d1.
    Server flaky kadang memunculkan alert 'Terjadi kesalahan' saat ganti tab ->
    alert di-dismiss lalu tab diklik ulang sekali. Return None jika tab kosong/tiada."""
    for _ in range(2):
        await bersihkan_alert_kesalahan(page)
        if await klik_tab_riwayat(page, d1, tabname, tab_delay):
            break
    else:
        return None
    try:
        teks = (await d1.inner_text()) or ""
    except:
        teks = ""
    if RW["empty_text"].lower() in teks.lower():
        return None
    # alert muncul TEPAT saat baca? buang & coba sekali lagi
    if "Terjadi kesalahan" in teks or "coba beberapa saat" in teks:
        await bersihkan_alert_kesalahan(page)
        await page.wait_for_timeout(tab_delay)
        await wait_loading_hidden(page, timeout=10000)
        if not await klik_tab_riwayat(page, d1, tabname, tab_delay):
            return None
        try:
            teks = (await d1.inner_text()) or ""
        except:
            teks = ""
    # header tabel (deteksi kolom runtime) - ingat index asli utk mapping sel
    try:
        raw_headers = await d1.locator(RW["head_selector"]).all_inner_texts()
        raw_headers = [bersih_cell(h) for h in raw_headers]
    except:
        raw_headers = []
    kept = [(i, h) for i, h in enumerate(raw_headers) if h not in RW["skip_columns"]]
    try:
        rows = await d1.locator(RW["row_selector"]).evaluate_all(
            "els => els.map(tr => [...tr.querySelectorAll('th,td')].map(x => (x.innerText||'').trim()))"
        )
    except Exception:
        rows = []
    hasil = []
    for cells in rows:
        if not cells:
            continue
        if kept:
            row = {}
            for i, h in kept:
                row[h] = bersih_cell(cells[i]) if i < len(cells) else "-"
            hasil.append(row)
        else:
            # fallback tanpa header: gabung semua cell
            row = {}
            for j, c in enumerate(cells):
                row[f"Kolom {j+1}"] = bersih_cell(c)
            hasil.append(row)
    return hasil