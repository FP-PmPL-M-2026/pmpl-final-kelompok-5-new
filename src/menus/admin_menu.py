"""Admin Dashboard and all Admin CRUD/Verification/Monitoring CLI menus."""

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
    user_service,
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
from src.utils.validators import VALID_EVENT_STATUSES, VALID_REGISTRATION_STATUSES


# =====================================================================
# 1. MANAGE USERS
# =====================================================================

def _render_users_table(users: list[dict]) -> None:
    rows = [
        [
            u["id"],
            u["name"],
            u["email"],
            u["role_name"],
            u["student_id"] or "-",
            format_datetime(u["created_at"]),
        ]
        for u in users
    ]
    print_table(["ID", "Nama", "Email", "Role", "NIM", "Dibuat"], rows)


def _manage_users_menu(admin_user: dict) -> None:
    while True:
        print_header("ADMIN - MANAGE USERS")
        print("1. Lihat Semua User")
        print("2. Cari User")
        print("3. Tambah User Baru")
        print("4. Edit User")
        print("5. Hapus User")
        print("0. Kembali ke Dashboard")

        choice = prompt_menu()
        try:
            if choice == "1":
                users = user_service.list_users()
                _render_users_table(users)
                pause()
            elif choice == "2":
                keyword = prompt_input("Kata kunci (Nama / Email / NIM)")
                users = user_service.list_users(keyword=keyword)
                _render_users_table(users)
                pause()
            elif choice == "3":
                print_subheader("Tambah User Baru")
                roles = user_service.list_roles()
                print_table(
                    ["ID", "Role", "Deskripsi"],
                    [[r["id"], r["name"], r["description"]] for r in roles],
                    max_col_width=45,
                )
                role_id = prompt_input("Pilih Role ID")
                name = prompt_input("Nama Lengkap")
                email = prompt_input("Email")
                student_id = prompt_input(
                    "NIM / Student ID (kosongkan jika Admin)",
                    allow_empty=True,
                )
                password = prompt_password("Password (min 6 karakter)")
                created = user_service.create_user(
                    name=name,
                    email=email,
                    password=password,
                    role_id=role_id,
                    student_id=student_id or None,
                )
                print_success(
                    f"User '{created['name']}' (ID: {created['id']}, Role: {created['role_name']}) berhasil dibuat."
                )
                pause()
            elif choice == "4":
                users = user_service.list_users()
                _render_users_table(users)
                if not users:
                    pause()
                    continue
                user_id = prompt_input("Masukkan User ID yang akan diedit (0 batal)")
                if user_id == "0":
                    continue
                existing = user_service.get_user_by_id(user_id)

                roles = user_service.list_roles()
                print_table(
                    ["ID", "Role"],
                    [[r["id"], r["name"]] for r in roles],
                )
                print_info("Tekan Enter untuk mempertahankan nilai saat ini.")
                role_id = prompt_input("Role ID", default=str(existing["role_id"]))
                name = prompt_input("Nama Lengkap", default=existing["name"])
                email = prompt_input("Email", default=existing["email"])
                student_id = prompt_input(
                    "NIM / Student ID (ketik '-' untuk mengosongkan)",
                    default=existing["student_id"] or "",
                    allow_empty=True,
                )
                if student_id == "-":
                    student_id = ""
                new_pw = input("Password baru (kosongkan jika tidak diubah): ").strip()

                updated = user_service.update_user(
                    user_id=existing["id"],
                    name=name,
                    email=email,
                    role_id=role_id,
                    student_id=student_id or None,
                    new_password=new_pw or None,
                )
                print_success(f"User '{updated['name']}' berhasil diperbarui.")
                pause()
            elif choice == "5":
                users = user_service.list_users()
                _render_users_table(users)
                if not users:
                    pause()
                    continue
                user_id = prompt_input("Masukkan User ID yang akan dihapus (0 batal)")
                if user_id == "0":
                    continue
                target = user_service.get_user_by_id(user_id)
                if confirm_action(
                    f"Yakin ingin menghapus user '{target['name']}' ({target['email']})?"
                ):
                    user_service.delete_user(target["id"], admin_user["id"])
                    print_success("User berhasil dihapus.")
                pause()
            elif choice == "0":
                return
            else:
                print_error("Menu selection is not valid.")
                pause()
        except (ValidationError, NotFoundError, DuplicateError, DatabaseError) as exc:
            print_error(str(exc))
            pause()


# =====================================================================
# 2. MANAGE ORGANIZATIONS
# =====================================================================

def _render_organizations_table(orgs: list[dict]) -> None:
    rows = [
        [
            o["id"],
            o["name"],
            o["contact_email"] or "-",
            o["contact_phone"] or "-",
            o["description"] or "-",
        ]
        for o in orgs
    ]
    print_table(["ID", "Nama Organisasi", "Email", "Telepon", "Deskripsi"], rows)


def _manage_organizations_menu() -> None:
    while True:
        print_header("ADMIN - MANAGE ORGANIZATIONS")
        print("1. Lihat Semua Organisasi")
        print("2. Tambah Organisasi Baru")
        print("3. Edit Organisasi")
        print("4. Hapus Organisasi")
        print("0. Kembali ke Dashboard")

        choice = prompt_menu()
        try:
            if choice == "1":
                orgs = organization_service.list_organizations()
                _render_organizations_table(orgs)
                pause()
            elif choice == "2":
                print_subheader("Tambah Organisasi Baru")
                name = prompt_input("Nama Organisasi / UKM / Himpunan")
                description = prompt_input("Deskripsi (opsional)", allow_empty=True)
                email = prompt_input("Email Kontak (opsional)", allow_empty=True)
                phone = prompt_input("No. Telepon Kontak (opsional)", allow_empty=True)
                created = organization_service.create_organization(
                    name=name,
                    description=description,
                    contact_email=email,
                    contact_phone=phone,
                )
                print_success(
                    f"Organisasi '{created['name']}' (ID: {created['id']}) berhasil ditambahkan."
                )
                pause()
            elif choice == "3":
                orgs = organization_service.list_organizations()
                _render_organizations_table(orgs)
                if not orgs:
                    pause()
                    continue
                org_id = prompt_input("Masukkan ID Organisasi yang akan diedit (0 batal)")
                if org_id == "0":
                    continue
                existing = organization_service.get_organization_by_id(org_id)
                print_info("Tekan Enter untuk mempertahankan nilai saat ini.")
                name = prompt_input("Nama Organisasi", default=existing["name"])
                description = prompt_input(
                    "Deskripsi",
                    default=existing["description"] or "",
                    allow_empty=True,
                )
                email = prompt_input(
                    "Email Kontak",
                    default=existing["contact_email"] or "",
                    allow_empty=True,
                )
                phone = prompt_input(
                    "No. Telepon Kontak",
                    default=existing["contact_phone"] or "",
                    allow_empty=True,
                )
                updated = organization_service.update_organization(
                    org_id=existing["id"],
                    name=name,
                    description=description,
                    contact_email=email,
                    contact_phone=phone,
                )
                print_success(f"Organisasi '{updated['name']}' berhasil diperbarui.")
                pause()
            elif choice == "4":
                orgs = organization_service.list_organizations()
                _render_organizations_table(orgs)
                if not orgs:
                    pause()
                    continue
                org_id = prompt_input("Masukkan ID Organisasi yang akan dihapus (0 batal)")
                if org_id == "0":
                    continue
                target = organization_service.get_organization_by_id(org_id)
                if confirm_action(f"Yakin ingin menghapus organisasi '{target['name']}'?"):
                    organization_service.delete_organization(target["id"])
                    print_success("Organisasi berhasil dihapus.")
                pause()
            elif choice == "0":
                return
            else:
                print_error("Menu selection is not valid.")
                pause()
        except (ValidationError, NotFoundError, DuplicateError, DatabaseError) as exc:
            print_error(str(exc))
            pause()


# =====================================================================
# 3. MANAGE EVENT CATEGORIES
# =====================================================================

def _render_categories_table(categories: list[dict]) -> None:
    rows = [[c["id"], c["name"], c["description"] or "-"] for c in categories]
    print_table(["ID", "Nama Kategori", "Deskripsi"], rows, max_col_width=40)


def _manage_categories_menu() -> None:
    while True:
        print_header("ADMIN - MANAGE EVENT CATEGORIES")
        print("1. Lihat Semua Kategori")
        print("2. Tambah Kategori Baru")
        print("3. Edit Kategori")
        print("4. Hapus Kategori")
        print("0. Kembali ke Dashboard")

        choice = prompt_menu()
        try:
            if choice == "1":
                categories = category_service.list_categories()
                _render_categories_table(categories)
                pause()
            elif choice == "2":
                print_subheader("Tambah Kategori Baru")
                name = prompt_input("Nama Kategori (contoh: Seminar, Workshop, Lomba)")
                description = prompt_input("Deskripsi (opsional)", allow_empty=True)
                created = category_service.create_category(
                    name=name, description=description
                )
                print_success(
                    f"Kategori '{created['name']}' (ID: {created['id']}) berhasil ditambahkan."
                )
                pause()
            elif choice == "3":
                categories = category_service.list_categories()
                _render_categories_table(categories)
                if not categories:
                    pause()
                    continue
                cat_id = prompt_input("Masukkan ID Kategori yang akan diedit (0 batal)")
                if cat_id == "0":
                    continue
                existing = category_service.get_category_by_id(cat_id)
                print_info("Tekan Enter untuk mempertahankan nilai saat ini.")
                name = prompt_input("Nama Kategori", default=existing["name"])
                description = prompt_input(
                    "Deskripsi",
                    default=existing["description"] or "",
                    allow_empty=True,
                )
                updated = category_service.update_category(
                    category_id=existing["id"],
                    name=name,
                    description=description,
                )
                print_success(f"Kategori '{updated['name']}' berhasil diperbarui.")
                pause()
            elif choice == "4":
                categories = category_service.list_categories()
                _render_categories_table(categories)
                if not categories:
                    pause()
                    continue
                cat_id = prompt_input("Masukkan ID Kategori yang akan dihapus (0 batal)")
                if cat_id == "0":
                    continue
                target = category_service.get_category_by_id(cat_id)
                if confirm_action(f"Yakin ingin menghapus kategori '{target['name']}'?"):
                    category_service.delete_category(target["id"])
                    print_success("Kategori berhasil dihapus.")
                pause()
            elif choice == "0":
                return
            else:
                print_error("Menu selection is not valid.")
                pause()
        except (ValidationError, NotFoundError, DuplicateError, DatabaseError) as exc:
            print_error(str(exc))
            pause()


# =====================================================================
# 4. MANAGE EVENTS & 5. VERIFY EVENTS
# =====================================================================

def _render_admin_events_table(events: list[dict]) -> None:
    rows = [
        [
            ev["id"],
            ev["title"],
            ev["organization_name"],
            ev["category_name"],
            format_datetime(ev["start_date"]),
            f"{ev['registered_count']}/{ev['quota']}",
            ev["status"],
        ]
        for ev in events
    ]
    print_table(
        ["ID", "Judul Event", "Organisasi", "Kategori", "Mulai", "Peserta/Kuota", "Status"],
        rows,
        max_col_width=22,
    )


def _display_admin_event_detail(event: dict) -> None:
    from src.menus.guest_menu import display_event_detail_card

    display_event_detail_card(event, show_admin_meta=True)


def _create_event_flow(admin_user: dict) -> None:
    print_subheader("Tambah Event Baru")
    orgs = organization_service.list_organizations()
    if not orgs:
        print_warning("Belum ada organisasi. Tambahkan organisasi terlebih dahulu.")
        pause()
        return

    categories = category_service.list_categories()
    if not categories:
        print_warning("Belum ada kategori. Tambahkan kategori terlebih dahulu.")
        pause()
        return

    print("\nDaftar Organisasi:")
    _render_organizations_table(orgs)
    org_id = prompt_input("Pilih Organization ID")

    print("\nDaftar Kategori:")
    _render_categories_table(categories)
    category_id = prompt_input("Pilih Category ID")

    title = prompt_input("Judul Event")
    description = prompt_input("Deskripsi Event (opsional)", allow_empty=True)
    location = prompt_input("Lokasi Event")
    print_info("Format tanggal & waktu: YYYY-MM-DD HH:MM (contoh: 2026-12-20 09:00)")
    start_date = prompt_input("Tanggal & Jam Mulai")
    end_date = prompt_input("Tanggal & Jam Selesai")
    deadline = prompt_input("Batas Pendaftaran")
    quota = prompt_input("Kuota Peserta")

    approve_now = confirm_action(
        "Langsung verifikasi & publikasikan event ini sekarang? (n = simpan sebagai Pending)"
    )

    created = event_service.create_event(
        organization_id=org_id,
        category_id=category_id,
        created_by=admin_user["id"],
        title=title,
        description=description,
        location=location,
        start_date=start_date,
        end_date=end_date,
        registration_deadline=deadline,
        quota=quota,
        approve_immediately=approve_now,
    )
    print_success(
        f"Event created successfully. (ID: {created['id']}, Status: {created['status']})"
    )
    pause()


def _edit_event_flow(admin_user: dict) -> None:
    events = event_service.list_events(only_approved=False)
    _render_admin_events_table(events)
    if not events:
        pause()
        return

    event_id = prompt_input("Masukkan Event ID yang akan diedit (0 batal)")
    if event_id == "0":
        return

    existing = event_service.get_event_detail(event_id, only_approved=False)
    _display_admin_event_detail(existing)

    orgs = organization_service.list_organizations()
    categories = category_service.list_categories()
    print_info("Tekan Enter untuk mempertahankan nilai saat ini.")

    print("\nOrganisasi tersedia:")
    _render_organizations_table(orgs)
    org_id = prompt_input("Organization ID", default=str(existing["organization_id"]))

    print("\nKategori tersedia:")
    _render_categories_table(categories)
    category_id = prompt_input("Category ID", default=str(existing["category_id"]))

    title = prompt_input("Judul Event", default=existing["title"])
    description = prompt_input(
        "Deskripsi Event",
        default=existing["description"] or "",
        allow_empty=True,
    )
    location = prompt_input("Lokasi Event", default=existing["location"])
    start_date = prompt_input(
        "Tanggal & Jam Mulai (YYYY-MM-DD HH:MM)",
        default=format_datetime(existing["start_date"]),
    )
    end_date = prompt_input(
        "Tanggal & Jam Selesai (YYYY-MM-DD HH:MM)",
        default=format_datetime(existing["end_date"]),
    )
    deadline = prompt_input(
        "Batas Pendaftaran (YYYY-MM-DD HH:MM)",
        default=format_datetime(existing["registration_deadline"]),
    )
    quota = prompt_input("Kuota Peserta", default=str(existing["quota"]))
    print(f"Pilihan status: {', '.join(VALID_EVENT_STATUSES)}")
    status = prompt_input("Status Event", default=existing["status"])

    updated = event_service.update_event(
        event_id=existing["id"],
        organization_id=org_id,
        category_id=category_id,
        title=title,
        description=description,
        location=location,
        start_date=start_date,
        end_date=end_date,
        registration_deadline=deadline,
        quota=quota,
        status=status,
        admin_id=admin_user["id"],
    )
    print_success(
        f"Event '{updated['title']}' berhasil diperbarui (Status: {updated['status']})."
    )
    pause()


def _manage_events_menu(admin_user: dict) -> None:
    while True:
        print_header("ADMIN - MANAGE EVENTS")
        print("1. Lihat Semua Event")
        print("2. Filter Event berdasarkan Status")
        print("3. Lihat Detail Event & Kuota")
        print("4. Tambah Event Baru")
        print("5. Edit Event / Ubah Status")
        print("6. Hapus Event")
        print("0. Kembali ke Dashboard")

        choice = prompt_menu()
        try:
            if choice == "1":
                events = event_service.list_events(only_approved=False)
                _render_admin_events_table(events)
                pause()
            elif choice == "2":
                print(f"Pilihan status: {', '.join(VALID_EVENT_STATUSES)}")
                status = prompt_input("Masukkan status")
                events = event_service.list_events(only_approved=False, status=status)
                _render_admin_events_table(events)
                pause()
            elif choice == "3":
                event_id = prompt_input("Masukkan Event ID (0 batal)")
                if event_id == "0":
                    continue
                event = event_service.get_event_detail(event_id, only_approved=False)
                _display_admin_event_detail(event)
                pause()
            elif choice == "4":
                _create_event_flow(admin_user)
            elif choice == "5":
                _edit_event_flow(admin_user)
            elif choice == "6":
                events = event_service.list_events(only_approved=False)
                _render_admin_events_table(events)
                if not events:
                    pause()
                    continue
                event_id = prompt_input("Masukkan Event ID yang akan dihapus (0 batal)")
                if event_id == "0":
                    continue
                target = event_service.get_event_detail(event_id, only_approved=False)
                if confirm_action(
                    f"Yakin ingin menghapus event '{target['title']}' (beserta data pendaftarannya)?"
                ):
                    event_service.delete_event(target["id"])
                    print_success("Event berhasil dihapus.")
                pause()
            elif choice == "0":
                return
            else:
                print_error("Menu selection is not valid.")
                pause()
        except (ValidationError, NotFoundError, DuplicateError, DatabaseError) as exc:
            print_error(str(exc))
            pause()


def _verify_events_menu(admin_user: dict) -> None:
    while True:
        print_header("ADMIN - VERIFY EVENTS")
        try:
            pending_events = event_service.list_events(
                only_approved=False, status="Pending"
            )
            print("Daftar Event Menunggu Verifikasi (Pending):")
            _render_admin_events_table(pending_events)

            print("\n1. Verifikasi Event berdasarkan Event ID")
            print("2. Lihat Semua Event (Semua Status)")
            print("0. Kembali ke Dashboard")

            choice = prompt_menu()
            if choice == "0":
                return
            if choice == "2":
                all_events = event_service.list_events(only_approved=False)
                _render_admin_events_table(all_events)
                pause()
                continue
            if choice != "1":
                print_error("Menu selection is not valid.")
                pause()
                continue

            event_id = prompt_input("Masukkan Event ID yang akan diverifikasi (0 batal)")
            if event_id == "0":
                continue

            event = event_service.get_event_detail(event_id, only_approved=False)
            _display_admin_event_detail(event)

            print_subheader("Keputusan Verifikasi")
            print("1. Approve (Publikasikan Event)")
            print("2. Reject (Tolak Event)")
            print("0. Batal")

            decision = prompt_menu("Keputusan")
            if decision == "1":
                updated = event_service.verify_event(
                    event["id"], admin_user["id"], approve=True
                )
                print_success(
                    f"Event '{updated['title']}' berhasil disetujui (Approved) dan dipublikasikan."
                )
            elif decision == "2":
                updated = event_service.verify_event(
                    event["id"], admin_user["id"], approve=False
                )
                print_success(f"Event '{updated['title']}' telah ditolak (Rejected).")
            elif decision == "0":
                print_info("Verifikasi dibatalkan.")
            else:
                print_error("Menu selection is not valid.")
            pause()
        except (ValidationError, NotFoundError, DatabaseError) as exc:
            print_error(str(exc))
            pause()


# =====================================================================
# 6. MONITORING REGISTRATIONS
# =====================================================================

def _render_registrations_table(regs: list[dict]) -> None:
    rows = [
        [
            r["id"],
            r["event_title"],
            r["student_name"],
            r["student_id"] or "-",
            r["student_email"],
            format_datetime(r["registration_date"]),
            r["status"],
        ]
        for r in regs
    ]
    print_table(
        ["Reg ID", "Event", "Mahasiswa", "NIM", "Email", "Tgl Daftar", "Status"],
        rows,
        max_col_width=22,
    )


def _monitoring_registrations_menu() -> None:
    while True:
        print_header("ADMIN - MONITORING REGISTRATIONS")
        print("1. Ringkasan Kuota & Pendaftaran per Event")
        print("2. Lihat Peserta Berdasarkan Event ID")
        print("3. Lihat Semua Data Pendaftaran")
        print("4. Ubah Status Pendaftaran Peserta")
        print("0. Kembali ke Dashboard")

        choice = prompt_menu()
        try:
            if choice == "1":
                summary = registration_service.get_event_registration_summary()
                rows = [
                    [
                        s["event_id"],
                        s["title"],
                        s["event_status"],
                        s["quota"],
                        s["registered_count"],
                        s["attended_count"],
                        s["cancelled_count"],
                        s["remaining_quota"],
                    ]
                    for s in summary
                ]
                print_table(
                    [
                        "Event ID",
                        "Judul Event",
                        "Status",
                        "Kuota",
                        "Registered",
                        "Attended",
                        "Cancelled",
                        "Sisa",
                    ],
                    rows,
                    max_col_width=22,
                )
                pause()
            elif choice == "2":
                events = event_service.list_events(only_approved=False)
                _render_admin_events_table(events)
                if not events:
                    pause()
                    continue
                event_id = prompt_input("Masukkan Event ID (0 batal)")
                if event_id == "0":
                    continue
                event_service.get_event_detail(event_id, only_approved=False)
                regs = registration_service.list_registrations(event_id=event_id)
                _render_registrations_table(regs)
                pause()
            elif choice == "3":
                regs = registration_service.list_registrations()
                _render_registrations_table(regs)
                pause()
            elif choice == "4":
                regs = registration_service.list_registrations()
                _render_registrations_table(regs)
                if not regs:
                    pause()
                    continue
                reg_id = prompt_input("Masukkan Registration ID (0 batal)")
                if reg_id == "0":
                    continue
                print(f"Pilihan status: {', '.join(VALID_REGISTRATION_STATUSES)}")
                new_status = prompt_input("Status baru")
                updated = registration_service.update_registration_status(
                    reg_id, new_status
                )
                print_success(
                    f"Status pendaftaran #{updated['id']} ({updated['student_name']}) "
                    f"diubah menjadi '{updated['status']}'."
                )
                pause()
            elif choice == "0":
                return
            else:
                print_error("Menu selection is not valid.")
                pause()
        except (ValidationError, NotFoundError, DatabaseError) as exc:
            print_error(str(exc))
            pause()


# =====================================================================
# ADMIN DASHBOARD ENTRYPOINT
# =====================================================================

def run_admin_dashboard(admin_user: dict) -> None:
    """Main interactive loop for an authenticated Admin user."""
    while True:
        print_header("ADMIN DASHBOARD - ITP EVENT MANAGEMENT")
        print(f"Login sebagai : {admin_user['name']} ({admin_user['email']})")

        try:
            stats = event_service.get_dashboard_stats()
            print_line()
            print(
                f"Users: {stats['total_users']} | "
                f"Organisasi: {stats['total_organizations']} | "
                f"Kategori: {stats['total_categories']}"
            )
            print(
                f"Events: {stats['total_events']} "
                f"(Pending: {stats['pending_events']}, Approved: {stats['approved_events']}, "
                f"Rejected: {stats['rejected_events']}) | "
                f"Pendaftaran: {stats['total_registrations']}"
            )
        except DatabaseError as exc:
            print_warning(f"Gagal memuat ringkasan dashboard: {exc}")

        print_subheader("Admin Menu")
        print("1. Manage Users")
        print("2. Manage Organizations")
        print("3. Manage Event Categories")
        print("4. Manage Events")
        print("5. Verify Events")
        print("6. Monitoring Registrations")
        print("0. Logout")

        choice = prompt_menu()
        if choice == "1":
            _manage_users_menu(admin_user)
        elif choice == "2":
            _manage_organizations_menu()
        elif choice == "3":
            _manage_categories_menu()
        elif choice == "4":
            _manage_events_menu(admin_user)
        elif choice == "5":
            _verify_events_menu(admin_user)
        elif choice == "6":
            _monitoring_registrations_menu()
        elif choice == "0":
            if confirm_action("Apakah Anda yakin ingin logout?"):
                print_success("Anda telah logout dari akun Admin.")
                return
        else:
            print_error("Menu selection is not valid.")
            pause()
