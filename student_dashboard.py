"""
student_dashboard.py
====================
App-like navigation shell for the student portal.

Layout
------
┌──────────────────────────────────────────────┐
│              OmniBar (top strip)             │
├───────────────┬──────────────────────────────┤
│  Sidebar      │  Main Content (ViewManager)  │
│  220px fixed  │  fills remaining space       │
└───────────────┴──────────────────────────────┘

Usage (called from main.py show_student_dashboard)
--------------------------------------------------
    from student_dashboard import build_student_dashboard
    build_student_dashboard(app, app.dashboard_frame, app.user_id, app)
"""
from __future__ import annotations
import customtkinter as ctk

# ── sys.path is already set by main.py ────────────────────────────────────────


def build(app):
    """Entry point called by routing.py."""
    build_student_dashboard(app, app.dashboard_frame, app.user_id, app)


def build_student_dashboard(app, container: ctk.CTkFrame,
                             student_id: int, root_window):
    """
    Build the full student dashboard inside *container*.

    Parameters
    ----------
    app          : App instance (for callbacks like logout, report card, etc.)
    container    : the dashboard_frame that was cleared before this call
    student_id   : logged-in student's DB id  (= app.user_id)
    root_window  : top-level window (= app)
    """
    import core.data_manager as dm
    from ui.sidebar      import Sidebar
    from ui.view_manager import ViewManager

    # ── Fetch student data once ───────────────────────────────────────────────
    student_data = dm.fetch_student_details(student_id) or {}
    student_name = student_data.get("name", "Student")
    role         = getattr(app, "role", "student")

    # ── Detect optional modules ───────────────────────────────────────────────
    try:
        from utils.student_success import compute_success_score  # noqa: F401
        SUCCESS_MODEL = True
    except ImportError:
        SUCCESS_MODEL = False

    # ── Callbacks dict (passed into views) ───────────────────────────────────
    def _open_report():
        from ui.ui_modules import LiveReportCardUI
        win = ctk.CTkToplevel(root_window)
        win.title("📋 Live Report Card")
        win.geometry("900x700")
        win.configure(fg_color=("#FAFAFA", "#09090B"))
        win.attributes("-topmost", True)
        win.update_idletasks()
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        win.geometry(f"+{(sw-900)//2}+{(sh-700)//2}")
        LiveReportCardUI(win, student_id, role,
                         student_id=student_id).create_ui()

    def _open_timetable():
        try:
            from ui.student_widgets import TimetableWidget
            TimetableWidget(root_window, student_id, student_name)
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Timetable", str(e))

    def _open_roadmap():
        try:
            from ui.enhancements import RoadmapPanel
            RoadmapPanel(root_window, mode="student", student_id=student_id)
        except Exception:
            pass

    def _open_content_library():
        try:
            from ui.student_widgets import ContentLibraryWidget
            ContentLibraryWidget(root_window, student_id, role=role)
        except Exception:
            pass

    def _open_digital_id():
        try:
            from ui.enhancements import DigitalIDPanel
            DigitalIDPanel(root_window, mode="student",
                           student_id=student_id, student_name=student_name)
        except Exception:
            pass

    def _open_peer_benchmark():
        try:
            from ui.enhancements import PeerBenchmarkPanel
            PeerBenchmarkPanel(root_window, mode="student",
                               student_id=student_id)
        except Exception:
            pass

    def _open_gamification():
        try:
            from ui.enhancements import GamificationPanel
            GamificationPanel(root_window, mode="student",
                               student_id=student_id,
                               student_name=student_name)
        except Exception:
            pass

    def _open_question_papers():
        try:
            import utils.question_paper_bank as qpb
            qpb.QuestionPaperBank(root_window, role=role, user_id=student_id)
        except Exception:
            pass

    def _open_assignment(a: dict):
        try:
            from ui.student_widgets import SubmissionBlade
            SubmissionBlade(root_window, a, student_id)
        except Exception:
            pass

    def _open_vault():
        try:
            from ui.enhancements import ResourceVaultPanel
            ResourceVaultPanel(root_window, mode="student",
                               student_id=student_id)
        except Exception:
            pass

    callbacks = {
        "on_open_assignment": _open_assignment,
        "on_open_doubts":     lambda: vm.show("academics"),
        "on_open_vault":      _open_vault,
        "on_open_attendance": lambda: vm.show("tasks"),
        "on_view_report":     _open_report,
        "on_timetable":       _open_timetable,
        "on_roadmap":         _open_roadmap,
        "on_content_library": _open_content_library,
        "on_digital_id":      _open_digital_id,
        "on_peer_benchmark":  _open_peer_benchmark,
        "on_gamification":    _open_gamification,
        "on_question_papers": _open_question_papers,
    }

    # ── Root frame ────────────────────────────────────────────────────────────
    root = ctk.CTkFrame(container, fg_color=("#FAFAFA", "#09090B"))
    root.pack(fill="both", expand=True)
    root.grid_columnconfigure(1, weight=1)
    root.grid_rowconfigure(1, weight=1)

    # ── OmniBar (top) ─────────────────────────────────────────────────────────
    try:
        from ui.omnibar import OmniBarWidget

        def _handle_omni(result: dict):
            rtype = result.get("type", "")
            if rtype == "open_blade":
                _open_assignment(result.get("student", {}))
            elif rtype == "nav":
                key = result.get("key", "")
                if key in ("tasks", "analytics", "academics", "tools", "dashboard"):
                    vm.show(key)
                    sidebar.set_active(key)

        omni_bar = ctk.CTkFrame(root, fg_color=("#FFFFFF", "#18181B"),
                                corner_radius=0, height=48,
                                border_width=1,
                                border_color=("#E4E4E7", "#27272A"))
        omni_bar.grid(row=0, column=0, columnspan=2, sticky="ew")
        omni_bar.grid_propagate(False)
        omni_bar.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(omni_bar,
                     text=f"👤  {student_name}",
                     font=("Segoe UI Variable", 13),
                     text_color=("#09090B", "#FAFAFA")).grid(
                     row=0, column=0, padx=16, pady=12, sticky="w")

        # Notification bell
        try:
            from ui.student_widgets import NotificationBell
            NotificationBell(omni_bar, student_id=student_id,
                             root_window=root_window).grid(
                             row=0, column=2, padx=(0, 4), pady=8)
        except Exception:
            pass

        ctk.CTkButton(
            omni_bar, text="🚪 Logout", command=app.logout_action,
            fg_color="transparent", border_width=1,
            border_color=("#DC2626", "#EF4444"),
            hover_color=("#FEF2F2", "#27272A"),
            text_color=("#DC2626", "#EF4444"),
            corner_radius=20, width=90, height=32,
        ).grid(row=0, column=3, padx=16, pady=8)

    except Exception:
        # OmniBar unavailable — minimal top bar
        top = ctk.CTkFrame(root, fg_color=("#FFFFFF", "#18181B"),
                           corner_radius=0, height=48)
        top.grid(row=0, column=0, columnspan=2, sticky="ew")
        top.grid_propagate(False)
        ctk.CTkLabel(top, text=f"👤  {student_name}",
                     font=("Segoe UI Variable", 13)).pack(
                     side="left", padx=16, pady=12)
        ctk.CTkButton(top, text="Logout", command=app.logout_action,
                      fg_color=("#DC2626", "#EF4444"),
                      corner_radius=20, width=80, height=32).pack(
                      side="right", padx=16, pady=8)

    # ── Sidebar ───────────────────────────────────────────────────────────────
    def _toggle_theme():
        if ctk.get_appearance_mode() == "Dark":
            ctk.set_appearance_mode("Light")
        else:
            ctk.set_appearance_mode("Dark")

    # ── Content area ──────────────────────────────────────────────────────────
    content = ctk.CTkFrame(root, fg_color=("#FAFAFA", "#09090B"),
                           corner_radius=0)
    content.grid(row=1, column=1, sticky="nsew")

    # ── ViewManager + lazy view registration ─────────────────────────────────
    vm = ViewManager(content)

    # ── Nav handler (defined before Sidebar so the lambda can close over it) ──
    def _nav(key: str):
        vm.show(key)
        sidebar.set_active(key)

    sidebar = Sidebar(root, on_nav=_nav,
                      student_name=student_name,
                      on_toggle_theme=_toggle_theme)
    sidebar.grid(row=1, column=0, sticky="nsew")
    sidebar.register_shortcuts(root_window)

    from ui.views.student.dashboard_view import DashboardView
    from ui.views.student.analytics_view import AnalyticsView
    from ui.views.student.academics_view import AcademicsView
    from ui.views.student.tasks_view     import TasksView
    from ui.views.student.tools_view     import ToolsView

    vm.register_lazy("dashboard",
        lambda: DashboardView(content, student_id,
                              callbacks=callbacks,
                              success_model=SUCCESS_MODEL))
    vm.register_lazy("analytics",
        lambda: AnalyticsView(content, student_id, callbacks=callbacks))
    vm.register_lazy("academics",
        lambda: AcademicsView(content, student_id))
    vm.register_lazy("tasks",
        lambda: TasksView(content, student_id))
    vm.register_lazy("tools",
        lambda: ToolsView(content, student_id,
                          callbacks=callbacks,
                          student_name=student_name,
                          role=role))

    # ── Status bar (bottom) ───────────────────────────────────────────────────
    try:
        from ui.student_widgets import LiveStatusBar
        LiveStatusBar(root, mode="student").grid(
            row=2, column=0, columnspan=2, sticky="ew")
    except Exception:
        pass

    # ── Boot to Dashboard ─────────────────────────────────────────────────────
    _nav("dashboard")
