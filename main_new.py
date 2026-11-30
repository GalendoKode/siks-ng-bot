"""Main Bot SIKS-NG V3.3 - Dispatcher + Menu Opsi.

 [1] Data Warga (DTKS Data Warga: KK + Anggota + Bantuan)
 [2] Verifikasi Komitmen PKH (bnba-pendamping-verifikasi-komitmen)
 [3] Riwayat Bansos (data-bnba-dtsen: KK + riwayat per program)
 [0] Keluar

Flag test: --test3 / --test20 + --opsi2/--opsi3 (tanpa menu) untuk uji cepat.
"""
import asyncio
import sys
import os
import shutil
from pathlib import Path
from rich.console import Console
from loguru import logger

# --- Bootstrap path: agar .exe bekerja dari folder mana pun ---
if getattr(sys, "frozen", False):
    base_dir = Path(sys.executable).parent
    bundle_dir = Path(getattr(sys, "_MEIPASS", base_dir))
    # config/selectors dibundel di dalam exe; salin ke samping exe sekali
    # supaya user bisa edit tanpa rebuild.
    for fname in ("config.yaml", "selectors.yaml"):
        target = base_dir / fname
        if not target.exists():
            src = bundle_dir / fname
            if src.exists():
                shutil.copy2(src, target)
else:
    base_dir = Path(__file__).parent
os.chdir(base_dir)
(base_dir / "logs").mkdir(exist_ok=True)
(base_dir / "output").mkdir(exist_ok=True)

console = Console()
logger.add("logs/bot_{time:YYYYMMDD}.log", rotation="10 MB")


def pilih_menu():
    argv = sys.argv[1:]
    if "--opsi1" in argv:
        return 1
    if "--opsi2" in argv or "--komitmen" in argv:
        return 2
    if "--opsi3" in argv or "--riwayat" in argv:
        return 3
    console.print("\n[bold cyan]==============================[/bold cyan]")
    console.print("[bold cyan]  ROBOT SIKS-NG V3.3[/bold cyan]")
    console.print("[bold cyan]==============================[/bold cyan]")
    console.print("[bold green]Pilih Opsi Scraping:[/bold green]")
    console.print("  [1] Data Warga (KK + Anggota + Bantuan)")
    console.print("  [2] Verifikasi Komitmen PKH")
    console.print("  [3] Riwayat Bansos (KK + riwayat per program)")
    console.print("  [0] Keluar")
    while True:
        try:
            p = input("Pilih opsi [0/1/2/3]: ").strip()
        except (EOFError, KeyboardInterrupt):
            return 0
        if p in ("0", "1", "2", "3"):
            return int(p)
        print("Input tidak valid. Pilih 0, 1, 2, atau 3.")


async def main():
    try:
        if "--test3" in sys.argv or "--test20" in sys.argv:
            if "--opsi3" in sys.argv or "--riwayat" in sys.argv:
                opsi = 3
            elif "--opsi2" in sys.argv or "--komitmen" in sys.argv:
                opsi = 2
            else:
                opsi = 1
        else:
            opsi = pilih_menu()

        if opsi == 0:
            print("Keluar.")
            return

        if opsi == 1:
            from src.scraper_warga import run as run_warga
            await run_warga()
        elif opsi == 2:
            from src.scraper_komitmen import run as run_komitmen
            await run_komitmen()
        else:
            from src.scraper_riwayat import run as run_riwayat
            await run_riwayat()
    except KeyboardInterrupt:
        console.print("\n[bold yellow]Dibatalkan. Sampai jumpa.[/bold yellow]")
    finally:
        try:
            input("\nTekan [ENTER] untuk keluar...")
        except (EOFError, KeyboardInterrupt):
            pass


if __name__ == "__main__":
    asyncio.run(main())