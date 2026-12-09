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

def _bersih(txt):
    """Rapikan teks: nbsp -> spasi, strip, jangan None."""
    return (txt or "").replace("\xa0", " ").strip()


async def _ambil_xpath(dialog, xpaths, validator=None):
    """Ambil teks pertama yang lolos validator dari daftar xpath (fallback berurutan)."""
    for xp in xpaths or []:
        try:
            loc = dialog.locator(f"xpath={xp}")
            n = await loc.count()
        except Exception:
            continue
        for i in range(min(n, 5)):
            try:
                txt = _bersih(await loc.nth(i).inner_text())
            except Exception:
                continue
            if txt and (validator is None or validator(txt)):
                return txt
    return None


async def ambil_data_header_new(page):
    """Header dialog "Informasi Keluarga" - UI 2026-12.

    Nilai diambil berbasis label (span/p label + sibling <p>), bukan urutan p,
    supaya tidak pecah saat web menambah/menggeser kartu.
    """
    dialog = page.locator(SEL["header"]["dialog_selector"]).first
    H = SEL["header"]
    fields = H.get("fields", {})
    data = {}

    async def label_value(label):
        xp = H["label_span_xpath"].format(label=label)
        try:
            loc = dialog.locator(f"xpath={xp}")
            if await loc.count() == 0:
                return "-"
            el = loc.first
            txt = _bersih(await el.inner_text())
            if "***" in txt:  # No KK disamarkan -> hover untuk membuka
                try:
                    await el.hover()
                    await page.wait_for_timeout(400)
                    txt2 = _bersih(await el.inner_text())
                    if "***" not in txt2:
                        txt = txt2
                except Exception:
                    pass
            return txt or "-"
        except Exception:
            return "-"

    data["Nama Kepala"] = await label_value(fields.get("nama_kepala", "Kepala Keluarga"))
    data["No KK"] = await label_value(fields.get("no_kk", "No. Kartu Keluarga"))
    data["Provinsi"] = await label_value(fields.get("provinsi", "Provinsi"))
    data["Kabupaten"] = await label_value(fields.get("kabupaten", "Kab / Kota"))
    data["Kecamatan"] = await label_value(fields.get("kecamatan", "Kecamatan"))
    data["Kelurahan"] = await label_value(fields.get("kelurahan", "Kelurahan"))
    alamat = await label_value(fields.get("alamat", "Alamat"))
    rt_rw = await label_value(fields.get("rt_rw", "RT / RW"))

    if "/" in rt_rw:
        rt, rw = [x.strip() for x in rt_rw.split("/", 1)]
    else:
        rt, rw = "-", "-"
    data["RT"] = rt or "-"
    data["RW"] = rw or "-"
    data["Alamat"] = f"{alamat}, {data['Kelurahan']}, {data['Kecamatan']}, {data['Kabupaten']}, {data['Provinsi']} RT{data['RT']}/RW{data['RW']}"

    # Desil Nasional: wajib angka 1-10 (cegah tertukar dgn "Potensi Desil" 1-5)
    data["Desil"] = await _ambil_xpath(
        dialog, H.get("desil"), lambda t: t.isdigit() and 1 <= int(t) <= 10
    ) or "-"
    # Potensi Desil: rentang, mis. "1-5"
    data["Potensi Desil"] = await _ambil_xpath(
        dialog,
        H.get("potensi_desil"),
        lambda t: bool(re.fullmatch(r"\d+\s*[-\u2013]\s*\d+", t)) or t.isdigit(),
    ) or "-"
    # Status Perlinsos: teks bebas, tapi bukan sub-judul kartu
    data["Status Perlinsos"] = await _ambil_xpath(
        dialog,
        H.get("status_perlinsos"),
        lambda t: not t.lower().startswith("status kelayakan"),
    ) or "-"

    # Total bantuan card (nilai harus berawalan Rp)
    def _rupiah(t):
        return t.replace(" ", "").lower().startswith("rp")

    data["Total Bantuan Tahun Ini"] = await _ambil_xpath(
        dialog, H.get("total_bantuan"), _rupiah
    ) or "-"
    data["Total Sembako"] = await _ambil_xpath(dialog, H.get("total_sembako"), _rupiah) or "-"
    data["Total PKH"] = await _ambil_xpath(dialog, H.get("total_pkh"), _rupiah) or "-"
    data["Total PBI"] = await _ambil_xpath(dialog, H.get("total_pbi"), _rupiah) or "-"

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

async def _sel_grid(row, field):
    """Teks sel DataGrid berdasarkan data-field (kosong bila tidak ada)."""
    try:
        loc = row.locator(f"[data-field='{field}']")
        if await loc.count() == 0:
            return ""
        return _bersih(await loc.first.inner_text())
    except Exception:
        return ""


async def ambil_bansos_dialog(page):
    """Bansos di dialog: DataGrid "Program Bansos Aktif".

    Field: periode / program / nilai / statusTransaksi.
    Baris PBI biasanya tanpa periode, dan statusnya berisi keterangan panjang.
    Grid kosong menampilkan "Belum Ada Data" (tanpa .MuiDataGrid-row) -> "-".
    """
    try:
        dialog = page.locator(SEL["header"]["dialog_selector"]).first
        rows = dialog.locator(".MuiDataGrid-row")
        n = await rows.count()
        hasil = []
        for i in range(n):
            row = rows.nth(i)
            periode = await _sel_grid(row, "periode")
            program = await _sel_grid(row, "program")
            nilai = await _sel_grid(row, "nilai")
            status = await _sel_grid(row, "statusTransaksi")
            if not (program or nilai):
                continue
            bagian = program or "-"
            if nilai:
                bagian += f" - {nilai}" if nilai.lower().startswith("rp") else f" - Rp {nilai}"
            if periode:
                bagian = f"[{periode}] {bagian}"
            if status:
                bagian += f" | {status}"
            hasil.append(bagian)
        return " | ".join(hasil) if hasil else "-"
    except Exception as e:
        return f"Error: {e}"
