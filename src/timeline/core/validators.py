"""Small input validators."""
from __future__ import annotations


def not_empty(value: str, field_name: str) -> None:
    """Raise if the value is empty."""
    if value is None or not str(value).strip():
        raise ValueError(f"{field_name} must not be empty.")
