"""MySQL database connection and transaction management."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from src.config import get_db_config


class DatabaseError(Exception):
    """Raised when a database connection or query error occurs."""


class ValidationError(Exception):
    """Raised when user input or business rules fail validation."""


class NotFoundError(Exception):
    """Raised when a requested record cannot be found."""


class DuplicateError(Exception):
    """Raised when a unique constraint would be violated."""


def _import_pymysql():
    try:
        import pymysql  # type: ignore
        import pymysql.cursors  # type: ignore

        return pymysql
    except ImportError as exc:
        raise DatabaseError(
            "Driver MySQL (pymysql) belum terpasang. "
            "Jalankan: pip install -r requirements.txt"
        ) from exc


def create_connection():
    """Open a new MySQL connection using configured credentials."""
    pymysql = _import_pymysql()
    cfg = get_db_config()
    try:
        return pymysql.connect(
            host=cfg["host"],
            port=cfg["port"],
            user=cfg["user"],
            password=cfg["password"],
            database=cfg["database"],
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=False,
        )
    except Exception as exc:
        raise DatabaseError(
            f"Gagal terhubung ke MySQL ({cfg['host']}:{cfg['port']}/{cfg['database']}): {exc}"
        ) from exc


@contextmanager
def db_transaction() -> Iterator:
    """Context manager providing a cursor wrapped in a DB transaction."""
    pymysql = _import_pymysql()
    conn = create_connection()
    cursor = conn.cursor()
    try:
        yield cursor
        conn.commit()
    except pymysql.err.DataError as exc:
        conn.rollback()
        raise ValidationError(
            "Input tidak sesuai tipe data atau melebihi batas panjang kolom database."
        ) from exc
    except pymysql.err.IntegrityError as exc:
        conn.rollback()
        code = exc.args[0] if exc.args else None
        if code == 1062:
            raise DuplicateError("Data duplikat terdeteksi pada kolom unik.") from exc
        if code in (1451, 1452):
            raise DatabaseError(
                "Operasi gagal karena data masih terhubung dengan tabel lain (Foreign Key)."
            ) from exc
        raise DatabaseError(f"Pelanggaran integritas data: {exc}") from exc
    except (ValidationError, NotFoundError, DuplicateError):
        conn.rollback()
        raise
    except DatabaseError:
        conn.rollback()
        raise
    except Exception as exc:
        conn.rollback()
        raise DatabaseError(f"Kesalahan database: {exc}") from exc
    finally:
        cursor.close()
        conn.close()


def test_connection() -> None:
    """Verify that the MySQL database is reachable."""
    with db_transaction() as cursor:
        cursor.execute("SELECT 1")
