"""Storage - Excel 2 sheet + CSV + checkpoint SQLite + state.json"""
import os
import json
import sqlite3
import pandas as pd
from datetime import datetime
import yaml

with open("config.yaml") as f:
    CFG = yaml.safe_load(f)

OUTPUT_DIR = CFG["scrape"]["output_dir"]
os.makedirs(OUTPUT_DIR, exist_ok=True)

def save_checkpoint(page_num, row_idx, total):
    state = {"page": page_num, "row_idx": row_idx, "total": total, "at": datetime.now().isoformat()}
    with open(f"{OUTPUT_DIR}/{CFG['storage']['state_file']}", "w") as f:
        json.dump(state, f, indent=2)
    # SQLite
    conn = sqlite3.connect(f"{OUTPUT_DIR}/{CFG['storage']['db_file']}")
    conn.execute("CREATE TABLE IF NOT EXISTS checkpoint (id INTEGER PRIMARY KEY, page INT, row_idx INT, total INT, at TEXT)")
    conn.execute("INSERT INTO checkpoint (page, row_idx, total, at) VALUES (?,?,?,?)", (page_num, row_idx, total, state["at"]))
    conn.commit()
    conn.close()

def load_checkpoint():
    path = f"{OUTPUT_DIR}/{CFG['storage']['state_file']}"
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return None

def save_output(hasil_utama, hasil_anggota, suffix=None, overwrite_backup=False):
    # overwrite_backup: jika True, simpan 1 file backup overwrite (tiap halaman) + final dengan total
    if overwrite_backup:
        # backup overwrite 1 file: DATA_WARGA_V2_backup.xlsx
        excel_path = f"{OUTPUT_DIR}/DATA_WARGA_V2_backup.xlsx"
        csv_utama = f"{OUTPUT_DIR}/data_utama_backup.csv"
        csv_anggota = f"{OUTPUT_DIR}/anggota_backup.csv"
    else:
        ts = suffix or datetime.now().strftime("%d%m%Y_%H%M")
        # suffix sudah include total rows jika dari main (misal 31082026_2253_100)
        excel_path = f"{OUTPUT_DIR}/{CFG['storage']['excel_filename'].replace('.xlsx', f'_{ts}.xlsx')}"
        csv_utama = f"{OUTPUT_DIR}/{CFG['storage']['csv_utama'].replace('.csv', f'_{ts}.csv')}"
        csv_anggota = f"{OUTPUT_DIR}/{CFG['storage']['csv_anggota'].replace('.csv', f'_{ts}.csv')}"
    with pd.ExcelWriter(excel_path, engine="xlsxwriter") as writer:
        pd.DataFrame(hasil_utama).to_excel(writer, sheet_name=CFG["storage"]["excel_sheets"][0], index=False)
        pd.DataFrame(hasil_anggota).to_excel(writer, sheet_name=CFG["storage"]["excel_sheets"][1], index=False)
    print(f"[Storage] Excel: {excel_path}")

    pd.DataFrame(hasil_utama).to_csv(csv_utama, index=False, encoding="utf-8-sig")
    pd.DataFrame(hasil_anggota).to_csv(csv_anggota, index=False, encoding="utf-8-sig")
    print(f"[Storage] CSV: {csv_utama}, {csv_anggota}")
    return excel_path, csv_utama, csv_anggota

def save_final_with_datetime(hasil_utama, hasil_anggota):
    # Penamaan final: DATA_WARGA_V2_DDMMYYYY_HHMM_TOTAL.xlsx
    ts = datetime.now().strftime("%d%m%Y_%H%M")
    total = len(hasil_utama)
    suffix = f"{ts}_{total}"
    return save_output(hasil_utama, hasil_anggota, suffix=suffix)
