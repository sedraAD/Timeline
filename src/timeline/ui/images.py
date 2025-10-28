"""Small image helpers: cached PNG/GIF thumbnails + popup."""
from __future__ import annotations

import os
from functools import lru_cache
import tkinter as tk
from tkinter import ttk

__all__ = ["load_thumbnail", "show_image_popup"]


@lru_cache(maxsize=256)
def load_thumbnail(path: str, max_size: int = 64) -> tk.PhotoImage | None:
    """Return a Tk PhotoImage thumbnail (PNG/GIF) or None on failure."""
    if not path or not os.path.isfile(path):
        return None

    max_side = max(1, int(max_size))
    try:
        img = tk.PhotoImage(file=path)
    except tk.TclError:
        return None

    width, height = int(img.width()), int(img.height())
    biggest = max(width, height)
    if biggest > max_side:
        factor = max(1, int(biggest / max_side))
        try:
            img = img.subsample(factor, factor)
        except tk.TclError:
            pass
    return img


def show_image_popup(master: tk.Misc, path: str, *, modal: bool = False) -> tk.Toplevel:
    """Open a small popup displaying one image. Return the Toplevel window."""
    win = tk.Toplevel(master)
    win.title("Image")
    win.resizable(False, False)
    win.transient(master.winfo_toplevel())

    body = ttk.Frame(win, padding=10)
    body.pack(fill="both", expand=True)

    img = load_thumbnail(path or "", max_size=640)
    if img:
        ttk.Label(body, image=img).pack()
        setattr(win, "_img_ref", img)
    else:
        ttk.Label(body, text="(Image not found)").pack(padx=40, pady=20)

    ttk.Button(body, text="Close", command=win.destroy).pack(pady=(10, 0))
    win.bind("<Escape>", lambda _e: win.destroy())

    if modal:
        win.grab_set()

    return win
