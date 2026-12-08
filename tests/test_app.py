"""Automated unit tests for ITP Event Management System (Guest, Student & Admin)."""

from __future__ import annotations

import io
import unittest
from contextlib import contextmanager, redirect_stdout
from datetime import datetime, timedelta
from unittest.mock import patch

from src.database.connection import DuplicateError, NotFoundError, ValidationError
from src.menus import admin_menu, guest_menu, student_menu
from src.services import (
    auth_service,
    category_service,
    event_service,
    organization_service,
    registration_service,
    user_service,
)
from src.utils import security, ui, validators


class FakeCursor:
    """Simple scripted cursor to verify service SQL & business logic."""

    def __init__(self, fetchone_seq=None, fetchall_seq=None, lastrowid=1):
        self._fetchone_seq = list(fetchone_seq or [])
        self._fetchall_seq = list(fetchall_seq or [])
        self.lastrowid = lastrowid
        self.executed = []

    def execute(self, sql, params=None):
        self.executed.append((sql.strip(), params))

    def fetchone(self):
        return self._fetchone_seq.pop(0) if self._fetchone_seq else None

    def fetchall(self):
        return self._fetchall_seq.pop(0) if self._fetchall_seq else []


@contextmanager
def make_fake_tx(cursor: FakeCursor):
    yield cursor


class TestSecurity(unittest.TestCase):
    def test_hash_and_verify_password(self):
        hashed = security.hash_password("rahasia123")
        self.assertNotEqual(hashed, "rahasia123")
        self.assertTrue(security.verify_password("rahasia123", hashed))
        self.assertFalse(security.verify_password("salah123", hashed))
        self.assertFalse(security.verify_password("", hashed))


class TestValidators(unittest.TestCase):
    def test_email_validation(self):
        self.assertEqual(validators.validate_email("  Admin@ITP.ac.id "), "admin@itp.ac.id")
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

    def test_positive_int_and_status(self):
        self.assertEqual(validators.validate_positive_int("50", "Kuota"), 50)
        with self.assertRaises(ValidationError):
            validators.validate_positive_int("0", "Kuota")
        self.assertEqual(validators.validate_event_status("approved"), "Approved")
        self.assertEqual(validators.validate_registration_status("attended"), "Attended")
        with self.assertRaises(ValidationError):
            validators.validate_event_status("InvalidStatus")


class TestAuthService(unittest.TestCase):
    def test_authenticate_success_and_wrong_password(self):
        pw_hash = security.hash_password("admin123")
        row = {
            "id": 1,
            "role_id": 1,
            "role_name": "Admin",
            "name": "Administrator ITP",
            "email": "admin@itp.ac.id",
            "password": pw_hash,
            "student_id": None,
        }
        with patch.object(
            auth_service, "db_transaction", return_value=make_fake_tx(FakeCursor([row]))
        ):
            user = auth_service.authenticate("admin@itp.ac.id", "admin123")
            self.assertEqual(user["role_name"], "Admin")
            self.assertNotIn("password", user)

        with patch.object(
            auth_service, "db_transaction", return_value=make_fake_tx(FakeCursor([row]))
        ):
            with self.assertRaises(ValidationError):
                auth_service.authenticate("admin@itp.ac.id", "wrongpass")

    def test_register_student_success_and_duplicate_email(self):
        cursor = FakeCursor(
            fetchone_seq=[
                {"id": 2, "name": "Student"},
                None,  # email not taken
                None,  # student_id not taken
            ],
            lastrowid=10,
        )
        with patch.object(auth_service, "db_transaction", return_value=make_fake_tx(cursor)):
            result = auth_service.register_student(
                name="Joshua Lionel",
                email="joshua@itp.ac.id",
                student_id="2601001",
                password="password123",
                confirm_password="password123",
            )
            self.assertEqual(result["id"], 10)
            self.assertEqual(result["role_name"], "Student")

        dup_cursor = FakeCursor(
            fetchone_seq=[{"id": 2, "name": "Student"}, {"id": 5}]
        )
        with patch.object(auth_service, "db_transaction", return_value=make_fake_tx(dup_cursor)):
            with self.assertRaises(DuplicateError):
                auth_service.register_student(
                    name="Joshua Lionel",
                    email="joshua@itp.ac.id",
                    student_id="2601001",
                    password="password123",
                    confirm_password="password123",
                )


class TestAdminServices(unittest.TestCase):
    def test_delete_user_prevents_self_delete(self):
        with self.assertRaises(ValidationError):
            user_service.delete_user(1, current_admin_id=1)

    def test_delete_organization_blocked_when_used_by_events(self):
        cursor = FakeCursor(fetchone_seq=[{"id": 3}, {"cnt": 2}])
        with patch.object(
            organization_service, "db_transaction", return_value=make_fake_tx(cursor)
        ):
            with self.assertRaises(ValidationError):
                organization_service.delete_organization(3)

    def test_create_category_duplicate_blocked(self):
        cursor = FakeCursor(fetchone_seq=[{"id": 1}])
        with patch.object(
            category_service, "db_transaction", return_value=make_fake_tx(cursor)
        ):
            with self.assertRaises(DuplicateError):
                category_service.create_category("Seminar", "Deskripsi")

    def test_verify_event_approve(self):
        verify_cursor = FakeCursor(fetchone_seq=[{"id": 7, "status": "Pending"}])
        detail_row = {
            "id": 7,
            "organization_id": 1,
            "organization_name": "HMTI ITP",
            "organization_email": "hmti@itp.ac.id",
            "organization_phone": "08123456789",
            "category_id": 1,
            "category_name": "Workshop",
            "created_by": 1,
            "created_by_name": "Administrator ITP",
            "verified_by": 1,
            "verified_by_name": "Administrator ITP",
            "title": "Workshop Python CLI",
            "description": "Belajar Python CLI",
            "location": "Lab Komputer 1",
            "start_date": datetime(2026, 12, 20, 9, 0),
            "end_date": datetime(2026, 12, 20, 12, 0),
            "registration_deadline": datetime(2026, 12, 19, 23, 59),
            "quota": 50,
            "status": "Approved",
            "created_at": datetime(2026, 12, 7, 10, 0),
            "updated_at": datetime(2026, 12, 7, 11, 0),
            "registered_count": 5,
            "remaining_quota": 45,
        }
        detail_cursor = FakeCursor(fetchone_seq=[detail_row])
        with patch.object(
            event_service,
            "db_transaction",
            side_effect=[make_fake_tx(verify_cursor), make_fake_tx(detail_cursor)],
        ):
            updated = event_service.verify_event(7, admin_id=1, approve=True)
            self.assertEqual(updated["status"], "Approved")
            self.assertEqual(updated["remaining_quota"], 45)

    def test_registration_reactivation_checks_quota(self):
        cursor = FakeCursor(
            fetchone_seq=[
                {"id": 9, "event_id": 7, "current_status": "Cancelled", "quota": 20},
                {"cnt": 20},
            ]
        )
        with patch.object(
            registration_service, "db_transaction", return_value=make_fake_tx(cursor)
        ):
            with self.assertRaises(ValidationError):
                registration_service.update_registration_status(9, "Registered")

    def test_event_detail_not_found(self):
        cursor = FakeCursor(fetchone_seq=[None])
        with patch.object(event_service, "db_transaction", return_value=make_fake_tx(cursor)):
            with self.assertRaises(NotFoundError):
                event_service.get_event_detail(999, only_approved=True)


class TestGuestMenuUI(unittest.TestCase):
    def test_display_event_detail_card_shows_quota(self):
        sample = {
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
            "description": "Seminar pengenalan AI untuk mahasiswa.",
        }
        buf = io.StringIO()
        with redirect_stdout(buf):
            guest_menu.display_event_detail_card(sample)
        output = buf.getvalue()
        self.assertIn("Seminar AI Kampus", output)
        self.assertIn("Total Kuota        : 100", output)
        self.assertIn("Sisa Kuota         : 70 (TERSEDIA)", output)

    def test_table_rendering(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            ui.print_table(["ID", "Name"], [[1, "HMTI"], [2, "BEM"]])
        output = buf.getvalue()
        self.assertIn("HMTI", output)
        self.assertIn("BEM", output)


class TestStudentFeatures(unittest.TestCase):
    def test_register_for_event_success(self):
        future_deadline = datetime.now() + timedelta(days=2)
        future_start = datetime.now() + timedelta(days=3)
        cursor = FakeCursor(
            fetchone_seq=[
                {
                    "id": 5,
                    "title": "Workshop Python",
                    "status": "Approved",
                    "start_date": future_start,
                    "registration_deadline": future_deadline,
                    "quota": 50,
                },
                None,  # not registered yet
                {"cnt": 10},  # active registrations < quota
                {
                    "id": 21,
                    "event_id": 5,
                    "event_title": "Workshop Python",
                    "location": "Lab 1",
                    "start_date": future_start,
                    "user_id": 2,
                    "registration_date": datetime.now(),
                    "status": "Registered",
                },
            ],
            lastrowid=21,
        )
        with patch.object(
            registration_service, "db_transaction", return_value=make_fake_tx(cursor)
        ):
            reg = registration_service.register_for_event(user_id=2, event_id=5)
            self.assertEqual(reg["id"], 21)
            self.assertEqual(reg["status"], "Registered")

    def test_register_for_event_reactivates_cancelled_registration(self):
        future_deadline = datetime.now() + timedelta(days=2)
        future_start = datetime.now() + timedelta(days=3)
        cursor = FakeCursor(
            fetchone_seq=[
                {
                    "id": 5,
                    "title": "Workshop Python",
                    "status": "Approved",
                    "start_date": future_start,
                    "registration_deadline": future_deadline,
                    "quota": 50,
                },
                {"id": 15, "status": "Cancelled"},
                {"cnt": 10},
                {
                    "id": 15,
                    "event_id": 5,
                    "event_title": "Workshop Python",
                    "location": "Lab 1",
                    "start_date": future_start,
                    "user_id": 2,
                    "registration_date": datetime.now(),
                    "status": "Registered",
                },
            ]
        )
        with patch.object(
            registration_service, "db_transaction", return_value=make_fake_tx(cursor)
        ):
            reg = registration_service.register_for_event(user_id=2, event_id=5)
            self.assertEqual(reg["id"], 15)
            self.assertEqual(reg["status"], "Registered")

    def test_register_for_event_duplicate_blocked(self):
        future_deadline = datetime.now() + timedelta(days=2)
        future_start = datetime.now() + timedelta(days=3)
        cursor = FakeCursor(
            fetchone_seq=[
                {
                    "id": 5,
                    "title": "Workshop Python",
                    "status": "Approved",
                    "start_date": future_start,
                    "registration_deadline": future_deadline,
                    "quota": 50,
                },
                {"id": 15, "status": "Registered"},
            ]
        )
        with patch.object(
            registration_service, "db_transaction", return_value=make_fake_tx(cursor)
        ):
            with self.assertRaises(DuplicateError):
                registration_service.register_for_event(user_id=2, event_id=5)

    def test_register_for_event_quota_full_blocked(self):
        future_deadline = datetime.now() + timedelta(days=2)
        future_start = datetime.now() + timedelta(days=3)
        cursor = FakeCursor(
            fetchone_seq=[
                {
                    "id": 5,
                    "title": "Workshop Python",
                    "status": "Approved",
                    "start_date": future_start,
                    "registration_deadline": future_deadline,
                    "quota": 20,
                },
                None,
                {"cnt": 20},
            ]
        )
        with patch.object(
            registration_service, "db_transaction", return_value=make_fake_tx(cursor)
        ):
            with self.assertRaises(ValidationError):
                registration_service.register_for_event(user_id=2, event_id=5)

    def test_register_for_event_deadline_passed_and_unapproved_blocked(self):
        past_deadline = datetime.now() - timedelta(hours=1)
        future_start = datetime.now() + timedelta(days=1)
        expired_cursor = FakeCursor(
            fetchone_seq=[
                {
                    "id": 5,
                    "title": "Workshop Python",
                    "status": "Approved",
                    "start_date": future_start,
                    "registration_deadline": past_deadline,
                    "quota": 20,
                }
            ]
        )
        with patch.object(
            registration_service,
            "db_transaction",
            return_value=make_fake_tx(expired_cursor),
        ):
            with self.assertRaises(ValidationError):
                registration_service.register_for_event(user_id=2, event_id=5)

        pending_cursor = FakeCursor(
            fetchone_seq=[
                {
                    "id": 6,
                    "title": "Event Pending",
                    "status": "Pending",
                    "start_date": future_start,
                    "registration_deadline": datetime.now() + timedelta(days=1),
                    "quota": 20,
                }
            ]
        )
        with patch.object(
            registration_service,
            "db_transaction",
            return_value=make_fake_tx(pending_cursor),
        ):
            with self.assertRaises(ValidationError):
                registration_service.register_for_event(user_id=2, event_id=6)

    def test_cancel_student_registration_success_and_attended_blocked(self):
        future_start = datetime.now() + timedelta(days=2)
        ok_cursor = FakeCursor(
            fetchone_seq=[
                {
                    "id": 30,
                    "event_id": 5,
                    "user_id": 2,
                    "status": "Registered",
                    "event_title": "Workshop Python",
                    "start_date": future_start,
                    "event_status": "Approved",
                }
            ]
        )
        with patch.object(
            registration_service, "db_transaction", return_value=make_fake_tx(ok_cursor)
        ):
            result = registration_service.cancel_student_registration(
                user_id=2, registration_id=30
            )
            self.assertEqual(result["status"], "Cancelled")

        attended_cursor = FakeCursor(
            fetchone_seq=[
                {
                    "id": 31,
                    "event_id": 5,
                    "user_id": 2,
                    "status": "Attended",
                    "event_title": "Workshop Python",
                    "start_date": future_start,
                    "event_status": "Approved",
                }
            ]
        )
        with patch.object(
            registration_service,
            "db_transaction",
            return_value=make_fake_tx(attended_cursor),
        ):
            with self.assertRaises(ValidationError):
                registration_service.cancel_student_registration(
                    user_id=2, registration_id=31
                )

    def test_student_dashboard_stats(self):
        cursor = FakeCursor(
            fetchone_seq=[{"cnt": 4}],
            fetchall_seq=[
                [
                    {"status": "Registered", "cnt": 2},
                    {"status": "Attended", "cnt": 1},
                ]
            ],
        )
        with patch.object(
            registration_service, "db_transaction", return_value=make_fake_tx(cursor)
        ):
            stats = registration_service.get_student_dashboard_stats(user_id=2)
            self.assertEqual(stats["available_events"], 4)
            self.assertEqual(stats["registered_count"], 2)
            self.assertEqual(stats["attended_count"], 1)
            self.assertEqual(stats["cancelled_count"], 0)
            self.assertEqual(stats["active_count"], 3)

    def test_student_login_routes_to_student_dashboard(self):
        fake_student = {
            "id": 2,
            "role_id": 2,
            "role_name": "Student",
            "name": "Joshua Lionel",
            "email": "joshua@itp.ac.id",
            "student_id": "2601001",
        }
        with (
            patch("builtins.input", side_effect=["joshua@itp.ac.id", "1"]),
            patch.object(guest_menu, "prompt_password", return_value="secret123"),
            patch.object(auth_service, "authenticate", return_value=fake_student),
            patch.object(guest_menu, "run_student_dashboard") as mock_dashboard,
        ):
            buf = io.StringIO()
            with redirect_stdout(buf):
                guest_menu._handle_login()
            mock_dashboard.assert_called_once_with(fake_student)

    def test_student_registrations_table_rendering(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            student_menu._render_my_registrations_table(
                [
                    {
                        "id": 10,
                        "event_id": 5,
                        "event_title": "Seminar Cyber Security",
                        "organization_name": "HMTI",
                        "start_date": datetime(2026, 12, 25, 9, 0),
                        "location": "Aula ITP",
                        "status": "Registered",
                    }
                ]
            )
        output = buf.getvalue()
        self.assertIn("Seminar Cyber Security", output)
        self.assertIn("Registered", output)


class TestFailFastErrorHandling(unittest.TestCase):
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

    def test_validate_id_in_choices_checks_type_and_existence(self):
        self.assertEqual(validators.validate_id_in_choices("2", "Role ID", {1, 2}), 2)
        with self.assertRaises(ValidationError):
            validators.validate_id_in_choices("abc", "Role ID", {1, 2})
        with self.assertRaises(NotFoundError):
            validators.validate_id_in_choices("99", "Role ID", {1, 2})

    def test_validate_phone_and_student_id_strict(self):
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

    def test_create_event_stops_immediately_on_non_numeric_org_id(self):
        """If Organization ID is not an integer, CLI must fail fast without prompting Category/Title."""
        fake_orgs = [
            {
                "id": 1,
                "name": "HMTI",
                "contact_email": None,
                "contact_phone": None,
                "description": None,
            }
        ]
        fake_cats = [{"id": 1, "name": "Workshop", "description": None}]
        with (
            patch.object(
                organization_service, "list_organizations", return_value=fake_orgs
            ),
            patch.object(
                category_service, "list_categories", return_value=fake_cats
            ),
            patch("builtins.input", side_effect=["bukan_angka"]) as mock_input,
        ):
            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(ValidationError):
                    admin_menu._create_event_flow({"id": 1})
            # Only prompted once for Organization ID — did NOT continue to Category/Title/etc.
            self.assertEqual(mock_input.call_count, 1)

    def test_monitoring_update_stops_before_status_prompt_on_invalid_reg_id(self):
        """If Registration ID is invalid, CLI must NOT ask for new status."""
        fake_regs = [
            {
                "id": 10,
                "event_title": "Workshop Python",
                "student_name": "Budi",
                "student_id": "2601002",
                "student_email": "budi@itp.ac.id",
                "registration_date": datetime(2026, 12, 8, 10, 0),
                "status": "Registered",
            }
        ]
        # Sequence: select menu '4', enter invalid Reg ID 'abc', press Enter on pause, select '0' to exit
        with (
            patch.object(
                registration_service, "list_registrations", return_value=fake_regs
            ),
            patch("builtins.input", side_effect=["4", "abc", "", "0"]) as mock_input,
        ):
            buf = io.StringIO()
            with redirect_stdout(buf):
                admin_menu._monitoring_registrations_menu()
            output = buf.getvalue()
            self.assertIn("[ERROR] Registration ID harus berupa angka bulat positif", output)
            self.assertNotIn("Status baru", output)
            self.assertEqual(mock_input.call_count, 4)

    def test_student_cancel_stops_before_confirmation_on_invalid_reg_id(self):
        """If Student enters non-numeric Reg ID on Cancel, CLI must NOT ask confirmation."""
        fake_regs = [
            {
                "id": 10,
                "event_id": 5,
                "event_title": "Workshop Python",
                "organization_name": "HMTI",
                "start_date": datetime(2026, 12, 25, 9, 0),
                "location": "Lab 1",
                "status": "Registered",
            }
        ]
        # Sequence: select '2' (Cancel), enter invalid Reg ID 'xyz', pause Enter, select '0' to exit
        with (
            patch.object(
                registration_service,
                "list_student_registrations",
                return_value=fake_regs,
            ),
            patch("builtins.input", side_effect=["2", "xyz", "", "0"]),
        ):
            buf = io.StringIO()
            with redirect_stdout(buf):
                student_menu._handle_my_registrations({"id": 2})
            output = buf.getvalue()
            self.assertIn("[ERROR] Registration ID harus berupa angka bulat positif", output)
            self.assertNotIn("Yakin ingin membatalkan", output)


if __name__ == "__main__":
    unittest.main()
