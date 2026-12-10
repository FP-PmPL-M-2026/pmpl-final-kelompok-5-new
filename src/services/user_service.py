"""User and Role management service (JSON storage)."""

from __future__ import annotations

from typing import Optional

from src.storage.json_store import (
    DuplicateError,
    NotFoundError,
    ValidationError,
    json_transaction,
    next_id,
    now_str,
)
from src.utils.security import hash_password
from src.utils.validators import (
    MAX_UNSIGNED_INT,
    validate_email,
    validate_password,
    validate_positive_int,
    validate_student_id,
    validate_text,
)


def _format_user(user: dict, role_map: dict[int, str]) -> dict:
    return {
        "id": user["id"],
        "role_id": user["role_id"],
        "role_name": role_map.get(user["role_id"], "-"),
        "name": user["name"],
        "email": user["email"],
        "student_id": user.get("student_id"),
        "created_at": user.get("created_at"),
        "updated_at": user.get("updated_at"),
    }


def list_roles() -> list[dict]:
    """Return all available roles."""
    with json_transaction(write=False) as data:
        return sorted(data["roles"], key=lambda r: r["id"])


def list_users(
    keyword: Optional[str] = None,
    role_name: Optional[str] = None,
) -> list[dict]:
    """List all users, optionally filtered by keyword or role name."""
    with json_transaction(write=False) as data:
        role_map = {r["id"]: r["name"] for r in data["roles"]}
        users = [_format_user(u, role_map) for u in data["users"]]

    if keyword and keyword.strip():
        kw = keyword.strip().lower()
        users = [
            u
            for u in users
            if kw in u["name"].lower()
            or kw in u["email"].lower()
            or kw in (u["student_id"] or "").lower()
        ]

    if role_name and role_name.strip():
        target_role = role_name.strip().lower()
        users = [u for u in users if u["role_name"].lower() == target_role]

    return sorted(users, key=lambda u: u["id"])


def get_user_by_id(user_id: int | str) -> dict:
    """Retrieve a single user by ID."""
    uid = validate_positive_int(user_id, "User ID")
    with json_transaction(write=False) as data:
        role_map = {r["id"]: r["name"] for r in data["roles"]}
        user = next((u for u in data["users"] if u["id"] == uid), None)
        if not user:
            raise NotFoundError(f"User dengan ID {uid} tidak ditemukan.")
        return _format_user(user, role_map)


def create_user(
    name: str,
    email: str,
    password: str,
    role_id: int | str,
    student_id: Optional[str] = None,
) -> dict:
    """Create a new user (Admin or Student)."""
    rid = validate_positive_int(role_id, "Role ID", max_value=MAX_UNSIGNED_INT)
    clean_name = validate_text(name, "Nama lengkap", min_len=2, max_len=100)
    clean_email = validate_email(email, required=True)
    clean_password = validate_password(password, min_len=6)
    timestamp = now_str()

    with json_transaction(write=True) as data:
        role = next((r for r in data["roles"] if r["id"] == rid), None)
        if not role:
            raise NotFoundError(f"Role dengan ID {rid} tidak ditemukan.")

        is_student = role["name"].lower() == "student"
        clean_nim = validate_student_id(student_id, required=is_student)

        if any(u["email"].lower() == clean_email.lower() for u in data["users"]):
            raise DuplicateError(f"Email '{clean_email}' sudah digunakan.")

        if clean_nim and any(u.get("student_id") == clean_nim for u in data["users"]):
            raise DuplicateError(f"NIM '{clean_nim}' sudah digunakan.")

        new_id = next_id(data, "users")
        record = {
            "id": new_id,
            "role_id": rid,
            "name": clean_name,
            "email": clean_email,
            "password": hash_password(clean_password),
            "student_id": clean_nim,
            "created_at": timestamp,
            "updated_at": timestamp,
        }
        data["users"].append(record)
        role_map = {r["id"]: r["name"] for r in data["roles"]}
        return _format_user(record, role_map)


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
    rid = validate_positive_int(role_id, "Role ID", max_value=MAX_UNSIGNED_INT)
    clean_name = validate_text(name, "Nama lengkap", min_len=2, max_len=100)
    clean_email = validate_email(email, required=True)

    with json_transaction(write=True) as data:
        user = next((u for u in data["users"] if u["id"] == uid), None)
        if not user:
            raise NotFoundError(f"User dengan ID {uid} tidak ditemukan.")

        role = next((r for r in data["roles"] if r["id"] == rid), None)
        if not role:
            raise NotFoundError(f"Role dengan ID {rid} tidak ditemukan.")

        is_student = role["name"].lower() == "student"
        clean_nim = validate_student_id(student_id, required=is_student)

        if any(
            u["email"].lower() == clean_email.lower() and u["id"] != uid
            for u in data["users"]
        ):
            raise DuplicateError(f"Email '{clean_email}' sudah digunakan user lain.")

        if clean_nim and any(
            u.get("student_id") == clean_nim and u["id"] != uid
            for u in data["users"]
        ):
            raise DuplicateError(f"NIM '{clean_nim}' sudah digunakan user lain.")

        user["role_id"] = rid
        user["name"] = clean_name
        user["email"] = clean_email
        user["student_id"] = clean_nim
        if new_password and new_password.strip():
            clean_pw = validate_password(new_password.strip(), min_len=6)
            user["password"] = hash_password(clean_pw)
        user["updated_at"] = now_str()

        role_map = {r["id"]: r["name"] for r in data["roles"]}
        return _format_user(user, role_map)


def delete_user(user_id: int | str, current_admin_id: int) -> None:
    """Delete a user by ID, preventing self-deletion or breaking event ownership."""
    uid = validate_positive_int(user_id, "User ID")
    if uid == current_admin_id:
        raise ValidationError("Anda tidak dapat menghapus akun yang sedang login.")

    with json_transaction(write=True) as data:
        user = next((u for u in data["users"] if u["id"] == uid), None)
        if not user:
            raise NotFoundError(f"User dengan ID {uid} tidak ditemukan.")

        if any(e["created_by"] == uid for e in data["events"]):
            raise ValidationError(
                "User tidak dapat dihapus karena masih tercatat sebagai pembuat event."
            )

        # Mirror ON DELETE SET NULL for events.verified_by
        for event in data["events"]:
            if event.get("verified_by") == uid:
                event["verified_by"] = None

        # Mirror ON DELETE CASCADE for event_registrations.user_id
        data["event_registrations"] = [
            r for r in data["event_registrations"] if r["user_id"] != uid
        ]
        data["users"] = [u for u in data["users"] if u["id"] != uid]
