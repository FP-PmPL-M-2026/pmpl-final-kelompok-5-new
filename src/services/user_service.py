"""User and Role management service (Admin)."""

from __future__ import annotations

from typing import Optional

from src.database.connection import (
    DuplicateError,
    NotFoundError,
    ValidationError,
    db_transaction,
)
from src.utils.security import hash_password
from src.utils.validators import (
    validate_email,
    validate_password,
    validate_positive_int,
    validate_student_id,
    validate_text,
)


def list_roles() -> list[dict]:
    """Return all available roles."""
    with db_transaction() as cursor:
        cursor.execute("SELECT id, name, description FROM roles ORDER BY id ASC")
        return list(cursor.fetchall())


def list_users(
    keyword: Optional[str] = None,
    role_name: Optional[str] = None,
) -> list[dict]:
    """List all users, optionally filtered by keyword or role name."""
    conditions: list[str] = []
    params: list = []

    if keyword and keyword.strip():
        like = f"%{keyword.strip()}%"
        conditions.append(
            "(u.name LIKE %s OR u.email LIKE %s OR COALESCE(u.student_id, '') LIKE %s)"
        )
        params.extend([like, like, like])

    if role_name and role_name.strip():
        conditions.append("LOWER(r.name) = LOWER(%s)")
        params.append(role_name.strip())

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    with db_transaction() as cursor:
        cursor.execute(
            f"""
            SELECT
                u.id,
                u.role_id,
                r.name AS role_name,
                u.name,
                u.email,
                u.student_id,
                u.created_at,
                u.updated_at
            FROM users u
            INNER JOIN roles r ON r.id = u.role_id
            {where_clause}
            ORDER BY u.id ASC
            """,
            tuple(params),
        )
        return list(cursor.fetchall())


def get_user_by_id(user_id: int | str) -> dict:
    """Retrieve a single user by ID."""
    uid = validate_positive_int(user_id, "User ID")
    with db_transaction() as cursor:
        cursor.execute(
            """
            SELECT
                u.id,
                u.role_id,
                r.name AS role_name,
                u.name,
                u.email,
                u.student_id,
                u.created_at,
                u.updated_at
            FROM users u
            INNER JOIN roles r ON r.id = u.role_id
            WHERE u.id = %s
            LIMIT 1
            """,
            (uid,),
        )
        user = cursor.fetchone()
    if not user:
        raise NotFoundError(f"User dengan ID {uid} tidak ditemukan.")
    return user


def create_user(
    name: str,
    email: str,
    password: str,
    role_id: int | str,
    student_id: Optional[str] = None,
) -> dict:
    """Create a new user (Admin or Student)."""
    rid = validate_positive_int(role_id, "Role ID")
    clean_name = validate_text(name, "Nama lengkap", min_len=2, max_len=100)
    clean_email = validate_email(email, required=True)
    clean_password = validate_password(password, min_len=6)

    with db_transaction() as cursor:
        cursor.execute("SELECT id, name FROM roles WHERE id = %s LIMIT 1", (rid,))
        role = cursor.fetchone()
        if not role:
            raise NotFoundError(f"Role dengan ID {rid} tidak ditemukan.")

        is_student = role["name"].lower() == "student"
        clean_nim = validate_student_id(student_id, required=is_student)

        cursor.execute(
            "SELECT id FROM users WHERE LOWER(email) = LOWER(%s) LIMIT 1",
            (clean_email,),
        )
        if cursor.fetchone():
            raise DuplicateError(f"Email '{clean_email}' sudah digunakan.")

        if clean_nim:
            cursor.execute(
                "SELECT id FROM users WHERE student_id = %s LIMIT 1",
                (clean_nim,),
            )
            if cursor.fetchone():
                raise DuplicateError(f"NIM '{clean_nim}' sudah digunakan.")

        cursor.execute(
            """
            INSERT INTO users (role_id, name, email, password, student_id)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (rid, clean_name, clean_email, hash_password(clean_password), clean_nim),
        )
        new_id = cursor.lastrowid

    return get_user_by_id(new_id)


def update_user(
    user_id: int | str,
    name: str,
    email: str,
    role_id: int | str,
    student_id: Optional[str] = None,
    new_password: Optional[str] = None,
) -> dict:
    """Update an existing user's profile, role, and optionally password."""
    uid = validate_positive_int(user_id, "User ID")
    rid = validate_positive_int(role_id, "Role ID")
    clean_name = validate_text(name, "Nama lengkap", min_len=2, max_len=100)
    clean_email = validate_email(email, required=True)

    with db_transaction() as cursor:
        cursor.execute("SELECT id FROM users WHERE id = %s LIMIT 1", (uid,))
        if not cursor.fetchone():
            raise NotFoundError(f"User dengan ID {uid} tidak ditemukan.")

        cursor.execute("SELECT id, name FROM roles WHERE id = %s LIMIT 1", (rid,))
        role = cursor.fetchone()
        if not role:
            raise NotFoundError(f"Role dengan ID {rid} tidak ditemukan.")

        is_student = role["name"].lower() == "student"
        clean_nim = validate_student_id(student_id, required=is_student)

        cursor.execute(
            "SELECT id FROM users WHERE LOWER(email) = LOWER(%s) AND id <> %s LIMIT 1",
            (clean_email, uid),
        )
        if cursor.fetchone():
            raise DuplicateError(f"Email '{clean_email}' sudah digunakan user lain.")

        if clean_nim:
            cursor.execute(
                "SELECT id FROM users WHERE student_id = %s AND id <> %s LIMIT 1",
                (clean_nim, uid),
            )
            if cursor.fetchone():
                raise DuplicateError(f"NIM '{clean_nim}' sudah digunakan user lain.")

        if new_password and new_password.strip():
            clean_pw = validate_password(new_password.strip(), min_len=6)
            cursor.execute(
                """
                UPDATE users
                SET role_id = %s, name = %s, email = %s, student_id = %s, password = %s
                WHERE id = %s
                """,
                (rid, clean_name, clean_email, clean_nim, hash_password(clean_pw), uid),
            )
        else:
            cursor.execute(
                """
                UPDATE users
                SET role_id = %s, name = %s, email = %s, student_id = %s
                WHERE id = %s
                """,
                (rid, clean_name, clean_email, clean_nim, uid),
            )

    return get_user_by_id(uid)


def delete_user(user_id: int | str, current_admin_id: int) -> None:
    """Delete a user by ID, preventing self-deletion or breaking event ownership."""
    uid = validate_positive_int(user_id, "User ID")
    if uid == current_admin_id:
        raise ValidationError("Anda tidak dapat menghapus akun yang sedang login.")

    with db_transaction() as cursor:
        cursor.execute("SELECT id FROM users WHERE id = %s LIMIT 1", (uid,))
        if not cursor.fetchone():
            raise NotFoundError(f"User dengan ID {uid} tidak ditemukan.")

        cursor.execute(
            "SELECT COUNT(*) AS cnt FROM events WHERE created_by = %s",
            (uid,),
        )
        if cursor.fetchone()["cnt"] > 0:
            raise ValidationError(
                "User tidak dapat dihapus karena masih tercatat sebagai pembuat event."
            )

        cursor.execute("DELETE FROM users WHERE id = %s", (uid,))
