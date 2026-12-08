"""Entrypoint for ITP Event Management System CLI (Guest, Student & Admin roles)."""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running both `python3 src/main.py` and `python3 -m src.main`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.database.connection import DatabaseError, test_connection
from src.database.setup import ensure_initial_data
from src.menus.guest_menu import run_guest_menu
from src.utils.ui import print_error, print_header, print_info, print_warning


def bootstrap() -> bool:
    """Verify database connectivity and ensure initial seed data exists."""
    try:
        test_connection()
        seed_info = ensure_initial_data()
        if seed_info["created_default_admin"]:
            print_info("Akun Admin awal berhasil dibuat dari konfigurasi .env.")
        elif seed_info["missing_admin"]:
            print_warning(
                "Belum ada akun Admin di database. Tambahkan DEFAULT_ADMIN_NAME, "
                "DEFAULT_ADMIN_EMAIL, dan DEFAULT_ADMIN_PASSWORD di file .env."
            )
        return True
    except DatabaseError as exc:
        print_header("DATABASE CONNECTION FAILED")
        print_error(str(exc))
        print_warning(
            "Langkah pengecekan:\n"
            "  1. Pastikan dependensi terpasang: pip install -r src/requirements.txt\n"
            "  2. Salin .env.example menjadi .env dan sesuaikan konfigurasi MySQL.\n"
            "  3. Pastikan server MySQL berjalan dan database 'itp' sudah dibuat\n"
            "     (lihat database/schema.sql)."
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
