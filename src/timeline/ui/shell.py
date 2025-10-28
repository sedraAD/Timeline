"""Single shell view with topbar and tabs."""
from __future__ import annotations

from pathlib import Path
from typing import Optional
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from src.timeline.core.prefs import set_last
from src.timeline.core.store import save_project
from src.timeline.ui.characters_view import CharactersView
from src.timeline.ui.locations_view import LocationsView
from src.timeline.ui.timeline_view import TimelineView
from src.timeline.ui.events_view import EventsView


class ShellView(ttk.Frame):
    """Main shell hosting project tabs and topbar."""
    def __init__(self, master: tk.Tk, app) -> None:
        super().__init__(master)
        self.app = app
        self._topbar = ttk.Frame(self, style="Topbar.TFrame")
        self._body = ttk.Frame(self)
        self._topbar.pack(fill="x", padx=8, pady=(8, 0))
        self._body.pack(fill="both", expand=True, padx=8, pady=8)

    def render(self) -> None:
        """Rebuild the UI."""
        for w in self._topbar.winfo_children():
            w.destroy()
        for w in self._body.winfo_children():
            w.destroy()
        self.render_topbar()
        self.render_project()

    def render_topbar(self) -> None:
        """Render top bar with title and actions."""
        left = ttk.Frame(self._topbar, style="Topbar.TFrame")
        left.pack(side="left")

        state = getattr(self.app, "state", None)
        title = (
            Path(state.path).stem if (state and state.path)
            else (state.project.name if state else "Untitled Project")
        )
        ttk.Label(
            left, text=title, style="TopbarTitle.TLabel", font=("TkDefaultFont", 12)
        ).pack(pady=2)

        right = ttk.Frame(self._topbar, style="Topbar.TFrame")
        right.pack(side="right")
        ttk.Button(right, text="New", command=self.app.on_new).pack(side="left", padx=4)
        ttk.Button(right, text="Open…", command=self.open_dialog).pack(side="left", padx=4)
        ttk.Button(right, text="Save", style="Save.TButton", command=self.save).pack(
            side="left", padx=4
        )

    def render_project(self) -> None:
        """Render tabbed views."""
        nb = ttk.Notebook(self._body)
        nb.pack(fill="both", expand=True)
        nb.add(TimelineView(nb, self.app.state), text="Timeline")
        nb.add(CharactersView(nb, self.app.state), text="Characters")
        nb.add(LocationsView(nb, self.app.state), text="Locations")
        nb.add(EventsView(nb, self.app.state), text="Events")


    def open_dialog(self) -> None:
        """Open a project via file dialog."""
        path = filedialog.askopenfilename(
            title="Open project",
            filetypes=[("Timeline Project", "*.json"), ("All files", "*.*")],
        )
        if path:
            self.app.on_open(path)

    def save(self) -> None:
        """Save current project (asks for path if missing)."""
        if not self.app.state:
            return
        path: Optional[str] = self.app.state.path
        if not path:
            path = filedialog.asksaveasfilename(
                title="Choose a file to save",
                defaultextension=".json",
                filetypes=[("Timeline Project", "*.json")],
            )
            if not path:
                return
            self.app.state.path = path
            self.render()
        try:
            save_project(self.app.state.project, path)
            set_last(path)
            messagebox.showinfo("Saved", f"Saved:\n{Path(path)}")
            self.render()
        except (OSError, ValueError) as exc:
            messagebox.showerror("Save failed", f"Could not save:\n{exc}")
