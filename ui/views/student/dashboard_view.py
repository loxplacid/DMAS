"""
views/student/dashboard_view.py — 🏠 Dashboard tab.
Today's Focus + Success Score + Quick Actions.
"""
from __future__ import annotations
import customtkinter as ctk


class DashboardView(ctk.CTkFrame):
    def __init__(self, parent, student_id: int,
                 callbacks: dict | None = None,
                 success_model: bool = False,
                 **kwargs):
        super().__init__(parent, fg_color=("#F4F7FE", "#09090B"), **kwargs)
        self._sid    = student_id
        self._cbs    = callbacks or {}
        self._sm     = success_model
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
        from ui.modern_ui_config import Spacing
        scroll.pack(fill="both", expand=True, padx=Spacing.PAGE, pady=Spacing.PAGE)
        scroll.grid_columnconfigure((0, 1), weight=1)

        # Daily Flow Engine
        try:
            from ui.student_widgets import DailyFlowEngine
            DailyFlowEngine(
                scroll, student_id=self._sid,
                on_open_assignment=self._cbs.get("on_open_assignment"),
                on_open_doubts=self._cbs.get("on_open_doubts"),
                on_open_vault=self._cbs.get("on_open_vault"),
                on_open_attendance=self._cbs.get("on_open_attendance"),
            ).grid(row=0, column=0, columnspan=2,
                   sticky="ew", padx=16, pady=(16, 4))
        except Exception as e:
            ctk.CTkLabel(scroll, text=f"Focus strip unavailable: {e}",
                         text_color="#EF4444").grid(
                         row=0, column=0, columnspan=2, padx=16, pady=8)

        # Success Score card
        score_val, tip = 0, "Keep attending classes and submitting work."
        if self._sm:
            try:
                from utils.student_success import compute_success_score
                sd = compute_success_score(self._sid)
                score_val = int(sd.get("total", 0))
                att, acad = sd.get("attendance", 0), sd.get("academic", 0)
                if att < 60:
                    tip = f"Attendance is {att:.0f}% — improving it boosts your score."
                elif acad < 60:
                    tip = f"Academic score is {acad:.0f}% — focus on upcoming tests."
                else:
                    tip = "Great work! Maintain attendance and scores to stay above 80%."
            except Exception:
                pass

        sc = "#059669" if score_val >= 75 else ("#D97706" if score_val >= 50 else "#D97706")
        sc_card = ctk.CTkFrame(scroll, fg_color=("#FFFFFF", "#18181B"),
                               corner_radius=15, border_width=1,
                               border_color=("#E2E8F0", "#27272A"))
        sc_card.grid(row=1, column=0, columnspan=2,
                     sticky="ew", padx=16, pady=(8, 4))
        # Progress bar instead of alarming red text
        score_header = ctk.CTkFrame(sc_card, fg_color="transparent")
        score_header.pack(fill="x", padx=16, pady=(14, 4))
        ctk.CTkLabel(score_header, text="Your Success Score",
                     font=("Segoe UI Variable", 15, "bold"),
                     text_color=("#1A202C", "#FAFAFA")).pack(side="left")
        ctk.CTkLabel(score_header, text=f"{score_val}%",
                     font=("Segoe UI Variable", 15, "bold"),
                     text_color=sc).pack(side="right")
        prog = ctk.CTkProgressBar(sc_card, height=8, corner_radius=4,
                                  fg_color=("#E2E8F0", "#27272A"),
                                  progress_color=sc)
        prog.set(score_val / 100)
        prog.pack(fill="x", padx=16, pady=(0, 8))
        ctk.CTkLabel(sc_card, text=f"AI Tip: {tip}",
                     font=("Segoe UI Variable", 11),
                     text_color=("#4A5568", "#A1A1AA"),
                     wraplength=680, justify="left", anchor="w").pack(
                     anchor="w", padx=16, pady=(0, 14))

        # Quick-action buttons
        _BTN = dict(height=44, font=("Segoe UI Variable", 13),
                    fg_color=("#EEF2FF", "#18181B"),
                    hover_color=("#E0E7FF", "#27272A"),
                    border_width=1, border_color=("#E2E8F0", "#27272A"),
                    corner_radius=12, text_color=("#4318FF", "#818CF8"))
        btn_card = ctk.CTkFrame(scroll, fg_color=("#FFFFFF", "#18181B"),
                                corner_radius=15, border_width=1,
                                border_color=("#E2E8F0", "#27272A"))
        btn_card.grid(row=2, column=0, columnspan=2,
                      sticky="ew", padx=16, pady=8)
        btn_card.grid_columnconfigure((0, 1), weight=1)

        actions = [
            ("👁️  View Report Card",  self._cbs.get("on_view_report")),
            ("📅  Generate Timetable", self._cbs.get("on_timetable")),
            ("🗓  Academic Roadmap",   self._cbs.get("on_roadmap")),
            ("📚  Content Library",    self._cbs.get("on_content_library")),
            ("🪪  Digital ID Card",    self._cbs.get("on_digital_id")),
            ("📊  Peer Benchmark",     self._cbs.get("on_peer_benchmark")),
            ("🎮  Gamification Hub",   self._cbs.get("on_gamification")),
            ("📄  Question Papers",    self._cbs.get("on_question_papers")),
        ]
        for i, (text, cmd) in enumerate(actions):
            r, c = divmod(i, 2)
            ctk.CTkButton(btn_card, text=text,
                          command=cmd or (lambda: None),
                          **_BTN).grid(
                row=r, column=c, sticky="ew",
                padx=(14 if c == 0 else 6, 6 if c == 0 else 14),
                pady=(14 if r == 0 else 0, 14))
