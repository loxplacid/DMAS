"""
views/student/tasks_view.py — ✅ Tasks tab.
Full Assignment Board + Deep Work Timer + Attendance Calculator.
"""
from __future__ import annotations
import customtkinter as ctk


class TasksView(ctk.CTkFrame):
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

        ctk.CTkLabel(scroll, text="✅  Tasks",
                     font=("Segoe UI Variable", 20, "bold"),
                     text_color=("#4318FF", "#818CF8")).grid(
                     row=0, column=0, sticky="w", padx=20, pady=(20, 8))

        row = 1

        # Assignment Board (full list)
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

        # Deep Work Timer
        try:
            from ui.study_planner import DeepWorkTimer
            from core.state_manager import state
            timer = DeepWorkTimer(scroll, tk_root=self.winfo_toplevel())
            timer.grid(row=row, column=0, sticky="ew", padx=16, pady=(0, 8))
            row += 1

            def _on_deep_work(active, _scroll=scroll, _timer=timer):
                try:
                    for child in _scroll.winfo_children():
                        if child is not _timer:
                            try:
                                child.configure(
                                    state="disabled" if active else "normal")
                            except Exception:
                                pass
                except Exception:
                    pass

            state.subscribe("deep_work_active", _on_deep_work)
        except Exception as e:
            ctk.CTkLabel(scroll, text=f"Deep Work Timer unavailable: {e}",
                         text_color="#EF4444").grid(
                         row=row, column=0, padx=16, pady=4)
            row += 1

        # Attendance Calculator
        try:
            from ui.student_widgets import AttendanceCalculator
            AttendanceCalculator(scroll, student_id=self._sid).grid(
                row=row, column=0, sticky="ew", padx=16, pady=(0, 16))
        except Exception as e:
            ctk.CTkLabel(scroll, text=f"Attendance calculator unavailable: {e}",
                         text_color="#EF4444").grid(
                         row=row, column=0, padx=16, pady=4)
