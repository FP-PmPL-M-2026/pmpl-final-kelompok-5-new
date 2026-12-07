"""Event registration monitoring service (Admin)."""

from __future__ import annotations

from typing import Optional

from src.database.connection import (
    NotFoundError,
    ValidationError,
    db_transaction,
)
from src.utils.validators import (
    validate_positive_int,
    validate_registration_status,
)


def get_event_registration_summary() -> list[dict]:
    """Return quota vs registration breakdown for every event."""
    with db_transaction() as cursor:
        cursor.execute(
            """
            SELECT
                e.id AS event_id,
                e.title,
                o.name AS organization_name,
                e.status AS event_status,
                e.quota,
                SUM(CASE WHEN er.status = 'Registered' THEN 1 ELSE 0 END) AS registered_count,
                SUM(CASE WHEN er.status = 'Attended' THEN 1 ELSE 0 END) AS attended_count,
                SUM(CASE WHEN er.status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled_count,
                COUNT(er.id) AS total_records
            FROM events e
            INNER JOIN organizations o ON o.id = e.organization_id
            LEFT JOIN event_registrations er ON er.event_id = e.id
            GROUP BY e.id, e.title, o.name, e.status, e.quota
            ORDER BY e.start_date ASC, e.id ASC
            """
        )
        rows = list(cursor.fetchall())

    for row in rows:
        reg = int(row["registered_count"] or 0)
        att = int(row["attended_count"] or 0)
        canc = int(row["cancelled_count"] or 0)
        active = reg + att
        row["registered_count"] = reg
        row["attended_count"] = att
        row["cancelled_count"] = canc
        row["active_count"] = active
        row["remaining_quota"] = max(int(row["quota"]) - active, 0)
    return rows


def list_registrations(
    event_id: Optional[int | str] = None,
    status: Optional[str] = None,
) -> list[dict]:
    """List student registrations, optionally filtered by event or status."""
    conditions: list[str] = []
    params: list = []

    if event_id not in (None, ""):
        eid = validate_positive_int(event_id, "Event ID")
        conditions.append("er.event_id = %s")
        params.append(eid)

    if status and status.strip():
        clean_status = validate_registration_status(status)
        conditions.append("er.status = %s")
        params.append(clean_status)

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    with db_transaction() as cursor:
        cursor.execute(
            f"""
            SELECT
                er.id,
                er.event_id,
                e.title AS event_title,
                er.user_id,
                u.name AS student_name,
                u.student_id,
                u.email AS student_email,
                er.registration_date,
                er.status
            FROM event_registrations er
            INNER JOIN events e ON e.id = er.event_id
            INNER JOIN users u ON u.id = er.user_id
            {where_clause}
            ORDER BY er.registration_date DESC, er.id DESC
            """,
            tuple(params),
        )
        return list(cursor.fetchall())


def update_registration_status(
    registration_id: int | str,
    new_status: str,
) -> dict:
    """Update a participant's registration status (Registered/Attended/Cancelled)."""
    rid = validate_positive_int(registration_id, "Registration ID")
    clean_status = validate_registration_status(new_status)

    with db_transaction() as cursor:
        cursor.execute(
            """
            SELECT
                er.id,
                er.event_id,
                er.status AS current_status,
                e.quota
            FROM event_registrations er
            INNER JOIN events e ON e.id = er.event_id
            WHERE er.id = %s
            LIMIT 1
            """,
            (rid,),
        )
        reg = cursor.fetchone()
        if not reg:
            raise NotFoundError(f"Data pendaftaran dengan ID {rid} tidak ditemukan.")

        # If re-activating a cancelled registration, verify quota availability
        if reg["current_status"] == "Cancelled" and clean_status in (
            "Registered",
            "Attended",
        ):
            cursor.execute(
                """
                SELECT COUNT(*) AS cnt
                FROM event_registrations
                WHERE event_id = %s AND status IN ('Registered', 'Attended')
                """,
                (reg["event_id"],),
            )
            active_count = cursor.fetchone()["cnt"]
            if active_count >= reg["quota"]:
                raise ValidationError(
                    "Tidak dapat mengaktifkan pendaftaran karena kuota event sudah penuh."
                )

        cursor.execute(
            "UPDATE event_registrations SET status = %s WHERE id = %s",
            (clean_status, rid),
        )

        cursor.execute(
            """
            SELECT
                er.id,
                er.event_id,
                e.title AS event_title,
                er.user_id,
                u.name AS student_name,
                u.student_id,
                er.registration_date,
                er.status
            FROM event_registrations er
            INNER JOIN events e ON e.id = er.event_id
            INNER JOIN users u ON u.id = er.user_id
            WHERE er.id = %s
            LIMIT 1
            """,
            (rid,),
        )
        return cursor.fetchone()
