"""Automated end-to-end & unit tests for ITP Event Management System (JSON storage)."""

from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from src import config
from src.menus import admin_menu, guest_menu, student_menu
from src.services import (
    auth_service,
    category_service,
    event_service,
    organization_service,
    registration_service,
    user_service,
)
from src.storage.json_store import (
    DuplicateError,
    NotFoundError,
    StorageError,
    ValidationError,
    json_transaction,
)
from src.storage.setup import ensure_initial_data
from src.utils import security, ui, validators


class JsonStorageTestCase(unittest.TestCase):
    """Base test case providing an isolated temporary JSON file per test."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._orig_data_file = config.DATA_FILE
        config.DATA_FILE = Path(self._tmpdir.name) / "test_itp_data.json"
        ensure_initial_data()

    def tearDown(self):
        config.DATA_FILE = self._orig_data_file
        self._tmpdir.cleanup()


class TestSecurity(unittest.TestCase):
    def test_hash_and_verify_password(self):
        hashed = security.hash_password("rahasia123")
        self.assertNotEqual(hashed, "rahasia123")
        self.assertTrue(security.verify_password("rahasia123", hashed))
        self.assertFalse(security.verify_password("salah123", hashed))
        self.assertFalse(security.verify_password("", hashed))


class TestValidators(unittest.TestCase):
    def test_email_validation(self):
        self.assertEqual(
            validators.validate_email("  Admin@ITP.ac.id "), "admin@itp.ac.id"
        )
        with self.assertRaises(ValidationError):
            validators.validate_email("bukan-email")

    def test_schedule_validation(self):
        start = validators.validate_datetime("2026-12-20 09:00", "Mulai")
        end = validators.validate_datetime("2026-12-20 12:00", "Selesai")
        deadline = validators.validate_datetime("2026-12-19 23:59", "Batas")
        validators.validate_event_schedule(start, end, deadline)

        with self.assertRaises(ValidationError):
            validators.validate_event_schedule(start, start, deadline)

        late_deadline = validators.validate_datetime("2026-12-20 10:00", "Batas")
        with self.assertRaises(ValidationError):
            validators.validate_event_schedule(start, end, late_deadline)

    def test_validate_positive_int_rejects_wrong_types_and_overflow(self):
        for bad in ("abc", "1.5", "-3", "0", "+1", "1_000", True, None, ""):
            with self.assertRaises(ValidationError):
                validators.validate_positive_int(bad, "Event ID")

        with self.assertRaises(ValidationError):
            validators.validate_positive_int(
                validators.MAX_UNSIGNED_INT + 1,
                "Kuota",
                max_value=validators.MAX_UNSIGNED_INT,
            )

    def test_validate_id_in_choices_and_phone_and_student_id(self):
        self.assertEqual(validators.validate_id_in_choices("2", "Role ID", {1, 2}), 2)
        with self.assertRaises(ValidationError):
            validators.validate_id_in_choices("abc", "Role ID", {1, 2})
        with self.assertRaises(NotFoundError):
            validators.validate_id_in_choices("99", "Role ID", {1, 2})

        with self.assertRaises(ValidationError):
            validators.validate_phone("--------")
        with self.assertRaises(ValidationError):
            validators.validate_student_id("2601 001!", required=True)
        self.assertEqual(
            validators.validate_phone("+62 812-3456-7890"), "+62 812-3456-7890"
        )
        self.assertEqual(
            validators.validate_student_id("2601001", required=True), "2601001"
        )


class TestJsonStorageAndTransactions(JsonStorageTestCase):
    def test_initial_roles_and_default_admin_auto_seeded(self):
        roles = user_service.list_roles()
        role_names = {r["name"] for r in roles}
        self.assertEqual(role_names, {"Admin", "Student"})

        users = user_service.list_users()
        self.assertEqual(len(users), 1)
        self.assertEqual(users[0]["role_name"], "Admin")
        self.assertEqual(users[0]["email"], "admin@itp.ac.id")

        # Running ensure_initial_data again should not create duplicate admin
        second = ensure_initial_data()
        self.assertFalse(second["created_admin"])
        self.assertEqual(len(user_service.list_users()), 1)

    def test_transaction_rollback_on_error(self):
        with self.assertRaises(ValidationError):
            with json_transaction(write=True) as data:
                data["categories"].append(
                    {"id": 99, "name": "Temp", "description": None}
                )
                raise ValidationError("Batalkan transaksi")
        self.assertEqual(category_service.list_categories(), [])

    def test_corrupted_json_raises_storage_error(self):
        config.DATA_FILE.write_text("{not valid json", encoding="utf-8")
        with self.assertRaises(StorageError):
            category_service.list_categories()


class TestAuthAndAdminEndToEnd(JsonStorageTestCase):
    def setUp(self):
        super().setUp()
        self.admin = auth_service.authenticate("admin@itp.ac.id", "admin123")

    def test_authenticate_and_register_student(self):
        logged_in = auth_service.authenticate("admin@itp.ac.id", "admin123")
        self.assertEqual(logged_in["role_name"], "Admin")
        self.assertNotIn("password", logged_in)

        with self.assertRaises(ValidationError):
            auth_service.authenticate("admin@itp.ac.id", "wrongpass")

        student = auth_service.register_student(
            name="Joshua Lionel",
            email="joshua@itp.ac.id",
            student_id="2601001",
            password="password123",
            confirm_password="password123",
        )
        self.assertEqual(student["role_name"], "Student")

        with self.assertRaises(DuplicateError):
            auth_service.register_student(
                name="Duplicate Email",
                email="joshua@itp.ac.id",
                student_id="2601002",
                password="password123",
                confirm_password="password123",
            )

        with self.assertRaises(DuplicateError):
            auth_service.register_student(
                name="Duplicate NIM",
                email="other@itp.ac.id",
                student_id="2601001",
                password="password123",
                confirm_password="password123",
            )

    def test_user_organization_category_event_crud_and_integrity(self):
        # Cannot delete currently logged-in admin
        with self.assertRaises(ValidationError):
            user_service.delete_user(self.admin["id"], current_admin_id=self.admin["id"])

        org = organization_service.create_organization(
            name="HMTI ITP",
            description="Himpunan Mahasiswa TI",
            contact_email="hmti@itp.ac.id",
            contact_phone="081234567890",
        )
        cat = category_service.create_category("Workshop", "Kegiatan praktik")

        # Duplicate category blocked
        with self.assertRaises(DuplicateError):
            category_service.create_category("workshop", "Duplikat")

        start = (datetime.now() + timedelta(days=5)).strftime("%Y-%m-%d %H:%M")
        end = (datetime.now() + timedelta(days=5, hours=3)).strftime("%Y-%m-%d %H:%M")
        deadline = (datetime.now() + timedelta(days=4)).strftime("%Y-%m-%d %H:%M")

        ev = event_service.create_event(
            organization_id=org["id"],
            category_id=cat["id"],
            created_by=self.admin["id"],
            title="Workshop Python JSON",
            description="Belajar Python CLI + JSON",
            location="Lab Komputer 1",
            start_date=start,
            end_date=end,
            registration_deadline=deadline,
            quota=2,
            approve_immediately=False,
        )
        self.assertEqual(ev["status"], "Pending")
        self.assertEqual(event_service.list_events(only_approved=True), [])

        # Organization and category referenced by event cannot be deleted
        with self.assertRaises(ValidationError):
            organization_service.delete_organization(org["id"])
        with self.assertRaises(ValidationError):
            category_service.delete_category(cat["id"])

        # Approve event -> now visible to Guest/Student
        approved = event_service.verify_event(ev["id"], self.admin["id"], approve=True)
        self.assertEqual(approved["status"], "Approved")
        self.assertEqual(approved["verified_by_name"], "Admin ITP")
        self.assertEqual(len(event_service.list_events(only_approved=True)), 1)

        # Stats check
        stats = event_service.get_dashboard_stats()
        self.assertEqual(stats["total_organizations"], 1)
        self.assertEqual(stats["total_categories"], 1)
        self.assertEqual(stats["approved_events"], 1)


class TestStudentEndToEnd(JsonStorageTestCase):
    def setUp(self):
        super().setUp()
        self.admin = auth_service.authenticate("admin@itp.ac.id", "admin123")
        self.student1 = auth_service.register_student(
            "Joshua Lionel", "joshua@itp.ac.id", "2601001", "student123", "student123"
        )
        self.student2 = auth_service.register_student(
            "Budi Santoso", "budi@itp.ac.id", "2601002", "student123", "student123"
        )
        self.org = organization_service.create_organization("BEM ITP")
        self.cat = category_service.create_category("Seminar")

        self.future_start = (datetime.now() + timedelta(days=5)).strftime("%Y-%m-%d %H:%M")
        self.future_end = (datetime.now() + timedelta(days=5, hours=2)).strftime(
            "%Y-%m-%d %H:%M"
        )
        self.future_deadline = (datetime.now() + timedelta(days=4)).strftime(
            "%Y-%m-%d %H:%M"
        )

        self.event = event_service.create_event(
            organization_id=self.org["id"],
            category_id=self.cat["id"],
            created_by=self.admin["id"],
            title="Seminar AI Kampus",
            description="Pengenalan AI",
            location="Aula Utama",
            start_date=self.future_start,
            end_date=self.future_end,
            registration_deadline=self.future_deadline,
            quota=1,
            approve_immediately=True,
        )

    def test_register_duplicate_quota_cancel_and_reregister(self):
        # 1. Student 1 registers successfully
        reg1 = registration_service.register_for_event(
            self.student1["id"], self.event["id"]
        )
        self.assertEqual(reg1["status"], "Registered")

        # 2. Duplicate registration blocked
        with self.assertRaises(DuplicateError):
            registration_service.register_for_event(
                self.student1["id"], self.event["id"]
            )

        # 3. Quota full (quota=1) blocks Student 2
        with self.assertRaises(ValidationError):
            registration_service.register_for_event(
                self.student2["id"], self.event["id"]
            )

        # 4. Student 1 cancels -> frees slot
        cancelled = registration_service.cancel_student_registration(
            self.student1["id"], reg1["id"]
        )
        self.assertEqual(cancelled["status"], "Cancelled")

        # 5. Student 1 can re-register (updates existing row, keeps unique pair)
        rereg = registration_service.register_for_event(
            self.student1["id"], self.event["id"]
        )
        self.assertEqual(rereg["id"], reg1["id"])
        self.assertEqual(rereg["status"], "Registered")

        # 6. Admin marks Attended -> Student cannot cancel Attended
        registration_service.update_registration_status(reg1["id"], "Attended")
        with self.assertRaises(ValidationError):
            registration_service.cancel_student_registration(
                self.student1["id"], reg1["id"]
            )

        # 7. Student dashboard stats reflect Attended
        stats = registration_service.get_student_dashboard_stats(self.student1["id"])
        self.assertEqual(stats["available_events"], 1)
        self.assertEqual(stats["attended_count"], 1)
        self.assertEqual(stats["active_count"], 1)

    def test_register_blocked_for_unapproved_and_expired_event(self):
        pending = event_service.create_event(
            organization_id=self.org["id"],
            category_id=self.cat["id"],
            created_by=self.admin["id"],
            title="Event Pending",
            description="",
            location="Aula",
            start_date=self.future_start,
            end_date=self.future_end,
            registration_deadline=self.future_deadline,
            quota=10,
            approve_immediately=False,
        )
        with self.assertRaises(ValidationError):
            registration_service.register_for_event(self.student1["id"], pending["id"])

        past_deadline = (datetime.now() - timedelta(hours=2)).strftime("%Y-%m-%d %H:%M")
        expired = event_service.create_event(
            organization_id=self.org["id"],
            category_id=self.cat["id"],
            created_by=self.admin["id"],
            title="Event Expired Deadline",
            description="",
            location="Aula",
            start_date=self.future_start,
            end_date=self.future_end,
            registration_deadline=past_deadline,
            quota=10,
            approve_immediately=True,
        )
        with self.assertRaises(ValidationError):
            registration_service.register_for_event(self.student1["id"], expired["id"])


class TestCLIFailFastAndUI(JsonStorageTestCase):
    def test_student_login_routes_to_student_dashboard(self):
        auth_service.register_student(
            "Joshua Lionel", "joshua@itp.ac.id", "2601001", "secret123", "secret123"
        )
        with (
            patch("builtins.input", side_effect=["joshua@itp.ac.id", "1"]),
            patch.object(guest_menu, "prompt_password", return_value="secret123"),
            patch.object(guest_menu, "run_student_dashboard") as mock_dashboard,
        ):
            buf = io.StringIO()
            with redirect_stdout(buf):
                guest_menu._handle_login()
            mock_dashboard.assert_called_once()
            self.assertEqual(mock_dashboard.call_args[0][0]["role_name"], "Student")

    def test_create_event_stops_immediately_on_non_numeric_org_id(self):
        admin = auth_service.authenticate("admin@itp.ac.id", "admin123")
        organization_service.create_organization("HMTI")
        category_service.create_category("Workshop")
        with patch("builtins.input", side_effect=["bukan_angka"]) as mock_input:
            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(ValidationError):
                    admin_menu._create_event_flow(admin)
            self.assertEqual(mock_input.call_count, 1)

    def test_student_cancel_stops_before_confirmation_on_invalid_reg_id(self):
        admin = auth_service.authenticate("admin@itp.ac.id", "admin123")
        student = auth_service.register_student(
            "Joshua", "joshua@itp.ac.id", "2601001", "student123", "student123"
        )
        org = organization_service.create_organization("HMTI")
        cat = category_service.create_category("Workshop")
        start = (datetime.now() + timedelta(days=5)).strftime("%Y-%m-%d %H:%M")
        end = (datetime.now() + timedelta(days=5, hours=2)).strftime("%Y-%m-%d %H:%M")
        deadline = (datetime.now() + timedelta(days=4)).strftime("%Y-%m-%d %H:%M")
        ev = event_service.create_event(
            org["id"], cat["id"], admin["id"], "Workshop", "", "Lab 1",
            start, end, deadline, 10, approve_immediately=True,
        )
        registration_service.register_for_event(student["id"], ev["id"])

        with patch("builtins.input", side_effect=["2", "xyz", "", "0"]):
            buf = io.StringIO()
            with redirect_stdout(buf):
                student_menu._handle_my_registrations(student)
            output = buf.getvalue()
            self.assertIn(
                "[ERROR] Registration ID harus berupa angka bulat positif", output
            )
            self.assertNotIn("Yakin ingin membatalkan", output)

    def test_table_and_detail_card_rendering(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            ui.print_table(["ID", "Name"], [[1, "HMTI"], [2, "BEM"]])
            guest_menu.display_event_detail_card(
                {
                    "id": 1,
                    "title": "Seminar AI Kampus",
                    "status": "Approved",
                    "category_name": "Seminar",
                    "organization_name": "BEM ITP",
                    "organization_email": "bem@itp.ac.id",
                    "organization_phone": "0812000000",
                    "location": "Aula Utama ITP",
                    "start_date": datetime(2026, 12, 22, 9, 0),
                    "end_date": datetime(2026, 12, 22, 12, 0),
                    "registration_deadline": datetime(2026, 12, 21, 18, 0),
                    "quota": 100,
                    "registered_count": 30,
                    "remaining_quota": 70,
                    "description": "Seminar AI.",
                }
            )
        output = buf.getvalue()
        self.assertIn("HMTI", output)
        self.assertIn("Sisa Kuota         : 70 (TERSEDIA)", output)


if __name__ == "__main__":
    unittest.main()
