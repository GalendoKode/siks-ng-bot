import time
import pandas as pd
import os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# ==========================================
# BAGIAN 1: FUNGSI-FUNGSI LOGIKA (PERBAIKAN FOKUS DI ANGGOTA KELUARGA)
# ==========================================

def tunggu_loading_hilang(driver):
    """Menunggu 'Sedang memroses' ATAU 'Sedang memuat' hilang."""
    try:
        xpath_loading = "//*[contains(text(), 'memroses') or contains(text(), 'memuat')]"
        WebDriverWait(driver, 2).until(EC.presence_of_element_located((By.XPATH, xpath_loading)))
        WebDriverWait(driver, 15).until(EC.invisibility_of_element_located((By.XPATH, xpath_loading)))
        time.sleep(0.5)
    except: pass

def ambil_data_header(driver, label_text):
    try:
        xpath = f"//*[contains(text(), '{label_text}')]/following-sibling::*[1]"
        elemen = driver.find_elements(By.XPATH, xpath)
        if len(elemen) > 0: return elemen[0].text.strip()
        xpath_backup = f"//*[contains(text(), '{label_text}')]/parent::*/following-sibling::*[1]//*[last()]"
        elemen_backup = driver.find_elements(By.XPATH, xpath_backup)
        if len(elemen_backup) > 0: return elemen_backup[0].text.strip()
    except: pass
    return "-"

def klik_tab_by_role(driver, keyword):
    """Mencari tombol TAB berdasarkan role dan keyword (Paling akurat)."""
    try:
        tabs = driver.find_elements(By.CSS_SELECTOR, "[role='tab']")
        target_klik = None
        for tab in tabs:
            if keyword.upper() in tab.text.upper():
                target_klik = tab
                break
        
        if target_klik:
            driver.execute_script("arguments[0].click();", target_klik)
            tunggu_loading_hilang(driver)
            return True
        return False
    except: return False

def ambil_bansos_umum(driver, keyword_tab):
    try:
        if not klik_tab_by_role(driver, keyword_tab):
            return "SKIP (Tab Tdk Ketemu)" 

        if len(driver.find_elements(By.XPATH, "//*[contains(text(), 'Tidak Ada Riwayat')]")) > 0:
            return "-" 

        rows = driver.find_elements(By.CSS_SELECTOR, "table tbody tr")
        data_list = []
        for row in rows:
            cols = row.find_elements(By.TAG_NAME, "td")
            if len(cols) >= 7:
                if "No. Kartu" in cols[0].text: continue 
                
                periode = cols[2].text.strip()
                atas_nama = cols[5].text.strip()
                nominal = cols[6].text.strip()
                status = cols[7].text.strip()
                teks = f"[{periode}] {status} - Rp {nominal} (a.n {atas_nama})"
                data_list.append(teks)
        
        if not data_list: return "-"
        return " | ".join(data_list)
    except: return "Error"

def ambil_bansos_pbi(driver):
    try:
        if not klik_tab_by_role(driver, "PBI"): return "SKIP (Tab Tdk Ketemu)"
        if len(driver.find_elements(By.XPATH, "//*[contains(text(), 'Tidak Ada Riwayat')]")) > 0: return "-"
        
        header_ok = False
        for _ in range(5): 
            try:
                headers = driver.find_elements(By.CSS_SELECTOR, "table thead tr th")
                text_header = " ".join([h.text for h in headers]).upper()
                if "NOMINAL" in text_header or "KARTU" in text_header: time.sleep(0.5) 
                else:
                    header_ok = True; break
            except: time.sleep(0.5)
        
        if not header_ok: return "ERROR: Tabel Macet"
        
        rows = driver.find_elements(By.CSS_SELECTOR, "table tbody tr")
        data_list = []
        for row in rows:
            cols = row.find_elements(By.TAG_NAME, "td")
            if len(cols) >= 3:
                text_col_0 = cols[0].text.strip()
                if text_col_0.isdigit() and len(text_col_0) > 5: continue 
                nama, awal, akhir = text_col_0, cols[1].text.replace("\n", " "), cols[2].text.replace("\n", " ")
                data_list.append(f"[{nama}] Awal: {awal} | Akhir: {akhir}")
        
        return " | ".join(data_list) if data_list else "-"
    except: return "Error"

# --- FUNGSI ANGGOTA KELUARGA (FINAL V12 - Berdasarkan Header Unik) ---
def ambil_anggota_keluarga(driver, no_kk_induk, nama_kepala_induk):
    list_anggota = []
    try:
        # 1. Tentukan alamat unik tabel: Cari tabel yang punya header 'Hubungan Keluarga'
        # XPath ini artinya: "Cari elemen header <th> yang berisi teks 'Hubungan Keluarga',
        # lalu naik ke atas untuk menemukan elemen <table> induknya."
        xpath_tabel = "//th[contains(., 'Hubungan Keluarga')]/ancestor::table[1]"
        
        # 2. Tunggu sampai tabel tersebut benar-benar muncul
        WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.XPATH, xpath_tabel))
        )
        target_table = driver.find_element(By.XPATH, xpath_tabel)

        # 3. Ambil baris dari tabel yang sudah pasti benar
        rows = target_table.find_elements(By.CSS_SELECTOR, "tbody tr")
        print(f"({len(rows)} anggota).. ", end="")

        # 4. Loop dan hover NIK
        for row in rows:
            # Di HTML kamu, semua data ada di tag <th>, bukan <td>. Kita sesuaikan.
            cols = row.find_elements(By.TAG_NAME, "th") 
            if len(cols) >= 8: # Ada 8 kolom <th> di baris kamu
                sel_nik = cols[0]
                ActionChains(driver).move_to_element(sel_nik).perform()
                time.sleep(0.3) 

                data_anggota = {
                    "No KK": no_kk_induk, "Nama Kepala KK": nama_kepala_induk,
                    "NIK Anggota": sel_nik.text.strip(), "Nama Anggota": cols[1].text.strip(),
                    "Hubungan Keluarga": cols[2].text.strip(), "Lapangan Usaha": cols[3].text.strip(),
                    "Status Pekerjaan": cols[4].text.strip(), "Status Keaktifan": cols[6].text.strip()
                }
                list_anggota.append(data_anggota)
                
    except Exception as e:
        print(f"(ERROR AMBIL ANGGOTA: {e}) ", end="")
    return list_anggota

# ==========================================
# BAGIAN 2: PROGRAM UTAMA (Tidak Berubah)
# ==========================================

print("Menghubungkan ke Chrome...")
opt = Options()
opt.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
driver = webdriver.Chrome(options=opt)

print("="*50)
print("ROBOT FINAL V10 (FIX ANGGOTA KELUARGA)")
print("="*50)
input("Tekan [ENTER] untuk MEMULAI...")

hasil_utama = []
hasil_anggota = []

halaman_ke = 1
total_data_diambil = 0

while True: 
    rows = driver.find_elements(By.CSS_SELECTOR, "table tbody tr")
    jumlah_baris_hal_ini = len(rows)
    print(f"\n--- Memproses Halaman {halaman_ke} ({jumlah_baris_hal_ini} data) ---")

    for i in range(jumlah_baris_hal_ini):
        try:
            total_data_diambil += 1
            print(f"[{total_data_diambil}]", end=" ")
            
            rows = driver.find_elements(By.CSS_SELECTOR, "table tbody tr")
            if i >= len(rows): break
            row_sekarang = rows[i]
            
            # BUKA MODAL
            try:
                tombol = row_sekarang.find_element(By.CSS_SELECTOR, "span[aria-label='Lihat Detail'] button")
            except:
                tombol = row_sekarang.find_element(By.TAG_NAME, "button")
            driver.execute_script("arguments[0].click();", tombol)
            tunggu_loading_hilang(driver)
            
            # AMBIL DATA UTAMA
            data_utama = {
                "No Urut": total_data_diambil,
                "No KK": ambil_data_header(driver, "NO KK"),
                "Nama Kepala": ambil_data_header(driver, "NAMA KEPALA KELUARGA"),
                "NIK Kepala": ambil_data_header(driver, "NIK KEPALA KELUARGA"),
                "Alamat": ambil_data_header(driver, "ALAMAT"),
                "Desil": "-"
            }
            try:
                desil = driver.find_element(By.XPATH, "//div[contains(@class, 'MuiAlert-message')]//div[text()='Nasional']/following-sibling::div[1]")
                data_utama["Desil"] = desil.text.strip()
            except: pass

            print(f"{data_utama['Nama Kepala']} -> ", end="")

            # AMBIL ANGGOTA
            anggota_keluarga_ini = ambil_anggota_keluarga(driver, data_utama["No KK"], data_utama["Nama Kepala"])
            if anggota_keluarga_ini:
                hasil_anggota.extend(anggota_keluarga_ini)

            # AMBIL BANSOS
            print("Bansos..", end="")
            if klik_tab_by_role(driver, "Riwayat Bansos"):
                data_utama["PKH"] = ambil_bansos_umum(driver, "PKH")
                data_utama["SEMBAKO"] = ambil_bansos_umum(driver, "SEMBAKO")
                data_utama["BLT KESRA"] = ambil_bansos_umum(driver, "BLT")
                data_utama["PBI"] = ambil_bansos_pbi(driver)
            
            print("OK")
            hasil_utama.append(data_utama)

            # TUTUP
            act = ActionChains(driver)
            act.send_keys(Keys.ESCAPE).perform(); time.sleep(0.3)
            act.send_keys(Keys.ESCAPE).perform(); time.sleep(1) 

            # BACKUP
            if total_data_diambil % 5 == 0:
                print("   [INFO] Backup 5 Data tersimpan...")
                with pd.ExcelWriter("Backup_Data_Warga.xlsx") as writer:
                    pd.DataFrame(hasil_utama).to_excel(writer, sheet_name="Data Utama", index=False)
                    pd.DataFrame(hasil_anggota).to_excel(writer, sheet_name="Anggota Keluarga", index=False)

        except Exception as e:
            print(f"Error: {e}")
            ActionChains(driver).send_keys(Keys.ESCAPE).perform()

    # NEXT PAGE
    try:
        tombol_next = driver.find_element(By.CSS_SELECTOR, "button[title='Go to next page'], button[aria-label='Go to next page']")
        if not tombol_next.is_enabled(): break 
        driver.execute_script("arguments[0].click();", tombol_next)
        tunggu_loading_hilang(driver)
        halaman_ke += 1
    except:
        break

# SIMPAN
with pd.ExcelWriter("DATA_WARGA_V10_2SHEET.xlsx", engine='xlsxwriter') as writer:
    pd.DataFrame(hasil_utama).to_excel(writer, sheet_name="Data Utama", index=False)
    pd.DataFrame(hasil_anggota).to_excel(writer, sheet_name="Anggota Keluarga", index=False)

print("\nSELESAI! File tersimpan: DATA_WARGA_V10_2SHEET.xlsx")