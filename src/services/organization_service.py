"""Organization management service (JSON storage)."""

from __future__ import annotations

from typing import Optional

from src.storage.json_store import (
    NotFoundError,
    ValidationError,
    json_transaction,
    next_id,
    now_str,
)
from src.utils.validators import (
    MAX_UNSIGNED_INT,
    validate_email,
    validate_phone,
    validate_positive_int,
    validate_text,
)


def list_organizations(keyword: Optional[str] = None) -> list[dict]:
    """List all organizations, optionally filtered by keyword."""
    with json_transaction(write=False) as data:
        orgs = list(data["organizations"])

    if keyword and keyword.strip():
        kw = keyword.strip().lower()
        orgs = [
            o
            for o in orgs
            if kw in o["name"].lower() or kw in (o.get("description") or "").lower()
        ]

    return sorted(orgs, key=lambda o: o["id"])


def get_organization_by_id(org_id: int | str) -> dict:
    """Retrieve a single organization by ID."""
    oid = validate_positive_int(org_id, "Organization ID", max_value=MAX_UNSIGNED_INT)
    with json_transaction(write=False) as data:
        org = next((o for o in data["organizations"] if o["id"] == oid), None)
    if not org:
        raise NotFoundError(f"Organisasi dengan ID {oid} tidak ditemukan.")
    return org


def create_organization(
    name: str,
    description: Optional[str] = None,
    contact_email: Optional[str] = None,
    contact_phone: Optional[str] = None,
) -> dict:
    """Create a new campus organization."""
    clean_name = validate_text(name, "Nama organisasi", min_len=2, max_len=150)
    clean_desc = validate_text(
        description or "", "Deskripsi", max_len=2000, required=False
    )
    clean_email = validate_email(contact_email or "", required=False)
    clean_phone = validate_phone(contact_phone, required=False)
    timestamp = now_str()

    with json_transaction(write=True) as data:
        record = {
            "id": next_id(data, "organizations"),
            "name": clean_name,
            "description": clean_desc,
            "contact_email": clean_email,
            "contact_phone": clean_phone,
            "created_at": timestamp,
            "updated_at": timestamp,
        }
        data["organizations"].append(record)
        return record


def update_organization(
    org_id: int | str,
    name: str,
    description: Optional[str] = None,
    contact_email: Optional[str] = None,
    contact_phone: Optional[str] = None,
) -> dict:
    """Update an existing organization."""
    oid = validate_positive_int(org_id, "Organization ID", max_value=MAX_UNSIGNED_INT)
    clean_name = validate_text(name, "Nama organisasi", min_len=2, max_len=150)
    clean_desc = validate_text(
        description or "", "Deskripsi", max_len=2000, required=False
    )
    clean_email = validate_email(contact_email or "", required=False)
    clean_phone = validate_phone(contact_phone, required=False)

    with json_transaction(write=True) as data:
        org = next((o for o in data["organizations"] if o["id"] == oid), None)
        if not org:
            raise NotFoundError(f"Organisasi dengan ID {oid} tidak ditemukan.")

        org["name"] = clean_name
        org["description"] = clean_desc
        org["contact_email"] = clean_email
        org["contact_phone"] = clean_phone
        org["updated_at"] = now_str()
        return org


def delete_organization(org_id: int | str) -> None:
    """Delete an organization if no events depend on it."""
    oid = validate_positive_int(org_id, "Organization ID", max_value=MAX_UNSIGNED_INT)
    with json_transaction(write=True) as data:
        org = next((o for o in data["organizations"] if o["id"] == oid), None)
        if not org:
            raise NotFoundError(f"Organisasi dengan ID {oid} tidak ditemukan.")

        if any(e["organization_id"] == oid for e in data["events"]):
            raise ValidationError(
                "Organisasi tidak dapat dihapus karena masih digunakan oleh event."
            )

        data["organizations"] = [o for o in data["organizations"] if o["id"] != oid]
