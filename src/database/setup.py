"""Initial seed verification for roles and initial admin account."""

from __future__ import annotations

from src.config import get_default_admin_config
from src.database.connection import db_transaction
from src.utils.security import hash_password


def ensure_initial_data() -> dict:
    """Ensure required roles and (if configured in .env) an initial admin exist.

    Never hardcodes or returns plaintext credentials.
    """
    created_admin = False
    missing_admin = False

    with db_transaction() as cursor:
        # 1. Ensure default roles exist (case-insensitive check)
        default_roles = [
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

        for role_name, role_desc in default_roles:
            cursor.execute(
                "SELECT id FROM roles WHERE LOWER(name) = LOWER(%s) LIMIT 1",
                (role_name,),
            )
            if cursor.fetchone() is None:
                cursor.execute(
                    "INSERT INTO roles (name, description) VALUES (%s, %s)",
                    (role_name, role_desc),
                )

        # 2. Ensure at least one Admin user exists (only from .env, never hardcoded)
        cursor.execute(
            "SELECT id FROM roles WHERE LOWER(name) = 'admin' LIMIT 1"
        )
        admin_role = cursor.fetchone()
        if admin_role:
            cursor.execute(
                "SELECT id FROM users WHERE role_id = %s LIMIT 1",
                (admin_role["id"],),
            )
            if cursor.fetchone() is None:
                admin_cfg = get_default_admin_config()
                if admin_cfg:
                    cursor.execute(
                        """
                        INSERT INTO users (role_id, name, email, password, student_id)
                        VALUES (%s, %s, %s, %s, NULL)
                        """,
                        (
                            admin_role["id"],
                            admin_cfg["name"],
                            admin_cfg["email"].lower(),
                            hash_password(admin_cfg["password"]),
                        ),
                    )
                    created_admin = True
                else:
                    missing_admin = True

    return {
        "created_default_admin": created_admin,
        "missing_admin": missing_admin,
    }
