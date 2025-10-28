"""Domain models for Timeline projects."""

from __future__ import annotations
import uuid
from dataclasses import dataclass, field
from typing import Any, Optional

__all__ = ["Character", "Location", "Project"]


@dataclass
class Character:
    """A character entity used in projects and events."""
    id: str
    name: str
    color: Optional[str] = None
    notes: Optional[str] = None
    images: list[str] = field(default_factory=list)

    @classmethod
    def new(
        cls,
        name: str,
        color: Optional[str] = None,
        notes: Optional[str] = None,
        images: Optional[list[str]] = None,
    ) -> Character:
        """Create a character with a generated UUID."""
        return cls(
            id=str(uuid.uuid4()), name=name, color=color, notes=notes, images=images or [],
        )


@dataclass
class Location:
    """A location entity used in projects and events."""
    id: str
    name: str
    notes: Optional[str] = None
    images: list[str] = field(default_factory=list)

    @classmethod
    def new(
        cls,
        name: str,
        notes: Optional[str] = None,
        images: Optional[list[str]] = None,
    ) -> Location:
        """Create a location with a generated UUID."""
        return cls(id=str(uuid.uuid4()), name=name, notes=notes, images=images or [])


@dataclass
class Project:
    """Top-level project container that groups all data."""
    name: str = "Untitled Project"
    characters: list[Character] = field(default_factory=list)
    locations: list[Location] = field(default_factory=list)
    events: list[dict[str, Any]] = field(default_factory=list)
