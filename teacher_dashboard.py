"""
teacher_dashboard.py
====================
Modern high-density teacher portal.

Layout
------
┌──────────────────────────────────────────────┐
│              TopBar (48px)                   │
├───────────────┬──────────────────────────────┤
│  Sidebar      │  ViewManager (lazy views)    │
│  220px fixed  │                              │
├───────────────┴──────────────────────────────┤
│              LiveStatusBar (24px)            │
└──────────────────────────────────────────────┘

Called by routing.py:  build(app)
"""
from __future__ import annotations
import customtkinter as ctk

_NAV = [
    ("🏠", "Dashboard",  "dashboard"),
    ("🏫", "My Classes", "classes"),
    ("📅", "Attendance", "attendance"),
    ("📝", "Grading",    "grading"),
    ("📊", "Reports",    "reports"),
    ("🤖", "AI Insights","ai"),
]

_ACTIVE_FG   = ("#EEF2FF", "#1E1B4B")
_ACTIVE_TEXT = ("#4318FF", "#818CF8")
_IDLE_TEXT   = ("#4A5568", "#A1A1AA")
_HOVER       = ("#EEF2FB", "#27272A")
_BORDER      = ("#E2E8F0", "#27272A")


# ── Public entry-point ────────────────────────────────────────────────────────

def build(app) -> None:
    """Called by routing.route() when role == 'teacher'."""
    app._clear_dashboard_frame()
    _build_teacher_dashboard(app, app.dashboard_frame, app.user_id, app)


# ── Builder ───────────────────────────────────────────────────────────────────

def _build_teacher_dashboard(app, container: ctk.CTkFrame,
                              user_id: int, root_window) -> None:
    import core.data_manager as dm
    from ui.view_manager import ViewManager

    # ── Fetch teacher data ────────────────────────────────────────────────────
    teacher_data = dm.fetch_teacher_details(user_id) or {}
    teacher_name = teacher_data.get("name", "Teacher")
    teacher_id   = dm.fetch_teacher_id_by_user_id(user_id) or user_id

    # Resolve class_id from class_name if needed
    class_name = teacher_data.get("class_name") or teacher_data.get("class_assignment", "")
    class_id   = teacher_data.get("class_id")
    if not class_id and class_name:
        try:
            classes = dm.fetch_classes() or []
            match = next((c for c in classes
                          if c.get("name", "").lower() == class_name.lower()), None)
            if match:
                class_id = match.get("id")
        except Exception:
            pass
    teacher_data["class_id"]   = class_id
    teacher_data["class_name"] = class_name
    teacher_data["role"]       = "teacher"

    # ── Callbacks ─────────────────────────────────────────────────────────────
    def _on_timetable():
        try:
            from ui.student_widgets import TimetableWidget
            TimetableWidget(root_window, user_id, teacher_name)
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Timetable", str(e))

    def _on_import_scores():
        try:
            from ui.import_dialogs import show_scores_import_dialog
            show_scores_import_dialog(root_window)
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Import Scores", str(e))

    def _on_question_papers():
        try:
            import utils.question_paper_bank as qpb
            qpb.QuestionPaperBank(root_window, role="teacher", user_id=user_id)
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Question Papers", str(e))

    def _toggle_theme():
        if ctk.get_appearance_mode() == "Dark":
            ctk.set_appearance_mode("Light")
        else:
            ctk.set_appearance_mode("Dark")

    callbacks = {
        "on_timetable":       _on_timetable,
        "on_import_scores":   _on_import_scores,
        "on_question_papers": _on_question_papers,
        "on_toggle_theme":    _toggle_theme,
    }

    # ── Root frame ────────────────────────────────────────────────────────────
    root = ctk.CTkFrame(container, fg_color=("#F4F7FE", "#09090B"))
    root.pack(fill="both", expand=True)
    root.grid_columnconfigure(1, weight=1)
    root.grid_rowconfigure(1, weight=1)

    # ── TopBar ────────────────────────────────────────────────────────────────
    topbar = ctk.CTkFrame(root, fg_color=("#FFFFFF", "#18181B"),
                          corner_radius=0, height=48,
                          border_width=1, border_color=_BORDER)
    topbar.grid(row=0, column=0, columnspan=2, sticky="ew")
    topbar.grid_propagate(False)
    topbar.grid_columnconfigure(1, weight=1)

    ctk.CTkLabel(topbar,
                 text=f"👨🏫  {teacher_name}",
                 font=("Segoe UI Variable", 13),
                 text_color=("#09090B", "#FAFAFA")).grid(
                 row=0, column=0, padx=16, pady=12, sticky="w")

    if class_name:
        ctk.CTkLabel(topbar,
                     text=f"🏫  {class_name}",
                     font=("Segoe UI Variable", 11),
                     text_color=("#6B7280", "#6B7280")).grid(
                     row=0, column=1, padx=8, pady=12, sticky="w")

    ctk.CTkButton(
        topbar, text="🚪 Logout", command=app.logout_action,
        fg_color="transparent", border_width=1,
        border_color=("#DC2626", "#EF4444"),
        hover_color=("#FEF2F2", "#27272A"),
        text_color=("#DC2626", "#EF4444"),
        corner_radius=20, width=90, height=32,
    ).grid(row=0, column=3, padx=16, pady=8)

    # ── Content area ──────────────────────────────────────────────────────────
    content = ctk.CTkFrame(root, fg_color=("#F4F7FE", "#09090B"), corner_radius=0)
    content.grid(row=1, column=1, sticky="nsew")

    # ── ViewManager ───────────────────────────────────────────────────────────
    vm = ViewManager(content)

    # nav_ref lets the sidebar call _nav before _nav is defined below
    nav_ref: list = []

    # ── Sidebar ───────────────────────────────────────────────────────────────
    sidebar = _Sidebar(root, on_nav=lambda key: nav_ref[0](key),
                       teacher_name=teacher_name,
                       callbacks=callbacks)
    sidebar.grid(row=1, column=0, sticky="nsew")

    # ── Register lazy views ───────────────────────────────────────────────────
    from ui.views.teacher.dashboard_view  import DashboardView
    from ui.views.teacher.classes_view    import ClassesView
    from ui.views.teacher.attendance_view import AttendanceView
    from ui.views.teacher.grading_view    import GradingView
    from ui.views.teacher.reports_view    import ReportsView
    from ui.views.teacher.ai_view         import AIView

    vm.register_lazy("dashboard",
        lambda: DashboardView(content, teacher_id, teacher_data, callbacks))
    vm.register_lazy("classes",
        lambda: ClassesView(content, teacher_id, teacher_data))
    vm.register_lazy("attendance",
        lambda: AttendanceView(content, teacher_id, teacher_data))
    vm.register_lazy("grading",
        lambda: GradingView(content, teacher_id, teacher_data, callbacks))
    vm.register_lazy("reports",
        lambda: ReportsView(content, teacher_id, teacher_data,
                            callbacks, root_window))
    vm.register_lazy("ai",
        lambda: AIView(content, teacher_id, teacher_data, root_window))

    # ── Nav handler ───────────────────────────────────────────────────────────
    def _nav(key: str):
        vm.show(key)
        sidebar.set_active(key)

    nav_ref.append(_nav)  # resolve forward reference

    # Bind Ctrl+1…6
    nav_keys = [k for _, _, k in _NAV]
    for i, k in enumerate(nav_keys, 1):
        root_window.bind(f"<Control-Key-{i}>",
                         lambda e, key=k: _nav(key))

    # ── Status bar ────────────────────────────────────────────────────────────
    try:
        from ui.student_widgets import LiveStatusBar
        LiveStatusBar(root, mode="teacher").grid(
            row=2, column=0, columnspan=2, sticky="ew")
    except Exception:
        pass

    # ── Boot ──────────────────────────────────────────────────────────────────
    _nav("dashboard")


# ── Sidebar widget ────────────────────────────────────────────────────────────

class _Sidebar(ctk.CTkFrame):
    def __init__(self, parent, on_nav, teacher_name: str = "",
                 callbacks: dict = None, **kwargs):
        super().__init__(parent, width=220, fg_color=("#F8FAFF", "#111113"),
                         corner_radius=0, border_width=1,
                         border_color=_BORDER, **kwargs)
        self.pack_propagate(False)
        self._on_nav  = on_nav
        self._buttons: dict[str, ctk.CTkButton] = {}
        self._active  = None
        cb = callbacks or {}

        # Brand
        ctk.CTkLabel(self, text="SDMAS",
                     font=("Segoe UI Variable", 18, "bold"),
                     text_color=("#4318FF", "#6366F1")).pack(
                     pady=(24, 2), padx=20, anchor="w")
        ctk.CTkLabel(self, text=teacher_name or "Teacher Portal",
                     font=("Segoe UI Variable", 10),
                     text_color=("#718096", "#71717A")).pack(
                     padx=20, anchor="w")
        ctk.CTkFrame(self, height=1,
                     fg_color=_BORDER).pack(fill="x", padx=16, pady=12)

        # Nav buttons
        for icon, label, key in _NAV:
            btn = ctk.CTkButton(
                self,
                text=f"  {icon}  {label}",
                anchor="w", height=42,
                fg_color="transparent",
                hover_color=_HOVER,
                text_color=_IDLE_TEXT,
                font=("Segoe UI Variable", 13),
                corner_radius=10,
                command=lambda k=key: self._click(k),
            )
            btn.pack(fill="x", padx=10, pady=2)
            self._buttons[key] = btn

        # Divider + quick actions
        ctk.CTkFrame(self, height=1, fg_color=_BORDER).pack(
            fill="x", padx=16, pady=(12, 4))
        ctk.CTkLabel(self, text="QUICK ACTIONS",
                     font=("Segoe UI Variable", 9),
                     text_color=_IDLE_TEXT).pack(padx=20, anchor="w", pady=(0, 4))

        _quick = [
            ("📥", "Import Scores",   cb.get("on_import_scores")),
            ("📄", "Question Papers", cb.get("on_question_papers")),
        ]
        for icon, label, cmd in _quick:
            ctk.CTkButton(
                self,
                text=f"  {icon}  {label}",
                anchor="w", height=36,
                fg_color="transparent",
                hover_color=_HOVER,
                text_color=_IDLE_TEXT,
                font=("Segoe UI Variable", 12),
                corner_radius=10,
                command=cmd if cmd else lambda: None,
            ).pack(fill="x", padx=10, pady=2)

        # Divider + utilities
        ctk.CTkFrame(self, height=1, fg_color=_BORDER).pack(
            fill="x", padx=16, pady=(12, 4))
        ctk.CTkLabel(self, text="UTILITIES",
                     font=("Segoe UI Variable", 9),
                     text_color=_IDLE_TEXT).pack(padx=20, anchor="w", pady=(0, 4))

        ctk.CTkButton(
            self, text="  🌙  Dark / Light",
            anchor="w", height=36,
            fg_color="transparent", hover_color=_HOVER,
            text_color=_IDLE_TEXT, font=("Segoe UI Variable", 12),
            corner_radius=10,
            command=cb.get("on_toggle_theme", lambda: None),
        ).pack(fill="x", padx=10, pady=2)

    def set_active(self, key: str):
        if self._active:
            try:
                self._buttons[self._active].configure(
                    fg_color="transparent", text_color=_IDLE_TEXT)
            except Exception:
                pass
        self._active = key
        try:
            self._buttons[key].configure(
                fg_color=_ACTIVE_FG, text_color=_ACTIVE_TEXT)
        except Exception:
            pass

    def _click(self, key: str):
        self.set_active(key)
        self._on_nav(key)
