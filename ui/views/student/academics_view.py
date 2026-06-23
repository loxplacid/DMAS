"""
views/student/academics_view.py — 📚 Academics tab.
Assignment Board + Doubt Board + Mistake Log Panel.
"""
from __future__ import annotations
import customtkinter as ctk


class AcademicsView(ctk.CTkFrame):
    def __init__(self, parent, student_id: int, **kwargs):
        super().__init__(parent, fg_color=("#F4F7FE", "#09090B"), **kwargs)
        self._sid    = student_id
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

        ctk.CTkLabel(scroll, text="📚  Academics",
                     font=("Segoe UI Variable", 20, "bold"),
                     text_color=("#4318FF", "#818CF8")).grid(
                     row=0, column=0, sticky="w", padx=20, pady=(20, 8))

        row = 1

        # Assignment Board
        try:
            from ui.student_widgets import AssignmentBoard
            AssignmentBoard(scroll, student_id=self._sid).grid(
                row=row, column=0, sticky="ew", padx=16, pady=(0, 8))
            row += 1
        except Exception as e:
            ctk.CTkLabel(scroll, text=f"Assignments unavailable: {e}",
                         text_color="#EF4444").grid(
                         row=row, column=0, padx=16, pady=4)
            row += 1

        # Doubt Board
        try:
            from ui.student_widgets import DoubtBoard
            DoubtBoard(scroll, student_id=self._sid).grid(
                row=row, column=0, sticky="ew", padx=16, pady=(0, 8))
            row += 1
        except Exception as e:
            ctk.CTkLabel(scroll, text=f"Doubts unavailable: {e}",
                         text_color="#EF4444").grid(
                         row=row, column=0, padx=16, pady=4)
            row += 1

        # Mistake Log Panel
        try:
            from ui.study_planner import MistakeLogPanel
            MistakeLogPanel(scroll, student_id=self._sid).grid(
                row=row, column=0, sticky="ew", padx=16, pady=(0, 16))
        except Exception as e:
            ctk.CTkLabel(scroll, text=f"Mistake log unavailable: {e}",
                         text_color="#EF4444").grid(
                         row=row, column=0, padx=16, pady=4)
