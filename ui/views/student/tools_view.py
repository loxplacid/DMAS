"""
views/student/tools_view.py — 🧠 Tools tab.
Memory Tracker + Recommended Vault + Quick Access + Timetable + Content Library.
"""
from __future__ import annotations
import customtkinter as ctk


class ToolsView(ctk.CTkFrame):
    def __init__(self, parent, student_id: int,
                 callbacks: dict | None = None,
                 student_name: str = "",
                 role: str = "student",
                 **kwargs):
        super().__init__(parent, fg_color=("#F4F7FE", "#09090B"), **kwargs)
        self._sid    = student_id
        self._cbs    = callbacks or {}
        self._name   = student_name
        self._role   = role
        self._loaded = False

    def on_show(self):
        if not self._loaded:
            self._loaded = True
            from ui.loading_bar import LoadingBar
            self._lb = LoadingBar(self)
            self._lb.start()
            self.after(0, self._build)

    def _build(self):
        if hasattr(self, '_lb'):
            self._lb.stop()
        scroll = ctk.CTkScrollableFrame(
            self, fg_color=("#F4F7FE", "#09090B"),
            scrollbar_button_color=("#E2E8F0", "#27272A"),
            scrollbar_button_hover_color=("#4A5568", "#A1A1AA"))
        scroll.pack(fill="both", expand=True)
        scroll.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(scroll, text="🧠  Tools",
                     font=("Segoe UI Variable", 20, "bold"),
                     text_color=("#4318FF", "#818CF8")).grid(
                     row=0, column=0, sticky="w", padx=20, pady=(20, 8))

        row = 1

        # Memory Tracker Panel
        try:
            from ui.student_widgets import MemoryTrackerPanel
            MemoryTrackerPanel(scroll, student_id=self._sid).grid(
                row=row, column=0, sticky="ew", padx=16, pady=(0, 8))
            row += 1
        except Exception as e:
            ctk.CTkLabel(scroll, text=f"Memory Tracker unavailable: {e}",
                         text_color="#EF4444").grid(
                         row=row, column=0, padx=16, pady=4)
            row += 1

        # Recommended Vault
        try:
            from ui.student_widgets import RecommendedVaultWidget
            RecommendedVaultWidget(scroll, student_id=self._sid).grid(
                row=row, column=0, sticky="ew", padx=0, pady=(0, 4))
            row += 1
        except Exception:
            pass

        # Quick Access
        try:
            from ui.student_widgets import QuickAccessWidget
            QuickAccessWidget(scroll, student_id=self._sid).grid(
                row=row, column=0, sticky="ew", padx=0, pady=(0, 4))
            row += 1
        except Exception:
            pass

        # Timetable + Content Library launch buttons
        _BTN = dict(height=44, corner_radius=12,
                    fg_color=("#4318FF", "#6366F1"),
                    hover_color=("#3311CC", "#4F46E5"),
                    font=("Segoe UI Variable", 13))

        btn_card = ctk.CTkFrame(scroll, fg_color=("#FFFFFF", "#18181B"),
                                corner_radius=15, border_width=1,
                                border_color=("#E2E8F0", "#27272A"))
        btn_card.grid(row=row, column=0, sticky="ew", padx=16, pady=8)
        row += 1

        ctk.CTkButton(
            btn_card, text="📅  Generate Timetable",
            command=self._cbs.get("on_timetable") or (lambda: None),
            **_BTN).pack(fill="x", padx=14, pady=(14, 6))

        ctk.CTkButton(
            btn_card, text="📚  Content Library",
            command=self._cbs.get("on_content_library") or (lambda: None),
            **_BTN).pack(fill="x", padx=14, pady=(0, 14))
