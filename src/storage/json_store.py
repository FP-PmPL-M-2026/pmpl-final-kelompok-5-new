"""Atomic JSON file storage and transaction management."""

from __future__ import annotations

import copy
import json
import os
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator

from src import config

COLLECTIONS = (
    "roles",
    "users",
    "organizations",
    "categories",
    "events",
    "event_registrations",
)
TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"


class StorageError(Exception):
    """Raised when reading or writing the JSON storage file fails."""


class ValidationError(Exception):
    """Raised when user input or business rules fail validation."""


class NotFoundError(Exception):
    """Raised when a requested record cannot be found."""


class DuplicateError(Exception):
    """Raised when a unique constraint would be violated."""


def now_str() -> str:
    """Return current local timestamp formatted as 'YYYY-MM-DD HH:MM:SS'."""
    return datetime.now().strftime(TIMESTAMP_FORMAT)


def to_dt_str(value: datetime | str | None) -> str | None:
    """Serialize a datetime (or datetime string) into 'YYYY-MM-DD HH:MM:SS'."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.strftime(TIMESTAMP_FORMAT)
    return str(value)


def parse_dt(value: datetime | str | None) -> datetime | None:
    """Parse a stored timestamp string into a datetime object."""
    if value is None or isinstance(value, datetime):
        return value
    cleaned = str(value).strip()
    for fmt in (TIMESTAMP_FORMAT, "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(cleaned, fmt)
        except ValueError:
            continue
    return None


def _empty_store() -> dict:
    return {
        "counters": {name: 0 for name in COLLECTIONS},
        "roles": [],
        "users": [],
        "organizations": [],
        "categories": [],
        "events": [],
        "event_registrations": [],
    }


def _normalize_store(raw: object) -> dict:
    if not isinstance(raw, dict):
        raise StorageError("Format file JSON tidak valid (root harus berupa objek).")

    data = _empty_store()
    raw_counters = raw.get("counters", {})
    if not isinstance(raw_counters, dict):
        raw_counters = {}

    for col in COLLECTIONS:
        items = raw.get(col, [])
        if not isinstance(items, list):
            raise StorageError(f"Koleksi '{col}' di file JSON harus berupa list.")
        data[col] = items
        max_existing = max((int(item.get("id", 0)) for item in items if isinstance(item, dict)), default=0)
        stored_counter = int(raw_counters.get(col, 0) or 0)
        data["counters"][col] = max(stored_counter, max_existing)

    return data


def get_storage_path() -> Path:
    """Return the active JSON storage file path."""
    return config.DATA_FILE


def load_data() -> dict:
    """Load and validate the JSON storage file (auto-creating if absent)."""
    path = get_storage_path()
    if not path.exists():
        initial = _empty_store()
        save_data(initial)
        return initial

    try:
        raw_text = path.read_text(encoding="utf-8")
        parsed = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise StorageError(
            f"File JSON '{path}' rusak atau tidak valid: {exc}"
        ) from exc
    except OSError as exc:
        raise StorageError(f"Gagal membaca file JSON '{path}': {exc}") from exc

    return _normalize_store(parsed)


def save_data(data: dict) -> None:
    """Atomically write storage data to disk to prevent file corruption."""
    path = get_storage_path()
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(data, indent=2, ensure_ascii=False)
        tmp_path.write_text(payload + "\n", encoding="utf-8")
        os.replace(tmp_path, path)
    except OSError as exc:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise StorageError(f"Gagal menyimpan file JSON '{path}': {exc}") from exc


def next_id(data: dict, collection: str) -> int:
    """Generate the next auto-increment primary key ID for a collection."""
    current = int(data["counters"].get(collection, 0))
    max_existing = max((int(item["id"]) for item in data[collection]), default=0)
    new_id = max(current, max_existing) + 1
    data["counters"][collection] = new_id
    return new_id


@contextmanager
def json_transaction(write: bool = False) -> Iterator[dict]:
    """Provide an isolated working copy of the JSON store.

    When write=True, commits atomically on clean exit and discards changes on error.
    """
    snapshot = load_data()
    working = copy.deepcopy(snapshot)
    try:
        yield working
        if write:
            save_data(working)
    except (ValidationError, NotFoundError, DuplicateError, StorageError):
        raise
    except Exception as exc:
        raise StorageError(f"Kesalahan penyimpanan data JSON: {exc}") from exc
