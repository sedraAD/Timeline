"""Launch the Timeline desktop application."""

from __future__ import annotations
import json
from dataclasses import dataclass
from typing import Optional
import tkinter as tk
from tkinter import messagebox

from src.timeline.core.models import Project
from src.timeline.core.prefs import get_last, set_last
from src.timeline.core.store import load_project, new_project
from src.timeline.ui.shell import ShellView
from src.timeline.ui.theme import apply_theme


@dataclass
class AppState:
    """In-memory state for the running application."""
    project: Project
    path: Optional[str] = None


class App(tk.Tk):
    """Main window (Tk root) and application state."""
    def __init__(self) -> None:
        super().__init__()
        self.title("Timeline")
        self.geometry("1040x680")
        self.minsize(920, 560)

        apply_theme(self)  # visual theme

        self.state: Optional[AppState] = None
        self.shell: ShellView = ShellView(self, app=self)
        self.shell.pack(fill="both", expand=True)

        self.boot()

    def boot(self) -> None:
        """Open last project if available; otherwise start with a new one.
        Never crash on broken files: if opening fails for any reason,
        simply fall back to a fresh empty project.
        """
        last = get_last()
        if last:
            try:
                project = load_project(last)
                self.set_state(project, last)
                return  # succeeded, don't create a new project
            except (OSError, json.JSONDecodeError, ValueError):
                # broken/missing file or invalid JSON — fall back to a new project
                pass
        self.set_state(new_project(), None)

    def set_state(self, project: Project, path: Optional[str]) -> None:
        """Set current project, persist last path (if any) and refresh UI."""
        self.state = AppState(project=project, path=path)
        if path:
            set_last(path)
        self.shell.render()

    def on_new(self) -> None:
        """Create a new empty project (without a file path yet)."""
        self.set_state(new_project(), None)

    def on_open(self, path: str) -> None:
        """Open a project from disk and render the UI. Show an error on failure."""
        try:
            project = load_project(path)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            messagebox.showerror("Open failed", f"Could not open the file:\n{exc}")
            return
        self.set_state(project, path)


def main() -> None:
    """App entry point."""
    App().mainloop()


if __name__ == "__main__":
    main()
