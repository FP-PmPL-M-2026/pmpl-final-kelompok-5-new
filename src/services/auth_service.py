"""Authentication and account registration service (JSON storage)."""

from __future__ import annotations

from src.storage.json_store import (
    DuplicateError,
    StorageError,
    ValidationError,
    json_transaction,
    next_id,
    now_str,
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

    with json_transaction(write=False) as data:
        role_map = {r["id"]: r["name"] for r in data["roles"]}
        user = next(
            (u for u in data["users"] if u["email"].lower() == clean_email.lower()),
            None,
        )

    if not user or not verify_password(password, user["password"]):
        raise ValidationError("Invalid email or password.")

    role_name = role_map.get(user["role_id"])
    if not role_name:
        raise StorageError("Role pengguna tidak ditemukan di penyimpanan JSON.")

    return {
        "id": user["id"],
        "role_id": user["role_id"],
        "role_name": role_name,
        "name": user["name"],
        "email": user["email"],
        "student_id": user.get("student_id"),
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
    timestamp = now_str()

    with json_transaction(write=True) as data:
        student_role = next(
            (r for r in data["roles"] if r["name"].lower() == "student"),
            None,
        )
        if not student_role:
            raise StorageError(
                "Role 'Student' tidak ditemukan di penyimpanan data JSON."
            )

        if any(u["email"].lower() == clean_email.lower() for u in data["users"]):
            raise DuplicateError(f"Email '{clean_email}' sudah terdaftar.")

        if any(u.get("student_id") == clean_nim for u in data["users"]):
            raise DuplicateError(f"NIM '{clean_nim}' sudah terdaftar.")

        new_id = next_id(data, "users")
        data["users"].append(
            {
                "id": new_id,
                "role_id": student_role["id"],
                "name": clean_name,
                "email": clean_email,
                "password": password_hash,
                "student_id": clean_nim,
                "created_at": timestamp,
                "updated_at": timestamp,
            }
        )

    return {
        "id": new_id,
        "role_id": student_role["id"],
        "role_name": student_role["name"],
        "name": clean_name,
        "email": clean_email,
        "student_id": clean_nim,
    }


def create_initial_admin(
    name: str,
    email: str,
    password: str,
    confirm_password: str,
) -> dict:
    """Create the initial Admin account during first-time setup (no .env required)."""
    clean_name = validate_text(name, "Nama Admin", min_len=2, max_len=100)
    clean_email = validate_email(email, required=True)
    clean_password = validate_password(password, min_len=6)

    if clean_password != confirm_password:
        raise ValidationError("Konfirmasi password tidak cocok.")

    password_hash = hash_password(clean_password)
    timestamp = now_str()

    with json_transaction(write=True) as data:
        admin_role = next(
            (r for r in data["roles"] if r["name"].lower() == "admin"),
            None,
        )
        if not admin_role:
            raise StorageError("Role 'Admin' tidak ditemukan di penyimpanan data JSON.")

        if any(u["email"].lower() == clean_email.lower() for u in data["users"]):
            raise DuplicateError(f"Email '{clean_email}' sudah terdaftar.")

        new_id = next_id(data, "users")
        data["users"].append(
            {
                "id": new_id,
                "role_id": admin_role["id"],
                "name": clean_name,
                "email": clean_email,
                "password": password_hash,
                "student_id": None,
                "created_at": timestamp,
                "updated_at": timestamp,
            }
        )

    return {
        "id": new_id,
        "role_id": admin_role["id"],
        "role_name": admin_role["name"],
        "name": clean_name,
        "email": clean_email,
        "student_id": None,
    }
