"""
context_menu.py
Right-click context menu for student rows + DB Health dashboard.
"""
import tkinter as tk
import customtkinter as ctk

BG     = "#0B0B0F"
CARD   = "#1A1A1F"
GLASS  = "#1E1E2C"
BORDER = "#2D2D32"
P      = "#4F46E5"
PH     = "#4338CA"
T1     = "#F9FAFB"
T2     = "#9CA3AF"
T3     = "#6B7280"
RED    = "#EF4444"
GREEN  = "#10B981"
YELLOW = "#F59E0B"


# ── Right-click context menu ──────────────────────────────────────────────────
class StudentContextMenu:
    """
    Attach to any widget that represents a student row.
    items: list of (label, icon, callback(student))
    """
    def __init__(self, widget: tk.Widget, student: dict, items: list):
        self._widget  = widget
        self._student = student
        self._items   = items
        widget.bind("<Button-3>", self._show)

    def _show(self, event):
        menu = tk.Menu(self._widget, tearoff=0,
                       bg="#1E1E2C", fg="#F9FAFB",
                       activebackground="#4F46E5",
                       activeforeground="white",
                       font=("Segoe UI Emoji", 11),
                       relief="flat", bd=0)
        # Header (disabled, acts as title)
        name = self._student.get("name", "Student")
        menu.add_command(label=f"  {name}", state="disabled",
                         font=("Segoe UI Emoji", 11, "bold"))
        menu.add_separator()
        for label, icon, cb in self._items:
            menu.add_command(
                label=f"  {icon}  {label}",
                command=lambda c=cb, s=self._student: c(s)
            )
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()


def attach_student_context_menu(widget, student, app):
    """Convenience: attach standard student context menu to a widget."""
    from tkinter import messagebox
    import data_manager as dm

    def view_grades(s):
        sid = s.get("id")
        if not sid:
            return
        try:
            conn = dm.get_db_connection()
            cur  = conn.cursor(dictionary=True)
            cur.execute("""
                SELECT sub.name AS subject, sc.score
                FROM scores sc
                JOIN subjects sub ON sc.subject_id = sub.id
                WHERE sc.student_id = %s
                ORDER BY sub.name
            """, (sid,))
            rows = cur.fetchall(); cur.close(); conn.close()
        except Exception:
            rows = []
        win = ctk.CTkToplevel(app)
        win.title(f"Grades — {s.get('name','')}")
        win.geometry("360x400")
        win.configure(fg_color=BG)
        win.attributes("-topmost", True)
        win.update_idletasks()
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        win.geometry(f"+{(sw-360)//2}+{(sh-400)//2}")
        ctk.CTkLabel(win, text=f"Grades: {s.get('name','')}",
                     font=("Segoe UI Emoji", 16, "bold"), text_color=T1).pack(pady=(20,4), padx=20, anchor="w")
        scroll = ctk.CTkScrollableFrame(win, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=16, pady=8)
        if not rows:
            ctk.CTkLabel(scroll, text="No scores recorded.",
                         font=("Segoe UI Emoji", 13), text_color=T3).pack(pady=20)
        else:
            for r in rows:
                row_f = ctk.CTkFrame(scroll, fg_color=CARD, corner_radius=8)
                row_f.pack(fill="x", pady=3)
                ctk.CTkLabel(row_f, text=r["subject"], font=("Segoe UI Emoji", 12),
                             text_color=T1, anchor="w").pack(side="left", padx=12, pady=8)
                color = GREEN if r["score"] >= 50 else RED
                ctk.CTkLabel(row_f, text=f"{r['score']}%",
                             font=("Segoe UI Emoji", 12, "bold"),
                             text_color=color).pack(side="right", padx=12)
        ctk.CTkButton(win, text="Close", command=win.destroy,
                      fg_color="transparent", border_width=1, border_color=BORDER,
                      corner_radius=20, hover_color=GLASS).pack(pady=12)

    def mark_absent(s):
        import datetime
        sid = s.get("id")
        if not sid:
            return
        try:
            conn = dm.get_db_connection()
            cur  = conn.cursor()
            cur.execute("""
                INSERT INTO attendance (student_id, date, status)
                VALUES (%s, %s, 'absent')
                ON DUPLICATE KEY UPDATE status='absent'
            """, (sid, datetime.date.today()))
            conn.commit(); cur.close(); conn.close()
            messagebox.showinfo("Attendance", f"{s.get('name','')} marked absent today.")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def issue_book(s):
        sid = s.get("id")
        if not sid:
            return
        win = ctk.CTkToplevel(app)
        win.title("Issue Book")
        win.geometry("340x200")
        win.configure(fg_color=GLASS)
        win.attributes("-topmost", True)
        win.update_idletasks()
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        win.geometry(f"+{(sw-340)//2}+{(sh-200)//2}")
        ctk.CTkLabel(win, text="Book Title:", font=("Segoe UI Emoji", 13),
                     text_color=T1).pack(pady=(20, 4), padx=20, anchor="w")
        entry = ctk.CTkEntry(win, height=38, fg_color=CARD,
                             border_color=BORDER, font=("Segoe UI Emoji", 13))
        entry.pack(fill="x", padx=20, pady=4)
        def _save():
            title = entry.get().strip()
            if not title:
                return
            import datetime
            try:
                conn = dm.get_db_connection()
                cur  = conn.cursor()
                cur.execute("""
                    INSERT INTO library_issues (student_id, book_title, issue_date)
                    VALUES (%s, %s, %s)
                """, (sid, title, datetime.date.today()))
                conn.commit(); cur.close(); conn.close()
                messagebox.showinfo("Library", f"'{title}' issued to {s.get('name','')}.")
                win.destroy()
            except Exception as e:
                messagebox.showerror("Error", str(e))
        ctk.CTkButton(win, text="Issue", command=_save,
                      fg_color=P, hover_color=PH, corner_radius=20,
                      height=38, font=("Segoe UI Emoji", 13)).pack(pady=16)

    def print_id(s):
        lines = (
            f"SDMAS Student ID\n"
            f"{'─'*28}\n"
            f"Name  : {s.get('name','')}\n"
            f"Roll  : {s.get('roll_no','')}\n"
            f"Class : {s.get('class_name','')}\n"
            f"{'─'*28}"
        )
        messagebox.showinfo("Student ID Card", lines)

    items = [
        ("View Grades",  "📊", view_grades),
        ("Mark Absent",  "📅", mark_absent),
        ("Issue Book",   "📚", issue_book),
        ("Print ID",     "🪪", print_id),
    ]
    StudentContextMenu(widget, student, items)


# ── DB Health Dashboard ───────────────────────────────────────────────────────
class DBHealthDashboard(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Database Health")
        self.geometry("560x520")
        self.configure(fg_color=BG)
        self.attributes("-topmost", True)
        self.resizable(False, True)
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw-560)//2}+{(sh-520)//2}")

        ctk.CTkLabel(self, text="🗄️  Database Health",
                     font=("Segoe UI Emoji", 20, "bold"), text_color=T1).pack(
                     pady=(24, 4), padx=24, anchor="w")
        ctk.CTkLabel(self, text="Live diagnostics",
                     font=("Segoe UI Emoji", 12), text_color=T3).pack(padx=24, anchor="w")

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=16, pady=16)

        self._build(scroll)

        ctk.CTkButton(self, text="Refresh", command=lambda: self._rebuild(scroll),
                      fg_color=P, hover_color=PH, corner_radius=20,
                      height=36, font=("Segoe UI Emoji", 13)).pack(side="left", padx=16, pady=12)
        ctk.CTkButton(self, text="Close", command=self.destroy,
                      fg_color="transparent", border_width=1, border_color=BORDER,
                      hover_color=GLASS, corner_radius=20,
                      height=36, font=("Segoe UI Emoji", 13)).pack(side="right", padx=16, pady=12)

    def _rebuild(self, scroll):
        for w in scroll.winfo_children():
            w.destroy()
        self._build(scroll)

    def _build(self, parent):
        import data_manager as dm
        import datetime

        stats = self._fetch_stats(dm)

        items = [
            ("Database Size",       stats["db_size"],       "💾", GREEN if stats["db_size"] != "N/A" else YELLOW),
            ("Total Tables",        str(stats["tables"]),   "📋", T1),
            ("Total Students",      str(stats["students"]), "🎓", T1),
            ("Total Scores",        str(stats["scores"]),   "📊", T1),
            ("Orphaned Scores",     str(stats["orphaned"]), "⚠️",  RED if stats["orphaned"] > 0 else GREEN),
            ("Active Connections",  str(stats["conns"]),    "🔗", T1),
            ("Last Backup",         stats["last_backup"],   "💿", T2),
        ]

        for label, value, icon, color in items:
            card = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=10,
                                border_width=1, border_color=BORDER)
            card.pack(fill="x", pady=5)
            ctk.CTkLabel(card, text=f"{icon}  {label}",
                         font=("Segoe UI Emoji", 13), text_color=T2,
                         anchor="w").pack(side="left", padx=16, pady=12)
            ctk.CTkLabel(card, text=value,
                         font=("Segoe UI Emoji", 13, "bold"),
                         text_color=color).pack(side="right", padx=16)

        # Orphaned data detail
        if stats["orphaned"] > 0:
            warn = ctk.CTkFrame(parent, fg_color="#2D1A1A", corner_radius=10,
                                border_width=1, border_color=RED)
            warn.pack(fill="x", pady=8)
            ctk.CTkLabel(warn,
                         text=f"⚠  {stats['orphaned']} score record(s) belong to deleted students.\n"
                              "   Run 'Clean Orphans' to remove them.",
                         font=("Segoe UI Emoji", 12), text_color="#FCA5A5",
                         justify="left", anchor="w").pack(padx=16, pady=12, anchor="w")
            ctk.CTkButton(warn, text="Clean Orphans",
                          command=lambda: self._clean_orphans(dm, parent),
                          fg_color=RED, hover_color="#DC2626",
                          corner_radius=16, height=32,
                          font=("Segoe UI Emoji", 12)).pack(padx=16, pady=(0, 12), anchor="w")

    def _fetch_stats(self, dm) -> dict:
        import os, glob
        stats = {
            "db_size": "N/A", "tables": 0, "students": 0,
            "scores": 0, "orphaned": 0, "conns": 0, "last_backup": "Never"
        }
        try:
            conn = dm.get_db_connection()
            if not conn:
                return stats
            cur = conn.cursor(dictionary=True)

            # DB size
            cur.execute("""
                SELECT ROUND(SUM(data_length + index_length) / 1024, 1) AS size_kb
                FROM information_schema.tables
                WHERE table_schema = DATABASE()
            """)
            r = cur.fetchone()
            if r and r["size_kb"]:
                stats["db_size"] = f"{r['size_kb']} KB"

            # Table count
            cur.execute("SELECT COUNT(*) AS n FROM information_schema.tables WHERE table_schema=DATABASE()")
            stats["tables"] = cur.fetchone()["n"]

            # Row counts
            for tbl, key in [("students", "students"), ("scores", "scores")]:
                try:
                    cur.execute(f"SELECT COUNT(*) AS n FROM {tbl}")
                    stats[key] = cur.fetchone()["n"]
                except Exception:
                    pass

            # Orphaned scores
            try:
                cur.execute("""
                    SELECT COUNT(*) AS n FROM scores sc
                    WHERE NOT EXISTS (SELECT 1 FROM students s WHERE s.id = sc.student_id)
                """)
                stats["orphaned"] = cur.fetchone()["n"]
            except Exception:
                pass

            # Active connections
            try:
                cur.execute("SHOW STATUS LIKE 'Threads_connected'")
                r = cur.fetchone()
                stats["conns"] = r["Value"] if r else "N/A"
            except Exception:
                pass

            cur.close(); conn.close()
        except Exception:
            pass

        # Last backup file
        try:
            backups = sorted(glob.glob("backup_*.sql"), reverse=True)
            if backups:
                import os
                mtime = os.path.getmtime(backups[0])
                import datetime
                stats["last_backup"] = datetime.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
        except Exception:
            pass

        return stats

    def _clean_orphans(self, dm, parent):
        from tkinter import messagebox
        try:
            conn = dm.get_db_connection()
            cur  = conn.cursor()
            cur.execute("""
                DELETE FROM scores WHERE NOT EXISTS (
                    SELECT 1 FROM students s WHERE s.id = scores.student_id
                )
            """)
            n = cur.rowcount
            conn.commit(); cur.close(); conn.close()
            messagebox.showinfo("Cleaned", f"Removed {n} orphaned score record(s).")
            self._rebuild(parent)
        except Exception as e:
            messagebox.showerror("Error", str(e))
