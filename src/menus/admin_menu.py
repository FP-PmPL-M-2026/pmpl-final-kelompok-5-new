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
from src.utils.validators import (
    MAX_UNSIGNED_INT,
    VALID_EVENT_STATUSES,
    VALID_REGISTRATION_STATUSES,
    validate_datetime,
    validate_email,
    validate_event_schedule,
    validate_event_status,
    validate_id_in_choices,
    validate_password,
    validate_phone,
    validate_positive_int,
    validate_registration_status,
    validate_student_id,
    validate_text,
)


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
                if not roles:
                    raise NotFoundError("Belum ada data role di database.")
                print_table(
                    ["ID", "Role", "Deskripsi"],
                    [[r["id"], r["name"], r["description"]] for r in roles],
                    max_col_width=45,
                )
                role_map = {r["id"]: r["name"] for r in roles}
                role_id = validate_id_in_choices(
                    prompt_input("Pilih Role ID"),
                    "Role ID",
                    role_map.keys(),
                )
                is_student = role_map[role_id].lower() == "student"

                name = validate_text(
                    prompt_input("Nama Lengkap"),
                    "Nama lengkap",
                    min_len=2,
                    max_len=100,
                )
                email = validate_email(prompt_input("Email"), required=True)
                nim_prompt = (
                    "NIM / Student ID (wajib untuk Student)"
                    if is_student
                    else "NIM / Student ID (kosongkan jika Admin)"
                )
                student_id = validate_student_id(
                    prompt_input(nim_prompt, allow_empty=not is_student),
                    required=is_student,
                )
                password = validate_password(
                    prompt_password("Password (min 6 karakter)"),
                    min_len=6,
                )

                created = user_service.create_user(
                    name=name,
                    email=email,
                    password=password,
                    role_id=role_id,
                    student_id=student_id,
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
                raw_user_id = prompt_input("Masukkan User ID yang akan diedit (0 batal)")
                if raw_user_id == "0":
                    continue
                user_id = validate_positive_int(raw_user_id, "User ID")
                existing = user_service.get_user_by_id(user_id)

                roles = user_service.list_roles()
                print_table(
                    ["ID", "Role"],
                    [[r["id"], r["name"]] for r in roles],
                )
                role_map = {r["id"]: r["name"] for r in roles}
                print_info("Tekan Enter untuk mempertahankan nilai saat ini.")

                role_id = validate_id_in_choices(
                    prompt_input("Role ID", default=str(existing["role_id"])),
                    "Role ID",
                    role_map.keys(),
                )
                is_student = role_map[role_id].lower() == "student"

                name = validate_text(
                    prompt_input("Nama Lengkap", default=existing["name"]),
                    "Nama lengkap",
                    min_len=2,
                    max_len=100,
                )
                email = validate_email(
                    prompt_input("Email", default=existing["email"]),
                    required=True,
                )
                raw_student_id = prompt_input(
                    "NIM / Student ID (ketik '-' untuk mengosongkan)",
                    default=existing["student_id"] or "",
                    allow_empty=True,
                )
                if raw_student_id == "-":
                    raw_student_id = ""
                student_id = validate_student_id(raw_student_id, required=is_student)

                raw_new_pw = input(
                    "Password baru (kosongkan jika tidak diubah): "
                ).strip()
                new_pw = (
                    validate_password(raw_new_pw, min_len=6) if raw_new_pw else None
                )

                updated = user_service.update_user(
                    user_id=existing["id"],
                    name=name,
                    email=email,
                    role_id=role_id,
                    student_id=student_id,
                    new_password=new_pw,
                )
                print_success(f"User '{updated['name']}' berhasil diperbarui.")
                pause()
            elif choice == "5":
                users = user_service.list_users()
                _render_users_table(users)
                if not users:
                    pause()
                    continue
                raw_user_id = prompt_input("Masukkan User ID yang akan dihapus (0 batal)")
                if raw_user_id == "0":
                    continue
                user_id = validate_positive_int(raw_user_id, "User ID")
                if user_id == admin_user["id"]:
                    raise ValidationError(
                        "Anda tidak dapat menghapus akun yang sedang login."
                    )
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
                name = validate_text(
                    prompt_input("Nama Organisasi / UKM / Himpunan"),
                    "Nama organisasi",
                    min_len=2,
                    max_len=150,
                )
                description = validate_text(
                    prompt_input("Deskripsi (opsional)", allow_empty=True),
                    "Deskripsi",
                    max_len=2000,
                    required=False,
                )
                email = validate_email(
                    prompt_input("Email Kontak (opsional)", allow_empty=True),
                    required=False,
                )
                phone = validate_phone(
                    prompt_input("No. Telepon Kontak (opsional)", allow_empty=True),
                    required=False,
                )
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
                raw_org_id = prompt_input(
                    "Masukkan ID Organisasi yang akan diedit (0 batal)"
                )
                if raw_org_id == "0":
                    continue
                org_id = validate_positive_int(
                    raw_org_id, "Organization ID", max_value=MAX_UNSIGNED_INT
                )
                existing = organization_service.get_organization_by_id(org_id)
                print_info("Tekan Enter untuk mempertahankan nilai saat ini.")
                name = validate_text(
                    prompt_input("Nama Organisasi", default=existing["name"]),
                    "Nama organisasi",
                    min_len=2,
                    max_len=150,
                )
                description = validate_text(
                    prompt_input(
                        "Deskripsi",
                        default=existing["description"] or "",
                        allow_empty=True,
                    ),
                    "Deskripsi",
                    max_len=2000,
                    required=False,
                )
                email = validate_email(
                    prompt_input(
                        "Email Kontak",
                        default=existing["contact_email"] or "",
                        allow_empty=True,
                    ),
                    required=False,
                )
                phone = validate_phone(
                    prompt_input(
                        "No. Telepon Kontak",
                        default=existing["contact_phone"] or "",
                        allow_empty=True,
                    ),
                    required=False,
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
                raw_org_id = prompt_input(
                    "Masukkan ID Organisasi yang akan dihapus (0 batal)"
                )
                if raw_org_id == "0":
                    continue
                org_id = validate_positive_int(
                    raw_org_id, "Organization ID", max_value=MAX_UNSIGNED_INT
                )
                target = organization_service.get_organization_by_id(org_id)
                if confirm_action(
                    f"Yakin ingin menghapus organisasi '{target['name']}'?"
                ):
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
                name = validate_text(
                    prompt_input("Nama Kategori (contoh: Seminar, Workshop, Lomba)"),
                    "Nama kategori",
                    min_len=2,
                    max_len=100,
                )
                description = validate_text(
                    prompt_input("Deskripsi (opsional)", allow_empty=True),
                    "Deskripsi",
                    max_len=1000,
                    required=False,
                )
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
                raw_cat_id = prompt_input(
                    "Masukkan ID Kategori yang akan diedit (0 batal)"
                )
                if raw_cat_id == "0":
                    continue
                cat_id = validate_positive_int(
                    raw_cat_id, "Category ID", max_value=MAX_UNSIGNED_INT
                )
                existing = category_service.get_category_by_id(cat_id)
                print_info("Tekan Enter untuk mempertahankan nilai saat ini.")
                name = validate_text(
                    prompt_input("Nama Kategori", default=existing["name"]),
                    "Nama kategori",
                    min_len=2,
                    max_len=100,
                )
                description = validate_text(
                    prompt_input(
                        "Deskripsi",
                        default=existing["description"] or "",
                        allow_empty=True,
                    ),
                    "Deskripsi",
                    max_len=1000,
                    required=False,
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
                raw_cat_id = prompt_input(
                    "Masukkan ID Kategori yang akan dihapus (0 batal)"
                )
                if raw_cat_id == "0":
                    continue
                cat_id = validate_positive_int(
                    raw_cat_id, "Category ID", max_value=MAX_UNSIGNED_INT
                )
                target = category_service.get_category_by_id(cat_id)
                if confirm_action(
                    f"Yakin ingin menghapus kategori '{target['name']}'?"
                ):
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
    org_id = validate_id_in_choices(
        prompt_input("Pilih Organization ID"),
        "Organization ID",
        {o["id"] for o in orgs},
    )

    print("\nDaftar Kategori:")
    _render_categories_table(categories)
    category_id = validate_id_in_choices(
        prompt_input("Pilih Category ID"),
        "Category ID",
        {c["id"] for c in categories},
    )

    title = validate_text(
        prompt_input("Judul Event"), "Judul event", min_len=3, max_len=200
    )
    description = validate_text(
        prompt_input("Deskripsi Event (opsional)", allow_empty=True),
        "Deskripsi event",
        max_len=5000,
        required=False,
    )
    location = validate_text(
        prompt_input("Lokasi Event"), "Lokasi event", min_len=2, max_len=255
    )

    print_info("Format tanggal & waktu: YYYY-MM-DD HH:MM (contoh: 2026-12-20 09:00)")
    parsed_start = validate_datetime(
        prompt_input("Tanggal & Jam Mulai"), "Tanggal mulai"
    )
    parsed_end = validate_datetime(
        prompt_input("Tanggal & Jam Selesai"), "Tanggal selesai"
    )
    if parsed_end <= parsed_start:
        raise ValidationError("Waktu selesai event harus setelah waktu mulai event.")

    parsed_deadline = validate_datetime(
        prompt_input("Batas Pendaftaran"), "Batas pendaftaran"
    )
    validate_event_schedule(parsed_start, parsed_end, parsed_deadline)

    quota = validate_positive_int(
        prompt_input("Kuota Peserta"), "Kuota", max_value=MAX_UNSIGNED_INT
    )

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
        start_date=parsed_start,
        end_date=parsed_end,
        registration_deadline=parsed_deadline,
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

    raw_event_id = prompt_input("Masukkan Event ID yang akan diedit (0 batal)")
    if raw_event_id == "0":
        return
    event_id = validate_positive_int(raw_event_id, "Event ID")
    existing = event_service.get_event_detail(event_id, only_approved=False)
    _display_admin_event_detail(existing)

    orgs = organization_service.list_organizations()
    categories = category_service.list_categories()
    print_info("Tekan Enter untuk mempertahankan nilai saat ini.")

    print("\nOrganisasi tersedia:")
    _render_organizations_table(orgs)
    org_id = validate_id_in_choices(
        prompt_input("Organization ID", default=str(existing["organization_id"])),
        "Organization ID",
        {o["id"] for o in orgs},
    )

    print("\nKategori tersedia:")
    _render_categories_table(categories)
    category_id = validate_id_in_choices(
        prompt_input("Category ID", default=str(existing["category_id"])),
        "Category ID",
        {c["id"] for c in categories},
    )

    title = validate_text(
        prompt_input("Judul Event", default=existing["title"]),
        "Judul event",
        min_len=3,
        max_len=200,
    )
    description = validate_text(
        prompt_input(
            "Deskripsi Event",
            default=existing["description"] or "",
            allow_empty=True,
        ),
        "Deskripsi event",
        max_len=5000,
        required=False,
    )
    location = validate_text(
        prompt_input("Lokasi Event", default=existing["location"]),
        "Lokasi event",
        min_len=2,
        max_len=255,
    )
    parsed_start = validate_datetime(
        prompt_input(
            "Tanggal & Jam Mulai (YYYY-MM-DD HH:MM)",
            default=format_datetime(existing["start_date"]),
        ),
        "Tanggal mulai",
    )
    parsed_end = validate_datetime(
        prompt_input(
            "Tanggal & Jam Selesai (YYYY-MM-DD HH:MM)",
            default=format_datetime(existing["end_date"]),
        ),
        "Tanggal selesai",
    )
    if parsed_end <= parsed_start:
        raise ValidationError("Waktu selesai event harus setelah waktu mulai event.")

    parsed_deadline = validate_datetime(
        prompt_input(
            "Batas Pendaftaran (YYYY-MM-DD HH:MM)",
            default=format_datetime(existing["registration_deadline"]),
        ),
        "Batas pendaftaran",
    )
    validate_event_schedule(parsed_start, parsed_end, parsed_deadline)

    quota = validate_positive_int(
        prompt_input("Kuota Peserta", default=str(existing["quota"])),
        "Kuota",
        max_value=MAX_UNSIGNED_INT,
    )
    if quota < int(existing["registered_count"]):
        raise ValidationError(
            f"Kuota ({quota}) tidak boleh lebih kecil dari jumlah peserta aktif ({existing['registered_count']})."
        )

    print(f"Pilihan status: {', '.join(VALID_EVENT_STATUSES)}")
    status = validate_event_status(
        prompt_input("Status Event", default=existing["status"])
    )

    updated = event_service.update_event(
        event_id=existing["id"],
        organization_id=org_id,
        category_id=category_id,
        title=title,
        description=description,
        location=location,
        start_date=parsed_start,
        end_date=parsed_end,
        registration_deadline=parsed_deadline,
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
                status = validate_event_status(prompt_input("Masukkan status"))
                events = event_service.list_events(only_approved=False, status=status)
                _render_admin_events_table(events)
                pause()
            elif choice == "3":
                raw_event_id = prompt_input("Masukkan Event ID (0 batal)")
                if raw_event_id == "0":
                    continue
                event_id = validate_positive_int(raw_event_id, "Event ID")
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
                raw_event_id = prompt_input(
                    "Masukkan Event ID yang akan dihapus (0 batal)"
                )
                if raw_event_id == "0":
                    continue
                event_id = validate_positive_int(raw_event_id, "Event ID")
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

            raw_event_id = prompt_input(
                "Masukkan Event ID yang akan diverifikasi (0 batal)"
            )
            if raw_event_id == "0":
                continue

            event_id = validate_positive_int(raw_event_id, "Event ID")
            event = event_service.get_event_detail(event_id, only_approved=False)
            if event["status"] in ("Cancelled", "Completed"):
                raise ValidationError(
                    f"Event berstatus '{event['status']}' tidak dapat diverifikasi ulang."
                )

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
                raw_event_id = prompt_input("Masukkan Event ID (0 batal)")
                if raw_event_id == "0":
                    continue
                event_id = validate_positive_int(raw_event_id, "Event ID")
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
                raw_reg_id = prompt_input("Masukkan Registration ID (0 batal)")
                if raw_reg_id == "0":
                    continue
                reg_id = validate_id_in_choices(
                    raw_reg_id,
                    "Registration ID",
                    {r["id"] for r in regs},
                )
                print(f"Pilihan status: {', '.join(VALID_REGISTRATION_STATUSES)}")
                new_status = validate_registration_status(prompt_input("Status baru"))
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
