"""Student Dashboard and event participation CLI menus."""

from __future__ import annotations

from src.database.connection import (
    DatabaseError,
    DuplicateError,
    NotFoundError,
    ValidationError,
)
from src.services import (
    category_service,
    event_service,
    organization_service,
    registration_service,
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
)
from src.utils.validators import (
    validate_id_in_choices,
    validate_positive_int,
)


def _display_event_detail_card(event: dict) -> None:
    from src.menus.guest_menu import display_event_detail_card

    display_event_detail_card(event, show_admin_meta=False)


def _render_student_events_table(events: list[dict]) -> None:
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


def _render_my_registrations_table(regs: list[dict]) -> None:
    rows = [
        [
            r["id"],
            r["event_id"],
            r["event_title"],
            r["organization_name"],
            format_datetime(r["start_date"]),
            r["location"],
            r["status"],
        ]
        for r in regs
    ]
    print_table(
        ["Reg ID", "Event ID", "Judul Event", "Penyelenggara", "Mulai", "Lokasi", "Status"],
        rows,
        max_col_width=22,
    )


def _execute_event_registration(student_user: dict, event: dict) -> None:
    """Confirm and register the logged-in student for an event."""
    if not confirm_action(f"Daftar sebagai peserta pada event '{event['title']}'?"):
        print_info("Pendaftaran dibatalkan.")
        return

    try:
        reg = registration_service.register_for_event(student_user["id"], event["id"])
        print_success(
            f"Registration completed. Anda terdaftar pada '{reg['event_title']}' "
            f"(Reg ID: {reg['id']}, Status: {reg['status']})."
        )
    except (ValidationError, DuplicateError, NotFoundError, DatabaseError) as exc:
        print_error(str(exc))


def _show_event_detail_and_register_option(student_user: dict, raw_event_id: str) -> None:
    """Validate Event ID, display detail + quota + registration status, with register option."""
    try:
        event_id = validate_positive_int(raw_event_id, "Event ID")
        event = event_service.get_event_detail(event_id, only_approved=True)
        _display_event_detail_card(event)

        existing = registration_service.get_student_event_registration(
            student_user["id"], event["id"]
        )
        if existing and existing["status"] in ("Registered", "Attended"):
            print_info(
                f"Status pendaftaran Anda pada event ini: {existing['status']} "
                f"(Reg ID: {existing['id']})."
            )
            return

        if existing and existing["status"] == "Cancelled":
            print_warning(
                "Anda sebelumnya membatalkan pendaftaran pada event ini. "
                "Anda dapat mendaftar kembali selama kuota & waktu masih tersedia."
            )

        if int(event["remaining_quota"]) <= 0:
            print_warning("Kuota event ini sudah penuh.")
            return

        print()
        _execute_event_registration(student_user, event)
    except (ValidationError, NotFoundError, DatabaseError) as exc:
        print_error(str(exc))


def _prompt_optional_detail_and_register(student_user: dict, events: list[dict]) -> None:
    """Let Student pick an event from a displayed list to inspect & optionally register."""
    if not events:
        pause()
        return

    print("\nMasukkan ID event untuk melihat detail/kuota & mendaftar, atau [0] untuk kembali.")
    choice = input("Event ID [0]: ").strip()
    if choice in ("", "0"):
        return

    _show_event_detail_and_register_option(student_user, choice)
    pause()


def _handle_browse_events(student_user: dict) -> None:
    print_header("DAFTAR EVENT TERSEDIA (APPROVED)")
    try:
        events = event_service.list_events(only_approved=True)
        _render_student_events_table(events)
        _prompt_optional_detail_and_register(student_user, events)
    except (ValidationError, DatabaseError) as exc:
        print_error(str(exc))
        pause()


def _handle_search_events(student_user: dict) -> None:
    print_header("CARI / FILTER EVENT")
    print("1. Cari berdasarkan Kata Kunci (Judul / Lokasi / Penyelenggara)")
    print("2. Filter berdasarkan Kategori")
    print("3. Filter berdasarkan Organisasi")
    print("0. Kembali ke Dashboard")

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
                [
                    [o["id"], o["name"], o["contact_email"] or o["contact_phone"]]
                    for o in orgs
                ],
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

        _render_student_events_table(events)
        _prompt_optional_detail_and_register(student_user, events)
    except (ValidationError, NotFoundError, DatabaseError) as exc:
        print_error(str(exc))
        pause()


def _handle_view_event_detail(student_user: dict) -> None:
    print_header("DETAIL EVENT & KUOTA")
    event_id = prompt_input("Masukkan Event ID (0 untuk batal)")
    if event_id == "0":
        return
    _show_event_detail_and_register_option(student_user, event_id)
    pause()


def _handle_register_for_event(student_user: dict) -> None:
    print_header("DAFTAR EVENT (REGISTER EVENT)")
    try:
        events = event_service.list_events(only_approved=True)
        _render_student_events_table(events)
        if not events:
            pause()
            return

        raw_event_id = prompt_input(
            "Masukkan Event ID yang ingin diikuti (0 untuk batal)"
        )
        if raw_event_id == "0":
            return

        event_id = validate_positive_int(raw_event_id, "Event ID")
        event = event_service.get_event_detail(event_id, only_approved=True)
        _display_event_detail_card(event)
        print()
        _execute_event_registration(student_user, event)
    except (ValidationError, DuplicateError, NotFoundError, DatabaseError) as exc:
        print_error(str(exc))
    pause()


def _handle_my_registrations(student_user: dict) -> None:
    while True:
        print_header("PENDAFTARAN SAYA (MY REGISTRATIONS)")
        try:
            regs = registration_service.list_student_registrations(student_user["id"])
            _render_my_registrations_table(regs)
        except DatabaseError as exc:
            print_error(str(exc))
            pause()
            return

        print("\n1. Lihat Detail Event")
        print("2. Batalkan Pendaftaran Event")
        print("0. Kembali ke Dashboard")

        choice = prompt_menu()
        try:
            if choice == "0":
                return
            elif choice == "1":
                if not regs:
                    print_info("Anda belum memiliki data pendaftaran.")
                    pause()
                    continue
                raw_event_id = prompt_input("Masukkan Event ID (0 batal)")
                if raw_event_id == "0":
                    continue
                event_id = validate_id_in_choices(
                    raw_event_id,
                    "Event ID",
                    {r["event_id"] for r in regs},
                )
                event = event_service.get_event_detail(event_id, only_approved=False)
                _display_event_detail_card(event)
                pause()
            elif choice == "2":
                if not regs:
                    print_info("Anda belum memiliki data pendaftaran.")
                    pause()
                    continue
                raw_reg_id = prompt_input(
                    "Masukkan Reg ID yang ingin dibatalkan (0 batal)"
                )
                if raw_reg_id == "0":
                    continue
                reg_id = validate_id_in_choices(
                    raw_reg_id,
                    "Registration ID",
                    {r["id"] for r in regs},
                )
                selected = next(r for r in regs if r["id"] == reg_id)
                if selected["status"] == "Cancelled":
                    raise ValidationError("Pendaftaran ini sudah dibatalkan sebelumnya.")
                if selected["status"] == "Attended":
                    raise ValidationError(
                        "Pendaftaran yang sudah berstatus Attended tidak dapat dibatalkan."
                    )

                if confirm_action(
                    f"Yakin ingin membatalkan pendaftaran #{reg_id} ({selected['event_title']})?"
                ):
                    cancelled = registration_service.cancel_student_registration(
                        student_user["id"], reg_id
                    )
                    print_success(
                        f"Pendaftaran untuk event '{cancelled['event_title']}' berhasil dibatalkan."
                    )
                pause()
            else:
                print_error("Menu selection is not valid.")
                pause()
        except (ValidationError, NotFoundError, DatabaseError) as exc:
            print_error(str(exc))
            pause()


def run_student_dashboard(student_user: dict) -> None:
    """Main interactive loop for an authenticated Student user."""
    while True:
        print_header("STUDENT DASHBOARD - ITP EVENT MANAGEMENT")
        nim = student_user.get("student_id") or "-"
        print(f"Login sebagai : {student_user['name']} (NIM: {nim})")
        print(f"Email         : {student_user['email']}")

        try:
            stats = registration_service.get_student_dashboard_stats(
                student_user["id"]
            )
            print_line()
            print(
                f"Event Tersedia: {stats['available_events']} | "
                f"Terdaftar: {stats['registered_count']} | "
                f"Hadir: {stats['attended_count']} | "
                f"Dibatalkan: {stats['cancelled_count']}"
            )
        except DatabaseError as exc:
            print_warning(f"Gagal memuat ringkasan dashboard: {exc}")

        print_subheader("Student Menu")
        print("1. Browse Events (View Event List)")
        print("2. Search / Filter Events")
        print("3. View Event Details & Quota")
        print("4. Register for Event")
        print("5. My Registrations")
        print("0. Logout")

        choice = prompt_menu()
        if choice == "1":
            _handle_browse_events(student_user)
        elif choice == "2":
            _handle_search_events(student_user)
        elif choice == "3":
            _handle_view_event_detail(student_user)
        elif choice == "4":
            _handle_register_for_event(student_user)
        elif choice == "5":
            _handle_my_registrations(student_user)
        elif choice == "0":
            if confirm_action("Apakah Anda yakin ingin logout?"):
                print_success("Anda telah logout dari akun Student.")
                return
        else:
            print_error("Menu selection is not valid.")
            pause()
