"""Ttk theme."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

PALETTE = {
    "bg": "#F7F7F8",
    "panel": "#FFFFFF",
    "fg": "#111827",
    "success": "#10B981",
}

def apply_theme(root: tk.Misc) -> None:
    """Apply a light theme."""
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    root.configure(bg=PALETTE["bg"])
    style.configure(".", background=PALETTE["panel"], foreground=PALETTE["fg"])
    style.configure("TFrame", background=PALETTE["panel"])
    style.configure("TLabel", background=PALETTE["panel"], foreground=PALETTE["fg"])
    style.configure("TNotebook.Tab", padding=(12, 6))

    style.configure("Save.TButton", padding=(12, 6), relief="flat")
    style.map(
        "Save.TButton",
        background=[("!disabled", PALETTE["success"]), ("active", PALETTE["success"])],
        foreground=[("!disabled", "white")],
    )

    style.configure("Treeview", rowheight=30)
    style.configure(
        "Treeview.Heading",
        padding=(12, 8),
        font=("TkDefaultFont", 11, "bold")
    )
