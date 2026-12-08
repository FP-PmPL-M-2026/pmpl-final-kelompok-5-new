"""Event registration service (Admin monitoring & Student participation)."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from src.database.connection import (
    DuplicateError,
    NotFoundError,
    ValidationError,
    db_transaction,
)
from src.utils.validators import (
    validate_positive_int,
    validate_registration_status,
)


# =====================================================================
# ADMIN MONITORING FUNCTIONS
# =====================================================================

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


# =====================================================================
# STUDENT PARTICIPATION FUNCTIONS
# =====================================================================

def get_student_event_registration(user_id: int, event_id: int | str) -> Optional[dict]:
    """Return a student's registration record for a specific event, if any."""
    eid = validate_positive_int(event_id, "Event ID")
    with db_transaction() as cursor:
        cursor.execute(
            """
            SELECT id, user_id, event_id, registration_date, status
            FROM event_registrations
            WHERE user_id = %s AND event_id = %s
            LIMIT 1
            """,
            (user_id, eid),
        )
        return cursor.fetchone()


def register_for_event(user_id: int, event_id: int | str) -> dict:
    """Register a student for an Approved event after checking deadline, quota, and duplicates."""
    eid = validate_positive_int(event_id, "Event ID")

    with db_transaction() as cursor:
        # Lock event row during transaction to keep quota check atomic
        cursor.execute(
            """
            SELECT
                id,
                title,
                status,
                start_date,
                registration_deadline,
                quota
            FROM events
            WHERE id = %s
            LIMIT 1
            FOR UPDATE
            """,
            (eid,),
        )
        event = cursor.fetchone()
        if not event:
            raise NotFoundError("Event not found.")

        if event["status"] != "Approved":
            raise ValidationError(
                "Event ini tidak tersedia untuk pendaftaran (status bukan Approved)."
            )

        deadline = event["registration_deadline"]
        if isinstance(deadline, datetime) and datetime.now() > deadline:
            raise ValidationError(
                "Batas waktu pendaftaran untuk event ini telah berakhir."
            )

        # Check existing registration for duplicate protection
        cursor.execute(
            """
            SELECT id, status
            FROM event_registrations
            WHERE user_id = %s AND event_id = %s
            LIMIT 1
            """,
            (user_id, eid),
        )
        existing = cursor.fetchone()
        if existing and existing["status"] in ("Registered", "Attended"):
            raise DuplicateError("You have already registered for this event.")

        # Check remaining quota
        cursor.execute(
            """
            SELECT COUNT(*) AS cnt
            FROM event_registrations
            WHERE event_id = %s AND status IN ('Registered', 'Attended')
            """,
            (eid,),
        )
        active_count = int(cursor.fetchone()["cnt"])
        if active_count >= int(event["quota"]):
            raise ValidationError("Kuota event sudah penuh.")

        # Re-activate previously cancelled registration or insert new one
        if existing and existing["status"] == "Cancelled":
            cursor.execute(
                """
                UPDATE event_registrations
                SET status = 'Registered', registration_date = CURRENT_TIMESTAMP
                WHERE id = %s
                """,
                (existing["id"],),
            )
            reg_id = existing["id"]
        else:
            cursor.execute(
                """
                INSERT INTO event_registrations (user_id, event_id, status)
                VALUES (%s, %s, 'Registered')
                """,
                (user_id, eid),
            )
            reg_id = cursor.lastrowid

        cursor.execute(
            """
            SELECT
                er.id,
                er.event_id,
                e.title AS event_title,
                e.location,
                e.start_date,
                er.user_id,
                er.registration_date,
                er.status
            FROM event_registrations er
            INNER JOIN events e ON e.id = er.event_id
            WHERE er.id = %s
            LIMIT 1
            """,
            (reg_id,),
        )
        return cursor.fetchone()


def list_student_registrations(
    user_id: int,
    status: Optional[str] = None,
) -> list[dict]:
    """List all events a student has registered for."""
    conditions = ["er.user_id = %s"]
    params: list = [user_id]

    if status and status.strip():
        clean_status = validate_registration_status(status)
        conditions.append("er.status = %s")
        params.append(clean_status)

    where_clause = " AND ".join(conditions)

    with db_transaction() as cursor:
        cursor.execute(
            f"""
            SELECT
                er.id,
                er.event_id,
                e.title AS event_title,
                o.name AS organization_name,
                c.name AS category_name,
                e.location,
                e.start_date,
                e.end_date,
                e.status AS event_status,
                er.registration_date,
                er.status
            FROM event_registrations er
            INNER JOIN events e ON e.id = er.event_id
            INNER JOIN organizations o ON o.id = e.organization_id
            INNER JOIN categories c ON c.id = e.category_id
            WHERE {where_clause}
            ORDER BY e.start_date ASC, er.id DESC
            """,
            tuple(params),
        )
        return list(cursor.fetchall())


def cancel_student_registration(
    user_id: int,
    registration_id: int | str,
) -> dict:
    """Cancel a student's own active registration before the event begins."""
    rid = validate_positive_int(registration_id, "Registration ID")

    with db_transaction() as cursor:
        cursor.execute(
            """
            SELECT
                er.id,
                er.event_id,
                er.user_id,
                er.status,
                e.title AS event_title,
                e.start_date,
                e.status AS event_status
            FROM event_registrations er
            INNER JOIN events e ON e.id = er.event_id
            WHERE er.id = %s AND er.user_id = %s
            LIMIT 1
            """,
            (rid, user_id),
        )
        reg = cursor.fetchone()
        if not reg:
            raise NotFoundError(
                f"Data pendaftaran Anda dengan ID {rid} tidak ditemukan."
            )

        if reg["status"] == "Cancelled":
            raise ValidationError("Pendaftaran ini sudah dibatalkan sebelumnya.")

        if reg["status"] == "Attended":
            raise ValidationError(
                "Pendaftaran yang sudah berstatus Attended tidak dapat dibatalkan."
            )

        start_date = reg["start_date"]
        if isinstance(start_date, datetime) and datetime.now() >= start_date:
            raise ValidationError(
                "Pendaftaran tidak dapat dibatalkan karena event sudah dimulai."
            )

        cursor.execute(
            "UPDATE event_registrations SET status = 'Cancelled' WHERE id = %s",
            (rid,),
        )

    reg["status"] = "Cancelled"
    return reg


def get_student_dashboard_stats(user_id: int) -> dict:
    """Fetch quick summary counts for the Student Dashboard."""
    with db_transaction() as cursor:
        cursor.execute("SELECT COUNT(*) AS cnt FROM events WHERE status = 'Approved'")
        available_events = int(cursor.fetchone()["cnt"])

        cursor.execute(
            """
            SELECT status, COUNT(*) AS cnt
            FROM event_registrations
            WHERE user_id = %s
            GROUP BY status
            """,
            (user_id,),
        )
        counts = {row["status"]: int(row["cnt"]) for row in cursor.fetchall()}

    registered = counts.get("Registered", 0)
    attended = counts.get("Attended", 0)
    cancelled = counts.get("Cancelled", 0)
    return {
        "available_events": available_events,
        "registered_count": registered,
        "attended_count": attended,
        "cancelled_count": cancelled,
        "active_count": registered + attended,
    }
