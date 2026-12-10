"""Event management, discovery, quota calculation, and verification service (JSON storage)."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from src.storage.json_store import (
    NotFoundError,
    ValidationError,
    json_transaction,
    next_id,
    now_str,
    parse_dt,
    to_dt_str,
)
from src.utils.validators import (
    MAX_UNSIGNED_INT,
    validate_datetime,
    validate_event_schedule,
    validate_event_status,
    validate_positive_int,
    validate_text,
)


def _hydrate_event(event: dict, data: dict) -> dict:
    orgs = {o["id"]: o for o in data["organizations"]}
    cats = {c["id"]: c for c in data["categories"]}
    users = {u["id"]: u for u in data["users"]}

    org = orgs.get(event["organization_id"], {})
    cat = cats.get(event["category_id"], {})
    creator = users.get(event["created_by"], {})
    verifier = users.get(event.get("verified_by"), {}) if event.get("verified_by") else {}

    active_count = sum(
        1
        for r in data["event_registrations"]
        if r["event_id"] == event["id"] and r["status"] in ("Registered", "Attended")
    )
    quota = int(event["quota"])

    return {
        "id": event["id"],
        "organization_id": event["organization_id"],
        "organization_name": org.get("name", "-"),
        "organization_email": org.get("contact_email"),
        "organization_phone": org.get("contact_phone"),
        "category_id": event["category_id"],
        "category_name": cat.get("name", "-"),
        "created_by": event["created_by"],
        "created_by_name": creator.get("name", "-"),
        "verified_by": event.get("verified_by"),
        "verified_by_name": verifier.get("name") if verifier else None,
        "title": event["title"],
        "description": event.get("description"),
        "location": event["location"],
        "start_date": parse_dt(event["start_date"]),
        "end_date": parse_dt(event["end_date"]),
        "registration_deadline": parse_dt(event["registration_deadline"]),
        "quota": quota,
        "status": event["status"],
        "created_at": parse_dt(event.get("created_at")),
        "updated_at": parse_dt(event.get("updated_at")),
        "registered_count": active_count,
        "remaining_quota": max(quota - active_count, 0),
    }


def list_events(
    only_approved: bool = False,
    keyword: Optional[str] = None,
    category_id: Optional[int | str] = None,
    organization_id: Optional[int | str] = None,
    status: Optional[str] = None,
) -> list[dict]:
    """List events with optional filters and computed quota metrics."""
    clean_status = None
    if only_approved:
        clean_status = "Approved"
    elif status and status.strip():
        clean_status = validate_event_status(status)

    cid = (
        validate_positive_int(category_id, "Category ID", max_value=MAX_UNSIGNED_INT)
        if category_id not in (None, "")
        else None
    )
    oid = (
        validate_positive_int(
            organization_id, "Organization ID", max_value=MAX_UNSIGNED_INT
        )
        if organization_id not in (None, "")
        else None
    )

    with json_transaction(write=False) as data:
        results = [_hydrate_event(ev, data) for ev in data["events"]]

    if clean_status:
        results = [ev for ev in results if ev["status"] == clean_status]

    if cid is not None:
        results = [ev for ev in results if ev["category_id"] == cid]

    if oid is not None:
        results = [ev for ev in results if ev["organization_id"] == oid]

    if keyword and keyword.strip():
        kw = keyword.strip().lower()
        results = [
            ev
            for ev in results
            if kw in ev["title"].lower()
            or kw in (ev["description"] or "").lower()
            or kw in ev["location"].lower()
            or kw in ev["organization_name"].lower()
            or kw in ev["category_name"].lower()
        ]

    return sorted(
        results,
        key=lambda ev: (ev["start_date"] or datetime.max, ev["id"]),
    )


def get_event_detail(
    event_id: int | str,
    only_approved: bool = False,
) -> dict:
    """Get full event details including quota availability."""
    eid = validate_positive_int(event_id, "Event ID")
    with json_transaction(write=False) as data:
        ev = next((e for e in data["events"] if e["id"] == eid), None)
        if not ev or (only_approved and ev["status"] != "Approved"):
            raise NotFoundError("Event not found.")
        return _hydrate_event(ev, data)


def create_event(
    organization_id: int | str,
    category_id: int | str,
    created_by: int,
    title: str,
    description: Optional[str],
    location: str,
    start_date: str | datetime,
    end_date: str | datetime,
    registration_deadline: str | datetime,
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
    timestamp = now_str()

    with json_transaction(write=True) as data:
        if not any(o["id"] == oid for o in data["organizations"]):
            raise NotFoundError(f"Organisasi dengan ID {oid} tidak ditemukan.")

        if not any(c["id"] == cid for c in data["categories"]):
            raise NotFoundError(f"Kategori dengan ID {cid} tidak ditemukan.")

        record = {
            "id": next_id(data, "events"),
            "organization_id": oid,
            "category_id": cid,
            "created_by": created_by,
            "verified_by": verified_by,
            "title": clean_title,
            "description": clean_desc,
            "location": clean_location,
            "start_date": to_dt_str(parsed_start),
            "end_date": to_dt_str(parsed_end),
            "registration_deadline": to_dt_str(parsed_deadline),
            "quota": clean_quota,
            "status": status,
            "created_at": timestamp,
            "updated_at": timestamp,
        }
        data["events"].append(record)
        return _hydrate_event(record, data)


def update_event(
    event_id: int | str,
    organization_id: int | str,
    category_id: int | str,
    title: str,
    description: Optional[str],
    location: str,
    start_date: str | datetime,
    end_date: str | datetime,
    registration_deadline: str | datetime,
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

    with json_transaction(write=True) as data:
        ev = next((e for e in data["events"] if e["id"] == eid), None)
        if not ev:
            raise NotFoundError("Event not found.")

        if not any(o["id"] == oid for o in data["organizations"]):
            raise NotFoundError(f"Organisasi dengan ID {oid} tidak ditemukan.")

        if not any(c["id"] == cid for c in data["categories"]):
            raise NotFoundError(f"Kategori dengan ID {cid} tidak ditemukan.")

        active_regs = sum(
            1
            for r in data["event_registrations"]
            if r["event_id"] == eid and r["status"] in ("Registered", "Attended")
        )
        if clean_quota < active_regs:
            raise ValidationError(
                f"Kuota ({clean_quota}) tidak boleh lebih kecil dari jumlah peserta aktif ({active_regs})."
            )

        verified_by = ev.get("verified_by")
        if clean_status in ("Approved", "Rejected"):
            verified_by = admin_id

        ev["organization_id"] = oid
        ev["category_id"] = cid
        ev["verified_by"] = verified_by
        ev["title"] = clean_title
        ev["description"] = clean_desc
        ev["location"] = clean_location
        ev["start_date"] = to_dt_str(parsed_start)
        ev["end_date"] = to_dt_str(parsed_end)
        ev["registration_deadline"] = to_dt_str(parsed_deadline)
        ev["quota"] = clean_quota
        ev["status"] = clean_status
        ev["updated_at"] = now_str()
        return _hydrate_event(ev, data)


def verify_event(event_id: int | str, admin_id: int, approve: bool) -> dict:
    """Verify an event by approving (publish) or rejecting it."""
    eid = validate_positive_int(event_id, "Event ID")
    new_status = "Approved" if approve else "Rejected"

    with json_transaction(write=True) as data:
        ev = next((e for e in data["events"] if e["id"] == eid), None)
        if not ev:
            raise NotFoundError("Event not found.")

        if ev["status"] in ("Cancelled", "Completed"):
            raise ValidationError(
                f"Event berstatus '{ev['status']}' tidak dapat diverifikasi ulang."
            )

        ev["status"] = new_status
        ev["verified_by"] = admin_id
        ev["updated_at"] = now_str()
        return _hydrate_event(ev, data)


def delete_event(event_id: int | str) -> None:
    """Delete an event by ID (and cascade its registrations)."""
    eid = validate_positive_int(event_id, "Event ID")
    with json_transaction(write=True) as data:
        if not any(e["id"] == eid for e in data["events"]):
            raise NotFoundError("Event not found.")

        data["event_registrations"] = [
            r for r in data["event_registrations"] if r["event_id"] != eid
        ]
        data["events"] = [e for e in data["events"] if e["id"] != eid]


def get_dashboard_stats() -> dict:
    """Fetch summary counts for the Admin Dashboard."""
    with json_transaction(write=False) as data:
        status_counts: dict[str, int] = {}
        for ev in data["events"]:
            st = ev["status"]
            status_counts[st] = status_counts.get(st, 0) + 1

        return {
            "total_users": len(data["users"]),
            "total_organizations": len(data["organizations"]),
            "total_categories": len(data["categories"]),
            "total_events": len(data["events"]),
            "pending_events": status_counts.get("Pending", 0),
            "approved_events": status_counts.get("Approved", 0),
            "rejected_events": status_counts.get("Rejected", 0),
            "cancelled_events": status_counts.get("Cancelled", 0),
            "completed_events": status_counts.get("Completed", 0),
            "total_registrations": len(data["event_registrations"]),
        }
