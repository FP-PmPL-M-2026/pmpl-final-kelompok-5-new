"""Authentication and account registration service."""

from __future__ import annotations

from src.database.connection import (
    DatabaseError,
    DuplicateError,
    ValidationError,
    db_transaction,
)
from src.utils.security import hash_password, verify_password
from src.utils.validators import (
    validate_email,
    validate_password,
    validate_student_id,
    validate_text,
)


def authenticate(email: str, password: str) -> dict:
    """Authenticate a user by email and password."""
    clean_email = validate_email(email, required=True)
    if not password:
        raise ValidationError("Invalid email or password.")

    with db_transaction() as cursor:
        cursor.execute(
            """
            SELECT
                u.id,
                u.role_id,
                r.name AS role_name,
                u.name,
                u.email,
                u.password,
                u.student_id
            FROM users u
            INNER JOIN roles r ON r.id = u.role_id
            WHERE LOWER(u.email) = LOWER(%s)
            LIMIT 1
            """,
            (clean_email,),
        )
        user = cursor.fetchone()

    if not user or not verify_password(password, user["password"]):
        raise ValidationError("Invalid email or password.")

    return {
        "id": user["id"],
        "role_id": user["role_id"],
        "role_name": user["role_name"],
        "name": user["name"],
        "email": user["email"],
        "student_id": user["student_id"],
    }


def register_student(
    name: str,
    email: str,
    student_id: str,
    password: str,
    confirm_password: str,
) -> dict:
    """Register a new Student account (used by Guest)."""
    clean_name = validate_text(name, "Nama lengkap", min_len=2, max_len=100)
    clean_email = validate_email(email, required=True)
    clean_nim = validate_student_id(student_id, required=True)
    clean_password = validate_password(password, min_len=6)

    if clean_password != confirm_password:
        raise ValidationError("Konfirmasi password tidak cocok.")

    password_hash = hash_password(clean_password)

    with db_transaction() as cursor:
        cursor.execute(
            "SELECT id, name FROM roles WHERE LOWER(name) = 'student' LIMIT 1"
        )
        student_role = cursor.fetchone()
        if not student_role:
            raise DatabaseError(
                "Role 'Student' tidak ditemukan di database. Pastikan tabel roles sudah terisi."
            )

        cursor.execute(
            "SELECT id FROM users WHERE LOWER(email) = LOWER(%s) LIMIT 1",
            (clean_email,),
        )
        if cursor.fetchone():
            raise DuplicateError(f"Email '{clean_email}' sudah terdaftar.")

        cursor.execute(
            "SELECT id FROM users WHERE student_id = %s LIMIT 1",
            (clean_nim,),
        )
        if cursor.fetchone():
            raise DuplicateError(f"NIM '{clean_nim}' sudah terdaftar.")

        cursor.execute(
            """
            INSERT INTO users (role_id, name, email, password, student_id)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                student_role["id"],
                clean_name,
                clean_email,
                password_hash,
                clean_nim,
            ),
        )
        new_id = cursor.lastrowid

    return {
        "id": new_id,
        "role_id": student_role["id"],
        "role_name": student_role["name"],
        "name": clean_name,
        "email": clean_email,
        "student_id": clean_nim,
    }
