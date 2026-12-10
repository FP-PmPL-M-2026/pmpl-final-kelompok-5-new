"""Entrypoint for ITP Event Management System CLI (JSON storage, no .env)."""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running both `python3 src/main.py` and `python3 -m src.main`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.menus.guest_menu import run_guest_menu
from src.services import auth_service
from src.storage.json_store import (
    DuplicateError,
    StorageError,
    ValidationError,
    get_storage_path,
)
from src.storage.setup import ensure_initial_data
from src.utils.ui import (
    print_error,
    print_header,
    print_info,
    print_success,
    print_warning,
    prompt_password,
)
from src.utils.validators import validate_email, validate_password, validate_text


def _setup_first_admin() -> bool:
    """Interactively create the first Admin account on fresh JSON storage."""
    print_header("SETUP AWAL - BUAT AKUN ADMIN PERTAMA")
    print_info(
        "Belum ada akun Admin pada penyimpanan JSON.\n"
        "Silakan buat akun Admin pertama untuk mengelola sistem "
        "(ketik '0' pada Nama untuk melewati ke menu Guest)."
    )

    while True:
        try:
            raw_name = input("\nNama Admin          : ").strip()
            if raw_name == "0":
                print_warning("Setup Admin dilewati. Anda masuk sebagai Guest.")
                return True
            name = validate_text(raw_name, "Nama Admin", min_len=2, max_len=100)
            email = validate_email(
                input("Email Admin         : ").strip(), required=True
            )
            password = validate_password(
                prompt_password("Password (min 6)    "), min_len=6
            )
            confirm = prompt_password("Konfirmasi Password ")
            if password != confirm:
                raise ValidationError("Konfirmasi password tidak cocok.")

            admin = auth_service.create_initial_admin(
                name=name,
                email=email,
                password=password,
                confirm_password=confirm,
            )
            print_success(
                f"Akun Admin awal '{admin['name']}' ({admin['email']}) berhasil dibuat."
            )
            return True
        except (ValidationError, DuplicateError) as exc:
            print_error(str(exc))
            print_info("Silakan coba lagi atau ketik '0' pada Nama untuk melewati.")
        except StorageError as exc:
            print_error(str(exc))
            return False


def bootstrap() -> bool:
    """Initialize JSON storage and ensure required roles exist."""
    try:
        status = ensure_initial_data()
        print_info(f"Penyimpanan JSON siap: {get_storage_path()}")
        if not status["has_admin"]:
            return _setup_first_admin()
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
