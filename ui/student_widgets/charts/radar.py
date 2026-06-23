"""
radar.py — Spider/radar chart widget for student performance.
"""
import tkinter as tk
import customtkinter as ctk
import math
from state_manager import state
import utils.state_bridge as _sb
from ..core._base import CARD, _resolve


class PerformanceRadar(ctk.CTkFrame):
    """
    Spider/radar chart using pure tkinter Canvas (no matplotlib dependency).
    Axes: subject scores + Attendance + Library
    """
    SIZE = 200

    AXIS_COLOR     = "#2D2D2D"
    FILL_COLOR     = "#4F46E5"
    FILL_ALPHA_HEX = "#1E1B4B"
    LABEL_COLOR    = "#9CA3AF"
    VALUE_COLOR    = "#818CF8"

    def __init__(self, parent, student_id: int, **kwargs):
        super().__init__(parent, fg_color=CARD, corner_radius=12, **kwargs)
        self._sid = student_id

        ctk.CTkLabel(self, text="Performance Radar",
                     font=("Segoe UI", 11, "bold"),
                     text_color="#9CA3AF").pack(anchor="w", padx=12, pady=(10, 2))

        s = self.SIZE
        self._canvas = tk.Canvas(self, width=s, height=s,
                                 bg=_resolve(CARD), highlightthickness=0)
        self._canvas.pack(padx=12, pady=(0, 10))

        self._axes = []
        self._load_data()

    def _load_data(self):
        key = _sb.dispatch_radar(self._sid, self.winfo_toplevel())
        state.invalidate(key)
        state.subscribe(key, self._on_data)

    def _on_data(self, axes):
        self._axes = (axes or []) if (axes or []) else [("N/A", 0.5)]
        self._draw_radar()

    def _draw_radar(self):
        c = self._canvas
        c.delete("all")
        n = len(self._axes)
        if n < 3:
            c.create_text(self.SIZE // 2, self.SIZE // 2,
                          text="Not enough data", fill="#6B7280",
                          font=("Segoe UI", 10))
            return

        cx = cy = self.SIZE // 2
        R  = self.SIZE // 2 - 28

        def pt(i, r):
            angle = math.pi / 2 + 2 * math.pi * i / n
            return cx + r * math.cos(angle), cy - r * math.sin(angle)

        for ring in [0.25, 0.5, 0.75, 1.0]:
            pts = []
            for i in range(n):
                pts.extend(pt(i, R * ring))
            c.create_polygon(pts, outline=self.AXIS_COLOR, fill="", width=1)

        for i in range(n):
            x, y = pt(i, R)
            c.create_line(cx, cy, x, y, fill=self.AXIS_COLOR, width=1)

        data_pts = []
        for i, (_, val) in enumerate(self._axes):
            data_pts.extend(pt(i, R * val))
        c.create_polygon(data_pts, fill=self.FILL_ALPHA_HEX,
                         outline=self.FILL_COLOR, width=2)

        for i, (label, val) in enumerate(self._axes):
            x, y = pt(i, R * val)
            c.create_oval(x - 4, y - 4, x + 4, y + 4,
                          fill=self.VALUE_COLOR, outline="")
            lx, ly = pt(i, R + 16)
            c.create_text(lx, ly, text=f"{label}\n{int(val * 100)}%",
                          fill=self.LABEL_COLOR,
                          font=("Segoe UI", 8), justify="center")
