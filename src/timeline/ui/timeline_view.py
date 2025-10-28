"""Timeline view: canvas of events with filters, search, highlight, zoom."""
from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional, Tuple
import tkinter as tk
from tkinter import ttk, messagebox

# Reuse helpers & details popup from EventsView
from src.timeline.ui.events_view import (
    DetailsPopup as EventsDetailsPopup,
    when_text,
    join_names,
)
from src.timeline.ui.dialogs import EventDialog


# helpers
def parse_date(s: str) -> date:
    """Parse YYYY-MM-DD -> date."""
    return date.fromisoformat(s)


def date_key(ev: dict[str, Any]) -> str:
    """Key string for sorting/placing (prefers start_date/date, falls back to when)."""
    if ev.get("start_date"):
        return str(ev["start_date"])
    if ev.get("date"):
        return str(ev["date"])
    when = ev.get("when") or ""
    return when.split(" ")[0] if when else ""


# view 
class TimelineView(ttk.Frame):
    """Canvas-based timeline with filters, search and character-color highlights."""

    # layout constants
    COL_W_BASE = 200
    HEADER_H = 36
    ROW_H = 110
    PAD_X = 18
    PAD_Y = 12
    HITBOX_PAD_Y = 8
    TITLE_FONT = ("TkDefaultFont", 11, "bold")
    SUB_FONT = ("TkDefaultFont", 10)

    # zoom config
    ZOOM_MIN = 0.2
    ZOOM_MAX = 4.0
    ZOOM_STEP = 0.12

    def __init__(self, master, app_state) -> None:
        super().__init__(master)
        self.app_state = app_state
        self.zoom = 1.0

        # filters/search/highlight state
        self._char_filter_var = tk.StringVar()
        self._loc_filter_var = tk.StringVar()
        self.query_var = tk.StringVar()
        self.highlight_var = tk.BooleanVar(value=False)

        # filters row
        filt = ttk.Frame(self)
        filt.pack(fill="x", padx=10, pady=(8, 6))
        ttk.Label(filt, text="Filter by").pack(side="left")
        ttk.Label(filt, text="Character").pack(side="left", padx=(12, 4))
        self.cb_char = ttk.Combobox(filt, textvariable=self._char_filter_var, state="readonly", width=24)
        self.cb_char.pack(side="left")
        self.cb_char.bind("<<ComboboxSelected>>", lambda _e: self.render())

        ttk.Label(filt, text="Location").pack(side="left", padx=(12, 4))
        self.cb_loc = ttk.Combobox(filt, textvariable=self._loc_filter_var, state="readonly", width=24)
        self.cb_loc.pack(side="left")
        self.cb_loc.bind("<<ComboboxSelected>>", lambda _e: self.render())

        ttk.Button(filt, text="Clear", command=self.clear_filters).pack(side="left", padx=12)
        ttk.Checkbutton(filt, text="Highlight mode", variable=self.highlight_var, command=self.render)\
            .pack(side="left", padx=(6, 0))

        # Right side: Search + Zoom buttons
        right = ttk.Frame(filt)
        right.pack(side="right")
        ttk.Label(right, text="Search").pack(side="left", padx=(0, 6))
        ent = ttk.Entry(right, textvariable=self.query_var, width=26)
        ent.pack(side="left")
        ent.bind("<Escape>", lambda _e: self.clear_query())
        self.query_var.trace_add("write", lambda *_: self.render())

        # Zoom buttons
        zoom_bar = ttk.Frame(right)
        zoom_bar.pack(side="left", padx=(12, 0))
        ttk.Button(zoom_bar, text="−", width=3, command=lambda: self.zoom_step(-1)).pack(side="left")
        ttk.Button(zoom_bar, text="+", width=3, command=lambda: self.zoom_step(+1)).pack(side="left")

        # canvas + scrollbars
        wrap = ttk.Frame(self)
        wrap.pack(fill="both", expand=True, padx=10, pady=(0, 8))
        self.canvas = tk.Canvas(wrap, bg="#FAFAFA", highlightthickness=0)
        yscroll = ttk.Scrollbar(wrap, orient="vertical", command=self.canvas.yview)
        xscroll = ttk.Scrollbar(wrap, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        wrap.rowconfigure(0, weight=1)
        wrap.columnconfigure(0, weight=1)

        self.render()

    # filters/search
    def clear_filters(self) -> None:
        """Reset combobox filters and rerender."""
        self._char_filter_var.set("")
        self._loc_filter_var.set("")
        self.render()

    def clear_query(self) -> None:
        """Clear search query and rerender."""
        self.query_var.set("")

    def sel_char_id(self) -> Optional[str]:
        """Return selected character id from filter, if any."""
        cname = (self._char_filter_var.get() or "").strip()
        if not cname:
            return None
        return next((c.id for c in (self.app_state.project.characters or []) if c.name == cname), None)

    def sel_loc_id(self) -> Optional[str]:
        """Return selected location id from filter, if any."""
        lname = (self._loc_filter_var.get() or "").strip()
        if not lname:
            return None
        return next((l.id for l in (self.app_state.project.locations or []) if l.name == lname), None)

    def pass_filters(self, ev: dict[str, Any]) -> bool:
        """Check character/location filters, highlight mode bypasses filters."""
        if self.highlight_var.get():
            return True
        lid = self.sel_loc_id()
        if lid and lid not in (ev.get("location_ids") or []):
            return False
        cid = self.sel_char_id()
        if cid and cid not in (ev.get("character_ids") or []):
            return False
        return True

    def pass_search(self, ev: dict[str, Any]) -> bool:
        """Case-insensitive substring search across key fields."""
        q = (self.query_var.get() or "").strip().lower()
        if not q:
            return True
        hay = " ".join([
            when_text(ev),
            ev.get("title", "") or "",
            ev.get("notes", "") or "",
            join_names(ev.get("character_ids", []), self.app_state.project.characters or []),
            join_names(ev.get("location_ids", []), self.app_state.project.locations or []),
        ]).lower()
        return q in hay

    # layout helpers
    def collect_dates(self, events: List[dict]) -> List[date]:
        """Return sorted unique dates covering singles and span endpoints."""
        dates: set[date] = set()
        for ev in events:
            if ev.get("start_date") and ev.get("end_date"):
                dates.add(parse_date(ev["start_date"]))
                dates.add(parse_date(ev["end_date"]))
            else:
                k = date_key(ev)
                if k:
                    dates.add(parse_date(k))
        return sorted(dates)

    def layout_rows(self, items: List[Tuple[int, int, dict]]) -> List[Tuple[int, int, int, dict]]:
        """Simple interval graph packing: put each [s,e] in first free row."""
        rows_end: List[int] = []
        placed: List[Tuple[int, int, int, dict]] = []
        for s, e, ev in items:
            row_idx = None
            for r, end_i in enumerate(rows_end):
                if end_i < s:
                    rows_end[r] = e
                    row_idx = r
                    break
            if row_idx is None:
                row_idx = len(rows_end)
                rows_end.append(e)
            placed.append((row_idx, s, e, ev))
        return placed

    # render
    def render(self) -> None:
        """Redraw the entire timeline according to state, filters and search."""
        self.canvas.delete("all")
        self.cb_char["values"] = [c.name for c in (self.app_state.project.characters or [])]
        self.cb_loc["values"] = [l.name for l in (self.app_state.project.locations or [])]

        events = [ev for ev in (self.app_state.project.events or []) if self.pass_filters(ev) and self.pass_search(ev)]
        if not events:
            self.canvas.configure(scrollregion=(0, 0, 1600, 800))
            return

        axis_dates = self.collect_dates(events)
        if not axis_dates:
            self.canvas.configure(scrollregion=(0, 0, 1600, 800))
            return

        col_w = int(self.COL_W_BASE * self.zoom)
        x0 = self.PAD_X + 90
        y0 = self.PAD_Y + self.HEADER_H + 14
        idx_of: Dict[date, int] = {d: i for i, d in enumerate(axis_dates)}

        # grid + headers
        for i, d in enumerate(axis_dates):
            x = x0 + i * col_w
            self.canvas.create_line(x, self.PAD_Y + 30, x, self.PAD_Y + 9999, fill="#e5e7eb")
            self.canvas.create_text(x + col_w // 2, self.PAD_Y + 12, text=d.isoformat(), font=("TkDefaultFont", 11, "bold"))

        # compute bounds in column indices
        def bounds(ev: dict) -> Tuple[int, int]:
            if ev.get("start_date") and ev.get("end_date"):
                s = idx_of.get(parse_date(ev["start_date"]))
                e = idx_of.get(parse_date(ev["end_date"]))
                if s is None or e is None:
                    return (0, 0)
                if e < s:
                    s, e = e, s
                return (s, e)
            k = date_key(ev)
            if not k:
                return (0, 0)
            i = idx_of.get(parse_date(k), 0)
            return (i, i)

        items: List[Tuple[int, int, dict]] = []
        for ev in sorted(events, key=lambda e: (date_key(e) or "9999-99-99", e.get("title", ""))):
            s, e = bounds(ev)
            items.append((s, e, ev))
        placed = self.layout_rows(items)

        # highlight dimming
        selected_cid = self.sel_char_id()
        selected_lid = self.sel_loc_id()
        use_highlight = bool(self.highlight_var.get() and (selected_cid or selected_lid))

        total_rows = 0
        for row, s, e, ev in placed:
            total_rows = max(total_rows, row + 1)
            x1 = x0 + s * col_w + 8
            x2 = x0 + (e + 1) * col_w - 8
            y1 = y0 + row * self.ROW_H
            y2 = y1 + self.ROW_H - 12

            faded = False
            if use_highlight:
                miss_char = (selected_cid is not None) and (selected_cid not in (ev.get("character_ids") or []))
                miss_loc = (selected_lid is not None) and (selected_lid not in (ev.get("location_ids") or []))
                faded = (miss_char or miss_loc)

            outline = "#c4cdd7" if not faded else "#e6e9ee"
            fill = "#f5f7fb" if not faded else "#ffffff"

            tag = f"ev_{ev.get('id')}"

            # box
            self.canvas.create_rectangle(
                x1, y1, x2, y2,
                fill=fill,
                outline=outline,
                width=(2 if (ev.get("start_date") and ev.get("end_date") and not faded) else 1),
                tags=(tag,),
            )

            # top strip: character segments
            cids = list(ev.get("character_ids") or [])
            if cids:
                seg_h = 8
                seg_y1, seg_y2 = y1 + 1, y1 + 1 + seg_h
                inner_w = max(12, (x2 - x1 - 2))
                seg_w = max(6, inner_w // len(cids))
                sx = x1 + 1
                for cid in cids:
                    ch = next((c for c in (self.app_state.project.characters or []) if c.id == cid), None)
                    color = getattr(ch, "color", None) or "#9ca3af"
                    seg_color = (color if not faded else "#dcdfe4")
                    self.canvas.create_rectangle(sx, seg_y1, min(x2 - 1, sx + seg_w), seg_y2,
                                                fill=seg_color, outline=seg_color, tags=(tag,))
                    sx += seg_w

            # clickable hitbox
            self.canvas.create_rectangle(
                x1, max(0, y1 - self.HITBOX_PAD_Y), x2, y2 + self.HITBOX_PAD_Y,
                outline="", fill="", tags=(tag,),
            )
            self.canvas.tag_bind(tag, "<Button-1>", lambda _e, _ev=ev: self.open_details(_ev))
            self.canvas.tag_bind(tag, "<Double-1>", lambda _e, _ev=ev: self.open_details(_ev))

            # text blocks
            self.canvas.create_text(
                x1 + 10, y1 + 10,
                text=(ev.get("title", "") or "(untitled)"),
                anchor="nw", font=self.TITLE_FONT,
                fill=("black" if not faded else "gray65"), tags=(tag,),
            )
            self.canvas.create_text(
                x1 + 10, y1 + 30,
                text=when_text(ev),
                anchor="nw", font=self.SUB_FONT,
                fill=("black" if not faded else "gray68"), tags=(tag,),
            )
            char_names = join_names(ev.get("character_ids", []), self.app_state.project.characters or [])
            self.canvas.create_text(
                x1 + 10, y1 + 48,
                text=f"Chars: {char_names or '—'}",
                anchor="nw", font=self.SUB_FONT,
                fill=("black" if not faded else "gray68"), tags=(tag,),
            )
            loc_names = join_names(ev.get("location_ids", []), self.app_state.project.locations or [])
            self.canvas.create_text(
                x1 + 10, y1 + 66,
                text=f"Locs: {loc_names or '—'}",
                anchor="nw", font=self.SUB_FONT,
                fill=("black" if not faded else "gray68"), tags=(tag,),
            )

        # scrollregion
        width = x0 + len(axis_dates) * col_w + self.PAD_X
        height = y0 + total_rows * self.ROW_H + 200
        self.canvas.configure(scrollregion=(0, 0, width, height))

    # details + CRUD
    def open_details(self, ev: dict[str, Any]) -> None:
        """Open the shared event details popup (with edit/delete)."""
        EventsDetailsPopup(
            self,
            ev,
            chars=self.app_state.project.characters,
            locs=self.app_state.project.locations,
            on_edit=self.do_edit,
            on_delete=self.do_delete,
        )

    def do_edit(self, ev: dict[str, Any]) -> None:
        """Open EventDialog, apply changes, then rerender."""
        dlg = EventDialog(
            self,
            title="Edit event",
            characters=self.app_state.project.characters,
            locations=self.app_state.project.locations,
            initial=ev,
        )
        if dlg.result:
            ev.update(dlg.result)
            self.render()

    def do_delete(self, ev: dict[str, Any]) -> None:
        """Confirm deletion, update state, then rerender."""
        if not messagebox.askyesno("Confirm", f"Delete '{ev.get('title', '(untitled)')}'?"):
            return
        self.app_state.project.events = [
            e for e in (self.app_state.project.events or []) if e.get("id") != ev.get("id")
        ]
        self.render()

    # zoom via buttons
    def zoom_step(self, direction: int) -> None:
        """Change zoom using toolbar buttons."""
        step = (self.ZOOM_STEP if direction > 0 else -self.ZOOM_STEP)
        self.zoom = max(self.ZOOM_MIN, min(self.ZOOM_MAX, self.zoom + step))
        self.render()
