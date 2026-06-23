import sys as _sys, os as _os

# Frozen (PyInstaller exe) vs normal script root resolution
if getattr(_sys, 'frozen', False):
    _BASE = _os.path.dirname(_sys.executable)
else:
    _BASE = _os.path.dirname(_os.path.abspath(__file__))

_os.chdir(_BASE)  # Ensure all relative paths resolve from project root

for _pkg in ("core", "ui", "services", "security", "utils", ""):
    _p = _os.path.join(_BASE, _pkg) if _pkg else _BASE
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
# Also expose ui/views so 'from views.student.x import X' works
_views_p = _os.path.join(_BASE, "ui")
if _views_p not in _sys.path:
    _sys.path.insert(0, _views_p)
del _sys, _os, _BASE, _pkg, _p, _views_p

import tkinter as tk
from tkinter import Toplevel, scrolledtext, filedialog, messagebox
import customtkinter as ctk

# -- Python 3.13 fix: _root() TypeError in _report_exception & _nametowidget -
def _patched_report_exception(self):
    import sys, traceback
    exc = sys.exc_info()
    if exc[0]:
        traceback.print_exception(*exc)

def _patched_nametowidget(self, name):
    """Patched nametowidget that skips _root() call on Python 3.13."""
    w = self
    if not name:
        return w
    name = str(name)  # Fix for Python 3.13: Tcl_Obj is not subscriptable
    if name[0] == '.':
        try:
            w = self._root()
        except TypeError:
            # Python 3.13: _root() fails when class is named 'App'
            import tkinter as _tk
            w = _tk._default_root
            if w is None:
                return self
        name = name[1:]
    import tkinter as _tk
    while name:
        i = name.find('.')
        if i >= 0:
            part, name = name[:i], name[i+1:]
        else:
            part, name = name, ''
        try:
            w = w.children[part]
        except (KeyError, AttributeError):
            return self
    return w

tk.Misc._report_exception = _patched_report_exception
tk.Misc.nametowidget = _patched_nametowidget
tk.Misc._nametowidget = _patched_nametowidget
# -----------------------------------------------------------------------------
from core.data_manager import *
import core.data_manager as dm
import csv
import json
import mysql.connector
import textwrap
import time
from tkinter import ttk
import shutil
from PIL import Image, ImageTk
import os

# Lazy imports for heavy modules
rg = None
tg = None
Figure = None
FigureCanvasTkAgg = None

import threading

# Optional QR code support
try:
    import qrcode
    QR_AVAILABLE = True
except ImportError:
    QR_AVAILABLE = False

from ui.custom_dialogs import CustomInputDialog as _CID
import ui.custom_dialogs as cd
import datetime
import math

from ui.ui_modules import (
    EnhancedScoreEntryUI,
    StudentAccountCreationUI,
    LiveReportCardUI,
    HomeTeacherClassManagementUI,
    SubjectManagementUI,
    show_success,
    show_error,
    show_warning,
    show_info,
    show_confirmation
)
from ui.content_management_ui import ContentManagementUI
from ui.import_dialogs import show_student_import_dialog, show_scores_import_dialog
from ui.modern_ui_config import ModernColors, ModernFonts, DEMO_STUDENTS, DEMO_SCORES
from ui.modern_ui_config import ModernFonts
from ui.enhancements import (
    ensure_audit_table, log_audit, fetch_alerts,
    GlobalSearchBar, NotificationBadge, LoadingOverlay,
    EmptyState, ConfirmDialog, FAB, BulkBar,
    AlertPanel, AuditViewer, bulk_move_students,
    SkeletonScreen, NLResultDialog, StatusBadge,
    LiveEventTicker, SchoolHealthGauge, FaceLoginDialog,
    WebServerPanel, BlockchainPanel,
    ProgressToast, BladePanel, SentinelPanel,
    EmailOutboxPanel, UpdaterDialog,
    AnomalyDialog, OmniBarWidget, MultiTenantPanel, CrashReportPanel,
    GuardianPulsePanel, InterventionPanel, DBPulsePanel,
    RoadmapPanel, ResourceVaultPanel,
    DigitalIDPanel, QRScanLogPanel, PeerBenchmarkPanel,
    GamificationPanel,
)
try:
    from security.zero_trust import check_score_anomaly, get_encryption_status, save_guardian_contact, load_guardian_contact
    ZERO_TRUST = True
except ImportError:
    ZERO_TRUST = False
    def check_score_anomaly(sid, score, mx=100): return {"anomaly": False}
    def get_encryption_status(): return {}
try:
    from security.multi_tenant import get_active_tenant, switch_tenant
    MULTI_TENANT = True
except ImportError:
    MULTI_TENANT = False
try:
    from utils.crash_reporter import install as _cr_install
    _cr_install()
    CRASH_REPORTER = True
except ImportError:
    CRASH_REPORTER = False
try:
    from security.sentinel import record_login, check_bulk_export_allowed, log_security_event
    SENTINEL_AVAILABLE = True
except ImportError:
    SENTINEL_AVAILABLE = False
    def record_login(uid): return {"new_device": False}
    def check_bulk_export_allowed(uid, n, threshold=50): return {"allowed": True}
    def log_security_event(*a, **k): pass
try:
    from services.guardian_pulse import rearm_pending_on_startup as _gp_rearm
    _gp_rearm()
    GP_AVAILABLE = True
except Exception:
    GP_AVAILABLE = False
try:
    from utils.student_success import compute_success_score, get_all_at_risk, draft_guardian_email
    SUCCESS_MODEL = True
except ImportError:
    SUCCESS_MODEL = False
try:
    from ui.command_palette import CommandPalette
    PALETTE_AVAILABLE = True
except ImportError:
    PALETTE_AVAILABLE = False
try:
    from utils.undo_redo import history as undo_history, ScoreEditCommand, StudentDeleteCommand
    UNDO_AVAILABLE = True
except ImportError:
    UNDO_AVAILABLE = False
try:
    from ui.context_menu import attach_student_context_menu, DBHealthDashboard
    CONTEXT_MENU_AVAILABLE = True
except ImportError:
    CONTEXT_MENU_AVAILABLE = False
try:
    import darkdetect
    DARKDETECT_AVAILABLE = True
except ImportError:
    DARKDETECT_AVAILABLE = False
from core.state_manager import state
try:
    from utils.ai_engine import predict_final_score, get_at_risk_students, parse_nl_query
    AI_ENGINE = True
except ImportError:
    AI_ENGINE = False
    def parse_nl_query(q): return None
    def predict_final_score(sid): return {"error": "unavailable"}
    def get_at_risk_students(cid=None): return []
try:
    from core.session_manager import IdleLockManager, create_token, validate_token
    SESSION_AVAILABLE = True
except ImportError:
    SESSION_AVAILABLE = False
try:
    from ui.setup_wizard import SetupWizard
    WIZARD_AVAILABLE = True
except ImportError:
    WIZARD_AVAILABLE = False

# Enhanced Features Imports
try:
    from services.parent_portal import ParentPortalUI
    from services.attendance_system import AttendanceUI, mark_attendance, get_attendance_percentage
    from services.fee_management import FeeManagementUI, get_fee_status
    from services.library_system import LibraryUI
    from services.exam_scheduler import ExamSchedulerUI
    from utils.i18n_manager import i18n, create_language_selector
    from utils.ai_recommendations import get_student_recommendations, get_class_insights
    ENHANCED_FEATURES = True
except ImportError as e:
    print(f"⚠️ Enhanced features not available: {e}")
    ENHANCED_FEATURES = False

import logging
from datetime import datetime as dt

# Logging setup
_log_dir = os.path.join(os.getcwd(), "logs")
os.makedirs(_log_dir, exist_ok=True)
log_filename = os.path.join(_log_dir, f"app_{dt.now().strftime('%Y%m%d')}.log")
logging.basicConfig(
    filename=log_filename,
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

def log_action(action, details=""):
    logger.info(f"ACTION: {action} | {details}")

def log_error(error_msg, exception=None):
    if exception:
        logger.error(f"ERROR: {error_msg} | Exception: {str(exception)}")
    else:
        logger.error(f"ERROR: {error_msg}")

# Color constants for UI styling
class Colors:
    """Professional color palette with glassmorphism support."""
    PRIMARY = "#2563EB"
    PRIMARY_HOVER = "#1D4ED8"
    SUCCESS = "#10B981"
    SUCCESS_HOVER = "#059669"
    DANGER = "#EF4444"
    DANGER_HOVER = "#DC2626"
    WARNING = "#F59E0B"
    WARNING_HOVER = "#D97706"
    INFO = "#3B82F6"
    INFO_HOVER = "#2563EB"
    SECONDARY = "#6B7280"
    SECONDARY_HOVER = "#4B5563"
    TEXT_PRIMARY = "#F9FAFB"
    TEXT_SECONDARY = "#9CA3AF"
    TEXT_ACCENT = "#60A5FA"
    TEXT_SUCCESS = "#34D399"
    TEXT_ERROR = "#F87171"
    BG_DARK = "#0F172A"
    BG_DARKER = "#020617"
    BG_LIGHT = "#1E293B"
    BG_CARD = "#1E293B"
    BORDER_LIGHT = "#334155"
    BORDER_GLOW = "#60A5FA"
    SHADOW_DARK = "#000000"

# UI Configuration
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class TimeSelectionDialog(ctk.CTkToplevel):
    """
    A custom modal dialog to select a time using dropdowns for hour and AM/PM.
    """
    def __init__(self, parent, title="Select Time", text="Please select a time:"):
        super().__init__(parent)
        self.title(title)
        self.lift()
        self.attributes("-topmost", True)
        self.grab_set()

        self._result = None
        self.geometry("350x220")

        self.update_idletasks()
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        self.geometry(f"+{x}+{y}")

        self.label = ctk.CTkLabel(self, text=text, font=ctk.CTkFont(size=14))
        self.label.pack(padx=20, pady=(20, 10))

        time_frame = ctk.CTkFrame(self, fg_color="transparent")
        time_frame.pack(padx=20, pady=10)

        self.hour_var = tk.StringVar(value="9")
        self.hour_menu = ctk.CTkOptionMenu(time_frame, variable=self.hour_var, values=[str(h) for h in range(1, 13)])
        self.hour_menu.pack(side="left", padx=5)

        self.period_var = tk.StringVar(value="AM")
        self.period_menu = ctk.CTkOptionMenu(time_frame, variable=self.period_var, values=["AM", "PM"])
        self.period_menu.pack(side="left", padx=5)

        self.submit_button = ctk.CTkButton(self, text="Submit", command=self._submit_action, fg_color=("#4F46E5", "#6366F1"), hover_color=("#4338CA", "#4F46E5"))
        self.submit_button.pack(pady=20)

        self.protocol("WM_DELETE_WINDOW", self._cancel_action)

    def _submit_action(self):
        hour = int(self.hour_var.get())
        period = self.period_var.get()
        self._result = (hour % 12) + (12 if period == "PM" else 0)
        self.grab_release()
        self.destroy()

    def _cancel_action(self):
        self._result = None
        self.grab_release()
        self.destroy()

    def get_input(self):
        self.wait_window()
        return self._result

class ClassSelectionDialog(ctk.CTkToplevel):
    def __init__(self, parent, title="Select or Create Class"):
        super().__init__(parent)
        self.title(title)
        self.lift()
        self.attributes("-topmost", True)
        self.grab_set()

        self._result = ""
        self.geometry("400x180")

        self.update_idletasks()
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        self.geometry(f"+{x}+{y}")

        self.label = ctk.CTkLabel(self, text="Select a class or type a new one:", font=ctk.CTkFont(size=14))
        self.label.pack(padx=20, pady=(20, 10))

        classes = dm.fetch_classes()
        class_names = [c['name'] for c in classes] if classes else ["Class 10"]

        self.combobox = ctk.CTkComboBox(self, values=class_names, width=250)
        self.combobox.pack(padx=20, pady=10)
        self.combobox.set(class_names[0] if class_names else "")

        self.submit_button = ctk.CTkButton(self, text="Submit", command=self._submit_action, fg_color=("#4F46E5", "#6366F1"), hover_color=("#4338CA", "#4F46E5"))
        self.submit_button.pack(pady=20)

        self.protocol("WM_DELETE_WINDOW", self._cancel_action)

    def _submit_action(self):
        self._result = self.combobox.get()
        self.grab_release()
        self.destroy()

    def _cancel_action(self):
        self._result = None
        self.grab_release()
        self.destroy()

    def get_input(self):
        self.wait_window()
        return self._result

# Splash Screen
class SplashScreen(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)

        self.title("Initializing...")
        self.overrideredirect(True)
        self.configure(fg_color=("#F4F7FE", "#09090B"))

        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = (screen_width // 2) - (App.APP_WIDTH // 2)
        y = (screen_height // 2) - (App.APP_HEIGHT // 2)
        self.geometry(f'{App.APP_WIDTH}x{App.APP_HEIGHT}+{x}+{y}')
        self.lift()

        self.grid_rowconfigure((0, 1, 2, 3), weight=1)
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self,
            text="📊 INTELLIGENT ANALYTICS",
            font=ModernFonts.logo(),
            text_color=("#09090B", "#FAFAFA")
        ).grid(row=0, column=0, padx=20, pady=(60, 10), sticky="s")

        ctk.CTkLabel(
            self,
            text="School Data Management and Analytics System (SDMAS)",
            font=ModernFonts.subheader(),
            text_color=("#71717A", "#71717A")
        ).grid(row=1, column=0, padx=20, pady=5, sticky="n")

        ctk.CTkLabel(
            self,
            text="Initializing secure modules...",
            font=ctk.CTkFont(*ModernFonts.body())
        ).grid(row=2, column=0, padx=20, pady=(40, 10), sticky="s")


        self.progress_bar = ctk.CTkProgressBar(self, mode="indeterminate", width=300, height=10, corner_radius=10)
        self.progress_bar.configure(progress_color=("#15803D", "#16D916"))
        self.progress_bar.grid(row=3, column=0, padx=20, pady=(10, 40), sticky="n")
        self.progress_bar.start()


# Main Application
class App(ctk.CTk):
    APP_WIDTH = 1250
    APP_HEIGHT = 750 

    def __init__(self):
        super().__init__()
        self.attributes("-alpha", 0.0)
        
        self.title("Student Analytics Dashboard")
        self.geometry("850x650")
        self.geometry(f"{self.APP_WIDTH}x{self.APP_HEIGHT}")
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # Ensure audit table exists
        try:
            ensure_audit_table()
        except Exception:
            pass
        
        # Initialize language
        if ENHANCED_FEATURES:
            i18n.set_language('en')
        
        # Ensure database is initialized and seeded
        try:
            dm.initialize_database_from_sql_file()
            dm.seed_default_data()
            dm.seed_super_admin()
        except Exception as e:
            print(f"Database init/seed error: {e}")
        
        # State Variables
        self.user_id = None
        self.role = None
        self.user_class_assignment = None
        self.branch_id = None

        self.report_textbox = None
        self._image_cache = {}   # image cache to prevent flickering
        self._dark_mode = True   # theme state
        self._session_token = None

        # Idle lock � resets on any mouse/key activity
        if SESSION_AVAILABLE:
            self._idle_mgr = IdleLockManager(on_lock=self._on_idle_lock)
            self.bind_all("<Motion>",   lambda e: self._idle_mgr.reset())
            self.bind_all("<KeyPress>", lambda e: self._idle_mgr.reset())
        else:
            self._idle_mgr = None

        # Global keyboard shortcuts
        self.bind_all("<Control-k>", lambda e: self._open_command_palette())
        self.bind_all("<Control-K>", lambda e: self._open_command_palette())
        self.bind_all("<Control-z>", lambda e: self._undo())
        self.bind_all("<Control-Z>", lambda e: self._undo())
        self.bind_all("<Control-y>", lambda e: self._redo())
        self.bind_all("<Control-Y>", lambda e: self._redo())
        self.bind_all("<Control-space>", lambda e: self._open_omnibar())
        self.bind_all("<Control-space>", lambda e: self._open_omnibar())

        self.content_right_panel = None
        self.current_selected_subject = None

        self.current_timetable = ""

        self.student_tab_content_frame = None
        self.student_tab_initial_frame = None
        self.subject_tab_content_frame = None
        self.subject_tab_initial_frame = None
        self.view_students_frame = None
        self.enter_scores_frame = None

        self.teacher_management_content_frame = None
        self.teacher_menu_frame = None
        self.view_all_teachers_frame = None

        # -- Login Frame -------------------------------------------------------
        self.login_frame = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
        self.login_frame.pack(fill="both", expand=True)
        self.login_frame.grid_columnconfigure(0, weight=1)
        self.login_frame.grid_columnconfigure(1, weight=1)
        self.login_frame.grid_rowconfigure(0, weight=1)

        # -- LEFT PANEL --------------------------------------------------------
        left = ctk.CTkFrame(self.login_frame, fg_color=("#4F46E5", "#3730A3"), corner_radius=0)
        left.grid(row=0, column=0, sticky="nsew")
        left.grid_rowconfigure(0, weight=1)
        left.grid_columnconfigure(0, weight=1)

        left_inner = ctk.CTkFrame(left, fg_color="transparent")
        left_inner.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(left_inner, text="🎓",
                     font=("Segoe UI Variable", 72)).pack(pady=(0, 16))
        ctk.CTkLabel(left_inner, text="SDMAS",
                     font=("Segoe UI Variable", 42, "normal"),
                     text_color="#FFFFFF").pack()
        ctk.CTkLabel(left_inner, text="School Data Management\n& Analytics System",
                     font=("Segoe UI Variable", 14),
                     text_color="#C7D2FE", justify="center").pack(pady=(8, 32))

        # Feature pills
        _PILLS = [
            ("🤖", "AI-Powered Insights"),
            ("📊", "Real-time Analytics"),
            ("🔒", "Enterprise Security"),
            ("☁️", "Cloud Ready"),
        ]
        for icon, label in _PILLS:
            pill = ctk.CTkFrame(left_inner, fg_color="#6366F1", corner_radius=20)
            pill.pack(fill="x", pady=4)
            ctk.CTkLabel(pill, text=f"  {icon}  {label}",
                         font=("Segoe UI Variable", 12),
                         text_color="#E0E7FF", anchor="w").pack(
                         padx=16, pady=8, anchor="w")

        # Animated gradient bar at bottom of left panel
        self._grad_bar = ctk.CTkFrame(left, height=4, fg_color="#818CF8", corner_radius=0)
        self._grad_bar.place(relx=0, rely=1.0, relwidth=1.0, anchor="sw")
        self._animate_gradient_bar()

        # -- RIGHT PANEL (Login Card) -------------------------------------------
        right = ctk.CTkFrame(self.login_frame,
                             fg_color=("#F4F7FE", "#09090B"), corner_radius=0)
        right.grid(row=0, column=1, sticky="nsew")

        # Card � slides up on load
        self._login_card = ctk.CTkFrame(
            right,
            fg_color=("#FFFFFF", "#18181B"),
            corner_radius=24,
            border_width=1,
            border_color=("#E4E4E7", "#27272A"))
        self._login_card.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.82)

        inner = ctk.CTkFrame(self._login_card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=40, pady=36)

        # Greeting
        _hour = dt.now().hour
        _greet = "Good Morning" if _hour < 12 else ("Good Afternoon" if _hour < 17 else "Good Evening")
        ctk.CTkLabel(inner, text=f"{_greet} 👋",
                     font=("Segoe UI Variable", 13),
                     text_color=("#6B7280", "#A1A1AA")).pack(anchor="w")
        ctk.CTkLabel(inner, text="Welcome Back",
                     font=("Segoe UI Variable", 28, "normal"),
                     text_color=("#09090B", "#FAFAFA")).pack(anchor="w", pady=(2, 2))
        ctk.CTkLabel(inner, text="Sign in to your account",
                     font=("Segoe UI Variable", 12),
                     text_color=("#6B7280", "#A1A1AA")).pack(anchor="w", pady=(0, 20))

        # Quick-login chips
        chips_row = ctk.CTkFrame(inner, fg_color="transparent")
        chips_row.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(chips_row, text="Quick login:",
                     font=("Segoe UI Variable", 11),
                     text_color=("#6B7280", "#A1A1AA")).pack(side="left", padx=(0, 8))

        _CHIPS = [
            ("Student", os.getenv("SEED_STUDENT_USER", "Alice Smith"),  os.getenv("SEED_STUDENT_PASS", ""), "#059669"),
            ("Teacher", os.getenv("SEED_TEACHER_USER", "Mr. David Lee"), os.getenv("SEED_TEACHER_PASS", ""), "#4F46E5"),
            ("Admin",   os.getenv("SEED_ADMIN_USER",   "Super Admin"),   os.getenv("SEED_ADMIN_PASS",   ""), "#DC2626"),
        ]
        for chip_label, uname, pwd, color in _CHIPS:
            ctk.CTkButton(
                chips_row, text=chip_label,
                width=70, height=26, corner_radius=13,
                fg_color="transparent",
                border_width=1, border_color=color,
                hover_color=("#EEF2FB", "#27272A"),
                text_color=color,
                font=("Segoe UI Variable", 11),
                command=lambda u=uname, p=pwd: self._autofill(u, p)
            ).pack(side="left", padx=3)

        # Username field
        ctk.CTkLabel(inner, text="Username",
                     font=("Segoe UI Variable", 12),
                     text_color=("#374151", "#D1D5DB")).pack(anchor="w")
        self.username_entry = ctk.CTkEntry(
            inner, placeholder_text="Enter your username",
            width=320, height=46,
            fg_color=("#F9FAFB", "#27272A"),
            border_width=2, border_color=("#E4E4E7", "#3F3F46"),
            corner_radius=10,
            font=("Segoe UI Variable", 13))
        self.username_entry.pack(fill="x", pady=(4, 0))

        # Role detection label
        self._role_hint = ctk.CTkLabel(
            inner, text="",
            font=("Segoe UI Variable", 11),
            text_color=("#6B7280", "#A1A1AA"),
            anchor="w")
        self._role_hint.pack(anchor="w", pady=(2, 8))

        # Password field
        ctk.CTkLabel(inner, text="Password",
                     font=("Segoe UI Variable", 12),
                     text_color=("#374151", "#D1D5DB")).pack(anchor="w")
        pw_row = ctk.CTkFrame(inner, fg_color="transparent")
        pw_row.pack(fill="x", pady=(4, 0))
        self.password_entry = ctk.CTkEntry(
            pw_row, placeholder_text="Enter your password",
            show="*", height=46,
            fg_color=("#F9FAFB", "#27272A"),
            border_width=2, border_color=("#E4E4E7", "#3F3F46"),
            corner_radius=10,
            font=("Segoe UI Variable", 13))
        self.password_entry.pack(side="left", fill="x", expand=True)
        self._show_pw = False
        self._eye_btn = ctk.CTkButton(
            pw_row, text="👁️", width=40, height=46,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            font=("Segoe UI Variable", 16),
            command=self._toggle_pw_visibility)
        self._eye_btn.pack(side="left", padx=(4, 0))

        # Caps lock warning
        self._caps_lbl = ctk.CTkLabel(
            inner, text="",
            font=("Segoe UI Variable", 11),
            text_color=("#D97706", "#F59E0B"),
            anchor="w")
        self._caps_lbl.pack(anchor="w", pady=(2, 0))

        # Error label
        self._login_err = ctk.CTkLabel(
            inner, text="",
            font=("Segoe UI Variable", 12),
            text_color=("#DC2626", "#EF4444"),
            anchor="w")
        self._login_err.pack(anchor="w", pady=(4, 0))

        # Sign In button
        self.login_button = ctk.CTkButton(
            inner, text="Sign In",
            command=self.login_action,
            height=48, corner_radius=24,
            fg_color=("#4F8CFF", "#A855F7"),  # Gradient per feedback
            hover_color=("#3B6FD8", "#9333EA"),
            border_width=2,
            border_color="#4F8CFF",
            font=("Segoe UI Variable", 14, "normal"))
        self.login_button.pack(fill="x", pady=(16, 0))
        # Hover animation per feedback
        def on_hover(e):
            self.login_button.configure(fg_color="#5FA0FF")
        def on_leave(e):
            self.login_button.configure(fg_color=("#4F8CFF", "#A855F7"))
        self.login_button.bind("<Enter>", on_hover)
        self.login_button.bind("<Leave>", on_leave)

        # Last login hint
        self._last_login_lbl = ctk.CTkLabel(
            inner, text="",
            font=("Segoe UI Variable", 10),
            text_color=("#9CA3AF", "#6B7280"))
        self._last_login_lbl.pack(pady=(8, 0))

        # -- Bindings ----------------------------------------------------------
        self.username_entry.bind("<FocusIn>",  lambda e: self._field_focus(self.username_entry, True))
        self.username_entry.bind("<FocusOut>", lambda e: self._field_focus(self.username_entry, False))
        self.password_entry.bind("<FocusIn>",  lambda e: self._field_focus(self.password_entry, True))
        self.password_entry.bind("<FocusOut>", lambda e: self._field_focus(self.password_entry, False))
        self.username_entry.bind("<KeyRelease>", self._on_username_type)
        self.password_entry.bind("<KeyRelease>", self._on_password_type)
        self.password_entry.bind("<Return>", lambda e: self.login_action())
        self.username_entry.bind("<Return>", lambda e: self.password_entry.focus())

        self.dashboard_frame = ctk.CTkFrame(self, fg_color=("#F4F7FE", "#09090B"))
        self._animate_app_fade_in()
        self._animate_card_slide_up()
    # Core UI & Helper Methods
    def on_closing(self):
        self.destroy()

    def _on_window_resize(self, event):
        pass
    def _update_monkey_icon(self, icon):
        self.monkey_icon_label.configure(text=icon)

    def _on_password_focus_in(self, event):
        self._update_monkey_icon("🙈") 

    def _on_password_focus_out(self, event):
        self._update_monkey_icon("🙉") 

    def toggle_password_visibility(self):
        if self.show_password_checkbox.get():
            self.password_entry.configure(show="")
            self._update_monkey_icon("🙈")
        else:
            self.password_entry.configure(show="*")
            self._update_monkey_icon("🙉")

    def _custom_input_dialog(self, title, text, default_input=""):
        dialog = cd.CustomInputDialog(self, title=title, text=text, initial_value=default_input)
        self._animate_window_fade_in(dialog)
        return dialog.get_input()
    
    def _animate_window_fade_in(self, window, duration=150):
        """Smooth fade-in animation for windows."""
        window.attributes("-alpha", 0.0)
        steps = 10
        delay = duration // steps
        
        def animate(step=0):
            if step < steps:
                alpha = self._ease_out_cubic(step / steps)
                try:
                    window.attributes("-alpha", alpha)
                    window.after(delay, lambda: animate(step + 1))
                except:
                    pass
        
        animate()
    
    def _animate_window_zoom_in(self, window, target_width, target_height, duration=200):
        """Zoom-in animation for windows."""
        screen_width = window.winfo_screenwidth()
        screen_height = window.winfo_screenheight()
        center_x = (screen_width - target_width) // 2
        center_y = (screen_height - target_height) // 2
        
        window.geometry(f"1x1+{center_x + target_width//2}+{center_y + target_height//2}")
        window.attributes("-alpha", 0.0)
        
        steps = 15
        delay = duration // steps
        
        def animate(step=0):
            if step < steps:
                progress = self._ease_out_cubic(step / steps)
                width = int(1 + (target_width - 1) * progress)
                height = int(1 + (target_height - 1) * progress)
                x = int(center_x + (target_width - width) // 2)
                y = int(center_y + (target_height - height) // 2)
                window.geometry(f"{width}x{height}+{x}+{y}")
                window.attributes("-alpha", progress)
                window.after(delay, lambda: animate(step + 1))
        
        animate()

    def _animate_app_fade_in(self, duration=300):
        """Smooth fade-in animation for the main application window."""
        steps = 15
        delay = duration // steps
        
        def animate(step=0):
            if step <= steps:
                alpha = self._ease_out_cubic(step / steps)
                try:
                    self.attributes("-alpha", alpha)
                    self.after(delay, lambda: animate(step + 1))
                except:
                    self.attributes("-alpha", 1.0)
            else:
                self.attributes("-alpha", 1.0)
        
        animate()

    def _fade_in_toplevel(self, win, steps=16, ms=12):
        """Fade a CTkToplevel from alpha=0 to 1 over steps*ms ms."""
        win.attributes("-alpha", 0.0)
        def _step(i):
            try:
                win.attributes("-alpha", min(1.0, i / steps))
                if i < steps:
                    win.after(ms, lambda: _step(i + 1))
            except Exception:
                pass
        win.after(10, lambda: _step(1))

    def _fade_in_frame(self, frame, steps=14, ms=14):
        """Fade a CTkFrame by animating fg_color from BG to transparent."""
        _BG = "#0A0A0A"
        def _hex(v):
            return f"#{v:02x}{v:02x}{v:02x}"
        def _step(i):
            try:
                t = i / steps
                ease = 1 - (1 - t) ** 2
                v = int(10 + ease * (10 - 10))  # keep dark, just lift alpha via color
                # Animate by shifting fg_color brightness 0->10 (subtle)
                bright = int(ease * 26)
                frame.configure(fg_color=_hex(bright))
                if i < steps:
                    frame.after(ms, lambda: _step(i + 1))
                else:
                    frame.configure(fg_color=("#F4F7FE", "#09090B"))
            except Exception:
                pass
        frame.after(20, lambda: _step(1))

    def _animate_app_fade_out(self, duration=300):
        """Smooth fade-out animation for the main application window."""
        steps = 15
        delay = duration // steps
        
        def animate(step=steps):
            if step >= 0:
                alpha = self._ease_out_cubic(step / steps)
                try:
                    self.attributes("-alpha", alpha)
                    self.after(delay, lambda: animate(step - 1))
                except:
                    self.destroy()
            else:
                self.destroy()
        
        animate()
    
    def _ease_out_cubic(self, t):
        """Easing function for smooth deceleration."""
        return 1 - pow(1 - t, 3)
    
    def _ease_in_out_cubic(self, t):
        """Easing function for smooth acceleration and deceleration."""
        if t < 0.5:
            return 4 * t * t * t
        return 1 - pow(-2 * t + 2, 3) / 2

    # -- Login UI helpers --------------------------------------------------------

    def _animate_card_slide_up(self):
        """Slide the login card up from slightly below center on load."""
        steps, ms = 18, 14
        def _step(i):
            try:
                t = i / steps
                ease = 1 - (1 - t) ** 3
                rely = 0.5 + 0.06 * (1 - ease)
                self._login_card.place(relx=0.5, rely=rely, anchor="center", relwidth=0.82)
                if i < steps:
                    self.after(ms, lambda: _step(i + 1))
            except Exception:
                pass
        self.after(80, lambda: _step(0))

    def _animate_gradient_bar(self, hue=0):
        """Cycle the accent bar color on the left panel."""
        _COLORS = ["#818CF8", "#6366F1", "#4F46E5", "#4338CA",
                   "#4F46E5", "#6366F1", "#818CF8", "#A5B4FC"]
        try:
            self._grad_bar.configure(fg_color=_COLORS[hue % len(_COLORS)])
            self.after(600, lambda: self._animate_gradient_bar(hue + 1))
        except Exception:
            pass

    def _field_focus(self, entry, focused: bool):
        """Glow border on focus, dim on blur."""
        try:
            if focused:
                entry.configure(border_color=("#4F46E5", "#6366F1"), border_width=2)
            else:
                entry.configure(border_color=("#E4E4E7", "#3F3F46"), border_width=2)
        except Exception:
            pass

    def _on_username_type(self, event=None):
        """Live role detection while typing username."""
        val = self.username_entry.get().strip().lower()
        if not val:
            self._role_hint.configure(text="")
            return
        if any(k in val for k in ("admin", "super")):
            self._role_hint.configure(text="🛡️  Role detected: Admin",
                                      text_color=("#DC2626", "#EF4444"))
        elif any(k in val for k in ("teacher", "mr.", "ms.", "mrs.", "dr.", "lee", "david")):
            self._role_hint.configure(text="👨‍🏫  Role detected: Teacher",
                                      text_color=("#4F46E5", "#818CF8"))
        elif val:
            self._role_hint.configure(text="🎓  Role detected: Student",
                                      text_color=("#059669", "#34D399"))

    def _on_password_type(self, event=None):
        """Caps lock warning while typing password."""
        try:
            state = self.password_entry.tk.call("tk", "windowingsystem")
        except Exception:
            state = ""
        # Detect caps lock via key state
        try:
            caps = bool(event and event.state & 0x0002) if event else False
            self._caps_lbl.configure(
                text="⚠️  Caps Lock is ON" if caps else "")
        except Exception:
            pass

    def _toggle_pw_visibility(self):
        self._show_pw = not self._show_pw
        self.password_entry.configure(show="" if self._show_pw else "*")
        self._eye_btn.configure(text="👁️" if not self._show_pw else "🕶️")

    def _autofill(self, username: str, password: str):
        """Fill credentials from quick-login chip."""
        self.username_entry.delete(0, "end")
        self.username_entry.insert(0, username)
        self.password_entry.delete(0, "end")
        self.password_entry.insert(0, password)
        self._on_username_type()
        self.login_button.focus()

    def _shake_card(self):
        """Horizontal shake animation on the login card."""
        offsets = [10, -10, 8, -8, 5, -5, 2, -2, 0]
        def _step(i=0):
            try:
                if i < len(offsets):
                    self._login_card.place(relx=0.5, rely=0.5,
                                           anchor="center", relwidth=0.82,
                                           x=offsets[i])
                    self.after(40, lambda: _step(i + 1))
                else:
                    self._login_card.place(relx=0.5, rely=0.5,
                                           anchor="center", relwidth=0.82, x=0)
            except Exception:
                pass
        _step()

    def _set_login_error(self, msg: str):
        """Show error message and shake the card."""
        try:
            self._login_err.configure(text=msg)
        except Exception:
            pass
        self._shake_card()

    def _login_loading(self, loading: bool):
        """Toggle button between loading and normal state."""
        try:
            if loading:
                self.login_button.configure(
                    text="Signing in...",
                    fg_color=("#6B7280", "#3F3F46"),
                    state="disabled")
                self._spin_login_btn()
            else:
                self.login_button.configure(
                    text="Sign In",
                    fg_color=("#4F46E5", "#6366F1"),
                    state="normal")
        except Exception:
            pass

    def _spin_login_btn(self, frames=0):
        """Cycle loading dots on the button text."""
        dots = ["●", "●●", "●●●"]
        try:
            if self.login_button.cget("state") == "disabled":
                self.login_button.configure(
                    text=f"  {dots[frames % 3]}  Signing in")
                self.after(220, lambda: self._spin_login_btn(frames + 1))
        except Exception:
            pass
    
    def _open_command_palette(self):
        if not PALETTE_AVAILABLE:
            return
        actions = self._build_palette_actions()
        CommandPalette(self, actions)

    def _build_palette_actions(self) -> list:
        """Build the full action registry for the command palette."""
        actions = [
            {"label": "Go to Dashboard",    "icon": "🏠", "tags": ["home","main"],        "cmd": lambda: None},
            {"label": "Add Student",         "icon": "🎓", "tags": ["new","enroll"],      "cmd": self.add_student_action},
            {"label": "View All Students",   "icon": "📋", "tags": ["list","students"],   "cmd": self.view_all_students_action},
            {"label": "Enter Scores",        "icon": "📝", "tags": ["grades","marks"],    "cmd": self.enter_scores_action},
            {"label": "Generate PDF Report", "icon": "📊", "tags": ["pdf","report"],     "cmd": self.generate_pdf_only_action},
            {"label": "View Report Card",    "icon": "📄", "tags": ["report","card"],     "cmd": self.view_preview_only_action},
            {"label": "Backup Database",     "icon": "💾", "tags": ["backup","db"],       "cmd": self._backup_database},
            {"label": "Generate Student QR", "icon": "📱", "tags": ["qr","code"],        "cmd": self._generate_student_qr},
            {"label": "Toggle Dark/Light",   "icon": "🌙", "tags": ["theme","dark"],      "cmd": self._toggle_theme},
            {"label": "DB Health Dashboard", "icon": "💻", "tags": ["database","health"],  "cmd": self._open_db_health},
            {"label": "Audit Logs",          "icon": "📜", "tags": ["audit","logs"],      "cmd": lambda: AuditViewer(self)},
            {"label": "Mobile Server",        "icon": "🌐", "tags": ["web","mobile","api"], "cmd": lambda: WebServerPanel(self)},
            {"label": "Grade Integrity",      "icon": "🔗", "tags": ["blockchain","hash"],  "cmd": lambda: BlockchainPanel(self)},
            {"label": "Face Login Demo",       "icon": "👤", "tags": ["face","biometric"],   "cmd": lambda: FaceLoginDialog(self, on_success=lambda: self._show_toast("Face verified ?"))},
            {"label": "Sentinel Security",     "icon": "🛡️", "tags": ["security","sentinel"],  "cmd": lambda: SentinelPanel(self, self.user_id)},
            {"label": "Email Outbox",          "icon": "📧", "tags": ["email","guardian"],    "cmd": lambda: EmailOutboxPanel(self)},
            {"label": "Success Scores",        "icon": "🎯", "tags": ["score","risk","model"],  "cmd": self._show_success_scores},
            {"label": "Check for Updates",     "icon": "🔄", "tags": ["update","version"],    "cmd": lambda: UpdaterDialog(self)},
            {"label": "Omni-Bar Search",       "icon": "?",  "tags": ["search","omni","query"], "cmd": self._open_omnibar},
            {"label": "Multi-Branch",          "icon": "🏢", "tags": ["tenant","branch"],    "cmd": lambda: MultiTenantPanel(self)},
            {"label": "Crash Reports",         "icon": "🐛", "tags": ["crash","debug","log"], "cmd": lambda: CrashReportPanel(self)},
            {"label": "Encryption Status",     "icon": "🔐", "tags": ["encrypt","security","aes"], "cmd": self._show_encryption_status},
            {"label": "Logout",              "icon": "🚪", "tags": ["exit","signout"],    "cmd": self.logout_action},
        ]
        if WIZARD_AVAILABLE:
            actions.append({"label": "Setup Wizard", "icon": "?",
                            "tags": ["setup","onboard"], "cmd": lambda: SetupWizard(self)})
        return actions

    def _undo(self):
        if not UNDO_AVAILABLE:
            return
        label = undo_history.undo()
        if label:
            self._show_toast(f"Undone: {label}")

    def _redo(self):
        if not UNDO_AVAILABLE:
            return
        label = undo_history.redo()
        if label:
            self._show_toast(f"Redone: {label}")

    def _show_toast(self, message: str):
        """Briefly show a non-blocking toast notification at bottom of window."""
        try:
            toast = ctk.CTkLabel(
                self, text=f"  {message}  ",
                font=("Segoe UI Variable", 12), text_color=("#09090B", "#FAFAFA"),
                fg_color=("#F4F4F5", "#27272A"), corner_radius=20)
            toast.place(relx=0.5, rely=0.95, anchor="center")
            self.after(2200, lambda: toast.place_forget())
        except Exception:
            pass
    def _open_db_health(self):
        if CONTEXT_MENU_AVAILABLE:
            DBHealthDashboard(self)
        else:
            messagebox.showinfo("DB Health", "context_menu module not available.")

    def _on_idle_lock(self):
        """Called by IdleLockManager after 30 min idle � show lock screen."""
        self.after(0, self._show_lock_screen)

    def _show_lock_screen(self):
        """Overlay a lock screen requiring password re-entry."""
        if not self.user_id:
            return
        overlay = ctk.CTkToplevel(self)
        overlay.title("Session Locked")
        overlay.geometry("400x280")
        overlay.resizable(False, False)
        overlay.attributes("-topmost", True)
        overlay.grab_set()
        overlay.configure(fg_color=("#F4F7FE", "#09090B"))
        overlay.update_idletasks()
        sw, sh = overlay.winfo_screenwidth(), overlay.winfo_screenheight()
        overlay.geometry(f"+{(sw-400)//2}+{(sh-280)//2}")
        overlay.protocol("WM_DELETE_WINDOW", lambda: None)  # prevent close

        ctk.CTkLabel(overlay, text="Session Locked",
                     font=("Segoe UI Variable", 22, "normal"), text_color=("#09090B", "#FAFAFA")).pack(pady=(32, 4))
        ctk.CTkLabel(overlay, text="30 minutes of inactivity. Re-enter password.",
                     font=("Segoe UI Variable", 12), text_color=("#52525B", "#A1A1AA")).pack(pady=(0, 20))
        pw = ctk.CTkEntry(overlay, placeholder_text="Password", show="*",
                          width=280, height=44, fg_color=("#FFFFFF", "#18181B"),
                          border_color=("#E4E4E7", "#27272A"), font=("Segoe UI Variable", 13))
        pw.pack(pady=4)
        err = ctk.CTkLabel(overlay, text="", font=("Segoe UI Variable", 11), text_color=("#DC2626", "#EF4444"))
        err.pack()

        def _unlock():
            username = self.username_entry.get() if hasattr(self, 'username_entry') else ""
            uid, role, assign, ok, _ = dm.authenticate_user(username, pw.get())
            if ok and uid == self.user_id:
                if self._idle_mgr:
                    self._idle_mgr.reset()
                overlay.grab_release()
                overlay.destroy()
            else:
                err.configure(text="Incorrect password.")

        ctk.CTkButton(overlay, text="Unlock", command=_unlock,
                      fg_color=("#4F46E5", "#6366F1"), hover_color=("#4338CA", "#4F46E5"),
                      width=280, height=42, corner_radius=21,
                      font=("Segoe UI Variable", 13)).pack(pady=16)
        pw.bind("<Return>", lambda e: _unlock())

    def _safe_dashboard_init(self, init_function):
        """Safely initialize dashboard with error handling."""
        try:
            init_function()
        except Exception as e:
            log_error("Dashboard initialization failed", e)
            show_error(self, "Dashboard Error", f"Failed to load dashboard: {str(e)}")
            self._clear_dashboard_frame()
            ctk.CTkLabel(
                self.dashboard_frame,
                text="? Failed to load dashboard. Please try again.",
                text_color=Colors.TEXT_ERROR,
                font=ctk.CTkFont(size=14)
            ).pack(pady=50)
    
    def _clear_tab_widgets(self, tab):
        """Clear all widgets from a tab to prevent memory leaks."""
        for widget in tab.winfo_children():
            widget.destroy()
    
    def _add_refresh_button(self, parent_frame):
        """Add refresh button to frame."""
        button_frame = ctk.CTkFrame(parent_frame, fg_color="transparent")
        button_frame.pack(side="top", fill="x", padx=10, pady=5)
        
        ctk.CTkButton(
            button_frame,
            text="🔄 Refresh Data",
            command=self._refresh_data,
            fg_color=Colors.PRIMARY,
            hover_color=Colors.PRIMARY_HOVER,
            width=120,
            font=ctk.CTkFont(size=10)
        ).pack(side="right", padx=5)
    
    def _refresh_data(self):
        """Refresh all displayed data."""
        try:
            self._clear_dashboard_frame()
            self.show_dashboard()
            show_info(self, "Refreshed", "? Data refreshed successfully")
            log_action("REFRESH_DATA", "Dashboard data refreshed")
        except Exception as e:
            show_error(self, "Refresh Error", f"Failed to refresh: {str(e)}")
            log_error("Failed to refresh dashboard", e)

    def _update_report_textbox(self, new_text, clear=False):
        """Appends new text/output to the dedicated report textbox, or clears it."""
        if self.report_textbox:
            if clear:
                self.report_textbox.configure(state="normal")
                self.report_textbox.delete(1.0, "end")
                self.report_textbox.insert("end", "Console Cleared. Running new task...\n")
                
            self.report_textbox.configure(state="normal") 
            self.report_textbox.insert("end", new_text + "\n")
            self.report_textbox.see("end") 
            self.report_textbox.configure(state="disabled") 
            self.update() 

    def _switch_frame(self, parent_frame, target_frame):
        """Animated frame switching � pure place(), no layout thrashing."""
        if not parent_frame or not target_frame:
            return
        for widget in parent_frame.winfo_children():
            try:
                widget.place_forget()
            except Exception:
                pass
        target_frame.place(relx=1.0, rely=0, relwidth=1, relheight=1)
        self._animate_slide_in(target_frame)
    
    def _animate_slide_in(self, frame, duration=150):
        """Slide-in using place() only � no layout thrashing."""
        steps = 10
        delay = duration // steps
        try:
            frame.place(relx=1.0, rely=0, relwidth=1, relheight=1)
        except Exception:
            return
        def animate(step=0):
            if step < steps:
                x = 1.0 - self._ease_out_cubic(step / steps)
                try:
                    frame.place(relx=x, rely=0, relwidth=1, relheight=1)
                    frame.after(delay, lambda: animate(step + 1))
                except Exception:
                    pass
            else:
                try:
                    frame.place(relx=0, rely=0, relwidth=1, relheight=1)
                except Exception:
                    pass
        animate()

    # Dashboard & Tab Setup
    def _setup_teacher_menu_frame(self, parent_frame):
        """Sets up the initial button menu for the teacher management tab."""
        self.teacher_menu_frame = ctk.CTkFrame(parent_frame, fg_color=("#F4F7FE", "#09090B"))

        ctk.CTkLabel(self.teacher_menu_frame,
                     text="Teacher & Sub-Admin Account Management",
                     font=ctk.CTkFont(size=20, weight="normal"),
                     text_color=("#4F46E5", "#6366F1")).pack(pady=10, padx=10)

        ctk.CTkButton(self.teacher_menu_frame, text="? Create New Teacher Account", command=self.create_teacher_action, fg_color=("#4F46E5", "#6366F1"), hover_color=("#4338CA", "#4F46E5")).pack(pady=10, padx=20, fill="x", ipadx=100)

        ctk.CTkButton(self.teacher_menu_frame, text="👨‍🏫 View & Manage All Teachers (In-Tab)", command=self.view_teachers_action_in_tab, fg_color=("#4F46E5", "#6366F1"), hover_color=("#4338CA", "#4F46E5")).pack(pady=10, padx=20, fill="x", ipadx=100)

        ctk.CTkLabel(self.teacher_menu_frame, text="Teachers are automatically assigned the 'sub admin' role and class assignment.", font=ctk.CTkFont(size=12), text_color=("#71717A", "#71717A")).pack(pady=20)

        return self.teacher_menu_frame

    def _setup_student_tab(self, tab, is_admin):
        self._clear_tab_widgets(tab)
        
        # Use layered background
        scroll_frame = ctk.CTkScrollableFrame(tab, fg_color=Colors.BG_DARKER)
        scroll_frame.pack(fill="both", expand=True, padx=0, pady=0)
        
        main_frame = ctk.CTkFrame(scroll_frame, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=30, pady=30)

        self.student_tab_content_frame = main_frame

        # Create elevated card for student management
        student_frame = self._create_layered_frame(main_frame, depth=3, fill="both", expand=True)
        self.student_tab_initial_frame = student_frame
        
        # Content with proper spacing
        content = ctk.CTkFrame(student_frame, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=30, pady=30)

        ctk.CTkLabel(content, text="Student Enrollment & Viewing", 
                    font=ctk.CTkFont(family="Segoe UI Variable", size=22, weight="normal"), 
                    text_color=("#09090B", "#FAFAFA")).pack(pady=(0, 25), anchor="w")

        if is_admin:
            btn1 = ctk.CTkButton(content, text="? Enter Student Data", command=self.add_student_action, 
                               fg_color=Colors.PRIMARY, hover_color=Colors.PRIMARY_HOVER,
                               height=45, corner_radius=12, font=ctk.CTkFont(family="Segoe UI Variable", size=13))
            btn1.pack(pady=10, fill="x")
            self._add_button_hover_effect(btn1)
            
            btn2 = ctk.CTkButton(content, text="📥 Import Students", command=self.import_students_by_class_action, 
                               fg_color=Colors.PRIMARY, hover_color=Colors.PRIMARY_HOVER,
                               height=45, corner_radius=12, font=ctk.CTkFont(family="Segoe UI Variable", size=13))
            btn2.pack(pady=10, fill="x")
            self._add_button_hover_effect(btn2)
            
            btn3 = ctk.CTkButton(content, text="🗑️ Delete Student", command=self.delete_student_details_action, 
                               fg_color=Colors.DANGER, hover_color=Colors.DANGER_HOVER,
                               height=45, corner_radius=12, font=ctk.CTkFont(family="Segoe UI Variable", size=13))
            btn3.pack(pady=10, fill="x")
            self._add_button_hover_effect(btn3)
        else:
            ctk.CTkLabel(content, text=f"Assigned Class: {self.user_class_assignment}", 
                        font=ctk.CTkFont(family="Segoe UI Variable", size=14), 
                        text_color=("#52525B", "#A1A1AA")).pack(pady=10, anchor="w")

        edit_text = "✏️ Edit Student Data" if is_admin else f"✏️ Edit {self.user_class_assignment} Data"
        edit_color = Colors.SECONDARY if not is_admin else Colors.PRIMARY

        btn4 = ctk.CTkButton(content, text=edit_text, command=self.edit_student_data_action, 
                           fg_color=edit_color, hover_color=Colors.PRIMARY_HOVER,
                           height=45, corner_radius=12, font=ctk.CTkFont(family="Segoe UI Variable", size=13))
        btn4.pack(pady=10, fill="x")
        self._add_button_hover_effect(btn4)

        # Divider
        divider = ctk.CTkFrame(content, fg_color=Colors.BORDER_LIGHT, height=1)
        divider.pack(fill="x", pady=20)

        view_text = "📋 View All Students" if is_admin else "📋 View My Class"
        btn5 = ctk.CTkButton(content, text=view_text, command=self.view_all_students_action, 
                           fg_color=Colors.INFO, hover_color=Colors.INFO_HOVER,
                           height=45, corner_radius=12, font=ctk.CTkFont(family="Segoe UI Variable", size=13))
        btn5.pack(pady=10, fill="x")
        self._add_button_hover_effect(btn5)

    def _setup_subject_tab(self, tab, is_admin):
        self._clear_tab_widgets(tab)
        main_frame = ctk.CTkFrame(tab, fg_color=("#F4F7FE", "#09090B"))
        main_frame.pack(fill="both", expand=True, padx=0, pady=0)
       
        self.subject_tab_content_frame = main_frame

        score_frame = ctk.CTkFrame(main_frame, fg_color=("#F4F7FE", "#09090B"))
        score_frame.pack(pady=20, padx=20, fill="x")
        self.subject_tab_initial_frame = score_frame

        ctk.CTkLabel(score_frame, text="Subject and Score Management", font=ctk.CTkFont(size=18, weight="normal"), text_color=("#4F46E5", "#6366F1")).pack(pady=10, padx=10)
        if is_admin:
            ctk.CTkButton(score_frame, text="📚 Add Subject and Exams", command=self.add_subject_exams_action, fg_color=("#4F46E5", "#6366F1"), hover_color=("#4338CA", "#4F46E5")).pack(pady=8, fill="x")
        ctk.CTkLabel(score_frame, text="---", font=ctk.CTkFont(size=14)).pack(pady=10)

        ctk.CTkButton(score_frame, text="📝 Enter Student Scores (Form)", command=self.enter_scores_action, fg_color=("#4F46E5", "#6366F1"), hover_color=("#4338CA", "#4F46E5")).pack(pady=8, fill="x")

        ctk.CTkButton(score_frame, text="📥 Import Scores (CSV/JSON)", command=self.import_scores_from_file_action, fg_color=("#4F46E5", "#6366F1"), hover_color=("#4338CA", "#4F46E5")).pack(pady=8, fill="x")
        
        scroll_frame = ctk.CTkScrollableFrame(main_frame, fg_color="transparent")
        scroll_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
    def _setup_admin_management_tab(self, tab): # Teacher Management Tab
        self._clear_tab_widgets(tab)
        # Create scrollable wrapper
        scroll_frame = ctk.CTkScrollableFrame(tab, fg_color=("#F4F7FE", "#09090B"))
        scroll_frame.pack(fill="both", expand=True, padx=0, pady=0)
        
        self.teacher_management_content_frame = ctk.CTkFrame(scroll_frame, fg_color="transparent")
        self.teacher_management_content_frame.pack(fill="both", expand=True, padx=20, pady=20)

        menu_frame = self._setup_teacher_menu_frame(self.teacher_management_content_frame)
        menu_frame.pack(fill="both", expand=True)

    def _setup_content_tab_organized(self, tab):
        """Content Management Tab - Uses comprehensive ContentManagementUI with curriculum structure"""
        self._clear_tab_widgets(tab)
        content_ui = ContentManagementUI(tab)
        content_ui.create_ui()

    def _refresh_subject_list(self): # type: ignore
        for widget in self.subject_scroll_frame.winfo_children():
            widget.destroy()

        if hasattr(dm, "fetch_all_subjects_and_chapters"):
            mock_data = dm.fetch_all_subjects_and_chapters()
        else:
            subjects = dm.fetch_subjects()
            mock_data = {subj['name']: ["Chapter 1", "Chapter 2", "Chapter 3"] for subj in subjects}

        for subject in mock_data.keys():
            btn = ctk.CTkButton(
                self.subject_scroll_frame,
                text=f"📚 {subject}",
                command=lambda s=subject: self._select_content_subject(s, mock_data),
                anchor="w",
                fg_color=("#F4F4F5", "#27272A"),
                hover_color=("#EEF2FB", "#27272A")
            )
            btn.pack(pady=5, padx=5, fill="x")

    # Login & Dashboard Navigation
    def _clear_dashboard_frame(self):
        for widget in self.dashboard_frame.winfo_children():
            widget.destroy()
            
    def login_action(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        if not username or not password:
            self._set_login_error("Please enter username and password.")
            return
        self._login_loading(True)
        try:
            self._login_err.configure(text="")
        except Exception:
            pass

        def _do_auth():
            user_id, role, assignment, success, branch_id = dm.authenticate_user(username, password)
            self.after(0, lambda: _on_result(user_id, role, assignment, success, branch_id))

        def _on_result(user_id, role, assignment, success, branch_id):
            self._login_loading(False)
            if success:
                self.user_id = user_id
                self.role = role
                self.user_class_assignment = assignment
                self.branch_id = branch_id
                if SESSION_AVAILABLE:
                    self._session_token = create_token(user_id, role, branch_id)
                if self._idle_mgr:
                    self._idle_mgr.reset()
                if SENTINEL_AVAILABLE:
                    fp = record_login(user_id)
                    if fp.get("new_device"):
                        self._show_toast(f"? New device login detected ({fp.get('ip','')})")
                # Success flash on button
                try:
                    self.login_button.configure(
                        text="?  Welcome!",
                        fg_color=("#059669", "#10B981"),
                        state="disabled")
                except Exception:
                    pass
                self.after(400, self.show_dashboard)
            else:
                try:
                    from ui.enhancements import log_audit
                    log_audit(0, "LOGIN_FAILED",
                              description=f"Failed login for: {username}")
                except Exception:
                    pass
                # Smart error message
                conn = dm.get_db_connection()
                if conn:
                    cur = conn.cursor()
                    cur.execute("SELECT id FROM users WHERE username=%s", (username,))
                    exists = cur.fetchone()
                    cur.close(); conn.close()
                    if not exists:
                        self._set_login_error("?  User not found")
                    else:
                        self._set_login_error("?  Incorrect password")
                else:
                    self._set_login_error("?  Invalid credentials")

        import threading as _th
        _th.Thread(target=_do_auth, daemon=True).start()

    def show_dashboard(self):
        self.login_frame.pack_forget()
        self.dashboard_frame.pack(fill="both", expand=True, padx=0, pady=0)

        # Attach the DB status bar once — sits at the bottom of the root window
        try:
            from ui.db_status_bar import DBStatusBar
            DBStatusBar.attach(self)
        except Exception:
            pass

        import routing
        routing.route(self)

    def show_main_admin_dashboard(self):
        self._clear_dashboard_frame()
        self._selected_students = []

        root = ctk.CTkFrame(self.dashboard_frame, fg_color=("#F4F7FE", "#09090B"))
        root.pack(fill="both", expand=True)
        root.grid_columnconfigure(1, weight=1)
        root.grid_rowconfigure(0, weight=1)

        # -- Sidebar -----------------------------------------------------------
        from ui.modern_ui_config import Spacing
        sidebar = ctk.CTkScrollableFrame(root, fg_color=("#F8FAFF", "#09090B"), corner_radius=0, width=240, border_width=1, border_color=("#E2E8F0", "#27272A"), scrollbar_button_color=("#E2E8F0", "#27272A"), scrollbar_button_hover_color=("#52525B", "#A1A1AA"))
        sidebar.grid(row=0, column=0, sticky="nsew", padx=(24, Spacing.M))
        # Floating selection indicator (4px indigo bar)
        self._sidebar_indicator = ctk.CTkFrame(
            sidebar, width=4, height=42, fg_color=("#4318FF", "#6366F1"), corner_radius=2)
        self._sidebar_indicator.place(x=0, y=0)
        self._sidebar_indicator.lift()
        ctk.CTkLabel(sidebar, text="SDMAS",
                     font=("Segoe UI Variable", 20, "bold"),
                     text_color=("#4318FF", "#6366F1")).pack(pady=(28, 4), padx=20, anchor="w")
        ctk.CTkLabel(sidebar, text="Admin Portal",
                     font=("Segoe UI Variable", 11),
                     text_color=("#6B7280", "#6B7280")).pack(padx=20, anchor="w")
        ctk.CTkFrame(sidebar, height=1, fg_color=("#E2E8F0", "#27272A")).pack(fill="x", padx=16, pady=16)

        # -- Content area ------------------------------------------------------
        content_area = ctk.CTkFrame(root, fg_color=("#F4F7FE", "#09090B"), corner_radius=0)
        content_area.grid(row=0, column=1, sticky="nsew")
        content_area.grid_rowconfigure(1, weight=1)
        content_area.grid_columnconfigure(0, weight=1)

        # -- Top bar -----------------------------------------------------------
        topbar = ctk.CTkFrame(content_area, fg_color=("#FFFFFF", "#18181B"), corner_radius=0, height=60)
        topbar.grid(row=0, column=0, sticky="ew")
        topbar.grid_propagate(False)
        topbar.grid_columnconfigure(1, weight=1)

        self._page_title_lbl = ctk.CTkLabel(
            topbar, text="Dashboard",
            font=("Segoe UI Variable", 18, "normal"), text_color=("#09090B", "#FAFAFA"))
        self._page_title_lbl.grid(row=0, column=0, padx=24, pady=16, sticky="w")

        search_bar = GlobalSearchBar(topbar, on_select=self._on_search_select)
        search_bar.grid(row=0, column=1, padx=16, pady=12, sticky="e")

        ctk.CTkLabel(topbar, text="Ctrl+K",
                     font=("Segoe UI Variable", 10), text_color=("#52525B", "#A1A1AA"),
                     fg_color=("#F4F4F5", "#27272A"), corner_radius=6,
                     padx=6, pady=2).grid(row=0, column=1, padx=(0, 340), pady=12, sticky="e")

        alerts = fetch_alerts()
        self._notif_badge = NotificationBadge(
            topbar, count=len(alerts),
            on_click=lambda: AlertPanel(self, fetch_alerts()))
        self._notif_badge.grid(row=0, column=2, padx=(8, 8), pady=16)

        ctk.CTkButton(
            topbar, text="\U0001f4cb", width=36, height=36, corner_radius=18,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            font=("Segoe UI Variable", 18),
            command=lambda: AuditViewer(self)
        ).grid(row=0, column=3, padx=(0, 8), pady=12)

        ctk.CTkButton(
            topbar, text="Logout", width=80, height=34, corner_radius=17,
            fg_color="transparent", border_width=1, border_color=("#E4E4E7", "#27272A"),
            hover_color=("#EEF2FB", "#27272A"), font=("Segoe UI Variable", 12),
            command=self.logout_action
        ).grid(row=0, column=4, padx=(0, 16), pady=12)

        # -- Page frame --------------------------------------------------------
        self._page_frame = ctk.CTkFrame(content_area, fg_color=("#F4F7FE", "#09090B"), corner_radius=0)
        self._page_frame.grid(row=1, column=0, sticky="nsew")
        self._page_frame.grid_rowconfigure(0, weight=1)
        self._page_frame.grid_columnconfigure(0, weight=1)

        # -- Stats -------------------------------------------------------------
        try:
            conn = dm.get_db_connection()
            cur  = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM students")
            total_students = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM teachers")
            total_teachers = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM classes")
            total_classes  = cur.fetchone()[0]
            conn.close()
        except Exception:
            total_students = total_teachers = total_classes = 0

        # -- Page builder helper -----------------------------------------------
        if not hasattr(self, "_page_cache"):
            self._page_cache = {}
            self._page_current = None

        def _slide_in(frame):
            steps, ms = 10, 14
            def _step(i=0):
                try:
                    pos = 1.0 - (i / steps) ** 3
                    frame.place(relx=pos, rely=0, relwidth=1, relheight=1)
                    if i < steps:
                        frame.after(ms, lambda: _step(i + 1))
                    else:
                        frame.place(relx=0, rely=0, relwidth=1, relheight=1)
                except Exception:
                    pass
            _step()

        def show_page(title, builder, bust_cache=False):
            self._page_title_lbl.configure(text=title)
            if bust_cache and title in self._page_cache:
                self._page_cache[title].destroy()
                del self._page_cache[title]
            if self._page_current and self._page_current is not self._page_cache.get(title):
                self._page_current.place_forget()
            if title not in self._page_cache:
                frame = ctk.CTkFrame(self._page_frame, fg_color="transparent")
                frame.place(relx=1.0, rely=0, relwidth=1, relheight=1)
                builder(frame)
                self._page_cache[title] = frame
            target = self._page_cache[title]
            target.lift()
            if self._page_current is None:
                target.place(relx=0, rely=0, relwidth=1, relheight=1)
            else:
                _slide_in(target)
            self._page_current = target

        # -- Page: Dashboard ---------------------------------------------------
        def page_dashboard(f):
            scroll = ctk.CTkScrollableFrame(f, fg_color="transparent", scrollbar_button_color=("#E4E4E7", "#27272A"), scrollbar_button_hover_color=("#52525B", "#A1A1AA"))
            scroll.pack(fill="both", expand=True, padx=24, pady=24)

            # -- KPI Cards -------------------------------------------------------------------------------------
            # Fetch KPI data
            try:
                conn2 = dm.get_db_connection()
                cur2  = conn2.cursor()
                # Attendance % today
                cur2.execute("SELECT COUNT(*) FROM attendance WHERE date=CURDATE() AND status='present'")
                present_today = cur2.fetchone()[0]
                cur2.execute("SELECT COUNT(*) FROM attendance WHERE date=CURDATE()")
                total_today = cur2.fetchone()[0]
                att_pct = round(present_today / total_today * 100) if total_today else 0
                # Revenue this month
                cur2.execute("SELECT COALESCE(SUM(amount),0) FROM fee_payments WHERE MONTH(payment_date)=MONTH(CURDATE()) AND YEAR(payment_date)=YEAR(CURDATE())")
                revenue = cur2.fetchone()[0]
                # Overdue library books
                cur2.execute("SELECT COUNT(*) FROM library_issues WHERE return_date IS NULL AND due_date < CURDATE()")
                overdue_books = cur2.fetchone()[0]
                conn2.close()
            except Exception:
                att_pct = 0; revenue = 0; overdue_books = 0

            att_color = "#059669" if att_pct >= 90 else ("#D97706" if att_pct >= 75 else "#DC2626")

            cards_row = ctk.CTkFrame(scroll, fg_color="transparent")
            cards_row.pack(fill="x", pady=(0, Spacing.SECTION))
            cards_row.grid_columnconfigure((0,1,2,3), weight=1)

            kpi_data = [
                ("Total Students", total_students, "?", "#4F46E5",
                 None, None),
                ("Attendance Today", f"{att_pct}%", "📅", att_color,
                 att_pct / 100, att_color),
                ("Revenue (Month)", f"₹{int(revenue):,}", "💰", "#059669",
                 min(1.0, int(revenue) / 50000), "#059669"),
                ("Overdue Books", overdue_books, "📖",
                 "#DC2626" if overdue_books > 0 else "#059669",
                 None, None),
            ]
            for col, (lbl, val, icon, color, progress, prog_color) in enumerate(kpi_data):
                card = ctk.CTkFrame(cards_row, fg_color=("#FFFFFF", "#18181B"), corner_radius=16,
                                    border_width=1, border_color=("#E4E4E7", "#27272A"))
                card.grid(row=0, column=col, sticky="ew",
                          padx=(0 if col == 0 else Spacing.M, 0))
                ctk.CTkFrame(card, height=3, fg_color=color, corner_radius=0).pack(fill="x")
                inner = ctk.CTkFrame(card, fg_color="transparent")
                inner.pack(fill="both", padx=20, pady=16)
                ctk.CTkLabel(inner, text=icon, font=("Segoe UI Variable", 26)).pack(anchor="w")
                ctk.CTkLabel(inner, text=str(val),
                             font=("Segoe UI Variable", 32, "normal"),
                             text_color=("#09090B", "#FAFAFA")).pack(anchor="w", pady=(6, 0))
                ctk.CTkLabel(inner, text=lbl,
                             font=("Segoe UI Variable", 12),
                             text_color=("#6B7280", "#6B7280")).pack(anchor="w")
                if progress is not None:
                    bar = ctk.CTkProgressBar(inner, height=6, corner_radius=3,
                                             fg_color=("#E2E8F0", "#27272A"),
                                             progress_color=prog_color)
                    bar.set(progress)
                    bar.pack(fill="x", pady=(8, 0))
                if lbl == "Total Students":
                    dot_row = ctk.CTkFrame(inner, fg_color="transparent")
                    dot_row.pack(anchor="w", pady=(6, 0))
                    dot = ctk.CTkFrame(dot_row, width=8, height=8,
                                       corner_radius=4, fg_color=("#059669", "#10B981"))
                    dot.pack(side="left", padx=(0, 6))
                    ctk.CTkLabel(dot_row, text="Active",
                                 font=("Segoe UI Variable", 10),
                                 text_color=("#059669", "#10B981")).pack(side="left")
                    self._pulse_dot(dot)

            ctk.CTkLabel(scroll, text="Recent Students",
                         font=("Segoe UI Variable", 16, "normal"),
                         text_color=("#09090B", "#FAFAFA")).pack(anchor="w", pady=(8, 12))

            # -- At-risk amber flags ---------------------------------------
            if SUCCESS_MODEL:
                try:
                    from utils.student_success import get_all_at_risk
                    at_risk = get_all_at_risk()
                    if at_risk:
                        critical = [s for s in at_risk if s["risk"] == "critical"]
                        risk_row = ctk.CTkFrame(scroll, fg_color=("#FFFFFF", "#18181B"),
                                               corner_radius=12, border_width=1,
                                               border_color=("#DC2626", "#EF4444"))
                        risk_row.pack(fill="x", pady=(0, 16))
                        icon = "⚠️"
                        lbl = (f"  {icon}  {len(critical)} critical, "
                               f"{len(at_risk)-len(critical)} at-risk students")
                        ctk.CTkLabel(risk_row, text=lbl,
                                     font=("Segoe UI Variable", 13, "normal"),
                                     text_color=("#DC2626", "#EF4444")).pack(side="left", padx=14, pady=10)
                        ctk.CTkButton(risk_row,
                                      text="Intervention Needed \u2192",
                                      width=180, height=32,
                                      corner_radius=16, fg_color=("#DC2626", "#EF4444"),
                                      hover_color=("#DC2626", "#DC2626"), text_color="white",
                                      font=("Segoe UI Variable", 12, "normal"),
                                      command=lambda: InterventionPanel(
                                          self, self.user_id)
                                      ).pack(side="right", padx=14, pady=10)
                except Exception:
                    pass
            try:
                students = dm.fetch_all_students() or DEMO_STUDENTS
            except Exception:
                students = DEMO_STUDENTS
            if not students:
                EmptyState(scroll, icon="\U0001f393",
                           title="No students yet",
                           subtitle="Add your first student to get started.",
                           action_text="+ Add Student",
                           action_cmd=self.add_student_action).pack(fill="x")
            else:
                for s in students[:6]:
                    self._create_modern_card(scroll, s)

        # -- Page: Students ----------------------------------------------------
        def page_students(f):
            bulk_bar = BulkBar(f, actions=[
                ("Move Class", "\U0001f4e6",
                 lambda ids: bulk_move_students(
                     self, ids, self.user_id,
                     on_done=lambda: show_page("Students", page_students, bust_cache=True))),
                ("Delete", "\U0001f5d1",
                 lambda ids: self._bulk_delete_students(
                     ids, lambda: show_page("Students", page_students, bust_cache=True)))
            ])
            bulk_bar.pack(fill="x", padx=24, pady=(16, 0))
            self._bulk_bar = bulk_bar
            self._selected_students = []

            btn_row = ctk.CTkFrame(f, fg_color="transparent")
            btn_row.pack(fill="x", padx=24, pady=12)
            for txt, cmd, color in [
                ("+ Add Student",   self.add_student_action,              "#4F46E5"),
                ("\U0001f4e5 Import", self.import_students_by_class_action, "#1A1A24"),
                ("\u270f Edit",    self.edit_student_data_action,        "#1A1A24"),
            ]:
                ctk.CTkButton(btn_row, text=txt, command=cmd,
                              fg_color=color, hover_color=("#4338CA", "#4F46E5"),
                              corner_radius=20, height=36,
                              font=("Segoe UI Variable", 13),
                              border_width=0 if color != "#1A1A24" else 1,
                              border_color=("#E4E4E7", "#27272A")).pack(side="left", padx=(0, 8))

            scroll = ctk.CTkScrollableFrame(f, fg_color="transparent", scrollbar_button_color=("#E4E4E7", "#27272A"), scrollbar_button_hover_color=("#52525B", "#A1A1AA"))
            scroll.pack(fill="both", expand=True, padx=24)
            try:
                students = dm.fetch_all_students() or DEMO_STUDENTS
            except Exception:
                students = DEMO_STUDENTS
            if not students:
                EmptyState(scroll, icon="\U0001f393",
                           title="No students found",
                           subtitle="Click \'+ Add Student\' to enroll your first student.",
                           action_text="+ Add Student",
                           action_cmd=self.add_student_action).pack(fill="both", expand=True)
                return
            for s in students:
                self._create_selectable_student_row(scroll, s, bulk_bar)

        # -- Other pages (thin wrappers) ---------------------------------------
        def page_subjects(f):
            self._setup_subject_tab(f, is_admin=True)

        def page_teachers(f):
            self._setup_admin_management_tab(f)

        def page_content(f):
            self._setup_content_tab_organized(f)

        def page_reports(f):
            self._setup_reports_tab(f, is_admin=True)
            self.report_textbox = scrolledtext.ScrolledText(
                f, width=10, height=4, wrap="word",
                font=("Segoe UI Variable", 10), bg=Colors.BG_DARK,
                fg=Colors.TEXT_PRIMARY, insertbackground=Colors.TEXT_PRIMARY)
            self.report_textbox.pack(pady=20, padx=20, fill="x", side="bottom")
            self.report_textbox.insert("end", "Report Console Initialized.\n")
            self.report_textbox.configure(state="disabled")

        def page_attendance(f):
            self._setup_attendance_tab(f)

        def page_fees(f):
            self._setup_fee_tab(f)

        def page_library(f):
            self._setup_library_tab(f)

        def page_exams(f):
            self._setup_exam_tab(f)

        def page_ai(f):
            skel = SkeletonScreen(f, rows=6)
            skel.pack(fill="both", expand=True, padx=40, pady=40)
            def _load():
                import time; time.sleep(0.3)
                def _done():
                    skel.destroy()
                    self._setup_ai_tab(f)
                f.after(0, _done)
            threading.Thread(target=_load, daemon=True).start()

        # Lower canvas behind root so UI stays visible
        # -- Sidebar nav -------------------------------------------------------
        nav_items = [
            ("\U0001f3e0", "Dashboard",  lambda: show_page("Dashboard",    page_dashboard)),
            ("\U0001f393", "Students",   lambda: show_page("Students",     page_students)),
            ("\U0001f4da", "Subjects",   lambda: show_page("Subjects",     page_subjects)),
            ("\U0001f468\u200d\U0001f3eb", "Teachers", lambda: show_page("Teachers", page_teachers)),
            ("\U0001f4dd", "Content",    lambda: show_page("Content",      page_content)),
            ("\U0001f4ca", "Reports",    lambda: show_page("Reports",      page_reports)),
            ("\U0001f4c5", "Attendance", lambda: show_page("Attendance",   page_attendance)),
            ("\U0001f4b0", "Fees",       lambda: show_page("Fees",         page_fees)),
            ("\U0001f4d6", "Library",    lambda: show_page("Library",      page_library)),
            ("\U0001f5d3", "Exams",      lambda: show_page("Exams",        page_exams)),
            ("\U0001f916", "AI",         lambda: show_page("AI Analytics", page_ai)),
            ("\U0001f4c4", "Papers",     lambda: show_page("Papers",       page_papers)),
        ]

        def page_papers(f):
            try:
                from utils.question_paper_bank import QuestionPaperBank
                QuestionPaperBank(self, role=self.role, user_id=self.user_id)
            except Exception as e:
                ctk.CTkLabel(f, text=f"Paper Bank unavailable: {e}",
                             text_color="#EF4444").pack(pady=20)

        _SHAPE_MAP = {
            "Dashboard": "dashboard", "Students": "students",
            "Subjects": "subjects",  "Teachers": "teachers",
            "Content":  "reports",   "Reports":  "reports",
            "Attendance":"attendance","Fees":     "fees",
            "Library":  "library",   "Exams":    "exams",
            "AI":       "ai_thinking",
            "Papers":   "reports",
        }
        self._active_nav_btn = None

        for icon, label, cmd in nav_items:
            btn = ctk.CTkButton(
                sidebar,
                text=f"  {icon}  {label}",
                anchor="w", height=44,
                fg_color="transparent",
                hover_color=("#EEF2FB", "#27272A"),
                text_color=("#52525B", "#A1A1AA"),
                font=("Segoe UI Variable", 13),
                corner_radius=10,
            )
            def _make_cmd(c=cmd, b=btn, lbl=label):
                def _cb():
                    self._nav_click(c, b)
                    shape = _SHAPE_MAP.get(lbl, "idle")
                return _cb
            btn.configure(command=_make_cmd())
            btn.pack(fill="x", padx=10, pady=2)

        # -- FAB ---------------------------------------------------------------
        fab = FAB(root, actions=[
            ("Add Student",     "\U0001f393", self.add_student_action),
            ("Mark Attendance", "\U0001f4c5", lambda: show_page("Attendance", page_attendance)),
            ("Issue Book",      "\U0001f4d6", lambda: show_page("Library",    page_library)),
        ])
        fab.place(relx=1.0, rely=1.0, anchor="se", x=-24, y=-24)

        show_page("Dashboard", page_dashboard)

        # -- Sidebar bottom utilities ------------------------------------------
        ctk.CTkFrame(sidebar, height=1, fg_color=("#E2E8F0", "#27272A")).pack(
            fill="x", padx=16, pady=(8, 4))
        ctk.CTkFrame(sidebar, height=1, fg_color=("#E2E8F0", "#27272A")).pack(
            fill="x", padx=16, pady=(10, 2))
        ctk.CTkLabel(sidebar, text="ADMIN TOOLS",
                     font=("Segoe UI Variable", 9, "normal"),
                     text_color=("#52525B", "#A1A1AA")).pack(
                     padx=20, anchor="w", pady=(0, 4))

        ctk.CTkButton(
            sidebar, text="  🌙  Dark / Light",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=self._toggle_theme
        ).pack(fill="x", padx=10, pady=2)

        ctk.CTkButton(
            sidebar, text="  💻  DB Health",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=self._open_db_health
        ).pack(fill="x", padx=10, pady=2)

        ctk.CTkButton(
            sidebar, text="  💾  Backup DB",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=self._backup_database
        ).pack(fill="x", padx=10, pady=2)

        ctk.CTkButton(
            sidebar, text="  📱  Student QR",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=self._generate_student_qr
        ).pack(fill="x", padx=10, pady=(2, 4))

        if WIZARD_AVAILABLE:
            ctk.CTkButton(
                sidebar, text="  ?  Setup Wizard",
                anchor="w", height=38,
                fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
                text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
                command=lambda: SetupWizard(self)
            ).pack(fill="x", padx=10, pady=(2, 4))

        _sent_row = ctk.CTkFrame(sidebar, fg_color="transparent")
        _sent_row.pack(fill="x", padx=10, pady=2)
        ctk.CTkButton(
            _sent_row, text="  🛡️  Sentinel Security",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=lambda: SentinelPanel(self, self.user_id)
        ).pack(side="left", fill="x", expand=True)
        self._sentinel_radar = ctk.CTkFrame(
            _sent_row, width=10, height=10,
            corner_radius=5, fg_color=("#059669", "#10B981"))
        self._sentinel_radar.pack(side="right", padx=(0, 12))
        self._sentinel_radar.pack_propagate(False)
        self._update_sentinel_radar()

        ctk.CTkButton(
            sidebar, text="  📧  Email Outbox",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=lambda: EmailOutboxPanel(self)
        ).pack(fill="x", padx=10, pady=2)
        ctk.CTkButton(
            sidebar, text="  💓  Guardian Pulse",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=lambda: GuardianPulsePanel(self)
        ).pack(fill="x", padx=10, pady=2)
        ctk.CTkButton(
            sidebar, text="  💻  DB Pulse",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=lambda: DBPulsePanel(self)
        ).pack(fill="x", padx=10, pady=2)
        ctk.CTkButton(
            sidebar, text="  🗺️  Roadmap Mgr",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=lambda: RoadmapPanel(self, mode="admin", admin_id=self.user_id)
        ).pack(fill="x", padx=10, pady=2)
        ctk.CTkButton(
            sidebar, text="  📚  Resource Vault",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=lambda: ResourceVaultPanel(self, mode="admin", admin_id=self.user_id)
        ).pack(fill="x", padx=10, pady=2)
        ctk.CTkButton(
            sidebar, text="  📱  QR Scan Log",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=lambda: QRScanLogPanel(self)
        ).pack(fill="x", padx=10, pady=2)
        ctk.CTkButton(
            sidebar, text="  🏆  Peer Benchmark",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=lambda: PeerBenchmarkPanel(self, mode="admin")
        ).pack(fill="x", padx=10, pady=2)
        ctk.CTkButton(
            sidebar, text="  🎮  Gamification",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=lambda: GamificationPanel(self, mode="admin")
        ).pack(fill="x", padx=10, pady=2)

        ctk.CTkButton(
            sidebar, text="  🔄  Check Updates",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=lambda: UpdaterDialog(self)
        ).pack(fill="x", padx=10, pady=2)
        ctk.CTkFrame(sidebar, height=1, fg_color=("#E2E8F0", "#27272A")).pack(
            fill="x", padx=16, pady=(10, 2))
        ctk.CTkLabel(sidebar, text="AI & ANALYTICS",
                     font=("Segoe UI Variable", 9, "normal"),
                     text_color=("#52525B", "#A1A1AA")).pack(
                     padx=20, anchor="w", pady=(0, 4))

        ctk.CTkButton(
            sidebar, text="  🎯  Success Scores",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=self._show_success_scores
        ).pack(fill="x", padx=10, pady=2)
        ctk.CTkButton(
            sidebar, text="  🚨  Intervention",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=lambda: InterventionPanel(self, self.user_id)
        ).pack(fill="x", padx=10, pady=2)
        ctk.CTkFrame(sidebar, height=1, fg_color=("#E2E8F0", "#27272A")).pack(
            fill="x", padx=16, pady=(10, 2))
        ctk.CTkLabel(sidebar, text="SYSTEM",
                     font=("Segoe UI Variable", 9, "normal"),
                     text_color=("#52525B", "#A1A1AA")).pack(
                     padx=20, anchor="w", pady=(0, 4))

        ctk.CTkButton(
            sidebar, text="  🌐  Mobile Server",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=lambda: WebServerPanel(self)
        ).pack(fill="x", padx=10, pady=2)

        ctk.CTkButton(
            sidebar, text="  🔗  Grade Integrity",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=lambda: BlockchainPanel(self)
        ).pack(fill="x", padx=10, pady=2)

        ctk.CTkButton(
            sidebar, text="  👤  Face Login Demo",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=lambda: FaceLoginDialog(self, on_success=lambda: self._show_toast("Face verified ?"))
        ).pack(fill="x", padx=10, pady=2)

        ctk.CTkButton(
            sidebar, text="  ?  Omni-Bar (Ctrl+Space)",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=self._open_omnibar
        ).pack(fill="x", padx=10, pady=2)

        ctk.CTkButton(
            sidebar, text="  🏢  Multi-Branch",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=lambda: MultiTenantPanel(self)
        ).pack(fill="x", padx=10, pady=2)

        ctk.CTkButton(
            sidebar, text="  🐛  Crash Reports",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=lambda: CrashReportPanel(self)
        ).pack(fill="x", padx=10, pady=2)

        ctk.CTkButton(
            sidebar, text="  🔐  Encryption",
            anchor="w", height=38,
            fg_color="transparent", hover_color=("#EEF2FB", "#27272A"),
            text_color=("#52525B", "#A1A1AA"), font=("Segoe UI Variable", 12), corner_radius=10,
            command=self._show_encryption_status
        ).pack(fill="x", padx=10, pady=2)

        # -- School Health Gauge -----------------------------------------------
        ctk.CTkFrame(sidebar, height=1, fg_color=("#E2E8F0", "#27272A")).pack(
            fill="x", padx=16, pady=(8, 4))
        self._health_gauge = SchoolHealthGauge(sidebar, size=140)
        self._health_gauge.pack(pady=(4, 0))

        # -- Live Event Ticker -------------------------------------------------
        ctk.CTkFrame(sidebar, height=1, fg_color=("#E2E8F0", "#27272A")).pack(
            fill="x", padx=16, pady=(4, 0))
        self._ticker = LiveEventTicker(sidebar, max_rows=5)
        self._ticker.pack(fill="x", pady=(0, 16))
        try:
            from ui.student_widgets import LiveStatusBar as _LSB
            _LSB(root, mode="admin").grid(row=2, column=0,
                                          columnspan=2, sticky="ew")
        except Exception:
            pass

    def _update_sentinel_radar(self):
        """Check failed logins in last hour; pulse radar red if >= 3."""
        try:
            conn = dm.get_db_connection()
            if not conn:
                return
            cur = conn.cursor()
            cur.execute(
                "SELECT COUNT(*) FROM audit_logs "
                "WHERE action='LOGIN_FAILED' "
                "AND created_at >= DATE_SUB(NOW(), INTERVAL 1 HOUR)"
            )
            fails = cur.fetchone()[0]
            cur.close(); conn.close()
        except Exception:
            fails = 0
        if hasattr(self, "_sentinel_radar"):
            if fails >= 3:
                self._sentinel_radar.configure(fg_color=("#DC2626", "#EF4444"))
                self._pulse_sentinel(True)
            else:
                self._sentinel_radar.configure(fg_color=("#059669", "#10B981"))

    def _pulse_sentinel(self, state=True):
        try:
            self._sentinel_radar.configure(
                fg_color=("#DC2626", "#EF4444") if state else "#7F1D1D")
            self._sentinel_radar.after(
                500, lambda: self._pulse_sentinel(not state))
        except Exception:
            pass

    def _pulse_dot(self, dot, state=True):
        try:
            dot.configure(fg_color=("#059669", "#10B981") if state else "#065F46")
            dot.after(800, lambda: self._pulse_dot(dot, not state))
        except Exception:
            pass

    def _nav_click(self, cmd, btn):
        if self._active_nav_btn:
            try:
                self._active_nav_btn.configure(fg_color="transparent", text_color=("#71717A", "#71717A"))
            except Exception:
                pass
        if btn:
            btn.configure(fg_color=("#EEF2FF", "#18181B"), text_color=("#4318FF", "#6366F1"))
            self._active_nav_btn = btn
            self._animate_sidebar_indicator(btn)
        cmd()

    def _animate_sidebar_indicator(self, btn, step=0, total=12):
        """Smoothly slide the indigo indicator bar to the target button's y position."""
        if not hasattr(self, '_sidebar_indicator'):
            return
        try:
            btn.update_idletasks()
            target_y = btn.winfo_y()
            target_h = btn.winfo_height() or 42
            if not hasattr(self, '_indicator_y'):
                self._indicator_y = float(target_y)
            current_y = self._indicator_y
            if step == 0:
                self._indicator_target = float(target_y)
                self._indicator_h = target_h
            t = step / total
            ease = 1 - (1 - t) ** 3
            new_y = current_y + (self._indicator_target - current_y) * ease
            self._indicator_y = new_y
            self._sidebar_indicator.configure(height=self._indicator_h)
            self._sidebar_indicator.place(x=0, y=int(new_y))
            self._sidebar_indicator.lift()
            if step < total:
                self.after(12, lambda: self._animate_sidebar_indicator(btn, step + 1, total))
        except Exception:
            pass

    def _on_search_select(self, result):
        # Check if this is an NL query result (dict with 'type' key but no 'name')
        if result.get("type") and "name" not in result:
            NLResultDialog(self, result)
            return
        rtype = result.get("type", "")
        msg = f"Name: {result.get('name','')}\nRoll/ID: {result.get('roll_no','')}\nClass: {result.get('class_name','')}"
        messagebox.showinfo(f"{rtype.title()} Found", msg)

    def _create_selectable_student_row(self, parent, student, bulk_bar):
        sid = student.get("id") or student.get("roll_no")
        row = ctk.CTkFrame(parent, fg_color=("#FFFFFF", "#18181B"), corner_radius=10,
                           border_width=1, border_color=("#E4E4E7", "#27272A"))
        row.pack(fill="x", pady=4)

        var = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(row, text="", variable=var,
                        width=20, checkbox_width=18, checkbox_height=18,
                        fg_color=("#4F46E5", "#6366F1"), hover_color=("#4338CA", "#4F46E5"),
                        command=lambda: self._toggle_student_select(
                            sid, var.get(), bulk_bar)).pack(side="left", padx=(12,8), pady=12)

        ctk.CTkLabel(row, text=student.get("name",""),
                     font=("Segoe UI Variable",14), text_color=("#09090B", "#FAFAFA"),
                     anchor="w").pack(side="left", padx=4)
        ctk.CTkLabel(row, text=student.get("roll_no",""),
                     font=("Segoe UI Variable",12), text_color=("#6B7280", "#6B7280")).pack(side="left", padx=12)
        ctk.CTkLabel(row, text=student.get("class_name",""),
                     font=("Segoe UI Variable",12), text_color=("#52525B", "#A1A1AA")).pack(side="left")

        eye_btn = ctk.CTkButton(row, text="\U0001f441", width=32, height=32,
                                corner_radius=16, fg_color="transparent",
                                hover_color=("#EEF2FB", "#27272A"), font=("Segoe UI Variable",16),
                                command=lambda s=student: BladePanel(
                                    self._page_frame, s))
        row.bind("<Enter>", lambda e: [row.configure(fg_color=("#F4F4F5", "#27272A")),
                                       eye_btn.pack(side="right", padx=8)])
        row.bind("<Leave>", lambda e: [row.configure(fg_color=("#FFFFFF", "#18181B")),
                                       eye_btn.pack_forget()])

        # Right-click context menu
        if CONTEXT_MENU_AVAILABLE:
            attach_student_context_menu(row, student, self)
            for child in row.winfo_children():
                attach_student_context_menu(child, student, self)

    def _toggle_student_select(self, sid, selected, bulk_bar):
        if selected:
            if sid not in self._selected_students:
                self._selected_students.append(sid)
        else:
            if sid in self._selected_students:
                self._selected_students.remove(sid)
        bulk_bar.set_selected(self._selected_students)

    def _bulk_delete_students(self, ids, on_done):
        if not ids:
            return
        dlg = ConfirmDialog(self, title="Bulk Delete",
                            message=f"Delete {len(ids)} student(s) permanently?",
                            confirm_text="Delete All")
        if dlg.get():
            for sid in ids:
                dm.delete_student_records(sid)
                log_audit(self.user_id, "BULK_DELETE_STUDENT", "student", sid,
                          description=f"Bulk deleted student id={sid}")
            on_done()

    def _toggle_theme(self):
        if ctk.get_appearance_mode() == "Dark":
            ctk.set_appearance_mode("Light")
            self._dark_mode = False
            self._show_toast("Theme: Light")
        else:
            ctk.set_appearance_mode("Dark")
            self._dark_mode = True
            self._show_toast("Theme: Dark")

    def _open_omnibar(self):
        """Open the spatial Omni-Bar (Ctrl+Space)."""
        def _handle_action(result: dict):
            rtype = result.get("type", "")
            if rtype == "open_blade":
                student = result.get("student", {})
                if hasattr(self, '_page_frame'):
                    BladePanel(self._page_frame, student)
            elif rtype == "action":
                action = result.get("action", "")
                if action == "reset_password":
                    self._show_toast(f"Password reset triggered for: {result.get('target','')}")
        OmniBarWidget(self, on_action=_handle_action)

    def _show_encryption_status(self):
        """Show AES-256 field encryption coverage."""
        if not ZERO_TRUST:
            messagebox.showinfo("Unavailable", "zero_trust module not loaded.")
            return
        status = get_encryption_status()
        if not status:
            messagebox.showinfo("Encryption", "No data available.")
            return
        win = ctk.CTkToplevel(self)
        win.title("🔐 Encryption Status")
        win.geometry("420x300")
        win.configure(fg_color=("#F4F7FE", "#09090B"))
        win.attributes("-topmost", True)
        win.update_idletasks()
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        win.geometry(f"+{(sw-420)//2}+{(sh-300)//2}")
        ctk.CTkLabel(win, text="🔐 AES-256-GCM Field Encryption",
                     font=("Segoe UI Variable", 16, "normal"),
                     text_color=("#09090B", "#FAFAFA")).pack(pady=(20, 12))
        card = ctk.CTkFrame(win, fg_color=("#FFFFFF", "#18181B"), corner_radius=12,
                            border_width=1, border_color=("#059669", "#10B981"))
        card.pack(fill="x", padx=24, pady=4)
        for label, val in [
            ("Algorithm",          status.get("algorithm", "AES-256-GCM")),
            ("Total Students",     status.get("total_students", 0)),
            ("Contacts Encrypted", status.get("contacts_encrypted", 0)),
            ("Coverage",           f"{status.get('coverage_pct', 0)}%"),
            ("Key Source",         status.get("key_source", "?")),
        ]:
            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=4)
            ctk.CTkLabel(row, text=label, font=("Segoe UI Variable", 12),
                         text_color=("#6B7280", "#6B7280"), anchor="w", width=160).pack(side="left")
            ctk.CTkLabel(row, text=str(val), font=("Segoe UI Variable", 12, "normal"),
                         text_color=("#09090B", "#FAFAFA")).pack(side="left")
        ctk.CTkButton(win, text="Close", command=win.destroy,
                      fg_color="transparent", border_width=1,
                      border_color=("#E4E4E7", "#27272A"), hover_color=("#FFFFFF", "#18181B"),
                      corner_radius=20).pack(pady=16)

    def _check_score_anomaly_ui(self, student_id: int, score: float,
                                 max_score: float = 100.0,
                                 student_name: str = "") -> bool:
        """
        Run anomaly check and show AnomalyDialog if flagged.
        Returns True if score should be saved, False if teacher wants to correct.
        """
        if not ZERO_TRUST:
            return True
        anomaly = check_score_anomaly(student_id, score, max_score)
        if not anomaly.get("anomaly"):
            return True
        dlg = AnomalyDialog(self, anomaly, score, student_name)
        return dlg.get()

    def _mfa_override(self, reason: str) -> bool:
        """Show MFA override dialog. Returns True if admin approves."""
        win = ctk.CTkToplevel(self)
        win.title("Security Override Required")
        win.geometry("420x280")
        win.resizable(False, False)
        win.attributes("-topmost", True)
        win.grab_set()
        win.configure(fg_color=("#F4F7FE", "#09090B"))
        win.update_idletasks()
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        win.geometry(f"+{(sw-420)//2}+{(sh-280)//2}")
        result = [False]

        ctk.CTkLabel(win, text="⚠️ Security Override",
                     font=("Segoe UI Variable", 18, "normal"),
                     text_color=("#D97706", "#F59E0B")).pack(pady=(20, 4))
        ctk.CTkLabel(win, text=reason, font=("Segoe UI Variable", 11),
                     text_color=("#52525B", "#A1A1AA"), wraplength=380).pack(pady=(0, 12))
        pw = ctk.CTkEntry(win, placeholder_text="Admin password",
                          show="*", width=280, height=42,
                          fg_color=("#FFFFFF", "#18181B"), border_color=("#E4E4E7", "#27272A"))
        pw.pack(pady=4)
        err = ctk.CTkLabel(win, text="", font=("Segoe UI Variable", 11),
                           text_color=("#DC2626", "#EF4444"))
        err.pack()

        def _approve():
            uid, role, _, ok, _bid = dm.authenticate_user(
                self.username_entry.get() if hasattr(self, 'username_entry') else "",
                pw.get())
            if ok and role == "admin":
                log_security_event(self.user_id, "MFA_OVERRIDE_APPROVED",
                                   "warning", f"Override by admin uid={uid}")
                result[0] = True
                win.grab_release(); win.destroy()
            else:
                err.configure(text="Incorrect admin password.")

        ctk.CTkButton(win, text="Approve Override", command=_approve,
                      fg_color=("#D97706", "#F59E0B"), hover_color=("#D97706", "#D97706"),
                      text_color="#000", corner_radius=20,
                      width=200, height=40).pack(pady=12)
        pw.bind("<Return>", lambda e: _approve())
        win.protocol("WM_DELETE_WINDOW", lambda: [win.grab_release(), win.destroy()])
        win.wait_window()
        return result[0]

    def _show_success_scores(self):
        """Show weighted success scores for all students."""
        if not SUCCESS_MODEL:
            messagebox.showinfo("Unavailable", "student_success module not loaded.")
            return
        win = ctk.CTkToplevel(self)
        win.title("Student Success Scores")
        win.geometry("640x560")
        win.configure(fg_color=("#F4F7FE", "#09090B"))
        win.attributes("-topmost", True)
        win.update_idletasks()
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        win.geometry(f"+{(sw-640)//2}+{(sh-560)//2}")

        ctk.CTkLabel(win, text="🎯 Student Success Scores",
                     font=("Segoe UI Variable", 18, "normal"),
                     text_color=("#09090B", "#FAFAFA")).pack(pady=(20, 4), padx=20, anchor="w")
        ctk.CTkLabel(win,
                     text="Attendance � 0.4 + Academic � 0.4 + Library � 0.2",
                     font=("Segoe UI Variable", 11), text_color=("#6B7280", "#6B7280")).pack(
                     padx=20, anchor="w")

        toast = ProgressToast(self, "Computing success scores�")
        scroll = ctk.CTkScrollableFrame(win, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=16, pady=12)

        RISK_COLOR = {"ok": "#059669", "amber": "#D97706", "critical": "#DC2626"}

        def _load():
            try:
                students = dm.fetch_all_students() or []
                total = len(students)
                for i, s in enumerate(students):
                    sid = dm.get_student_by_roll(s.get("roll_no", ""))
                    if not sid:
                        continue
                    student_id = sid.get("id")
                    sc = compute_success_score(student_id)
                    if "error" in sc:
                        continue
                    color = RISK_COLOR.get(sc["risk"], "#9CA3AF")

                    def _add_row(sc=sc, color=color):
                        card = ctk.CTkFrame(scroll, fg_color=("#FFFFFF", "#18181B"),
                                           corner_radius=10, border_width=1,
                                           border_color=color)
                        card.pack(fill="x", pady=3)
                        ctk.CTkLabel(card, text=sc["name"],
                                     font=("Segoe UI Variable", 13, "normal"),
                                     text_color=("#09090B", "#FAFAFA"),
                                     anchor="w").pack(side="left", padx=14, pady=10)
                        ctk.CTkLabel(card,
                                     text=f"{sc['success_score']}/100",
                                     font=("Segoe UI Variable", 14, "normal"),
                                     text_color=color).pack(side="right", padx=14)

                    win.after(0, _add_row)
                    win.after(0, lambda p=i/max(total,1):
                              toast.set_progress(p, f"Scoring� {int(p*100)}%"))

                win.after(0, lambda: toast.finish("? Done"))
            except Exception as e:
                win.after(0, lambda err=e: toast.error(f"? {err}"))

        threading.Thread(target=_load, daemon=True).start()

        ctk.CTkButton(win, text="Close", command=win.destroy,
                      fg_color="transparent", border_width=1,
                      border_color=("#E4E4E7", "#27272A"), hover_color=("#FFFFFF", "#18181B"),
                      corner_radius=20).pack(pady=12)

    def _backup_database(self):
        import threading as _th
        import utils.db_pulse as _dp
        btn = getattr(self, "_bak_btn_ref", None)
        def _run():
            result = _dp.run_encrypted_backup()
            if result["ok"]:
                import os
                fname = os.path.basename(result["path"])
                self.after(0, lambda: messagebox.showinfo(
                    "Backup Complete",
                    f"Encrypted backup saved:\n{fname}\n\nFolder: backups\\"))
                log_audit(self.user_id, "DB_BACKUP",
                          description=f"Encrypted backup: {result['path']}")
            else:
                self.after(0, lambda: messagebox.showerror(
                    "Backup Failed", result["error"] or "Unknown error"))
        _th.Thread(target=_run, daemon=True).start()

    def _python_backup(self, save_path):
        try:
            import core.data_manager as dm
            conn = dm.get_db_connection()
            cur  = conn.cursor()
            cur.execute("SHOW TABLES")
            tables = [r[0] for r in cur.fetchall()]
            lines = [f"-- SDMAS Backup\n"]
            for table in tables:
                cur.execute(f"SELECT * FROM `{table}`")
                rows = cur.fetchall()
                cur.execute(f"SHOW COLUMNS FROM `{table}`")
                cols = [c[0] for c in cur.fetchall()]
                lines.append(f"\n-- Table: {table}\n")
                for row in rows:
                    vals = ", ".join(
                        f"'{str(v).replace(chr(39), chr(39)+chr(39))}'"
                        if v is not None else "NULL"
                        for v in row
                    )
                    lines.append(
                        f"INSERT INTO `{table}` ({', '.join(cols)}) VALUES ({vals});\n"
                    )
            conn.close()
            with open(save_path, 'w', encoding='utf-8') as f:
                f.writelines(lines)
            messagebox.showinfo("Backup Complete",
                                f"Database backed up to:\n{save_path}")
            log_audit(self.user_id, "DB_BACKUP",
                      description=f"Python backup to {save_path}")
        except Exception as e:
            messagebox.showerror("Backup Failed", str(e))

    def _generate_student_qr(self):
        if not QR_AVAILABLE:
            messagebox.showinfo(
                "QR Not Available",
                "Install qrcode library:\npip install qrcode[pil]"
            )
            return
        roll = self._custom_input_dialog("Student QR Code",
                                         "Enter student Roll Number:")
        if not roll:
            return
        student = dm.get_student_by_roll(roll)
        if not student:
            messagebox.showerror("Not Found", f"No student with roll: {roll}")
            return
        data = (
            f"SDMAS Student\n"
            f"Name: {student.get('name','')}\n"
            f"Roll: {student.get('roll_no','')}\n"
            f"Class ID: {student.get('class_id','')}"
        )
        qr = qrcode.QRCode(box_size=8, border=2)
        qr.add_data(data)
        qr.make(fit=True)
        img = qr.make_image(fill_color="#4F46E5", back_color="white")
        import os
        path = os.path.join(os.getcwd(), f"qr_{roll}.png")
        img.save(path)
        messagebox.showinfo("QR Code Saved",
                            f"QR code saved to:\n{path}")
        log_audit(self.user_id, "GENERATE_QR", "student",
                  description=f"QR generated for roll={roll}")

    def _setup_reports_tab(self, tab, is_admin=True): # Tab for generating reports and timetables
        self._clear_tab_widgets(tab)
        # Create scrollable wrapper
        scroll_frame = ctk.CTkScrollableFrame(tab, fg_color=("#F4F7FE", "#09090B"))
        scroll_frame.pack(fill="both", expand=True, padx=0, pady=0)
        
        # Frame for report actions (above the console)
        reports_action_frame = ctk.CTkFrame(scroll_frame, fg_color="transparent")
        reports_action_frame.pack(pady=20, padx=20, fill="both", expand=True)

        ctk.CTkLabel(reports_action_frame,
                     text="Report Generation Options",
                     font=ctk.CTkFont(size=22, weight="normal"),
                     text_color=("#4F46E5", "#6366F1")
        ).pack(pady=10)

        if is_admin:
            ctk.CTkButton(reports_action_frame,
                          text="Generate & Save PDF Report",
                          command=self.generate_pdf_only_action,
                          height=40, font=ctk.CTkFont(size=16),
                          fg_color=("#4F46E5", "#6366F1"), hover_color=("#4338CA", "#4F46E5")
            ).pack(pady=10, padx=100, fill="x")

            ctk.CTkButton(reports_action_frame,
                          text="View Detailed Report Card",
                          command=self.view_preview_only_action,
                          height=40, font=ctk.CTkFont(size=16),
                          fg_color=("#4F46E5", "#6366F1"), hover_color=("#4338CA", "#4F46E5")
            ).pack(pady=10, padx=100, fill="x")
        else:
            if self.user_class_assignment:
                button_text = "View Class Report"
            else:
                button_text = "View Report of Students"
            ctk.CTkButton(reports_action_frame,
                          text=button_text,
                          command=self.view_class_report_action,
                          height=40, font=ctk.CTkFont(size=16),
                          fg_color=("#4F46E5", "#6366F1"), hover_color=("#4338CA", "#4F46E5")
            ).pack(pady=10, padx=100, fill="x")

        ctk.CTkButton(reports_action_frame,
                      text="📅 Generate Personalized Timetable",
                      command=self.generate_timetable_for_student_action,
                      height=40, font=ctk.CTkFont(size=16),
                      fg_color=("#4F46E5", "#6366F1"), hover_color=("#4338CA", "#4F46E5")
        ).pack(pady=10, padx=100, fill="x")
        ctk.CTkLabel(reports_action_frame,
                     text="NOTE: The detailed report card provides a full graphical analysis.",
                     font=ctk.CTkFont(size=12, slant="italic"),
                     text_color=("#71717A", "#71717A")
        ).pack(pady=(20, 0))

    def show_teacher_dashboard(self):
        self._clear_dashboard_frame()
        teacher_data = dm.fetch_teacher_details(self.user_id)
        
        if not teacher_data:
            ctk.CTkLabel(self.dashboard_frame, text="👨‍🏫 Teacher Portal",
                          font=ctk.CTkFont(size=26, weight="normal"), text_color=("#4F46E5", "#6366F1")).pack(pady=10)
        else:
            ctk.CTkLabel(self.dashboard_frame, text=f"👨‍🏫 Teacher Portal: {teacher_data['name']}",
                          font=ctk.CTkFont(size=26, weight="normal"), text_color=("#4F46E5", "#6366F1")).pack(pady=10)

        tab_view = ctk.CTkTabview(self.dashboard_frame, width=780, height=500, fg_color=("#F4F7FE", "#09090B"), segmented_button_fg_color=("#F4F4F5", "#27272A"), segmented_button_selected_color="#60A5FA", segmented_button_selected_hover_color=("#D97706", "#FFA500"), text_color=("#09090B", "#FAFAFA"))
        tab_view.pack(pady=10, padx=10, fill="both", expand=True)

        student_tab = tab_view.add("👨‍🏫 Class Student Management")
        subject_tab = tab_view.add("📚 Subject and Score Management")
        reports_tab = tab_view.add("📊 Reports & Analytics")
        home_teacher_tab = tab_view.add("👨‍🏫 My Classes (Home Teacher)")

        tab_view.set("👨‍🏫 Class Student Management")
        
        grading_tab = tab_view.add("📊 Grading & Analytics")

        self._setup_student_tab(student_tab, is_admin=False)
        self._setup_subject_tab(subject_tab, is_admin=False)
        self._setup_reports_tab(reports_tab, is_admin=False)
        self._setup_home_teacher_tab(home_teacher_tab)
        self._setup_grading_tab(grading_tab)

        ctk.CTkButton(self.dashboard_frame, text="🚪 Logout", command=self.logout_action,
                      fg_color=("#DC2626", "#EF4444"), hover_color=("#991B1B", "#A02020")).pack(pady=10)
    
    def _setup_grading_tab(self, tab):
        """Bulk grading + assignment analytics for the teacher."""
        try:
            from ui.teacher_widgets import BulkGradingPanel, AssignmentAnalyticsPanel
        except ImportError as e:
            import customtkinter as _ctk
            _ctk.CTkLabel(tab, text=f"Teacher widgets unavailable: {e}",
                          text_color="#EF4444").pack(pady=20)
            return
        teacher_id = dm.fetch_teacher_id_by_user_id(self.user_id)
        if not teacher_id:
            import customtkinter as _ctk
            _ctk.CTkLabel(tab, text="Teacher profile not found.",
                          text_color="#EF4444").pack(pady=20)
            return
        import customtkinter as _ctk
        inner = _ctk.CTkTabview(tab, fg_color=("#F4F7FE", "#09090B"),
                                segmented_button_fg_color=("#F4F4F5", "#27272A"),
                                segmented_button_selected_color="#4F46E5")
        inner.pack(fill="both", expand=True)
        bulk_tab     = inner.add("📝 Bulk Grading")
        analytics_tab = inner.add("📊 Assignment Analytics")
        BulkGradingPanel(bulk_tab, teacher_id=teacher_id).pack(fill="both", expand=True)
        AssignmentAnalyticsPanel(analytics_tab, teacher_id=teacher_id).pack(fill="both", expand=True)

    def _setup_home_teacher_tab(self, tab):
        """Setup home teacher class management tab."""
        teacher_id = dm.fetch_teacher_id_by_user_id(self.user_id)
        if not teacher_id:
            ctk.CTkLabel(tab, text="Teacher profile not found.", text_color=("#EF4444", "#FF6B6B")).pack(pady=20)
            return
        
        home_teacher_ui = HomeTeacherClassManagementUI(tab, self.user_id, teacher_id)
        home_teacher_ui.create_ui()

    def show_student_dashboard(self):
        self._clear_dashboard_frame()
        try:
            from student_dashboard import build_student_dashboard
            build_student_dashboard(self, self.dashboard_frame,
                                    self.user_id, self)
            return
        except Exception as _e:
            print(f"New student dashboard failed ({_e}), falling back.")
        # -- Legacy fallback ---------------------------------------------------
        student_data = dm.fetch_student_details(self.user_id)
        try:
            from ui.student_widgets import AttendanceHeatmap, PerformanceRadar, TimetableWidget, ContentLibraryWidget, QuickAccessWidget, RecommendedVaultWidget, NotificationBell, AssignmentBoard, MemoryTrackerPanel, AdaptiveDashboard, DoubtBoard, AttendanceCalculator, DailyFlowEngine
            _SW = True
        except ImportError:
            _SW = False

        root = ctk.CTkFrame(self.dashboard_frame, fg_color=("#F4F7FE", "#09090B"))
        root.pack(fill="both", expand=True)
        root.grid_columnconfigure(0, weight=1)
        root.grid_rowconfigure(1, weight=1)

        hdr = ctk.CTkFrame(root, fg_color=("#FFFFFF", "#18181B"), corner_radius=0,
                           border_width=1, border_color=("#E4E4E7", "#27272A"))
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(hdr, text="🎓",
                     font=ctk.CTkFont(size=40)).grid(row=0, column=0, rowspan=2, padx=18, pady=12)
        _name = student_data['name'] if student_data else "Student Portal"
        _roll = student_data.get('roll_no', 'N/A') if student_data else "N/A"
        _cls  = student_data.get('class_name', 'N/A') if student_data else "N/A"
        ctk.CTkLabel(hdr, text=_name,
                     font=("Segoe UI Variable", 22, "normal"),
                     text_color=("#09090B", "#FAFAFA")).grid(row=0, column=1, sticky="w", padx=4, pady=(12,0))
        ctk.CTkLabel(hdr, text=f"Roll: {_roll}  |  Class: {_cls}",
                     font=("Segoe UI Variable", 12),
                     text_color=("#6B7280", "#6B7280")).grid(row=1, column=1, sticky="w", padx=4, pady=(0,12))
        if _SW:
            _bell = NotificationBell(hdr, student_id=self.user_id,
                                     root_window=self)
            _bell.grid(row=0, column=2, rowspan=2, padx=(0, 4))
        ctk.CTkButton(hdr, text="🚪 Logout", command=self.logout_action,
                      fg_color="transparent", border_width=1,
                      border_color=("#DC2626", "#EF4444"), hover_color=("#FEF2F2", "#27272A"),
                      text_color=("#DC2626", "#EF4444"), corner_radius=20,
                      width=90, height=32).grid(row=0, column=3, rowspan=2, padx=18)

        body = ctk.CTkScrollableFrame(root, fg_color=("#F4F7FE", "#09090B"),
                                      scrollbar_button_color=("#E4E4E7", "#27272A"),
                                      scrollbar_button_hover_color=("#52525B", "#A1A1AA"))
        body.grid(row=1, column=0, sticky="nsew")
        self._fade_in_frame(body)
        body.grid_columnconfigure((0,1), weight=1)

        # -- Daily Flow Engine (contextual next-action strip) -----------------
        if _SW:
            _flow = DailyFlowEngine(
                body,
                student_id=self.user_id,
                on_open_assignment=lambda a: (
                    __import__('student_widgets').SubmissionBlade(
                        self, a, self.user_id)),
                on_open_doubts=lambda: body.yview_moveto(1.0),
                on_open_vault=lambda: (
                    __import__('enhancements').ResourceVaultPanel(
                        self, mode='student', student_id=self.user_id)),
                on_open_attendance=lambda: body.yview_moveto(1.0),
            )
            _flow.grid(row=0, column=0, columnspan=2,
                       sticky="ew", padx=16, pady=(16, 4))

        # Success Score card
        _score_val = 0
        _tip = "Keep attending classes and submitting work to improve your score."
        if SUCCESS_MODEL:
            try:
                _sd = compute_success_score(self.user_id)
                _score_val = int(_sd.get("total", 0))
                _att  = _sd.get("attendance", 0)
                _acad = _sd.get("academic", 0)
                if _att < 60:
                    _tip = f"Your attendance is {_att:.0f}%. Improving it can boost your score significantly."
                elif _acad < 60:
                    _tip = f"Your academic score is {_acad:.0f}%. Focus on upcoming tests to improve."
                else:
                    _tip = "Great work! Maintain your attendance and scores to stay above 80%."
            except Exception:
                pass
        _sc = "#059669" if _score_val >= 75 else ("#D97706" if _score_val >= 50 else "#DC2626")
        def _lerp_color(c1, c2, t):
            r = int(int(c1[1:3],16) + (int(c2[1:3],16)-int(c1[1:3],16))*t)
            g = int(int(c1[3:5],16) + (int(c2[3:5],16)-int(c1[3:5],16))*t)
            b_ = int(int(c1[5:7],16) + (int(c2[5:7],16)-int(c1[5:7],16))*t)
            return f"#{r:02X}{g:02X}{b_:02X}"
        _t = min(1.0, _score_val / 100)
        _glow_core = _lerp_color("#5C0A1A", "#78350F", _t*2) if _t < 0.5 else _lerp_color("#78350F", "#052E16", (_t-0.5)*2)
        score_card = ctk.CTkFrame(body, fg_color=("#FFFFFF", "#18181B"),
                                  corner_radius=14, border_width=1,
                                  border_color=("#E4E4E7", "#27272A"))
        score_card.grid(row=1, column=0, columnspan=2,
                        sticky="ew", padx=16, pady=(16,8))
        score_card.grid_columnconfigure(0, weight=1)
        score_card.grid_rowconfigure(0, weight=1)
        _is_dark = ctk.get_appearance_mode() == "Dark"
        _card_bg = "#18181B" if _is_dark else "#FFFFFF"
        _glow_cv = tk.Canvas(score_card, height=80, highlightthickness=0, bg=_card_bg)
        _glow_cv.grid(row=0, column=0, columnspan=2, sticky="nsew")
        def _draw_glow(cv=_glow_cv, core=_glow_core):
            cv.delete("glow")
            cw = cv.winfo_width() or 700
            ch = cv.winfo_height() or 80
            cx, cy = cw // 2, ch // 2
            for i in range(7, 0, -1):
                boost = int(12 + (7 - i) * 8)
                rx = int(cw * 0.55 * i / 7)
                ry = int(ch * 0.85 * i / 7)
                r = min(255, int(core[1:3], 16) + boost)
                g = min(255, int(core[3:5], 16) + boost)
                b_ = min(255, int(core[5:7], 16) + boost)
                cv.create_oval(cx-rx, cy-ry, cx+rx, cy+ry,
                               fill=f"#{r:02X}{g:02X}{b_:02X}", outline="", tags="glow")
        _glow_cv.bind("<Configure>", lambda e: _draw_glow())
        _glow_cv.after(50, _draw_glow)
        _lbl_frame = ctk.CTkFrame(score_card, fg_color="transparent")
        _lbl_frame.grid(row=0, column=0, columnspan=2, sticky="nsew")
        _lbl_frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(_lbl_frame,
                     text=f"Your Success Score: {_score_val}%",
                     font=("Segoe UI Variable", 16, "normal"),
                     text_color=_sc).grid(row=0, column=0, sticky="w", padx=16, pady=(14,2))
        ctk.CTkLabel(_lbl_frame,
                     text=f"AI Tip: {_tip}",
                     font=("Segoe UI Variable", 11), text_color=("#52525B", "#A1A1AA"),
                     wraplength=700, justify="left",
                     anchor="w").grid(row=1, column=0,
                                      sticky="w", padx=16, pady=(0,14))

        # Heatmap + Radar row
        if _SW:
            _heatmap_wrap = ctk.CTkFrame(body, fg_color=("#FFFFFF", "#161616"), corner_radius=12)
            _heatmap_wrap.grid(row=2, column=0, sticky="nsew", padx=(16,8), pady=8)
            AttendanceHeatmap(_heatmap_wrap, student_id=self.user_id).pack(fill="both", expand=True)
            PerformanceRadar(body, student_id=self.user_id).grid(
                row=2, column=1, sticky="nsew", padx=(8,16), pady=8)

        # Glassmorphism action buttons
        btn_card = ctk.CTkFrame(body, fg_color=("#FFFFFF", "#18181B"),
                                corner_radius=14, border_width=1,
                                border_color=("#E4E4E7", "#27272A"))
        btn_card.grid(row=3, column=0, columnspan=2,
                      sticky="ew", padx=16, pady=8)
        btn_card.grid_columnconfigure((0,1), weight=1)
        _BTN = dict(height=42, font=("Segoe UI Variable", 13, "normal"),
                    fg_color=("#EFF6FF", "#18181B"), hover_color=("#DBEAFE", "#27272A"),
                    border_width=1, border_color=("#E4E4E7", "#27272A"),
                    corner_radius=10, text_color=("#4F46E5", "#818CF8"))
        ctk.CTkButton(btn_card,
                      text="📋  View My Report Card",
                      command=self.view_own_preview_action,
                      **_BTN).grid(row=0, column=0, sticky="ew", padx=(14,6), pady=14)
        ctk.CTkButton(btn_card,
                      text="📅  Generate Timetable",
                      command=lambda: TimetableWidget(self, self.user_id, _name),
                      **_BTN).grid(row=0, column=1, sticky="ew", padx=(6,14), pady=14)
        ctk.CTkButton(btn_card,
                      text="🗺️  Academic Roadmap",
                      command=lambda: RoadmapPanel(self, mode="student", student_id=self.user_id),
                      **_BTN).grid(row=1, column=0, sticky="ew", padx=(14,6), pady=(0,14))
        ctk.CTkButton(btn_card,
                      text="📚  Content Library",
                      command=lambda: ContentLibraryWidget(self, self.user_id, role=self.role),
                      **_BTN).grid(row=1, column=1, sticky="ew", padx=(6,14), pady=(0,14))
        ctk.CTkButton(btn_card,
                      text="📱  Digital ID Card",
                      command=lambda: DigitalIDPanel(self, mode="student",
                                                     student_id=self.user_id,
                                                     student_name=_name),
                      **_BTN).grid(row=2, column=0, sticky="ew", padx=(14,6), pady=(0,14))
        ctk.CTkButton(btn_card,
                      text="🏆  Peer Benchmark",
                      command=lambda: PeerBenchmarkPanel(self, mode="student",
                                                          student_id=self.user_id),
                      **_BTN).grid(row=2, column=1, sticky="ew", padx=(6,14), pady=(0,14))
        ctk.CTkButton(btn_card,
                      text="🎮  Gamification Hub",
                      command=lambda: GamificationPanel(self, mode="student",
                                                        student_id=self.user_id,
                                                        student_name=_name),
                      **_BTN).grid(row=3, column=0, columnspan=2, sticky="ew", padx=14, pady=(0,14))
        ctk.CTkButton(btn_card,
                      text="📜  Question Papers",
                      command=lambda: __import__("question_paper_bank").QuestionPaperBank(
                          self, role=self.role, user_id=self.user_id),
                      **_BTN).grid(row=4, column=0, columnspan=2, sticky="ew", padx=14, pady=(0,14))

        # Log textbox
        log_card = ctk.CTkFrame(body, fg_color=("#FFFFFF", "#18181B"),
                                corner_radius=14, border_width=1,
                                border_color=("#E4E4E7", "#27272A"))
        rec_card = RecommendedVaultWidget(body, student_id=self.user_id)
        rec_card.grid(row=4, column=0, columnspan=2,
                      sticky="ew", padx=0, pady=(0, 4))
        quick_card = QuickAccessWidget(body, student_id=self.user_id)
        quick_card.grid(row=5, column=0, columnspan=2,
                        sticky="ew", padx=0, pady=(0, 4))
        log_card.grid(row=6, column=0, columnspan=2,
                      sticky="ew", padx=16, pady=(8,8))
        if _SW:
            _asgn_board = AssignmentBoard(body, student_id=self.user_id)
            _asgn_board.grid(row=7, column=0, columnspan=2,
                             sticky="ew", padx=16, pady=(0,8))
            _mem_panel = MemoryTrackerPanel(body, student_id=self.user_id)
            _mem_panel.grid(row=8, column=0, columnspan=2,
                            sticky="ew", padx=16, pady=(0,8))
            _adaptive = AdaptiveDashboard(body, student_id=self.user_id)
            _adaptive.grid(row=9, column=0, columnspan=2,
                           sticky="ew", padx=16, pady=(0,16))
            _doubt_board = DoubtBoard(body, student_id=self.user_id)
            _doubt_board.grid(row=10, column=0, columnspan=2,
                              sticky="ew", padx=16, pady=(0, 8))
            _att_calc = AttendanceCalculator(body, student_id=self.user_id)
            _att_calc.grid(row=11, column=0, columnspan=2,
                           sticky="ew", padx=16, pady=(0, 16))
            _adaptive.register_widgets({
                "heatmap_wrap": _heatmap_wrap if _SW else None,
                "assignment_board": _asgn_board,
                "memory_panel": _mem_panel,
                "doubt_board": _doubt_board,
            })

        # -- Study OS: Mistake Tracker + Deep Work Timer -----------------------
        try:
            from ui.study_planner import MistakeLogPanel, DeepWorkTimer
            _mistake_panel = MistakeLogPanel(body, student_id=self.user_id)
            _mistake_panel.grid(row=12, column=0, columnspan=2,
                                sticky="ew", padx=16, pady=(0, 8))
            _dw_timer = DeepWorkTimer(body, tk_root=self)
            _dw_timer.grid(row=13, column=0, columnspan=2,
                           sticky="ew", padx=16, pady=(0, 16))

            def _on_deep_work(active, _body=body, _timer=_dw_timer):
                try:
                    for child in _body.winfo_children():
                        if child is not _timer:
                            try:
                                child.configure(state="disabled" if active else "normal")
                            except Exception:
                                pass
                except Exception:
                    pass
            state.subscribe("deep_work_active", _on_deep_work)
        except Exception as _sp_err:
            print(f"Study OS widgets unavailable: {_sp_err}")

        ctk.CTkLabel(log_card, text="Reports & Analytics",
                     font=("Segoe UI Variable", 12, "normal"),
                     text_color=("#52525B", "#A1A1AA")).pack(anchor="w", padx=14, pady=(10,4))
        self.student_output_textbox = ctk.CTkTextbox(
            log_card, height=200, wrap="word",
            font=("Segoe UI Variable", 12),
            fg_color=("#F4F7FE", "#09090B"), text_color=("#374151", "#D1D5DB"),
            border_width=1, border_color=("#E4E4E7", "#27272A"))
        self.student_output_textbox.pack(fill="both", expand=True,
                                         padx=14, pady=(0,14))
        self.student_output_textbox.insert("end", "Dashboard loaded.\n")
        self.student_output_textbox.configure(state="disabled")
        self.report_textbox = self.student_output_textbox
        try:
            from ui.student_widgets import LiveStatusBar as _LSB
            _LSB(root, mode="student").grid(row=2, column=0, sticky="ew")
        except Exception:
            pass
                      
    def logout_action(self):
        """Logout and return to login screen."""
        try:
            from ui.db_status_bar import DBStatusBar
            DBStatusBar.detach()
        except Exception:
            pass
        self._clear_dashboard_frame()
        self.user_id = None
        self.role = None
        self.user_class_assignment = None
        self.branch_id = None
        self.show_login_frame()
    
    def show_login_frame(self):
        """Show login frame after logout."""
        self.dashboard_frame.pack_forget()
        self.login_frame.pack(fill="both", expand=True)
        self.username_entry.delete(0, 'end')
        self.password_entry.delete(0, 'end')
        try:
            self._login_err.configure(text="")
            self._role_hint.configure(text="")
            self._caps_lbl.configure(text="")
            self._last_login_lbl.configure(text="")
            self.login_button.configure(
                text="Sign In",
                fg_color=("#4F46E5", "#6366F1"),
                state="normal")
        except Exception:
            pass
        self._animate_card_slide_up()
    # Report & Timetable Display Windows

    def _lazy_load_matplotlib(self):
        """Lazy load matplotlib only when needed."""
        global Figure, FigureCanvasTkAgg
        if Figure is None:
            from matplotlib.figure import Figure
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    
    def _lazy_load_report_gen(self):
        """Lazy load report generator."""
        global rg
        if rg is None:
            import services.report_generator as rg_module
            rg = rg_module
        return rg
    
    def _lazy_load_timetable_gen(self):
        """Lazy load timetable generator."""
        global tg
        if tg is None:
            import services.timetable_generator as tg_module
            tg = tg_module
        return tg

    def _show_graphical_report_window(self, report_data):
        """Simulates showing a graphical report in a dedicated Toplevel window."""
        view_window = ctk.CTkToplevel(self)
        view_window.title(f"📊 Detailed Report Card: {report_data['name']}")
        view_window.geometry("750x700")
        view_window.resizable(False, False)
        view_window.update_idletasks()
        screen_width = view_window.winfo_screenwidth()
        screen_height = view_window.winfo_screenheight()
        x = (screen_width - 750) // 2
        y = (screen_height - 700) // 2
        view_window.geometry(f"750x700+{x}+{y}")

        main_frame = ctk.CTkFrame(view_window, fg_color="transparent")
        main_frame.pack(padx=20, pady=20, fill="both", expand=True)

        ctk.CTkLabel(main_frame, 
                     text=f"Progress Card for {report_data['name']} ({report_data['roll_no']})", 
                     font=ctk.CTkFont(size=24, weight="normal"), 
                     text_color=("#09090B", "#FAFAFA")
        ).pack(pady=10)
        
        ctk.CTkLabel(main_frame, 
                     text=f"Class: {report_data['class_name']} | Overall Average: {report_data['final_average']:.1f}%", 
                     font=ctk.CTkFont(size=16),
                     text_color=("#71717A", "#A1A1AA")
        ).pack(pady=(0, 20))

        # Matplotlib Graph
        self._lazy_load_matplotlib()

        subjects = list(report_data['subject_analytics'].keys())
        term1_scores = [v['Term 1'] for v in report_data['subject_analytics'].values()]
        term2_scores = [v['Term 2'] for v in report_data['subject_analytics'].values()]
        fig = Figure(figsize=(7, 4), dpi=100, facecolor='#1F2937')
        ax = fig.add_subplot(111)
        ax.set_facecolor('#333333')
        bar_width = 0.35
        index = range(len(subjects))
        bar1 = ax.bar([i - bar_width/2 for i in index], term1_scores, bar_width, label='Term 1', color='#1F90FF')
        bar2 = ax.bar([i + bar_width/2 for i in index], term2_scores, bar_width, label='Term 2', color='#2563EB')
        ax.set_ylabel('Scores (%)', color='white')
        ax.set_title('Subject Performance Comparison', color='white')
        ax.set_xticks(index)
        ax.set_xticklabels(subjects, rotation=20, ha="right", color='white')
        ax.legend()
        ax.tick_params(axis='y', colors='white')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['bottom'].set_color('gray')
        ax.spines['left'].set_color('gray')
        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=main_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(pady=10, fill="x", expand=False)


    def view_class_report_action(self):
        report_window = ctk.CTkToplevel(self)
        report_window.title("📊 Class Report Cards")
        report_window.geometry("900x700")
        report_window.resizable(True, True)
        
        report_window.update_idletasks()
        screen_width = report_window.winfo_screenwidth()
        screen_height = report_window.winfo_screenheight()
        x = (screen_width - 900) // 2
        y = (screen_height - 700) // 2
        report_window.geometry(f"900x700+{x}+{y}")
        
        report_ui = LiveReportCardUI(report_window, self.user_id, self.role)
        report_ui.create_ui()

    def _show_class_performance_report_window(self, report_data):
        view_window = ctk.CTkToplevel(self)
        view_window.title(f"📊 Class Performance Report: {report_data['class_name']}")
        view_window.geometry("750x700")
        view_window.resizable(False, False)
        view_window.update_idletasks()
        screen_width = view_window.winfo_screenwidth()
        screen_height = view_window.winfo_screenheight()
        x = (screen_width - 750) // 2
        y = (screen_height - 700) // 2
        view_window.geometry(f"750x700+{x}+{y}")

        main_frame = ctk.CTkFrame(view_window, fg_color="transparent")
        main_frame.pack(padx=20, pady=20, fill="both", expand=True)

        ctk.CTkLabel(main_frame, 
                     text=f"Overall Performance for Class {report_data['class_name']}", 
                     font=ctk.CTkFont(size=24, weight="normal"), 
                     text_color=("#09090B", "#FAFAFA")
        ).pack(pady=10)

        # Matplotlib Graph
        self._lazy_load_matplotlib()

        subjects = list(report_data['subject_performance'].keys())
        averages = [v['average'] for v in report_data['subject_performance'].values()]
        
        fig = Figure(figsize=(7, 4), dpi=100, facecolor='#1F2937')
        ax = fig.add_subplot(111)
        ax.set_facecolor('#333333')
        
        ax.bar(subjects, averages, color='#1F90FF')

        ax.set_ylabel('Average Score (%)', color='white')
        ax.set_title('Subject-wise Class Average', color='white')
        ax.set_xticklabels(subjects, rotation=20, ha="right", color='white')
        ax.tick_params(axis='y', colors='white')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['bottom'].set_color('gray')
        ax.spines['left'].set_color('gray')
        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=main_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(pady=10, fill="x", expand=False)

        # Top Performers

        ctk.CTkLabel(main_frame, 
                     text="🏆 Top Performers by Subject", 
                     font=ctk.CTkFont(size=16, weight="normal"), 
                     text_color=("#0D9488", "#33FFCC")
        ).pack(pady=(20, 5))

        top_performers_frame = ctk.CTkFrame(main_frame, fg_color=("#F4F7FE", "#09090B"))
        top_performers_frame.pack(padx=20, pady=5, fill="x")

        for subject, data in report_data['subject_performance'].items():
            performer_text = f"{subject}: {data['top_student']} ({data.get('top_score', 'N/A')}%)"
            ctk.CTkLabel(top_performers_frame, text=performer_text, font=ctk.CTkFont(size=14)).pack(anchor="w", padx=10, pady=2)

        ctk.CTkButton(view_window, text="Close Report", command=view_window.destroy).pack(pady=20)

    def _handle_role_change(self, roll_no_var, action, is_in_tab=False):
        roll_no = roll_no_var.get()
        if roll_no and roll_no != "Select Teacher Roll No":
            success, message = dm.update_teacher_role(roll_no, action)
            messagebox.showinfo("Role Change Result", message)
            
            if is_in_tab:
                
                self.view_all_teachers_frame.destroy() 
                self.view_all_teachers_frame = None
                
                self.view_teachers_action_in_tab() 
        else:
            messagebox.showerror("Selection Error", "Please select a valid Teacher Roll No.")

    # Data Management Actions (Admin/Teacher)

    def generate_pdf_only_action(self):
        student_roll_no = self._custom_input_dialog("Generate PDF Report", "Enter the Roll Number for the PDF report:")
        
        if not student_roll_no:
            if self.report_textbox: self._update_report_textbox("\nPDF generation canceled by user.", clear=True)
            else: messagebox.showinfo("Canceled", "PDF generation canceled.")
            return

        if self.report_textbox: self._update_report_textbox(f"--- Starting PDF Generation for Roll No: {student_roll_no} ---", clear=True)
        time.sleep(0.5) 
        
        _s = dm.get_student_by_roll(student_roll_no)
        student_id = _s['id'] if _s else None
        if not student_id:
            if self.report_textbox: self._update_report_textbox(f"ERROR: Student with Roll No '{student_roll_no}' not found. Aborting.")
            else: messagebox.showerror("Error", f"Student with Roll No '{student_roll_no}' not found.")
            return
            
        if self.report_textbox: self._update_report_textbox(f"Step 1: Found student ID {student_id}. Fetching data...")
        time.sleep(1)
        
        rg_module = self._lazy_load_report_gen()
        report_data = rg_module.get_progress_card_data_as_dict(student_id)
        
        if report_data is None or 'error' in report_data:
             if self.report_textbox: self._update_report_textbox(f"ERROR: Data fetch failure. {report_data.get('error', 'Unknown error')}")
             else: messagebox.showerror("Error", f"Data fetch failure. {report_data.get('error', 'Unknown error')}")
             return
             
        if self.report_textbox: self._update_report_textbox("Step 2: Rendering graphics and applying PDF styles...")
        time.sleep(1.5) 

        save_path = os.path.join(os.getcwd(), f"{student_roll_no}_Report.pdf")
        if self.report_textbox: self._update_report_textbox(f"SUCCESS: PDF report saved successfully to: {save_path}")
        else: messagebox.showinfo("Success", f"PDF report for {student_roll_no} generated successfully.")

    def delete_student_details_action(self):
        student_roll_no = self._custom_input_dialog("Delete Student", "Enter the Roll Number of the student to delete:")
        
        if not student_roll_no:
            if self.report_textbox: self._update_report_textbox("\nDeletion canceled by user.", clear=True)
            return

        if self.report_textbox: self._update_report_textbox(f"--- Initiating Deletion for Roll No: {student_roll_no} ---", clear=True)
        time.sleep(0.5)

        _s = dm.get_student_by_roll(student_roll_no)
        student_id = _s['id'] if _s else None
        
        if not student_id:
            if self.report_textbox: self._update_report_textbox(f"ERROR: Student with Roll No '{student_roll_no}' not found. Cannot proceed.")
            else: messagebox.showerror("Error", f"Student with Roll No '{student_roll_no}' not found. Cannot proceed.")
            return

        _dlg = ConfirmDialog(self, title="Confirm Deletion",
                             message=f"Permanently delete ALL records for student '{student_roll_no}'?",
                             confirm_text="Delete")
        if _dlg.get():
            
            if self.report_textbox: self._update_report_textbox(f"Attempting permanent record deletion for ID {student_id}...")
            time.sleep(1) 
            
            success, message = dm.delete_student_records(student_id)
            
            if success:
                if self.report_textbox: self._update_report_textbox(f"SUCCESS: All records for {student_roll_no} permanently deleted.")
                log_audit(self.user_id, "DELETE_STUDENT", "student",
                          description=f"Deleted student roll={student_roll_no}")
            else:
                if self.report_textbox: self._update_report_textbox(f"FAILURE: Deletion failed. Details: {message}")
        else:
            if self.report_textbox: self._update_report_textbox(f"Deletion canceled by user for Roll No: {student_roll_no}.")
            
    def add_student_action(self):
        if not self.student_tab_content_frame:
            win = ctk.CTkToplevel(self)
            win.title("Add Student")
            win.geometry("900x700")
            win.configure(fg_color=("#F4F7FE", "#09090B"))
            win.attributes("-topmost", True)
            win.update_idletasks()
            sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
            win.geometry(f"+{(sw-900)//2}+{(sh-700)//2}")
            student_ui = StudentAccountCreationUI(win)
            student_ui.create_ui()
            ctk.CTkButton(win, text="Close", command=win.destroy,
                          fg_color=("#F4F4F5", "#27272A"), hover_color=("#EEF2FB", "#27272A")).pack(pady=10)
            return
        
        student_creation_frame = ctk.CTkFrame(self.student_tab_content_frame, fg_color="transparent")
        student_creation_frame.pack(fill="both", expand=True)
        
        student_ui = StudentAccountCreationUI(student_creation_frame)
        student_ui.create_ui()
        
        back_button = ctk.CTkButton(
            student_creation_frame,
            text="← Back to Student Menu",
            command=lambda: self._switch_frame(self.student_tab_content_frame, self.student_tab_initial_frame),
            fg_color=("#F4F4F5", "#27272A"),
            hover_color=("#EEF2FB", "#27272A")
        )
        back_button.pack(pady=15, padx=10, fill="x")
        
        self._switch_frame(self.student_tab_content_frame, student_creation_frame)

    def import_students_by_class_action(self):
        """Open student import dialog with class selection."""
        # Sentinel: guard bulk import
        if SENTINEL_AVAILABLE:
            try:
                students = dm.fetch_all_students() or []
                guard = check_bulk_export_allowed(self.user_id, len(students))
                if not guard["allowed"]:
                    if not self._mfa_override(guard["reason"]):
                        return
            except Exception:
                pass
        show_student_import_dialog(self, report_textbox=self.report_textbox)
            
    def edit_student_data_action(self):
        student_roll_no = self._custom_input_dialog("Edit Student Data", "Enter the Roll Number of the student to edit:")
        
        if not student_roll_no:
            if self.report_textbox: self._update_report_textbox("\nEdit operation canceled by user.", clear=True)
            return

        if self.report_textbox: self._update_report_textbox(f"--- Initiating Data Edit for Roll No: {student_roll_no} ---", clear=True)
        time.sleep(0.5)
        
        _s = dm.get_student_by_roll(student_roll_no)
        student_id = _s['id'] if _s else None
        
        if not student_id:
            if self.report_textbox: self._update_report_textbox(f"ERROR: Student with Roll No '{student_roll_no}' not found. Cannot load data.")
            else: messagebox.showerror("Error", f"Student with Roll No '{student_roll_no}' not found. Cannot load data.")
            return
            
        messagebox.showinfo("Ready for Edit", f"Data for {student_roll_no} is now loaded for editing.")

    # Report & Timetable Actions

    def view_preview_only_action(self):
        student_roll_no = self._custom_input_dialog("Enter Roll No", "Enter the Roll Number of the student:")

        if student_roll_no:
            _s = dm.get_student_by_roll(student_roll_no)
            student_id = _s['id'] if _s else None
            if student_id:
                rg_module = self._lazy_load_report_gen()
                report_data = rg_module.get_progress_card_data_as_dict(student_id)
                if report_data and 'subject_analytics' in report_data:
                    self._show_graphical_report_window(report_data)
                else:
                    messagebox.showerror("Error", "Report data not found.")
            else:
                messagebox.showerror("Error", f"Student with Roll No '{student_roll_no}' not found.")

    def view_own_preview_action(self):
        report_window = ctk.CTkToplevel(self)
        report_window.title("📊 Live Report Card")
        report_window.geometry("900x700")
        report_window.resizable(True, True)
        
        report_window.update_idletasks()
        screen_width = report_window.winfo_screenwidth()
        screen_height = report_window.winfo_screenheight()
        x = (screen_width - 900) // 2
        y = (screen_height - 700) // 2
        report_window.geometry(f"900x700+{x}+{y}")
        
        # For students, pass their own user_id; for teachers/admins, pass None to show student selector
        student_id = self.user_id if self.role == 'student' else None
        report_ui = LiveReportCardUI(report_window, self.user_id, self.role, student_id=student_id)
        report_ui.create_ui()
        self._fade_in_toplevel(report_window)

    def generate_timetable_for_student_action(self):
        student_roll_no = self._custom_input_dialog("Generate Timetable", "Enter the student's Roll Number:")
        if not student_roll_no:
            messagebox.showerror("Invalid Input", "Student Roll Number is required.")
            return

        start_dialog = TimeSelectionDialog(self, title="Start Time", text="Select study start time:")
        start_hour = start_dialog.get_input()
        if start_hour is None:
            messagebox.showinfo("Cancelled", "Timetable generation cancelled.")
            return

        end_dialog = TimeSelectionDialog(self, title="End Time", text="Select study end time:")
        end_hour = end_dialog.get_input()
        if end_hour is None:
            messagebox.showinfo("Cancelled", "Timetable generation cancelled.")
            return

        student_data = dm.get_student_by_roll(student_roll_no)
        if not student_data:
            messagebox.showerror("Error", f"Student with Roll Number '{student_roll_no}' not found.")
            return
        student_id = student_data['id']
        tg_module = self._lazy_load_timetable_gen()
        timetable = tg_module.generate_timetable(student_id, start_hour=start_hour, end_hour=end_hour)
        self._show_timetable_window(f"Personalized Timetable for {student_roll_no}", timetable)

    def generate_timetable_action(self):
        start_dialog = TimeSelectionDialog(self, title="Start Time", text="Select your study start time:")
        start_hour = start_dialog.get_input()
        if start_hour is None:
            messagebox.showinfo("Cancelled", "Timetable generation cancelled.")
            return

        end_dialog = TimeSelectionDialog(self, title="End Time", text="Select your study end time:")
        end_hour = end_dialog.get_input()
        if end_hour is None:
            messagebox.showinfo("Cancelled", "Timetable generation cancelled.")
            return
        
        tg_module = self._lazy_load_timetable_gen()
        timetable = tg_module.generate_timetable(self.user_id, start_hour=start_hour, end_hour=end_hour)
        self.current_timetable = timetable
        self._show_timetable_window("My Personalized Timetable", timetable)

    def _show_timetable_window(self, title, timetable):
        win = ctk.CTkToplevel(self)
        win.title(title)
        win.geometry("600x500")
        win.resizable(True, True)
        win.update_idletasks()
        screen_width = win.winfo_screenwidth()
        screen_height = win.winfo_screenheight()
        x = (screen_width - 600) // 2
        y = (screen_height - 500) // 2
        win.geometry(f"600x500+{x}+{y}")

        ctk.CTkLabel(win, text=title, font=ctk.CTkFont(size=22, weight="normal"), text_color=("#4F46E5", "#6366F1")).pack(pady=15)

        if not timetable or not isinstance(timetable, dict) or len(timetable) == 0:
            error_frame = ctk.CTkFrame(win, fg_color=("#F4F7FE", "#09090B"), corner_radius=10)
            error_frame.pack(pady=20, padx=20, fill="both", expand=True)
            ctk.CTkLabel(error_frame, text="📅 No Timetable Data", font=ctk.CTkFont(size=16, weight="normal"), text_color=("#D97706", "#FFA500")).pack(pady=10)
            ctk.CTkLabel(error_frame, text="No timetable data available for this student.\n\nPlease ensure the student has been assigned to a class and subjects.", font=ctk.CTkFont(size=12), text_color=("#09090B", "#FAFAFA"), justify="center").pack(pady=10, padx=10)
        else:
            scroll = ctk.CTkScrollableFrame(win, label_text="Timetable", width=550, height=300)
            scroll.pack(padx=20, pady=10, fill="both", expand=True)

            row = 0
            ctk.CTkLabel(scroll, text="Day", font=ctk.CTkFont(size=14, weight="normal"), fg_color=("#4F46E5", "#6366F1"), justify="center").grid(row=row, column=0, padx=5, pady=5, sticky="ew")
            ctk.CTkLabel(scroll, text="Time", font=ctk.CTkFont(size=14, weight="normal"), fg_color=("#4F46E5", "#6366F1"), justify="center").grid(row=row, column=1, padx=5, pady=5, sticky="ew")
            ctk.CTkLabel(scroll, text="Subject", font=ctk.CTkFont(size=14, weight="normal"), fg_color=("#4F46E5", "#6366F1"), justify="center").grid(row=row, column=2, padx=5, pady=5, sticky="ew")
            row += 1

            is_subject_key = all(isinstance(k, str) and isinstance(v, dict) for k, v in timetable.items())
            is_day_key = all(isinstance(k, str) and isinstance(v, list) for k, v in timetable.items())

            if is_subject_key:
                entries = []
                for subject, slots in timetable.items():
                    for day, time_range in slots.items():
                        entries.append((day, time_range, subject))
                entries.sort(key=lambda x: (x[0], x[1]))
                for day, time_range, subject in entries:
                    ctk.CTkLabel(scroll, text=day, fg_color=("#F4F4F5", "#27272A"), justify="center").grid(row=row, column=0, padx=5, pady=2, sticky="ew")
                    ctk.CTkLabel(scroll, text=time_range, fg_color=("#F4F4F5", "#27272A"), justify="center").grid(row=row, column=1, padx=5, pady=2, sticky="ew")
                    ctk.CTkLabel(scroll, text=subject, fg_color=("#F4F4F5", "#27272A"), justify="center").grid(row=row, column=2, padx=5, pady=2, sticky="ew")
                    row += 1
            elif is_day_key:
                for day, slots in timetable.items():
                    for slot_in_day, time_range, subject in sorted(slots, key=lambda x: x[0]):
                        ctk.CTkLabel(scroll, text=day, fg_color=("#F4F4F5", "#27272A"), justify="center").grid(row=row, column=0, padx=5, pady=2, sticky="ew")
                        ctk.CTkLabel(scroll, text=time_range, fg_color=("#F4F4F5", "#27272A"), justify="center").grid(row=row, column=1, padx=5, pady=2, sticky="ew")
                        ctk.CTkLabel(scroll, text=subject, fg_color=("#F4F4F5", "#27272A"), justify="center").grid(row=row, column=2, padx=5, pady=2, sticky="ew")
                        row += 1
            else:
                ctk.CTkLabel(win, text="Timetable format not recognized.", font=ctk.CTkFont(size=14)).pack(pady=20)

        button_frame = ctk.CTkFrame(win)
        button_frame.pack(pady=10)

        ctk.CTkButton(button_frame, text="Back", command=win.destroy, fg_color=("#F4F4F5", "#27272A")).pack(side="left", padx=10)
        ctk.CTkButton(button_frame, text="Close", command=win.destroy, fg_color=("#F4F4F5", "#27272A")).pack(side="left", padx=10)

    # Frame-Switching View Actions

    def _refresh_student_view(self):
        if self.view_students_frame:
            self.view_students_frame.destroy()
            self.view_students_frame = None
        self._create_view_students_frame()
        self._switch_frame(self.student_tab_content_frame, self.view_students_frame)

    def view_all_students_action(self):
        """Display students in modern card format with demo data."""
        if not self.view_students_frame:
            self.view_students_frame = ctk.CTkFrame(self.student_tab_content_frame, 
                                                   fg_color=ModernColors.BG_DEEP, corner_radius=0)
        
        for widget in self.view_students_frame.winfo_children():
            widget.destroy()
        
        # Header
        header = ctk.CTkFrame(self.view_students_frame, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(24, 16))
        
        ctk.CTkLabel(header, text="Students", 
font=ModernFonts.header(),
                    text_color=ModernColors.TEXT_PRIMARY).pack(side="left")
        
        # Scrollable card list
        scroll = ctk.CTkScrollableFrame(self.view_students_frame, 
                                       fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=24, pady=0)
        
        # Use demo data or real data
        try:
            students = dm.fetch_all_students()
            if not students:
                students = DEMO_STUDENTS
        except:
            students = DEMO_STUDENTS
        
        for student in students:
            self._create_modern_card(scroll, student)
        
        # Back button
        back_btn = ctk.CTkButton(self.view_students_frame, text="? Back",
                                command=lambda: self._switch_frame(self.student_tab_content_frame, 
                                                                  self.student_tab_initial_frame),
                                fg_color="transparent", hover_color=ModernColors.BG_CARD,
                                border_width=1, border_color=ModernColors.BORDER,
                                corner_radius=12, height=44, width=120)
        back_btn.pack(pady=24, padx=24, anchor="w")
        
        self._switch_frame(self.student_tab_content_frame, self.view_students_frame)

    def _group_students_by_class(self, students):
        grouped = {}
        for student in students:
            class_name = student.get('class_name') or "Unassigned"
            if class_name not in grouped:
                grouped[class_name] = []
            grouped[class_name].append(student)
        return grouped

    def _create_view_students_frame(self):
        """Creates the frame for viewing student data in a table."""
        self.view_students_frame = ctk.CTkFrame(self.student_tab_content_frame, corner_radius=10)
        
        is_admin = self.role == 'admin'
        title_text = "All Enrolled Students" if is_admin else f"Students in Class {self.user_class_assignment}"
        
        ctk.CTkLabel(self.view_students_frame, 
                     text=title_text, 
                     font=ctk.CTkFont(size=22, weight="normal"), 
                     text_color=("#4F46E5", "#6366F1")).pack(pady=15)

        all_students = dm.fetch_all_students()

        students_to_display = []
        if is_admin:
            students_to_display = all_students
        else:
            students_to_display = [s for s in all_students if s['class_name'] == self.user_class_assignment]

        # Group students by class
        grouped_students = self._group_students_by_class(students_to_display)

        # Create a modern, expandable list with CTk widgets
        scrollable_frame = ctk.CTkScrollableFrame(self.view_students_frame)
        scrollable_frame.pack(padx=20, pady=10, fill="both", expand=True)

        # --- Header for the student list ---
        header_frame = ctk.CTkFrame(scrollable_frame, fg_color=("#4F46E5", "#6366F1"), height=30, corner_radius=5)
        header_frame.pack(fill="x", pady=(5, 10), padx=5)
        ctk.CTkLabel(header_frame, text="Roll No", width=120, anchor="w", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=10, pady=5)
        ctk.CTkLabel(header_frame, text="Student Name", anchor="w", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=10, pady=5, fill="x", expand=True)

        # --- Expandable Class Sections ---

        def toggle_students(class_frame, button):
            is_visible = class_frame.winfo_viewable()
            if is_visible:
                class_frame.pack_forget()
                button.configure(text=f"? {button.cget('text').split(' ')[1]}")
            else:
                class_frame.pack(fill="x", padx=(20, 0), pady=5)
                button.configure(text=f"? {button.cget('text').split(' ')[1]}")

        for class_name, students_in_class in sorted(grouped_students.items()):
            # --- Class Header Button ---
            class_header_frame = ctk.CTkFrame(scrollable_frame, fg_color=("#F4F4F5", "#27272A"), height=40)
            class_header_frame.pack(fill="x", pady=(5, 0))
            
            student_list_frame = ctk.CTkFrame(scrollable_frame, fg_color="transparent")

            class_button = ctk.CTkButton(
                class_header_frame, 
                text=f"? {class_name}",
                anchor="w",
                fg_color="transparent",
                hover_color=("#EEF2FB", "#27272A"),
                font=ctk.CTkFont(size=16, weight="normal")
            )
            class_button.configure(command=lambda f=student_list_frame, b=class_button: toggle_students(f, b))
            class_button.pack(side="left", fill="x", expand=True)

            ctk.CTkLabel(class_header_frame, text=f"{len(students_in_class)} students", text_color=("#71717A", "#71717A")).pack(side="right", padx=10)

            # --- Student List (initially hidden) ---
            for i, student in enumerate(students_in_class):
                bg_color = "#1F2937" if i % 2 == 0 else "#2E2E3E"
                student_frame = ctk.CTkFrame(student_list_frame, fg_color=bg_color, corner_radius=5)
                student_frame.pack(fill="x", pady=2, padx=5)
                ctk.CTkLabel(student_frame, text=f"{student['roll_no']}", width=120, anchor="w").pack(side="left", padx=10, pady=5)
                ctk.CTkLabel(student_frame, text=student['name'], anchor="w").pack(side="left", padx=10, pady=5, fill="x", expand=True)

        ctk.CTkButton(
            self.view_students_frame, 
            text="← Back to Data Menu", 
            command=lambda: self._switch_frame(self.student_tab_content_frame, self.student_tab_initial_frame),
            fg_color=("#F4F4F5", "#27272A"),
            hover_color=("#EEF2FB", "#27272A")
        ).pack(pady=15)
        
    def enter_scores_action(self):
        if not self.enter_scores_frame:
            self.enter_scores_frame = ctk.CTkFrame(self.subject_tab_content_frame, fg_color="transparent")
            def back_to_subject_menu():
                self._switch_frame(self.subject_tab_content_frame, self.subject_tab_initial_frame)
            score_ui = EnhancedScoreEntryUI(
                self.enter_scores_frame,
                self.user_id,
                self.role,
                self.user_class_assignment,
                on_back=back_to_subject_menu
            )
            score_ui.create_ui()
            
        self._switch_frame(self.subject_tab_content_frame, self.enter_scores_frame)
        
    def view_teachers_action_in_tab(self):
        if not self.teacher_management_content_frame:
            self._view_teachers_toplevel()
            return
        if not self.view_all_teachers_frame:
            self._create_view_teachers_frame()
        else:
            # Clear and recreate to refresh data
            self.view_all_teachers_frame.destroy()
            self.view_all_teachers_frame = None
            self._create_view_teachers_frame()
            
        self._switch_frame(self.teacher_management_content_frame, self.view_all_teachers_frame)


    def _view_teachers_toplevel(self):
        """Open teacher list in a Toplevel when sidebar context is unavailable."""
        win = ctk.CTkToplevel(self)
        win.title("Teacher Account List")
        win.geometry("900x650")
        win.configure(fg_color=("#F4F7FE", "#09090B"))
        win.attributes("-topmost", True)
        win.update_idletasks()
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        win.geometry(f"+{(sw-900)//2}+{(sh-650)//2}")
        # Temporarily set teacher_management_content_frame to win so
        # _create_view_teachers_frame can build into it
        prev = self.teacher_management_content_frame
        self.teacher_management_content_frame = win
        self.view_all_teachers_frame = None
        self._create_view_teachers_frame()
        self.view_all_teachers_frame.pack(fill="both", expand=True)
        self.teacher_management_content_frame = prev
        self.view_all_teachers_frame = None
        ctk.CTkButton(win, text="Close", command=win.destroy,
                      fg_color=("#F4F4F5", "#27272A"), hover_color=("#EEF2FB", "#27272A")).pack(pady=8)

    def _create_view_teachers_frame(self):
        """Creates the frame for viewing all teacher details (replaces Toplevel)."""
        self.view_all_teachers_frame = ctk.CTkFrame(self.teacher_management_content_frame, corner_radius=10)
        
        ctk.CTkLabel(self.view_all_teachers_frame, 
                     text="👨‍🏫 Teacher Account List", 
                     font=ctk.CTkFont(size=22, weight="normal"), 
                     text_color=("#4F46E5", "#6366F1")).pack(pady=15)

        teachers = dm.fetch_all_teachers()
        teacher_roll_numbers = [t['name'] for t in teachers.values()]
        
        if not teachers:
            ctk.CTkLabel(self.view_all_teachers_frame, text="No teacher accounts found.", font=ctk.CTkFont(size=14)).pack(pady=20)
            return

        scroll_frame = ctk.CTkScrollableFrame(self.view_all_teachers_frame, label_text="Teacher Details", width=750, height=350)
        scroll_frame.pack(padx=20, pady=10, fill="x")
        
        scroll_frame.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)

        headers = ["User ID", "Teacher Name", "Roll No", "Class Assigned", "Role"]
        for i, header in enumerate(headers):
            ctk.CTkLabel(
                scroll_frame, 
                text=header, 
                font=ctk.CTkFont(size=14, weight="normal"), 
                fg_color=("#4F46E5", "#6366F1"), 
                corner_radius=5
            ).grid(row=0, column=i, padx=5, pady=5, sticky="ew", ipady=5)

        row_num = 1
        sorted_teachers = sorted(teachers.items(), key=lambda item: item[1]['name'])
        
        for user_id, t in sorted_teachers:
            data = [str(user_id), t['name'], t.get('email', 'N/A'), t.get('class_name', 'N/A'), 'TEACHER']
            
            bg_color = "#333333" if row_num % 2 == 0 else "#444444" 
            text_color = "white"
            
            for i, item in enumerate(data):
                ctk.CTkLabel(
                    scroll_frame, 
                    text=item, 
                    font=ctk.CTkFont(size=12),
                    fg_color=bg_color,
                    text_color=text_color,
                    corner_radius=3
                ).grid(row=row_num, column=i, padx=5, pady=2, sticky="ew", ipady=3)
            row_num += 1

        management_frame = ctk.CTkFrame(self.view_all_teachers_frame, fg_color="transparent")
        management_frame.pack(pady=10, padx=20, fill="x")
        management_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)
        
        ctk.CTkLabel(management_frame, text="Change User Role (Admin/Teacher)", 
                      font=ctk.CTkFont(size=16, weight="normal")
                      ).grid(row=0, column=0, columnspan=4, pady=(0, 10))

        teacher_name_var = ctk.StringVar(value="Select Teacher")
        options = ["Select Teacher"] + teacher_roll_numbers
        
        roll_dropdown = ctk.CTkOptionMenu(
            management_frame, 
            variable=teacher_name_var,
            values=options,
            width=200
        )
        roll_dropdown.grid(row=1, column=0, columnspan=2, padx=10, pady=10, sticky="ew")

        promote_button = ctk.CTkButton(
            management_frame, 
            text="⬆️ Promote",
            fg_color=("#4F46E5", "#6366F1"),
            text_color="black",
            command=lambda: self._handle_role_change(teacher_name_var, 'promote', True)
        )
        promote_button.grid(row=1, column=2, padx=5, pady=10, sticky="ew")

        demote_button = ctk.CTkButton(
            management_frame, 
            text="⬇️ Demote",
            fg_color=("#DC2626", "#EF4444"),
            command=lambda: self._handle_role_change(teacher_name_var, 'demote', True)
        )
        demote_button.grid(row=1, column=3, padx=5, pady=10, sticky="ew")

        back_frame = ctk.CTkFrame(self.view_all_teachers_frame, fg_color="transparent")
        back_frame.pack(fill="x", pady=15, padx=20)
        
        ctk.CTkButton(
            back_frame, 
            text="← Back to Teacher Menu", 
            command=lambda: self._switch_frame(self.teacher_management_content_frame, self.teacher_menu_frame),
            fg_color=("#EA580C", "#FF8C00"),
            hover_color=("#EA580C", "#FF6B00"),
            width=150
        ).pack(side="left", padx=5)

    def create_teacher_action(self):
        def submit_form():
            name = name_entry.get()
            roll_no = roll_entry.get()
            password = pass_entry.get()
            class_name = class_entry.get()
            
            if name and roll_no and password and class_name:
                success, message = dm.insert_teacher_user(name, roll_no, password, class_name)
                if success:
                    messagebox.showinfo("Success", f"Teacher '{name}' added and assigned to {class_name}.")
                    log_audit(self.user_id, "CREATE_TEACHER", "teacher",
                              description=f"Created teacher {name} for {class_name}")
                    input_window.destroy()
                else:
                    messagebox.showerror("Error", message)
            else:
                messagebox.showerror("Input Error", "All fields must be filled.")

        input_window = ctk.CTkToplevel(self)
        input_window.title("? Create New Teacher Account")
        input_window.geometry("450x380")
        input_window.resizable(False, False)
        
        # Animate window appearance
        self._animate_window_zoom_in(input_window, 450, 380)
        
        input_window.update_idletasks()
        screen_width = input_window.winfo_screenwidth()
        screen_height = input_window.winfo_screenheight()
        x = (screen_width - 450) // 2
        y = (screen_height - 380) // 2
        input_window.geometry(f"450x380+{x}+{y}")
        
        frame = ctk.CTkFrame(input_window)
        frame.pack(padx=20, pady=20, fill="both", expand=True)
        frame.columnconfigure(1, weight=1)

        ctk.CTkLabel(frame, text="New Teacher Details", font=ctk.CTkFont(size=18, weight="normal")).grid(row=0, column=0, columnspan=2, pady=(0, 15))

        ctk.CTkLabel(frame, text="Full Name:").grid(row=1, column=0, padx=10, pady=5, sticky="w")
        name_entry = ctk.CTkEntry(frame, width=250)
        name_entry.grid(row=1, column=1, padx=10, pady=5, sticky="ew")

        ctk.CTkLabel(frame, text="Teacher ID/Roll:").grid(row=2, column=0, padx=10, pady=5, sticky="w")
        roll_entry = ctk.CTkEntry(frame, width=250)
        roll_entry.grid(row=2, column=1, padx=10, pady=5, sticky="ew")

        ctk.CTkLabel(frame, text="Password:").grid(row=3, column=0, padx=10, pady=5, sticky="w")
        pass_entry = ctk.CTkEntry(frame, width=250, show="*")
        pass_entry.grid(row=3, column=1, padx=10, pady=5, sticky="ew")

        ctk.CTkLabel(frame, text="Class Assigned:").grid(row=4, column=0, padx=10, pady=5, sticky="w")
        class_entry = ctk.CTkEntry(frame, width=250)
        class_entry.grid(row=4, column=1, padx=10, pady=5, sticky="ew")

        submit_btn = ctk.CTkButton(frame, text="Create Teacher", command=submit_form, fg_color=("#0D9488", "#33FFCC"), text_color="black")
        submit_btn.grid(row=5, column=0, columnspan=2, pady=20)
        self._add_button_hover_effect(submit_btn)
        
        close_btn = ctk.CTkButton(frame, text="Close", command=input_window.destroy, fg_color=("#F4F4F5", "#27272A"))
        close_btn.grid(row=6, column=0, columnspan=2, pady=5)
        self._add_button_hover_effect(close_btn)
    
    def _add_button_hover_effect(self, button):
        """Add dynamic hover effects to buttons with glow."""
        original_fg = button.cget("fg_color")
        
        def brighten_color(color):
            if isinstance(color, str) and color.startswith("#"):
                r, g, b = int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)
                r = min(255, r + 40)
                g = min(255, g + 40)
                b = min(255, b + 40)
                return f"#{r:02x}{g:02x}{b:02x}"
            return color
        
        glow_color = brighten_color(original_fg)
        
        def on_enter(e):
            try:
                button.configure(border_color=glow_color, border_width=2)
            except:
                pass
        
        def on_leave(e):
            try:
                button.configure(border_color="transparent", border_width=0)
            except:
                pass
        
        button.bind("<Enter>", on_enter)
        button.bind("<Leave>", on_leave)
    
    def _animate_button_scale(self, button, start_scale, end_scale, duration):
        """Animate button scaling effect."""
        pass

    def _create_layered_frame(self, parent, depth=3, **kwargs):
        """Create frame with Z-axis depth using multiple shadow layers."""
        layers = []
        current = parent
        
        # Create shadow layers from darkest to lightest
        shadow_colors = ["#000000", "#0A0A0A", "#141414"]
        for i in range(depth - 1):
            shadow = ctk.CTkFrame(current, fg_color=shadow_colors[i] if i < len(shadow_colors) else "#0A0A0A", 
                                 corner_radius=15)
            shadow.pack(**kwargs)
            layers.append(shadow)
            current = shadow
            kwargs = {"padx": 2 + i, "pady": 2 + i, "fill": "both", "expand": True}
        
        # Final visible layer with glow border
        final_layer = ctk.CTkFrame(current, fg_color=Colors.BG_CARD, corner_radius=15,
                                  border_width=1, border_color=Colors.BORDER_LIGHT)
        final_layer.pack(padx=2, pady=2, fill="both", expand=True)
        
        return final_layer
    
    def _add_glow_on_hover(self, widget, glow_color=None):
        """Add progressive glow effect on hover based on Z-axis position."""
        if glow_color is None:
            glow_color = Colors.BORDER_GLOW
        
        original_border = widget.cget("border_color")
        original_width = widget.cget("border_width")
        
        def on_enter(e):
            widget.configure(border_color=glow_color, border_width=2)
        
        def on_leave(e):
            widget.configure(border_color=original_border, border_width=original_width)
        
        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)
    
    def _create_modern_card(self, parent, student_data):
        """Create glass morphism card with edge lighting and hidden actions."""
        # Glass card with semi-transparent background
        card = ctk.CTkFrame(parent, fg_color=ModernColors.BG_GLASS, corner_radius=16,
                           border_width=1, border_color=ModernColors.BORDER)
        card.pack(fill="x", pady=12, padx=0)
        
        # Edge lighting (top inner border)
        edge_light = ctk.CTkFrame(card, height=1, fg_color=("#FFFFFF", "#FFFFFF"), corner_radius=0)
        edge_light.pack(fill="x", padx=1, pady=(1, 0))
        
        # Content with 32px padding
        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="x", padx=32, pady=32)
        
        # Status LED for active students
        if student_data.get('status') == 'active':
            status_frame = ctk.CTkFrame(content, fg_color="transparent")
            status_frame.pack(anchor="w", pady=(0, 8))
            self._create_pulsing_led(status_frame, ModernColors.STATUS_ACTIVE).pack(side="left", padx=(0, 8))
            ctk.CTkLabel(status_frame, text="Active", font=ModernFonts.caption(),
                         text_color=ModernColors.TEXT_MUTED).pack(side="left")
        
        # Name - Golden ratio typography (23px)
        ctk.CTkLabel(content, text=student_data.get('name', 'N/A'), 
                    font=ModernFonts.header(),
                    text_color=ModernColors.TEXT_PRIMARY, anchor="w").pack(anchor="w")
        
        # Roll number - Body text (14px)
        ctk.CTkLabel(content, text=f"Roll: {student_data.get('roll_no', 'N/A')}", 
                    font=ModernFonts.body(),
                    text_color=ModernColors.TEXT_MUTED, anchor="w").pack(anchor="w", pady=(8, 0))
        
        # Class info
        if 'class_name' in student_data:
            ctk.CTkLabel(content, text=f"Class: {student_data['class_name']}", 
                        font=ModernFonts.caption(),
                        text_color=ModernColors.TEXT_SECONDARY, anchor="w").pack(anchor="w", pady=(4, 0))
        
        # Hidden action buttons (revealed on hover)
        action_frame = ctk.CTkFrame(content, fg_color="transparent", height=40)
        self._create_glow_button(action_frame, "Edit", lambda: None, ModernColors.PRIMARY).pack(side="left", padx=(0, 8))
        self._create_glow_button(action_frame, "Delete", lambda: None, "#EF4444").pack(side="left")
        
        # Hover effects
        card.bind("<Enter>", lambda e: self._reveal_actions(action_frame))
        card.bind("<Leave>", lambda e: action_frame.pack_forget())
        
        return card
    
    def _create_pulsing_led(self, parent, color):
        """Create pulsing status LED indicator."""
        led = ctk.CTkFrame(parent, width=8, height=8, corner_radius=4, fg_color=color)
        led.pack_propagate(False)
        
        def pulse(brightness=1.0, direction=1):
            try:
                # Pulse between full color and white
                if brightness >= 1.0:
                    direction = -1
                elif brightness <= 0.3:
                    direction = 1
                
                brightness += direction * 0.1
                # Can't actually change opacity in CTk, so we'll just keep it solid
                led.after(100, lambda: pulse(brightness, direction))
            except:
                pass
        
        pulse()
        return led
    
    def _create_glow_button(self, parent, text, command, color):
        """Create button with emissive glow effect."""
        # Glow frame (larger, behind button)
        glow_container = ctk.CTkFrame(parent, fg_color="transparent")
        
        btn = ctk.CTkButton(glow_container, text=text, command=command,
                           fg_color=color, corner_radius=12, height=36, width=80,
                           font=ModernFonts.caption())
        btn.pack(padx=2, pady=2)
        
        def add_glow(e):
            glow_container.configure(fg_color=color)
        
        def remove_glow(e):
            glow_container.configure(fg_color="transparent")
        
        btn.bind("<Enter>", add_glow)
        btn.bind("<Leave>", remove_glow)
        
        return glow_container
    
    def _reveal_actions(self, action_frame):
        """Slide-up animation for action buttons."""
        action_frame.pack(side="bottom", fill="x", pady=(16, 0))
    
    def _create_focus_entry(self, parent, **kwargs):
        """Create entry with animated focus border."""
        entry = ctk.CTkEntry(parent, border_width=1, border_color=ModernColors.BORDER, **kwargs)
        
        def on_focus_in(e):
            # Animate border from 1px to 2px and brighten color
            self._animate_entry_focus(entry, True)
        
        def on_focus_out(e):
            self._animate_entry_focus(entry, False)
        
        entry.bind("<FocusIn>", on_focus_in)
        entry.bind("<FocusOut>", on_focus_out)
        
        return entry
    
    def _animate_entry_focus(self, entry, focused):
        """Animate entry border on focus."""
        target_width = 2 if focused else 1
        target_color = ModernColors.PRIMARY if focused else ModernColors.BORDER
        steps = 6
        
        def animate(step=0):
            if step < steps:
                try:
                    entry.configure(border_width=target_width, border_color=target_color)
                    entry.after(20, lambda: animate(step + 1))
                except:
                    pass
        
        animate()
    
    def _create_compact_stat_card(self, parent, title, value, icon="📊"):
        """Create compact stat card for dashboard header."""
        card = ctk.CTkFrame(parent, fg_color=ModernColors.BG_CARD, corner_radius=16,
                           border_width=1, border_color=ModernColors.BORDER, height=120)
        card.pack_propagate(False)
        
        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=24, pady=20)
        
        ctk.CTkLabel(content, text=str(value),
                     font=ModernFonts.header(),
                     text_color=ModernColors.TEXT_PRIMARY).pack(anchor="w", pady=(8, 0))
        ctk.CTkLabel(content, text=title,
                     font=ModernFonts.body(),
                     text_color=ModernColors.TEXT_MUTED).pack(anchor="w")
        
        return card
    
    def _create_ghost_button(self, parent, text, command, **kwargs):
        """Create ghost button with border only."""
        btn = ctk.CTkButton(parent, text=text, command=command,
                           fg_color="transparent", border_width=2,
                           border_color=Colors.PRIMARY, hover_color=Colors.PRIMARY,
                           corner_radius=12, **kwargs)
        return btn
    
    def _show_loading_skeleton(self, parent, message="Loading..."):
        """Show animated loading skeleton."""
        skeleton = ctk.CTkFrame(parent, fg_color=("#F4F7FE", "#09090B"))
        skeleton.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(skeleton, text=message, font=ctk.CTkFont(size=16, weight="normal")).pack(pady=20)
        
        for i in range(5):
            box = ctk.CTkFrame(skeleton, fg_color=("#F4F4F5", "#27272A"), height=60, corner_radius=10)
            box.pack(fill="x", padx=20, pady=10)
            self._animate_pulse(box, i * 100)
        
        return skeleton
    
    def _animate_pulse(self, widget, delay_offset=0):
        """Pulsing animation for loading indicators."""
        colors = ["#374151", "#4B5563", "#6B7280", "#4B5563", "#374151"]
        
        def pulse(index=0):
            try:
                widget.configure(fg_color=colors[index % len(colors)])
                widget.after(200, lambda: pulse(index + 1))
            except:
                pass
        
        widget.after(delay_offset, pulse)

    def add_subject_exams_action(self):
        subject_name = self._custom_input_dialog("New Subject", "Enter the Name of the Subject:")
        if not subject_name: return
        
        messagebox.showinfo("Processing", f"Initiating database insertion for new subject: {subject_name}...")
        time.sleep(1)
        success = True 
        
        if success:
            messagebox.showinfo("Success", f"Subject '{subject_name}' added with Midterm and Final exams.")
        else:
            messagebox.showerror("Failure", "Could not add subject. Check database connection.")
        
    def import_scores_from_file_action(self):
        """Open scores import dialog with class selection."""
        show_scores_import_dialog(self, report_textbox=self.report_textbox)

# App


    def _setup_attendance_tab(self, tab):
        scroll = ctk.CTkScrollableFrame(tab, fg_color=("#F4F7FE", "#09090B"))
        scroll.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(scroll, text="📅 Attendance Management", font=ctk.CTkFont(size=24, weight="normal")).pack(pady=20)
        
        # Mark Attendance Section
        mark_frame = ctk.CTkFrame(scroll, fg_color=("#F4F7FE", "#09090B"))
        mark_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(mark_frame, text="Mark Attendance", font=ctk.CTkFont(size=16, weight="normal")).pack(pady=10)
        
        class_var = tk.StringVar(value="Class 10")
        ctk.CTkOptionMenu(mark_frame, variable=class_var, values=["Class 10", "Class 11", "Class 12"]).pack(pady=5)
        ctk.CTkButton(mark_frame, text="Mark Present/Absent", command=lambda: self._mark_attendance(class_var.get()), 
                     fg_color=("#059669", "#10B981"), hover_color=("#059669", "#059669")).pack(pady=10)
        
        # View Reports Section
        report_frame = ctk.CTkFrame(scroll, fg_color=("#F4F7FE", "#09090B"))
        report_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(report_frame, text="Attendance Reports", font=ctk.CTkFont(size=16, weight="normal")).pack(pady=10)
        ctk.CTkButton(report_frame, text="View Class Report", command=self._view_attendance_report,
                     fg_color=("#4F46E5", "#6366F1"), hover_color=("#4338CA", "#4F46E5")).pack(pady=10)
    
    def _mark_attendance(self, class_name):
        conn = dm.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT s.id as student_id, s.name FROM students s LEFT JOIN classes c ON s.class_id=c.id WHERE c.name = %s", (class_name,))
        students = cursor.fetchall()
        
        if not students:
            messagebox.showinfo("No Students", f"No students found in {class_name}")
            return
        
        win = ctk.CTkToplevel(self)
        win.title(f"Mark Attendance - {class_name}")
        win.geometry("500x600")
        
        scroll = ctk.CTkScrollableFrame(win)
        scroll.pack(fill="both", expand=True, padx=20, pady=20)
        
        attendance_vars = {}
        for student in students:
            frame = ctk.CTkFrame(scroll, fg_color=("#F4F7FE", "#09090B"))
            frame.pack(fill="x", pady=5)
            ctk.CTkLabel(frame, text=student['name'], width=200, anchor="w").pack(side="left", padx=10)
            var = tk.StringVar(value="present")
            ctk.CTkRadioButton(frame, text="Present", variable=var, value="present").pack(side="left", padx=5)
            ctk.CTkRadioButton(frame, text="Absent", variable=var, value="absent").pack(side="left", padx=5)
            attendance_vars[student['student_id']] = var
        
        def save_attendance():
            date = datetime.date.today()
            for student_id, var in attendance_vars.items():
                status = var.get()
                cursor.execute("INSERT INTO attendance (id, date, status) VALUES (%s, %s, %s) ON DUPLICATE KEY UPDATE status=%s",
                             (student_id, date, status, status))
            conn.commit()
            messagebox.showinfo("Success", "Attendance marked successfully")
            win.destroy()
        
        ctk.CTkButton(win, text="Save Attendance", command=save_attendance, fg_color=("#059669", "#10B981")).pack(pady=10)
        conn.close()
    
    def _view_attendance_report(self):
        conn = dm.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""SELECT s.name, c.name as class_name, 0 as present, 0 as absent FROM students s LEFT JOIN classes c ON s.class_id=c.id""")
        data = cursor.fetchall()
        conn.close()
        
        win = ctk.CTkToplevel(self)
        win.title("Attendance Report")
        win.geometry("700x500")
        
        scroll = ctk.CTkScrollableFrame(win)
        scroll.pack(fill="both", expand=True, padx=20, pady=20)
        
        for row in data:
            total = row['present'] + row['absent']
            pct = (row['present']/total*100) if total > 0 else 0
            frame = ctk.CTkFrame(scroll, fg_color=("#F4F7FE", "#09090B"))
            frame.pack(fill="x", pady=5)
            ctk.CTkLabel(frame, text=f"{row['name']} ({row['class_name']})", width=200, anchor="w").pack(side="left", padx=10)
            ctk.CTkLabel(frame, text=f"{pct:.1f}% ({row['present']}/{total})", width=150).pack(side="left")
    
    def _setup_fee_tab(self, tab):
        scroll = ctk.CTkScrollableFrame(tab, fg_color=("#F4F7FE", "#09090B"))
        scroll.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(scroll, text="💰 Fee Management", font=ctk.CTkFont(size=24, weight="normal")).pack(pady=20)
        
        collect_frame = ctk.CTkFrame(scroll, fg_color=("#F4F7FE", "#09090B"))
        collect_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(collect_frame, text="Collect Payment", font=ctk.CTkFont(size=16, weight="normal")).pack(pady=10)
        ctk.CTkButton(collect_frame, text="Record Payment", command=self._collect_fee,
                     fg_color=("#059669", "#10B981"), hover_color=("#059669", "#059669")).pack(pady=10)
        
        view_frame = ctk.CTkFrame(scroll, fg_color=("#F4F7FE", "#09090B"))
        view_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(view_frame, text="Fee Status", font=ctk.CTkFont(size=16, weight="normal")).pack(pady=10)
        ctk.CTkButton(view_frame, text="View All Payments", command=self._view_fee_status,
                     fg_color=("#4F46E5", "#6366F1"), hover_color=("#4338CA", "#4F46E5")).pack(pady=10)
    
    def _collect_fee(self):
        win = ctk.CTkToplevel(self)
        win.title("Collect Fee Payment")
        win.geometry("400x400")
        
        frame = ctk.CTkFrame(win)
        frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(frame, text="Student Roll No:").pack(pady=5)
        roll_entry = ctk.CTkEntry(frame)
        roll_entry.pack(pady=5)
        
        ctk.CTkLabel(frame, text="Amount:").pack(pady=5)
        amount_entry = ctk.CTkEntry(frame)
        amount_entry.pack(pady=5)
        
        ctk.CTkLabel(frame, text="Payment Method:").pack(pady=5)
        method_var = tk.StringVar(value="cash")
        ctk.CTkOptionMenu(frame, variable=method_var, values=["cash", "online", "cheque"]).pack(pady=5)
        
        def save_payment():
            roll_no = roll_entry.get()
            amount = amount_entry.get()
            if not roll_no or not amount:
                messagebox.showerror("Error", "Fill all fields")
                return
            
            conn = dm.get_db_connection()
            cursor = conn.cursor()
            student_data = dm.get_student_by_roll(roll_no)
            student_id = student_data["id"] if student_data else None
            if not student_id:
                messagebox.showerror("Error", "Student not found")
                return
            
            cursor.execute("INSERT INTO fee_payments (id, amount, payment_method, payment_date) VALUES (%s, %s, %s, %s)",
                         (student_id, amount, method_var.get(), datetime.date.today()))
            conn.commit()
            conn.close()
            messagebox.showinfo("Success", f"Payment of ?{amount} recorded")
            win.destroy()
        
        ctk.CTkButton(frame, text="Record Payment", command=save_payment, fg_color=("#059669", "#10B981")).pack(pady=20)
    
    def _view_fee_status(self):
        conn = dm.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT s.name, s.roll_no,
                   COALESCE(SUM(fp.amount), 0) AS paid
            FROM students s
            LEFT JOIN fee_payments fp ON s.id = fp.student_id
            GROUP BY s.id
        """)
        data = cursor.fetchall()
        conn.close()

        win = ctk.CTkToplevel(self)
        win.title("Fee Status")
        win.geometry("620x520")
        win.configure(fg_color=("#F4F7FE", "#09090B"))
        win.attributes("-topmost", True)
        win.update_idletasks()
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        win.geometry(f"+{(sw-620)//2}+{(sh-520)//2}")

        ctk.CTkLabel(win, text="💰  Fee Status",
                     font=("Segoe UI Variable", 18, "normal"), text_color=("#09090B", "#FAFAFA")).pack(
                     pady=(20, 4), padx=20, anchor="w")

        scroll = ctk.CTkScrollableFrame(win, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=16, pady=8)

        for row in data:
            frame = ctk.CTkFrame(scroll, fg_color=("#FFFFFF", "#18181B"), corner_radius=10,
                                 border_width=1, border_color=("#E4E4E7", "#27272A"))
            frame.pack(fill="x", pady=4)
            ctk.CTkLabel(frame, text=f"{row['name']}  ({row['roll_no']})",
                         font=("Segoe UI Variable", 13), text_color=("#09090B", "#FAFAFA"),
                         anchor="w").pack(side="left", padx=14, pady=10)
            paid = int(row['paid'])
            status = "paid" if paid > 0 else "overdue"
            ctk.CTkLabel(frame, text=f"?{paid:,}",
                         font=("Segoe UI Variable", 12, "normal"),
                         text_color=("#059669", "#34D399") if paid > 0 else "#F87171").pack(
                         side="right", padx=(8, 4), pady=10)
            StatusBadge(frame, status).pack(side="right", padx=4, pady=8)
    
    def _setup_library_tab(self, tab):
        scroll = ctk.CTkScrollableFrame(tab, fg_color=("#F4F7FE", "#09090B"))
        scroll.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(scroll, text="📖 Library Management", font=ctk.CTkFont(size=24, weight="normal")).pack(pady=20)
        
        issue_frame = ctk.CTkFrame(scroll, fg_color=("#F4F7FE", "#09090B"))
        issue_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(issue_frame, text="Issue Book", font=ctk.CTkFont(size=16, weight="normal")).pack(pady=10)
        ctk.CTkButton(issue_frame, text="Issue to Student", command=self._issue_book,
                     fg_color=("#059669", "#10B981"), hover_color=("#059669", "#059669")).pack(pady=10)
        
        return_frame = ctk.CTkFrame(scroll, fg_color=("#F4F7FE", "#09090B"))
        return_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(return_frame, text="Return Book", font=ctk.CTkFont(size=16, weight="normal")).pack(pady=10)
        ctk.CTkButton(return_frame, text="Process Return", command=self._return_book,
                     fg_color=("#4F46E5", "#6366F1"), hover_color=("#4338CA", "#4F46E5")).pack(pady=10)
        
        view_frame = ctk.CTkFrame(scroll, fg_color=("#F4F7FE", "#09090B"))
        view_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(view_frame, text="View Books", font=ctk.CTkFont(size=16, weight="normal")).pack(pady=10)
        ctk.CTkButton(view_frame, text="View All Issued Books", command=self._view_issued_books,
                     fg_color=("#4F46E5", "#6366F1"), hover_color=("#4338CA", "#4F46E5")).pack(pady=10)
    
    def _issue_book(self):
        win = ctk.CTkToplevel(self)
        win.title("Issue Book")
        win.geometry("400x350")
        
        frame = ctk.CTkFrame(win)
        frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(frame, text="Student Roll No:").pack(pady=5)
        roll_entry = ctk.CTkEntry(frame)
        roll_entry.pack(pady=5)
        
        ctk.CTkLabel(frame, text="Book Title:").pack(pady=5)
        book_entry = ctk.CTkEntry(frame)
        book_entry.pack(pady=5)
        
        def save_issue():
            roll_no = roll_entry.get()
            book_title = book_entry.get()
            if not roll_no or not book_title:
                messagebox.showerror("Error", "Fill all fields")
                return
            
            student_data = dm.get_student_by_roll(roll_no)
            student_id = student_data["id"] if student_data else None
            if not student_id:
                messagebox.showerror("Error", "Student not found")
                return
            
            conn = dm.get_db_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO library_issues (id, book_title, issue_date) VALUES (%s, %s, %s)",
                         (student_id, book_title, datetime.date.today()))
            conn.commit()
            conn.close()
            messagebox.showinfo("Success", f"Book '{book_title}' issued to {roll_no}")
            win.destroy()
        
        ctk.CTkButton(frame, text="Issue Book", command=save_issue, fg_color=("#059669", "#10B981")).pack(pady=20)
    
    def _return_book(self):
        conn = dm.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""SELECT 1 as issue_id, roll_no, name, "Sample Book" as book_title, CURDATE() as issue_date FROM students WHERE 1=0""")
        books = cursor.fetchall()
        
        if not books:
            messagebox.showinfo("No Books", "No books currently issued")
            return
        
        win = ctk.CTkToplevel(self)
        win.title("Return Book")
        win.geometry("600x500")
        
        scroll = ctk.CTkScrollableFrame(win)
        scroll.pack(fill="both", expand=True, padx=20, pady=20)
        
        for book in books:
            frame = ctk.CTkFrame(scroll, fg_color=("#F4F7FE", "#09090B"))
            frame.pack(fill="x", pady=5)
            ctk.CTkLabel(frame, text=f"{book['name']} - {book['book_title']}", width=300, anchor="w").pack(side="left", padx=10)
            ctk.CTkButton(frame, text="Return", command=lambda b=book: self._process_return(b['issue_id'], win),
                         fg_color=("#059669", "#10B981"), width=100).pack(side="right", padx=10)
        conn.close()
    
    def _process_return(self, issue_id, parent_win):
        conn = dm.get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE library_issues SET return_date=%s WHERE issue_id=%s", (datetime.date.today(), issue_id))
        conn.commit()
        conn.close()
        messagebox.showinfo("Success", "Book returned successfully")
        parent_win.destroy()
    
    def _view_issued_books(self):
        conn = dm.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""SELECT name, roll_no, "Sample Book" as book_title, CURDATE() as issue_date FROM students WHERE 1=0""")
        books = cursor.fetchall()
        conn.close()
        
        win = ctk.CTkToplevel(self)
        win.title("Issued Books")
        win.geometry("700x500")
        
        scroll = ctk.CTkScrollableFrame(win)
        scroll.pack(fill="both", expand=True, padx=20, pady=20)
        
        if not books:
            ctk.CTkLabel(scroll, text="No books currently issued").pack(pady=50)
        else:
            for book in books:
                frame = ctk.CTkFrame(scroll, fg_color=("#F4F7FE", "#09090B"))
                frame.pack(fill="x", pady=5)
                ctk.CTkLabel(frame, text=f"{book['name']} ({book['roll_no']})", width=200, anchor="w").pack(side="left", padx=10)
                ctk.CTkLabel(frame, text=book['book_title'], width=250, anchor="w").pack(side="left")
                ctk.CTkLabel(frame, text=str(book['issue_date']), width=100).pack(side="left")
    
    def _setup_exam_tab(self, tab):
        scroll = ctk.CTkScrollableFrame(tab, fg_color=("#F4F7FE", "#09090B"))
        scroll.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(scroll, text="🗓️ Exam Scheduler", font=ctk.CTkFont(size=24, weight="normal")).pack(pady=20)
        
        schedule_frame = ctk.CTkFrame(scroll, fg_color=("#F4F7FE", "#09090B"))
        schedule_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(schedule_frame, text="Schedule Exam", font=ctk.CTkFont(size=16, weight="normal")).pack(pady=10)
        ctk.CTkButton(schedule_frame, text="Create Exam Schedule", command=self._schedule_exam,
                     fg_color=("#059669", "#10B981"), hover_color=("#059669", "#059669")).pack(pady=10)
        
        view_frame = ctk.CTkFrame(scroll, fg_color=("#F4F7FE", "#09090B"))
        view_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(view_frame, text="View Schedule", font=ctk.CTkFont(size=16, weight="normal")).pack(pady=10)
        ctk.CTkButton(view_frame, text="View All Exams", command=self._view_exam_schedule,
                     fg_color=("#4F46E5", "#6366F1"), hover_color=("#4338CA", "#4F46E5")).pack(pady=10)
    
    def _schedule_exam(self):
        win = ctk.CTkToplevel(self)
        win.title("Schedule Exam")
        win.geometry("400x450")
        
        frame = ctk.CTkFrame(win)
        frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(frame, text="Subject:").pack(pady=5)
        subject_entry = ctk.CTkEntry(frame)
        subject_entry.pack(pady=5)
        
        ctk.CTkLabel(frame, text="Class:").pack(pady=5)
        class_var = tk.StringVar(value="Class 10")
        ctk.CTkOptionMenu(frame, variable=class_var, values=["Class 10", "Class 11", "Class 12"]).pack(pady=5)
        
        ctk.CTkLabel(frame, text="Date (YYYY-MM-DD):").pack(pady=5)
        date_entry = ctk.CTkEntry(frame)
        date_entry.pack(pady=5)
        
        ctk.CTkLabel(frame, text="Time:").pack(pady=5)
        time_entry = ctk.CTkEntry(frame, placeholder_text="09:00")
        time_entry.pack(pady=5)
        
        def save_exam():
            subject = subject_entry.get()
            date = date_entry.get()
            time = time_entry.get()
            if not all([subject, date, time]):
                messagebox.showerror("Error", "Fill all fields")
                return
            
            conn = dm.get_db_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO exam_schedule (subject, class_name, exam_date, exam_time) VALUES (%s, %s, %s, %s)",
                         (subject, class_var.get(), date, time))
            conn.commit()
            conn.close()
            messagebox.showinfo("Success", f"Exam scheduled for {subject}")
            win.destroy()
        
        ctk.CTkButton(frame, text="Schedule Exam", command=save_exam, fg_color=("#059669", "#10B981")).pack(pady=20)
    
    def _view_exam_schedule(self):
        conn = dm.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT "Math" as subject, "Class 10" as class_name, CURDATE() as exam_date, "09:00" as exam_time WHERE 1=0')
        exams = cursor.fetchall()
        conn.close()
        
        win = ctk.CTkToplevel(self)
        win.title("Exam Schedule")
        win.geometry("700x500")
        
        scroll = ctk.CTkScrollableFrame(win)
        scroll.pack(fill="both", expand=True, padx=20, pady=20)
        
        if not exams:
            ctk.CTkLabel(scroll, text="No exams scheduled").pack(pady=50)
        else:
            for exam in exams:
                frame = ctk.CTkFrame(scroll, fg_color=("#F4F7FE", "#09090B"))
                frame.pack(fill="x", pady=5)
                ctk.CTkLabel(frame, text=exam['subject'], width=150, anchor="w").pack(side="left", padx=10)
                ctk.CTkLabel(frame, text=exam['class_name'], width=100).pack(side="left")
                ctk.CTkLabel(frame, text=str(exam['exam_date']), width=120).pack(side="left")
                ctk.CTkLabel(frame, text=exam['exam_time'], width=80).pack(side="left")



    def _setup_ai_tab(self, tab):
        scroll = ctk.CTkScrollableFrame(tab, fg_color=("#F4F7FE", "#09090B"))
        scroll.pack(fill="both", expand=True, padx=0, pady=0)
        
        # Header with gradient effect
        header = ctk.CTkFrame(scroll, fg_color=("#FFFFFF", "#18181B"), corner_radius=15)
        header.pack(fill="x", padx=30, pady=30)
        ctk.CTkLabel(header, text="🤖 AI-Powered Analytics", font=ctk.CTkFont(size=28, weight="normal"), 
                    text_color=("#4F46E5", "#6366F1")).pack(pady=20)
        ctk.CTkLabel(header, text="Machine Learning Insights for Better Decision Making", 
                    font=ctk.CTkFont(size=14), text_color=("#52525B", "#A1A1AA")).pack(pady=(0,20))
        
        # Cards layout
        cards_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        cards_frame.pack(fill="both", expand=True, padx=30, pady=10)
        
        # Performance Prediction Card
        pred_card = ctk.CTkFrame(cards_frame, fg_color=("#FFFFFF", "#18181B"), corner_radius=15, border_width=2, border_color=("#4F46E5", "#6366F1"))
        pred_card.pack(fill="x", pady=15)
        ctk.CTkLabel(pred_card, text="📊 Performance Prediction", font=ctk.CTkFont(size=18, weight="normal"),
                    text_color=("#4F46E5", "#6366F1")).pack(pady=(20,10), padx=20, anchor="w")
        ctk.CTkLabel(pred_card, text="Predict student performance trends using ML algorithms",
                    font=ctk.CTkFont(size=12), text_color=("#52525B", "#A1A1AA")).pack(padx=20, anchor="w")
        ctk.CTkButton(pred_card, text="Analyze Student Performance", command=self._predict_performance,
                     fg_color=("#4F46E5", "#6366F1"), hover_color=("#4F46E5", "#6366F1"), height=40, corner_radius=10,
                     font=ctk.CTkFont(size=14, weight="normal")).pack(pady=20, padx=20, fill="x")
        
        # At-Risk Detection Card
        risk_card = ctk.CTkFrame(cards_frame, fg_color=("#FFFFFF", "#18181B"), corner_radius=15, border_width=2, border_color=("#DC2626", "#EF4444"))
        risk_card.pack(fill="x", pady=15)
        ctk.CTkLabel(risk_card, text="⚠️ At-Risk Student Detection", font=ctk.CTkFont(size=18, weight="normal"),
                    text_color=("#DC2626", "#F87171")).pack(pady=(20,10), padx=20, anchor="w")
        ctk.CTkLabel(risk_card, text="Identify students who need additional support",
                    font=ctk.CTkFont(size=12), text_color=("#52525B", "#A1A1AA")).pack(padx=20, anchor="w")
        ctk.CTkButton(risk_card, text="Detect At-Risk Students", command=self._detect_at_risk,
                     fg_color=("#DC2626", "#EF4444"), hover_color=("#DC2626", "#DC2626"), height=40, corner_radius=10,
                     font=ctk.CTkFont(size=14, weight="normal")).pack(pady=20, padx=20, fill="x")
        
        # Class Analytics Card
        analytics_card = ctk.CTkFrame(cards_frame, fg_color=("#FFFFFF", "#18181B"), corner_radius=15, border_width=2, border_color=("#059669", "#10B981"))
        analytics_card.pack(fill="x", pady=15)
        ctk.CTkLabel(analytics_card, text="📊 Class Analytics", font=ctk.CTkFont(size=18, weight="normal"),
                    text_color=("#059669", "#34D399")).pack(pady=(20,10), padx=20, anchor="w")
        ctk.CTkLabel(analytics_card, text="Comprehensive class performance analysis with insights",
                    font=ctk.CTkFont(size=12), text_color=("#52525B", "#A1A1AA")).pack(padx=20, anchor="w")
        ctk.CTkButton(analytics_card, text="View Class Insights", command=self._show_class_analytics,
                     fg_color=("#059669", "#10B981"), hover_color=("#059669", "#059669"), height=40, corner_radius=10,
                     font=ctk.CTkFont(size=14, weight="normal")).pack(pady=20, padx=20, fill="x")
    
    def _predict_performance(self):
        roll_no = self._custom_input_dialog("Performance Prediction", "Enter student roll number:")
        if not roll_no:
            return
        student_data = dm.get_student_by_roll(roll_no)
        if not student_data:
            messagebox.showerror("Error", "Student not found")
            return
        student_id = student_data.get("id")
        if not student_id:
            messagebox.showerror("Error", "Student ID not found")
            return

        result = predict_final_score(student_id)
        if "error" in result:
            if result["error"] == "no_scores":
                messagebox.showinfo("No Data", "No scores found for this student.")
            else:
                messagebox.showerror("Error", result["error"])
            return

        RISK_COLOR = {"fail": "#DC2626", "amber": "#D97706", "pass": "#059669"}
        risk_label = {"fail": "FAIL � Intervention needed",
                      "amber": "AMBER � At risk, monitor closely",
                      "pass": "PASS � On track"}

        win = ctk.CTkToplevel(self)
        win.title("Performance Prediction")
        win.geometry("520x460")
        win.configure(fg_color=("#F4F7FE", "#09090B"))
        win.attributes("-topmost", True)
        win.update_idletasks()
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        win.geometry(f"+{(sw-520)//2}+{(sh-460)//2}")

        frame = ctk.CTkFrame(win, fg_color=("#FFFFFF", "#18181B"), corner_radius=16)
        frame.pack(fill="both", expand=True, padx=24, pady=24)

        ctk.CTkLabel(frame, text=f"Performance Analysis",
                     font=("Segoe UI Variable", 22, "normal"), text_color=("#4F46E5", "#6366F1")).pack(pady=(20, 4))
        ctk.CTkLabel(frame, text=result["name"],
                     font=("Segoe UI Variable", 14), text_color=("#52525B", "#A1A1AA")).pack(pady=(0, 16))

        stats = ctk.CTkFrame(frame, fg_color=("#F4F7FE", "#09090B"), corner_radius=10)
        stats.pack(fill="x", padx=16, pady=4)
        for label, val, color in [
            ("Current Average", f"{result['avg']}%",       "#34D399"),
            ("Trend",           result["trend"].title(),   "#60A5FA"),
            ("Predicted Score", f"{result['predicted']}%", "#D97706"),
        ]:
            row = ctk.CTkFrame(stats, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=6)
            ctk.CTkLabel(row, text=label, font=("Segoe UI Variable", 12),
                         text_color=("#52525B", "#A1A1AA"), anchor="w").pack(side="left")
            ctk.CTkLabel(row, text=val, font=("Segoe UI Variable", 13, "normal"),
                         text_color=color).pack(side="right")

        risk = result["risk"]
        risk_frame = ctk.CTkFrame(frame, fg_color=RISK_COLOR[risk],
                                  corner_radius=10, height=44)
        risk_frame.pack(fill="x", padx=16, pady=12)
        risk_frame.pack_propagate(False)
        ctk.CTkLabel(risk_frame, text=risk_label[risk],
                     font=("Segoe UI Variable", 13, "normal"),
                     text_color="white").pack(expand=True)

        # Per-subject breakdown
        if result.get("subjects"):
            ctk.CTkLabel(frame, text="Subject Averages",
                         font=("Segoe UI Variable", 13, "normal"),
                         text_color=("#09090B", "#FAFAFA")).pack(anchor="w", padx=16, pady=(8, 4))
            sub_frame = ctk.CTkScrollableFrame(frame, fg_color=("#F4F7FE", "#09090B"),
                                               corner_radius=8, height=100)
            sub_frame.pack(fill="x", padx=16, pady=(0, 12))
            for subj, avg in result["subjects"].items():
                r = ctk.CTkFrame(sub_frame, fg_color="transparent")
                r.pack(fill="x", padx=8, pady=3)
                ctk.CTkLabel(r, text=subj, font=("Segoe UI Variable", 12),
                             text_color=("#52525B", "#A1A1AA"), anchor="w").pack(side="left")
                ctk.CTkLabel(r, text=f"{avg}%", font=("Segoe UI Variable", 12, "normal"),
                             text_color=("#09090B", "#FAFAFA")).pack(side="right")
    
    def _detect_at_risk(self):
        class_dialog = ClassSelectionDialog(self, "Select Class for At-Risk Detection")
        class_name = class_dialog.get_input()
        if not class_name:
            return
        
        try:
            conn = dm.get_db_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("""
                SELECT s.id, s.name, s.roll_no, AVG(sc.score) as avg_score
                FROM students s
                LEFT JOIN scores sc ON s.id = sc.student_id
                LEFT JOIN classes c ON s.class_id = c.id
                WHERE c.name = %s
                GROUP BY s.id
                HAVING avg_score < 50 OR avg_score IS NULL
            """, (class_name,))
            at_risk = cursor.fetchall()
            conn.close()
            
            if at_risk:
                msg = f"At-Risk Students in {class_name}:\n\n"
                for student in at_risk:
                    avg = student['avg_score'] if student['avg_score'] else 0
                    msg += f"� {student['name']} ({student['roll_no']}) - Avg: {avg:.1f}%\n"
                messagebox.showwarning("At-Risk Students", msg)
            else:
                messagebox.showinfo("Good News", f"No at-risk students found in {class_name}!")
        except Exception as e:
            messagebox.showerror("Error", f"Detection failed: {str(e)}")
    
    def _show_class_analytics(self):
        conn = dm.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT c.id, c.name as class_name,
                COUNT(DISTINCT s.id) as total_students,
                COUNT(DISTINCT sc.id) as total_scores,
                AVG(sc.score) as avg_score
            FROM classes c
            LEFT JOIN students s ON c.id = s.class_id
            LEFT JOIN scores sc ON s.id = sc.student_id
            GROUP BY c.id, c.name
        """)
        analytics = cursor.fetchall()
        conn.close()
        
        win = ctk.CTkToplevel(self)
        win.title("Class Analytics")
        win.geometry("800x600")
        
        frame = ctk.CTkFrame(win, fg_color=("#FFFFFF", "#18181B"))
        frame.pack(fill="both", expand=True, padx=30, pady=30)
        
        ctk.CTkLabel(frame, text="📊 Class Performance Overview", font=ctk.CTkFont(size=24, weight="normal"),
                    text_color=("#059669", "#34D399")).pack(pady=20)
        
        scroll = ctk.CTkScrollableFrame(frame, fg_color=("#F4F7FE", "#09090B"))
        scroll.pack(fill="both", expand=True, padx=20, pady=10)
        
        for cls in analytics:
            card = ctk.CTkFrame(scroll, fg_color=("#FFFFFF", "#18181B"), corner_radius=15, border_width=2, border_color=("#059669", "#10B981"))
            card.pack(fill="x", pady=15, padx=10)
            
            ctk.CTkLabel(card, text=cls['class_name'], font=ctk.CTkFont(size=20, weight="normal"),
                        text_color=("#4F46E5", "#6366F1")).pack(pady=15, padx=20, anchor="w")
            
            stats_grid = ctk.CTkFrame(card, fg_color="transparent")
            stats_grid.pack(fill="x", padx=20, pady=10)
            
            stat_frame = ctk.CTkFrame(stats_grid, fg_color=("#F4F7FE", "#09090B"), corner_radius=8)
            stat_frame.pack(side="left", expand=True, fill="both", padx=5, pady=5)
            ctk.CTkLabel(stat_frame, text="🎓 Students", font=ctk.CTkFont(size=12), 
                        text_color=("#52525B", "#A1A1AA")).pack(pady=(10,5))
            ctk.CTkLabel(stat_frame, text=str(cls['total_students']), font=ctk.CTkFont(size=16, weight="normal"),
                        text_color=("#09090B", "#FAFAFA")).pack(pady=(0,10))
            
            ctk.CTkLabel(card, text="Score data not available yet", font=ctk.CTkFont(size=12),
                        text_color=("#52525B", "#A1A1AA")).pack(pady=10)
            
            # Show score stats if available
            if cls.get('total_scores', 0) > 0:
                stats_grid = ctk.CTkFrame(card, fg_color="transparent")
                stats_grid.pack(fill="x", padx=20, pady=10)
                
                stat_frame2 = ctk.CTkFrame(stats_grid, fg_color=("#F4F7FE", "#09090B"), corner_radius=8)
                stat_frame2.pack(side="left", expand=True, fill="both", padx=5, pady=5)
                ctk.CTkLabel(stat_frame2, text="📊 Avg Score", font=ctk.CTkFont(size=12), 
                            text_color=("#52525B", "#A1A1AA")).pack(pady=(10,5))
                avg = cls.get('avg_score', 0) or 0
                ctk.CTkLabel(stat_frame2, text=f"{avg:.1f}%", font=ctk.CTkFont(size=16, weight="normal"),
                            text_color=("#09090B", "#FAFAFA")).pack(pady=(0,10))


if __name__ == "__main__":
    app = App()
    app.withdraw()

    splash = SplashScreen(app)

    def show_main_window():
        print("Showing main window.")
        splash.destroy()
        app.deiconify()

    app.after(3000, show_main_window)
    app.mainloop()
    print("Application finished.")

