"""Input validation helpers for ITP Event Management System."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Optional

from src.database.connection import ValidationError

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_REGEX = re.compile(r"^[0-9+\-\s()]{7,20}$")
DATETIME_FORMAT = "%Y-%m-%d %H:%M"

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
    cleaned = (email or "").strip().lower()
    if not cleaned:
        if required:
            raise ValidationError("Email tidak boleh kosong.")
        return None
    if len(cleaned) > 150 or not EMAIL_REGEX.match(cleaned):
        raise ValidationError("Format email tidak valid.")
    return cleaned


def validate_password(password: str, min_len: int = 6) -> str:
    """Validate password length."""
    if not password or len(password) < min_len:
        raise ValidationError(f"Password minimal terdiri dari {min_len} karakter.")
    return password


def validate_student_id(
    student_id: Optional[str],
    required: bool = False,
) -> Optional[str]:
    """Validate NIM / student ID."""
    cleaned = (student_id or "").strip()
    if not cleaned:
        if required:
            raise ValidationError("NIM (Student ID) tidak boleh kosong.")
        return None
    if len(cleaned) > 30:
        raise ValidationError("NIM maksimal 30 karakter.")
    return cleaned


def validate_phone(phone: Optional[str], required: bool = False) -> Optional[str]:
    """Validate contact phone number."""
    cleaned = (phone or "").strip()
    if not cleaned:
        if required:
            raise ValidationError("Nomor telepon tidak boleh kosong.")
        return None
    if not PHONE_REGEX.match(cleaned):
        raise ValidationError("Format nomor telepon tidak valid (7-20 digit/karakter).")
    return cleaned


def validate_positive_int(value: str | int, field_name: str) -> int:
    """Validate a strictly positive integer."""
    try:
        parsed = int(str(value).strip())
    except (ValueError, TypeError) as exc:
        raise ValidationError(f"{field_name} harus berupa angka bulat.") from exc
    if parsed <= 0:
        raise ValidationError(f"{field_name} harus lebih besar dari 0.")
    return parsed


def validate_datetime(value: str | datetime, field_name: str) -> datetime:
    """Parse and validate a datetime in 'YYYY-MM-DD HH:MM' format."""
    if isinstance(value, datetime):
        return value
    cleaned = (value or "").strip()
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
    cleaned = (status or "").strip().lower()
    for allowed in VALID_EVENT_STATUSES:
        if allowed.lower() == cleaned:
            return allowed
    raise ValidationError(
        f"Status event tidak valid. Pilihan: {', '.join(VALID_EVENT_STATUSES)}."
    )


def validate_registration_status(status: str) -> str:
    """Validate an event registration status enum value (case-insensitive match)."""
    cleaned = (status or "").strip().lower()
    for allowed in VALID_REGISTRATION_STATUSES:
        if allowed.lower() == cleaned:
            return allowed
    raise ValidationError(
        f"Status pendaftaran tidak valid. Pilihan: {', '.join(VALID_REGISTRATION_STATUSES)}."
    )
