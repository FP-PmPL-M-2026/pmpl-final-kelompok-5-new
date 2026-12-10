"""Initial seed verification for JSON storage (roles and admin check)."""

from __future__ import annotations

from src.storage.json_store import json_transaction, next_id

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


def ensure_initial_data() -> dict:
    """Ensure the JSON file and default roles exist, and report if an Admin exists."""
    with json_transaction(write=True) as data:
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

        admin_role = next(
            (r for r in data["roles"] if r["name"].lower() == "admin"),
            None,
        )
        has_admin = False
        if admin_role is not None:
            has_admin = any(
                u["role_id"] == admin_role["id"] for u in data["users"]
            )

    return {"has_admin": has_admin}
