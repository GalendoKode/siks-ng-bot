"""Helper bersama Opsi 1 & 2 - dialog close, scroll DataGrid virtual, unmask"""

# selector dialog modal (MUI) - dipakai Opsi 1 & 2
DIALOG_SELECTOR = "div.MuiDialog-root.MuiModal-root"

async def tutup_semua_dialog(page, attempts=3, click_outside=True, wait_after=500):
    """Tutup semua dialog MUI yang terbuka (ESC berulang + klik di luar)"""
    for _ in range(attempts):
        try:
            semua_dialog = page.locator(DIALOG_SELECTOR)
            if await semua_dialog.count() > 0:
                for d in range(await semua_dialog.count()):
                    if await semua_dialog.nth(d).is_visible():
                        await page.keyboard.press("Escape")
                        await page.wait_for_timeout(400)
                if click_outside:
                    await page.mouse.click(10, 10)
                    await page.wait_for_timeout(250)
        except:
            pass
    await page.wait_for_timeout(wait_after)


async def klik_dan_tunggu_modal(page, target, timeout_selector=5000, loading_timeout=15000, wait_loading_hidden_fn=None):
    """Klik elemen lalu tunggu dialog MUI muncul + loading hilang. Return True jika dialog muncul."""
    before = await page.locator(DIALOG_SELECTOR).count()
    try:
        await target.click(timeout=5000)
    except Exception:
        return False
    try:
        await page.locator(DIALOG_SELECTOR).last.wait_for(state="visible", timeout=timeout_selector)
    except:
        await page.wait_for_timeout(1500)
    if wait_loading_hidden_fn:
        try:
            await wait_loading_hidden_fn(page, timeout=loading_timeout)
        except:
            pass
    after = await page.locator(DIALOG_SELECTOR).count()
    return after > before


async def scroll_datagrid_kumpulkan_rows(page, scroller_sel, row_sel, step_px=130, delay_ms=130):
    """Kumpulkan SEMUA baris DataGrid pada halaman ini.
    Scroll vertikal penuh + horizontal penuh (virtual scroll), union per data-id.
    Return list dict: {id, idx, fields:{field:text}} urut sesuai data-rowindex.
    """
    return await page.evaluate("""async ({scroller_sel, row_sel, step_px, delay_ms}) => {
        const sc = document.querySelector(scroller_sel);
        const sleep = ms => new Promise(r=>setTimeout(r, ms));
        const rowsMap = new Map();
        const grab = () => {
            document.querySelectorAll(row_sel).forEach(rw => {
                const id = rw.getAttribute('data-id') || ('row_'+(rw.getAttribute('data-rowindex')||'x'));
                const idx = rw.getAttribute('data-rowindex');
                if (!rowsMap.has(id)) rowsMap.set(id, {id, idx, fields:{}});
                rw.querySelectorAll('[data-field]').forEach(c => {
                    const f = c.getAttribute('data-field');
                    if (!f) return;
                    const t = (c.innerText||'').trim();
                    if (t) rowsMap.get(id).fields[f] = t;
                });
            });
        };
        grab();
        if (sc) {
            sc.scrollLeft = 0;
            sc.scrollTop = 0;
            await sleep(delay_ms);
            const vtotal = sc.scrollHeight - sc.clientHeight;
            for (let pos=0; pos<=vtotal+1; pos+=step_px) {
                sc.scrollTop = pos;
                await sleep(delay_ms);
                grab();
            }
            const htotal = sc.scrollWidth - sc.clientWidth;
            for (let pos=0; pos<=htotal+1; pos+=step_px) {
                sc.scrollLeft = pos;
                await sleep(delay_ms);
                grab();
            }
            sc.scrollLeft = 0;
            sc.scrollTop = 0;
            await sleep(delay_ms);
            grab();
        }
        const arr = [...rowsMap.values()];
        arr.sort((a,b)=> (Number(a.idx)||0) - (Number(b.idx)||0));
        return arr;
    }""", {"scroller_sel": scroller_sel, "row_sel": row_sel, "step_px": step_px, "delay_ms": delay_ms})


async def info_pagination_datagrid(page, pagination_sel):
    """Baca footer pagination DataGrid -> dict {range_start, range_end, total} atau None"""
    return await page.evaluate("""(sel) => {
        const f = document.querySelector(sel);
        if (!f) return null;
        const t = f.innerText || '';
        const m = t.match(/(\\d+)[\\s\\u2013\\-]+(\\d+)\\s+of\\s+(\\d+)/);
        if (!m) return null;
        return {start: Number(m[1]), end: Number(m[2]), total: Number(m[3])};
    }""", pagination_sel)


async def unmask_cell(page, row_selector, field, hover_delay_ms=400):
    """Unmask data di cell DataGrid via hover (NIK/NoKK). Return teks baris pertama."""
    loc = page.locator(f"{row_selector} [data-field='{field}']").first
    try:
        await loc.hover(timeout=1500)
        await page.wait_for_timeout(hover_delay_ms)
        txt = (await loc.inner_text()).strip()
        return txt.split("\n")[0].strip()
    except:
        pass
    try:
        txt = (await loc.inner_text()).strip()
        return txt.split("\n")[0].strip()
    except:
        return "-"


async def unmask_text_element(page, locator, hover_delay_ms=400):
    """Unmask teks elemen (th/p) yang masih **** via hover. Return teks elemen."""
    try:
        await locator.hover(timeout=1500)
        await page.wait_for_timeout(hover_delay_ms)
    except:
        pass
    try:
        return (await locator.inner_text()).strip()
    except:
        return "-"


async def cek_next_page_disabled(page, next_sel, retries=3, delay_ms=400):
    """True jika tombol next page disabled/absent (halaman terakhir).
    Retry kecil untuk hindari state loading DataGrid yang transien."""
    for attempt in range(retries):
        try:
            loc = page.locator(next_sel)
            if await loc.count() == 0:
                return True
            first = loc.first
            if await first.get_attribute("aria-disabled") == "true":
                return True
            if await first.is_disabled():
                return True
            return False
        except:
            if attempt == retries - 1:
                return True
        await page.wait_for_timeout(delay_ms)
    return True


async def klik_next_page(page, next_sel, retries=3, delay_ms=500, force_fallback=True):
    """Klik tombol next page. Playwright click dulu, fallback JS click.
    JS click terbukti lebih andal di halaman ini (Playwright click gagal di halaman 2+)."""
    for attempt in range(retries):
        loc = page.locator(next_sel)
        try:
            if await loc.count() == 0:
                return False
            first = loc.first
            if not (await first.is_disabled() or await first.get_attribute("aria-disabled") == "true"):
                await first.click(timeout=4000)
                return True
        except Exception:
            pass
        if force_fallback:
            try:
                found = await page.evaluate(
                    """(sel)=>{const b=document.querySelector(sel);
                      if(!b) return JSON.stringify({found:false});
                      const st={found:true, dis:b.disabled, aria:b.getAttribute('aria-disabled')};
                      b.click(); return JSON.stringify(st);}""",
                    next_sel,
                )
                if found and '"found":true' in found:
                    return True
            except Exception:
                pass
        if attempt < retries - 1:
            await page.wait_for_timeout(delay_ms)
    return False


async def first_row_id(page, row_sel):
    """data-id baris pertama DataGrid (untuk verifikasi halaman berpindah)."""
    try:
        r = page.locator(row_sel).first
        if await r.count() > 0:
            return await r.get_attribute("data-id")
    except:
        pass
    return None