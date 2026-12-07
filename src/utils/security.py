"""Password hashing and verification utilities.

Uses bcrypt when installed, with a secure PBKDF2-HMAC-SHA256 fallback so
the application still works securely even before native packages are built.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets

try:
    import bcrypt  # type: ignore

    HAS_BCRYPT = True
except ImportError:
    bcrypt = None
    HAS_BCRYPT = False

PBKDF2_PREFIX = "pbkdf2_sha256"
PBKDF2_ITERATIONS = 260_000


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using bcrypt (or PBKDF2 fallback)."""
    if not plain_password:
        raise ValueError("Password tidak boleh kosong.")

    if HAS_BCRYPT:
        hashed = bcrypt.hashpw(
            plain_password.encode("utf-8"),
            bcrypt.gensalt(rounds=12),
        )
        return hashed.decode("utf-8")

    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        plain_password.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    )
    return f"{PBKDF2_PREFIX}${PBKDF2_ITERATIONS}${salt}${dk.hex()}"


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored password hash."""
    if not plain_password or not stored_hash:
        return False

    # bcrypt hash format ($2a$, $2b$, $2y$)
    if stored_hash.startswith(("$2a$", "$2b$", "$2y$")):
        if not HAS_BCRYPT:
            return False
        try:
            return bcrypt.checkpw(
                plain_password.encode("utf-8"),
                stored_hash.encode("utf-8"),
            )
        except ValueError:
            return False

    # PBKDF2 fallback format
    if stored_hash.startswith(f"{PBKDF2_PREFIX}$"):
        parts = stored_hash.split("$")
        if len(parts) != 4:
            return False
        _, iter_str, salt, expected_hex = parts
        try:
            iterations = int(iter_str)
        except ValueError:
            return False
        dk = hashlib.pbkdf2_hmac(
            "sha256",
            plain_password.encode("utf-8"),
            salt.encode("utf-8"),
            iterations,
        )
        return hmac.compare_digest(dk.hex(), expected_hex)

    return False
