"""
heatmap.py — 365-day GitHub-style attendance heatmap widget.
"""
import tkinter as tk
import customtkinter as ctk
import datetime
from state_manager import state
import utils.state_bridge as _sb
from ..core._base import CARD, _resolve


class AttendanceHeatmap(ctk.CTkFrame):
    """
    365-day GitHub-style attendance heatmap.
    Columns = weeks (Mon-Sun), rows = days of week.
    Color: #161616 = no data, #064E3B = present, #EF4444 = absent, #F59E0B = late
    """
    CELL  = 11
    GAP   = 2
    COLS  = 53
    ROWS  = 7

    STATUS_COLOR = {
        "present": "#10B981",
        "absent":  "#EF4444",
        "late":    "#F59E0B",
        None:      "#1F1F1F",
    }

    def __init__(self, parent, student_id: int, **kwargs):
        super().__init__(parent, fg_color=CARD, corner_radius=12, **kwargs)
        self._sid = student_id

        w = self.COLS * (self.CELL + self.GAP) + 40
        h = self.ROWS * (self.CELL + self.GAP) + 36

        ctk.CTkLabel(self, text="365-Day Activity",
                     font=("Segoe UI", 11, "bold"),
                     text_color="#9CA3AF").pack(anchor="w", padx=12, pady=(10, 2))

        self._canvas = tk.Canvas(self, width=w, height=h,
                                 bg=_resolve(CARD), highlightthickness=0)
        self._canvas.pack(padx=12, pady=(0, 10))

        self._tooltip = tk.Label(self._canvas, bg="#1F2937", fg="#F9FAFB",
                                 font=("Segoe UI", 9), padx=6, pady=3,
                                 relief="flat", bd=0)
        self._cells = {}
        self._data  = {}

        self._draw_skeleton()
        self._load_data()

    def _draw_skeleton(self):
        c = self._canvas
        today = datetime.date.today()
        start = today - datetime.timedelta(days=364)
        start -= datetime.timedelta(days=start.weekday())

        for row, lbl in [(0, "M"), (2, "W"), (4, "F")]:
            y = row * (self.CELL + self.GAP) + self.CELL // 2 + 18
            c.create_text(4, y, text=lbl, fill="#4B5563",
                          font=("Segoe UI", 8), anchor="w")

        cur = start
        for col in range(self.COLS):
            for row in range(self.ROWS):
                d = cur + datetime.timedelta(days=row)
                x = col * (self.CELL + self.GAP) + 22
                y = row * (self.CELL + self.GAP) + 18
                rid = c.create_rectangle(
                    x, y, x + self.CELL, y + self.CELL,
                    fill="#1F1F1F", outline="", tags=f"cell_{col}_{row}"
                )
                self._cells[(col, row)] = (rid, d)
                c.tag_bind(f"cell_{col}_{row}", "<Enter>",
                           lambda e, dd=d: self._show_tip(e, dd))
                c.tag_bind(f"cell_{col}_{row}", "<Leave>",
                           lambda e: self._hide_tip())
            cur += datetime.timedelta(weeks=1)

    def _load_data(self):
        key = _sb.dispatch_heatmap(self._sid, self.winfo_toplevel())
        state.invalidate(key)
        state.subscribe(key, self._on_data)

    def _on_data(self, data: dict):
        self._data = data or {}
        self._color_cells()

    def _color_cells(self):
        c = self._canvas
        c.delete("ghost")
        for (col, row), (rid, d) in self._cells.items():
            status = self._data.get(d.isoformat())
            color  = self.STATUS_COLOR.get(status, self.STATUS_COLOR[None])
            c.itemconfig(rid, fill=color)
        if not self._data:
            cw = c.winfo_width() or (self.COLS * (self.CELL + self.GAP) + 40)
            ch = c.winfo_height() or (self.ROWS * (self.CELL + self.GAP) + 36)
            c.create_text(cw // 2, ch // 2 + 10,
                          text="No activity recorded yet",
                          fill="#3F3F46", font=("Segoe UI", 11, "bold"),
                          anchor="center", tags="ghost")
            c.create_text(cw // 2, ch // 2 + 28,
                          text="Start your journey today!",
                          fill="#27272A", font=("Segoe UI", 9),
                          anchor="center", tags="ghost")

    def _show_tip(self, event, d: datetime.date):
        status = self._data.get(d.isoformat(), "no data")
        self._tooltip.configure(text=f"{d.strftime('%b %d, %Y')}  {status}")
        self._tooltip.place(x=event.x + 10, y=event.y - 20)

    def _hide_tip(self):
        self._tooltip.place_forget()
