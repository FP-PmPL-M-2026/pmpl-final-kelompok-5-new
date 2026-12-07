"""Application configuration loader (.env and environment variables)."""

from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = PROJECT_ROOT / ".env"


def _load_env_file(path: Path) -> None:
    """Load environment variables from .env using python-dotenv or fallback parser."""
    try:
        from dotenv import load_dotenv  # type: ignore

        load_dotenv(dotenv_path=path)
        return
    except ImportError:
        pass

    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_env_file(ENV_PATH)


def get_db_config() -> dict:
    """Return MySQL connection settings from environment variables."""
    port_raw = os.getenv("DB_PORT", "3306").strip()
    try:
        port = int(port_raw)
    except ValueError:
        port = 3306

    return {
        "host": os.getenv("DB_HOST", "127.0.0.1"),
        "port": port,
        "user": os.getenv("DB_USER", "root"),
        "password": os.getenv("DB_PASSWORD", ""),
        "database": os.getenv("DB_NAME", "itp"),
    }


def get_default_admin_config() -> dict | None:
    """Return initial admin credentials strictly from environment variables.

    Returns None when credentials are not configured in .env so no
    hardcoded secrets exist in source code.
    """
    name = (os.getenv("DEFAULT_ADMIN_NAME") or "").strip()
    email = (os.getenv("DEFAULT_ADMIN_EMAIL") or "").strip()
    password = os.getenv("DEFAULT_ADMIN_PASSWORD") or ""

    if not email or not password:
        return None

    return {
        "name": name or "Administrator",
        "email": email,
        "password": password,
    }
