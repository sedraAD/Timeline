"""Dialogs for characters, locations and events."""
from __future__ import annotations

import re
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from datetime import datetime

from src.timeline.core.validators import not_empty


class BaseDialog(tk.Toplevel):
    """Base modal dialog with OK/Cancel and a `.result` dict."""

    def __init__(self, master, title: str) -> None:
        super().__init__(master)
        self.title(title)
        self.resizable(False, False)

        self.result: dict | None = None
        self.transient(master)
        self.grab_set()

        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self.bind("<Escape>", lambda _e: self.cancel())

    def ok(self) -> None:
        """Close the dialog."""
        self.destroy()

    def cancel(self) -> None:
        """Cancel and clear the result."""
        self.result = None
        self.destroy()


class EntityDialog(BaseDialog):
    """Dialog for characters or locations (name, notes, images)."""

    def __init__(self, master, title: str, initial: dict | None = None) -> None:
        super().__init__(master, title)
        init = initial or {}

        frm = ttk.Frame(self, padding=12)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text="Name *").grid(row=0, column=0, sticky="w")
        self.name_var = tk.StringVar(value=init.get("name", ""))
        ttk.Entry(frm, textvariable=self.name_var, width=36).grid(row=0, column=1, padx=8, pady=4)

        ttk.Label(frm, text="Notes").grid(row=1, column=0, sticky="w")
        self.notes_var = tk.StringVar(value=init.get("notes", ""))
        ttk.Entry(frm, textvariable=self.notes_var, width=50).grid(row=1, column=1, padx=8, pady=4)

        ttk.Label(frm, text="Images").grid(row=2, column=0, sticky="nw")
        self.lb_imgs = tk.Listbox(frm, height=5, width=48, exportselection=False)
        self.lb_imgs.grid(row=2, column=1, padx=8, pady=(4, 6))
        for p in (init.get("images") or []):
            self.lb_imgs.insert("end", str(p))

        img_btns = ttk.Frame(frm)
        img_btns.grid(row=3, column=1, sticky="w", padx=8, pady=(2, 8))
        ttk.Button(img_btns, text="Add image…", command=self.add_image).pack(side="left")
        ttk.Button(img_btns, text="Remove selected", command=self.remove_image).pack(side="left", padx=6)

        btns = ttk.Frame(self, padding=(12, 6))
        btns.pack(fill="x")
        ttk.Button(btns, text="OK", command=self.submit).pack(side="left")
        ttk.Button(btns, text="Cancel", command=self.cancel).pack(side="left", padx=6)

        self.bind("<Return>", lambda _e: self.submit())
        self.wait_window(self)

    def add_image(self) -> None:
        """Add image path to the list."""
        path = filedialog.askopenfilename(
            title="Select image",
            filetypes=[("Images", "*.png *.gif"), ("All files", "*.*")],
        )
        if path:
            self.lb_imgs.insert("end", path)

    def remove_image(self) -> None:
        """Remove selected images."""
        for i in reversed(self.lb_imgs.curselection()):
            self.lb_imgs.delete(i)

    def submit(self) -> None:
        """Validate fields and store result."""
        try:
            not_empty(self.name_var.get(), "Name")
        except ValueError as exc:
            messagebox.showerror("Error", str(exc))
            return

        images = [self.lb_imgs.get(i) for i in range(self.lb_imgs.size())]
        self.result = {
            "name": self.name_var.get().strip(),
            "notes": self.notes_var.get().strip() or None,
            "images": images,
        }
        self.ok()


class EventDialog(BaseDialog):
    """Dialog for adding or editing events."""

    _DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

    def __init__(self, master, *, title: str, characters, locations, initial=None) -> None:
        super().__init__(master, title)
        initial = initial or {}
        self.characters = list(characters or [])
        self.locations = list(locations or [])
        self._sel_char_ids = list(initial.get("character_ids", []) or [])
        self._sel_loc_ids = list(initial.get("location_ids", []) or [])

        root = ttk.Frame(self, padding=12)
        root.pack(fill="both", expand=True)
        root.columnconfigure(0, weight=1)
        root.columnconfigure(1, weight=1)

        # Title
        ttk.Label(root, text="Title *").grid(row=0, column=0, sticky="w", columnspan=2)
        self.title_var = tk.StringVar(value=initial.get("title", ""))
        ttk.Entry(root, textvariable=self.title_var).grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 6))

        # Single vs Span
        self.kind_var = tk.StringVar(value=("span" if initial.get("start_date") else "single"))
        top = ttk.Frame(root)
        top.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        ttk.Radiobutton(top, text="Single day", value="single", variable=self.kind_var, command=self.toggle_span).pack(side="left")
        ttk.Radiobutton(top, text="Span", value="span", variable=self.kind_var, command=self.toggle_span).pack(side="left", padx=(12, 16))

        ttk.Label(top, text="Start (YYYY-MM-DD)").pack(side="left")
        self.start_var = tk.StringVar(value=initial.get("start_date", "") or initial.get("date", ""))
        self.ent_start = ttk.Entry(top, textvariable=self.start_var, width=16)
        self.ent_start.pack(side="left", padx=(4, 12))
        ttk.Label(top, text="End").pack(side="left")
        self.end_var = tk.StringVar(value=initial.get("end_date", ""))
        self.ent_end = ttk.Entry(top, textvariable=self.end_var, width=16)
        self.ent_end.pack(side="left", padx=(4, 0))

        # Characters
        chars = ttk.Labelframe(root, text="Characters")
        chars.grid(row=3, column=0, sticky="nsew", padx=(0, 6))
        chars.columnconfigure(0, weight=1)
        self.cb_char = ttk.Combobox(chars, values=[c.name for c in self.characters], state="readonly")
        self.cb_char.grid(row=0, column=0, sticky="ew", pady=(2, 4))
        ttk.Button(chars, text="Add", command=self.add_char).grid(row=0, column=1, padx=6)
        self.lb_chars = tk.Listbox(chars, height=5, exportselection=False)
        self.lb_chars.grid(row=1, column=0, columnspan=2, sticky="nsew")
        ttk.Button(chars, text="Remove selected", command=self.remove_char).grid(row=2, column=0, sticky="w", pady=(4, 2))

        # Locations
        locs = ttk.Labelframe(root, text="Locations")
        locs.grid(row=3, column=1, sticky="nsew", padx=(6, 0))
        locs.columnconfigure(0, weight=1)
        self.cb_loc = ttk.Combobox(locs, values=[l.name for l in self.locations], state="readonly")
        self.cb_loc.grid(row=0, column=0, sticky="ew", pady=(2, 4))
        ttk.Button(locs, text="Add", command=self.add_loc).grid(row=0, column=1, padx=6)
        self.lb_locs = tk.Listbox(locs, height=5, exportselection=False)
        self.lb_locs.grid(row=1, column=0, columnspan=2, sticky="nsew")
        ttk.Button(locs, text="Remove selected", command=self.remove_loc).grid(row=2, column=0, sticky="w", pady=(4, 2))

        # Notes
        ttk.Label(root, text="Notes").grid(row=4, column=0, sticky="w", columnspan=2, pady=(8, 0))
        self.notes = tk.Text(root, height=4, wrap="word")
        self.notes.grid(row=5, column=0, columnspan=2, sticky="nsew", pady=(2, 6))
        if initial.get("notes"):
            self.notes.insert("1.0", initial["notes"])

        # Images
        imgs = ttk.Labelframe(root, text="Images (PNG/GIF)")
        imgs.grid(row=6, column=0, columnspan=2, sticky="nsew")
        self.lb_imgs = tk.Listbox(imgs, height=3, exportselection=False)
        self.lb_imgs.grid(row=0, column=0, sticky="nsew")
        for p in (initial.get("images") or []):
            self.lb_imgs.insert("end", str(p))
        ttk.Button(imgs, text="Add image…", command=self.add_image).grid(row=1, column=0, sticky="w", pady=(4, 2))
        ttk.Button(imgs, text="Remove selected", command=self.remove_image).grid(row=1, column=1, sticky="e", padx=6)

        # Actions
        btns = ttk.Frame(self)
        btns.pack(fill="x", padx=12, pady=(8, 10))
        ttk.Button(btns, text="OK", command=self.submit).pack(side="right")
        ttk.Button(btns, text="Cancel", command=self.cancel).pack(side="right", padx=(0, 8))

        self.refresh_char_list()
        self.refresh_loc_list()
        self.toggle_span()
        self.bind("<Return>", lambda _e: self.submit())
        self.wait_window(self)

    def toggle_span(self) -> None:
        """Enable End field only for span events."""
        span = self.kind_var.get() == "span"
        self.ent_start.configure(state="normal")
        self.ent_end.configure(state=("normal" if span else "disabled"))

    def add_char(self) -> None:
        """Add selected character to the list."""
        i = self.cb_char.current()
        if i >= 0:
            cid = self.characters[i].id
            if cid not in self._sel_char_ids:
                self._sel_char_ids.append(cid)
                self.refresh_char_list()

    def remove_char(self) -> None:
        """Remove selected character from the list."""
        sel = list(self.lb_chars.curselection())
        name_to_id = {c.name: c.id for c in self.characters}
        for idx in reversed(sel):
            cid = name_to_id.get(self.lb_chars.get(idx))
            if cid in self._sel_char_ids:
                self._sel_char_ids.remove(cid)
            self.lb_chars.delete(idx)

    def refresh_char_list(self) -> None:
        """Refresh the characters listbox from selected IDs."""
        id_to_name = {c.id: c.name for c in self.characters}
        self.lb_chars.delete(0, "end")
        for cid in self._sel_char_ids:
            self.lb_chars.insert("end", id_to_name.get(cid, f"#{cid}"))

    def add_loc(self) -> None:
        """Add selected location to the list."""
        i = self.cb_loc.current()
        if i >= 0:
            lid = self.locations[i].id
            if lid not in self._sel_loc_ids:
                self._sel_loc_ids.append(lid)
                self.refresh_loc_list()

    def remove_loc(self) -> None:
        """Remove selected locations from the list-"""
        sel = list(self.lb_locs.curselection())
        name_to_id = {l.name: l.id for l in self.locations}
        for idx in reversed(sel):
            lid = name_to_id.get(self.lb_locs.get(idx))
            if lid in self._sel_loc_ids:
                self._sel_loc_ids.remove(lid)
            self.lb_locs.delete(idx)

    def refresh_loc_list(self) -> None:
        """Refresh the locations listbox from selected IDs."""
        id_to_name = {l.id: l.name for l in self.locations}
        self.lb_locs.delete(0, "end")
        for lid in self._sel_loc_ids:
            self.lb_locs.insert("end", id_to_name.get(lid, f"#{lid}"))

    def add_image(self) -> None:
        """Add an image path."""
        path = filedialog.askopenfilename(
            title="Select image",
            filetypes=[("Images", "*.png *.gif"), ("All files", "*.*")],
        )
        if path:
            self.lb_imgs.insert("end", path)

    def remove_image(self) -> None:
        """Remove selected images."""
        for i in reversed(self.lb_imgs.curselection()):
            self.lb_imgs.delete(i)

    def submit(self) -> None:
        """Validate event and store result."""
        try:
            not_empty(self.title_var.get(), "Title")
        except ValueError as exc:
            messagebox.showerror("Error", str(exc))
            return

        start = self.start_var.get().strip()
        end = self.end_var.get().strip()
        for val, label in ((start, "Start"), (end, "End")):
            if val:
                try:
                    datetime.strptime(val, "%Y-%m-%d")
                except ValueError:
                    messagebox.showerror("Error", f"{label} must be a valid date (YYYY-MM-DD).")
                    return
        if not self._DATE_RE.match(start):
            messagebox.showerror("Error", "Start must use YYYY-MM-DD.")
            return

        start_date = end_date = None
        if self.kind_var.get() == "span":
            if not self._DATE_RE.match(end):
                messagebox.showerror("Error", "End must use YYYY-MM-DD.")
                return
            if end < start:
                messagebox.showerror("Error", "End date must be the same or after Start.")
                return
            start_date, end_date = start, end

        images = [self.lb_imgs.get(i) for i in range(self.lb_imgs.size())]
        self.result = {
            "title": self.title_var.get().strip(),
            "date": start,
            "notes": self.notes.get("1.0", "end").strip(),
            "character_ids": list(self._sel_char_ids),
            "location_ids": list(self._sel_loc_ids),
            "images": images,
        }
        if start_date and end_date:
            self.result["start_date"] = start_date
            self.result["end_date"] = end_date

        self.ok()
