"""
setup_wizard.py
5-step onboarding wizard: school name → classes → subjects → admin → done.
Generates classes, subjects, and admin account automatically.
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
import core.data_manager as dm

BG    = "#0B0B0F"
CARD  = "#1A1A1F"
GLASS = "#1E1E2C"
P     = "#4F46E5"
PH    = "#4338CA"
T1    = "#F9FAFB"
T2    = "#9CA3AF"
T3    = "#6B7280"
BORDER = "#2D2D32"


class SetupWizard(ctk.CTkToplevel):
    STEPS = [
        "School Info",
        "Classes",
        "Subjects",
        "Admin Account",
        "Finish",
    ]

    def __init__(self, parent, on_complete=None):
        super().__init__(parent)
        self.title("School Setup Wizard")
        self.geometry("560x520")
        self.resizable(False, False)
        self.configure(fg_color=BG)
        self.attributes("-topmost", True)
        self.grab_set()
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw-560)//2}+{(sh-520)//2}")

        self._on_complete = on_complete
        self._step = 0
        self._data: dict = {}

        # ── Progress bar ──────────────────────────────────────────────────────
        prog_frame = ctk.CTkFrame(self, fg_color=CARD, corner_radius=0, height=56)
        prog_frame.pack(fill="x")
        prog_frame.pack_propagate(False)
        self._step_labels = []
        for i, name in enumerate(self.STEPS):
            lbl = ctk.CTkLabel(prog_frame, text=f"{i+1}. {name}",
                               font=("Segoe UI Emoji", 11), text_color=T3)
            lbl.pack(side="left", expand=True, pady=16)
            self._step_labels.append(lbl)

        # ── Content area ──────────────────────────────────────────────────────
        self._content = ctk.CTkFrame(self, fg_color="transparent")
        self._content.pack(fill="both", expand=True, padx=40, pady=24)

        # ── Nav buttons ───────────────────────────────────────────────────────
        nav = ctk.CTkFrame(self, fg_color=CARD, corner_radius=0, height=60)
        nav.pack(fill="x", side="bottom")
        nav.pack_propagate(False)
        self._back_btn = ctk.CTkButton(nav, text="← Back", width=110, height=36,
                                       fg_color="transparent", border_width=1,
                                       border_color=BORDER, hover_color="#25252A",
                                       font=("Segoe UI Emoji", 13), command=self._back)
        self._back_btn.pack(side="left", padx=16, pady=12)
        self._next_btn = ctk.CTkButton(nav, text="Next →", width=110, height=36,
                                       fg_color=P, hover_color=PH,
                                       font=("Segoe UI Emoji", 13), command=self._next)
        self._next_btn.pack(side="right", padx=16, pady=12)

        self._render_step()

    # ── Navigation ────────────────────────────────────────────────────────────
    def _next(self):
        if not self._collect():
            return
        if self._step < len(self.STEPS) - 1:
            self._step += 1
            self._render_step()
        else:
            self._finish()

    def _back(self):
        if self._step > 0:
            self._step -= 1
            self._render_step()

    # ── Render each step ─────────────────────────────────────────────────────
    def _render_step(self):
        for w in self._content.winfo_children():
            w.destroy()
        for i, lbl in enumerate(self._step_labels):
            lbl.configure(text_color=P if i == self._step else
                          (T1 if i < self._step else T3))
        self._back_btn.configure(state="normal" if self._step > 0 else "disabled")
        self._next_btn.configure(text="Finish 🎉" if self._step == len(self.STEPS)-1
                                 else "Next →")

        step = self._step
        if step == 0:   self._step_school()
        elif step == 1: self._step_classes()
        elif step == 2: self._step_subjects()
        elif step == 3: self._step_admin()
        else:           self._step_summary()

    def _heading(self, text, sub=""):
        ctk.CTkLabel(self._content, text=text,
                     font=("Segoe UI Emoji", 22, "bold"), text_color=T1).pack(anchor="w")
        if sub:
            ctk.CTkLabel(self._content, text=sub,
                         font=("Segoe UI Emoji", 13), text_color=T3).pack(anchor="w", pady=(4, 20))
        else:
            ctk.CTkFrame(self._content, height=20, fg_color="transparent").pack()

    def _entry(self, label, key, default="", show=""):
        ctk.CTkLabel(self._content, text=label,
                     font=("Segoe UI Emoji", 12), text_color=T2).pack(anchor="w")
        e = ctk.CTkEntry(self._content, height=40, fg_color=GLASS,
                         border_color=BORDER, border_width=1,
                         font=("Segoe UI Emoji", 13), show=show)
        e.insert(0, self._data.get(key, default))
        e.pack(fill="x", pady=(4, 14))
        setattr(self, f"_e_{key}", e)

    # Step 0
    def _step_school(self):
        self._heading("Welcome to SDMAS", "Let's set up your school in 5 quick steps.")
        self._entry("School Name", "school_name", "Springfield High School")
        self._entry("City / Location", "school_city", "Springfield")

    # Step 1
    def _step_classes(self):
        self._heading("Define Classes",
                      "Enter class names separated by commas.")
        self._entry("Classes", "classes_raw", "Class 10, Class 11, Class 12")

    # Step 2
    def _step_subjects(self):
        self._heading("Define Subjects",
                      "Enter subject names separated by commas.")
        self._entry("Subjects", "subjects_raw",
                    "Mathematics, Physics, Chemistry, Computer Science, English")

    # Step 3
    def _step_admin(self):
        self._heading("Create Admin Account",
                      "This will be the Super Admin login.")
        self._entry("Admin Username", "admin_user", "Super Admin")
        self._entry("Admin Password", "admin_pass", "", show="•")

    # Step 4
    def _step_summary(self):
        self._heading("Ready to Launch! 🚀")
        lines = [
            f"🏫  School:    {self._data.get('school_name','')}",
            f"📍  Location:  {self._data.get('school_city','')}",
            f"📚  Classes:   {self._data.get('classes_raw','')}",
            f"📖  Subjects:  {self._data.get('subjects_raw','')}",
            f"👤  Admin:     {self._data.get('admin_user','')}",
        ]
        for line in lines:
            ctk.CTkLabel(self._content, text=line,
                         font=("Segoe UI Emoji", 13), text_color=T1,
                         anchor="w").pack(anchor="w", pady=4)
        ctk.CTkLabel(self._content,
                     text="\nClick Finish to create everything automatically.",
                     font=("Segoe UI Emoji", 12), text_color=T3).pack(anchor="w")

    # ── Collect & validate ────────────────────────────────────────────────────
    def _collect(self) -> bool:
        step = self._step
        if step == 0:
            for key in ("school_name", "school_city"):
                val = getattr(self, f"_e_{key}").get().strip()
                if not val:
                    messagebox.showerror("Required", f"Please fill in all fields.", parent=self)
                    return False
                self._data[key] = val
        elif step == 1:
            val = self._e_classes_raw.get().strip()
            if not val:
                messagebox.showerror("Required", "Enter at least one class.", parent=self)
                return False
            self._data["classes_raw"] = val
        elif step == 2:
            val = self._e_subjects_raw.get().strip()
            if not val:
                messagebox.showerror("Required", "Enter at least one subject.", parent=self)
                return False
            self._data["subjects_raw"] = val
        elif step == 3:
            u = self._e_admin_user.get().strip()
            p = self._e_admin_pass.get().strip()
            if not u or not p:
                messagebox.showerror("Required", "Username and password required.", parent=self)
                return False
            self._data["admin_user"] = u
            self._data["admin_pass"] = p
        return True

    # ── Finish: write to DB ───────────────────────────────────────────────────
    def _finish(self):
        try:
            conn = dm.get_db_connection()
            if not conn:
                messagebox.showerror("DB Error", "Cannot connect to database.", parent=self)
                return
            cur = conn.cursor()

            # Classes
            classes = [c.strip() for c in self._data["classes_raw"].split(",") if c.strip()]
            for cls in classes:
                cur.execute(
                    "INSERT IGNORE INTO classes (name) VALUES (%s)", (cls,))

            # Subjects
            subjects = [s.strip() for s in self._data["subjects_raw"].split(",") if s.strip()]
            for sub in subjects:
                cur.execute(
                    "INSERT IGNORE INTO subjects (name) VALUES (%s)", (sub,))

            # Admin user (bcrypt if available, else plain)
            try:
                import bcrypt
                hashed = bcrypt.hashpw(
                    self._data["admin_pass"].encode(), bcrypt.gensalt()).decode()
            except ImportError:
                hashed = self._data["admin_pass"]

            cur.execute("""
                INSERT INTO users (username, password, role)
                VALUES (%s, %s, 'admin')
                ON DUPLICATE KEY UPDATE password=%s
            """, (self._data["admin_user"], hashed, hashed))

            conn.commit(); cur.close(); conn.close()

            messagebox.showinfo(
                "Setup Complete! 🎉",
                f"Created {len(classes)} class(es), {len(subjects)} subject(s), "
                f"and admin account '{self._data['admin_user']}'.\n\n"
                "You can now log in.",
                parent=self
            )
            self.grab_release()
            self.destroy()
            if self._on_complete:
                self._on_complete()
        except Exception as e:
            messagebox.showerror("Error", str(e), parent=self)
