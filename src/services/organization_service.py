"""Organization management service (UKM, organisasi, himpunan)."""

from __future__ import annotations

from typing import Optional

from src.database.connection import (
    NotFoundError,
    ValidationError,
    db_transaction,
)
from src.utils.validators import (
    validate_email,
    validate_phone,
    validate_positive_int,
    validate_text,
)


def list_organizations(keyword: Optional[str] = None) -> list[dict]:
    """List all organizations, optionally filtered by keyword."""
    params: list = []
    where_clause = ""
    if keyword and keyword.strip():
        like = f"%{keyword.strip()}%"
        where_clause = "WHERE name LIKE %s OR COALESCE(description, '') LIKE %s"
        params = [like, like]

    with db_transaction() as cursor:
        cursor.execute(
            f"""
            SELECT
                id,
                name,
                description,
                contact_email,
                contact_phone,
                created_at,
                updated_at
            FROM organizations
            {where_clause}
            ORDER BY id ASC
            """,
            tuple(params),
        )
        return list(cursor.fetchall())


def get_organization_by_id(org_id: int | str) -> dict:
    """Retrieve a single organization by ID."""
    oid = validate_positive_int(org_id, "Organization ID")
    with db_transaction() as cursor:
        cursor.execute(
            """
            SELECT
                id,
                name,
                description,
                contact_email,
                contact_phone,
                created_at,
                updated_at
            FROM organizations
            WHERE id = %s
            LIMIT 1
            """,
            (oid,),
        )
        org = cursor.fetchone()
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

    with db_transaction() as cursor:
        cursor.execute(
            """
            INSERT INTO organizations (name, description, contact_email, contact_phone)
            VALUES (%s, %s, %s, %s)
            """,
            (clean_name, clean_desc, clean_email, clean_phone),
        )
        new_id = cursor.lastrowid

    return get_organization_by_id(new_id)


def update_organization(
    org_id: int | str,
    name: str,
    description: Optional[str] = None,
    contact_email: Optional[str] = None,
    contact_phone: Optional[str] = None,
) -> dict:
    """Update an existing organization."""
    oid = validate_positive_int(org_id, "Organization ID")
    clean_name = validate_text(name, "Nama organisasi", min_len=2, max_len=150)
    clean_desc = validate_text(
        description or "", "Deskripsi", max_len=2000, required=False
    )
    clean_email = validate_email(contact_email or "", required=False)
    clean_phone = validate_phone(contact_phone, required=False)

    with db_transaction() as cursor:
        cursor.execute("SELECT id FROM organizations WHERE id = %s LIMIT 1", (oid,))
        if not cursor.fetchone():
            raise NotFoundError(f"Organisasi dengan ID {oid} tidak ditemukan.")

        cursor.execute(
            """
            UPDATE organizations
            SET name = %s, description = %s, contact_email = %s, contact_phone = %s
            WHERE id = %s
            """,
            (clean_name, clean_desc, clean_email, clean_phone, oid),
        )

    return get_organization_by_id(oid)


def delete_organization(org_id: int | str) -> None:
    """Delete an organization if no events depend on it."""
    oid = validate_positive_int(org_id, "Organization ID")
    with db_transaction() as cursor:
        cursor.execute("SELECT id FROM organizations WHERE id = %s LIMIT 1", (oid,))
        if not cursor.fetchone():
            raise NotFoundError(f"Organisasi dengan ID {oid} tidak ditemukan.")

        cursor.execute(
            "SELECT COUNT(*) AS cnt FROM events WHERE organization_id = %s",
            (oid,),
        )
        if cursor.fetchone()["cnt"] > 0:
            raise ValidationError(
                "Organisasi tidak dapat dihapus karena masih digunakan oleh event."
            )

        cursor.execute("DELETE FROM organizations WHERE id = %s", (oid,))
