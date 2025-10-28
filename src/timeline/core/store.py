"""JSON storage for the project."""

from __future__ import annotations
import json
from pathlib import Path
from typing import Any

from src.timeline.core.models import Character, Location, Project


def ensure_list(val: Any) -> list[Any]:
    """Return list from any value (None -> []; already list -> as-is; single -> [single])."""
    if val is None:
        return []
    if isinstance(val, list):
        return val
    return [val]


def normalize_event_inplace(e: dict[str, Any]) -> None:
    """Normalize list fields and ensure 'date' mirrors 'start_date' for spans."""
    e["images"] = ensure_list(e.get("images"))
    e["character_ids"] = list(e.get("character_ids") or [])
    e["location_ids"] = list(e.get("location_ids") or [])
    if e.get("start_date") and not e.get("date"):
        e["date"] = e["start_date"]


def char_from(d: dict[str, Any]) -> Character:
    """Build a Character."""
    return Character(
        id=str(d.get("id") or ""),
        name=str(d.get("name") or ""),
        color=d.get("color"),
        notes=d.get("notes"),
        images=ensure_list(d.get("images")),
    )


def loc_from(d: dict[str, Any]) -> Location:
    """Build a Location."""
    return Location(
        id=str(d.get("id") or ""),
        name=str(d.get("name") or ""),
        notes=d.get("notes"),
        images=ensure_list(d.get("images")),
    )


def event_from(d: dict[str, Any]) -> dict[str, Any]:
    """Copy and normalize an event dict."""
    e = dict(d)  #copy
    normalize_event_inplace(e)
    return e


def from_dict(data: dict[str, Any], fallback_name: str = "Untitled Project") -> Project:
    """Transform a JSON dict to a :class:`Project`."""
    name = str(data.get("name") or fallback_name)
    characters = [char_from(x) for x in data.get("characters") or []]
    locations = [loc_from(x) for x in data.get("locations") or []]
    events = [event_from(x) for x in data.get("events") or []]
    return Project(name=name, characters=characters, locations=locations, events=events)


def to_dict(project: Project) -> dict[str, Any]:
    """Transform a :class:`Project` to a JSON-serializable dict."""
    payload: dict[str, Any] = {
        "name": project.name,
        "characters": [
            {
                "id": c.id,
                "name": c.name,
                "color": c.color,
                "notes": c.notes,
                "images": list(c.images or []),
            }
            for c in project.characters
        ],
        "locations": [
            {
                "id": l.id,
                "name": l.name,
                "notes": l.notes,
                "images": list(l.images or []),
            }
            for l in project.locations
        ],
        "events": [(normalize_event_inplace(ev := dict(e)) or ev) for e in project.events],
    }
    return payload


def new_project(name: str = "Untitled Project") -> Project:
    """Create an empty project with correct defaults."""
    return Project(name=name, characters=[], locations=[], events=[])


def load_project(path: str) -> Project:
    """Load a project from a JSON file."""
    p = Path(path)
    data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    return from_dict(data, fallback_name=p.stem)


def save_project(project: Project, path: str) -> None:
    """Atomically save a project to a JSON file."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    payload = json.dumps(to_dict(project), indent=2, ensure_ascii=False)
    tmp.write_text(payload, encoding="utf-8")
    tmp.replace(p)
