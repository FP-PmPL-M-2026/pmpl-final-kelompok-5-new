"""Event category management service (JSON storage)."""

from __future__ import annotations

from typing import Optional

from src.storage.json_store import (
    DuplicateError,
    NotFoundError,
    ValidationError,
    json_transaction,
    next_id,
)
from src.utils.validators import (
    MAX_UNSIGNED_INT,
    validate_positive_int,
    validate_text,
)


def list_categories(keyword: Optional[str] = None) -> list[dict]:
    """List all event categories."""
    with json_transaction(write=False) as data:
        categories = list(data["categories"])

    if keyword and keyword.strip():
        kw = keyword.strip().lower()
        categories = [
            c
            for c in categories
            if kw in c["name"].lower() or kw in (c.get("description") or "").lower()
        ]

    return sorted(categories, key=lambda c: c["id"])


def get_category_by_id(category_id: int | str) -> dict:
    """Retrieve a category by ID."""
    cid = validate_positive_int(category_id, "Category ID", max_value=MAX_UNSIGNED_INT)
    with json_transaction(write=False) as data:
        category = next((c for c in data["categories"] if c["id"] == cid), None)
    if not category:
        raise NotFoundError(f"Kategori dengan ID {cid} tidak ditemukan.")
    return category


def create_category(name: str, description: Optional[str] = None) -> dict:
    """Create a new unique event category."""
    clean_name = validate_text(name, "Nama kategori", min_len=2, max_len=100)
    clean_desc = validate_text(
        description or "", "Deskripsi", max_len=1000, required=False
    )

    with json_transaction(write=True) as data:
        if any(c["name"].lower() == clean_name.lower() for c in data["categories"]):
            raise DuplicateError(f"Kategori '{clean_name}' sudah ada.")

        record = {
            "id": next_id(data, "categories"),
            "name": clean_name,
            "description": clean_desc,
        }
        data["categories"].append(record)
        return record


def update_category(
    category_id: int | str,
    name: str,
    description: Optional[str] = None,
) -> dict:
    """Update an existing category."""
    cid = validate_positive_int(category_id, "Category ID", max_value=MAX_UNSIGNED_INT)
    clean_name = validate_text(name, "Nama kategori", min_len=2, max_len=100)
    clean_desc = validate_text(
        description or "", "Deskripsi", max_len=1000, required=False
    )

    with json_transaction(write=True) as data:
        category = next((c for c in data["categories"] if c["id"] == cid), None)
        if not category:
            raise NotFoundError(f"Kategori dengan ID {cid} tidak ditemukan.")

        if any(
            c["name"].lower() == clean_name.lower() and c["id"] != cid
            for c in data["categories"]
        ):
            raise DuplicateError(f"Kategori '{clean_name}' sudah digunakan.")

        category["name"] = clean_name
        category["description"] = clean_desc
        return category


def delete_category(category_id: int | str) -> None:
    """Delete a category if no events depend on it."""
    cid = validate_positive_int(category_id, "Category ID", max_value=MAX_UNSIGNED_INT)
    with json_transaction(write=True) as data:
        category = next((c for c in data["categories"] if c["id"] == cid), None)
        if not category:
            raise NotFoundError(f"Kategori dengan ID {cid} tidak ditemukan.")

        if any(e["category_id"] == cid for e in data["events"]):
            raise ValidationError(
                "Kategori tidak dapat dihapus karena masih digunakan oleh event."
            )

        data["categories"] = [c for c in data["categories"] if c["id"] != cid]
