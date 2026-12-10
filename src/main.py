"""Entrypoint for ITP Event Management System CLI (JSON storage, no .env)."""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running both `python3 src/main.py` and `python3 -m src.main`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.menus.guest_menu import run_guest_menu
from src.storage.json_store import StorageError, get_storage_path
from src.storage.setup import ensure_initial_data
from src.utils.ui import print_error, print_header, print_info, print_warning


def bootstrap() -> bool:
    """Initialize JSON storage, default roles, and auto-seed 1 Admin account."""
    try:
        status = ensure_initial_data()
        print_info(f"Penyimpanan JSON siap: {get_storage_path()}")
        if status["created_admin"]:
            print_info(
                "Akun Admin awal otomatis dibuat:\n"
                f"       Email    : {status['admin_email']}\n"
                f"       Password : {status['admin_password']}"
            )
        return True
    except StorageError as exc:
        print_header("JSON STORAGE INITIALIZATION FAILED")
        print_error(str(exc))
        print_warning(
            "Langkah pengecekan:\n"
            f"  1. Pastikan folder/file '{get_storage_path()}' dapat dibaca & ditulis.\n"
            "  2. Jika file JSON rusak, perbaiki format JSON atau hapus file agar dibuat ulang."
        )
        return False


def main() -> None:
    """Run the ITP Event Management System CLI."""
    try:
        if not bootstrap():
            sys.exit(1)
        run_guest_menu()
    except KeyboardInterrupt:
        print("\n")
        print_info("Aplikasi dihentikan oleh pengguna.")
        sys.exit(0)


if __name__ == "__main__":
    main()
