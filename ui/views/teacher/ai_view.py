"""
views/teacher/ai_view.py
AI Insights tab — at-risk list + performance predictions.
"""
from __future__ import annotations
import customtkinter as ctk

_F       = ("Segoe UI Variable", 13)
_CARD_BG = ("#FFFFFF", "#18181B")
_BORDER  = ("#E2E8F0", "#27272A")
_MUTED   = ("#718096", "#718096")
_PRIMARY = ("#1A202C", "#FAFAFA")
_INDIGO  = ("#4318FF", "#6366F1")

_RISK_COLOR = {"ok": "#059669", "amber": "#D97706", "critical": "#DC2626"}


class AIView(ctk.CTkFrame):
    def __init__(self, parent, teacher_id: int, teacher_data: dict,
                 root_window, **kwargs):
        super().__init__(parent, fg_color=("#F4F7FE", "#09090B"), **kwargs)
        self._tid    = teacher_id
        self._data   = teacher_data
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

        ctk.CTkLabel(scroll, text="🤖  AI Insights",
                     font=("Segoe UI Variable", 20, "bold"),
                     text_color=_PRIMARY).pack(anchor="w", pady=(0, 4))
        ctk.CTkLabel(scroll, text=f"Powered by SDMAS ML engine  ·  {class_name}",
                     font=("Segoe UI Variable", 11), text_color=_MUTED).pack(
                     anchor="w", pady=(0, 16))

        if not class_id:
            ctk.CTkLabel(scroll, text="No class assigned.", text_color=_MUTED).pack(pady=40)
            return

        # ── At-risk panel ─────────────────────────────────────────────────────
        try:
            from utils.student_success import compute_success_score
            HAS_MODEL = True
        except ImportError:
            HAS_MODEL = False

        try:
            students = dm.fetch_students_by_class(class_id) or []
        except Exception:
            students = []

        risk_card = ctk.CTkFrame(scroll, fg_color=_CARD_BG, corner_radius=15,
                                 border_width=1, border_color=_BORDER)
        risk_card.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(risk_card, text="🚨  At-Risk Students",
                     font=("Segoe UI Variable", 14, "bold"),
                     text_color=_PRIMARY).pack(anchor="w", padx=16, pady=(12, 8))

        if not HAS_MODEL:
            ctk.CTkLabel(risk_card,
                         text="student_success module not available.",
                         text_color=_MUTED).pack(padx=16, pady=(0, 12))
        elif not students:
            ctk.CTkLabel(risk_card, text="No students found.",
                         text_color=_MUTED).pack(padx=16, pady=(0, 12))
        else:
            found_any = False
            for s in students:
                try:
                    sc = compute_success_score(s["id"])
                    if sc.get("risk") in ("amber", "critical"):
                        found_any = True
                        color = _RISK_COLOR[sc["risk"]]
                        row = ctk.CTkFrame(risk_card,
                                           fg_color=_CARD_BG, corner_radius=8,
                                           border_width=1, border_color=color)
                        row.pack(fill="x", padx=16, pady=3)
                        ctk.CTkLabel(row, text=s.get("name", ""),
                                     font=_F, text_color=_PRIMARY,
                                     anchor="w").pack(side="left", padx=12, pady=8)
                        ctk.CTkLabel(row,
                                     text=f"Score: {sc.get('success_score', 0)}/100  ·  {sc['risk'].upper()}",
                                     font=("Segoe UI Variable", 12, "normal"),
                                     text_color=color).pack(side="right", padx=12)
                except Exception:
                    pass
            if not found_any:
                ctk.CTkLabel(risk_card, text="✅  No at-risk students detected.",
                             text_color=("#059669", "#34D399")).pack(
                             padx=16, pady=(0, 12))

        # ── Class insights ────────────────────────────────────────────────────
        ctk.CTkLabel(scroll, text="Class Insights",
                     font=("Segoe UI Variable", 15, "bold"),
                     text_color=_PRIMARY).pack(anchor="w", pady=(8, 8))

        try:
            from utils.ai_recommendations import get_class_insights
            insights = get_class_insights(class_id) or []
        except Exception:
            insights = []

        if not insights:
            ctk.CTkLabel(scroll,
                         text="AI recommendations unavailable (ai_recommendations module).",
                         text_color=_MUTED).pack(pady=8)
        else:
            for tip in insights:
                tip_card = ctk.CTkFrame(scroll, fg_color=_CARD_BG, corner_radius=12,
                                        border_width=1, border_color=_BORDER)
                tip_card.pack(fill="x", pady=4)
                ctk.CTkLabel(tip_card, text=f"💡  {tip}",
                             font=_F, text_color=_PRIMARY,
                             wraplength=700, justify="left",
                             anchor="w").pack(padx=14, pady=10)
