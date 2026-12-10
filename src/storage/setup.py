"""Initial seed verification for JSON storage (default roles & 1 initial Admin)."""

from __future__ import annotations

from src.storage.json_store import json_transaction, next_id, now_str
from src.utils.security import hash_password

DEFAULT_ROLES = [
    (
        "Admin",
        "Pengelola sistem yang bertanggung jawab mengelola pengguna, "
        "organisasi, kategori, event, dan memantau pendaftaran.",
    ),
    (
        "Student",
        "Mahasiswa yang telah memiliki akun dan dapat mencari event, "
        "melihat detail, serta mendaftar sebagai peserta.",
    ),
]

SEED_ADMIN_NAME = "Admin ITP"
SEED_ADMIN_EMAIL = "admin@itp.ac.id"
SEED_ADMIN_PASSWORD = "admin123"


def ensure_initial_data() -> dict:
    """Ensure JSON file, default roles, and at least 1 Admin account exist."""
    created_admin = False

    with json_transaction(write=True) as data:
        # 1. Seed default roles
        for role_name, role_desc in DEFAULT_ROLES:
            exists = any(
                r["name"].lower() == role_name.lower() for r in data["roles"]
            )
            if not exists:
                data["roles"].append(
                    {
                        "id": next_id(data, "roles"),
                        "name": role_name,
                        "description": role_desc,
                    }
                )

        # 2. Auto-seed 1 Admin account if no Admin exists yet
        admin_role = next(
            (r for r in data["roles"] if r["name"].lower() == "admin"),
            None,
        )
        if admin_role is not None:
            has_admin = any(
                u["role_id"] == admin_role["id"] for u in data["users"]
            )
            if not has_admin:
                timestamp = now_str()
                data["users"].append(
                    {
                        "id": next_id(data, "users"),
                        "role_id": admin_role["id"],
                        "name": SEED_ADMIN_NAME,
                        "email": SEED_ADMIN_EMAIL,
                        "password": hash_password(SEED_ADMIN_PASSWORD),
                        "student_id": None,
                        "created_at": timestamp,
                        "updated_at": timestamp,
                    }
                )
                created_admin = True

    return {
        "created_admin": created_admin,
        "has_admin": True,
        "admin_email": SEED_ADMIN_EMAIL,
        "admin_password": SEED_ADMIN_PASSWORD,
    }
