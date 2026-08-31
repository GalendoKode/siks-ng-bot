"""Parsers - porting ROBOT_FINAL_V10.py logic ke Playwright"""
import re
import asyncio
import random
import yaml
from tenacity import retry, stop_after_attempt, wait_fixed

with open("selectors.yaml") as f:
    SEL = yaml.safe_load(f)

async def wait_loading_hidden(page, timeout=15000):
    """Port tunggu_loading_hilang (ROBOT_FINAL_V10.py:16)"""
    for xpath in SEL["loading"]["xpaths"]:
        try:
            loc = page.locator(f"xpath={xpath}")
            if await loc.count() > 0:
                await loc.first.wait_for(state="hidden", timeout=timeout)
                await page.wait_for_timeout(500)
        except:
            pass

async def ambil_data_header(page, label_text):
    """Port ambil_data_header (ROBOT_FINAL_V10.py:25)"""
    xpaths = SEL["header"].get(label_text.lower().replace(" ", "_"), [])
    # fallback ke label_text langsung
    if not xpaths:
        xpaths = [f"//*[contains(text(), '{label_text}')]/following-sibling::*[1]",
                  f"//*[contains(text(), '{label_text}')]/parent::*/following-sibling::*[1]//*[last()]"]
    for xp in xpaths:
        try:
            loc = page.locator(f"xpath={xp}")
            if await loc.count() > 0:
                txt = await loc.first.inner_text()
                if txt.strip():
                    return txt.strip()
        except:
            continue
    return "-"

async def klik_tab_by_role(page, keyword):
    """Port klik_tab_by_role (ROBOT_FINAL_V10.py:36) - pakai get_by_role lebih robust"""
    try:
        tabs = page.locator(SEL["bansos"]["tab_role"])
        count = await tabs.count()
        target = None
        for i in range(count):
            txt = await tabs.nth(i).inner_text()
            if keyword.upper() in txt.upper():
                target = tabs.nth(i)
                break
        if target:
            await target.click()
            await wait_loading_hidden(page)
            return True
        # fallback: get_by_role
        try:
            await page.get_by_role("tab", name=re.compile(keyword, re.I)).click(timeout=3000)
            await wait_loading_hidden(page)
            return True
        except:
            pass
        return False
    except:
        return False

async def ambil_bansos_umum(page, keyword_tab):
    """Port ambil_bansos_umum (ROBOT_FINAL_V10.py:53)"""
    try:
        if not await klik_tab_by_role(page, keyword_tab):
            return "SKIP (Tab Tdk Ketemu)"
        if await page.locator(f"xpath={SEL['bansos']['tidak_ada_riwayat_xpath']}").count() > 0:
            return "-"
        rows = page.locator(SEL["bansos"]["table_row"])
        n = await rows.count()
        data_list = []
        for i in range(n):
            row = rows.nth(i)
            cols = row.locator("td")
            c = await cols.count()
            if c >= 7:
                t0 = await cols.nth(0).inner_text()
                if "No. Kartu" in t0:
                    continue
                periode = (await cols.nth(2).inner_text()).strip()
                atas_nama = (await cols.nth(5).inner_text()).strip()
                nominal = (await cols.nth(6).inner_text()).strip()
                status = (await cols.nth(7).inner_text()).strip() if c > 7 else ""
                teks = f"[{periode}] {status} - Rp {nominal} (a.n {atas_nama})"
                data_list.append(teks)
        if not data_list:
            return "-"
        return " | ".join(data_list)
    except Exception as e:
        return f"Error: {e}"

async def ambil_bansos_pbi(page):
    """Port ambil_bansos_pbi (ROBOT_FINAL_V10.py:79)"""
    try:
        if not await klik_tab_by_role(page, "PBI"):
            return "SKIP (Tab Tdk Ketemu)"
        if await page.locator(f"xpath={SEL['bansos']['tidak_ada_riwayat_xpath']}").count() > 0:
            return "-"
        # tunggu header stabil (V10 loop 5x)
        for _ in range(5):
            try:
                headers = page.locator("table thead tr th")
                if await headers.count() > 0:
                    texts = [await headers.nth(i).inner_text() for i in range(await headers.count())]
                    text_header = " ".join(texts).upper()
                    if "NOMINAL" in text_header or "KARTU" in text_header:
                        await page.wait_for_timeout(500)
                    else:
                        break
            except:
                await page.wait_for_timeout(500)
        rows = page.locator(SEL["bansos"]["table_row"])
        n = await rows.count()
        data_list = []
        for i in range(n):
            row = rows.nth(i)
            cols = row.locator("td")
            c = await cols.count()
            if c >= 3:
                t0 = (await cols.nth(0).inner_text()).strip()
                if t0.isdigit() and len(t0) > 5:
                    continue
                awal = (await cols.nth(1).inner_text()).replace("\n", " ").strip()
                akhir = (await cols.nth(2).inner_text()).replace("\n", " ").strip()
                data_list.append(f"[{t0}] Awal: {awal} | Akhir: {akhir}")
        return " | ".join(data_list) if data_list else "-"
    except Exception as e:
        return f"Error: {e}"

async def ambil_anggota_keluarga(page, no_kk_induk, nama_kepala_induk):
    """Port ambil_anggota_keluarga (ROBOT_FINAL_V10.py:110) - hover NIK fix *****"""
    list_anggota = []
    try:
        # anchor robust
        target_table = None
        for xp in [SEL["anggota"]["table_anchor_xpath"]] + SEL["anggota"]["table_anchor_fallbacks"]:
            loc = page.locator(f"xpath={xp}")
            if await loc.count() > 0:
                target_table = loc.first
                break
        if not target_table:
            print("(WARN: tabel anggota tidak ketemu) ", end="")
            return list_anggota

        rows = target_table.locator(SEL["anggota"]["row_selector"])
        n = await rows.count()
        print(f"({n} anggota).. ", end="")

        for i in range(n):
            row = rows.nth(i)
            # coba th dulu, fallback td
            cols = row.locator(SEL["anggota"]["col_tag"])
            if await cols.count() < 8:
                cols = row.locator(SEL["anggota"]["col_tag_fallback"])
            if await cols.count() >= 8:
                sel_nik = cols.nth(SEL["anggota"]["nik_column_index"])
                # hover untuk unmask NIK (sensor ****) - retry 3x
                for attempt in range(3):
                    try:
                        await sel_nik.hover(timeout=2000)
                        await page.wait_for_timeout(SEL["anggota"]["hover_delay_ms"])
                        # fallback JS mouseover
                        await sel_nik.dispatch_event("mouseover")
                        await page.wait_for_timeout(200)
                    except:
                        pass
                    nik_text = (await sel_nik.inner_text()).strip()
                    if nik_text and "***" not in nik_text and len(nik_text) >= 10:
                        break
                    await page.wait_for_timeout(300)
                nik_text = (await sel_nik.inner_text()).strip()
                data = {
                    "No KK": no_kk_induk,
                    "Nama Kepala KK": nama_kepala_induk,
                    "NIK Anggota": nik_text,
                    "Nama Anggota": (await cols.nth(1).inner_text()).strip(),
                    "Hubungan Keluarga": (await cols.nth(2).inner_text()).strip(),
                    "Lapangan Usaha": (await cols.nth(3).inner_text()).strip(),
                    "Status Pekerjaan": (await cols.nth(4).inner_text()).strip(),
                    "Status Keaktifan": (await cols.nth(6).inner_text()).strip(),
                }
                # validasi NIK
                if "***" in data["NIK Anggota"]:
                    print(f"[WARN NIK sensor {data['NIK Anggota']}] ", end="")
                list_anggota.append(data)
    except Exception as e:
        print(f"(ERROR AMBIL ANGGOTA: {e}) ", end="")
    return list_anggota
