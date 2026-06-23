"""
views/student/analytics_view.py — 📊 Analytics tab.
Performance Radar + Attendance Heatmap + Report Card button.
"""
from __future__ import annotations
import customtkinter as ctk


class AnalyticsView(ctk.CTkFrame):
    def __init__(self, parent, student_id: int,
                 callbacks: dict | None = None, **kwargs):
        super().__init__(parent, fg_color=("#F4F7FE", "#09090B"), **kwargs)
        self._sid    = student_id
        self._cbs    = callbacks or {}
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
        scroll.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(scroll, text="📊  Analytics",
                     font=("Segoe UI Variable", 20, "bold"),
                     text_color=("#4318FF", "#818CF8")).grid(
                     row=0, column=0, columnspan=2,
                     sticky="w", padx=20, pady=(20, 8))

        # Heatmap + Radar side by side
        try:
            from ui.student_widgets import AttendanceHeatmap, PerformanceRadar
            heatmap_wrap = ctk.CTkFrame(
                scroll, fg_color=("#FFFFFF", "#161616"), corner_radius=15)
            heatmap_wrap.grid(row=1, column=0, sticky="nsew",
                              padx=(16, 8), pady=8)
            AttendanceHeatmap(heatmap_wrap,
                              student_id=self._sid).pack(fill="both", expand=True)

            PerformanceRadar(scroll, student_id=self._sid).grid(
                row=1, column=1, sticky="nsew", padx=(8, 16), pady=8)
        except Exception as e:
            ctk.CTkLabel(scroll, text=f"Charts unavailable: {e}",
                         text_color="#EF4444").grid(
                         row=1, column=0, columnspan=2, padx=16, pady=8)

        # Report Card button
        btn_card = ctk.CTkFrame(scroll, fg_color=("#FFFFFF", "#18181B"),
                                corner_radius=15, border_width=1,
                                border_color=("#E2E8F0", "#27272A"))
        btn_card.grid(row=2, column=0, columnspan=2,
                      sticky="ew", padx=16, pady=8)
        ctk.CTkButton(
            btn_card, text="👁️  View Detailed Report Card",
            height=44, corner_radius=12,
            fg_color=("#4318FF", "#6366F1"),
            hover_color=("#3311CC", "#4F46E5"),
            font=("Segoe UI Variable", 13),
            command=self._cbs.get("on_view_report") or (lambda: None),
        ).pack(fill="x", padx=14, pady=14)

        # Adaptive tier banner
        try:
            from ui.student_widgets import AdaptiveDashboard
            AdaptiveDashboard(scroll, student_id=self._sid).grid(
                row=3, column=0, columnspan=2,
                sticky="ew", padx=16, pady=(0, 16))
        except Exception:
            pass
