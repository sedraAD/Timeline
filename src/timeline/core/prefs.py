"""Persist only the last project path."""

from __future__ import annotations
from pathlib import Path

__all__ = ["get_last", "set_last"]

_LAST_FILE: Path = Path.home() / ".timeline_last"
_ENCODING = "utf-8"


def get_last() -> str | None:
    """Return the last opened project path as a string, or None if unavailable."""
    if not _LAST_FILE.exists():
        return None
    try:
        raw = _LAST_FILE.read_text(encoding=_ENCODING).strip()
    except OSError:
        return None
    if not raw:
        return None

    path = Path(raw)
    return str(path) if path.exists() else None


def set_last(path: str) -> None:
    """Persist the given project path."""
    try:
        _LAST_FILE.write_text(str(Path(path)), encoding=_ENCODING)
    except OSError:
        pass
