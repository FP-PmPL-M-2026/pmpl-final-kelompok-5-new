"""Automated unit tests for ITP Event Management System (Guest & Admin)."""

from __future__ import annotations

import io
import unittest
from contextlib import contextmanager, redirect_stdout
from datetime import datetime
from unittest.mock import patch

from src.database.connection import DuplicateError, NotFoundError, ValidationError
from src.menus import guest_menu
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


if __name__ == "__main__":
    unittest.main()
