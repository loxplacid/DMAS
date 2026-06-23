"""
views/teacher/reports_view.py
Reports tab — class performance report + live report card launcher.
"""
from __future__ import annotations
import customtkinter as ctk

_F       = ("Segoe UI Variable", 13)
_CARD_BG = ("#FFFFFF", "#18181B")
_BORDER  = ("#E2E8F0", "#27272A")
_MUTED   = ("#718096", "#718096")
_PRIMARY = ("#1A202C", "#FAFAFA")
_INDIGO  = ("#4318FF", "#6366F1")
_INDIGO_H= ("#3311CC", "#4F46E5")


class ReportsView(ctk.CTkFrame):
    def __init__(self, parent, teacher_id: int, teacher_data: dict,
                 callbacks: dict, root_window, **kwargs):
        super().__init__(parent, fg_color=("#F4F7FE", "#09090B"), **kwargs)
        self._tid    = teacher_id
        self._data   = teacher_data
        self._cb     = callbacks
        self._root   = root_window
        self._loaded = False

    def on_show(self):
        if not self._loaded:
            self._loaded = True
            self.after(0, self._build)

    def _build(self):
        import core.data_manager as dm

        class_id   = self._data.get("class_id")
        class_name = self._data.get("class_name", "—")

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=24, pady=24)

        ctk.CTkLabel(scroll, text="📊  Reports & Analytics",
                     font=("Segoe UI Variable", 20, "bold"),
                     text_color=_PRIMARY).pack(anchor="w", pady=(0, 16))

        # ── Action buttons ────────────────────────────────────────────────────
        btn_card = ctk.CTkFrame(scroll, fg_color=_CARD_BG, corner_radius=15,
                                border_width=1, border_color=_BORDER)
        btn_card.pack(fill="x", pady=(0, 20))
        btn_card.grid_columnconfigure((0, 1), weight=1)

        _BTN = dict(height=44, corner_radius=12,
                    fg_color=("#EEF2FF", "#18181B"),
                    hover_color=("#E0E7FF", "#27272A"),
                    border_width=1, border_color=_BORDER,
                    text_color=_INDIGO,
                    font=("Segoe UI Variable", 13))

        def _open_report_card():
            try:
                from ui.ui_modules import LiveReportCardUI
                win = ctk.CTkToplevel(self._root)
                win.title("📋 Class Report Card")
                win.geometry("900x700")
                win.configure(fg_color=("#FAFAFA", "#09090B"))
                win.attributes("-topmost", True)
                win.update_idletasks()
                sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
                win.geometry(f"+{(sw-900)//2}+{(sh-700)//2}")
                LiveReportCardUI(win, self._tid,
                                 self._data.get("role", "teacher")).create_ui()
            except Exception as e:
                from tkinter import messagebox
                messagebox.showerror("Report", str(e))

        def _open_timetable():
            cb = self._cb.get("on_timetable")
            if cb:
                cb()

        ctk.CTkButton(btn_card, text="📊  View Class Report Card",
                      command=_open_report_card, **_BTN).grid(
                      row=0, column=0, sticky="ew", padx=(14, 6), pady=14)
        ctk.CTkButton(btn_card, text="📅  Generate Timetable",
                      command=_open_timetable, **_BTN).grid(
                      row=0, column=1, sticky="ew", padx=(6, 14), pady=14)

        # ── Subject performance table ─────────────────────────────────────────
        if not class_id:
            return

        ctk.CTkLabel(scroll, text="Subject Performance",
                     font=("Segoe UI Variable", 15, "bold"),
                     text_color=_PRIMARY).pack(anchor="w", pady=(0, 8))

        try:
            perf = dm.fetch_class_subject_performance(class_id) or {}
        except Exception:
            perf = {}

        if not perf:
            ctk.CTkLabel(scroll, text="No score data yet.", text_color=_MUTED).pack(pady=12)
            return

        hdr = ctk.CTkFrame(scroll, fg_color=_INDIGO, corner_radius=8)
        hdr.pack(fill="x", pady=(0, 4))
        for txt, w in [("Subject", 0), ("Avg Score", 100), ("Top Student", 180)]:
            ctk.CTkLabel(hdr, text=txt, width=w, anchor="w",
                         font=("Segoe UI Variable", 11, "normal"),
                         text_color="white").pack(side="left", padx=12, pady=8)

        for i, (subj, data) in enumerate(perf.items()):
            bg = _CARD_BG if i % 2 == 0 else ("#EEF2FB", "#27272A")
            row = ctk.CTkFrame(scroll, fg_color=bg, corner_radius=6)
            row.pack(fill="x", pady=2)

            avg = data.get("average", 0)
            color = "#059669" if avg >= 75 else ("#D97706" if avg >= 50 else "#DC2626")

            ctk.CTkLabel(row, text=subj, anchor="w",
                         font=_F, text_color=_PRIMARY).pack(
                         side="left", padx=12, pady=8, fill="x", expand=True)
            ctk.CTkLabel(row, text=f"{avg:.1f}%", width=100, anchor="center",
                         font=("Segoe UI Variable", 13, "normal"),
                         text_color=color).pack(side="left")
            ctk.CTkLabel(row, text=data.get("top_student", "—"), width=180, anchor="w",
                         font=_F, text_color=_MUTED).pack(side="right", padx=12)
