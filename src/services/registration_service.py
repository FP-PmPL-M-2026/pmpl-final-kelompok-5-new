"""Event registration service (Admin monitoring & Student participation - JSON storage)."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from src.storage.json_store import (
    DuplicateError,
    NotFoundError,
    ValidationError,
    json_transaction,
    next_id,
    now_str,
    parse_dt,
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
    with json_transaction(write=False) as data:
        orgs = {o["id"]: o["name"] for o in data["organizations"]}
        rows: list[dict] = []

        for ev in sorted(
            data["events"],
            key=lambda e: (parse_dt(e["start_date"]) or datetime.max, e["id"]),
        ):
            ev_regs = [
                r for r in data["event_registrations"] if r["event_id"] == ev["id"]
            ]
            reg = sum(1 for r in ev_regs if r["status"] == "Registered")
            att = sum(1 for r in ev_regs if r["status"] == "Attended")
            canc = sum(1 for r in ev_regs if r["status"] == "Cancelled")
            active = reg + att
            quota = int(ev["quota"])
            rows.append(
                {
                    "event_id": ev["id"],
                    "title": ev["title"],
                    "organization_name": orgs.get(ev["organization_id"], "-"),
                    "event_status": ev["status"],
                    "quota": quota,
                    "registered_count": reg,
                    "attended_count": att,
                    "cancelled_count": canc,
                    "total_records": len(ev_regs),
                    "active_count": active,
                    "remaining_quota": max(quota - active, 0),
                }
            )
    return rows


def list_registrations(
    event_id: Optional[int | str] = None,
    status: Optional[str] = None,
) -> list[dict]:
    """List student registrations, optionally filtered by event or status."""
    eid = (
        validate_positive_int(event_id, "Event ID")
        if event_id not in (None, "")
        else None
    )
    clean_status = (
        validate_registration_status(status) if status and status.strip() else None
    )

    with json_transaction(write=False) as data:
        events = {e["id"]: e for e in data["events"]}
        users = {u["id"]: u for u in data["users"]}
        results: list[dict] = []

        for r in data["event_registrations"]:
            if eid is not None and r["event_id"] != eid:
                continue
            if clean_status and r["status"] != clean_status:
                continue
            ev = events.get(r["event_id"], {})
            usr = users.get(r["user_id"], {})
            results.append(
                {
                    "id": r["id"],
                    "event_id": r["event_id"],
                    "event_title": ev.get("title", "-"),
                    "user_id": r["user_id"],
                    "student_name": usr.get("name", "-"),
                    "student_id": usr.get("student_id"),
                    "student_email": usr.get("email", "-"),
                    "registration_date": parse_dt(r.get("registration_date")),
                    "status": r["status"],
                }
            )

    return sorted(
        results,
        key=lambda row: (row["registration_date"] or datetime.min, row["id"]),
        reverse=True,
    )


def update_registration_status(
    registration_id: int | str,
    new_status: str,
) -> dict:
    """Update a participant's registration status (Registered/Attended/Cancelled)."""
    rid = validate_positive_int(registration_id, "Registration ID")
    clean_status = validate_registration_status(new_status)

    with json_transaction(write=True) as data:
        reg = next((r for r in data["event_registrations"] if r["id"] == rid), None)
        if not reg:
            raise NotFoundError(f"Data pendaftaran dengan ID {rid} tidak ditemukan.")

        ev = next((e for e in data["events"] if e["id"] == reg["event_id"]), None)
        if not ev:
            raise NotFoundError("Event not found.")

        if reg["status"] == "Cancelled" and clean_status in ("Registered", "Attended"):
            active_count = sum(
                1
                for r in data["event_registrations"]
                if r["event_id"] == reg["event_id"]
                and r["status"] in ("Registered", "Attended")
            )
            if active_count >= int(ev["quota"]):
                raise ValidationError(
                    "Tidak dapat mengaktifkan pendaftaran karena kuota event sudah penuh."
                )

        reg["status"] = clean_status
        usr = next((u for u in data["users"] if u["id"] == reg["user_id"]), {})
        return {
            "id": reg["id"],
            "event_id": reg["event_id"],
            "event_title": ev["title"],
            "user_id": reg["user_id"],
            "student_name": usr.get("name", "-"),
            "student_id": usr.get("student_id"),
            "registration_date": parse_dt(reg.get("registration_date")),
            "status": reg["status"],
        }


# =====================================================================
# STUDENT PARTICIPATION FUNCTIONS
# =====================================================================

def get_student_event_registration(user_id: int, event_id: int | str) -> Optional[dict]:
    """Return a student's registration record for a specific event, if any."""
    eid = validate_positive_int(event_id, "Event ID")
    with json_transaction(write=False) as data:
        reg = next(
            (
                r
                for r in data["event_registrations"]
                if r["user_id"] == user_id and r["event_id"] == eid
            ),
            None,
        )
        return dict(reg) if reg else None


def register_for_event(user_id: int, event_id: int | str) -> dict:
    """Register a student for an Approved event after checking deadline, quota, and duplicates."""
    eid = validate_positive_int(event_id, "Event ID")

    with json_transaction(write=True) as data:
        event = next((e for e in data["events"] if e["id"] == eid), None)
        if not event:
            raise NotFoundError("Event not found.")

        if event["status"] != "Approved":
            raise ValidationError(
                "Event ini tidak tersedia untuk pendaftaran (status bukan Approved)."
            )

        deadline = parse_dt(event.get("registration_deadline"))
        if deadline and datetime.now() > deadline:
            raise ValidationError(
                "Batas waktu pendaftaran untuk event ini telah berakhir."
            )

        existing = next(
            (
                r
                for r in data["event_registrations"]
                if r["user_id"] == user_id and r["event_id"] == eid
            ),
            None,
        )
        if existing and existing["status"] in ("Registered", "Attended"):
            raise DuplicateError("You have already registered for this event.")

        active_count = sum(
            1
            for r in data["event_registrations"]
            if r["event_id"] == eid and r["status"] in ("Registered", "Attended")
        )
        if active_count >= int(event["quota"]):
            raise ValidationError("Kuota event sudah penuh.")

        timestamp = now_str()
        if existing and existing["status"] == "Cancelled":
            existing["status"] = "Registered"
            existing["registration_date"] = timestamp
            reg_record = existing
        else:
            reg_record = {
                "id": next_id(data, "event_registrations"),
                "user_id": user_id,
                "event_id": eid,
                "registration_date": timestamp,
                "status": "Registered",
            }
            data["event_registrations"].append(reg_record)

        return {
            "id": reg_record["id"],
            "event_id": event["id"],
            "event_title": event["title"],
            "location": event["location"],
            "start_date": parse_dt(event["start_date"]),
            "user_id": user_id,
            "registration_date": parse_dt(reg_record["registration_date"]),
            "status": reg_record["status"],
        }


def list_student_registrations(
    user_id: int,
    status: Optional[str] = None,
) -> list[dict]:
    """List all events a student has registered for."""
    clean_status = (
        validate_registration_status(status) if status and status.strip() else None
    )

    with json_transaction(write=False) as data:
        events = {e["id"]: e for e in data["events"]}
        orgs = {o["id"]: o["name"] for o in data["organizations"]}
        cats = {c["id"]: c["name"] for c in data["categories"]}
        results: list[dict] = []

        for r in data["event_registrations"]:
            if r["user_id"] != user_id:
                continue
            if clean_status and r["status"] != clean_status:
                continue
            ev = events.get(r["event_id"])
            if not ev:
                continue
            results.append(
                {
                    "id": r["id"],
                    "event_id": ev["id"],
                    "event_title": ev["title"],
                    "organization_name": orgs.get(ev["organization_id"], "-"),
                    "category_name": cats.get(ev["category_id"], "-"),
                    "location": ev["location"],
                    "start_date": parse_dt(ev["start_date"]),
                    "end_date": parse_dt(ev["end_date"]),
                    "event_status": ev["status"],
                    "registration_date": parse_dt(r.get("registration_date")),
                    "status": r["status"],
                }
            )

    return sorted(
        results,
        key=lambda row: (row["start_date"] or datetime.max, -row["id"]),
    )


def cancel_student_registration(
    user_id: int,
    registration_id: int | str,
) -> dict:
    """Cancel a student's own active registration before the event begins."""
    rid = validate_positive_int(registration_id, "Registration ID")

    with json_transaction(write=True) as data:
        reg = next(
            (
                r
                for r in data["event_registrations"]
                if r["id"] == rid and r["user_id"] == user_id
            ),
            None,
        )
        if not reg:
            raise NotFoundError(
                f"Data pendaftaran Anda dengan ID {rid} tidak ditemukan."
            )

        ev = next((e for e in data["events"] if e["id"] == reg["event_id"]), None)
        if not ev:
            raise NotFoundError("Event not found.")

        if reg["status"] == "Cancelled":
            raise ValidationError("Pendaftaran ini sudah dibatalkan sebelumnya.")

        if reg["status"] == "Attended":
            raise ValidationError(
                "Pendaftaran yang sudah berstatus Attended tidak dapat dibatalkan."
            )

        start_date = parse_dt(ev.get("start_date"))
        if start_date and datetime.now() >= start_date:
            raise ValidationError(
                "Pendaftaran tidak dapat dibatalkan karena event sudah dimulai."
            )

        reg["status"] = "Cancelled"
        return {
            "id": reg["id"],
            "event_id": reg["event_id"],
            "user_id": reg["user_id"],
            "status": "Cancelled",
            "event_title": ev["title"],
            "start_date": start_date,
            "event_status": ev["status"],
        }


def get_student_dashboard_stats(user_id: int) -> dict:
    """Fetch quick summary counts for the Student Dashboard."""
    with json_transaction(write=False) as data:
        available_events = sum(
            1 for e in data["events"] if e["status"] == "Approved"
        )
        my_regs = [
            r for r in data["event_registrations"] if r["user_id"] == user_id
        ]

    registered = sum(1 for r in my_regs if r["status"] == "Registered")
    attended = sum(1 for r in my_regs if r["status"] == "Attended")
    cancelled = sum(1 for r in my_regs if r["status"] == "Cancelled")
    return {
        "available_events": available_events,
        "registered_count": registered,
        "attended_count": attended,
        "cancelled_count": cancelled,
        "active_count": registered + attended,
    }
