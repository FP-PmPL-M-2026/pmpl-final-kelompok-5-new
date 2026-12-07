"""Event category management service."""

from __future__ import annotations

from typing import Optional

from src.database.connection import (
    DuplicateError,
    NotFoundError,
    ValidationError,
    db_transaction,
)
from src.utils.validators import validate_positive_int, validate_text


def list_categories(keyword: Optional[str] = None) -> list[dict]:
    """List all event categories."""
    params: list = []
    where_clause = ""
    if keyword and keyword.strip():
        like = f"%{keyword.strip()}%"
        where_clause = "WHERE name LIKE %s OR COALESCE(description, '') LIKE %s"
        params = [like, like]

    with db_transaction() as cursor:
        cursor.execute(
            f"""
            SELECT id, name, description
            FROM categories
            {where_clause}
            ORDER BY id ASC
            """,
            tuple(params),
        )
        return list(cursor.fetchall())


def get_category_by_id(category_id: int | str) -> dict:
    """Retrieve a category by ID."""
    cid = validate_positive_int(category_id, "Category ID")
    with db_transaction() as cursor:
        cursor.execute(
            "SELECT id, name, description FROM categories WHERE id = %s LIMIT 1",
            (cid,),
        )
        category = cursor.fetchone()
    if not category:
        raise NotFoundError(f"Kategori dengan ID {cid} tidak ditemukan.")
    return category


def create_category(name: str, description: Optional[str] = None) -> dict:
    """Create a new unique event category."""
    clean_name = validate_text(name, "Nama kategori", min_len=2, max_len=100)
    clean_desc = validate_text(
        description or "", "Deskripsi", max_len=1000, required=False
    )

    with db_transaction() as cursor:
        cursor.execute(
            "SELECT id FROM categories WHERE LOWER(name) = LOWER(%s) LIMIT 1",
            (clean_name,),
        )
        if cursor.fetchone():
            raise DuplicateError(f"Kategori '{clean_name}' sudah ada.")

        cursor.execute(
            "INSERT INTO categories (name, description) VALUES (%s, %s)",
            (clean_name, clean_desc),
        )
        new_id = cursor.lastrowid

    return get_category_by_id(new_id)


def update_category(
    category_id: int | str,
    name: str,
    description: Optional[str] = None,
) -> dict:
    """Update an existing category."""
    cid = validate_positive_int(category_id, "Category ID")
    clean_name = validate_text(name, "Nama kategori", min_len=2, max_len=100)
    clean_desc = validate_text(
        description or "", "Deskripsi", max_len=1000, required=False
    )

    with db_transaction() as cursor:
        cursor.execute("SELECT id FROM categories WHERE id = %s LIMIT 1", (cid,))
        if not cursor.fetchone():
            raise NotFoundError(f"Kategori dengan ID {cid} tidak ditemukan.")

        cursor.execute(
            "SELECT id FROM categories WHERE LOWER(name) = LOWER(%s) AND id <> %s LIMIT 1",
            (clean_name, cid),
        )
        if cursor.fetchone():
            raise DuplicateError(f"Kategori '{clean_name}' sudah digunakan.")

        cursor.execute(
            "UPDATE categories SET name = %s, description = %s WHERE id = %s",
            (clean_name, clean_desc, cid),
        )

    return get_category_by_id(cid)


def delete_category(category_id: int | str) -> None:
    """Delete a category if no events depend on it."""
    cid = validate_positive_int(category_id, "Category ID")
    with db_transaction() as cursor:
        cursor.execute("SELECT id FROM categories WHERE id = %s LIMIT 1", (cid,))
        if not cursor.fetchone():
            raise NotFoundError(f"Kategori dengan ID {cid} tidak ditemukan.")

        cursor.execute(
            "SELECT COUNT(*) AS cnt FROM events WHERE category_id = %s",
            (cid,),
        )
        if cursor.fetchone()["cnt"] > 0:
            raise ValidationError(
                "Kategori tidak dapat dihapus karena masih digunakan oleh event."
            )

        cursor.execute("DELETE FROM categories WHERE id = %s", (cid,))
