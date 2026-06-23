"""
loading_bar.py — Thin indeterminate progress bar shown only when
a view takes > 100 ms to build.  Zero overhead when fast.
"""
from __future__ import annotations
import time
import customtkinter as ctk


class LoadingBar:
    """
    Usage:
        lb = LoadingBar(container)
        lb.start()
        ... do work ...
        lb.stop()

    The bar only becomes visible if stop() is not called within THRESHOLD_MS.
    """
    THRESHOLD_MS = 100

    def __init__(self, parent: ctk.CTkFrame):
        self._parent    = parent
        self._bar       = ctk.CTkProgressBar(
            parent, mode="indeterminate", height=3,
            corner_radius=0,
            progress_color=("#4318FF", "#818CF8"),
        )
        self._bar.place(relx=0, rely=0, relwidth=1)
        self._bar.place_forget()
        self._after_id  = None
        self._visible   = False

    def start(self):
        """Schedule the bar to appear after THRESHOLD_MS."""
        self._after_id = self._parent.after(
            self.THRESHOLD_MS, self._show)

    def _show(self):
        self._visible = True
        self._bar.place(relx=0, rely=0, relwidth=1)
        self._bar.start()

    def stop(self):
        """Cancel pending show or hide immediately if already visible."""
        if self._after_id:
            try:
                self._parent.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        if self._visible:
            self._bar.stop()
            self._bar.place_forget()
            self._visible = False
