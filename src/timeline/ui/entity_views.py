"""Generic entity list (Characters/Locations) with color swatch, search and a Details popup."""
from __future__ import annotations

from typing import Any, Callable
import tkinter as tk
from tkinter import messagebox, ttk

from src.timeline.ui.images import load_thumbnail, show_image_popup


def _s(val: object) -> str:
    """Safe string helper (None -> "")."""
    return str(val or "")


class DetailsPopup(tk.Toplevel):
    """Modal details popup for a character/location."""

    def __init__(
        self,
        master,
        obj: Any,
        *,
        show_color: bool,
        on_edit: Callable[[Any], None] | None,
        on_delete: Callable[[Any], None] | None,
    ) -> None:
        super().__init__(master)
        self.title(f"Details – {getattr(obj, 'name', '')}")
        self.transient(master.winfo_toplevel())
        self.resizable(False, False)

        self._obj = obj
        self._on_edit = on_edit
        self._on_delete = on_delete
        self._thumbs: list[tk.PhotoImage] = []

        self.wait_visibility()
        try:
            self.grab_set()
        except tk.TclError:
            self.after(0, self.grab_set)
        self.focus_force()

        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.bind("<Escape>", lambda _e: self.destroy())

        # Body
        body = ttk.Frame(self, padding=14)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1)

        # Header
        name = _s(getattr(obj, "name", "")) or "—"
        ttk.Label(body, text=name, font=("TkDefaultFont", 12, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Label(body, text="Details", foreground="#555").grid(row=1, column=0, sticky="w", pady=(0, 8))

        # Color swatch
        if show_color:
            hx = _s(getattr(obj, "color", "")) or ""
            rowc = ttk.Frame(body)
            rowc.grid(row=2, column=0, sticky="w", pady=(0, 6))
            ttk.Label(rowc, text="Color: ").pack(side="left")
            if hx:
                sw = tk.Canvas(rowc, width=18, height=18, highlightthickness=1, highlightbackground="#CCC")
                sw.pack(side="left", padx=(4, 6))
                try:
                    sw.create_rectangle(0, 0, 18, 18, fill=hx, outline="")
                except tk.TclError:
                    pass
                ttk.Label(rowc, text=hx).pack(side="left")
            else:
                ttk.Label(rowc, text="—").pack(side="left")

        # Notes
        ttk.Label(body, text="Notes").grid(row=3, column=0, sticky="w")
        notes = tk.Text(body, height=5, wrap="word")
        notes.grid(row=4, column=0, sticky="ew", pady=(2, 8))
        notes.insert("1.0", _s(getattr(obj, "notes", "")) or "—")
        notes.configure(state="disabled")

        # Images (thumbnails, click to open ImagePopup)
        ttk.Label(body, text="Images").grid(row=5, column=0, sticky="w")
        strip = ttk.Frame(body)
        strip.grid(row=6, column=0, sticky="w", pady=(4, 8))
        imgs = list(getattr(obj, "images", []) or [])
        if imgs:
            for p in imgs[:8]:
                th = load_thumbnail(p or "", max_size=84)
                if th:
                    lbl = ttk.Label(strip, image=th, cursor="hand2")
                    lbl.pack(side="left", padx=4, pady=2)
                    lbl.bind("<Button-1>", lambda _e, _p=p: show_image_popup(self, _p))
                    self._thumbs.append(th)
        else:
            ttk.Label(strip, text="—").pack(side="left", padx=6)

        # Actions
        btns = ttk.Frame(self, padding=(12, 8))
        btns.pack(fill="x")
        if self._on_edit:
            ttk.Button(btns, text="Edit", command=self.do_edit).pack(side="left")
        if self._on_delete:
            ttk.Button(btns, text="Delete", command=self.do_delete).pack(side="left", padx=6)
        ttk.Button(btns, text="Close", command=self.destroy).pack(side="right")

    def do_edit(self) -> None:
        """Invoke edit callback and close."""
        if self._on_edit:
            self._on_edit(self._obj)
        self.destroy()

    def do_delete(self) -> None:
        """Invoke delete callback and close."""
        if self._on_delete:
            self._on_delete(self._obj)
        self.destroy()


class EntityListView(ttk.Frame):
    """
    Reusable list view for simple entities (name/notes/images, optional color swatch).
    Includes search, double-click/Enter to open Details (with Edit/Delete).
    """

    def __init__(
        self,
        master,
        app_state,
        *,
        dialog_cls,
        get_items: Callable[[], list],
        set_items: Callable[[list], None],
        new_model_fn: Callable[..., object],
        title_add: str,
        title_edit: str,
        show_color: bool = False,
        auto_defaults_on_add: Callable[[], dict] | None = None,
    ) -> None:
        super().__init__(master)
        self.app_state = app_state
        self._dialog_cls = dialog_cls
        self._get_items = get_items
        self._set_items = set_items
        self._new_model_fn = new_model_fn
        self._title_add = title_add
        self._title_edit = title_edit
        self._show_color = show_color
        self._auto_defaults_on_add = auto_defaults_on_add or (lambda: {})

        self.tree: ttk.Treeview
        self.query_var = tk.StringVar()
        self._swatches: dict[str, tk.PhotoImage] = {}

        self.build()
        self.refresh()

    # UI
    def build(self) -> None:
        """Build toolbar and table."""
        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=10, pady=8)

        ttk.Button(bar, text="Add", command=self.add).pack(side="left", padx=2)

        right = ttk.Frame(bar)
        right.pack(side="right")
        ttk.Label(right, text="Search").pack(side="left", padx=(0, 6))

        ent = ttk.Entry(right, textvariable=self.query_var, width=28)
        ent.pack(side="left")
        ent.bind("<Escape>", lambda _e: self.clear_search())
        self.query_var.trace_add("write", lambda *_: self.refresh())

        # Tree with optional color swatch on the name column
        self.tree = ttk.Treeview(self, columns=("notes",), show="tree headings", height=16)
        self.tree.heading("#0", text="Name")
        self.tree.column("#0", anchor="w", width=320, stretch=False)
        self.tree.heading("notes", text="Notes")
        self.tree.column("notes", anchor="w", width=560, stretch=True)
        self.tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.tree.bind("<Double-Button-1>", self.on_open_selected)
        self.tree.bind("<Return>", self.on_open_selected)

    # helpers
    def items(self) -> list:
        """Return current items list (never None)."""
        return self._get_items() or []

    def set_items_list(self, items: list) -> None:
        """Persist a new items list into app state."""
        self._set_items(items)

    def clear_search(self) -> None:
        """Clear the search box."""
        self.query_var.set("")

    def selected(self):
        """Return the currently selected object (or None)."""
        sel = self.tree.selection()
        if not sel:
            return None
        iid = _s(sel[0])
        return next((x for x in self.items() if _s(getattr(x, "id", "")) == iid), None)

    def get_swatch(self, hx: str | None) -> tk.PhotoImage:
        """Return a tiny color swatch image for the given hex color."""
        key = (hx or "").strip().lower()
        if key not in self._swatches:
            img = tk.PhotoImage(width=12, height=12)
            try:
                img.put(key if key else "#E5E7EB", to=(0, 0, 12, 12))
            except tk.TclError:
                img.put("#E5E7EB", to=(0, 0, 12, 12))
            self._swatches[key] = img
        return self._swatches[key]

    def row_kwargs(self, obj) -> dict:
        """Build Treeview insert kwargs for an object (incl. swatch if enabled)."""
        name = _s(getattr(obj, "name", ""))
        notes = _s(getattr(obj, "notes", ""))
        kwargs: dict[str, object] = {"text": name, "values": (notes,)}
        if self._show_color:
            kwargs["image"] = self.get_swatch(getattr(obj, "color", None))
        return kwargs

    # table
    def refresh(self) -> None:
        """Rebuild the table according to items and current query."""
        self.tree.delete(*self.tree.get_children())
        q = _s(self.query_var.get()).strip().lower()
        for obj in self.items():
            name = _s(getattr(obj, "name", ""))
            notes = _s(getattr(obj, "notes", ""))
            if q and (q not in name.lower() and q not in notes.lower()):
                continue
            iid = _s(getattr(obj, "id", ""))
            self.tree.insert("", "end", iid=iid, **self.row_kwargs(obj))

    def on_open_selected(self, _event: tk.Event) -> None:
        """Open details popup for the selected row."""
        obj = self.selected()
        if not obj:
            messagebox.showinfo("Details", "Please select an item first.")
            return
        DetailsPopup(
            self,
            obj,
            show_color=self._show_color,
            on_edit=self.edit_selected,
            on_delete=self.delete_selected,
        )

    # CRUD

    def add(self) -> None:
        """Create a new item via dialog and append it to the list."""
        dlg = self._dialog_cls(self, title=self._title_add)
        data = getattr(dlg, "result", None)
        if not data:
            return
        for k, v in (self._auto_defaults_on_add() or {}).items():
            data.setdefault(k, v)
        new_obj = self._new_model_fn(**data)
        self.set_items_list(self.items() + [new_obj])
        self.refresh()

    def edit_selected(self, obj) -> None:
        """Open the edit dialog, apply changes, refresh and keep selection."""
        initial = {
            "name": getattr(obj, "name", ""),
            "notes": getattr(obj, "notes", None),
            "images": list(getattr(obj, "images", []) or []),
        }
        if hasattr(obj, "color"):
            initial["color"] = getattr(obj, "color", None)

        dlg = self._dialog_cls(self, title=self._title_edit, initial=initial)
        data = getattr(dlg, "result", None)
        if not data:
            return

        obj.name = data["name"]
        obj.notes = data.get("notes")
        if "images" in data and hasattr(obj, "images"):
            obj.images = list(data.get("images") or [])
        if "color" in data and hasattr(obj, "color"):
            obj.color = data.get("color")

        self.refresh()
        self.tree.selection_set(_s(getattr(obj, "id", "")))

    def delete_selected(self, obj) -> None:
        """Ask for confirmation and delete the given object."""
        name = _s(getattr(obj, "name", "item"))
        if not messagebox.askyesno("Confirm", f"Delete '{name}'?"):
            return
        oid = _s(getattr(obj, "id", ""))
        items = [x for x in self.items() if _s(getattr(x, "id", "")) != oid]
        self.set_items_list(items)
        self.refresh()
