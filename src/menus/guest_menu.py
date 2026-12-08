"""Guest (unauthenticated) CLI menu and event discovery flows."""

from __future__ import annotations

from src.database.connection import (
    DatabaseError,
    DuplicateError,
    NotFoundError,
    ValidationError,
)
from src.menus.admin_menu import run_admin_dashboard
from src.menus.student_menu import run_student_dashboard
from src.services import (
    auth_service,
    category_service,
    event_service,
    organization_service,
)
from src.utils.ui import (
    confirm_action,
    format_datetime,
    pause,
    print_error,
    print_header,
    print_info,
    print_line,
    print_subheader,
    print_success,
    print_table,
    print_warning,
    prompt_input,
    prompt_menu,
    prompt_password,
)
from src.utils.validators import (
    validate_email,
    validate_id_in_choices,
    validate_password,
    validate_positive_int,
    validate_student_id,
    validate_text,
)


def display_event_detail_card(event: dict, show_admin_meta: bool = False) -> None:
    """Display full event details including quota availability."""
    print_header(f"DETAIL EVENT #{event['id']}")
    print(f"Judul Event        : {event['title']}")
    print(f"Status             : {event['status']}")
    print(f"Kategori           : {event['category_name']}")
    print(f"Penyelenggara      : {event['organization_name']}")
    if event.get("organization_email") or event.get("organization_phone"):
        contact_parts = [
            p
            for p in (event.get("organization_email"), event.get("organization_phone"))
            if p
        ]
        print(f"Kontak Panitia     : {' | '.join(contact_parts)}")
    print(f"Lokasi             : {event['location']}")
    print(f"Mulai              : {format_datetime(event['start_date'])}")
    print(f"Selesai            : {format_datetime(event['end_date'])}")
    print(f"Batas Pendaftaran  : {format_datetime(event['registration_deadline'])}")
    print_line()
    print("INFORMASI KUOTA PESERTA")
    quota = int(event["quota"])
    registered = int(event["registered_count"])
    remaining = int(event["remaining_quota"])
    availability = "TERSEDIA" if remaining > 0 else "PENUH"
    print(f"Total Kuota        : {quota}")
    print(f"Peserta Terdaftar  : {registered}")
    print(f"Sisa Kuota         : {remaining} ({availability})")
    print_line()
    print("Deskripsi:")
    print(event["description"] or "(Tidak ada deskripsi)")
    if show_admin_meta:
        print_line()
        print(f"Dibuat Oleh        : {event.get('created_by_name') or '-'}")
        print(f"Diverifikasi Oleh  : {event.get('verified_by_name') or '-'}")
        print(f"Dibuat Pada        : {format_datetime(event.get('created_at'))}")
        print(f"Diperbarui Pada    : {format_datetime(event.get('updated_at'))}")


def _render_guest_events_table(events: list[dict]) -> None:
    rows = [
        [
            ev["id"],
            ev["title"],
            ev["category_name"],
            ev["organization_name"],
            format_datetime(ev["start_date"]),
            ev["location"],
            f"{ev['remaining_quota']}/{ev['quota']}",
        ]
        for ev in events
    ]
    print_table(
        ["ID", "Judul Event", "Kategori", "Penyelenggara", "Mulai", "Lokasi", "Sisa Kuota"],
        rows,
        max_col_width=24,
    )


def _prompt_optional_event_detail(events: list[dict]) -> None:
    """Allow Guest to inspect details + quota directly after viewing a list."""
    if not events:
        pause()
        return

    print("\nMasukkan ID event untuk melihat detail & kuota, atau [0] untuk kembali.")
    choice = input("Event ID [0]: ").strip()
    if choice in ("", "0"):
        return

    try:
        event_id = validate_positive_int(choice, "Event ID")
        event = event_service.get_event_detail(event_id, only_approved=True)
        display_event_detail_card(event)
        print_info(
            "Untuk mendaftar ke event ini, silakan Login atau Register sebagai Student."
        )
    except (ValidationError, NotFoundError, DatabaseError) as exc:
        print_error(str(exc))
    pause()


def _handle_view_events() -> None:
    print_header("DAFTAR EVENT KAMPUS ITP")
    try:
        events = event_service.list_events(only_approved=True)
        _render_guest_events_table(events)
        _prompt_optional_event_detail(events)
    except (ValidationError, DatabaseError) as exc:
        print_error(str(exc))
        pause()


def _handle_search_events() -> None:
    print_header("CARI / FILTER EVENT")
    print("1. Cari berdasarkan Kata Kunci (Judul / Lokasi / Penyelenggara)")
    print("2. Filter berdasarkan Kategori")
    print("3. Filter berdasarkan Organisasi")
    print("0. Kembali")

    choice = prompt_menu()
    if choice == "0":
        return

    try:
        if choice == "1":
            keyword = prompt_input("Kata kunci pencarian")
            events = event_service.list_events(only_approved=True, keyword=keyword)
        elif choice == "2":
            categories = category_service.list_categories()
            print_table(
                ["ID", "Kategori", "Deskripsi"],
                [[c["id"], c["name"], c["description"]] for c in categories],
            )
            if not categories:
                pause()
                return
            category_id = validate_id_in_choices(
                prompt_input("Masukkan ID Kategori"),
                "Category ID",
                {c["id"] for c in categories},
            )
            events = event_service.list_events(
                only_approved=True, category_id=category_id
            )
        elif choice == "3":
            orgs = organization_service.list_organizations()
            print_table(
                ["ID", "Organisasi", "Kontak"],
                [[o["id"], o["name"], o["contact_email"] or o["contact_phone"]] for o in orgs],
            )
            if not orgs:
                pause()
                return
            org_id = validate_id_in_choices(
                prompt_input("Masukkan ID Organisasi"),
                "Organization ID",
                {o["id"] for o in orgs},
            )
            events = event_service.list_events(
                only_approved=True, organization_id=org_id
            )
        else:
            print_error("Menu selection is not valid.")
            pause()
            return

        _render_guest_events_table(events)
        _prompt_optional_event_detail(events)
    except (ValidationError, NotFoundError, DatabaseError) as exc:
        print_error(str(exc))
        pause()


def _handle_event_detail() -> None:
    print_header("LIHAT DETAIL & KUOTA EVENT")
    event_id = prompt_input("Masukkan Event ID (0 untuk batal)")
    if event_id == "0":
        return

    try:
        validated_id = validate_positive_int(event_id, "Event ID")
        event = event_service.get_event_detail(validated_id, only_approved=True)
        display_event_detail_card(event)
        print_info(
            "Ingin mendaftar? Silakan buat akun melalui menu Register terlebih dahulu."
        )
    except (ValidationError, NotFoundError, DatabaseError) as exc:
        print_error(str(exc))
    pause()


def _handle_login() -> None:
    print_header("LOGIN")
    email = input("Email    : ").strip()
    password = prompt_password("Password ")
    print_line()
    print("[1] Login")
    print("[0] Back")
    action = prompt_menu()
    if action == "0":
        return
    if action != "1":
        print_error("Menu selection is not valid.")
        pause()
        return

    try:
        user = auth_service.authenticate(email, password)
    except (ValidationError, DatabaseError) as exc:
        print_error(str(exc))
        pause()
        return

    print_success(f"Login successful. Selamat datang, {user['name']} ({user['role_name']})!")
    role_lower = user["role_name"].lower()
    if role_lower == "admin":
        run_admin_dashboard(user)
    elif role_lower == "student":
        run_student_dashboard(user)
    else:
        print_warning(f"Role '{user['role_name']}' belum memiliki menu yang tersedia.")
        pause()


def _handle_register() -> None:
    print_header("REGISTRASI AKUN MAHASISWA")
    print("Masukkan data akun baru (ketik '0' pada Nama untuk batal).\n")

    try:
        raw_name = input("Nama Lengkap        : ").strip()
        if raw_name == "0":
            return
        name = validate_text(raw_name, "Nama lengkap", min_len=2, max_len=100)

        email = validate_email(input("Email               : ").strip(), required=True)
        student_id = validate_student_id(
            input("NIM (Student ID)    : ").strip(), required=True
        )
        password = validate_password(
            prompt_password("Password (min 6)    "), min_len=6
        )
        confirm_password = prompt_password("Konfirmasi Password ")
        if password != confirm_password:
            raise ValidationError("Konfirmasi password tidak cocok.")

        created = auth_service.register_student(
            name=name,
            email=email,
            student_id=student_id,
            password=password,
            confirm_password=confirm_password,
        )
        print_success(
            f"Registrasi berhasil! Akun '{created['name']}' ({created['email']}) "
            f"telah terdaftar sebagai {created['role_name']}."
        )
    except (ValidationError, DuplicateError, DatabaseError) as exc:
        print_error(str(exc))
    pause()


def run_guest_menu() -> None:
    """Run the main application loop starting in Guest mode."""
    while True:
        print_header("ITP EVENT MANAGEMENT SYSTEM")
        print("Status: Guest (Belum Login)")
        print_subheader("Main Menu")
        print("1. View Event List")
        print("2. Search / Filter Event")
        print("3. View Event Details & Quota")
        print("4. Login")
        print("5. Register Account (Student)")
        print("0. Exit")

        choice = prompt_menu()
        if choice == "1":
            _handle_view_events()
        elif choice == "2":
            _handle_search_events()
        elif choice == "3":
            _handle_event_detail()
        elif choice == "4":
            _handle_login()
        elif choice == "5":
            _handle_register()
        elif choice == "0":
            if confirm_action("Apakah Anda yakin ingin keluar dari aplikasi?"):
                print_info("Terima kasih telah menggunakan ITP Event Management System.")
                break
        else:
            print_error("Menu selection is not valid.")
            pause()
