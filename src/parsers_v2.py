"""Parsers V2.1 - SIKS-NG New UI 2026-08-30 dialog row-click"""
import re
import yaml

with open("selectors.yaml") as f:
    SEL = yaml.safe_load(f)

async def wait_loading_hidden(page, timeout=15000):
    for xpath in SEL["loading"]["xpaths"]:
        try:
            loc = page.locator(f"xpath={xpath}")
            if await loc.count() > 0:
                await loc.first.wait_for(state="hidden", timeout=timeout)
                await page.wait_for_timeout(500)
        except:
            pass

async def ambil_data_header_new(page):
    """Ambil header dari dialog - NEW UI 2026-08-30 dialog p indices"""
    dialog = page.locator(SEL["header"]["dialog_selector"]).first
    data = {}
    try:
        ps = dialog.locator("p")
        # p0 Nama Kepala, p1 No KK (masked need hover), p2 Prov, p3 Kab, p4 Kec, p5 Kelurahan, p6 Alamat, p7 RT, p8 RW
        if await ps.count() >= 9:
            data["Nama Kepala"] = (await ps.nth(0).inner_text()).strip()
            # No KK hover to unmask
            no_kk_loc = ps.nth(1)
            try:
                await no_kk_loc.hover()
                await page.wait_for_timeout(400)
            except:
                pass
            data["No KK"] = (await no_kk_loc.inner_text()).strip()
            prov = (await ps.nth(2).inner_text()).strip()
            kab = (await ps.nth(3).inner_text()).strip()
            kec = (await ps.nth(4).inner_text()).strip()
            kel = (await ps.nth(5).inner_text()).strip()
            alamat = (await ps.nth(6).inner_text()).strip()
            rt = (await ps.nth(7).inner_text()).strip()
            rw = (await ps.nth(8).inner_text()).strip()
            data["Alamat"] = f"{alamat}, {kel}, {kec}, {kab}, {prov} RT{rt}/RW{rw}"
            data["Provinsi"] = prov
            data["Kabupaten"] = kab
            data["Kecamatan"] = kec
            data["Kelurahan"] = kel
            data["RT"] = rt
            data["RW"] = rw
        else:
            data["No KK"] = "-"
            data["Nama Kepala"] = "-"
            data["Alamat"] = "-"
    except:
        data["No KK"] = data.get("No KK","-")
        data["Nama Kepala"] = data.get("Nama Kepala","-")
        data["Alamat"] = "-"
    # Desil - NASIONAL h4
    data["Desil"] = "-"
    for xp in SEL["header"]["desil"]:
        try:
            loc = dialog.locator(f"xpath={xp}")
            if await loc.count()>0:
                txt = await loc.first.inner_text()
                if txt.strip().isdigit():
                    data["Desil"] = txt.strip()
                    break
        except:
            continue
    # Total Bantuan Tahun Ini card - simpan sebagai string Rp
    try:
        total_loc = dialog.locator("xpath=//*[contains(text(), 'Total Bantuan Tahun Ini')]/following::h4[1]")
        if await total_loc.count()>0:
            data["Total Bantuan Tahun Ini"] = (await total_loc.first.inner_text()).strip().replace("\xa0"," ")
        else:
            data["Total Bantuan Tahun Ini"] = "-"
    except:
        data["Total Bantuan Tahun Ini"] = "-"
    try:
        sembako_loc = dialog.locator("xpath=//*[contains(text(), 'Sembako')]/following::p[1]")
        # lebih spesifik: cari Sembako di dalam card yang sama
        # ambil p setelah span Sembako di dalam dialog
        sembako_candidates = dialog.locator("p.css-xalyus")
        if await sembako_candidates.count() >= 2:
            data["Total Sembako"] = (await sembako_candidates.nth(0).inner_text()).strip().replace("\xa0"," ")
            data["Total PKH"] = (await sembako_candidates.nth(1).inner_text()).strip().replace("\xa0"," ")
        else:
            data["Total Sembako"] = "-"
            data["Total PKH"] = "-"
    except:
        data["Total Sembako"] = "-"
        data["Total PKH"] = "-"
    data["NIK Kepala"] = "-"
    return data

async def ambil_anggota_keluarga_new(page, no_kk_induk, nama_kepala_induk):
    """NEW UI: tiap row adalah tr.MuiTableRow-hover dengan div fields"""
    list_anggota = []
    try:
        dialog = page.locator(SEL["anggota"]["dialog_selector"])
        # rows inside dialog
        rows = dialog.locator(SEL["anggota"]["row_selector"])
        n = await rows.count()
        print(f"({n} anggota).. ", end="")
        for i in range(n):
            row = rows.nth(i)
            # Extract via h6 labels
            try:
                nama = await row.locator("xpath=.//h6[contains(text(),'Nama Lengkap')]/following::p[1]").first.inner_text() if await row.locator("xpath=.//h6[contains(text(),'Nama Lengkap')]").count()>0 else "-"
            except:
                nama = "-"
            try:
                hubungan = await row.locator("xpath=.//h6[contains(text(),'Hubungan')]/following::p[1]").first.inner_text() if await row.locator("xpath=.//h6[contains(text(),'Hubungan')]").count()>0 else "-"
            except:
                hubungan = "-"
            try:
                nik = await row.locator("xpath=.//h6[contains(text(),'NIK')]/following::p[1]").first.inner_text() if await row.locator("xpath=.//h6[contains(text(),'NIK')]").count()>0 else "-"
            except:
                nik = "-"
            try:
                pekerjaan = await row.locator("xpath=.//h6[contains(text(),'Pekerjaan')]/following::p[1]").first.inner_text() if await row.locator("xpath=.//h6[contains(text(),'Pekerjaan')]").count()>0 else "-"
            except:
                pekerjaan = "-"
            try:
                status = await row.locator("xpath=.//h6[contains(text(),'Status')]/following::div[1]//span").first.inner_text() if await row.locator("xpath=.//h6[contains(text(),'Status')]").count()>0 else "-"
            except:
                status = "-"

            # Hover attempt for unmask (if still ****)
            if "***" in nik:
                try:
                    nik_loc = row.locator("xpath=.//h6[contains(text(),'NIK')]/following::p[1]").first
                    await nik_loc.hover(timeout=1000)
                    await page.wait_for_timeout(400)
                    await nik_loc.dispatch_event("mouseover")
                    nik_try = await nik_loc.inner_text()
                    if "***" not in nik_try:
                        nik = nik_try
                except:
                    pass

            data = {
                "No KK": no_kk_induk,
                "Nama Kepala KK": nama_kepala_induk,
                "NIK Anggota": nik.strip() if isinstance(nik,str) else nik,
                "Nama Anggota": nama.strip() if isinstance(nama,str) else nama,
                "Hubungan Keluarga": hubungan.strip() if isinstance(hubungan,str) else hubungan,
                "Pekerjaan Utama": pekerjaan.strip() if isinstance(pekerjaan,str) else pekerjaan,
                "Status Keaktifan": status.strip() if isinstance(status,str) else status,
            }
            list_anggota.append(data)
    except Exception as e:
        print(f"(ERROR ANGGOTA NEW: {e}) ", end="")
    return list_anggota

async def ambil_bansos_dialog(page):
    """Bansos di dialog: DataGrid PBI JKN etc."""
    try:
        dialog = page.locator(SEL["header"]["dialog_selector"])
        # DataGrid cells
        bansos_texts = []
        # Cari grid Program Bansos Aktif
        grid = dialog.locator("div.MuiDataGrid-virtualScroller")
        if await grid.count()>0:
            rows = dialog.locator("div.MuiDataGrid-row")
            n = await rows.count()
            for i in range(n):
                row = rows.nth(i)
                try:
                    periode = await row.locator("div[data-field='periode'] p").first.inner_text() if await row.locator("div[data-field='periode']").count()>0 else ""
                    program = await row.locator("div[data-field='program'] p").first.inner_text() if await row.locator("div[data-field='program']").count()>0 else ""
                    nilai = await row.locator("div[data-field='nilai'] p").first.inner_text() if await row.locator("div[data-field='nilai']").count()>0 else "-"
                    status = await row.locator("div[data-field='statusTransaksi'] span").first.inner_text() if await row.locator("div[data-field='statusTransaksi']").count()>0 else ""
                    bansos_texts.append(f"[{periode}] {program} - Rp {nilai} | {status}")
                except:
                    continue
        if not bansos_texts:
            return "-"
        return " | ".join(bansos_texts)
    except Exception as e:
        return f"Error: {e}"
