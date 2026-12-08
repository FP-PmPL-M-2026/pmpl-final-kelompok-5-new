"""Input validation helpers for ITP Event Management System."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Collection, Optional

from src.database.connection import NotFoundError, ValidationError

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_REGEX = re.compile(r"^[0-9+\-\s()]{7,20}$")
STUDENT_ID_REGEX = re.compile(r"^[A-Za-z0-9._-]+$")
DATETIME_FORMAT = "%Y-%m-%d %H:%M"

MAX_UNSIGNED_INT = 4_294_967_295
MAX_UNSIGNED_BIGINT = 18_446_744_073_709_551_615

VALID_EVENT_STATUSES = ("Pending", "Approved", "Rejected", "Cancelled", "Completed")
VALID_REGISTRATION_STATUSES = ("Registered", "Cancelled", "Attended")


def validate_text(
    value: str,
    field_name: str,
    min_len: int = 1,
    max_len: int = 255,
    required: bool = True,
) -> Optional[str]:
    """Validate and trim a string field."""
    if value is not None and not isinstance(value, str):
        raise ValidationError(f"{field_name} harus berupa teks.")
    cleaned = (value or "").strip()
    if not cleaned:
        if required:
            raise ValidationError(f"{field_name} tidak boleh kosong.")
        return None
    if len(cleaned) < min_len:
        raise ValidationError(
            f"{field_name} minimal terdiri dari {min_len} karakter."
        )
    if len(cleaned) > max_len:
        raise ValidationError(
            f"{field_name} maksimal terdiri dari {max_len} karakter."
        )
    return cleaned


def validate_email(email: str, required: bool = True) -> Optional[str]:
    """Validate and normalize an email address."""
    if email is not None and not isinstance(email, str):
        raise ValidationError("Email harus berupa teks.")
    cleaned = (email or "").strip().lower()
    if not cleaned:
        if required:
            raise ValidationError("Email tidak boleh kosong.")
        return None
    if len(cleaned) > 150 or not EMAIL_REGEX.match(cleaned):
        raise ValidationError(
            "Format email tidak valid (contoh: nama@itp.ac.id)."
        )
    return cleaned


def validate_password(password: str, min_len: int = 6) -> str:
    """Validate password length."""
    if not isinstance(password, str) or not password or len(password) < min_len:
        raise ValidationError(f"Password minimal terdiri dari {min_len} karakter.")
    return password


def validate_student_id(
    student_id: Optional[str],
    required: bool = False,
) -> Optional[str]:
    """Validate NIM / student ID."""
    if student_id is not None and not isinstance(student_id, str):
        raise ValidationError("NIM (Student ID) harus berupa teks.")
    cleaned = (student_id or "").strip()
    if not cleaned:
        if required:
            raise ValidationError("NIM (Student ID) tidak boleh kosong.")
        return None
    if len(cleaned) < 3 or len(cleaned) > 30:
        raise ValidationError("NIM harus terdiri dari 3 sampai 30 karakter.")
    if not STUDENT_ID_REGEX.match(cleaned):
        raise ValidationError(
            "NIM hanya boleh berisi huruf, angka, titik (.), strip (-), atau underscore (_)."
        )
    return cleaned


def validate_phone(phone: Optional[str], required: bool = False) -> Optional[str]:
    """Validate contact phone number."""
    if phone is not None and not isinstance(phone, str):
        raise ValidationError("Nomor telepon harus berupa teks.")
    cleaned = (phone or "").strip()
    if not cleaned:
        if required:
            raise ValidationError("Nomor telepon tidak boleh kosong.")
        return None
    digit_count = sum(ch.isdigit() for ch in cleaned)
    if not PHONE_REGEX.match(cleaned) or digit_count < 7:
        raise ValidationError(
            "Format nomor telepon tidak valid (minimal 7 digit angka, maksimal 20 karakter)."
        )
    return cleaned


def validate_positive_int(
    value: str | int,
    field_name: str,
    max_value: int = MAX_UNSIGNED_BIGINT,
) -> int:
    """Validate a strictly positive integer (rejects letters, decimals, signs, booleans, overflow)."""
    if isinstance(value, bool):
        raise ValidationError(f"{field_name} harus berupa angka bulat positif.")

    if isinstance(value, int):
        parsed = value
    elif isinstance(value, str):
        cleaned = value.strip()
        if not cleaned or not cleaned.isascii() or not cleaned.isdigit():
            raise ValidationError(
                f"{field_name} harus berupa angka bulat positif (contoh: 1, 2, 3)."
            )
        parsed = int(cleaned)
    else:
        raise ValidationError(
            f"{field_name} harus berupa angka bulat positif (contoh: 1, 2, 3)."
        )

    if parsed <= 0:
        raise ValidationError(f"{field_name} harus lebih besar dari 0.")
    if parsed > max_value:
        raise ValidationError(
            f"{field_name} melebihi batas maksimum ({max_value})."
        )
    return parsed


def validate_id_in_choices(
    value: str | int,
    field_name: str,
    valid_ids: Collection[int],
) -> int:
    """Validate that an ID is a positive integer and exists in the allowed set."""
    parsed = validate_positive_int(value, field_name)
    if parsed not in valid_ids:
        raise NotFoundError(
            f"{field_name} '{parsed}' tidak ditemukan dalam daftar yang tersedia."
        )
    return parsed


def validate_datetime(value: str | datetime, field_name: str) -> datetime:
    """Parse and validate a datetime in 'YYYY-MM-DD HH:MM' format."""
    if isinstance(value, datetime):
        return value
    if not isinstance(value, str):
        raise ValidationError(
            f"{field_name} harus menggunakan format YYYY-MM-DD HH:MM (contoh: 2026-12-20 09:00)."
        )
    cleaned = value.strip()
    for fmt in (DATETIME_FORMAT, "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(cleaned, fmt)
        except ValueError:
            continue
    raise ValidationError(
        f"{field_name} harus menggunakan format YYYY-MM-DD HH:MM (contoh: 2026-12-20 09:00)."
    )


def validate_event_schedule(
    start_date: datetime,
    end_date: datetime,
    registration_deadline: datetime,
) -> None:
    """Validate chronological consistency of event dates."""
    if end_date <= start_date:
        raise ValidationError("Waktu selesai event harus setelah waktu mulai event.")
    if registration_deadline > start_date:
        raise ValidationError(
            "Batas pendaftaran tidak boleh melewati waktu mulai event."
        )


def validate_event_status(status: str) -> str:
    """Validate an event status enum value (case-insensitive match)."""
    if not isinstance(status, str):
        raise ValidationError(
            f"Status event tidak valid. Pilihan: {', '.join(VALID_EVENT_STATUSES)}."
        )
    cleaned = status.strip().lower()
    for allowed in VALID_EVENT_STATUSES:
        if allowed.lower() == cleaned:
            return allowed
    raise ValidationError(
        f"Status event tidak valid. Pilihan: {', '.join(VALID_EVENT_STATUSES)}."
    )


def validate_registration_status(status: str) -> str:
    """Validate an event registration status enum value (case-insensitive match)."""
    if not isinstance(status, str):
        raise ValidationError(
            f"Status pendaftaran tidak valid. Pilihan: {', '.join(VALID_REGISTRATION_STATUSES)}."
        )
    cleaned = status.strip().lower()
    for allowed in VALID_REGISTRATION_STATUSES:
        if allowed.lower() == cleaned:
            return allowed
    raise ValidationError(
        f"Status pendaftaran tidak valid. Pilihan: {', '.join(VALID_REGISTRATION_STATUSES)}."
    )
