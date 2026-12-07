"""CLI presentation helpers following docs/04.design.md conventions."""

from __future__ import annotations

import getpass
import sys
from datetime import datetime
from typing import Iterable, Optional, Sequence

WIDTH = 64


def print_header(title: str) -> None:
    """Print a major section header."""
    print()
    print("=" * WIDTH)
    print(title.center(WIDTH))
    print("=" * WIDTH)


def print_subheader(title: str) -> None:
    """Print a subsection divider."""
    print()
    print("-" * WIDTH)
    print(f" {title}")
    print("-" * WIDTH)


def print_line() -> None:
    print("-" * WIDTH)


def print_success(message: str) -> None:
    print(f"\n[SUCCESS] {message}")


def print_error(message: str) -> None:
    print(f"\n[ERROR] {message}")


def print_info(message: str) -> None:
    print(f"\n[INFO] {message}")


def print_warning(message: str) -> None:
    print(f"\n[WARNING] {message}")


def format_datetime(value) -> str:
    """Format a datetime or string consistently for display."""
    if value is None:
        return "-"
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M")
    return str(value)


def truncate(text: object, max_len: int = 32) -> str:
    """Truncate long cell text cleanly for table rendering."""
    raw = "-" if text is None or str(text).strip() == "" else str(text).strip()
    raw = " ".join(raw.splitlines())
    if len(raw) <= max_len:
        return raw
    return raw[: max_len - 3] + "..."


def print_table(
    headers: Sequence[str],
    rows: Iterable[Sequence[object]],
    max_col_width: int = 32,
) -> None:
    """Render an aligned ASCII table."""
    materialized = [
        [truncate(cell, max_col_width) for cell in row] for row in rows
    ]
    if not materialized:
        print("\n(Tidak ada data untuk ditampilkan.)")
        return

    widths = [len(str(h)) for h in headers]
    for row in materialized:
        for idx, cell in enumerate(row):
            widths[idx] = max(widths[idx], len(cell))

    sep = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    header_line = (
        "| "
        + " | ".join(str(h).ljust(widths[i]) for i, h in enumerate(headers))
        + " |"
    )

    print()
    print(sep)
    print(header_line)
    print(sep)
    for row in materialized:
        print(
            "| "
            + " | ".join(row[i].ljust(widths[i]) for i in range(len(headers)))
            + " |"
        )
    print(sep)


def prompt_input(
    label: str,
    default: Optional[str] = None,
    allow_empty: bool = False,
) -> str:
    """Prompt user for text input, optionally showing a default value."""
    suffix = f" [{default}]" if default not in (None, "") else ""
    while True:
        raw = input(f"{label}{suffix}: ").strip()
        if raw:
            return raw
        if default is not None:
            return default
        if allow_empty:
            return ""
        print_error(f"{label} tidak boleh kosong.")


def prompt_password(label: str = "Password") -> str:
    """Prompt securely for password (falls back cleanly on non-interactive stdin)."""
    if sys.stdin.isatty():
        return getpass.getpass(f"{label}: ")
    return input(f"{label}: ").strip()


def prompt_menu(prompt_text: str = "Select Menu") -> str:
    """Prompt for a menu selection."""
    print("=" * WIDTH)
    return input(f"{prompt_text}: ").strip()


def confirm_action(question: str) -> bool:
    """Ask a y/n confirmation question."""
    while True:
        answer = input(f"{question} (y/n): ").strip().lower()
        if answer in ("y", "ya", "yes"):
            return True
        if answer in ("n", "tidak", "no"):
            return False
        print_error("Masukkan 'y' untuk ya atau 'n' untuk tidak.")


def pause() -> None:
    """Pause execution so the user can read output before returning to a menu."""
    input("\nTekan Enter untuk melanjutkan...")
