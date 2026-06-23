"""
views/teacher/grading_view.py
Grading tab — score entry form + bulk grading panel.
"""
from __future__ import annotations
import customtkinter as ctk
import tkinter as tk

_F       = ("Segoe UI Variable", 13)
_CARD_BG = ("#FFFFFF", "#18181B")
_BORDER  = ("#E2E8F0", "#27272A")
_MUTED   = ("#718096", "#718096")
_PRIMARY = ("#1A202C", "#FAFAFA")
_HOVER   = ("#EEF2FB", "#27272A")
_INDIGO  = ("#4318FF", "#6366F1")
_INDIGO_H= ("#3311CC", "#4F46E5")


class GradingView(ctk.CTkFrame):
    def __init__(self, parent, teacher_id: int, teacher_data: dict,
                 callbacks: dict, **kwargs):
        super().__init__(parent, fg_color=("#F4F7FE", "#09090B"), **kwargs)
        self._tid    = teacher_id
        self._data   = teacher_data
        self._cb     = callbacks
        self._loaded = False

    def on_show(self):
        if not self._loaded:
            self._loaded = True
            self.after(0, self._build)

    def _build(self):
        import core.data_manager as dm

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=24, pady=24)

        ctk.CTkLabel(scroll, text="📝  Grading & Score Entry",
                     font=("Segoe UI Variable", 20, "bold"),
                     text_color=_PRIMARY).pack(anchor="w", pady=(0, 16))

        # ── Try teacher_widgets BulkGradingPanel first ────────────────────────
        try:
            from ui.teacher_widgets import BulkGradingPanel
            BulkGradingPanel(scroll, teacher_id=self._tid).pack(
                fill="both", expand=True)
            return
        except Exception:
            pass

        # ── Fallback: inline score entry ──────────────────────────────────────
        class_id = self._data.get("class_id")
        if not class_id:
            ctk.CTkLabel(scroll, text="No class assigned.", text_color=_MUTED).pack(pady=40)
            return

        try:
            students = dm.fetch_students_by_class(class_id) or []
            subjects = dm.fetch_subjects_for_class(class_id) or []
        except Exception:
            students, subjects = [], []

        card = ctk.CTkFrame(scroll, fg_color=_CARD_BG, corner_radius=15,
                            border_width=1, border_color=_BORDER)
        card.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(card, text="Quick Score Entry",
                     font=("Segoe UI Variable", 14, "bold"),
                     text_color=_PRIMARY).pack(anchor="w", padx=16, pady=(12, 8))

        form = ctk.CTkFrame(card, fg_color="transparent")
        form.pack(fill="x", padx=16, pady=(0, 12))
        form.grid_columnconfigure((1, 3), weight=1)

        ctk.CTkLabel(form, text="Student:", font=_F, text_color=_MUTED).grid(
            row=0, column=0, sticky="w", padx=(0, 8), pady=6)
        student_names = [s.get("name", "") for s in students]
        student_var = ctk.StringVar(value=student_names[0] if student_names else "")
        ctk.CTkOptionMenu(form, variable=student_var, values=student_names or ["—"],
                          width=200).grid(row=0, column=1, sticky="ew", padx=(0, 16))

        ctk.CTkLabel(form, text="Subject:", font=_F, text_color=_MUTED).grid(
            row=0, column=2, sticky="w", padx=(0, 8))
        subj_names = [s.get("name", "") for s in subjects]
        subj_var = ctk.StringVar(value=subj_names[0] if subj_names else "")
        ctk.CTkOptionMenu(form, variable=subj_var, values=subj_names or ["—"],
                          width=160).grid(row=0, column=3, sticky="ew")

        ctk.CTkLabel(form, text="Exam:", font=_F, text_color=_MUTED).grid(
            row=1, column=0, sticky="w", padx=(0, 8), pady=6)
        exam_entry = ctk.CTkEntry(form, placeholder_text="e.g. Midterm", width=200)
        exam_entry.grid(row=1, column=1, sticky="ew", padx=(0, 16))

        ctk.CTkLabel(form, text="Score:", font=_F, text_color=_MUTED).grid(
            row=1, column=2, sticky="w", padx=(0, 8))
        score_entry = ctk.CTkEntry(form, placeholder_text="0–100", width=100)
        score_entry.grid(row=1, column=3, sticky="w")

        status_lbl = ctk.CTkLabel(card, text="", font=("Segoe UI Variable", 12))
        status_lbl.pack(anchor="w", padx=16, pady=(0, 4))

        def _submit():
            sname = student_var.get()
            sobj  = next((s for s in students if s.get("name") == sname), None)
            if not sobj:
                status_lbl.configure(text="❌ Student not found",
                                     text_color=("#DC2626", "#EF4444")); return
            try:
                score_val = float(score_entry.get())
            except ValueError:
                status_lbl.configure(text="❌ Invalid score",
                                     text_color=("#DC2626", "#EF4444")); return
            try:
                dm.insert_score_with_class(
                    sobj["id"], subj_var.get(), score_val,
                    exam_entry.get() or "Exam", class_id)
                status_lbl.configure(
                    text=f"✅ Score saved for {sname}",
                    text_color=("#059669", "#34D399"))
                score_entry.delete(0, "end")
            except Exception as e:
                status_lbl.configure(text=f"❌ {e}",
                                     text_color=("#DC2626", "#EF4444"))

        ctk.CTkButton(card, text="💾  Save Score", command=_submit,
                      fg_color=_INDIGO, hover_color=_INDIGO_H,
                      corner_radius=20, height=38,
                      font=("Segoe UI Variable", 13)).pack(
                      anchor="w", padx=16, pady=(0, 14))
