"""
daily_flow.py
=============
DailyFlowEngine — "Do THIS today" strip at the top of the student dashboard.

Architecture
------------
- Zero DB calls in this file.  All computation lives in state_bridge.fetch_focus_tasks().
- Subscribes to  student.{id}.focus_tasks  state key.
- Re-renders automatically whenever that key is invalidated (assignment submitted,
  doubt resolved, attendance marked, etc.).
- On first mount it triggers dispatch_focus_tasks() which runs off-thread.

Layout
------
┌──────────────────────────────────────────────────────────────────────┐
│  🎯  Today's Focus          Good morning 🌤          [↻]            │
│  ────────────────────────────────────────────────────────────────    │
│  [1] ⚡  Complete: Physics Lab Report                    [→ Open]   │
│          Physics — due in 6h                                         │
│  [2] 📚  Revise Algebra                                  [→ Open]   │
│          avg 43% — at risk of failing                                │
│  [3] 📅  Attend class — attendance at 71%                [→ Open]   │
│          Need 3 more classes to reach 75% eligibility                │
└──────────────────────────────────────────────────────────────────────┘
"""
from __future__ import annotations
import datetime
import customtkinter as ctk
from state_manager import state
import utils.state_bridge as _sb
from ..core._base import CARD, BORDER
_RED    = ("#EF4444", "#EF4444")
_AMBER  = ("#F59E0B", "#F59E0B")
_GREEN  = ("#10B981", "#10B981")
_BLUE   = ("#6366F1", "#818CF8")
_MUTED  = ("#9CA3AF", "#52525B")

_RED_BG   = ("#FEF2F2", "#2D0A0A")
_AMBER_BG = ("#FFFBEB", "#1C1A05")
_BLUE_BG  = ("#EEF2FF", "#1E1B4B")
_GREEN_BG = ("#F0FDF4", "#052E16")

# kind → colour
_KIND_COLOUR = {
    "assignment": _RED,
    "attendance":  _RED,
    "study":       _BLUE,
    "doubt":       _AMBER,
}
_KIND_BG = {
    "assignment": _RED_BG,
    "attendance":  _RED_BG,
    "study":       _BLUE_BG,
    "doubt":       _AMBER_BG,
}


class DailyFlowEngine(ctk.CTkFrame):
    """
    Today's Focus strip.  Pure renderer — reads state, never touches DB.

    Parameters
    ----------
    parent             : parent widget
    student_id         : logged-in student's DB id
    on_open_assignment : callback(assignment_dict)
    on_open_doubts     : callback()
    on_open_vault      : callback()
    on_open_attendance : callback()
    """

    _FOCUS_KEY_SUFFIX = "focus_tasks"

    def __init__(self, parent, student_id: int,
                 on_open_assignment=None,
                 on_open_doubts=None,
                 on_open_vault=None,
                 on_open_attendance=None,
                 **kwargs):
        super().__init__(parent, fg_color=CARD, corner_radius=14,
                         border_width=1, border_color=BORDER, **kwargs)
        self._sid   = student_id
        self._alive = True
        self._cbs   = {
            "assignment": on_open_assignment,
            "doubts":     on_open_doubts,
            "vault":      on_open_vault,
            "attendance": on_open_attendance,
        }
        self._focus_key = f"student.{student_id}.{self._FOCUS_KEY_SUFFIX}"

        # ── Header ────────────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=16, pady=(14, 6))

        ctk.CTkLabel(hdr, text="🎯  Today's Focus",
                     font=("Segoe UI Variable", 14, "normal"),
                     text_color=("#18181B", "#FAFAFA")).pack(side="left")

        self._greeting = ctk.CTkLabel(
            hdr, text=self._time_greeting(),
            font=("Segoe UI Variable", 11),
            text_color=_MUTED)
        self._greeting.pack(side="left", padx=10)

        ctk.CTkButton(hdr, text="↻", width=28, height=28,
                      fg_color="transparent",
                      border_width=1, border_color=BORDER,
                      font=("Segoe UI Variable", 13), corner_radius=14,
                      command=self._refresh).pack(side="right")

        ctk.CTkFrame(self, height=1, fg_color=BORDER).pack(fill="x", padx=16)

        # ── Task list area ────────────────────────────────────────────────────
        self._list = ctk.CTkFrame(self, fg_color="transparent")
        self._list.pack(fill="x", padx=16, pady=(8, 14))

        self._loading_lbl = ctk.CTkLabel(
            self._list, text="Computing your focus tasks…",
            font=("Segoe UI Variable", 11), text_color=_MUTED)
        self._loading_lbl.pack(anchor="w", pady=8)

        # Subscribe — re-render whenever focus_tasks is updated
        state.subscribe(self._focus_key, self._on_state_update)

        # Kick off the first computation
        self._refresh()

    # ── State subscription callback ───────────────────────────────────────────

    def _on_state_update(self, tasks):
        """Called by state_manager on the main thread when focus_tasks arrives."""
        if self._alive:
            self._render(tasks or [])

    # ── Refresh (invalidate + re-dispatch) ────────────────────────────────────

    def _refresh(self):
        if not self._alive:
            return
        self._greeting.configure(text=self._time_greeting())
        # Show loading state while off-thread fetch runs
        for w in self._list.winfo_children():
            w.destroy()
        self._loading_lbl = ctk.CTkLabel(
            self._list, text="Computing your focus tasks…",
            font=("Segoe UI Variable", 11), text_color=_MUTED)
        self._loading_lbl.pack(anchor="w", pady=8)
        # Invalidate so dispatch always re-fetches (bypasses TTL on manual refresh)
        state.invalidate(self._focus_key)
        _sb.dispatch_focus_tasks(self._sid, self)

    # ── Render ────────────────────────────────────────────────────────────────

    def _render(self, tasks: list):
        if not self._alive:
            return
        for w in self._list.winfo_children():
            w.destroy()

        if not tasks:
            ctk.CTkLabel(self._list,
                         text="✅  All caught up — great work today!",
                         font=("Segoe UI Variable", 12),
                         text_color=_GREEN).pack(anchor="w", pady=8)
            return

        for rank, task in enumerate(tasks[:3], 1):
            self._task_row(rank, task)

    def _task_row(self, rank: int, task: dict):
        kind     = task.get("kind", "study")
        color    = _KIND_COLOUR.get(kind, _BLUE)
        bg       = _KIND_BG.get(kind, _BLUE_BG)
        icon     = task.get("icon", "•")
        label    = task.get("label", "")
        sublabel = task.get("sublabel", "")
        cb       = self._resolve_cb(task)

        row = ctk.CTkFrame(self._list, fg_color=bg, corner_radius=10,
                           border_width=1, border_color=color)
        row.pack(fill="x", pady=3)
        row.grid_columnconfigure(1, weight=1)

        # Rank badge
        badge = ctk.CTkFrame(row, fg_color=color, width=26, height=26,
                             corner_radius=13)
        badge.grid(row=0, column=0, rowspan=2, padx=(10, 8), pady=10)
        badge.pack_propagate(False)
        ctk.CTkLabel(badge, text=str(rank),
                     font=("Segoe UI Variable", 11),
                     text_color="white").place(relx=0.5, rely=0.5, anchor="center")

        # Icon + label
        ctk.CTkLabel(row, text=f"{icon}  {label}",
                     font=("Segoe UI Variable", 12),
                     text_color=("#18181B", "#FAFAFA"),
                     anchor="w").grid(row=0, column=1, sticky="w",
                                      padx=(0, 8), pady=(10, 0))

        if sublabel:
            ctk.CTkLabel(row, text=sublabel,
                         font=("Segoe UI Variable", 10),
                         text_color=_MUTED,
                         anchor="w").grid(row=1, column=1, sticky="w",
                                          padx=(0, 8), pady=(0, 8))

        if cb:
            ctk.CTkButton(row, text="→ Open", width=80, height=28,
                          corner_radius=14,
                          fg_color=color, hover_color=color,
                          text_color="white",
                          font=("Segoe UI Variable", 11),
                          command=cb).grid(row=0, column=2, rowspan=2,
                                           padx=(0, 10), pady=10)

    def _resolve_cb(self, task: dict):
        """Map task kind → registered callback."""
        kind = task.get("kind", "study")
        if kind == "assignment":
            cb = self._cbs.get("assignment")
            meta = task.get("meta", {})
            return (lambda _m=meta: cb(_m)) if cb else None
        if kind == "attendance":
            return self._cbs.get("attendance")
        if kind == "doubt":
            return self._cbs.get("doubts")
        # study / filler
        return self._cbs.get("vault")

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _time_greeting() -> str:
        hour = datetime.datetime.now().hour
        if hour < 12:
            return "Good morning 🌤"
        if hour < 17:
            return "Good afternoon ☀️"
        if hour < 21:
            return "Good evening 🌆"
        return "Good night 🌙"

    def destroy(self):
        self._alive = False
        try:
            state.unsubscribe(self._focus_key, self._on_state_update)
        except Exception:
            pass
        super().destroy()
