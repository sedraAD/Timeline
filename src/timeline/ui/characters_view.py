"""Characters CRUD (shared EntityListView) with color + auto-color + thumbnails."""
from __future__ import annotations

import random
from typing import List

from src.timeline.core.models import Character
from src.timeline.ui.dialogs import EntityDialog
from src.timeline.ui.entity_views import EntityListView


class CharactersView(EntityListView):
    """Manage characters via the shared EntityListView."""

    def __init__(self, master, app_state) -> None:
        def get_items() -> List[Character]:
            """Return the current list of characters from app state."""
            return app_state.project.characters

        def set_items(items: List[Character]) -> None:
            """Persist a new list of characters into app state."""
            app_state.project.characters = items

        def new_model(**data) -> Character:
            """Construct a new Character from dialog data."""
            return Character.new(**data)

        def auto_defaults() -> dict:
            """Provide default fields when adding (random hex color)."""
            return {"color": f"#{random.randint(0, 0xFFFFFF):06X}"}

        super().__init__(
            master,
            app_state,
            dialog_cls=EntityDialog,
            get_items=get_items,
            set_items=set_items,
            new_model_fn=new_model,
            title_add="Add character",
            title_edit="Edit character",
            show_color=True,
            auto_defaults_on_add=auto_defaults,
        )
