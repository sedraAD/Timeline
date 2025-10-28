"""Locations CRUD (shared EntityListView) with thumbnails."""
from __future__ import annotations

from typing import List

from src.timeline.core.models import Location
from src.timeline.ui.dialogs import EntityDialog
from src.timeline.ui.entity_views import EntityListView


class LocationsView(EntityListView):
    """Manage locations via the shared EntityListView."""

    def __init__(self, master, app_state) -> None:
        def get_items() -> List[Location]:
            """Return the current list of locations from app state."""
            return app_state.project.locations

        def set_items(items: List[Location]) -> None:
            """Persist a new list of locations into app state."""
            app_state.project.locations = items

        def new_model(**data) -> Location:
            """Construct a new Location from dialog data."""
            return Location.new(**data)

        super().__init__(
            master,
            app_state,
            dialog_cls=EntityDialog,
            get_items=get_items,
            set_items=set_items,
            new_model_fn=new_model,
            title_add="Add location",
            title_edit="Edit location",
            show_color=False,
            auto_defaults_on_add=None,
        )
