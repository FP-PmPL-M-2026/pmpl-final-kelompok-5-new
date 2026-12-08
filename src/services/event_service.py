"""Event management, discovery, quota calculation, and verification service."""

from __future__ import annotations

from typing import Optional

from src.database.connection import (
    NotFoundError,
    ValidationError,
    db_transaction,
)
from src.utils.validators import (
    MAX_UNSIGNED_INT,
    validate_datetime,
    validate_event_schedule,
    validate_event_status,
    validate_positive_int,
    validate_text,
)

BASE_EVENT_SELECT = """
    SELECT
        e.id,
        e.organization_id,
        o.name AS organization_name,
        o.contact_email AS organization_email,
        o.contact_phone AS organization_phone,
        e.category_id,
        c.name AS category_name,
        e.created_by,
        creator.name AS created_by_name,
        e.verified_by,
        verifier.name AS verified_by_name,
        e.title,
        e.description,
        e.location,
        e.start_date,
        e.end_date,
        e.registration_deadline,
        e.quota,
        e.status,
        e.created_at,
        e.updated_at,
        COALESCE(reg.active_count, 0) AS registered_count,
        CASE
            WHEN e.quota > COALESCE(reg.active_count, 0)
            THEN e.quota - COALESCE(reg.active_count, 0)
            ELSE 0
        END AS remaining_quota
    FROM events e
    INNER JOIN organizations o ON o.id = e.organization_id
    INNER JOIN categories c ON c.id = e.category_id
    INNER JOIN users creator ON creator.id = e.created_by
    LEFT JOIN users verifier ON verifier.id = e.verified_by
    LEFT JOIN (
        SELECT
            event_id,
            COUNT(*) AS active_count
        FROM event_registrations
        WHERE status IN ('Registered', 'Attended')
        GROUP BY event_id
    ) reg ON reg.event_id = e.id
"""


def list_events(
    only_approved: bool = False,
    keyword: Optional[str] = None,
    category_id: Optional[int | str] = None,
    organization_id: Optional[int | str] = None,
    status: Optional[str] = None,
) -> list[dict]:
    """List events with optional filters and computed quota metrics."""
    conditions: list[str] = []
    params: list = []

    if only_approved:
        conditions.append("e.status = 'Approved'")
    elif status and status.strip():
        clean_status = validate_event_status(status)
        conditions.append("e.status = %s")
        params.append(clean_status)

    if keyword and keyword.strip():
        like = f"%{keyword.strip()}%"
        conditions.append(
            "(e.title LIKE %s OR COALESCE(e.description, '') LIKE %s "
            "OR e.location LIKE %s OR o.name LIKE %s OR c.name LIKE %s)"
        )
        params.extend([like, like, like, like, like])

    if category_id not in (None, ""):
        cid = validate_positive_int(category_id, "Category ID")
        conditions.append("e.category_id = %s")
        params.append(cid)

    if organization_id not in (None, ""):
        oid = validate_positive_int(organization_id, "Organization ID")
        conditions.append("e.organization_id = %s")
        params.append(oid)

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    with db_transaction() as cursor:
        cursor.execute(
            f"""
            {BASE_EVENT_SELECT}
            {where_clause}
            ORDER BY e.start_date ASC, e.id ASC
            """,
            tuple(params),
        )
        return list(cursor.fetchall())


def get_event_detail(
    event_id: int | str,
    only_approved: bool = False,
) -> dict:
    """Get full event details including quota availability."""
    eid = validate_positive_int(event_id, "Event ID")
    extra_filter = "AND e.status = 'Approved'" if only_approved else ""

    with db_transaction() as cursor:
        cursor.execute(
            f"""
            {BASE_EVENT_SELECT}
            WHERE e.id = %s {extra_filter}
            LIMIT 1
            """,
            (eid,),
        )
        event = cursor.fetchone()

    if not event:
        raise NotFoundError("Event not found.")
    return event


def create_event(
    organization_id: int | str,
    category_id: int | str,
    created_by: int,
    title: str,
    description: Optional[str],
    location: str,
    start_date: str,
    end_date: str,
    registration_deadline: str,
    quota: int | str,
    approve_immediately: bool = False,
) -> dict:
    """Create a new event (Pending by default, or Approved if verified immediately)."""
    oid = validate_positive_int(
        organization_id, "Organization ID", max_value=MAX_UNSIGNED_INT
    )
    cid = validate_positive_int(
        category_id, "Category ID", max_value=MAX_UNSIGNED_INT
    )
    clean_title = validate_text(title, "Judul event", min_len=3, max_len=200)
    clean_desc = validate_text(
        description or "", "Deskripsi event", max_len=5000, required=False
    )
    clean_location = validate_text(location, "Lokasi event", min_len=2, max_len=255)
    parsed_start = validate_datetime(start_date, "Tanggal mulai")
    parsed_end = validate_datetime(end_date, "Tanggal selesai")
    parsed_deadline = validate_datetime(registration_deadline, "Batas pendaftaran")
    validate_event_schedule(parsed_start, parsed_end, parsed_deadline)
    clean_quota = validate_positive_int(quota, "Kuota", max_value=MAX_UNSIGNED_INT)

    status = "Approved" if approve_immediately else "Pending"
    verified_by = created_by if approve_immediately else None

    with db_transaction() as cursor:
        cursor.execute("SELECT id FROM organizations WHERE id = %s LIMIT 1", (oid,))
        if not cursor.fetchone():
            raise NotFoundError(f"Organisasi dengan ID {oid} tidak ditemukan.")

        cursor.execute("SELECT id FROM categories WHERE id = %s LIMIT 1", (cid,))
        if not cursor.fetchone():
            raise NotFoundError(f"Kategori dengan ID {cid} tidak ditemukan.")

        cursor.execute(
            """
            INSERT INTO events (
                organization_id,
                category_id,
                created_by,
                verified_by,
                title,
                description,
                location,
                start_date,
                end_date,
                registration_deadline,
                quota,
                status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                oid,
                cid,
                created_by,
                verified_by,
                clean_title,
                clean_desc,
                clean_location,
                parsed_start,
                parsed_end,
                parsed_deadline,
                clean_quota,
                status,
            ),
        )
        new_id = cursor.lastrowid

    return get_event_detail(new_id)


def update_event(
    event_id: int | str,
    organization_id: int | str,
    category_id: int | str,
    title: str,
    description: Optional[str],
    location: str,
    start_date: str,
    end_date: str,
    registration_deadline: str,
    quota: int | str,
    status: str,
    admin_id: int,
) -> dict:
    """Update an existing event's attributes and status."""
    eid = validate_positive_int(event_id, "Event ID")
    oid = validate_positive_int(
        organization_id, "Organization ID", max_value=MAX_UNSIGNED_INT
    )
    cid = validate_positive_int(
        category_id, "Category ID", max_value=MAX_UNSIGNED_INT
    )
    clean_title = validate_text(title, "Judul event", min_len=3, max_len=200)
    clean_desc = validate_text(
        description or "", "Deskripsi event", max_len=5000, required=False
    )
    clean_location = validate_text(location, "Lokasi event", min_len=2, max_len=255)
    parsed_start = validate_datetime(start_date, "Tanggal mulai")
    parsed_end = validate_datetime(end_date, "Tanggal selesai")
    parsed_deadline = validate_datetime(registration_deadline, "Batas pendaftaran")
    validate_event_schedule(parsed_start, parsed_end, parsed_deadline)
    clean_quota = validate_positive_int(quota, "Kuota", max_value=MAX_UNSIGNED_INT)
    clean_status = validate_event_status(status)

    with db_transaction() as cursor:
        cursor.execute(
            "SELECT id, verified_by FROM events WHERE id = %s LIMIT 1",
            (eid,),
        )
        existing = cursor.fetchone()
        if not existing:
            raise NotFoundError("Event not found.")

        cursor.execute("SELECT id FROM organizations WHERE id = %s LIMIT 1", (oid,))
        if not cursor.fetchone():
            raise NotFoundError(f"Organisasi dengan ID {oid} tidak ditemukan.")

        cursor.execute("SELECT id FROM categories WHERE id = %s LIMIT 1", (cid,))
        if not cursor.fetchone():
            raise NotFoundError(f"Kategori dengan ID {cid} tidak ditemukan.")

        cursor.execute(
            """
            SELECT COUNT(*) AS cnt
            FROM event_registrations
            WHERE event_id = %s AND status IN ('Registered', 'Attended')
            """,
            (eid,),
        )
        active_regs = cursor.fetchone()["cnt"]
        if clean_quota < active_regs:
            raise ValidationError(
                f"Kuota ({clean_quota}) tidak boleh lebih kecil dari jumlah peserta aktif ({active_regs})."
            )

        verified_by = existing["verified_by"]
        if clean_status in ("Approved", "Rejected"):
            verified_by = admin_id

        cursor.execute(
            """
            UPDATE events
            SET
                organization_id = %s,
                category_id = %s,
                verified_by = %s,
                title = %s,
                description = %s,
                location = %s,
                start_date = %s,
                end_date = %s,
                registration_deadline = %s,
                quota = %s,
                status = %s
            WHERE id = %s
            """,
            (
                oid,
                cid,
                verified_by,
                clean_title,
                clean_desc,
                clean_location,
                parsed_start,
                parsed_end,
                parsed_deadline,
                clean_quota,
                clean_status,
                eid,
            ),
        )

    return get_event_detail(eid)


def verify_event(event_id: int | str, admin_id: int, approve: bool) -> dict:
    """Verify an event by approving (publish) or rejecting it."""
    eid = validate_positive_int(event_id, "Event ID")
    new_status = "Approved" if approve else "Rejected"

    with db_transaction() as cursor:
        cursor.execute(
            "SELECT id, status FROM events WHERE id = %s LIMIT 1",
            (eid,),
        )
        event = cursor.fetchone()
        if not event:
            raise NotFoundError("Event not found.")

        if event["status"] in ("Cancelled", "Completed"):
            raise ValidationError(
                f"Event berstatus '{event['status']}' tidak dapat diverifikasi ulang."
            )

        cursor.execute(
            """
            UPDATE events
            SET status = %s, verified_by = %s
            WHERE id = %s
            """,
            (new_status, admin_id, eid),
        )

    return get_event_detail(eid)


def delete_event(event_id: int | str) -> None:
    """Delete an event by ID."""
    eid = validate_positive_int(event_id, "Event ID")
    with db_transaction() as cursor:
        cursor.execute("SELECT id FROM events WHERE id = %s LIMIT 1", (eid,))
        if not cursor.fetchone():
            raise NotFoundError("Event not found.")

        cursor.execute("DELETE FROM events WHERE id = %s", (eid,))


def get_dashboard_stats() -> dict:
    """Fetch summary counts for the Admin Dashboard."""
    with db_transaction() as cursor:
        cursor.execute("SELECT COUNT(*) AS cnt FROM users")
        total_users = cursor.fetchone()["cnt"]

        cursor.execute("SELECT COUNT(*) AS cnt FROM organizations")
        total_orgs = cursor.fetchone()["cnt"]

        cursor.execute("SELECT COUNT(*) AS cnt FROM categories")
        total_categories = cursor.fetchone()["cnt"]

        cursor.execute(
            """
            SELECT status, COUNT(*) AS cnt
            FROM events
            GROUP BY status
            """
        )
        status_counts = {row["status"]: row["cnt"] for row in cursor.fetchall()}

        cursor.execute("SELECT COUNT(*) AS cnt FROM event_registrations")
        total_registrations = cursor.fetchone()["cnt"]

    total_events = sum(status_counts.values())
    return {
        "total_users": total_users,
        "total_organizations": total_orgs,
        "total_categories": total_categories,
        "total_events": total_events,
        "pending_events": status_counts.get("Pending", 0),
        "approved_events": status_counts.get("Approved", 0),
        "rejected_events": status_counts.get("Rejected", 0),
        "cancelled_events": status_counts.get("Cancelled", 0),
        "completed_events": status_counts.get("Completed", 0),
        "total_registrations": total_registrations,
    }
