"""Events list with search/filters and a Details popup (edit/delete inside)."""
from __future__ import annotations

from typing import Any, Iterable
from uuid import uuid4
import tkinter as tk
from tkinter import ttk, messagebox

from src.timeline.ui.dialogs import EventDialog
from src.timeline.ui.images import load_thumbnail, show_image_popup


# helpers
def _s(val: object) -> str:
    """Safe string (None -> "")."""
    return str(val or "")


def event_iid(ev: dict[str, Any]) -> str:
    """Stable Treeview iid for an event (prefer 'id', fallback to title+date)."""
    title = _s(ev.get("title"))
    date = _s(ev.get("date") or (ev.get("when", "").split(" ")[0] if ev.get("when") else ""))
    return str(ev.get("id") or f"{title}-{date}")


def when_text(ev: dict[str, Any]) -> str:
    """Human string for single day or span."""
    if ev.get("start_date") and ev.get("end_date"):
        return f"{ev['start_date']} \u2192 {ev['end_date']}"
    return _s(ev.get("date") or (ev.get("when", "").split(" ")[0] if ev.get("when") else ""))


def join_names(ids: Iterable[str] | None, rows: Iterable[Any] | None) -> str:
    """Join names for a list of ids against rows that have id/name."""
    if not ids or not rows:
        return ""
    lut = {getattr(r, "id", None): _s(getattr(r, "name", "")) for r in rows}
    return ", ".join([lut.get(i, "") for i in ids if lut.get(i)])


# details popup
class DetailsPopup(tk.Toplevel):
    """Modal event details popup (thumbnails clickable; edit/delete actions)."""

    def __init__(
        self,
        master,
        ev: dict[str, Any],
        *,
        chars,
        locs,
        on_edit,
        on_delete,
    ) -> None:
        super().__init__(master)
        self.title("Event details")
        self.resizable(False, False)
        self.transient(master.winfo_toplevel())

        self._event = ev
        self._on_edit = on_edit
        self._on_delete = on_delete
        self._thumbs: list[tk.PhotoImage] = []

        # Build UI
        body = ttk.Frame(self, padding=10)
        body.pack(fill="both", expand=True)

        # Header
        ttk.Label(body, text=_s(ev.get("title") or "(untitled)"), font=("TkDefaultFont", 11, "bold")).pack(anchor="w")
        ttk.Label(body, text=when_text(ev)).pack(anchor="w", pady=(0, 8))

        # Meta
        ttk.Label(body, text="Characters:", font=("TkDefaultFont", 9, "bold")).pack(anchor="w")
        ttk.Label(body, text=join_names(ev.get("character_ids") or [], chars) or "—").pack(anchor="w", pady=(0, 6))
        ttk.Label(body, text="Locations:", font=("TkDefaultFont", 9, "bold")).pack(anchor="w")
        ttk.Label(body, text=join_names(ev.get("location_ids") or [], locs) or "—").pack(anchor="w", pady=(0, 6))

        # Notes
        ttk.Label(body, text="Notes:", font=("TkDefaultFont", 9, "bold")).pack(anchor="w")
        txt = tk.Text(body, width=60, height=8)
        txt.pack(fill="x")
        txt.insert("1.0", _s(ev.get("notes")))
        txt.configure(state="disabled")

        # Images (thumbnails → click to popup)
        strip = ttk.Frame(body)
        strip.pack(fill="x", pady=(8, 6))
        for p in (ev.get("images") or [])[:8]:
            th = load_thumbnail(p or "", max_size=84)
            if th:
                lbl = ttk.Label(strip, image=th, cursor="hand2")
                lbl.pack(side="left", padx=4, pady=2)
                lbl.bind("<Button-1>", lambda _e, _p=p: show_image_popup(self, _p))
                self._thumbs.append(th)
        if not self._thumbs:
            ttk.Label(strip, text="—").pack(side="left")

        # Actions
        bar = ttk.Frame(body)
        bar.pack(fill="x", pady=(8, 0))
        ttk.Button(bar, text="Close", command=self.destroy).pack(side="right")
        if self._on_delete:
            ttk.Button(bar, text="Delete", command=self.do_delete).pack(side="right", padx=6)
        if self._on_edit:
            ttk.Button(bar, text="Edit", command=self.do_edit).pack(side="right", padx=6)

        self.wait_visibility()
        try:
            self.grab_set()
        except tk.TclError:
            self.after(0, self.grab_set)
        self.focus_force()
        self.bind("<Escape>", lambda _e: self.destroy())

    def do_edit(self) -> None:
        """Invoke edit callback then close."""
        if self._on_edit:
            self._on_edit(self._event)
        self.destroy()

    def do_delete(self) -> None:
        """Invoke delete callback then close."""
        if self._on_delete:
            self._on_delete(self._event)
        self.destroy()


#main view
class EventsView(ttk.Frame):
    """Manage events with table, search & filters. Details open in a popup."""

    def __init__(self, master, app_state) -> None:
        super().__init__(master)
        self.app_state = app_state

        # State
        self.query_var = tk.StringVar()
        self._char_filter_var = tk.StringVar()
        self._loc_filter_var = tk.StringVar()

        # Widgets
        self.tree: ttk.Treeview
        self.cb_char: ttk.Combobox
        self.cb_loc: ttk.Combobox

        self.build()
        self.refresh()

    # UI
    def build(self) -> None:
        """Toolbar, filters and table."""
        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=10, pady=(8, 6))
        ttk.Button(bar, text="Add", command=self.add).pack(side="left")

        right = ttk.Frame(bar)
        right.pack(side="right")
        ttk.Label(right, text="Search").pack(side="left", padx=(0, 6))
        ent = ttk.Entry(right, textvariable=self.query_var, width=28)
        ent.pack(side="left")
        ent.bind("<Escape>", lambda _e: self.clear_search())
        self.query_var.trace_add("write", lambda *_: self.refresh())

        # Filters
        filt = ttk.Frame(self)
        filt.pack(fill="x", padx=10, pady=(6, 8))
        ttk.Label(filt, text="Filter by").pack(side="left")
        ttk.Label(filt, text="Character").pack(side="left", padx=(12, 4))
        self.cb_char = ttk.Combobox(filt, textvariable=self._char_filter_var, state="readonly", width=22)
        self.cb_char.pack(side="left")
        self.cb_char.bind("<<ComboboxSelected>>", lambda _e: self.refresh())
        ttk.Label(filt, text="Location").pack(side="left", padx=(12, 4))
        self.cb_loc = ttk.Combobox(filt, textvariable=self._loc_filter_var, state="readonly", width=22)
        self.cb_loc.pack(side="left")
        self.cb_loc.bind("<<ComboboxSelected>>", lambda _e: self.refresh())
        ttk.Button(filt, text="Clear", command=self.clear_filters).pack(side="left", padx=12)

        # Table
        cols = ("date", "title", "chars", "locs", "notes")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=14)
        self.tree.pack(fill="both", expand=True, padx=10)
        self.tree.heading("date", text="Date")
        self.tree.heading("title", text="Title")
        self.tree.heading("chars", text="Characters")
        self.tree.heading("locs", text="Locations")
        self.tree.heading("notes", text="Notes")
        self.tree.column("date", width=120, anchor="w")
        self.tree.column("title", width=220, anchor="w")
        self.tree.column("chars", width=200, anchor="w")
        self.tree.column("locs", width=200, anchor="w")
        self.tree.column("notes", width=260, anchor="w")
        self.tree.bind("<Double-1>", lambda _e: self.open_selected())

    # filters/search
    def clear_filters(self) -> None:
        """Clear both combobox filters and refresh."""
        self._char_filter_var.set("")
        self._loc_filter_var.set("")
        self.refresh()

    def clear_search(self) -> None:
        """Clear the search field."""
        self.query_var.set("")

    def update_filter_choices(self) -> None:
        """Refresh available values in Character/Location filters."""
        chars = self.app_state.project.characters or []
        locs = self.app_state.project.locations or []
        self.cb_char["values"] = [c.name for c in chars]
        self.cb_loc["values"] = [l.name for l in locs]

    def passes_char_filter(self, ev: dict[str, Any]) -> bool:
        """Return True if event passes the character filter."""
        cname = (self._char_filter_var.get() or "").strip()
        if not cname:
            return True
        cid = next((c.id for c in (self.app_state.project.characters or []) if c.name == cname), None)
        return bool(cid) and cid in (ev.get("character_ids") or [])

    def passes_loc_filter(self, ev: dict[str, Any]) -> bool:
        """Return True if event passes the location filter."""
        lname = (self._loc_filter_var.get() or "").strip()
        if not lname:
            return True
        lid = next((l.id for l in (self.app_state.project.locations or []) if l.name == lname), None)
        return bool(lid) and lid in (ev.get("location_ids") or [])

    def matches_query(self, date_val: str, title_val: str, char_names: str, loc_names: str, notes_val: str) -> bool:
        """Case-insensitive substring match over concatenated fields."""
        q = (self.query_var.get() or "").strip().lower()
        if not q:
            return True
        hay = " ".join([date_val, title_val, char_names, loc_names, notes_val]).lower()
        return q in hay

    # table
    def refresh(self) -> None:
        """Rebuild the table from state + filters/search."""
        self.update_filter_choices()
        self.tree.delete(*self.tree.get_children())

        chars = self.app_state.project.characters
        locs = self.app_state.project.locations

        for ev in (self.app_state.project.events or []):
            date_val = when_text(ev)
            title_val = _s(ev.get("title"))
            char_names = join_names(ev.get("character_ids") or [], chars)
            loc_names = join_names(ev.get("location_ids") or [], locs)
            notes_val = _s(ev.get("notes"))

            if not (self.passes_char_filter(ev) and self.passes_loc_filter(ev) and
                    self.matches_query(date_val, title_val, char_names, loc_names, notes_val)):
                continue

            self.tree.insert(
                "",
                "end",
                iid=event_iid(ev),
                values=(date_val, title_val, char_names, loc_names, notes_val),
            )

    def selected(self) -> dict[str, Any] | None:
        """Return the selected event dict (handles id or fallback iid)."""
        sel = self.tree.selection()
        if not sel:
            return None
        iid = sel[0]
        for ev in (self.app_state.project.events or []):
            if str(ev.get("id")) == iid or event_iid(ev) == iid:
                return ev
        return None

    def open_selected(self) -> None:
        """Open details popup for the selected row."""
        ev = self.selected()
        if not ev:
            messagebox.showinfo("Details", "Please select an event first.")
            return
        DetailsPopup(
            self,
            ev,
            chars=self.app_state.project.characters,
            locs=self.app_state.project.locations,
            on_edit=self.do_edit,
            on_delete=self.do_delete,
        )

    # CRUD
    def add(self) -> None:
        """Create a new event via dialog and append to list."""
        dlg = EventDialog(
            self,
            title="Add event",
            characters=self.app_state.project.characters,
            locations=self.app_state.project.locations,
        )
        data = dlg.result
        if not data:
            return
        ev = {"id": str(uuid4()), **data}
        if not self.app_state.project.events:
            self.app_state.project.events = []
        self.app_state.project.events.append(ev)
        self.refresh()

    def do_edit(self, ev: dict[str, Any]) -> None:
        """Open edit dialog, apply changes, refresh and keep selection."""
        dlg = EventDialog(
            self,
            title="Edit event",
            characters=self.app_state.project.characters,
            locations=self.app_state.project.locations,
            initial=ev,
        )
        data = dlg.result
        if not data:
            return
        ev.update(data)
        self.refresh()
        self.tree.selection_set(event_iid(ev))

    def do_delete(self, ev: dict[str, Any]) -> None:
        """Confirm and delete an event, then refresh."""
        if not messagebox.askyesno("Confirm", f"Delete '{_s(ev.get('title') or '(untitled)')}'?"):
            return
        self.app_state.project.events = [
            e for e in (self.app_state.project.events or []) if e.get("id") != ev.get("id")
        ]
        self.refresh()
