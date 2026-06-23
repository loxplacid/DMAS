"""
enhancements.py
Global Search, Audit Logs, Dashboard Alerts, FAB, Loading Spinner,
Empty States, Confirm Dialog, Bulk Action Bar
"""
import customtkinter as ctk
import tkinter as tk
import core.data_manager as dm

# ── Colors ────────────────────────────────────────────────────────────────────
P      = ("#4F46E5", "#6366F1")   # Indigo-600 light / Indigo-500 dark
PH     = ("#4338CA", "#4F46E5")   # Indigo hover
BG     = ("#FAFAFA", "#09090B")
CARD   = ("#FFFFFF", "#18181B")
GLASS  = ("#F4F4F5", "#18181B")   # Zinc-100 / Zinc-900
BORDER = ("#E4E4E7", "#27272A")
T1     = ("#09090B", "#FAFAFA")
T2     = ("#52525B", "#A1A1AA")
T3     = ("#71717A", "#71717A")   # Zinc-500
GREEN  = ("#059669", "#10B981")
RED    = ("#DC2626", "#EF4444")
YELLOW = ("#D97706", "#F59E0B")
TEAL   = ("#0D9488", "#14B8A6")

# ── Audit Log ─────────────────────────────────────────────────────────────────
def ensure_audit_table():
    conn = dm.get_db_connection()
    if not conn: return
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT,
            action VARCHAR(100) NOT NULL,
            target_type VARCHAR(50),
            target_id INT,
            old_value TEXT,
            new_value TEXT,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_ts (created_at),
            INDEX idx_uid (user_id)
        )
    """)
    conn.commit(); cur.close(); conn.close()


def log_audit(user_id, action, target_type=None, target_id=None,
              old_value=None, new_value=None, description=None):
    try:
        conn = dm.get_db_connection()
        if not conn: return
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO audit_logs
              (user_id,action,target_type,target_id,old_value,new_value,description)
            VALUES (%s,%s,%s,%s,%s,%s,%s)
        """, (user_id, action, target_type, target_id,
              str(old_value) if old_value is not None else None,
              str(new_value) if new_value is not None else None,
              description))
        conn.commit(); cur.close(); conn.close()
    except Exception:
        pass


def fetch_audit_logs(limit=100):
    try:
        conn = dm.get_db_connection()
        if not conn: return []
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT a.*, u.username
            FROM audit_logs a
            LEFT JOIN users u ON a.user_id = u.id
            ORDER BY a.created_at DESC LIMIT %s
        """, (limit,))
        rows = cur.fetchall(); cur.close(); conn.close()
        return rows
    except Exception:
        return []


# ── Dashboard Alerts ──────────────────────────────────────────────────────────
def fetch_alerts():
    alerts = []
    try:
        conn = dm.get_db_connection()
        if not conn: return alerts
        cur = conn.cursor(dictionary=True)

        # Overdue library books
        try:
            cur.execute("""
                SELECT COUNT(*) AS n FROM library_issues
                WHERE return_date IS NULL AND due_date < CURDATE()
            """)
            r = cur.fetchone()
            if r and r['n'] > 0:
                alerts.append({"type":"library","sev":"warning",
                                "msg":f"{r['n']} overdue library book(s)"})
        except Exception: pass

        # Students absent 3+ days in last week
        try:
            cur.execute("""
                SELECT s.name, COUNT(*) AS d
                FROM attendance a JOIN students s ON a.student_id=s.id
                WHERE a.status='absent'
                  AND a.date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
                GROUP BY a.student_id HAVING d >= 3
            """)
            for r in cur.fetchall():
                alerts.append({"type":"attendance","sev":"error",
                                "msg":f"{r['name']} absent {r['d']} days"})
        except Exception: pass

        # Students with no fee payment
        try:
            cur.execute("""
                SELECT COUNT(*) AS n FROM students s
                WHERE s.id NOT IN (SELECT DISTINCT student_id FROM fee_payments)
            """)
            r = cur.fetchone()
            if r and r['n'] > 0:
                alerts.append({"type":"fees","sev":"warning",
                                "msg":f"{r['n']} student(s) with no fee payment"})
        except Exception: pass

        cur.close(); conn.close()
    except Exception: pass
    return alerts


# ── Global Search ─────────────────────────────────────────────────────────────
def global_search(query):
    if not query or len(query) < 2: return []
    results = []
    try:
        conn = dm.get_db_connection()
        if not conn: return []
        cur = conn.cursor(dictionary=True)
        like = f"%{query}%"
        cur.execute("""
            SELECT s.id, s.name, s.roll_no, c.name AS class_name, 'student' AS type
            FROM students s LEFT JOIN classes c ON s.class_id=c.id
            WHERE s.name LIKE %s OR s.roll_no LIKE %s LIMIT 8
        """, (like, like))
        results += cur.fetchall()
        cur.execute("""
            SELECT t.id, t.name, t.email AS roll_no, '' AS class_name, 'teacher' AS type
            FROM teachers t WHERE t.name LIKE %s OR t.email LIKE %s LIMIT 4
        """, (like, like))
        results += cur.fetchall()
        cur.close(); conn.close()
    except Exception: pass
    return results


# ── Global Search Bar Widget ──────────────────────────────────────────────────
class GlobalSearchBar(ctk.CTkFrame):
    def __init__(self, parent, on_select=None, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.on_select = on_select
        self._drop = None
        self._job  = None

        self.entry = ctk.CTkEntry(
            self, placeholder_text="  Search or ask e.g. 'highest in Math'",
            width=320, height=36,
            fg_color=GLASS, border_color=BORDER, border_width=1,
            font=("Segoe UI Variable", 13), corner_radius=18
        )
        self.entry.pack(side="left")
        self.entry.bind("<KeyRelease>", self._on_key)
        self.entry.bind("<FocusOut>", lambda e: self.after(200, self._hide))

    def _on_key(self, _e):
        if self._job: self.after_cancel(self._job)
        self._job = self.after(280, self._search)

    def _search(self):
        query = self.entry.get().strip()
        # Try natural-language parse first
        try:
            from ai_engine import parse_nl_query
            nl_result = parse_nl_query(query)
            if nl_result:
                self._hide()
                if self.on_select:
                    self.on_select(nl_result)
                return
        except Exception:
            pass
        results = global_search(query)
        self._show(results)

    def _show(self, results):
        self._hide()
        if not results: return
        self._drop = ctk.CTkToplevel(self)
        self._drop.overrideredirect(True)
        self._drop.attributes("-topmost", True)
        self._drop.configure(fg_color=GLASS)
        self.update_idletasks()
        x = self.entry.winfo_rootx()
        y = self.entry.winfo_rooty() + self.entry.winfo_height() + 4
        h = min(len(results) * 46 + 8, 280)
        self._drop.geometry(f"300x{h}+{x}+{y}")
        for r in results:
            icon = "🎓" if r['type'] == 'student' else "👨\u200d🏫"
            row = ctk.CTkFrame(self._drop, fg_color="transparent", cursor="hand2")
            row.pack(fill="x", padx=4, pady=2)
            ctk.CTkLabel(row, text=f"{icon}  {r['name']}",
                         font=("Segoe UI Variable", 13), text_color=T1, anchor="w").pack(
                         side="left", padx=10, pady=8)
            ctk.CTkLabel(row, text=r.get('roll_no',''),
                         font=("Segoe UI Variable", 11), text_color=T3).pack(
                         side="right", padx=10)
            row.bind("<Button-1>", lambda e, res=r: self._pick(res))
            row.bind("<Enter>", lambda e, f=row: f.configure(fg_color=("#F4F4F5", "#27272A")))
            row.bind("<Leave>", lambda e, f=row: f.configure(fg_color="transparent"))

    def _hide(self):
        if self._drop:
            try: self._drop.destroy()
            except Exception: pass
            self._drop = None

    def _pick(self, result):
        self.entry.delete(0, "end")
        self.entry.insert(0, result['name'])
        self._hide()
        if self.on_select: self.on_select(result)


# ── Notification Badge ────────────────────────────────────────────────────────
class NotificationBadge(ctk.CTkFrame):
    def __init__(self, parent, count=0, on_click=None, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self._on_click = on_click
        self.bell = ctk.CTkLabel(self, text="🔔", font=("Segoe UI Variable", 20), cursor="hand2")
        self.bell.pack(side="left")
        self.badge = ctk.CTkLabel(self, text="", width=18, height=18,
                                  corner_radius=9, fg_color=RED,
                                  font=("Segoe UI Variable", 10, "normal"), text_color="white")
        self.set_count(count)
        if on_click:
            self.bell.bind("<Button-1>", lambda e: on_click())

    def set_count(self, n):
        if n > 0:
            self.badge.configure(text=str(n))
            self.badge.pack(side="left", padx=(0,4))
        else:
            self.badge.pack_forget()


# ── Loading Spinner ───────────────────────────────────────────────────────────
class LoadingOverlay(ctk.CTkFrame):
    _FRAMES = ["⠋","⠙","⠹","⠸","⠼","⠴","⠦","⠧","⠇","⠏"]

    def __init__(self, parent, message="Loading...", **kwargs):
        super().__init__(parent, fg_color=("#FAFAFA", "#09090B"), corner_radius=0, **kwargs)
        self.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.lift()
        inner = ctk.CTkFrame(self, fg_color=GLASS, corner_radius=20,
                             border_width=1, border_color=BORDER,
                             width=220, height=110)
        inner.place(relx=0.5, rely=0.5, anchor="center")
        inner.pack_propagate(False)
        self._lbl = ctk.CTkLabel(inner, text="⠋", font=("Segoe UI Variable", 28), text_color=TEAL)
        self._lbl.pack(pady=(20,4))
        ctk.CTkLabel(inner, text=message, font=("Segoe UI Variable",13), text_color=T2).pack()
        self._i = 0; self._on = True; self._tick()

    def _tick(self):
        if not self._on: return
        try:
            self._lbl.configure(text=self._FRAMES[self._i % len(self._FRAMES)])
            self._i += 1
            self.after(80, self._tick)
        except Exception: pass

    def destroy(self):
        self._on = False
        super().destroy()


# ── Empty State ───────────────────────────────────────────────────────────────
class EmptyState(ctk.CTkFrame):
    def __init__(self, parent, icon="📭", title="No data found",
                 subtitle="", action_text=None, action_cmd=None, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        ctk.CTkLabel(self, text=icon, font=("Segoe UI Variable",52)).pack(pady=(40,8))
        ctk.CTkLabel(self, text=title, font=("Segoe UI Variable",18), text_color=T1).pack()
        if subtitle:
            ctk.CTkLabel(self, text=subtitle, font=("Segoe UI Variable",13),
                         text_color=T3, wraplength=300).pack(pady=(4,0))
        if action_text and action_cmd:
            ctk.CTkButton(self, text=action_text, command=action_cmd,
                          fg_color=P, hover_color=PH,
                          corner_radius=20, height=40,
                          font=("Segoe UI Variable",13)).pack(pady=24)


# ── Confirm Dialog ────────────────────────────────────────────────────────────
class ConfirmDialog(ctk.CTkToplevel):
    def __init__(self, parent, title="Confirm", message="Are you sure?",
                 confirm_text="Delete", confirm_color=RED):
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.grab_set()
        self._result = False
        self.configure(fg_color=GLASS)
        self.geometry("400x210")
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw-400)//2}+{(sh-210)//2}")

        ctk.CTkLabel(self, text="⚠️  " + title,
                     font=("Segoe UI Variable", 16, "normal"), text_color=T1).pack(pady=(24,8))
        ctk.CTkLabel(self, text=message, font=("Segoe UI Variable",13),
                     text_color=T2, wraplength=340).pack(pady=(0,4))
        ctk.CTkLabel(self, text="This action cannot be undone.",
                     font=("Segoe UI Variable",11), text_color=RED).pack()

        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(pady=20)
        ctk.CTkButton(row, text="Cancel", command=self._no,
                      fg_color="transparent", border_width=1, border_color=BORDER,
                      hover_color=("#F4F4F5", "#27272A"), width=110, corner_radius=20).pack(side="left", padx=8)
        ctk.CTkButton(row, text=confirm_text, command=self._yes,
                      fg_color=confirm_color, hover_color=("#DC2626", "#DC2626"),
                      width=110, corner_radius=20).pack(side="left", padx=8)
        self.protocol("WM_DELETE_WINDOW", self._no)

    def _yes(self):
        self._result = True; self.grab_release(); self.destroy()

    def _no(self):
        self._result = False; self.grab_release(); self.destroy()

    def get(self):
        self.wait_window(); return self._result


# ── Floating Action Button ────────────────────────────────────────────────────
class FAB(ctk.CTkFrame):
    """Floating Action Button with expandable mini-menu."""
    def __init__(self, parent, actions, **kwargs):
        """actions: list of (label, icon, command)"""
        super().__init__(parent, fg_color="transparent", **kwargs)
        self._open = False
        self._rows = []
        self.actions = actions

        self._menu = ctk.CTkFrame(self, fg_color="transparent")
        self._menu.pack(side="bottom")

        self.btn = ctk.CTkButton(
            self, text="+", width=56, height=56, corner_radius=28,
            fg_color=P, hover_color=PH,
            font=("Segoe UI Variable", 28, "normal"),
            command=self._toggle
        )
        self.btn.pack(side="bottom", pady=(8,0))

    def _toggle(self):
        if self._open: self._close()
        else: self._open_menu()

    def _open_menu(self):
        self._open = True
        self.btn.configure(text="\u2715")
        for label, icon, cmd in reversed(self.actions):
            row = ctk.CTkFrame(self._menu, fg_color="transparent", bg_color="transparent")
            row.pack(side="bottom", pady=4, anchor="e")
            # Force underlying tk widget to transparent so no bg box appears
            try: row._canvas.configure(bg=self._menu._canvas["bg"])
            except Exception: pass
            lbl = ctk.CTkLabel(row, text=label, font=("Segoe UI Variable", 12),
                               text_color=T1, fg_color="transparent",
                               bg_color="transparent")
            lbl.pack(side="left", padx=(0, 8))
            ctk.CTkButton(row, text=icon, width=44, height=44, corner_radius=8,
                          fg_color=("#FFFFFF", "#18181B"), hover_color=P,
                          border_width=1, border_color=BORDER,
                          font=("Segoe UI Emoji", 18),
                          command=lambda c=cmd: [self._close(), c()]).pack(side="left")
            self._rows.append(row)

    def _close(self):
        self._open = False
        self.btn.configure(text="+")
        for r in self._rows: r.destroy()
        self._rows.clear()


# ── Bulk Action Bar ───────────────────────────────────────────────────────────
class BulkBar(ctk.CTkFrame):
    """Shows when items are selected; provides bulk action buttons."""
    def __init__(self, parent, actions, **kwargs):
        """actions: list of (label, icon, command(selected_ids))"""
        super().__init__(parent, fg_color=GLASS, corner_radius=12,
                         border_width=1, border_color=P, **kwargs)
        self._selected = []
        self._count_lbl = ctk.CTkLabel(self, text="0 selected",
                                       font=("Segoe UI Variable",13), text_color=P)
        self._count_lbl.pack(side="left", padx=16, pady=10)
        for label, icon, cmd in actions:
            ctk.CTkButton(self, text=f"{icon} {label}",
                          command=lambda c=cmd: c(list(self._selected)),
                          fg_color=("#F4F4F5", "#27272A"), hover_color=P,
                          corner_radius=8, height=34,
                          font=("Segoe UI Variable",12)).pack(side="left", padx=6, pady=10)
        ctk.CTkButton(self, text="✕ Clear", command=self.clear,
                      fg_color="transparent", hover_color=("#F4F4F5", "#27272A"),
                      corner_radius=8, height=34,
                      font=("Segoe UI Variable",12)).pack(side="right", padx=16, pady=10)

    def set_selected(self, ids):
        self._selected = list(ids)
        self._count_lbl.configure(text=f"{len(ids)} selected")

    def clear(self):
        self._selected = []
        self._count_lbl.configure(text="0 selected")


# ── Alert Panel ───────────────────────────────────────────────────────────────
class AlertPanel(ctk.CTkToplevel):
    SEV_COLOR = {"error": RED, "warning": YELLOW, "info": "#3B82F6"}
    TYPE_ICON = {"library":"📚","attendance":"📅","fees":"💰","info":"ℹ️"}

    def __init__(self, parent, alerts):
        super().__init__(parent)
        self.title("Alerts & Notifications")
        self.geometry("420x500")
        self.resizable(False, True)
        self.attributes("-topmost", True)
        self.configure(fg_color=BG)
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{sw-440}+60")

        ctk.CTkLabel(self, text="🔔  Alerts & Notifications",
                     font=("Segoe UI Variable", 18, "normal"), text_color=T1).pack(
                     pady=(20,4), padx=20, anchor="w")
        ctk.CTkLabel(self, text=f"{len(alerts)} active alert(s)",
                     font=("Segoe UI Variable",12), text_color=T3).pack(padx=20, anchor="w")

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=16, pady=16)

        if not alerts:
            EmptyState(scroll, icon="✅", title="All clear!",
                       subtitle="No alerts at this time.").pack(fill="both", expand=True)
        else:
            for a in alerts:
                color = self.SEV_COLOR.get(a['sev'], "#3B82F6")
                icon  = self.TYPE_ICON.get(a['type'], "🔔")
                card  = ctk.CTkFrame(scroll, fg_color=CARD, corner_radius=12,
                                     border_width=1, border_color=color)
                card.pack(fill="x", pady=6)
                ctk.CTkLabel(card, text=f"{icon}  {a['msg']}",
                             font=("Segoe UI Variable",13), text_color=T1,
                             anchor="w", wraplength=340).pack(padx=16, pady=14, anchor="w")

        ctk.CTkButton(self, text="Close", command=self.destroy,
                      fg_color="transparent", border_width=1, border_color=BORDER,
                      hover_color=GLASS, corner_radius=20).pack(pady=16)


# ── Audit Log Viewer ──────────────────────────────────────────────────────────
class AuditViewer(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Audit Logs")
        self.geometry("820x560")
        self.configure(fg_color=BG)
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw-820)//2}+{(sh-560)//2}")

        ctk.CTkLabel(self, text="📋  Audit Logs",
                     font=("Segoe UI Variable", 20, "normal"), text_color=T1).pack(
                     pady=(20,4), padx=24, anchor="w")
        ctk.CTkLabel(self, text="Who changed what and when",
                     font=("Segoe UI Variable",12), text_color=T3).pack(padx=24, anchor="w")

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=16, pady=16)

        logs = fetch_audit_logs(100)
        if not logs:
            EmptyState(scroll, icon="📋", title="No audit logs yet",
                       subtitle="Actions will be recorded here.").pack(fill="both", expand=True)
        else:
            cols = ["Time","User","Action","Details"]
            widths = [140,120,130,320]
            hrow = ctk.CTkFrame(scroll, fg_color=P, corner_radius=8)
            hrow.pack(fill="x", pady=(0,4))
            for h, w in zip(cols, widths):
                ctk.CTkLabel(hrow, text=h, width=w,
                             font=("Segoe UI Variable", 12, "normal"),
                             text_color="white", anchor="w").pack(
                             side="left", padx=8, pady=8)
            for i, log in enumerate(logs):
                bg = CARD if i % 2 == 0 else GLASS
                row = ctk.CTkFrame(scroll, fg_color=bg, corner_radius=6)
                row.pack(fill="x", pady=2)
                ts   = str(log.get('created_at',''))[:16]
                user = log.get('username') or f"ID:{log.get('user_id','?')}"
                act  = log.get('action','')
                desc = log.get('description') or \
                       f"{log.get('old_value','')} -> {log.get('new_value','')}"
                for val, w in zip([ts, user, act, desc], widths):
                    ctk.CTkLabel(row, text=str(val)[:45], width=w,
                                 font=("Segoe UI Variable",11), text_color=("#374151", "#D1D5DB"),
                                 anchor="w").pack(side="left", padx=8, pady=7)

        ctk.CTkButton(self, text="Close", command=self.destroy,
                      fg_color="transparent", border_width=1, border_color=BORDER,
                      hover_color=GLASS, corner_radius=20).pack(pady=12)


# ── Bulk Student Move Dialog ──────────────────────────────────────────────────
def bulk_move_students(parent, student_ids, user_id, on_done=None):
    """Move selected students to a new class."""
    if not student_ids:
        return
    win = ctk.CTkToplevel(parent)
    win.title("Move Students to Class")
    win.geometry("380x220")
    win.resizable(False, False)
    win.attributes("-topmost", True)
    win.configure(fg_color=GLASS)
    win.update_idletasks()
    sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
    win.geometry(f"+{(sw-380)//2}+{(sh-220)//2}")

    ctk.CTkLabel(win, text=f"Move {len(student_ids)} student(s) to:",
                 font=("Segoe UI Variable", 15, "normal"), text_color=T1).pack(pady=(24,12))

    classes = dm.fetch_classes()
    names = [c['name'] for c in classes] if classes else ["Class 10","Class 11","Class 12"]
    var = ctk.StringVar(value=names[0])
    ctk.CTkOptionMenu(win, variable=var, values=names, width=260,
                      fg_color=("#F4F4F5", "#27272A"), button_color=P,
                      button_hover_color=PH).pack(pady=8)

    def do_move():
        target = var.get()
        conn = dm.get_db_connection()
        if not conn: return
        cur = conn.cursor()
        cur.execute("SELECT id FROM classes WHERE name=%s LIMIT 1", (target,))
        row = cur.fetchone()
        if not row:
            win.destroy(); return
        class_id = row[0]
        for sid in student_ids:
            cur.execute("UPDATE students SET class_id=%s WHERE id=%s", (class_id, sid))
            log_audit(user_id, "BULK_MOVE_STUDENT", "student", sid,
                      description=f"Moved to {target}")
        conn.commit(); cur.close(); conn.close()
        win.destroy()
        if on_done: on_done()

    ctk.CTkButton(win, text=f"Move to {var.get()}", command=do_move,
                  fg_color=P, hover_color=PH, corner_radius=20,
                  height=40, font=("Segoe UI Variable",13)).pack(pady=20)
    var.trace_add("write", lambda *_: None)  # keep reference


# ── Skeleton Screen ────────────────────────────────────────────────────────────
class SkeletonScreen(ctk.CTkFrame):
    """Shimmering gray placeholders shown while heavy content loads."""
    def __init__(self, parent, rows=5, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self._bars = []
        self._on   = True
        widths = [0.60, 0.85, 0.45, 0.75, 0.55]
        for i in range(rows):
            w = widths[i % len(widths)]
            bar = ctk.CTkFrame(self, fg_color=("#E4E4E7", "#27272A"), corner_radius=8, height=22)
            bar.pack(fill="x", pady=6, padx=4)
            hi = ctk.CTkFrame(bar, fg_color=("#F4F4F5", "#3D3D42"), corner_radius=8, height=22)
            hi.place(relx=0, rely=0, relwidth=w, relheight=1)
            self._bars.append((bar, hi, w))
        self._tick(0)

    def _tick(self, phase):
        if not self._on:
            return
        try:
            import math
            for _bar, hi, base_w in self._bars:
                shimmer = base_w + 0.08 * math.sin(phase * 0.3)
                shimmer = max(0.1, min(1.0, shimmer))
                hi.place(relx=0, rely=0, relwidth=shimmer, relheight=1)
            self.after(60, lambda: self._tick(phase + 1))
        except Exception:
            pass

    def destroy(self):
        self._on = False
        super().destroy()


# ── NL Query Result Dialog ─────────────────────────────────────────────────────
class NLResultDialog(ctk.CTkToplevel):
    """Displays the result of a natural-language smart search."""
    RISK_COLOR = {"fail": RED, "amber": YELLOW, "pass": GREEN}

    def __init__(self, parent, result: dict):
        super().__init__(parent)
        self.title("Smart Search Result")
        self.geometry("460x400")
        self.resizable(False, True)
        self.attributes("-topmost", True)
        self.configure(fg_color=BG)
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw-460)//2}+{(sh-400)//2}")

        ctk.CTkLabel(self, text="🔍  Smart Search Result",
                     font=("Segoe UI Variable", 18, "normal"), text_color=T1).pack(
                     pady=(20, 4), padx=20, anchor="w")

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=16, pady=8)

        rtype = result.get("type", "")

        if rtype in ("top_subject", "bottom_subject"):
            label = "Highest scorer" if rtype == "top_subject" else "Lowest scorer"
            s = result["student"]
            self._card(scroll,
                       f"{label} in {result['subject']}",
                       f"{s['name']}  (Roll: {s['roll_no']})\nAvg Score: {result['score']}%")

        elif rtype == "at_risk":
            students = result.get("students", [])
            if not students:
                self._card(scroll, "All clear!", "No at-risk students found.")
            else:
                for s in students:
                    color = self.RISK_COLOR.get(s["risk"], YELLOW)
                    card = ctk.CTkFrame(scroll, fg_color=CARD, corner_radius=10,
                                       border_width=1, border_color=color)
                    card.pack(fill="x", pady=5)
                    ctk.CTkLabel(card,
                                 text=f"  {s['name']}  ({s['roll_no']})",
                                 font=("Segoe UI Variable", 13, "normal"),
                                 text_color=color, anchor="w").pack(
                                 padx=14, pady=(10, 2), anchor="w")
                    ctk.CTkLabel(card,
                                 text=f"Predicted: {s['predicted']}%  |  Trend: {s['trend']}",
                                 font=("Segoe UI Variable", 11), text_color=T2,
                                 anchor="w").pack(padx=14, pady=(0, 10), anchor="w")

        elif rtype == "top_class":
            s = result["student"]
            self._card(scroll,
                       f"Top student in {result['class']}",
                       f"{s['name']}  (Roll: {s['roll_no']})\nAvg: {result['avg']}%")

        elif rtype == "class_avg":
            self._card(scroll,
                       f"Class average — {result['class']}",
                       f"{result['avg']}%")

        elif rtype == "list_class":
            for s in result.get("students", []):
                self._card(scroll, s["name"], f"Roll: {s['roll_no']}")

        else:
            self._card(scroll, "No result", "Query not understood.")

        ctk.CTkButton(self, text="Close", command=self.destroy,
                      fg_color="transparent", border_width=1, border_color=BORDER,
                      hover_color=GLASS, corner_radius=20).pack(pady=12)

    def _card(self, parent, title, body):
        card = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=10)
        card.pack(fill="x", pady=5)
        ctk.CTkLabel(card, text=title, font=("Segoe UI Variable", 14, "normal"),
                     text_color=T1, anchor="w").pack(padx=14, pady=(10, 2), anchor="w")
        ctk.CTkLabel(card, text=body, font=("Segoe UI Variable", 12),
                     text_color=T2, anchor="w", wraplength=380).pack(
                     padx=14, pady=(0, 10), anchor="w")


# ── Status Badge ───────────────────────────────────────────────────────────────
class StatusBadge(ctk.CTkFrame):
    """
    High-contrast pill badge.
    status: "paid" | "overdue" | "pending" | "active" | "inactive" | str
    """
    _PRESETS = {
        "paid":     ("#052E16", "#34D399", "Paid",     False),
        "overdue":  ("#2D0A0A", "#F87171", "Overdue",  True),
        "pending":  ("#1C1A05", "#FCD34D", "Pending",  False),
        "active":   ("#052E16", "#34D399", "Active",   False),
        "inactive": ("#1F2937", "#6B7280", "Inactive", False),
        "pass":     ("#052E16", "#34D399", "Pass",     False),
        "amber":    ("#1C1A05", "#F59E0B", "At Risk",  True),
        "fail":     ("#2D0A0A", "#EF4444", "Fail",     True),
    }

    def __init__(self, parent, status: str, custom_text: str = "", **kwargs):
        key = status.lower()
        bg, fg, default_text, pulse = self._PRESETS.get(
            key, ("#1F2937", "#9CA3AF", status.title(), False))
        text = custom_text or default_text
        super().__init__(parent, fg_color=bg, corner_radius=12,
                         border_width=1, border_color=fg, **kwargs)
        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(padx=10, pady=4)
        if pulse:
            self._dot = ctk.CTkFrame(inner, width=7, height=7,
                                     corner_radius=4, fg_color=fg)
            self._dot.pack(side="left", padx=(0, 5))
            self._pulse(fg)
        ctk.CTkLabel(inner, text=text, font=("Segoe UI Variable", 11, "normal"),
                     text_color=fg).pack(side="left")

    def _pulse(self, color, state=True):
        try:
            self._dot.configure(fg_color=color if state else "#1F2937")
            self._dot.after(600, lambda: self._pulse(color, not state))
        except Exception:
            pass


# ── Live Event Ticker ──────────────────────────────────────────────────────────
class LiveEventTicker(ctk.CTkFrame):
    """
    Scrolling real-time event feed for the sidebar.
    Polls the audit_logs table every 15 s and animates new entries upward.
    """
    def __init__(self, parent, max_rows=6, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self._max = max_rows
        self._labels = []
        self._alive = True

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=8, pady=(8, 4))
        ctk.CTkLabel(header, text="⚡ Live Feed",
                     font=("Segoe UI Variable", 11, "normal"),
                     text_color=("#4F46E5", "#6366F1")).pack(side="left")
        self._dot = ctk.CTkFrame(header, width=7, height=7,
                                 corner_radius=4, fg_color=("#059669", "#10B981"))
        self._dot.pack(side="left", padx=(6, 0))
        self._pulse_dot(True)

        self._list_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._list_frame.pack(fill="x", padx=4)

        self._refresh()

    def _pulse_dot(self, state):
        try:
            self._dot.configure(fg_color=("#059669", "#10B981") if state else "#065F46")
            self.after(900, lambda: self._pulse_dot(not state))
        except Exception:
            pass

    def _refresh(self):
        if not self._alive:
            return
        try:
            events = self._fetch_events()
            for w in self._list_frame.winfo_children():
                w.destroy()
            self._labels.clear()
            for ev in events[:self._max]:
                row = ctk.CTkFrame(self._list_frame, fg_color=("#FFFFFF", "#18181B"),
                                   corner_radius=6)
                row.pack(fill="x", pady=2)
                ts = str(ev.get("created_at", ""))[-8:][:5]
                ctk.CTkLabel(row, text=ts,
                             font=("Segoe UI Variable", 9), text_color=("#52525B", "#A1A1AA"),
                             width=36).pack(side="left", padx=(6, 0), pady=5)
                ctk.CTkLabel(row,
                             text=str(ev.get("action", ""))[:22],
                             font=("Segoe UI Variable", 10), text_color=("#52525B", "#A1A1AA"),
                             anchor="w").pack(side="left", padx=4, pady=5)
        except Exception:
            pass
        self.after(15_000, self._refresh)

    @staticmethod
    def _fetch_events():
        try:
            conn = dm.get_db_connection()
            if not conn:
                return []
            cur = conn.cursor(dictionary=True)
            cur.execute("""
                SELECT action, created_at FROM audit_logs
                ORDER BY created_at DESC LIMIT 6
            """)
            rows = cur.fetchall()
            cur.close(); conn.close()
            return rows
        except Exception:
            return []

    def destroy(self):
        self._alive = False
        super().destroy()


# ── School Health Gauge ────────────────────────────────────────────────────────
class SchoolHealthGauge(ctk.CTkFrame):
    """
    Animated circular arc gauge drawn on a tk.Canvas.
    Score 0-100 → arc sweeps from -210° to +30° (240° total).
    Neon glow arc, transparent bg, interactive factor blade on click.
    """
    def __init__(self, parent, size=160, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self._size = size
        self._score = 0
        self._target = 0
        self._alive = True
        self._factors = {"Attendance": 0.0, "Test Scores": 0.0, "Fee Rate": 0.0}
        self._blade_win = None

        self._canvas = tk.Canvas(self, width=size, height=size,
                                 bg="#0A0A0A", highlightthickness=0)
        self._canvas.pack()
        self._canvas.configure(cursor="hand2")
        self._canvas.bind("<Button-1>", self._show_factors_blade)

        self._score_lbl = ctk.CTkLabel(self, text="",
                                       font=("Segoe UI Variable", 10),
                                       text_color=("#6B7280", "#6B7280"))
        self._score_lbl.pack(pady=(0, 2))
        ctk.CTkLabel(self, text="Academic Health",
                     font=("Segoe UI Variable", 11, "normal"),
                     text_color=("#52525B", "#A1A1AA")).pack()
        ctk.CTkLabel(self, text="tap to inspect",
                     font=("Segoe UI Variable", 9),
                     text_color=("#52525B", "#A1A1AA")).pack(pady=(0, 4))

        self._draw_gauge(0)
        self._load_score()

    def _load_score(self):
        """Compute weighted school health score from DB."""
        try:
            conn = dm.get_db_connection()
            if not conn:
                return
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM attendance WHERE date=CURDATE() AND status='present'")
            present = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM attendance WHERE date=CURDATE()")
            total = cur.fetchone()[0]
            att = (present / total * 100) if total else 75

            cur.execute("SELECT AVG(score) FROM scores")
            avg_score = float(cur.fetchone()[0] or 70)

            cur.execute("SELECT COUNT(DISTINCT student_id) FROM fee_payments")
            paid = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM students")
            total_s = cur.fetchone()[0]
            fee_rate = (paid / total_s * 100) if total_s else 60

            cur.close(); conn.close()
            self._factors = {
                "Attendance":  round(att, 1),
                "Test Scores": round(avg_score, 1),
                "Fee Rate":    round(fee_rate, 1),
            }
            score = round(att * 0.4 + avg_score * 0.4 + fee_rate * 0.2)
            self._target = max(0, min(100, score))
            self._animate_to(self._score)
        except Exception:
            self._factors = {"Attendance": 75.0, "Test Scores": 70.0, "Fee Rate": 60.0}
            self._target = 72
            self._animate_to(0)

    def _animate_to(self, current):
        if not self._alive:
            return
        if current < self._target:
            current = min(current + 2, self._target)
        elif current > self._target:
            current = max(current - 2, self._target)
        self._score = current
        self._draw_gauge(current)
        if current != self._target:
            self.after(20, lambda: self._animate_to(current))

    def _draw_gauge(self, score):
        c = self._canvas
        c.delete("all")
        s = self._size
        pad = 18
        x0, y0, x1, y1 = pad, pad, s - pad, s - pad
        color = "#EF4444" if score < 50 else ("#F59E0B" if score < 75 else "#10B981")

        # Track arc
        c.create_arc(x0, y0, x1, y1, start=-210, extent=240,
                     style="arc", outline="#2D2D2D", width=10)

        if score > 0:
            extent = score / 100 * 240
            # Neon glow layers (wider, dimmer)
            for gw, ga in [(22, 0.12), (16, 0.25)]:
                gc = self._blend(color, "#0A0A0A", ga)
                c.create_arc(x0, y0, x1, y1, start=-210, extent=extent,
                             style="arc", outline=gc, width=gw)
            # Main bright arc
            c.create_arc(x0, y0, x1, y1, start=-210, extent=extent,
                         style="arc", outline=color, width=10)

        cx, cy = s // 2, s // 2 - 6
        c.create_text(cx, cy, text=f"{score}",
                      font=("Segoe UI Variable", 24, "normal"), fill=color)
        c.create_text(cx, cy + 20, text="%",
                      font=("Segoe UI Variable", 10), fill="#6B7280")
        self._score_lbl.configure(text="")

    @staticmethod
    def _blend(hex_color: str, bg: str, alpha: float) -> str:
        """Blend hex_color toward bg by alpha (0=bg, 1=full color)."""
        try:
            r1,g1,b1 = int(hex_color[1:3],16),int(hex_color[3:5],16),int(hex_color[5:7],16)
            r2,g2,b2 = int(bg[1:3],16),int(bg[3:5],16),int(bg[5:7],16)
            r = int(r2 + (r1-r2)*alpha)
            g = int(g2 + (g1-g2)*alpha)
            b = int(b2 + (b1-b2)*alpha)
            return f"#{r:02x}{g:02x}{b:02x}"
        except Exception:
            return hex_color

    def _show_factors_blade(self, _event=None):
        """Pop-up blade showing which factors drive the score."""
        if self._blade_win:
            try: self._blade_win.destroy()
            except Exception: pass
            self._blade_win = None
            return
        try:
            parent = self.winfo_toplevel()
        except Exception:
            return
        blade = ctk.CTkToplevel(parent)
        blade.overrideredirect(True)
        blade.attributes("-topmost", True)
        blade.configure(fg_color=("#FFFFFF", "#18181B"))
        self._blade_win = blade
        blade.update_idletasks()
        gx = self.winfo_rootx()
        gy = self.winfo_rooty()
        blade.geometry(f"230x190+{gx + self._size + 6}+{gy}")

        border = ctk.CTkFrame(blade, fg_color=("#E4E4E7", "#27272A"), corner_radius=12)
        border.pack(fill="both", expand=True, padx=1, pady=1)
        inner = ctk.CTkFrame(border, fg_color=("#FFFFFF", "#18181B"), corner_radius=11)
        inner.pack(fill="both", expand=True, padx=1, pady=1)

        ctk.CTkLabel(inner, text="Academic Health Factors",
                     font=("Segoe UI Variable", 11, "normal"),
                     text_color=("#09090B", "#FAFAFA")).pack(pady=(10, 6))

        COLORS = {"Attendance": "#10B981", "Test Scores": "#4F46E5", "Fee Rate": "#F59E0B"}
        WEIGHTS = {"Attendance": "×0.4", "Test Scores": "×0.4", "Fee Rate": "×0.2"}
        for label, val in self._factors.items():
            row = ctk.CTkFrame(inner, fg_color="transparent")
            row.pack(fill="x", padx=12, pady=3)
            color = COLORS.get(label, "#9CA3AF")
            ctk.CTkLabel(row, text=f"{label} {WEIGHTS.get(label,'')}",
                         font=("Segoe UI Variable", 9), text_color=("#52525B", "#A1A1AA"),
                         anchor="w", width=100).pack(side="left")
            bar = ctk.CTkProgressBar(row, height=5, corner_radius=3,
                                     fg_color=("#E4E4E7", "#27272A"), progress_color=color, width=60)
            bar.set(min(1.0, val / 100))
            bar.pack(side="left", padx=4)
            ctk.CTkLabel(row, text=f"{val:.0f}%",
                         font=("Segoe UI Variable", 10, "normal"),
                         text_color=color).pack(side="left")

        ctk.CTkLabel(inner, text="click gauge to close",
                     font=("Segoe UI Variable", 8), text_color=("#52525B", "#A1A1AA")).pack(pady=(4, 8))

        def _close(e=None):
            self._blade_win = None
            try: blade.destroy()
            except Exception: pass
        blade.bind("<Button-1>", _close)
        blade.bind("<FocusOut>", lambda e: blade.after(150, _close))
        blade.focus_set()

    def destroy(self):
        self._alive = False
        super().destroy()


# ── Face Login Dialog ──────────────────────────────────────────────────────────
class FaceLoginDialog(ctk.CTkToplevel):
    """
    Simulated biometric face-scan login overlay.
    Uses OpenCV to capture a webcam frame, overlays a scanning animation,
    then "authenticates" after 3 seconds (simulation — no actual ML).
    Falls back gracefully if OpenCV / camera unavailable.
    """
    def __init__(self, parent, on_success=None):
        super().__init__(parent)
        self.title("Biometric Login")
        self.geometry("420x480")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.grab_set()
        self.configure(fg_color=("#FAFAFA", "#09090B"))
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw-420)//2}+{(sh-480)//2}")
        self.protocol("WM_DELETE_WINDOW", self._cancel)

        self._on_success = on_success
        self._alive = True
        self._scan_y = 0
        self._phase = "scanning"   # scanning → verified → failed
        self._cap = None

        ctk.CTkLabel(self, text="🔐 Face Recognition",
                     font=("Segoe UI Variable", 20, "normal"),
                     text_color=("#09090B", "#FAFAFA")).pack(pady=(24, 4))
        ctk.CTkLabel(self, text="Position your face in the frame",
                     font=("Segoe UI Variable", 12), text_color=("#6B7280", "#6B7280")).pack()

        # Camera canvas
        self._canvas = tk.Canvas(self, width=320, height=240,
                                 bg="#0A0A0A", highlightthickness=2,
                                 highlightbackground="#4F46E5")
        self._canvas.pack(pady=16)

        self._status_lbl = ctk.CTkLabel(self, text="⠋ Scanning…",
                                        font=("Segoe UI Variable", 14, "normal"),
                                        text_color=("#4F46E5", "#6366F1"))
        self._status_lbl.pack()

        self._bar = ctk.CTkProgressBar(self, width=300, height=6,
                                       corner_radius=3,
                                       fg_color=("#FFFFFF", "#18181B"),
                                       progress_color=("#4F46E5", "#6366F1"))
        self._bar.set(0)
        self._bar.pack(pady=12)

        ctk.CTkButton(self, text="Cancel", command=self._cancel,
                      fg_color="transparent", border_width=1,
                      border_color=("#E4E4E7", "#27272A"), hover_color=("#FFFFFF", "#18181B"),
                      corner_radius=20, width=120).pack()

        self._try_open_camera()
        self._tick(0)

    def _try_open_camera(self):
        try:
            import cv2
            self._cap = cv2.VideoCapture(0)
            if not self._cap.isOpened():
                self._cap = None
        except Exception:
            self._cap = None

    def _tick(self, frame):
        if not self._alive:
            return
        progress = min(1.0, frame / 90)   # 90 frames ≈ 3 s at ~30 fps
        self._bar.set(progress)

        # Draw camera frame or placeholder
        self._draw_frame(frame)

        if frame >= 90:
            self._phase = "verified"
            self._status_lbl.configure(text="✅ Identity Verified",
                                       text_color=("#059669", "#10B981"))
            self._bar.configure(progress_color=("#059669", "#10B981"))
            self._bar.set(1.0)
            self.after(800, self._success)
            return

        spinners = ["⠋","⠙","⠹","⠸","⠼","⠴","⠦","⠧","⠇","⠏"]
        self._status_lbl.configure(
            text=f"{spinners[frame % len(spinners)]} Scanning…  {int(progress*100)}%")
        self.after(33, lambda: self._tick(frame + 1))

    def _draw_frame(self, frame):
        c = self._canvas
        c.delete("all")
        W, H = 320, 240

        # Try live camera
        if self._cap:
            try:
                import cv2
                from PIL import Image, ImageTk
                ret, img = self._cap.read()
                if ret:
                    img = cv2.resize(img, (W, H))
                    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                    pil = Image.fromarray(img)
                    self._photo = ImageTk.PhotoImage(pil)
                    c.create_image(0, 0, anchor="nw", image=self._photo)
            except Exception:
                self._cap = None

        if not self._cap:
            # Placeholder: dark bg + face silhouette
            c.create_rectangle(0, 0, W, H, fill="#0A0A0A", outline="")
            # Face oval
            c.create_oval(110, 40, 210, 160, outline="#2D2D2D", width=2)
            c.create_oval(130, 55, 190, 145, fill="#161616", outline="")
            # Eyes
            c.create_oval(145, 80, 160, 95, fill="#4F46E5", outline="")
            c.create_oval(170, 80, 185, 95, fill="#4F46E5", outline="")
            c.create_text(W//2, 175, text="No camera — simulation mode",
                          font=("Segoe UI Variable", 9), fill="#4B5563")

        # Corner brackets
        blen, bw = 20, 2
        color = "#10B981" if self._phase == "verified" else "#4F46E5"
        for x, y, dx, dy in [(20,20,1,1),(W-20,20,-1,1),(20,H-20,1,-1),(W-20,H-20,-1,-1)]:
            c.create_line(x, y, x+dx*blen, y, fill=color, width=bw)
            c.create_line(x, y, x, y+dy*blen, fill=color, width=bw)

        # Scan line
        scan_y = int((frame % 60) / 60 * H)
        c.create_line(20, scan_y, W-20, scan_y,
                      fill="#4F46E5" if self._phase != "verified" else "#10B981",
                      width=1)

    def _success(self):
        if self._cap:
            try:
                self._cap.release()
            except Exception:
                pass
        self.grab_release()
        self.destroy()
        if self._on_success:
            self._on_success()

    def _cancel(self):
        self._alive = False
        if self._cap:
            try:
                self._cap.release()
            except Exception:
                pass
        self.grab_release()
        self.destroy()

    def destroy(self):
        self._alive = False
        super().destroy()


# ── Web Server Panel ───────────────────────────────────────────────────────────
class WebServerPanel(ctk.CTkToplevel):
    """
    Shows the embedded FastAPI server status, local URL, and QR code.
    Lets admin start/stop the mobile attendance server.
    """
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Mobile Web Server")
        self.geometry("420x460")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.configure(fg_color=("#FAFAFA", "#09090B"))
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw-420)//2}+{(sh-460)//2}")

        ctk.CTkLabel(self, text="📱 Mobile Attendance Server",
                     font=("Segoe UI Variable", 18, "normal"),
                     text_color=("#09090B", "#FAFAFA")).pack(pady=(24, 4))
        ctk.CTkLabel(self,
                     text="Teachers mark attendance from any phone on the same Wi-Fi",
                     font=("Segoe UI Variable", 11), text_color=("#6B7280", "#6B7280"),
                     wraplength=360).pack(pady=(0, 16))

        self._status_frame = ctk.CTkFrame(self, fg_color=("#FFFFFF", "#18181B"),
                                          corner_radius=14,
                                          border_width=1, border_color=("#E4E4E7", "#27272A"))
        self._status_frame.pack(fill="x", padx=24, pady=8)

        self._dot = ctk.CTkFrame(self._status_frame, width=10, height=10,
                                 corner_radius=5, fg_color=("#DC2626", "#EF4444"))
        self._dot.pack(side="left", padx=(16, 8), pady=16)
        self._status_lbl = ctk.CTkLabel(self._status_frame, text="Server stopped",
                                        font=("Segoe UI Variable", 13), text_color=("#52525B", "#A1A1AA"))
        self._status_lbl.pack(side="left", pady=16)

        self._url_lbl = ctk.CTkLabel(self, text="",
                                     font=("Segoe UI Variable", 15, "normal"),
                                     text_color=("#4F46E5", "#6366F1"))
        self._url_lbl.pack(pady=8)

        self._qr_lbl = ctk.CTkLabel(self, text="")
        self._qr_lbl.pack(pady=4)

        self._toggle_btn = ctk.CTkButton(
            self, text="▶  Start Server",
            fg_color=("#4F46E5", "#6366F1"), hover_color=("#4338CA", "#4F46E5"),
            corner_radius=22, height=46, width=200,
            font=("Segoe UI Variable", 14, "normal"),
            command=self._toggle)
        self._toggle_btn.pack(pady=16)

        ctk.CTkLabel(self,
                     text="Requires: pip install fastapi uvicorn",
                     font=("Segoe UI Variable", 10), text_color=("#F4F4F5", "#27272A")).pack()

        ctk.CTkButton(self, text="Close", command=self.destroy,
                      fg_color="transparent", border_width=1,
                      border_color=("#E4E4E7", "#27272A"), hover_color=("#FFFFFF", "#18181B"),
                      corner_radius=20, width=100).pack(pady=12)

        self._refresh_status()

    def _toggle(self):
        try:
            from web_server import start_server, is_running, FASTAPI_AVAILABLE
            if not FASTAPI_AVAILABLE:
                self._status_lbl.configure(
                    text="FastAPI/uvicorn not installed", text_color=("#DC2626", "#EF4444"))
                return
            if not is_running():
                url = start_server()
                self.after(1500, self._refresh_status)
            else:
                self._status_lbl.configure(
                    text="Server runs until app closes", text_color=("#D97706", "#F59E0B"))
        except Exception as e:
            self._status_lbl.configure(text=str(e)[:40], text_color=("#DC2626", "#EF4444"))

    def _refresh_status(self):
        try:
            from web_server import is_running, get_server_url, FASTAPI_AVAILABLE
            if not FASTAPI_AVAILABLE:
                self._status_lbl.configure(
                    text="FastAPI not installed — pip install fastapi uvicorn",
                    text_color=("#D97706", "#F59E0B"))
                return
            if is_running():
                url = get_server_url() or ""
                self._dot.configure(fg_color=("#059669", "#10B981"))
                self._status_lbl.configure(text="Running", text_color=("#059669", "#10B981"))
                self._url_lbl.configure(text=url)
                self._toggle_btn.configure(text="⏹  Running (auto-stops on exit)")
                self._try_show_qr(url)
            else:
                self._dot.configure(fg_color=("#DC2626", "#EF4444"))
                self._status_lbl.configure(text="Server stopped", text_color=("#52525B", "#A1A1AA"))
                self._url_lbl.configure(text="")
                self._toggle_btn.configure(text="▶  Start Server")
        except Exception:
            pass

    def _try_show_qr(self, url):
        try:
            import qrcode
            from PIL import ImageTk
            qr = qrcode.QRCode(box_size=4, border=2)
            qr.add_data(url)
            qr.make(fit=True)
            img = qr.make_image(fill_color="#4F46E5", back_color="#0A0A0A")
            self._qr_photo = ImageTk.PhotoImage(img)
            self._qr_lbl.configure(image=self._qr_photo, text="")
        except Exception:
            self._qr_lbl.configure(
                text="Install qrcode[pil] to show QR",
                font=("Segoe UI Variable", 10), text_color=("#F4F4F5", "#27272A"))


# ── Blockchain Integrity Panel ─────────────────────────────────────────────────
class BlockchainPanel(ctk.CTkToplevel):
    """
    UI for sealing and verifying grade integrity via SHA-256 hash chain.
    """
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Grade Integrity — Blockchain")
        self.geometry("500x520")
        self.resizable(False, True)
        self.attributes("-topmost", True)
        self.configure(fg_color=("#FAFAFA", "#09090B"))
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw-500)//2}+{(sh-520)//2}")

        ctk.CTkLabel(self, text="🔗 Grade Integrity Chain",
                     font=("Segoe UI Variable", 20, "normal"),
                     text_color=("#09090B", "#FAFAFA")).pack(pady=(24, 4))
        ctk.CTkLabel(self,
                     text="SHA-256 hash chain — detects any tampering with grade records",
                     font=("Segoe UI Variable", 11), text_color=("#6B7280", "#6B7280"),
                     wraplength=440).pack(pady=(0, 16))

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(pady=8)
        ctk.CTkButton(btn_row, text="🔒 Seal Grades Now",
                      fg_color=("#4F46E5", "#6366F1"), hover_color=("#4338CA", "#4F46E5"),
                      corner_radius=20, height=42, width=180,
                      font=("Segoe UI Variable", 13, "normal"),
                      command=self._seal).pack(side="left", padx=8)
        ctk.CTkButton(btn_row, text="🔍 Verify Chain",
                      fg_color=("#FFFFFF", "#18181B"), hover_color=("#E4E4E7", "#27272A"),
                      border_width=1, border_color=("#4F46E5", "#6366F1"),
                      corner_radius=20, height=42, width=160,
                      font=("Segoe UI Variable", 13),
                      command=self._verify).pack(side="left", padx=8)

        self._result_frame = ctk.CTkFrame(self, fg_color=("#FFFFFF", "#18181B"),
                                          corner_radius=12,
                                          border_width=1, border_color=("#E4E4E7", "#27272A"))
        self._result_frame.pack(fill="x", padx=24, pady=12)
        self._result_lbl = ctk.CTkLabel(self._result_frame,
                                        text="Press Seal or Verify to begin.",
                                        font=("Segoe UI Variable", 12),
                                        text_color=("#52525B", "#A1A1AA"),
                                        wraplength=420, justify="left")
        self._result_lbl.pack(padx=16, pady=16)

        ctk.CTkLabel(self, text="Recent Blocks",
                     font=("Segoe UI Variable", 13, "normal"),
                     text_color=("#09090B", "#FAFAFA")).pack(anchor="w", padx=24, pady=(8, 4))

        self._chain_scroll = ctk.CTkScrollableFrame(self, fg_color="transparent",
                                                    height=160)
        self._chain_scroll.pack(fill="x", padx=16, pady=4)

        ctk.CTkButton(self, text="Close", command=self.destroy,
                      fg_color="transparent", border_width=1,
                      border_color=("#E4E4E7", "#27272A"), hover_color=("#FFFFFF", "#18181B"),
                      corner_radius=20, width=100).pack(pady=12)

        self._load_chain()

    def _seal(self):
        try:
            from blockchain_integrity import seal_grades
            block = seal_grades()
            self._result_lbl.configure(
                text=(f"✅ Block #{block['index']} sealed\n"
                      f"Hash: {block['block_hash'][:32]}…\n"
                      f"Time: {block['timestamp'][:19]}"),
                text_color=("#059669", "#10B981"))
            self._result_frame.configure(border_color=("#059669", "#10B981"))
            self._load_chain()
        except Exception as e:
            self._result_lbl.configure(text=f"Error: {e}", text_color=("#DC2626", "#EF4444"))

    def _verify(self):
        """Animated verification sequence: scans hashes, shows shield result."""
        self._result_lbl.configure(text="⠋  Initializing scan…", text_color=("#4F46E5", "#6366F1"))
        self._result_frame.configure(border_color=("#4F46E5", "#6366F1"))
        self.update_idletasks()

        SPINNERS = ["⠋","⠙","⠹","⠸","⠼","⠴","⠦","⠧","⠇","⠏"]
        STEPS = [
            "Fetching grade records from database…",
            "Computing SHA-256 hash for each block…",
            "Comparing stored vs computed hashes…",
            "Validating chain linkage integrity…",
            "Cross-checking timestamps…",
        ]

        def _run_step(i):
            if i < len(STEPS):
                spin = SPINNERS[i % len(SPINNERS)]
                self._result_lbl.configure(
                    text=f"{spin}  {STEPS[i]}", text_color=("#4F46E5", "#6366F1"))
                self.after(420, lambda: _run_step(i + 1))
            else:
                _finish()

        def _finish():
            try:
                from blockchain_integrity import verify_chain
                result = verify_chain()
                valid = result["valid"]
            except Exception as e:
                valid = False
                result = {"message": f"Error: {e}"}

            if valid:
                msg_ok = "🛡  Verified: No Tampering Detected\n\n" + result["message"]
                self._result_lbl.configure(
                    text=msg_ok,
                    text_color=("#059669", "#10B981"))
                self._result_frame.configure(border_color=("#059669", "#10B981"))
            else:
                msg_fail = "⚠  Integrity Violation Detected\n\n" + result["message"]
                self._result_lbl.configure(
                    text=msg_fail,
                    text_color=("#DC2626", "#EF4444"))
                self._result_frame.configure(border_color=("#DC2626", "#EF4444"))

        _run_step(0)

    def _load_chain(self):
        for w in self._chain_scroll.winfo_children():
            w.destroy()
        try:
            from blockchain_integrity import get_chain_summary
            blocks = get_chain_summary()
            if not blocks:
                ctk.CTkLabel(self._chain_scroll,
                             text="No blocks yet — seal grades first.",
                             font=("Segoe UI Variable", 11), text_color=("#52525B", "#A1A1AA")).pack()
                return
            for b in blocks:
                row = ctk.CTkFrame(self._chain_scroll, fg_color=("#FFFFFF", "#18181B"),
                                   corner_radius=8)
                row.pack(fill="x", pady=3)
                ctk.CTkLabel(row,
                             text=f"#{b['block_index']}",
                             font=("Segoe UI Variable", 11, "normal"),
                             text_color=("#4F46E5", "#6366F1"), width=32).pack(side="left", padx=8, pady=8)
                ctk.CTkLabel(row,
                             text=str(b["timestamp"])[:16],
                             font=("Segoe UI Variable", 10), text_color=("#6B7280", "#6B7280"),
                             width=110).pack(side="left")
                ctk.CTkLabel(row,
                             text=b["block_hash"][:20] + "…",
                             font=("Segoe UI Variable", 10), text_color=("#52525B", "#A1A1AA")).pack(side="left", padx=8)
        except Exception:
            pass


# ── Progress Toast ─────────────────────────────────────────────────────────────
class ProgressToast:
    """
    Non-blocking slide-in toast from bottom-right with optional progress bar.
    Usage:
        t = ProgressToast(root, "Exporting PDF…")
        t.set_progress(0.6, "60%")
        t.finish("✅ Export complete")   # auto-dismisses after 2.5 s
        t.error("❌ Export failed")
    """
    _W, _H = 320, 72

    def __init__(self, parent, message: str, show_progress: bool = True):
        self._parent = parent
        self._alive  = True
        self._win    = tk.Toplevel(parent)
        self._win.overrideredirect(True)
        self._win.attributes("-topmost", True)
        self._win.configure(bg="#161616")
        self._win.attributes("-alpha", 0.0)

        # Position: bottom-right of parent
        self._reposition()

        # Card frame
        card = tk.Frame(self._win, bg="#161616",
                        highlightthickness=1, highlightbackground="#2D2D2D")
        card.pack(fill="both", expand=True)

        self._msg_var = tk.StringVar(value=message)
        tk.Label(card, textvariable=self._msg_var,
                 bg="#161616", fg="#F9FAFB",
                 font=("Segoe UI Variable", 12), anchor="w",
                 padx=14, pady=10).pack(fill="x")

        if show_progress:
            self._canvas = tk.Canvas(card, height=4, bg="#2D2D2D",
                                     highlightthickness=0)
            self._canvas.pack(fill="x", padx=14, pady=(0, 10))
            self._bar_id = None
            self._set_bar(0.0, "#4F46E5")
        else:
            self._canvas = None

        self._slide_in()

    def _reposition(self):
        try:
            self._win.update_idletasks()
            sw = self._parent.winfo_screenwidth()
            sh = self._parent.winfo_screenheight()
            x  = sw - self._W - 24
            y  = sh - self._H - 60
            self._win.geometry(f"{self._W}x{self._H}+{x}+{y}")
        except Exception:
            pass

    def _set_bar(self, progress: float, color: str):
        if not self._canvas:
            return
        try:
            self._canvas.delete("all")
            w = self._canvas.winfo_width() or self._W - 28
            self._canvas.create_rectangle(0, 0, int(w * progress), 4,
                                          fill=color, outline="")
        except Exception:
            pass

    def _slide_in(self, step=0):
        if not self._alive:
            return
        try:
            alpha = min(1.0, step / 8)
            self._win.attributes("-alpha", alpha)
            if step < 8:
                self._win.after(20, lambda: self._slide_in(step + 1))
        except Exception:
            pass

    def set_progress(self, value: float, label: str = ""):
        """value: 0.0–1.0"""
        if not self._alive:
            return
        try:
            if label:
                self._msg_var.set(label)
            self._set_bar(value, "#4F46E5")
        except Exception:
            pass

    def finish(self, message: str = "Done"):
        if not self._alive:
            return
        try:
            self._msg_var.set(message)
            self._set_bar(1.0, "#10B981")
            self._win.after(2500, self._dismiss)
        except Exception:
            pass

    def error(self, message: str = "Error"):
        if not self._alive:
            return
        try:
            self._msg_var.set(message)
            self._set_bar(1.0, "#EF4444")
            self._win.after(3000, self._dismiss)
        except Exception:
            pass

    def _dismiss(self, step=8):
        if not self._alive:
            return
        try:
            alpha = max(0.0, step / 8)
            self._win.attributes("-alpha", alpha)
            if step > 0:
                self._win.after(20, lambda: self._dismiss(step - 1))
            else:
                self._alive = False
                self._win.destroy()
        except Exception:
            pass


# ── Blade Panel (slide-in student detail) ─────────────────────────────────────
class BladePanel:
    """
    Slides in from the right over the main content.
    Shows full student detail: scores, attendance %, success score, actions.
    Call BladePanel(parent_frame, student_dict) to open.
    """
    def __init__(self, parent, student: dict):
        self._parent  = parent
        self._student = student
        self._alive   = True

        # Semi-transparent dim overlay
        self._overlay = tk.Frame(parent, bg="#000000")
        self._overlay.place(relx=0, rely=0, relwidth=1, relheight=1)
        self._overlay.configure(cursor="arrow")
        self._overlay.bind("<Button-1>", lambda e: self.close())
        self._overlay.lift()
        self._set_overlay_alpha(0)

        # Blade frame — starts off-screen to the right
        self._blade = ctk.CTkFrame(parent, fg_color=("#FAFAFA", "#09090B"),
                                   corner_radius=0,
                                   border_width=1, border_color=("#E4E4E7", "#27272A"),
                                   width=380)
        self._blade.place(relx=1.0, rely=0, relwidth=0, relheight=1)
        self._blade.lift()
        self._blade.pack_propagate(False)

        self._build_content()
        self._animate_open(0)

    def _set_overlay_alpha(self, pct: int):
        """pct 0-40 → overlay darkness."""
        try:
            # Simulate alpha by cycling bg between transparent and dark
            # (tk.Frame doesn't support real alpha, so we use a dark color)
            gray = max(0, min(40, pct))
            hex_c = f"#{gray:02x}{gray:02x}{gray:02x}"
            self._overlay.configure(bg=hex_c)
        except Exception:
            pass

    def _animate_open(self, step):
        if not self._alive:
            return
        total = 12
        progress = min(1.0, step / total)
        # Ease out cubic
        t = progress
        ease = 1 - (1 - t) ** 3
        relx  = 1.0 - 0.30 * ease   # blade width = 30% of parent
        self._set_overlay_alpha(int(40 * ease))
        try:
            self._blade.place(relx=relx, rely=0, relwidth=0.30 * ease + 0.001,
                              relheight=1)
            self._blade.lift()
            if step < total:
                self._parent.after(16, lambda: self._animate_open(step + 1))
        except Exception:
            pass

    def _animate_close(self, step):
        total = 10
        progress = min(1.0, step / total)
        t = progress
        ease = t * t
        relx = 0.70 + 0.30 * ease
        self._set_overlay_alpha(int(40 * (1 - ease)))
        try:
            self._blade.place(relx=relx, rely=0,
                              relwidth=max(0.001, 0.30 * (1 - ease)),
                              relheight=1)
            if step < total:
                self._parent.after(16, lambda: self._animate_close(step + 1))
            else:
                self._alive = False
                self._blade.destroy()
                self._overlay.destroy()
        except Exception:
            pass

    def close(self):
        if self._alive:
            self._animate_close(0)

    def _build_content(self):
        s = self._student
        sid = s.get("id")

        scroll = ctk.CTkScrollableFrame(self._blade, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=0, pady=0)

        # Header
        hdr = ctk.CTkFrame(scroll, fg_color=("#FFFFFF", "#18181B"), corner_radius=0)
        hdr.pack(fill="x")
        ctk.CTkButton(hdr, text="✕", width=32, height=32, corner_radius=16,
                      fg_color="transparent", hover_color=("#F4F4F5", "#27272A"),
                      font=("Segoe UI Variable", 16), text_color=("#52525B", "#A1A1AA"),
                      command=self.close).pack(side="right", padx=12, pady=12)
        ctk.CTkLabel(hdr, text=s.get("name", "Student"),
                     font=("Segoe UI Variable", 18, "normal"),
                     text_color=("#09090B", "#FAFAFA")).pack(side="left", padx=16, pady=16)

        # Roll + class pills
        meta = ctk.CTkFrame(scroll, fg_color="transparent")
        meta.pack(fill="x", padx=16, pady=(4, 0))
        for txt, color in [
            (f"Roll: {s.get('roll_no','—')}", "#4F46E5"),
            (f"Class: {s.get('class_name','—')}", "#0F766E"),
        ]:
            ctk.CTkLabel(meta, text=txt,
                         font=("Segoe UI Variable", 11, "normal"), text_color=color,
                         fg_color=("#FFFFFF", "#18181B"), corner_radius=10,
                         padx=10, pady=4).pack(side="left", padx=(0, 8))

        ctk.CTkFrame(scroll, height=1, fg_color=("#E4E4E7", "#27272A")).pack(
            fill="x", padx=16, pady=12)

        # Success score
        if sid:
            try:
                from student_success import compute_success_score
                sc = compute_success_score(sid)
                if "error" not in sc:
                    self._score_card(scroll, sc)
            except Exception:
                pass

        # Recent scores
        self._scores_section(scroll, sid)

        # Action buttons
        ctk.CTkFrame(scroll, height=1, fg_color=("#E4E4E7", "#27272A")).pack(
            fill="x", padx=16, pady=12)
        for txt, color, cmd in [
            ("📧 Draft Alert Email", "#4F46E5",
             lambda: self._draft_email(sid)),
            ("📊 Full Report Card",  "#0F766E",
             lambda: None),
        ]:
            ctk.CTkButton(scroll, text=txt, fg_color=color,
                          hover_color=("#E4E4E7", "#27272A"), corner_radius=20,
                          height=38, font=("Segoe UI Variable", 12),
                          command=cmd).pack(fill="x", padx=16, pady=4)

    def _score_card(self, parent, sc: dict):
        RISK_COLOR = {"ok": "#10B981", "amber": "#F59E0B", "critical": "#EF4444"}
        color = RISK_COLOR.get(sc["risk"], "#9CA3AF")
        card = ctk.CTkFrame(parent, fg_color=("#FFFFFF", "#18181B"), corner_radius=12,
                            border_width=1, border_color=color)
        card.pack(fill="x", padx=16, pady=4)
        ctk.CTkLabel(card, text="Success Score",
                     font=("Segoe UI Variable", 11), text_color=("#6B7280", "#6B7280")).pack(
                     anchor="w", padx=14, pady=(10, 0))
        ctk.CTkLabel(card, text=f"{sc['success_score']}/100",
                     font=("Segoe UI Variable", 28, "normal"),
                     text_color=color).pack(anchor="w", padx=14)
        # Component bars
        for label, val, mx in [
            ("Attendance", sc["components"]["attendance"], 40),
            ("Academic",   sc["components"]["academic"],   40),
            ("Library",    sc["components"]["library"],    20),
        ]:
            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=14, pady=2)
            ctk.CTkLabel(row, text=label, font=("Segoe UI Variable", 10),
                         text_color=("#6B7280", "#6B7280"), width=70,
                         anchor="w").pack(side="left")
            bar = ctk.CTkProgressBar(row, height=5, corner_radius=3,
                                     fg_color=("#E4E4E7", "#27272A"),
                                     progress_color=color, width=120)
            bar.set(val / mx if mx else 0)
            bar.pack(side="left", padx=6)
            ctk.CTkLabel(row, text=f"{val}/{mx}",
                         font=("Segoe UI Variable", 10),
                         text_color=("#52525B", "#A1A1AA")).pack(side="left")
        ctk.CTkFrame(card, height=8, fg_color="transparent").pack()

    def _scores_section(self, parent, student_id):
        ctk.CTkLabel(parent, text="Recent Scores",
                     font=("Segoe UI Variable", 13, "normal"),
                     text_color=("#09090B", "#FAFAFA")).pack(anchor="w", padx=16, pady=(4, 4))
        try:
            scores = dm.fetch_scores_by_student(student_id) if student_id else []
        except Exception:
            scores = []
        if not scores:
            ctk.CTkLabel(parent, text="No scores recorded.",
                         font=("Segoe UI Variable", 11), text_color=("#52525B", "#A1A1AA")).pack(
                         anchor="w", padx=16)
            return
        for sc in scores[:6]:
            row = ctk.CTkFrame(parent, fg_color=("#FFFFFF", "#18181B"), corner_radius=8)
            row.pack(fill="x", padx=16, pady=2)
            subj = sc.get("subject_name") or sc.get("exam_name") or "—"
            score_val = sc.get("score", 0)
            color = "#10B981" if score_val >= 75 else (
                "#F59E0B" if score_val >= 50 else "#EF4444")
            ctk.CTkLabel(row, text=subj[:22],
                         font=("Segoe UI Variable", 11), text_color=("#374151", "#D1D5DB"),
                         anchor="w").pack(side="left", padx=10, pady=7)
            ctk.CTkLabel(row, text=f"{score_val}%",
                         font=("Segoe UI Variable", 12, "normal"),
                         text_color=color).pack(side="right", padx=10)

    def _draft_email(self, student_id):
        if not student_id:
            return
        try:
            from student_success import draft_guardian_email
            result = draft_guardian_email(student_id)
            if result["drafted"]:
                EmailOutboxPanel(self._parent.winfo_toplevel())
            else:
                score = result.get("score", {})
                risk = score.get("risk", "ok")
                if risk == "ok":
                    # Show a small info toast
                    pass
        except Exception:
            pass


# ── Email Outbox Panel ─────────────────────────────────────────────────────────
class EmailOutboxPanel(ctk.CTkToplevel):
    """Teacher approval queue for auto-drafted guardian alert emails."""
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Guardian Email Outbox")
        self.geometry("640x520")
        self.resizable(False, True)
        self.attributes("-topmost", True)
        self.configure(fg_color=BG)
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw-640)//2}+{(sh-520)//2}")

        ctk.CTkLabel(self, text="📧 Guardian Alert Outbox",
                     font=("Segoe UI Variable", 18, "normal"),
                     text_color=T1).pack(pady=(20, 4), padx=20, anchor="w")
        ctk.CTkLabel(self,
                     text="Review and approve auto-drafted emails before sending",
                     font=("Segoe UI Variable", 11), text_color=T3).pack(
                     padx=20, anchor="w")

        self._scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self._scroll.pack(fill="both", expand=True, padx=16, pady=12)

        ctk.CTkButton(self, text="Close", command=self.destroy,
                      fg_color="transparent", border_width=1,
                      border_color=BORDER, hover_color=GLASS,
                      corner_radius=20).pack(pady=12)

        self._load()

    def _load(self):
        for w in self._scroll.winfo_children():
            w.destroy()
        try:
            from student_success import get_pending_emails, approve_email, reject_email
            emails = get_pending_emails()
        except Exception:
            emails = []

        if not emails:
            EmptyState(self._scroll, icon="📭",
                       title="Outbox is empty",
                       subtitle="No pending guardian emails.").pack(
                       fill="both", expand=True)
            return

        for em in emails:
            card = ctk.CTkFrame(self._scroll, fg_color=CARD,
                                corner_radius=12, border_width=1,
                                border_color=YELLOW)
            card.pack(fill="x", pady=6)
            ctk.CTkLabel(card,
                         text=f"To: {em.get('to_address') or '(no email on file)'}",
                         font=("Segoe UI Variable", 11), text_color=T3,
                         anchor="w").pack(padx=14, pady=(10, 0), anchor="w")
            ctk.CTkLabel(card,
                         text=em.get("subject", "")[:60],
                         font=("Segoe UI Variable", 13, "normal"), text_color=T1,
                         anchor="w", wraplength=560).pack(
                         padx=14, pady=(2, 4), anchor="w")
            ctk.CTkLabel(card,
                         text=f"Score: {em.get('success_score','?')}/100  "
                              f"| Student: {em.get('student_name','')} "
                              f"({em.get('roll_no','')})",
                         font=("Segoe UI Variable", 11), text_color=T2,
                         anchor="w").pack(padx=14, anchor="w")
            btn_row = ctk.CTkFrame(card, fg_color="transparent")
            btn_row.pack(anchor="e", padx=14, pady=10)
            eid = em["id"]
            ctk.CTkButton(btn_row, text="✅ Approve",
                          fg_color=("#052E16", "#052E16"), hover_color=("#059669", "#10B981"),
                          border_width=1, border_color=("#059669", "#10B981"),
                          corner_radius=16, height=32, width=100,
                          font=("Segoe UI Variable", 11),
                          command=lambda i=eid: [approve_email(i, 0),
                                                 self._load()]).pack(
                          side="left", padx=4)
            ctk.CTkButton(btn_row, text="✕ Reject",
                          fg_color=("#2D0A0A", "#2D0A0A"), hover_color=("#DC2626", "#EF4444"),
                          border_width=1, border_color=("#DC2626", "#EF4444"),
                          corner_radius=16, height=32, width=100,
                          font=("Segoe UI Variable", 11),
                          command=lambda i=eid: [reject_email(i),
                                                 self._load()]).pack(
                          side="left", padx=4)


# ── Sentinel Security Panel ────────────────────────────────────────────────────
class SentinelPanel(ctk.CTkToplevel):
    """Admin view of security events, login fingerprints, and MFA overrides."""
    def __init__(self, parent, user_id: int = 0):
        super().__init__(parent)
        self.title("🛡 Sentinel Security Suite")
        self.geometry("700x560")
        self.resizable(False, True)
        self.attributes("-topmost", True)
        self.configure(fg_color=BG)
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw-700)//2}+{(sh-560)//2}")
        self._user_id = user_id

        # ── Radar status row ──────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=20, pady=(20, 0))
        ctk.CTkLabel(hdr, text="🛡 Sentinel Security Suite",
                     font=("Segoe UI Variable", 20, "normal"),
                     text_color=T1).pack(side="left")
        # Radar dot — green=clear, red=threat
        self._radar_dot = ctk.CTkFrame(hdr, width=12, height=12,
                                       corner_radius=6, fg_color=GREEN)
        self._radar_dot.pack(side="right", padx=(0, 4))
        self._radar_lbl = ctk.CTkLabel(hdr, text="All Clear",
                                       font=("Segoe UI Variable", 10),
                                       text_color=GREEN)
        self._radar_lbl.pack(side="right", padx=(0, 6))

        ctk.CTkLabel(self,
                     text="Login fingerprints · New-device alerts · Behavioral audit",
                     font=("Segoe UI Variable", 11), text_color=T3).pack(
                     padx=20, anchor="w")

        self._check_threat_level()

        tabs = ctk.CTkTabview(self, fg_color=CARD,
                              segmented_button_fg_color=("#F4F4F5", "#27272A"),
                              segmented_button_selected_color=P,
                              text_color=T2)
        tabs.pack(fill="both", expand=True, padx=16, pady=12)

        t_events  = tabs.add("Security Events")
        t_devices = tabs.add("Known Devices")

        self._build_events(t_events)
        self._build_devices(t_devices)

        ctk.CTkButton(self, text="Close", command=self.destroy,
                      fg_color="transparent", border_width=1,
                      border_color=BORDER, hover_color=GLASS,
                      corner_radius=20).pack(pady=12)

    def _build_events(self, tab):
        try:
            from sentinel import get_unresolved_events, resolve_event
            events = get_unresolved_events()
        except Exception:
            events = []

        scroll = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        scroll.pack(fill="both", expand=True)

        SEV_COLOR = {"info": "#3B82F6", "warning": YELLOW, "critical": RED}

        if not events:
            EmptyState(scroll, icon="✅", title="No security events",
                       subtitle="All clear.").pack(fill="both", expand=True)
            return

        for ev in events:
            color = SEV_COLOR.get(ev.get("severity", "info"), "#3B82F6")
            card = ctk.CTkFrame(scroll, fg_color=CARD, corner_radius=10,
                                border_width=1, border_color=color)
            card.pack(fill="x", pady=4)
            ctk.CTkLabel(card,
                         text=f"  {ev.get('event_type','')}",
                         font=("Segoe UI Variable", 13, "normal"),
                         text_color=color, anchor="w").pack(
                         padx=14, pady=(10, 2), anchor="w")
            user = ev.get("username") or f"User #{ev.get('user_id','?')}"
            ts   = str(ev.get("created_at", ""))[:16]
            ctk.CTkLabel(card,
                         text=f"{user}  ·  {ts}",
                         font=("Segoe UI Variable", 10), text_color=T3,
                         anchor="w").pack(padx=14, anchor="w")
            detail = ev.get("detail", "")
            if detail:
                try:
                    import json as _j
                    d = _j.loads(detail)
                    detail = "  ".join(f"{k}: {v}" for k, v in d.items())
                except Exception:
                    pass
                ctk.CTkLabel(card, text=detail[:80],
                             font=("Segoe UI Variable", 10), text_color=T3,
                             anchor="w").pack(padx=14, pady=(0, 6), anchor="w")
            eid = ev["id"]
            ctk.CTkButton(card, text="Resolve", width=80, height=28,
                          corner_radius=14, fg_color=("#F4F4F5", "#27272A"),
                          hover_color=P, font=("Segoe UI Variable", 11),
                          command=lambda i=eid: [resolve_event(i),
                                                 self._build_events(tab)]).pack(
                          side="right", padx=14, pady=8)

    def _check_threat_level(self):
        """Check recent failed logins; turn radar red if >= 3 in last hour."""
        try:
            conn = __import__('data_manager').get_db_connection()
            if not conn:
                return
            cur = conn.cursor()
            cur.execute("""
                SELECT COUNT(*) FROM audit_logs
                WHERE action='LOGIN_FAILED'
                  AND created_at >= DATE_SUB(NOW(), INTERVAL 1 HOUR)
            """)
            fails = cur.fetchone()[0]
            cur.close(); conn.close()
        except Exception:
            fails = 0

        if fails >= 3:
            self._radar_dot.configure(fg_color=RED)
            self._radar_lbl.configure(text=f"{fails} failed logins!", text_color=RED)
            self._pulse_radar(True)
        else:
            self._radar_dot.configure(fg_color=GREEN)
            self._radar_lbl.configure(text="All Clear", text_color=GREEN)

    def _pulse_radar(self, state=True):
        try:
            self._radar_dot.configure(fg_color=RED if state else "#7F1D1D")
            self._radar_dot.after(500, lambda: self._pulse_radar(not state))
        except Exception:
            pass

    def _build_devices(self, tab):
        try:
            from sentinel import get_login_history
            devices = get_login_history(self._user_id)
        except Exception:
            devices = []

        scroll = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        scroll.pack(fill="both", expand=True)

        if not devices:
            EmptyState(scroll, icon="💻", title="No device history",
                       subtitle="Login fingerprints appear here.").pack(
                       fill="both", expand=True)
            return

        for d in devices:
            card = ctk.CTkFrame(scroll, fg_color=CARD, corner_radius=10)
            card.pack(fill="x", pady=4)
            ctk.CTkLabel(card,
                         text=f"  💻  {d.get('hostname','Unknown')}",
                         font=("Segoe UI Variable", 13, "normal"),
                         text_color=T1, anchor="w").pack(
                         padx=14, pady=(10, 2), anchor="w")
            ctk.CTkLabel(card,
                         text=(f"IP: {d.get('ip_address','?')}  ·  "
                               f"Logins: {d.get('login_count',0)}  ·  "
                               f"Last: {str(d.get('last_seen',''))[:16]}"),
                         font=("Segoe UI Variable", 10), text_color=T3,
                         anchor="w").pack(padx=14, pady=(0, 10), anchor="w")


# ── Updater Dialog ─────────────────────────────────────────────────────────────
class UpdaterDialog(ctk.CTkToplevel):
    """Check for updates against GitHub and offer download."""
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Check for Updates")
        self.geometry("420x300")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.configure(fg_color=BG)
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw-420)//2}+{(sh-300)//2}")

        ctk.CTkLabel(self, text="🔄 Check for Updates",
                     font=("Segoe UI Variable", 18, "normal"),
                     text_color=T1).pack(pady=(24, 4))

        from updater import LOCAL_VERSION
        ctk.CTkLabel(self, text=f"Current version: v{LOCAL_VERSION}",
                     font=("Segoe UI Variable", 12), text_color=T3).pack()

        self._status = ctk.CTkLabel(self, text="Checking…",
                                    font=("Segoe UI Variable", 13), text_color=T2)
        self._status.pack(pady=16)

        self._bar = ctk.CTkProgressBar(self, width=300, mode="indeterminate",
                                       height=6, corner_radius=3,
                                       progress_color=P)
        self._bar.pack()
        self._bar.start()

        self._dl_btn = ctk.CTkButton(self, text="⬇ Download Update",
                                     fg_color=P, hover_color=PH,
                                     corner_radius=20, height=42, width=200,
                                     font=("Segoe UI Variable", 13, "normal"))
        self._notes = ctk.CTkLabel(self, text="",
                                   font=("Segoe UI Variable", 11), text_color=T3,
                                   wraplength=360)

        ctk.CTkButton(self, text="Close", command=self.destroy,
                      fg_color="transparent", border_width=1,
                      border_color=BORDER, hover_color=GLASS,
                      corner_radius=20, width=100).pack(pady=16)

        from updater import check_for_updates
        check_for_updates(lambda r: self.after(0, lambda: self._show_result(r)))

    def _show_result(self, result):
        try:
            self._bar.stop()
            self._bar.pack_forget()
            if result.get("error"):
                self._status.configure(
                    text=f"⚠ {result['error']}", text_color=YELLOW)
                return
            if result["has_update"]:
                self._status.configure(
                    text=f"✅ Update available: v{result['remote']}",
                    text_color=GREEN)
                if result.get("notes"):
                    self._notes.configure(text=result["notes"])
                    self._notes.pack(pady=4)
                from updater import open_download_page
                url = result.get("download_url", "")
                self._dl_btn.configure(command=lambda: open_download_page(url))
                self._dl_btn.pack(pady=8)
            else:
                self._status.configure(
                    text=f"✅ You're up to date (v{result['local']})",
                    text_color=GREEN)
        except Exception:
            pass


# ── Score Anomaly Dialog ───────────────────────────────────────────────────────
class AnomalyDialog(ctk.CTkToplevel):
    """
    Shown when zero_trust.check_score_anomaly() flags a suspicious score.
    Teacher can Confirm (save anyway) or Correct (cancel and re-enter).
    """
    def __init__(self, parent, anomaly: dict, score: float, student_name: str = ""):
        super().__init__(parent)
        self.title("⚠ Score Anomaly Detected")
        self.geometry("460x320")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.grab_set()
        self.configure(fg_color=BG)
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw-460)//2}+{(sh-320)//2}")
        self._result = False   # True = confirmed, False = cancel

        SEV_COLOR = {"high": RED, "medium": YELLOW, "low": "#3B82F6"}
        color = SEV_COLOR.get(anomaly.get("severity", "low"), YELLOW)

        ctk.CTkLabel(self, text="⚠  Score Anomaly Detected",
                     font=("Segoe UI Variable", 18, "normal"),
                     text_color=color).pack(pady=(24, 4))

        card = ctk.CTkFrame(self, fg_color=CARD, corner_radius=12,
                            border_width=1, border_color=color)
        card.pack(fill="x", padx=24, pady=8)

        ctk.CTkLabel(card,
                     text=f"Student: {student_name}   |   Score entered: {score}",
                     font=("Segoe UI Variable", 12), text_color=T2,
                     anchor="w").pack(padx=16, pady=(12, 4), anchor="w")
        ctk.CTkLabel(card,
                     text=anomaly.get("reason", "Unusual score detected."),
                     font=("Segoe UI Variable", 12), text_color=T1,
                     wraplength=380, anchor="w").pack(padx=16, pady=(0, 12), anchor="w")

        if anomaly.get("historical_avg") is not None:
            ctk.CTkLabel(self,
                         text=f"Historical average: {anomaly['historical_avg']}%   "
                              f"Z-score: {anomaly.get('z_score', '?')}",
                         font=("Segoe UI Variable", 11), text_color=T3).pack()

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(pady=20)
        ctk.CTkButton(btn_row, text="✏ Correct Score", width=140, height=40,
                      corner_radius=20, fg_color="transparent",
                      border_width=1, border_color=BORDER,
                      hover_color=("#F4F4F5", "#27272A"), font=("Segoe UI Variable", 13),
                      command=self._cancel).pack(side="left", padx=8)
        ctk.CTkButton(btn_row, text="✅ Save Anyway", width=140, height=40,
                      corner_radius=20, fg_color=color,
                      hover_color=("#D97706", "#D97706"), font=("Segoe UI Variable", 13, "normal"),
                      command=self._confirm).pack(side="left", padx=8)

        self.protocol("WM_DELETE_WINDOW", self._cancel)

    def _confirm(self):
        self._result = True
        self.grab_release()
        self.destroy()

    def _cancel(self):
        self._result = False
        self.grab_release()
        self.destroy()

    def get(self) -> bool:
        """Returns True if teacher confirmed saving the anomalous score."""
        self.wait_window()
        return self._result


# ── Omni-Bar Widget ────────────────────────────────────────────────────────────
class OmniBarWidget(ctk.CTkToplevel):
    """
    Spatial Omni-Bar — floating search/command bar (Ctrl+Space).
    Dims the background, expands to center screen with animation.
    """
    def __init__(self, parent, on_action=None):
        super().__init__(parent)
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.0)
        self.configure(fg_color=BG)
        self._on_action = on_action
        self._result_frame = None
        self._job = None
        self._dim_win = None

        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self._sw, self._sh = sw, sh
        w, h = 560, 56
        self._base_x = (sw - w) // 2
        self._base_y = int(sh * 0.28)
        self.geometry(f"{w}x{h}+{self._base_x}+{self._base_y}")

        # Dim overlay behind the bar
        self._dim_win = tk.Toplevel(parent)
        self._dim_win.overrideredirect(True)
        self._dim_win.attributes("-topmost", True)
        self._dim_win.attributes("-alpha", 0.0)
        self._dim_win.configure(bg="#000000")
        self._dim_win.geometry(f"{sw}x{sh}+0+0")
        self._dim_win.bind("<Button-1>", lambda e: self.destroy())

        # Outer border frame
        border = ctk.CTkFrame(self, fg_color=("#E4E4E7", "#27272A"), corner_radius=16)
        border.pack(fill="both", expand=True, padx=1, pady=1)

        inner = ctk.CTkFrame(border, fg_color=GLASS, corner_radius=15)
        inner.pack(fill="both", expand=True, padx=1, pady=1)

        # Search icon + entry
        row = ctk.CTkFrame(inner, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=10)
        ctk.CTkLabel(row, text="⌘", font=("Segoe UI Variable", 18),
                     text_color=P, width=28).pack(side="left")
        self._entry = ctk.CTkEntry(
            row, placeholder_text="Search, calculate, or ask…",
            fg_color="transparent", border_width=0,
            font=("Segoe UI Variable", 15), text_color=T1,
            placeholder_text_color=T3)
        self._entry.pack(side="left", fill="x", expand=True, padx=8)
        ctk.CTkLabel(row, text="Esc", font=("Segoe UI Variable", 10),
                     text_color=T3, fg_color=("#F4F4F5", "#27272A"),
                     corner_radius=4, padx=5, pady=2).pack(side="right")

        self._entry.bind("<KeyRelease>", self._on_key)
        self._entry.bind("<Return>", self._on_enter)
        self._entry.bind("<Escape>", lambda e: self.destroy())
        self._entry.focus_set()
        self.bind("<FocusOut>", self._on_focus_out)

        # Animate in
        self._animate_in(0)

    def _animate_in(self, step):
        total = 10
        if step > total:
            return
        t = step / total
        ease = 1 - (1 - t) ** 3
        try:
            self.attributes("-alpha", ease)
            if self._dim_win:
                self._dim_win.attributes("-alpha", ease * 0.45)
            if step < total:
                self.after(18, lambda: self._animate_in(step + 1))
        except Exception:
            pass

    def destroy(self):
        try:
            if self._dim_win:
                self._dim_win.destroy()
                self._dim_win = None
        except Exception:
            pass
        try:
            super().destroy()
        except Exception:
            pass

    def _on_focus_out(self, e):
        # Delay to allow button clicks inside result frame
        self.after(200, self._check_focus)

    def _check_focus(self):
        try:
            focused = self.focus_get()
            if focused is None:
                self.destroy()
        except Exception:
            pass

    def _on_key(self, _e):
        if self._job:
            self.after_cancel(self._job)
        self._job = self.after(300, self._resolve)

    def _on_enter(self, _e):
        if self._job:
            self.after_cancel(self._job)
        self._resolve()

    def _resolve(self):
        query = self._entry.get().strip()
        if not query:
            self._clear_results()
            return
        try:
            from omnibar import resolve
            result = resolve(query)
        except Exception as e:
            result = {"type": "error", "message": str(e)}
        self._show_result(result)

    def _clear_results(self):
        if self._result_frame:
            try:
                self._result_frame.destroy()
            except Exception:
                pass
            self._result_frame = None
        self.geometry(f"560x56+{self.winfo_x()}+{self.winfo_y()}")

    def _show_result(self, result: dict):
        self._clear_results()
        rtype = result.get("type", "unknown")

        if rtype == "unknown":
            return

        # Build result panel below the bar
        self._result_frame = ctk.CTkFrame(self, fg_color=GLASS,
                                          corner_radius=12,
                                          border_width=1, border_color=BORDER)
        self._result_frame.pack(fill="x", padx=4, pady=(0, 4))

        if rtype == "math":
            self._row(self._result_frame,
                      f"= {result['result']}",
                      f"{result['expression']}",
                      "🧮", P)

        elif rtype == "stat":
            self._row(self._result_frame,
                      result.get("value", ""),
                      f"{result.get('title','')}  ·  {result.get('detail','')}",
                      "📊", GREEN)

        elif rtype == "student_list":
            students = result.get("students", [])
            for s in students[:4]:
                def _open(st=s):
                    if self._on_action:
                        self._on_action({"type": "open_blade", "student": st})
                    self.destroy()
                self._row(self._result_frame,
                          s.get("name", ""),
                          f"Roll: {s.get('roll_no','')}  ·  {s.get('class_name','')}",
                          "🎓", P, command=_open)

        elif rtype == "at_risk_list":
            students = result.get("students", [])
            RISK_C = {"amber": YELLOW, "critical": RED}
            for s in students[:4]:
                color = RISK_C.get(s.get("risk", "amber"), YELLOW)
                self._row(self._result_frame,
                          s.get("name", ""),
                          f"Score: {s.get('success_score','')}  ·  {s.get('risk','').upper()}",
                          "⚠", color)

        elif rtype == "table":
            rows = result.get("rows", [])
            cols = result.get("columns", [])
            ctk.CTkLabel(self._result_frame,
                         text=result.get("title", "Results"),
                         font=("Segoe UI Variable", 12, "normal"),
                         text_color=T1).pack(anchor="w", padx=14, pady=(10, 4))
            for r in rows[:5]:
                vals = "  ·  ".join(str(r.get(c, ""))[:20] for c in cols)
                ctk.CTkLabel(self._result_frame, text=vals,
                             font=("Segoe UI Variable", 11), text_color=T2,
                             anchor="w").pack(anchor="w", padx=14, pady=2)
            ctk.CTkFrame(self._result_frame, height=8,
                         fg_color="transparent").pack()

        elif rtype == "action":
            action = result.get("action", "")
            target = result.get("target", "")
            def _exec():
                if self._on_action:
                    self._on_action(result)
                self.destroy()
            self._row(self._result_frame,
                      f"Execute: {action.replace('_',' ').title()}",
                      f"Target: {target}",
                      "⚡", TEAL, command=_exec)

        elif rtype == "help":
            for cmd, desc in result.get("commands", []):
                self._row(self._result_frame, cmd, desc, "›", T3)

        elif rtype in ("info", "error"):
            color = RED if rtype == "error" else T2
            self._row(self._result_frame,
                      result.get("message", ""),
                      "", "ℹ" if rtype == "info" else "✕", color)

        # Resize window to fit
        self.update_idletasks()
        h = 56 + self._result_frame.winfo_reqheight() + 8
        self.geometry(f"560x{min(h, 420)}+{self.winfo_x()}+{self.winfo_y()}")

    def _row(self, parent, title: str, subtitle: str, icon: str,
             color: str, command=None):
        row = ctk.CTkFrame(parent, fg_color="transparent",
                           cursor="hand2" if command else "arrow")
        row.pack(fill="x", padx=8, pady=2)
        ctk.CTkLabel(row, text=icon, font=("Segoe UI Variable", 14),
                     text_color=color, width=24).pack(side="left", padx=(8, 4))
        txt = ctk.CTkFrame(row, fg_color="transparent")
        txt.pack(side="left", fill="x", expand=True, pady=6)
        ctk.CTkLabel(txt, text=str(title)[:60],
                     font=("Segoe UI Variable", 13, "normal"),
                     text_color=T1, anchor="w").pack(anchor="w")
        if subtitle:
            ctk.CTkLabel(txt, text=str(subtitle)[:80],
                         font=("Segoe UI Variable", 10), text_color=T3,
                         anchor="w").pack(anchor="w")
        if command:
            row.bind("<Button-1>", lambda e: command())
            row.bind("<Enter>", lambda e: row.configure(fg_color=("#F4F4F5", "#27272A")))
            row.bind("<Leave>", lambda e: row.configure(fg_color="transparent"))


# ── Multi-Tenant Panel ─────────────────────────────────────────────────────────
class MultiTenantPanel(ctk.CTkToplevel):
    """
    Admin panel to manage multiple school branches (tenants).
    Each branch has its own isolated database.
    """
    def __init__(self, parent):
        super().__init__(parent)
        self.title("🏫 Multi-Branch Management")
        self.geometry("680x580")
        self.resizable(False, True)
        self.attributes("-topmost", True)
        self.configure(fg_color=BG)
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw-680)//2}+{(sh-580)//2}")

        ctk.CTkLabel(self, text="🏫 Multi-Branch Management",
                     font=("Segoe UI Variable", 20, "normal"),
                     text_color=T1).pack(pady=(20, 4), padx=20, anchor="w")
        ctk.CTkLabel(self,
                     text="Switch between school branches — each with its own isolated database",
                     font=("Segoe UI Variable", 11), text_color=T3).pack(padx=20, anchor="w")

        # Active tenant banner
        self._banner = ctk.CTkFrame(self, fg_color=("#052E16", "#052E16"), corner_radius=10,
                                    border_width=1, border_color=GREEN)
        self._banner.pack(fill="x", padx=20, pady=12)
        self._banner_lbl = ctk.CTkLabel(self._banner, text="",
                                        font=("Segoe UI Variable", 12), text_color=GREEN)
        self._banner_lbl.pack(padx=16, pady=10)
        self._refresh_banner()

        # Tenant list
        self._scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self._scroll.pack(fill="both", expand=True, padx=16, pady=4)

        # Add tenant form
        form = ctk.CTkFrame(self, fg_color=CARD, corner_radius=12,
                            border_width=1, border_color=BORDER)
        form.pack(fill="x", padx=16, pady=8)
        ctk.CTkLabel(form, text="Add New Branch",
                     font=("Segoe UI Variable", 13, "normal"),
                     text_color=T1).pack(anchor="w", padx=14, pady=(10, 4))

        fields_row = ctk.CTkFrame(form, fg_color="transparent")
        fields_row.pack(fill="x", padx=14, pady=4)
        self._f_name   = ctk.CTkEntry(fields_row, placeholder_text="Branch Name",
                                      width=140, height=34, fg_color=("#F4F4F5", "#27272A"),
                                      border_color=BORDER)
        self._f_name.pack(side="left", padx=(0, 6))
        self._f_host   = ctk.CTkEntry(fields_row, placeholder_text="DB Host",
                                      width=120, height=34, fg_color=("#F4F4F5", "#27272A"),
                                      border_color=BORDER)
        self._f_host.pack(side="left", padx=(0, 6))
        self._f_db     = ctk.CTkEntry(fields_row, placeholder_text="DB Name",
                                      width=110, height=34, fg_color=("#F4F4F5", "#27272A"),
                                      border_color=BORDER)
        self._f_db.pack(side="left", padx=(0, 6))
        self._f_user   = ctk.CTkEntry(fields_row, placeholder_text="User",
                                      width=80, height=34, fg_color=("#F4F4F5", "#27272A"),
                                      border_color=BORDER)
        self._f_user.pack(side="left", padx=(0, 6))
        self._f_pass   = ctk.CTkEntry(fields_row, placeholder_text="Password",
                                      show="•", width=90, height=34,
                                      fg_color=("#F4F4F5", "#27272A"), border_color=BORDER)
        self._f_pass.pack(side="left", padx=(0, 6))
        ctk.CTkButton(fields_row, text="+ Add", width=60, height=34,
                      corner_radius=8, fg_color=P, hover_color=PH,
                      font=("Segoe UI Variable", 12),
                      command=self._add_tenant).pack(side="left")

        ctk.CTkButton(self, text="Close", command=self.destroy,
                      fg_color="transparent", border_width=1,
                      border_color=BORDER, hover_color=GLASS,
                      corner_radius=20).pack(pady=12)

        self._load_tenants()

    def _refresh_banner(self):
        try:
            from multi_tenant import get_active_tenant
            t = get_active_tenant()
            if t:
                self._banner_lbl.configure(
                    text=f"✅ Active Branch: {t['name']}  ({t['db_name']} @ {t['db_host']})")
                self._banner.configure(border_color=GREEN)
            else:
                self._banner_lbl.configure(
                    text="🏠 Default Branch (local database)")
                self._banner.configure(border_color=BORDER)
        except Exception:
            pass

    def _load_tenants(self):
        for w in self._scroll.winfo_children():
            w.destroy()
        try:
            from multi_tenant import get_all_tenants, switch_tenant, \
                remove_tenant, test_tenant_connection, reset_to_default_tenant
            tenants = get_all_tenants()
        except Exception:
            tenants = []

        if not tenants:
            EmptyState(self._scroll, icon="🏫",
                       title="No branches configured",
                       subtitle="Add a branch using the form below.").pack(
                       fill="both", expand=True)
            return

        for t in tenants:
            card = ctk.CTkFrame(self._scroll, fg_color=CARD, corner_radius=10,
                                border_width=1, border_color=BORDER)
            card.pack(fill="x", pady=4)
            ctk.CTkLabel(card, text=f"  🏫  {t['name']}",
                         font=("Segoe UI Variable", 14, "normal"),
                         text_color=T1, anchor="w").pack(
                         side="left", padx=14, pady=12)
            ctk.CTkLabel(card,
                         text=f"{t['db_name']} @ {t['db_host']}",
                         font=("Segoe UI Variable", 10), text_color=T3).pack(
                         side="left", padx=4)
            tid = t["id"]
            btn_row = ctk.CTkFrame(card, fg_color="transparent")
            btn_row.pack(side="right", padx=10)
            ctk.CTkButton(btn_row, text="Switch", width=70, height=30,
                          corner_radius=15, fg_color=P, hover_color=PH,
                          font=("Segoe UI Variable", 11),
                          command=lambda i=tid: self._switch(i)).pack(
                          side="left", padx=3)
            ctk.CTkButton(btn_row, text="Test", width=55, height=30,
                          corner_radius=15, fg_color=("#F4F4F5", "#27272A"),
                          hover_color=GLASS, font=("Segoe UI Variable", 11),
                          command=lambda i=tid: self._test(i)).pack(
                          side="left", padx=3)
            ctk.CTkButton(btn_row, text="✕", width=30, height=30,
                          corner_radius=15, fg_color=("#2D0A0A", "#2D0A0A"),
                          hover_color=RED, font=("Segoe UI Variable", 11),
                          command=lambda i=tid: [remove_tenant(i),
                                                  self._load_tenants()]).pack(
                          side="left", padx=3)

        # Reset to default button
        ctk.CTkButton(self._scroll, text="↩ Reset to Default Branch",
                      fg_color="transparent", border_width=1,
                      border_color=BORDER, hover_color=GLASS,
                      corner_radius=16, height=34,
                      font=("Segoe UI Variable", 12),
                      command=lambda: [reset_to_default_tenant(),
                                       self._refresh_banner(),
                                       self._load_tenants()]).pack(
                      fill="x", pady=8)

    def _switch(self, tenant_id: str):
        try:
            from multi_tenant import switch_tenant
            ok = switch_tenant(tenant_id)
            if ok:
                self._refresh_banner()
                self._load_tenants()
            else:
                ctk.CTkLabel(self, text="Switch failed — check DB credentials",
                             text_color=RED,
                             font=("Segoe UI Variable", 11)).pack()
        except Exception as e:
            pass

    def _test(self, tenant_id: str):
        try:
            from multi_tenant import test_tenant_connection
            result = test_tenant_connection(tenant_id)
            msg = "✅ Connection OK" if result["ok"] else f"❌ {result['error']}"
            color = GREEN if result["ok"] else RED
            toast = ctk.CTkLabel(self, text=msg, font=("Segoe UI Variable", 12),
                                 text_color=color, fg_color=("#F4F4F5", "#27272A"),
                                 corner_radius=10, padx=12, pady=6)
            toast.pack(pady=4)
            self.after(3000, toast.destroy)
        except Exception:
            pass

    def _add_tenant(self):
        name = self._f_name.get().strip()
        host = self._f_host.get().strip() or "localhost"
        db   = self._f_db.get().strip()
        user = self._f_user.get().strip() or "root"
        pw   = self._f_pass.get()
        if not name or not db:
            return
        try:
            from multi_tenant import add_tenant
            add_tenant(name, host, user, pw, db)
            for e in [self._f_name, self._f_host, self._f_db,
                      self._f_user, self._f_pass]:
                e.delete(0, "end")
            self._load_tenants()
        except Exception:
            pass


# ── Crash Report Panel ─────────────────────────────────────────────────────────
class CrashReportPanel(ctk.CTkToplevel):
    """Admin view of local crash dumps collected by crash_reporter."""
    def __init__(self, parent):
        super().__init__(parent)
        self.title("🐛 Crash Reports & Telemetry")
        self.geometry("680x520")
        self.resizable(False, True)
        self.attributes("-topmost", True)
        self.configure(fg_color=BG)
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw-680)//2}+{(sh-520)//2}")

        ctk.CTkLabel(self, text="🐛 Crash Reports & Telemetry",
                     font=("Segoe UI Variable", 20, "normal"),
                     text_color=T1).pack(pady=(20, 4), padx=20, anchor="w")
        ctk.CTkLabel(self,
                     text="Anonymized crash dumps — no PII, no passwords, filenames only",
                     font=("Segoe UI Variable", 11), text_color=T3).pack(padx=20, anchor="w")

        # ── Uptime Health Graph ───────────────────────────────────────────────
        self._draw_uptime_graph()

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=8)
        ctk.CTkButton(btn_row, text="🔄 Refresh", width=90, height=32,
                      corner_radius=16, fg_color=("#F4F4F5", "#27272A"), hover_color=GLASS,
                      font=("Segoe UI Variable", 12),
                      command=self._load).pack(side="left", padx=(0, 8))
        ctk.CTkButton(btn_row, text="🗑 Clear All", width=90, height=32,
                      corner_radius=16, fg_color=("#2D0A0A", "#2D0A0A"), hover_color=RED,
                      font=("Segoe UI Variable", 12),
                      command=self._clear).pack(side="left")

        self._scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self._scroll.pack(fill="both", expand=True, padx=16, pady=4)

        ctk.CTkButton(self, text="Close", command=self.destroy,
                      fg_color="transparent", border_width=1,
                      border_color=BORDER, hover_color=GLASS,
                      corner_radius=20).pack(pady=12)

        self._load()

    def _draw_uptime_graph(self):
        """Draw a 24-bar uptime health graph using tk.Canvas."""
        import random, math
        graph_frame = ctk.CTkFrame(self, fg_color=CARD, corner_radius=12,
                                   border_width=1, border_color=BORDER)
        graph_frame.pack(fill="x", padx=20, pady=(8, 0))

        hdr = ctk.CTkFrame(graph_frame, fg_color="transparent")
        hdr.pack(fill="x", padx=14, pady=(10, 4))
        ctk.CTkLabel(hdr, text="App Uptime — Last 24 Hours",
                     font=("Segoe UI Variable", 12, "normal"),
                     text_color=T1).pack(side="left")

        # Fetch crash count per hour from audit_logs
        hourly = [0] * 24
        try:
            conn = __import__('data_manager').get_db_connection()
            if conn:
                cur = conn.cursor()
                cur.execute("""
                    SELECT HOUR(created_at) as hr, COUNT(*) as n
                    FROM audit_logs
                    WHERE action LIKE '%ERROR%' OR action LIKE '%CRASH%'
                      AND created_at >= DATE_SUB(NOW(), INTERVAL 24 HOUR)
                    GROUP BY hr
                """)
                for row in cur.fetchall():
                    hourly[int(row[0])] = int(row[1])
                cur.close(); conn.close()
        except Exception:
            pass

        W, H = 620, 60
        canvas = tk.Canvas(graph_frame, width=W, height=H,
                           bg=CARD, highlightthickness=0)
        canvas.pack(padx=14, pady=(0, 10))

        bar_w = W // 24 - 2
        for i, crashes in enumerate(hourly):
            x0 = i * (bar_w + 2) + 2
            x1 = x0 + bar_w
            if crashes == 0:
                color = GREEN
                bar_h = H - 10
            elif crashes <= 2:
                color = YELLOW
                bar_h = int((H - 10) * 0.6)
            else:
                color = RED
                bar_h = int((H - 10) * 0.3)
            y0 = H - bar_h - 2
            canvas.create_rectangle(x0, y0, x1, H - 2,
                                    fill=color, outline="", width=0)

        # Uptime % label
        crash_hours = sum(1 for c in hourly if c > 0)
        uptime_pct = round((24 - crash_hours) / 24 * 100, 1)
        color = GREEN if uptime_pct >= 95 else (YELLOW if uptime_pct >= 80 else RED)
        ctk.CTkLabel(graph_frame,
                     text=f"✅ {uptime_pct}% uptime  ·  {crash_hours} hour(s) with errors",
                     font=("Segoe UI Variable", 11), text_color=color).pack(
                     padx=14, pady=(0, 10), anchor="w")

    def _load(self):
        for w in self._scroll.winfo_children():
            w.destroy()
        try:
            from crash_reporter import get_recent_reports
            reports = get_recent_reports(20)
        except Exception:
            reports = []

        if not reports:
            EmptyState(self._scroll, icon="✅",
                       title="No crash reports",
                       subtitle="The app has been running cleanly.").pack(
                       fill="both", expand=True)
            return

        for r in reports:
            sev_color = RED if r.get("exception") not in ("", None) else GREEN
            card = ctk.CTkFrame(self._scroll, fg_color=CARD, corner_radius=10,
                                border_width=1, border_color=sev_color)
            card.pack(fill="x", pady=4)

            hdr = ctk.CTkFrame(card, fg_color="transparent")
            hdr.pack(fill="x", padx=14, pady=(10, 2))
            ctk.CTkLabel(hdr,
                         text=f"💥 {r.get('exception','Unknown')}",
                         font=("Segoe UI Variable", 13, "normal"),
                         text_color=sev_color, anchor="w").pack(side="left")
            ctk.CTkLabel(hdr,
                         text=r.get("timestamp", "")[:19],
                         font=("Segoe UI Variable", 10), text_color=T3).pack(side="right")

            ctk.CTkLabel(card,
                         text=r.get("message", "")[:100],
                         font=("Segoe UI Variable", 11), text_color=T2,
                         anchor="w", wraplength=580).pack(
                         padx=14, pady=(0, 4), anchor="w")

            meta = (f"v{r.get('app_version','?')}  ·  "
                    f"Python {r.get('python','?')}  ·  "
                    f"{r.get('os','?')}  ·  "
                    f"ID: {r.get('install_id','?')}")
            ctk.CTkLabel(card, text=meta,
                         font=("Segoe UI Variable", 9), text_color=T3,
                         anchor="w").pack(padx=14, pady=(0, 8), anchor="w")

            # Expandable traceback
            tb = r.get("traceback", "")
            if tb:
                def _show_tb(tb=tb, c=card):
                    tb_win = ctk.CTkToplevel(self)
                    tb_win.title("Traceback")
                    tb_win.geometry("640x400")
                    tb_win.configure(fg_color=BG)
                    tb_win.attributes("-topmost", True)
                    box = ctk.CTkTextbox(tb_win, fg_color=CARD,
                                        font=("Consolas", 11),
                                        text_color=("#65A30D", "#A3E635"))
                    box.pack(fill="both", expand=True, padx=12, pady=12)
                    box.insert("end", tb)
                    box.configure(state="disabled")
                ctk.CTkButton(card, text="View Traceback",
                              width=120, height=26, corner_radius=13,
                              fg_color=("#F4F4F5", "#27272A"), hover_color=GLASS,
                              font=("Segoe UI Variable", 10),
                              command=_show_tb).pack(
                              anchor="e", padx=14, pady=(0, 8))

    def _clear(self):
        try:
            from crash_reporter import clear_reports
            clear_reports()
            self._load()
        except Exception:
            pass


# ── Guardian Pulse Panel ───────────────────────────────────────────────────────
class GuardianPulsePanel(ctk.CTkToplevel):
    """
    Admin Queue Manager for automated parent absence emails.
    Shows Pending Dispatches and Sent/Failed History with status codes.
    """
    _STATUS_COLOR = {
        "pending":   "#F59E0B",
        "sent":      "#10B981",
        "failed":    "#EF4444",
        "cancelled": "#6B7280",
    }
    _STATUS_ICON = {
        "pending":   "\u23f3",
        "sent":      "\u2705",
        "failed":    "\u274c",
        "cancelled": "\u26d4",
    }

    def __init__(self, parent):
        super().__init__(parent)
        self.title("Guardian Pulse — Dispatch Queue")
        self.geometry("780x580")
        self.resizable(False, True)
        self.attributes("-topmost", True)
        self.configure(fg_color=BG)
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw-780)//2}+{(sh-580)//2}")
        self._filter = "all"

        # ── Header ────────────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=24, pady=(20, 4))
        ctk.CTkLabel(hdr, text="\U0001f4ec  Guardian Pulse",
                     font=("Segoe UI Variable", 20, "normal"),
                     text_color=T1).pack(side="left")
        ctk.CTkButton(hdr, text="\u21ba Refresh", width=90, height=32,
                      corner_radius=16, fg_color=("#F4F4F5", "#27272A"), hover_color=GLASS,
                      font=("Segoe UI Variable", 12),
                      command=self._load).pack(side="right")

        ctk.CTkLabel(self,
                     text="Automated absence alerts — 30-min delayed email dispatch to parents",
                     font=("Segoe UI Variable", 11), text_color=T3).pack(
                     padx=24, anchor="w")

        # ── KPI strip ─────────────────────────────────────────────────────────
        self._kpi_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._kpi_frame.pack(fill="x", padx=24, pady=(12, 4))

        # ── Filter tabs ───────────────────────────────────────────────────────
        tab_row = ctk.CTkFrame(self, fg_color="transparent")
        tab_row.pack(fill="x", padx=24, pady=(4, 0))
        self._tab_btns = {}
        for label in ("all", "pending", "sent", "failed", "cancelled"):
            btn = ctk.CTkButton(
                tab_row, text=label.title(), width=90, height=30,
                corner_radius=15,
                fg_color=P if label == "all" else "#25252A",
                hover_color=PH,
                font=("Segoe UI Variable", 12),
                command=lambda l=label: self._set_filter(l)
            )
            btn.pack(side="left", padx=(0, 6))
            self._tab_btns[label] = btn

        # ── Scroll list ───────────────────────────────────────────────────────
        self._scroll = ctk.CTkScrollableFrame(
            self, fg_color="transparent",
            scrollbar_button_color=("#E4E4E7", "#27272A"),
            scrollbar_button_hover_color=("#52525B", "#A1A1AA")
        )
        self._scroll.pack(fill="both", expand=True, padx=16, pady=8)

        ctk.CTkButton(self, text="Close", command=self.destroy,
                      fg_color="transparent", border_width=1,
                      border_color=BORDER, hover_color=GLASS,
                      corner_radius=20).pack(pady=12)

        self._load()

    # ── Internal ──────────────────────────────────────────────────────────────

    def _set_filter(self, label: str):
        self._filter = label
        for k, btn in self._tab_btns.items():
            btn.configure(fg_color=P if k == label else "#25252A")
        self._load()

    def _load(self):
        # KPI strip
        for w in self._kpi_frame.winfo_children():
            w.destroy()
        try:
            from guardian_pulse import fetch_queue, get_stats
            stats = get_stats()
            for status, color in self._STATUS_COLOR.items():
                n = stats.get(status, 0)
                pill = ctk.CTkFrame(self._kpi_frame, fg_color=CARD,
                                    corner_radius=10,
                                    border_width=1, border_color=color)
                pill.pack(side="left", padx=(0, 8))
                ctk.CTkLabel(pill, text=f"{self._STATUS_ICON[status]} {status.title()}",
                             font=("Segoe UI Variable", 10), text_color=color).pack(
                             padx=12, pady=(6, 0))
                ctk.CTkLabel(pill, text=str(n),
                             font=("Segoe UI Variable", 18, "normal"),
                             text_color=color).pack(padx=12, pady=(0, 6))
        except Exception:
            fetch_queue = lambda **kw: []

        # Row list
        for w in self._scroll.winfo_children():
            w.destroy()

        try:
            from guardian_pulse import fetch_queue, cancel_dispatch, retry_dispatch
            sf = None if self._filter == "all" else self._filter
            rows = fetch_queue(status_filter=sf, limit=80)
        except Exception:
            rows = []

        if not rows:
            EmptyState(self._scroll,
                       icon="\U0001f4ec",
                       title="Queue is empty",
                       subtitle="Absence alerts will appear here when students are marked absent."
                       ).pack(fill="both", expand=True)
            return

        # Column header
        hrow = ctk.CTkFrame(self._scroll, fg_color=P, corner_radius=8)
        hrow.pack(fill="x", pady=(0, 4))
        for txt, w in [("Student", 160), ("Parent Email", 180),
                       ("Scheduled", 130), ("Status", 90), ("Message", 140), ("", 80)]:
            ctk.CTkLabel(hrow, text=txt, width=w,
                         font=("Segoe UI Variable", 11, "normal"),
                         text_color="white", anchor="w").pack(
                         side="left", padx=6, pady=7)

        for job in rows:
            color = self._STATUS_COLOR.get(job["status"], T3)
            icon  = self._STATUS_ICON.get(job["status"], "")
            bg    = CARD if rows.index(job) % 2 == 0 else "#1A1A24"
            row   = ctk.CTkFrame(self._scroll, fg_color=bg, corner_radius=6)
            row.pack(fill="x", pady=2)

            sched = str(job.get("scheduled_at", ""))[:16]
            email = (job.get("parent_email") or "(no email)")[:24]
            msg   = (job.get("status_msg") or "")[:22]

            for val, w in [
                (job.get("student_name", "")[:20], 160),
                (email, 180),
                (sched, 130),
                (f"{icon} {job['status'].title()}", 90),
                (msg, 140),
            ]:
                ctk.CTkLabel(row, text=val, width=w,
                             font=("Segoe UI Variable", 11),
                             text_color=color if "status" in str(w) else T2,
                             anchor="w").pack(side="left", padx=6, pady=7)

            # Action button
            jid = job["id"]
            if job["status"] == "pending":
                ctk.CTkButton(row, text="Cancel", width=70, height=26,
                              corner_radius=13, fg_color=("#2D0A0A", "#2D0A0A"),
                              hover_color=RED, font=("Segoe UI Variable", 10),
                              command=lambda i=jid: [cancel_dispatch(i),
                                                     self._load()]).pack(
                              side="left", padx=4)
            elif job["status"] in ("failed", "cancelled"):
                ctk.CTkButton(row, text="Retry", width=70, height=26,
                              corner_radius=13, fg_color=("#052E16", "#052E16"),
                              hover_color=GREEN, font=("Segoe UI Variable", 10),
                              command=lambda i=jid: [retry_dispatch(i),
                                                     self._load()]).pack(
                              side="left", padx=4)


# ── Intervention Panel ─────────────────────────────────────────────────────────
class InterventionPanel(ctk.CTkToplevel):
    """
    Admin 'Intervention Needed' dashboard.
    Lists every amber/critical student with score breakdown
    and a one-click 'Schedule Parent Meeting' button.
    """
    _RISK_COLOR  = {"critical": "#EF4444", "amber": "#F59E0B", "ok": "#10B981"}
    _RISK_ICON   = {"critical": "\u26a0", "amber": "\U0001f7e1", "ok": "\u2705"}

    def __init__(self, parent, user_id: int = 0):
        super().__init__(parent)
        self.title("Intervention Needed — Risk Assessment")
        self.geometry("820x620")
        self.resizable(False, True)
        self.attributes("-topmost", True)
        self.configure(fg_color=BG)
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw-820)//2}+{(sh-620)//2}")
        self._user_id = user_id

        # ── Header ────────────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=24, pady=(20, 4))
        ctk.CTkLabel(hdr, text="\U0001f6a8  Intervention Needed",
                     font=("Segoe UI Variable", 20, "normal"),
                     text_color=T1).pack(side="left")
        ctk.CTkButton(hdr, text="\u21ba Refresh", width=90, height=32,
                      corner_radius=16, fg_color=("#F4F4F5", "#27272A"), hover_color=GLASS,
                      font=("Segoe UI Variable", 12),
                      command=self._load).pack(side="right")

        ctk.CTkLabel(self,
                     text="Students scoring below 55 — Attendance \u00d70.4  "
                          "Academic \u00d70.4  Library \u00d70.2",
                     font=("Segoe UI Variable", 11), text_color=T3).pack(
                     padx=24, anchor="w")

        # ── KPI strip ─────────────────────────────────────────────────────────
        self._kpi_row = ctk.CTkFrame(self, fg_color="transparent")
        self._kpi_row.pack(fill="x", padx=24, pady=(10, 4))

        # ── Tabs: At-Risk | Meeting Log ───────────────────────────────────────
        self._tabs = ctk.CTkTabview(
            self, fg_color=CARD,
            segmented_button_fg_color=("#F4F4F5", "#27272A"),
            segmented_button_selected_color=P,
            text_color=T2)
        self._tabs.pack(fill="both", expand=True, padx=16, pady=8)
        self._t_risk    = self._tabs.add("At-Risk Students")
        self._t_meeting = self._tabs.add("Meeting Log")

        ctk.CTkButton(self, text="Close", command=self.destroy,
                      fg_color="transparent", border_width=1,
                      border_color=BORDER, hover_color=GLASS,
                      corner_radius=20).pack(pady=12)

        self._load()

    # ── Load ──────────────────────────────────────────────────────────────────

    def _load(self):
        self._load_at_risk()
        self._load_meeting_log()

    def _load_at_risk(self):
        for w in self._t_risk.winfo_children():
            w.destroy()
        for w in self._kpi_row.winfo_children():
            w.destroy()

        try:
            from student_success import get_all_at_risk
            students = get_all_at_risk()
        except Exception:
            students = []

        # KPI pills
        critical = [s for s in students if s["risk"] == "critical"]
        amber    = [s for s in students if s["risk"] == "amber"]
        for label, count, color in [
            ("Critical", len(critical), RED),
            ("At Risk",  len(amber),    YELLOW),
            ("Total",    len(students), T2),
        ]:
            pill = ctk.CTkFrame(self._kpi_row, fg_color=CARD,
                                corner_radius=10, border_width=1,
                                border_color=color)
            pill.pack(side="left", padx=(0, 10))
            ctk.CTkLabel(pill, text=label,
                         font=("Segoe UI Variable", 10), text_color=color).pack(
                         padx=14, pady=(6, 0))
            ctk.CTkLabel(pill, text=str(count),
                         font=("Segoe UI Variable", 20, "normal"),
                         text_color=color).pack(padx=14, pady=(0, 6))

        scroll = ctk.CTkScrollableFrame(
            self._t_risk, fg_color="transparent",
            scrollbar_button_color=("#E4E4E7", "#27272A"),
            scrollbar_button_hover_color=("#52525B", "#A1A1AA"))
        scroll.pack(fill="both", expand=True)

        if not students:
            EmptyState(scroll, icon="\u2705",
                       title="No interventions needed",
                       subtitle="All students are on track.").pack(
                       fill="both", expand=True)
            return

        for s in students:
            self._student_card(scroll, s)

    def _student_card(self, parent, s: dict):
        color = self._RISK_COLOR.get(s["risk"], T3)
        icon  = self._RISK_ICON.get(s["risk"], "")

        card = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=12,
                            border_width=1, border_color=color)
        card.pack(fill="x", pady=5)

        # Top row: name + score badge
        top = ctk.CTkFrame(card, fg_color="transparent")
        top.pack(fill="x", padx=16, pady=(12, 4))

        ctk.CTkLabel(top,
                     text=f"{icon}  {s['name']}",
                     font=("Segoe UI Variable", 14, "normal"),
                     text_color=color, anchor="w").pack(side="left")

        score_badge = ctk.CTkFrame(top, fg_color=color,
                                   corner_radius=10)
        score_badge.pack(side="right")
        ctk.CTkLabel(score_badge,
                     text=f"{s['success_score']}/100",
                     font=("Segoe UI Variable", 13, "normal"),
                     text_color=("#FAFAFA", "#09090B") if s["risk"] == "amber" else "white"
                     ).pack(padx=10, pady=4)

        # Roll + class
        ctk.CTkLabel(card,
                     text=f"Roll: {s.get('roll_no', '?')}",
                     font=("Segoe UI Variable", 11), text_color=T3,
                     anchor="w").pack(padx=16, anchor="w")

        # Component progress bars
        bars_frame = ctk.CTkFrame(card, fg_color="transparent")
        bars_frame.pack(fill="x", padx=16, pady=(8, 4))

        comp = s.get("components", {})
        for label, val, max_val, bar_color in [
            ("Attendance", comp.get("attendance", 0), 40, "#10B981"),
            ("Academic",   comp.get("academic",   0), 40, "#4F46E5"),
            ("Library",    comp.get("library",    0), 20, "#F59E0B"),
        ]:
            row = ctk.CTkFrame(bars_frame, fg_color="transparent")
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text=label,
                         font=("Segoe UI Variable", 10), text_color=T3,
                         width=72, anchor="w").pack(side="left")
            bar = ctk.CTkProgressBar(row, height=5, corner_radius=3,
                                     fg_color=("#E4E4E7", "#27272A"),
                                     progress_color=bar_color, width=160)
            bar.set(val / max_val if max_val else 0)
            bar.pack(side="left", padx=6)
            ctk.CTkLabel(row, text=f"{val}/{max_val}",
                         font=("Segoe UI Variable", 10),
                         text_color=T3).pack(side="left")

        # Action buttons
        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.pack(anchor="e", padx=16, pady=(4, 12))

        sid = s["student_id"]

        ctk.CTkButton(btn_row,
                      text="\U0001f4c5  Schedule Parent Meeting",
                      fg_color=("#052E16", "#052E16"), hover_color=("#059669", "#10B981"),
                      border_width=1, border_color=("#059669", "#10B981"),
                      corner_radius=16, height=34,
                      font=("Segoe UI Variable", 12),
                      command=lambda i=sid, n=s["name"]: self._schedule_meeting(i, n)
                      ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(btn_row,
                      text="\U0001f4e7  Draft Alert Email",
                      fg_color=("#1C1A05", "#1C1A05"), hover_color=("#D97706", "#F59E0B"),
                      border_width=1, border_color=("#D97706", "#F59E0B"),
                      corner_radius=16, height=34,
                      font=("Segoe UI Variable", 12),
                      command=lambda i=sid: self._draft_email(i)
                      ).pack(side="left")

    # ── Actions ───────────────────────────────────────────────────────────────

    def _schedule_meeting(self, student_id: int, name: str):
        """Open a small notes dialog then log the meeting request."""
        dlg = ctk.CTkToplevel(self)
        dlg.title("Schedule Parent Meeting")
        dlg.geometry("400x240")
        dlg.resizable(False, False)
        dlg.attributes("-topmost", True)
        dlg.configure(fg_color=GLASS)
        dlg.grab_set()
        dlg.update_idletasks()
        sw, sh = dlg.winfo_screenwidth(), dlg.winfo_screenheight()
        dlg.geometry(f"+{(sw-400)//2}+{(sh-240)//2}")

        ctk.CTkLabel(dlg,
                     text=f"\U0001f4c5  Schedule Meeting — {name}",
                     font=("Segoe UI Variable", 14, "normal"),
                     text_color=T1).pack(pady=(20, 8), padx=20, anchor="w")
        ctk.CTkLabel(dlg, text="Notes (optional):",
                     font=("Segoe UI Variable", 11), text_color=T3).pack(
                     padx=20, anchor="w")
        notes_entry = ctk.CTkTextbox(dlg, height=70, fg_color=("#F4F4F5", "#27272A"),
                                     border_color=BORDER, border_width=1,
                                     font=("Segoe UI Variable", 12))
        notes_entry.pack(fill="x", padx=20, pady=6)

        def _confirm():
            notes = notes_entry.get("1.0", "end").strip()
            try:
                from student_success import schedule_parent_meeting
                result = schedule_parent_meeting(
                    student_id, self._user_id, notes)
                msg = result["message"]
                ok  = result["ok"]
            except Exception as e:
                msg, ok = str(e), False
            dlg.destroy()
            color = GREEN if ok else RED
            toast = ctk.CTkLabel(self, text=f"  {msg}  ",
                                 font=("Segoe UI Variable", 12), text_color="white",
                                 fg_color=color, corner_radius=10)
            toast.pack(pady=4)
            self.after(3000, toast.destroy)
            if ok:
                self._load_meeting_log()

        btn_row = ctk.CTkFrame(dlg, fg_color="transparent")
        btn_row.pack(pady=12)
        ctk.CTkButton(btn_row, text="Cancel", command=dlg.destroy,
                      fg_color="transparent", border_width=1,
                      border_color=BORDER, hover_color=("#F4F4F5", "#27272A"),
                      corner_radius=16, width=100).pack(side="left", padx=6)
        ctk.CTkButton(btn_row, text="\u2713  Confirm",
                      fg_color=GREEN, hover_color=("#059669", "#059669"),
                      corner_radius=16, width=120,
                      command=_confirm).pack(side="left", padx=6)

    def _draft_email(self, student_id: int):
        try:
            from student_success import draft_guardian_email
            result = draft_guardian_email(student_id)
            if result["drafted"]:
                EmailOutboxPanel(self)
            else:
                risk = result.get("score", {}).get("risk", "ok")
                if risk == "ok":
                    self._show_toast("Student is not at risk — no email drafted.", GREEN)
        except Exception as e:
            self._show_toast(str(e), RED)

    def _show_toast(self, msg: str, color: str):
        toast = ctk.CTkLabel(self, text=f"  {msg}  ",
                             font=("Segoe UI Variable", 12), text_color="white",
                             fg_color=color, corner_radius=10)
        toast.pack(pady=4)
        self.after(3000, toast.destroy)

    # ── Meeting Log tab ───────────────────────────────────────────────────────

    def _load_meeting_log(self):
        for w in self._t_meeting.winfo_children():
            w.destroy()

        try:
            from student_success import get_meeting_log, update_meeting_status
            meetings = get_meeting_log(50)
        except Exception:
            meetings = []

        scroll = ctk.CTkScrollableFrame(
            self._t_meeting, fg_color="transparent",
            scrollbar_button_color=("#E4E4E7", "#27272A"),
            scrollbar_button_hover_color=("#52525B", "#A1A1AA"))
        scroll.pack(fill="both", expand=True)

        if not meetings:
            EmptyState(scroll, icon="\U0001f4c5",
                       title="No meetings scheduled",
                       subtitle="Use 'Schedule Parent Meeting' on an at-risk student."
                       ).pack(fill="both", expand=True)
            return

        STATUS_COLOR = {"scheduled": YELLOW, "completed": GREEN, "cancelled": T3}

        # Column header
        hrow = ctk.CTkFrame(scroll, fg_color=P, corner_radius=8)
        hrow.pack(fill="x", pady=(0, 4))
        for txt, w in [("Student", 160), ("Score", 70),
                       ("Risk", 80), ("Status", 90),
                       ("Requested", 130), ("Notes", 200)]:
            ctk.CTkLabel(hrow, text=txt, width=w,
                         font=("Segoe UI Variable", 11, "normal"),
                         text_color="white", anchor="w").pack(
                         side="left", padx=6, pady=7)

        for i, m in enumerate(meetings):
            sc = m.get("status", "scheduled")
            color = STATUS_COLOR.get(sc, T3)
            bg = CARD if i % 2 == 0 else "#1A1A24"
            row = ctk.CTkFrame(scroll, fg_color=bg, corner_radius=6)
            row.pack(fill="x", pady=2)

            ts = str(m.get("created_at", ""))[:16]
            notes = (m.get("notes") or "")[:28]

            for val, w in [
                (m.get("student_name", "")[:20], 160),
                (f"{m.get('success_score', 0):.0f}/100", 70),
                (m.get("risk_level", "").title(), 80),
                (sc.title(), 90),
                (ts, 130),
                (notes, 200),
            ]:
                ctk.CTkLabel(row, text=val, width=w,
                             font=("Segoe UI Variable", 11),
                             text_color=color if val == sc.title() else T2,
                             anchor="w").pack(side="left", padx=6, pady=7)

            mid = m["id"]
            if sc == "scheduled":
                ctk.CTkButton(row, text="\u2713 Done", width=64, height=26,
                              corner_radius=13, fg_color=("#052E16", "#052E16"),
                              hover_color=GREEN, font=("Segoe UI Variable", 10),
                              command=lambda i=mid: [
                                  update_meeting_status(i, "completed"),
                                  self._load_meeting_log()
                              ]).pack(side="right", padx=4)


# ── DB Pulse Panel ─────────────────────────────────────────────────────────────

class DBPulsePanel(ctk.CTkToplevel):
    """
    Live DB latency arc-gauge + sync status + one-click encrypted backup.
    Auto-refreshes every 5 s while open.
    """
    _REFRESH_MS = 5000

    def __init__(self, parent):
        super().__init__(parent)
        self.title("Database Pulse")
        self.geometry("420x480")
        self.resizable(False, False)
        self.configure(fg_color=BG)
        self.attributes("-topmost", True)
        self._alive = True
        self._after_id = None

        try:
            import db_pulse as _dp
            self._dp = _dp
        except ImportError:
            self._dp = None

        self._build()
        self._refresh()

    def _build(self):
        # Title bar
        ctk.CTkLabel(self, text="Database Pulse",
                     font=("Segoe UI Variable", 16, "normal"),
                     text_color=("#09090B", "#FAFAFA")).pack(pady=(18, 4))
        ctk.CTkLabel(self, text="Live latency & backup status",
                     font=("Segoe UI Variable", 11),
                     text_color=("#6B7280", "#6B7280")).pack()

        # Latency gauge card
        gauge_card = ctk.CTkFrame(self, fg_color=CARD, corner_radius=16)
        gauge_card.pack(fill="x", padx=24, pady=(16, 0))

        self._gauge_canvas = tk.Canvas(gauge_card, width=160, height=160,
                                       bg=CARD, highlightthickness=0)
        self._gauge_canvas.pack(pady=(16, 4))
        self._latency_lbl = ctk.CTkLabel(gauge_card, text="Measuring...",
                                          font=("Segoe UI Variable", 11),
                                          text_color=("#52525B", "#A1A1AA"))
        self._latency_lbl.pack(pady=(0, 14))

        # Sync status card
        sync_card = ctk.CTkFrame(self, fg_color=CARD, corner_radius=16)
        sync_card.pack(fill="x", padx=24, pady=(10, 0))

        rows_cfg = [
            ("Last Backup",  "_lbl_last"),
            ("Backup Age",   "_lbl_age"),
            ("Backup Count", "_lbl_count"),
            ("Sync Status",  "_lbl_sync"),
        ]
        for i, (label, attr) in enumerate(rows_cfg):
            row = ctk.CTkFrame(sync_card, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=(10 if i == 0 else 4,
                                               10 if i == len(rows_cfg)-1 else 0))
            ctk.CTkLabel(row, text=label, font=("Segoe UI Variable", 11),
                         text_color=("#6B7280", "#6B7280"), anchor="w", width=110).pack(side="left")
            lbl = ctk.CTkLabel(row, text="—", font=("Segoe UI Variable", 11, "normal"),
                               text_color=("#09090B", "#FAFAFA"), anchor="e")
            lbl.pack(side="right")
            setattr(self, attr, lbl)

        # Backup button
        self._bak_btn = ctk.CTkButton(
            self, text="Run Encrypted Backup",
            font=("Segoe UI Variable", 12, "normal"),
            fg_color=("#4338CA", "#4F46E5"), hover_color=("#4F46E5", "#6366F1"),
            corner_radius=20, height=40,
            command=self._do_backup,
        )
        self._bak_btn.pack(fill="x", padx=24, pady=(14, 0))

        self._status_lbl = ctk.CTkLabel(self, text="",
                                         font=("Segoe UI Variable", 10),
                                         text_color=("#6B7280", "#6B7280"))
        self._status_lbl.pack(pady=(6, 0))

        ctk.CTkButton(self, text="Close", command=self.destroy,
                      fg_color="transparent", border_width=1,
                      border_color=BORDER, hover_color=CARD,
                      corner_radius=20, height=34).pack(pady=(10, 18))

    def _refresh(self):
        if not self._alive:
            return
        import threading
        threading.Thread(target=self._fetch_and_update, daemon=True).start()
        self._after_id = self.after(self._REFRESH_MS, self._refresh)

    def _fetch_and_update(self):
        if not self._dp:
            return
        latency = self._dp.measure_latency()
        sync    = self._dp.get_sync_status()
        if self._alive:
            self.after(0, lambda: self._update_ui(latency, sync))

    def _update_ui(self, latency: float, sync: dict):
        if not self._alive:
            return
        # Draw latency gauge
        self._draw_latency_arc(latency)

        # Latency label
        if latency < 0:
            self._latency_lbl.configure(text="DB Unreachable", text_color=("#DC2626", "#EF4444"))
        else:
            color = "#10B981" if latency < 50 else ("#F59E0B" if latency < 150 else "#EF4444")
            self._latency_lbl.configure(text=f"{latency} ms round-trip", text_color=color)

        # Sync rows
        self._lbl_last.configure(
            text=sync["last_backup"] if sync["last_backup"] else "Never")
        self._lbl_age.configure(
            text=f"{sync['backup_age_h']}h ago" if sync["backup_age_h"] is not None else "—")
        self._lbl_count.configure(text=str(sync["backup_count"]))

        STATUS_COLOR = {"ok": "#10B981", "stale": "#F59E0B", "never": "#EF4444"}
        STATUS_TEXT  = {"ok": "Synced", "stale": "Stale (>24h)", "never": "No Backup"}
        s = sync["status"]
        self._lbl_sync.configure(text=STATUS_TEXT.get(s, s),
                                  text_color=STATUS_COLOR.get(s, "#9CA3AF"))

    def _draw_latency_arc(self, latency: float):
        c = self._gauge_canvas
        c.delete("all")
        size = 160
        pad  = 18
        x0, y0, x1, y1 = pad, pad, size - pad, size - pad

        # Score: 0 ms=100, 200+ ms=0
        score = max(0, min(100, int(100 - latency / 2))) if latency >= 0 else 0
        color = "#10B981" if score > 66 else ("#F59E0B" if score > 33 else "#EF4444")

        # Track
        c.create_arc(x0, y0, x1, y1, start=-210, extent=240,
                     style="arc", outline="#2D2D2D", width=10)
        if score > 0:
            extent = score / 100 * 240
            for gw, ga in [(22, 0.12), (16, 0.25)]:
                gc = SchoolHealthGauge._blend(color, BG, ga)
                c.create_arc(x0, y0, x1, y1, start=-210, extent=extent,
                             style="arc", outline=gc, width=gw)
            c.create_arc(x0, y0, x1, y1, start=-210, extent=extent,
                         style="arc", outline=color, width=10)

        cx, cy = size // 2, size // 2 - 6
        if latency < 0:
            c.create_text(cx, cy, text="ERR", font=("Segoe UI Variable", 20, "normal"),
                          fill="#EF4444")
        else:
            c.create_text(cx, cy, text=f"{int(latency)}",
                          font=("Segoe UI Variable", 24, "normal"), fill=color)
            c.create_text(cx, cy + 20, text="ms",
                          font=("Segoe UI Variable", 10), fill="#6B7280")

    def _do_backup(self):
        if not self._dp:
            self._status_lbl.configure(text="db_pulse module not available",
                                        text_color=("#DC2626", "#EF4444"))
            return
        self._bak_btn.configure(state="disabled", text="Backing up...")
        self._status_lbl.configure(text="", text_color=("#6B7280", "#6B7280"))
        import threading
        def _run():
            result = self._dp.run_encrypted_backup()
            if self._alive:
                self.after(0, lambda: self._on_backup_done(result))
        threading.Thread(target=_run, daemon=True).start()

    def _on_backup_done(self, result: dict):
        self._bak_btn.configure(state="normal", text="Run Encrypted Backup")
        if result["ok"]:
            import os
            fname = os.path.basename(result["path"])
            self._status_lbl.configure(
                text=f"Saved: {fname}", text_color=("#059669", "#10B981"))
            self._refresh()
        else:
            self._status_lbl.configure(
                text=f"Error: {result['error']}", text_color=("#DC2626", "#EF4444"))

    def destroy(self):
        self._alive = False
        if self._after_id:
            try: self.after_cancel(self._after_id)
            except Exception: pass
        super().destroy()


# ── Academic Roadmap Panel ─────────────────────────────────────────────────────

class RoadmapPanel(ctk.CTkToplevel):
    """
    Student view  : vertical timeline of upcoming events.
    Admin view    : full event list + add/delete deadline manager.
    """
    TYPE_COLOR = {"exam": "#EF4444", "project": "#F59E0B",
                  "fee": "#10B981", "other": "#6B7280"}
    TYPE_ICON  = {"exam": "E", "project": "P", "fee": "$", "other": "o"}

    def __init__(self, parent, mode: str = "student",
                 student_id: int = None, admin_id: int = None):
        super().__init__(parent)
        self.title("Academic Roadmap")
        self.geometry("540x620")
        self.resizable(False, False)
        self.configure(fg_color=BG)
        self.attributes("-topmost", True)
        self._mode = mode
        self._sid  = student_id
        self._aid  = admin_id

        try:
            import academic_roadmap as _ar
            self._ar = _ar
            _ar.ensure_roadmap_table()
        except ImportError:
            self._ar = None

        self._build()
        self._load()

    def _build(self):
        ctk.CTkLabel(self, text="Academic Roadmap",
                     font=("Segoe UI Variable", 16, "normal"),
                     text_color=("#09090B", "#FAFAFA")).pack(pady=(18, 2))
        ctk.CTkLabel(self,
                     text="Upcoming exams, projects & deadlines" if self._mode == "student"
                     else "Global Deadline Manager",
                     font=("Segoe UI Variable", 11), text_color=("#6B7280", "#6B7280")).pack()

        if self._mode == "admin":
            self._build_add_form()

        self._scroll = ctk.CTkScrollableFrame(
            self, fg_color=BG,
            scrollbar_button_color=BORDER,
            scrollbar_button_hover_color=("#52525B", "#A1A1AA"))
        self._scroll.pack(fill="both", expand=True, padx=16, pady=(10, 0))
        self._scroll.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(self, text="Close", command=self.destroy,
                      fg_color="transparent", border_width=1,
                      border_color=BORDER, hover_color=CARD,
                      corner_radius=20, height=34).pack(pady=12)

    def _build_add_form(self):
        form = ctk.CTkFrame(self, fg_color=CARD, corner_radius=12,
                            border_width=1, border_color=BORDER)
        form.pack(fill="x", padx=16, pady=(10, 0))
        form.grid_columnconfigure((0, 1), weight=1)

        self._e_title = ctk.CTkEntry(form, placeholder_text="Event title",
                                     fg_color=("#FAFAFA", "#09090B"), border_color=BORDER)
        self._e_title.grid(row=0, column=0, columnspan=2,
                           sticky="ew", padx=10, pady=(10, 4))

        self._e_date = ctk.CTkEntry(form, placeholder_text="Date YYYY-MM-DD",
                                    fg_color=("#FAFAFA", "#09090B"), border_color=BORDER)
        self._e_date.grid(row=1, column=0, sticky="ew", padx=(10, 4), pady=4)

        self._e_type = ctk.CTkOptionMenu(
            form, values=["exam", "project", "fee", "other"],
            fg_color=("#FAFAFA", "#09090B"), button_color=BORDER,
            button_hover_color=("#52525B", "#A1A1AA"))
        self._e_type.grid(row=1, column=1, sticky="ew", padx=(4, 10), pady=4)

        ctk.CTkButton(form, text="+ Push to All Students",
                      fg_color=("#4338CA", "#4F46E5"), hover_color=("#4F46E5", "#6366F1"),
                      corner_radius=8, height=34,
                      command=self._add_event).grid(
            row=2, column=0, columnspan=2,
            sticky="ew", padx=10, pady=(4, 10))

    def _add_event(self):
        if not self._ar: return
        title = self._e_title.get().strip()
        date  = self._e_date.get().strip()
        etype = self._e_type.get()
        if not title or not date: return
        self._ar.add_event(title, date, etype, class_id=None,
                           created_by=self._aid)
        self._e_title.delete(0, "end")
        self._e_date.delete(0, "end")
        self._load()

    def _load(self):
        for w in self._scroll.winfo_children():
            w.destroy()
        if not self._ar:
            ctk.CTkLabel(self._scroll, text="academic_roadmap module not found",
                         text_color=("#DC2626", "#EF4444")).grid(row=0, column=0, pady=20)
            return

        events = (self._ar.get_events_for_student(self._sid)
                  if self._mode == "student"
                  else self._ar.get_all_events())

        if not events:
            ctk.CTkLabel(self._scroll, text="No upcoming events.",
                         text_color=("#6B7280", "#6B7280"),
                         font=("Segoe UI Variable", 12)).grid(row=0, column=0, pady=30)
            return

        for i, ev in enumerate(events):
            self._draw_node(i, ev)

    def _draw_node(self, row: int, ev: dict):
        color = self.TYPE_COLOR.get(ev["event_type"], "#6B7280")
        icon  = self.TYPE_ICON.get(ev["event_type"], "o")

        card = ctk.CTkFrame(self._scroll, fg_color=CARD,
                            corner_radius=10, border_width=1,
                            border_color=BORDER)
        card.grid(row=row, column=0, sticky="ew", pady=4)
        card.grid_columnconfigure(1, weight=1)

        # Colored type badge
        badge = ctk.CTkFrame(card, fg_color=color,
                             width=32, height=32, corner_radius=16)
        badge.grid(row=0, column=0, rowspan=2, padx=(12, 10), pady=10)
        badge.grid_propagate(False)
        ctk.CTkLabel(badge, text=icon, font=("Segoe UI Variable", 11, "normal"),
                     text_color=("#09090B", "#FAFAFA")).place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(card, text=ev["title"],
                     font=("Segoe UI Variable", 12, "normal"),
                     text_color=("#09090B", "#FAFAFA"),
                     anchor="w").grid(row=0, column=1, sticky="w", pady=(10, 0))

        date_str = str(ev["event_date"])[:10]
        cls_str  = f"  |  {ev.get('class_name','')}" if self._mode == "admin" else ""
        ctk.CTkLabel(card, text=f"{date_str}{cls_str}",
                     font=("Segoe UI Variable", 10), text_color=("#6B7280", "#6B7280"),
                     anchor="w").grid(row=1, column=1, sticky="w", pady=(0, 10))

        if self._mode == "admin":
            ctk.CTkButton(card, text="X", width=28, height=28,
                          fg_color="transparent", hover_color=("#FEF2F2", "#27272A"),
                          text_color=("#DC2626", "#EF4444"), corner_radius=14,
                          command=lambda eid=ev["event_id"]: self._delete(eid)
                          ).grid(row=0, column=2, rowspan=2, padx=10)

    def _delete(self, event_id: int):
        if self._ar:
            self._ar.delete_event(event_id)
            self._load()


# ── Resource Vault Panel ───────────────────────────────────────────────────────

class ResourceVaultPanel(ctk.CTkToplevel):
    """
    Student : browse resources, star ⭐, download with progress bar,
              inline PDF viewer (fitz).
    Admin   : usage analytics + upload.
    """
    TYPE_ICON  = {"pdf": "PDF", "lecture": "VID", "summary": "AI", "other": "DOC"}
    TYPE_COLOR = {"pdf": "#EF4444", "lecture": "#4F46E5",
                  "summary": "#10B981", "other": "#6B7280"}

    def __init__(self, parent, mode: str = "student",
                 student_id: int = None, admin_id: int = None):
        super().__init__(parent)
        self.title("Resource Vault")
        self.geometry("600x680")
        self.resizable(False, True)
        self.configure(fg_color=BG)
        self.attributes("-topmost", True)
        self._mode  = mode
        self._sid   = student_id
        self._aid   = admin_id
        self._alive = True
        # per-card progress widgets  {resource_id: (bar, lbl)}
        self._prog  = {}

        try:
            import resource_vault as _rv
            self._rv = _rv
            _rv.ensure_vault_tables()
        except ImportError:
            self._rv = None

        self._build()
        self._load()

    # ── Layout ────────────────────────────────────────────────────────────────

    def _build(self):
        ctk.CTkLabel(self, text="Resource Vault",
                     font=("Segoe UI Variable", 16, "normal"),
                     text_color=T1).pack(pady=(18, 2))
        ctk.CTkLabel(self,
                     text="Class materials & AI summaries" if self._mode == "student"
                     else "Resource Analytics & Upload",
                     font=("Segoe UI Variable", 11), text_color=T3).pack()

        if self._mode == "admin":
            self._build_upload_form()

        self._scroll = ctk.CTkScrollableFrame(
            self, fg_color=BG,
            scrollbar_button_color=BORDER,
            scrollbar_button_hover_color=("52525B", "#A1A1AA"))
        self._scroll.pack(fill="both", expand=True, padx=16, pady=(10, 0))
        self._scroll.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(self, text="Close", command=self.destroy,
                      fg_color="transparent", border_width=1,
                      border_color=BORDER, hover_color=CARD,
                      corner_radius=20, height=34).pack(pady=12)

    def _build_upload_form(self):
        form = ctk.CTkFrame(self, fg_color=CARD, corner_radius=12,
                            border_width=1, border_color=BORDER)
        form.pack(fill="x", padx=16, pady=(10, 0))
        form.grid_columnconfigure((0, 1), weight=1)

        self._r_title = ctk.CTkEntry(form, placeholder_text="Resource title",
                                     fg_color=("FAFAFA", "#09090B"), border_color=BORDER)
        self._r_title.grid(row=0, column=0, columnspan=2,
                           sticky="ew", padx=10, pady=(10, 4))

        self._r_path = ctk.CTkEntry(form, placeholder_text="File path or URL",
                                    fg_color=("#FAFAFA", "#09090B"), border_color=BORDER)
        self._r_path.grid(row=1, column=0, sticky="ew", padx=(10, 4), pady=4)

        self._r_type = ctk.CTkOptionMenu(
            form, values=["pdf", "lecture", "summary", "other"],
            fg_color=("#FAFAFA", "#09090B"), button_color=BORDER,
            button_hover_color=("#52525B", "#A1A1AA"))
        self._r_type.grid(row=1, column=1, sticky="ew", padx=(4, 10), pady=4)

        ctk.CTkButton(form, text="+ Upload Resource",
                      fg_color=("#4338CA", "#4F46E5"), hover_color=("#4F46E5", "#6366F1"),
                      corner_radius=8, height=34,
                      command=self._upload).grid(
            row=2, column=0, columnspan=2,
            sticky="ew", padx=10, pady=(4, 10))

    # ── Data ──────────────────────────────────────────────────────────────────

    def _upload(self):
        if not self._rv: return
        title = self._r_title.get().strip()
        path  = self._r_path.get().strip()
        rtype = self._r_type.get()
        if not title: return
        self._rv.add_resource(title, rtype, path, uploaded_by=self._aid)
        self._r_title.delete(0, "end")
        self._r_path.delete(0, "end")
        self._load()

    def _load(self):
        for w in self._scroll.winfo_children():
            w.destroy()
        self._prog.clear()
        if not self._rv:
            ctk.CTkLabel(self._scroll, text="resource_vault module not found",
                         text_color=("#DC2626", "#EF4444")).grid(row=0, column=0, pady=20)
            return

        if self._mode == "student":
            items = self._rv.get_resources_for_student(self._sid)
            self._draw_student_list(items)
        else:
            items = self._rv.get_usage_analytics()
            self._draw_admin_analytics(items)

    # ── Student card list ─────────────────────────────────────────────────────

    def _draw_student_list(self, items: list):
        if not items:
            ctk.CTkLabel(self._scroll, text="No resources available yet.",
                         text_color=T3,
                         font=("Segoe UI Variable", 12)).grid(row=0, column=0, pady=30)
            return

        for i, res in enumerate(items):
            self._student_card(i, res)

    def _student_card(self, row_idx: int, res: dict):
        color = self.TYPE_COLOR.get(res["resource_type"], "#6B7280")
        icon  = self.TYPE_ICON.get(res["resource_type"], "DOC")
        rid   = res["resource_id"]

        card = ctk.CTkFrame(self._scroll, fg_color=CARD,
                            corner_radius=10, border_width=1,
                            border_color=BORDER)
        card.grid(row=row_idx, column=0, sticky="ew", pady=4)
        card.grid_columnconfigure(1, weight=1)

        # Type badge
        badge = ctk.CTkFrame(card, fg_color=color,
                             width=40, height=32, corner_radius=6)
        badge.grid(row=0, column=0, rowspan=2, padx=(12, 10), pady=10)
        badge.grid_propagate(False)
        ctk.CTkLabel(badge, text=icon, font=("Segoe UI Variable", 8, "normal"),
                     text_color=T1).place(relx=0.5, rely=0.5, anchor="center")

        # Title + subject
        ctk.CTkLabel(card, text=res["title"],
                     font=("Segoe UI Variable", 12, "normal"),
                     text_color=T1, anchor="w"
                     ).grid(row=0, column=1, sticky="w", pady=(10, 0))
        ctk.CTkLabel(card, text=res["subject"],
                     font=("Segoe UI Variable", 10), text_color=T3, anchor="w"
                     ).grid(row=1, column=1, sticky="w", pady=(0, 10))

        # ── Button column ─────────────────────────────────────────────────────
        btn_col = ctk.CTkFrame(card, fg_color="transparent")
        btn_col.grid(row=0, column=2, rowspan=2, padx=(4, 10), pady=8)

        # Star toggle
        is_starred = bool(res.get("is_starred", 0))
        star_text  = ["☆", "⭐"][is_starred]
        star_btn   = ctk.CTkButton(
            btn_col, text=star_text, width=36, height=28,
            fg_color="transparent",
            hover_color=("#FEF9C3", "#27272A"),
            border_width=1, border_color=BORDER,
            font=("Segoe UI Emoji", 14), corner_radius=8,
            command=lambda r=res, b=None: self._toggle_star(r, b))
        star_btn.pack(pady=(0, 4))
        # rebind with reference to the button itself
        star_btn.configure(
            command=lambda r=res, sb=star_btn: self._toggle_star(r, sb))

        # Download / Open button
        is_dl  = bool(res.get("is_downloaded", 0))
        lpath  = res.get("local_path", "")
        import os as _os
        already = is_dl and lpath and _os.path.exists(lpath)

        if already:
            ctk.CTkButton(
                btn_col, text="Open", width=72, height=28,
                fg_color=("#EFF6FF", "#18181B"),
                hover_color=("#DBEAFE", "#27272A"),
                border_width=1, border_color=("#E4E4E7", "#27272A"),
                text_color=("#4F46E5", "#818CF8"), corner_radius=8,
                command=lambda r=res: self._open_local(r)
            ).pack(pady=(0, 4))
        else:
            ctk.CTkButton(
                btn_col, text="⬇ Save", width=72, height=28,
                fg_color=("#4F46E5", "#6366F1"),
                hover_color=("#4338CA", "#4F46E5"),
                text_color="white", corner_radius=8,
                command=lambda r=res, c=card: self._start_download(r, c)
            ).pack(pady=(0, 4))

        # PDF inline view (only for pdf type)
        if res["resource_type"] == "pdf":
            ctk.CTkButton(
                btn_col, text="👁 View", width=72, height=28,
                fg_color="transparent",
                hover_color=("#F4F4F5", "#27272A"),
                border_width=1, border_color=BORDER,
                text_color=T2, corner_radius=8,
                command=lambda r=res: self._view_pdf(r)
            ).pack()

        # Progress bar (hidden until download starts)
        prog_bar = ctk.CTkProgressBar(card, height=4, corner_radius=2,
                                      fg_color=BORDER,
                                      progress_color=("#4F46E5", "#6366F1"),
                                      width=200)
        prog_lbl = ctk.CTkLabel(card, text="", font=("Segoe UI Variable", 9),
                                text_color=T3)
        # store refs; bar/lbl are hidden until download starts
        self._prog[rid] = (prog_bar, prog_lbl, card)

    # ── Star toggle ───────────────────────────────────────────────────────────

    def _toggle_star(self, res: dict, btn):
        if not self._rv or not self._sid: return
        new_val = not bool(res.get("is_starred", 0))
        self._rv.set_starred(res["resource_id"], self._sid, new_val)
        res["is_starred"] = int(new_val)
        if btn:
            btn.configure(text="⭐" if new_val else "☆")

    # ── Download with progress ────────────────────────────────────────────────

    def _start_download(self, res: dict, card):
        if not self._rv or not self._sid: return
        rid = res["resource_id"]
        prog_bar, prog_lbl, _ = self._prog.get(rid, (None, None, None))
        if prog_bar is None: return

        # Show progress widgets
        prog_bar.set(0)
        prog_bar.grid(row=2, column=0, columnspan=3,
                      sticky="ew", padx=12, pady=(0, 2))
        prog_lbl.configure(text="Starting…")
        prog_lbl.grid(row=3, column=0, columnspan=3,
                      sticky="w", padx=12, pady=(0, 6))

        def _on_progress(frac):
            if not self._alive: return
            self.after(0, lambda f=frac: self._update_prog(rid, f))

        def _on_done(ok, path):
            if not self._alive: return
            self.after(0, lambda: self._finish_download(rid, ok, path))

        self._rv.download_resource(res, self._sid,
                                   on_progress=_on_progress,
                                   on_done=_on_done)

    def _update_prog(self, rid, frac):
        entry = self._prog.get(rid)
        if not entry: return
        prog_bar, prog_lbl, _ = entry
        try:
            prog_bar.set(min(1.0, frac))
            prog_lbl.configure(text=f"{int(frac*100)}%")
        except Exception:
            pass

    def _finish_download(self, rid, ok, path):
        entry = self._prog.get(rid)
        if not entry: return
        prog_bar, prog_lbl, _ = entry
        try:
            if ok:
                prog_bar.configure(progress_color=("#10B981", "#10B981"))
                prog_bar.set(1.0)
                prog_lbl.configure(text="✅ Saved", text_color=("#059669", "#10B981"))
                # Reload after short delay so button switches to "Open"
                self.after(1200, self._load)
            else:
                prog_bar.configure(progress_color=("#EF4444", "#EF4444"))
                prog_lbl.configure(text="❌ Failed", text_color=("#DC2626", "#EF4444"))
        except Exception:
            pass

    # ── Open local file ───────────────────────────────────────────────────────

    def _open_local(self, res: dict):
        import os
        path = res.get("local_path", "")
        if self._rv and self._sid:
            self._rv.log_access(res["resource_id"], self._sid)
        if res["resource_type"] == "pdf":
            self._view_pdf(res)
        elif path and os.path.exists(path):
            os.startfile(path)

    # ── Inline PDF viewer (fitz) ──────────────────────────────────────────────

    def _view_pdf(self, res: dict):
        """Open a CTkToplevel with fitz-rendered PDF pages."""
        import os

        # Resolve path: local_path first, then file_path
        path = res.get("local_path") or res.get("file_path", "")
        if not path or not os.path.exists(path):
            # Try to download first, then open
            self._start_download(res, None)
            return

        if self._rv and self._sid:
            self._rv.log_access(res["resource_id"], self._sid)

        try:
            import fitz  # PyMuPDF
        except ImportError:
            # Fallback: open with OS default
            os.startfile(path)
            return

        viewer = ctk.CTkToplevel(self)
        viewer.title(f"PDF — {res['title']}")
        viewer.geometry("780x900")
        viewer.configure(fg_color=BG)
        viewer.attributes("-topmost", True)
        viewer.update_idletasks()
        sw, sh = viewer.winfo_screenwidth(), viewer.winfo_screenheight()
        viewer.geometry(f"+{(sw-780)//2}+{(sh-900)//2}")

        # ── Toolbar ───────────────────────────────────────────────────────────
        toolbar = ctk.CTkFrame(viewer, fg_color=CARD, corner_radius=0, height=44)
        toolbar.pack(fill="x")
        toolbar.pack_propagate(False)

        doc   = fitz.open(path)
        state = {"page": 0, "zoom": 1.5, "total": len(doc)}

        page_lbl = ctk.CTkLabel(toolbar, text="",
                                font=("Segoe UI Variable", 11), text_color=T2)
        page_lbl.pack(side="left", padx=12)

        def _render(pg_idx):
            pg_idx = max(0, min(state["total"] - 1, pg_idx))
            state["page"] = pg_idx
            page = doc[pg_idx]
            mat  = fitz.Matrix(state["zoom"], state["zoom"])
            pix  = page.get_pixmap(matrix=mat, alpha=False)
            import io
            from PIL import Image, ImageTk
            img  = Image.open(io.BytesIO(pix.tobytes("png")))
            tk_img = ImageTk.PhotoImage(img)
            canvas.delete("all")
            canvas.configure(scrollregion=(0, 0, img.width, img.height))
            canvas.create_image(0, 0, anchor="nw", image=tk_img)
            canvas._tk_img = tk_img  # keep reference
            page_lbl.configure(
                text=f"Page {pg_idx+1} / {state['total']}  |  "
                     f"Zoom {int(state['zoom']*100)}%")

        def _prev():  _render(state["page"] - 1)
        def _next():  _render(state["page"] + 1)
        def _zoom_in():
            state["zoom"] = min(4.0, state["zoom"] + 0.25)
            _render(state["page"])
        def _zoom_out():
            state["zoom"] = max(0.5, state["zoom"] - 0.25)
            _render(state["page"])

        for txt, cmd in [("◀ Prev", _prev), ("Next ▶", _next),
                         ("＋ Zoom", _zoom_in), ("－ Zoom", _zoom_out)]:
            ctk.CTkButton(toolbar, text=txt, width=80, height=30,
                          corner_radius=8,
                          fg_color=("F4F4F5", "#27272A"), hover_color=P,
                          font=("Segoe UI Variable", 11),
                          command=cmd).pack(side="left", padx=4, pady=7)

        ctk.CTkButton(toolbar, text="Close", width=70, height=30,
                      corner_radius=8, fg_color="transparent",
                      border_width=1, border_color=BORDER,
                      font=("Segoe UI Variable", 11),
                      command=viewer.destroy).pack(side="right", padx=12, pady=7)

        # ── Scrollable canvas ─────────────────────────────────────────────────
        frame = ctk.CTkFrame(viewer, fg_color=("#E5E7EB", "#1A1A1A"), corner_radius=0)
        frame.pack(fill="both", expand=True)

        canvas = tk.Canvas(frame, bg="#1A1A1A", highlightthickness=0)
        vsb = tk.Scrollbar(frame, orient="vertical", command=canvas.yview)
        hsb = tk.Scrollbar(frame, orient="horizontal", command=canvas.xview)
        canvas.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        vsb.pack(side="right", fill="y")
        hsb.pack(side="bottom", fill="x")
        canvas.pack(fill="both", expand=True)

        # Mouse-wheel scroll
        def _wheel(e):
            canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
        canvas.bind("<MouseWheel>", _wheel)

        _render(0)

    # ── Admin analytics ───────────────────────────────────────────────────────

    def _draw_admin_analytics(self, items: list):
        if not items:
            ctk.CTkLabel(self._scroll, text="No resources uploaded yet.",
                         text_color=T3,
                         font=("Segoe UI Variable", 12)).grid(row=0, column=0, pady=30)
            return
        max_count = max((r["access_count"] for r in items), default=1) or 1
        for i, res in enumerate(items):
            color = self.TYPE_COLOR.get(res["resource_type"], "#6B7280")
            card  = ctk.CTkFrame(self._scroll, fg_color=CARD,
                                 corner_radius=10, border_width=1,
                                 border_color=BORDER)
            card.grid(row=i, column=0, sticky="ew", pady=4)
            card.grid_columnconfigure(1, weight=1)

            ctk.CTkLabel(card, text=res["title"],
                         font=("Segoe UI Variable", 12, "normal"),
                         text_color=T1, anchor="w"
                         ).grid(row=0, column=0, columnspan=2,
                                sticky="w", padx=12, pady=(10, 2))

            bar_row = ctk.CTkFrame(card, fg_color="transparent")
            bar_row.grid(row=1, column=0, columnspan=2,
                         sticky="ew", padx=12, pady=(0, 10))
            bar_row.grid_columnconfigure(0, weight=1)

            bar = ctk.CTkProgressBar(bar_row, height=6, corner_radius=3,
                                     fg_color=BORDER, progress_color=color)
            bar.set(res["access_count"] / max_count)
            bar.grid(row=0, column=0, sticky="ew")
            ctk.CTkLabel(bar_row,
                         text=f"{res['access_count']} views  |  {res['subject']}",
                         font=("Segoe UI Variable", 10), text_color=T3
                         ).grid(row=0, column=1, padx=(8, 0))

            ctk.CTkButton(card, text="X", width=28, height=28,
                          fg_color="transparent", hover_color=("#FEF2F2", "#27272A"),
                          text_color=("#DC2626", "#EF4444"), corner_radius=14,
                          command=lambda rid=res["resource_id"]: self._delete(rid)
                          ).grid(row=0, column=2, rowspan=2, padx=10)

    def _delete(self, resource_id: int):
        if self._rv:
            self._rv.delete_resource(resource_id)
            self._load()

    def destroy(self):
        self._alive = False
        super().destroy()


class DigitalIDPanel(ctk.CTkToplevel):
    """
    Student: rotating QR code (refreshes every 60s).
    Payload: student_id + unix timestamp (changes each minute).
    Admin:   real-time scan log.
    """
    _ROTATE_MS = 60_000

    def __init__(self, parent, mode: str = "student",
                 student_id: int = None, student_name: str = ""):
        super().__init__(parent)
        self.title("Digital ID Card")
        self.geometry("360x480")
        self.resizable(False, False)
        self.configure(fg_color=BG)
        self.attributes("-topmost", True)
        self._mode       = mode
        self._sid        = student_id
        self._name       = student_name
        self._alive      = True
        self._after_id   = None
        self._qr_label   = None
        self._tk_img     = None

        self._build()
        if mode == "student":
            self._rotate_qr()

    def _build(self):
        ctk.CTkLabel(self, text="Digital ID Card",
                     font=("Segoe UI Variable", 16, "normal"),
                     text_color=("#09090B", "#FAFAFA")).pack(pady=(18, 2))
        ctk.CTkLabel(self,
                     text="QR refreshes every 60s" if self._mode == "student"
                     else "Scan Activity Log",
                     font=("Segoe UI Variable", 11), text_color=("#6B7280", "#6B7280")).pack()

        if self._mode == "student":
            card = ctk.CTkFrame(self, fg_color=CARD, corner_radius=16,
                                border_width=1, border_color=BORDER)
            card.pack(padx=24, pady=16, fill="x")

            ctk.CTkLabel(card, text=self._name,
                         font=("Segoe UI Variable", 14, "normal"),
                         text_color=("#09090B", "#FAFAFA")).pack(pady=(14, 4))
            ctk.CTkLabel(card, text=f"ID: {self._sid}",
                         font=("Segoe UI Variable", 11), text_color=("#6B7280", "#6B7280")).pack()

            self._qr_label = ctk.CTkLabel(card, text="Generating QR...",
                                          font=("Segoe UI Variable", 11),
                                          text_color=("#6B7280", "#6B7280"))
            self._qr_label.pack(pady=16)

            self._timer_lbl = ctk.CTkLabel(card, text="Refreshes in 60s",
                                           font=("Segoe UI Variable", 9),
                                           text_color=("#52525B", "#A1A1AA"))
            self._timer_lbl.pack(pady=(0, 14))

            self._log_scan_btn = ctk.CTkButton(
                self, text="Log This Scan",
                fg_color=("#EFF6FF", "#18181B"), hover_color=("#DBEAFE", "#27272A"),
                border_width=1, border_color=("#E4E4E7", "#27272A"),
                text_color=("#4F46E5", "#818CF8"), corner_radius=10, height=36,
                command=self._log_scan)
            self._log_scan_btn.pack(fill="x", padx=24, pady=(0, 8))

        ctk.CTkButton(self, text="Close", command=self.destroy,
                      fg_color="transparent", border_width=1,
                      border_color=BORDER, hover_color=CARD,
                      corner_radius=20, height=34).pack(pady=8)

    def _rotate_qr(self):
        if not self._alive:
            return
        import time
        token = f"SDMAS|{self._sid}|{int(time.time() // 60)}"
        self._current_token = token
        self._generate_qr(token)
        self._countdown(60)
        self._after_id = self.after(self._ROTATE_MS, self._rotate_qr)

    def _generate_qr(self, data: str):
        try:
            import qrcode
            from PIL import Image as _Img, ImageTk
            qr = qrcode.QRCode(box_size=6, border=2,
                               error_correction=qrcode.constants.ERROR_CORRECT_M)
            qr.add_data(data)
            qr.make(fit=True)
            img = qr.make_image(fill_color="#4F46E5", back_color="#161616")
            img = img.resize((200, 200), _Img.LANCZOS)
            self._tk_img = ImageTk.PhotoImage(img)
            if self._qr_label and self._alive:
                self._qr_label.configure(image=self._tk_img, text="")
        except ImportError:
            if self._qr_label and self._alive:
                self._qr_label.configure(
                    text="Install qrcode & Pillow\nto enable QR",
                    text_color=("#DC2626", "#EF4444"))

    def _countdown(self, secs: int):
        if not self._alive or not hasattr(self, '_timer_lbl'):
            return
        self._timer_lbl.configure(text=f"Refreshes in {secs}s")
        if secs > 0:
            self.after(1000, lambda: self._countdown(secs - 1))

    def _log_scan(self):
        try:
            import data_manager as dm, time
            conn = dm.get_db_connection()
            if not conn: return
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS qr_scan_log (
                    scan_id    INT AUTO_INCREMENT PRIMARY KEY,
                    student_id INT NOT NULL,
                    token      VARCHAR(100),
                    scanned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cur.execute(
                "INSERT INTO qr_scan_log (student_id, token) VALUES (%s,%s)",
                (self._sid, getattr(self, '_current_token', '')))
            conn.commit()
            cur.close(); conn.close()
            self._log_scan_btn.configure(text="Logged!", text_color=("#059669", "#10B981"))
            self.after(2000, lambda: self._log_scan_btn.configure(
                text="Log This Scan", text_color=("#4F46E5", "#818CF8")))
        except Exception:
            pass

    def destroy(self):
        self._alive = False
        if self._after_id:
            try: self.after_cancel(self._after_id)
            except Exception: pass
        super().destroy()


# ── QR Scan Log Panel (Admin) ──────────────────────────────────────────────────

class QRScanLogPanel(ctk.CTkToplevel):
    """Admin: real-time log of every QR scan."""
    _REFRESH_MS = 5_000

    def __init__(self, parent):
        super().__init__(parent)
        self.title("QR Scan Log")
        self.geometry("500x560")
        self.resizable(False, False)
        self.configure(fg_color=BG)
        self.attributes("-topmost", True)
        self._alive    = True
        self._after_id = None
        self._build()
        self._refresh()

    def _build(self):
        ctk.CTkLabel(self, text="QR Scan Log",
                     font=("Segoe UI Variable", 16, "normal"),
                     text_color=("#09090B", "#FAFAFA")).pack(pady=(18, 2))
        ctk.CTkLabel(self, text="Live scan activity across all branches",
                     font=("Segoe UI Variable", 11), text_color=("#6B7280", "#6B7280")).pack()

        self._scroll = ctk.CTkScrollableFrame(
            self, fg_color=BG,
            scrollbar_button_color=BORDER,
            scrollbar_button_hover_color=("#52525B", "#A1A1AA"))
        self._scroll.pack(fill="both", expand=True, padx=16, pady=(12, 0))
        self._scroll.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(self, text="Close", command=self.destroy,
                      fg_color="transparent", border_width=1,
                      border_color=BORDER, hover_color=CARD,
                      corner_radius=20, height=34).pack(pady=12)

    def _refresh(self):
        if not self._alive:
            return
        import threading
        threading.Thread(target=self._fetch, daemon=True).start()
        self._after_id = self.after(self._REFRESH_MS, self._refresh)

    def _fetch(self):
        rows = []
        try:
            import data_manager as dm
            conn = dm.get_db_connection()
            if not conn: return
            cur = conn.cursor(dictionary=True)
            cur.execute("""
                SELECT qs.scan_id, s.name AS student_name,
                       qs.scanned_at
                FROM qr_scan_log qs
                JOIN students s ON qs.student_id = s.student_id
                ORDER BY qs.scanned_at DESC LIMIT 50
            """)
            rows = cur.fetchall()
            cur.close(); conn.close()
        except Exception:
            pass
        if self._alive:
            self.after(0, lambda: self._draw(rows))

    def _draw(self, rows: list):
        for w in self._scroll.winfo_children():
            w.destroy()
        if not rows:
            ctk.CTkLabel(self._scroll, text="No scans recorded yet.",
                         text_color=("#6B7280", "#6B7280"),
                         font=("Segoe UI Variable", 12)).grid(row=0, column=0, pady=30)
            return
        for i, row in enumerate(rows):
            card = ctk.CTkFrame(self._scroll, fg_color=CARD,
                                corner_radius=8, border_width=1,
                                border_color=BORDER)
            card.grid(row=i, column=0, sticky="ew", pady=3)
            card.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(card, text=row["student_name"],
                         font=("Segoe UI Variable", 12, "normal"),
                         text_color=("#09090B", "#FAFAFA"), anchor="w"
                         ).grid(row=0, column=0, sticky="w", padx=12, pady=(8, 2))
            ctk.CTkLabel(card,
                         text=str(row["scanned_at"])[:19],
                         font=("Segoe UI Variable", 10), text_color=("#6B7280", "#6B7280"), anchor="w"
                         ).grid(row=1, column=0, sticky="w", padx=12, pady=(0, 8))

    def destroy(self):
        self._alive = False
        if self._after_id:
            try: self.after_cancel(self._after_id)
            except Exception: pass
        super().destroy()


# ── Peer Benchmark Panel ───────────────────────────────────────────────────────

class PeerBenchmarkPanel(ctk.CTkToplevel):
    """
    Student: Class Average vs Me per subject (no private scores shown).
    Admin:   Performance distribution bell curve per class.
    """
    def __init__(self, parent, mode: str = "student",
                 student_id: int = None):
        super().__init__(parent)
        self.title("Peer Benchmarking")
        self.geometry("580x560")
        self.resizable(False, False)
        self.configure(fg_color=BG)
        self.attributes("-topmost", True)
        self._mode = mode
        self._sid  = student_id
        self._build()

    def _build(self):
        ctk.CTkLabel(self, text="Peer Benchmarking",
                     font=("Segoe UI Variable", 16, "normal"),
                     text_color=("#09090B", "#FAFAFA")).pack(pady=(18, 2))
        ctk.CTkLabel(self,
                     text="Class Average vs You" if self._mode == "student"
                     else "Performance Distribution",
                     font=("Segoe UI Variable", 11), text_color=("#6B7280", "#6B7280")).pack()

        self._canvas_frame = ctk.CTkFrame(self, fg_color=CARD,
                                          corner_radius=14, border_width=1,
                                          border_color=BORDER)
        self._canvas_frame.pack(fill="both", expand=True, padx=16, pady=(12, 0))

        ctk.CTkButton(self, text="Close", command=self.destroy,
                      fg_color="transparent", border_width=1,
                      border_color=BORDER, hover_color=CARD,
                      corner_radius=20, height=34).pack(pady=12)

        import threading
        threading.Thread(target=self._fetch_and_draw, daemon=True).start()

    def _fetch_and_draw(self):
        try:
            import data_manager as dm
            conn = dm.get_db_connection()
            if not conn: raise Exception("no conn")
            cur = conn.cursor(dictionary=True)

            if self._mode == "student":
                cur.execute("""
                    SELECT sub.subject_name,
                           AVG(sc.score)                          AS class_avg,
                           MAX(CASE WHEN sc.student_id=%s
                                    THEN sc.score END)            AS my_score
                    FROM scores sc
                    JOIN subjects sub ON sc.subject_id = sub.subject_id
                    JOIN students s   ON sc.student_id = s.student_id
                    WHERE s.class_id = (
                        SELECT class_id FROM students WHERE student_id=%s)
                    GROUP BY sc.subject_id
                    ORDER BY sub.subject_name
                """, (self._sid, self._sid))
                data = cur.fetchall()
                cur.close(); conn.close()
                self.after(0, lambda: self._draw_bar_chart(data))

            else:
                # Admin: score distribution across all students
                cur.execute("""
                    SELECT FLOOR(score/10)*10 AS bucket, COUNT(*) AS cnt
                    FROM scores
                    GROUP BY bucket ORDER BY bucket
                """)
                data = cur.fetchall()
                cur.close(); conn.close()
                self.after(0, lambda: self._draw_bell_curve(data))

        except Exception:
            self.after(0, self._draw_no_data)

    def _draw_bar_chart(self, data: list):
        import tkinter as tk
        if not data:
            self._draw_no_data(); return

        c = tk.Canvas(self._canvas_frame, bg=CARD, highlightthickness=0)
        c.pack(fill="both", expand=True, padx=12, pady=12)
        self._canvas_frame.update_idletasks()
        W = self._canvas_frame.winfo_width() - 24
        H = self._canvas_frame.winfo_height() - 24
        if W < 100: W = 520
        if H < 100: H = 400

        n      = len(data)
        pad_l  = 40
        pad_b  = 60
        pad_t  = 20
        bar_w  = max(10, (W - pad_l - 20) // (n * 2 + 1))
        gap    = bar_w // 2
        max_v  = 100
        chart_h = H - pad_t - pad_b

        # Y grid lines
        for pct in [25, 50, 75, 100]:
            y = H - pad_b - int(pct / max_v * chart_h)
            c.create_line(pad_l, y, W - 10, y, fill="#1F1F1F", dash=(4, 4))
            c.create_text(pad_l - 4, y, text=str(pct),
                          fill="#4B5563", font=("Segoe UI Variable", 8), anchor="e")

        for i, row in enumerate(data):
            x_base = pad_l + i * (bar_w * 2 + gap * 2) + gap

            # Class avg bar
            avg = float(row["class_avg"] or 0)
            h1  = int(avg / max_v * chart_h)
            c.create_rectangle(x_base, H - pad_b - h1,
                                x_base + bar_w, H - pad_b,
                                fill="#4F46E5", outline="")

            # My score bar
            my = float(row["my_score"] or 0)
            h2 = int(my / max_v * chart_h)
            c.create_rectangle(x_base + bar_w + 2, H - pad_b - h2,
                                x_base + bar_w * 2 + 2, H - pad_b,
                                fill="#10B981", outline="")

            # Label
            label = row["subject_name"][:7]
            c.create_text(x_base + bar_w, H - pad_b + 10,
                          text=label, fill="#6B7280",
                          font=("Segoe UI Variable", 8), angle=30, anchor="ne")

        # Legend
        c.create_rectangle(W - 120, pad_t, W - 108, pad_t + 10,
                           fill="#4F46E5", outline="")
        c.create_text(W - 104, pad_t + 5, text="Class Avg",
                      fill="#9CA3AF", font=("Segoe UI Variable", 9), anchor="w")
        c.create_rectangle(W - 120, pad_t + 16, W - 108, pad_t + 26,
                           fill="#10B981", outline="")
        c.create_text(W - 104, pad_t + 21, text="My Score",
                      fill="#9CA3AF", font=("Segoe UI Variable", 9), anchor="w")

    def _draw_bell_curve(self, data: list):
        import tkinter as tk
        if not data:
            self._draw_no_data(); return

        c = tk.Canvas(self._canvas_frame, bg=CARD, highlightthickness=0)
        c.pack(fill="both", expand=True, padx=12, pady=12)
        self._canvas_frame.update_idletasks()
        W = self._canvas_frame.winfo_width() - 24
        H = self._canvas_frame.winfo_height() - 24
        if W < 100: W = 520
        if H < 100: H = 380

        pad_l = 40; pad_b = 50; pad_t = 20
        chart_h = H - pad_t - pad_b
        chart_w = W - pad_l - 20

        buckets  = [int(r["bucket"] or 0) for r in data]
        counts   = [int(r["cnt"])         for r in data]
        max_cnt  = max(counts) if counts else 1
        bar_w    = chart_w // 11

        for i, (bkt, cnt) in enumerate(zip(buckets, counts)):
            x  = pad_l + i * bar_w
            bh = int(cnt / max_cnt * chart_h)
            pct = bkt / 100
            color = ("#EF4444" if pct < 0.5
                     else "#F59E0B" if pct < 0.75
                     else "#10B981")
            c.create_rectangle(x, H - pad_b - bh, x + bar_w - 2, H - pad_b,
                               fill=color, outline="")
            c.create_text(x + bar_w // 2, H - pad_b + 10,
                          text=f"{bkt}-{bkt+9}",
                          fill="#6B7280", font=("Segoe UI Variable", 7), angle=30, anchor="ne")
            c.create_text(x + bar_w // 2, H - pad_b - bh - 8,
                          text=str(cnt), fill="#9CA3AF", font=("Segoe UI Variable", 8))

        c.create_text(W // 2, pad_t, text="Score Distribution (All Students)",
                      fill="#9CA3AF", font=("Segoe UI Variable", 10, "normal"))

    def _draw_no_data(self):
        import tkinter as tk
        c = tk.Canvas(self._canvas_frame, bg=CARD, highlightthickness=0)
        c.pack(fill="both", expand=True)
        c.create_text(260, 180, text="No score data available.",
                      fill="#6B7280", font=("Segoe UI Variable", 12))


# ── Gamification Panel ─────────────────────────────────────────────────────────

class GamificationPanel(ctk.CTkToplevel):
    """
    Student view  : XP bar, avatar, streak, badges, skill tree, leaderboard.
    Admin view    : class leaderboard + per-student XP overview.
    """
    _BADGE_META = {
        "first_login":  ("🚀", "First Login"),
        "perfect_week": ("📅", "Perfect Week"),
        "score_90":     ("🎯", "Score 90+"),
        "score_100":    ("💯", "Century!"),
        "streak_7":     ("🔥", "7-Day Streak"),
        "streak_30":    ("🌟", "30-Day Streak"),
        "bookworm":     ("📚", "Bookworm"),
        "top_class":    ("🏆", "Top of Class"),
        "all_subjects": ("🎓", "All-Rounder"),
        "no_overdue":   ("✅", "Responsible Reader"),
    }
    _SKILL_COLORS = {
        "math":     "#4F46E5",
        "science":  "#10B981",
        "english":  "#F59E0B",
        "history":  "#EF4444",
        "computer": "#14B8A6",
    }

    def __init__(self, parent, mode: str = "student",
                 student_id: int = None, student_name: str = ""):
        super().__init__(parent)
        self.title("🎮 Gamification Hub")
        self.geometry("620x700")
        self.resizable(False, True)
        self.configure(fg_color=BG)
        self.attributes("-topmost", True)
        self._mode    = mode
        self._sid     = student_id
        self._name    = student_name
        self._alive   = True
        self._after_id = None

        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw-620)//2}+{(sh-700)//2}")

        self._build()
        self._load()

    # ── Layout ────────────────────────────────────────────────────────────────

    def _build(self):
        # Header
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=24, pady=(20, 4))
        ctk.CTkLabel(hdr, text="🎮  Gamification Hub",
                     font=("Segoe UI Variable", 20, "normal"),
                     text_color=T1).pack(side="left")
        ctk.CTkButton(hdr, text="↺ Sync", width=80, height=30,
                      corner_radius=15, fg_color=("#F4F4F5", "#27272A"), hover_color=GLASS,
                      font=("Segoe UI Variable", 12),
                      command=self._sync_and_reload).pack(side="right")

        ctk.CTkLabel(self,
                     text="XP · Streaks · Badges · Skill Tree · Avatar" if self._mode == "student"
                     else "Class Leaderboard & XP Overview",
                     font=("Segoe UI Variable", 11), text_color=T3).pack(padx=24, anchor="w")

        if self._mode == "student":
            # Avatar + XP card
            self._hero_card = ctk.CTkFrame(self, fg_color=GLASS, corner_radius=16,
                                           border_width=1, border_color=BORDER)
            self._hero_card.pack(fill="x", padx=20, pady=(12, 0))

            # Tabs
            self._tabs = ctk.CTkTabview(
                self, fg_color=CARD,
                segmented_button_fg_color=("#F4F4F5", "#27272A"),
                segmented_button_selected_color=P,
                text_color=T2)
            self._tabs.pack(fill="both", expand=True, padx=16, pady=8)
            self._t_skills  = self._tabs.add("Skill Tree")
            self._t_badges  = self._tabs.add("Badges")
            self._t_board   = self._tabs.add("Leaderboard")
            self._t_log     = self._tabs.add("Activity")
        else:
            self._tabs = ctk.CTkTabview(
                self, fg_color=CARD,
                segmented_button_fg_color=("#F4F4F5", "#27272A"),
                segmented_button_selected_color=P,
                text_color=T2)
            self._tabs.pack(fill="both", expand=True, padx=16, pady=12)
            self._t_board = self._tabs.add("Leaderboard")

        ctk.CTkButton(self, text="Close", command=self.destroy,
                      fg_color="transparent", border_width=1,
                      border_color=BORDER, hover_color=GLASS,
                      corner_radius=20).pack(pady=10)

    # ── Data load ─────────────────────────────────────────────────────────────

    def _load(self):
        import threading
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        try:
            import gamification as gm
            if self._mode == "student":
                profile = gm.get_profile(self._sid)
                log     = gm.get_activity_log(self._sid, 15)
                board   = gm.get_leaderboard(limit=10)
                if self._alive:
                    self.after(0, lambda: self._render_student(profile, log, board))
            else:
                board = gm.get_leaderboard(limit=20)
                if self._alive:
                    self.after(0, lambda: self._render_admin(board))
        except Exception as e:
            _msg = str(e)
            if self._alive:
                self.after(0, lambda m=_msg: self._show_error(m))

    def _sync_and_reload(self):
        try:
            import gamification as gm
            if self._sid:
                gm.sync_academic(self._sid)
                gm.sync_attendance(self._sid)
                gm.sync_library(self._sid)
        except Exception:
            pass
        self._load()

    # ── Student render ────────────────────────────────────────────────────────

    def _render_student(self, profile: dict, log: list, board: list):
        if not profile or "error" in profile:
            self._show_error(profile.get("error", "No data"))
            return

        self._draw_hero(profile)
        self._draw_skills(profile.get("skill_progress", {}))
        self._draw_badges(profile.get("badges", []))
        self._draw_leaderboard(board, highlight_id=self._sid)
        self._draw_activity_log(log)

    def _draw_hero(self, p: dict):
        for w in self._hero_card.winfo_children():
            w.destroy()

        av = p["avatar"]
        xp = p["xp"]
        next_xp = p.get("next_level_xp")

        # Avatar emoji + level
        left = ctk.CTkFrame(self._hero_card, fg_color="transparent")
        left.pack(side="left", padx=20, pady=16)
        ctk.CTkLabel(left, text=av["emoji"],
                     font=("Segoe UI Emoji", 40)).pack()
        ctk.CTkLabel(left, text=av["name"],
                     font=("Segoe UI Variable", 11, "normal"),
                     text_color=P).pack()

        # XP + streak info
        right = ctk.CTkFrame(self._hero_card, fg_color="transparent")
        right.pack(side="left", fill="x", expand=True, padx=(0, 20), pady=16)

        ctk.CTkLabel(right,
                     text=f"{p['level_icon']}  {p['level_name']}",
                     font=("Segoe UI Variable", 15, "normal"),
                     text_color=T1).pack(anchor="w")

        # XP progress bar
        xp_row = ctk.CTkFrame(right, fg_color="transparent")
        xp_row.pack(fill="x", pady=(4, 2))
        ctk.CTkLabel(xp_row, text=f"{xp} XP",
                     font=("Segoe UI Variable", 12), text_color=T2).pack(side="left")
        if next_xp:
            ctk.CTkLabel(xp_row, text=f"/ {next_xp} XP",
                         font=("Segoe UI Variable", 10), text_color=T3).pack(side="left", padx=4)

        bar_val = min(1.0, xp / next_xp) if next_xp else 1.0
        bar = ctk.CTkProgressBar(right, height=8, corner_radius=4,
                                 fg_color=("#E4E4E7", "#27272A"), progress_color=P, width=260)
        bar.set(bar_val)
        bar.pack(anchor="w", pady=(0, 6))

        # Streak + coins row
        meta_row = ctk.CTkFrame(right, fg_color="transparent")
        meta_row.pack(anchor="w")
        for txt, color in [
            (f"🔥 {p['streak_days']}-day streak", "#F59E0B"),
            (f"🪙 {p['coins']} coins",            "#FBBF24"),
            (f"🏅 {len(p['badges'])} badges",     "#818CF8"),
        ]:
            ctk.CTkLabel(meta_row, text=txt,
                         font=("Segoe UI Variable", 11), text_color=color).pack(
                         side="left", padx=(0, 14))

    def _draw_skills(self, skill_progress: dict):
        for w in self._t_skills.winfo_children():
            w.destroy()

        SKILL_TREE = {
            "math":     ("Mathematics",  "➕"),
            "science":  ("Science",      "🔬"),
            "english":  ("English",      "📝"),
            "history":  ("History",      "📜"),
            "computer": ("Computer",     "💻"),
        }
        MILESTONES = [60, 75, 90]

        scroll = ctk.CTkScrollableFrame(self._t_skills, fg_color="transparent")
        scroll.pack(fill="both", expand=True)

        if not skill_progress:
            EmptyState(scroll, icon="🌱", title="No skill data yet",
                       subtitle="Sync scores to populate your skill tree.").pack(
                       fill="both", expand=True)
            return

        for key, (label, icon) in SKILL_TREE.items():
            avg = skill_progress.get(key, 0)
            color = self._SKILL_COLORS.get(key, P)

            card = ctk.CTkFrame(scroll, fg_color=CARD, corner_radius=12,
                                border_width=1, border_color=BORDER)
            card.pack(fill="x", pady=5)

            # Header row
            hrow = ctk.CTkFrame(card, fg_color="transparent")
            hrow.pack(fill="x", padx=14, pady=(10, 4))
            ctk.CTkLabel(hrow, text=f"{icon}  {label}",
                         font=("Segoe UI Variable", 13, "normal"),
                         text_color=T1).pack(side="left")
            ctk.CTkLabel(hrow, text=f"{avg:.0f}%",
                         font=("Segoe UI Variable", 13, "normal"),
                         text_color=color).pack(side="right")

            # Progress bar
            bar = ctk.CTkProgressBar(card, height=8, corner_radius=4,
                                     fg_color=("#E4E4E7", "#27272A"),
                                     progress_color=color)
            bar.set(min(1.0, avg / 100))
            bar.pack(fill="x", padx=14, pady=(0, 6))

            # Milestone dots
            m_row = ctk.CTkFrame(card, fg_color="transparent")
            m_row.pack(fill="x", padx=14, pady=(0, 10))
            for ms in MILESTONES:
                reached = avg >= ms
                dot_color = color if reached else "#2D2D2D"
                dot = ctk.CTkFrame(m_row, width=14, height=14,
                                   corner_radius=7, fg_color=dot_color)
                dot.pack(side="left", padx=(0, 4))
                ctk.CTkLabel(m_row, text=f"{ms}%",
                             font=("Segoe UI Variable", 9),
                             text_color=color if reached else T3).pack(
                             side="left", padx=(0, 12))

    def _draw_badges(self, earned: list):
        for w in self._t_badges.winfo_children():
            w.destroy()

        scroll = ctk.CTkScrollableFrame(self._t_badges, fg_color="transparent")
        scroll.pack(fill="both", expand=True)

        # Grid: 3 columns
        grid = ctk.CTkFrame(scroll, fg_color="transparent")
        grid.pack(fill="x", padx=4, pady=4)
        for col in range(3):
            grid.grid_columnconfigure(col, weight=1)

        all_keys = list(self._BADGE_META.keys())
        for i, key in enumerate(all_keys):
            icon, label = self._BADGE_META[key]
            earned_flag = key in earned
            bg    = "#1A1A2E" if earned_flag else CARD
            alpha = T1 if earned_flag else "#3D3D3D"
            border_c = P if earned_flag else BORDER

            cell = ctk.CTkFrame(grid, fg_color=bg, corner_radius=12,
                                border_width=1, border_color=border_c)
            cell.grid(row=i // 3, column=i % 3, padx=5, pady=5, sticky="nsew")

            ctk.CTkLabel(cell, text=icon,
                         font=("Segoe UI Emoji", 26)).pack(pady=(12, 2))
            ctk.CTkLabel(cell, text=label,
                         font=("Segoe UI Variable", 10, "normal"),
                         text_color=alpha,
                         wraplength=120).pack(pady=(0, 10))

        if not earned:
            ctk.CTkLabel(scroll, text="Complete activities to earn badges!",
                         font=("Segoe UI Variable", 11), text_color=T3).pack(pady=8)

    def _draw_leaderboard(self, board: list, highlight_id: int = None):
        for w in self._t_board.winfo_children():
            w.destroy()

        scroll = ctk.CTkScrollableFrame(self._t_board, fg_color="transparent")
        scroll.pack(fill="both", expand=True)

        if not board:
            EmptyState(scroll, icon="🏆", title="No leaderboard data",
                       subtitle="Sync XP to populate rankings.").pack(
                       fill="both", expand=True)
            return

        RANK_COLORS = {1: "#FFD700", 2: "#C0C0C0", 3: "#CD7F32"}

        for entry in board:
            rank = entry["rank"]
            is_me = (entry["student_id"] == highlight_id)
            bg = "#1A1A2E" if is_me else CARD
            border_c = P if is_me else BORDER
            rank_color = RANK_COLORS.get(rank, T3)

            row = ctk.CTkFrame(scroll, fg_color=bg, corner_radius=10,
                               border_width=1, border_color=border_c)
            row.pack(fill="x", pady=3)

            # Rank
            ctk.CTkLabel(row, text=f"#{rank}",
                         font=("Segoe UI Variable", 13, "normal"),
                         text_color=rank_color, width=36).pack(
                         side="left", padx=(10, 4), pady=10)

            # Avatar emoji
            ctk.CTkLabel(row, text=entry["avatar"]["emoji"],
                         font=("Segoe UI Emoji", 18), width=28).pack(
                         side="left", padx=2)

            # Name
            name_lbl = entry["name"] + ("  (You)" if is_me else "")
            ctk.CTkLabel(row, text=name_lbl,
                         font=("Segoe UI Variable", 12, "bold" if is_me else "normal"),
                         text_color=T1, anchor="w").pack(
                         side="left", padx=8, fill="x", expand=True)

            # XP + streak
            ctk.CTkLabel(row, text=f"🔥{entry['streak_days']}",
                         font=("Segoe UI Variable", 10), text_color=("#D97706", "#F59E0B")).pack(
                         side="right", padx=4)
            ctk.CTkLabel(row, text=f"{entry['xp']} XP",
                         font=("Segoe UI Variable", 12, "normal"),
                         text_color=P).pack(side="right", padx=(0, 10))

    def _draw_activity_log(self, log: list):
        for w in self._t_log.winfo_children():
            w.destroy()

        scroll = ctk.CTkScrollableFrame(self._t_log, fg_color="transparent")
        scroll.pack(fill="both", expand=True)

        if not log:
            EmptyState(scroll, icon="📋", title="No activity yet",
                       subtitle="XP events will appear here.").pack(
                       fill="both", expand=True)
            return

        EVENT_ICON = {
            "login":           "🔑",
            "badge":           "🏅",
            "academic_sync":   "📊",
            "attendance_sync": "📅",
            "library_sync":    "📚",
            "spend_coins":     "🪙",
        }

        for ev in log:
            icon = EVENT_ICON.get(ev.get("event_type", ""), "⚡")
            xp_d = ev.get("xp_delta", 0)
            co_d = ev.get("coin_delta", 0)
            ts   = str(ev.get("created_at", ""))[:16]

            row = ctk.CTkFrame(scroll, fg_color=CARD, corner_radius=8)
            row.pack(fill="x", pady=2)

            ctk.CTkLabel(row, text=icon,
                         font=("Segoe UI Emoji", 14), width=28).pack(
                         side="left", padx=(10, 4), pady=8)
            ctk.CTkLabel(row, text=ev.get("detail", "")[:40],
                         font=("Segoe UI Variable", 11), text_color=T2,
                         anchor="w").pack(side="left", fill="x", expand=True)

            if xp_d:
                ctk.CTkLabel(row, text=f"+{xp_d} XP",
                             font=("Segoe UI Variable", 11, "normal"),
                             text_color=("#4F46E5", "#6366F1")).pack(side="right", padx=4)
            if co_d:
                ctk.CTkLabel(row, text=f"{co_d:+d} 🪙",
                             font=("Segoe UI Variable", 11),
                             text_color=("#D97706", "#FBBF24")).pack(side="right", padx=4)
            ctk.CTkLabel(row, text=ts,
                         font=("Segoe UI Variable", 9), text_color=T3).pack(
                         side="right", padx=(0, 8))

    # ── Admin render ──────────────────────────────────────────────────────────

    def _render_admin(self, board: list):
        self._draw_leaderboard(board)

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _show_error(self, msg: str):
        ctk.CTkLabel(self, text=f"⚠ {msg}",
                     font=("Segoe UI Variable", 12), text_color=RED).pack(pady=8)

    def destroy(self):
        self._alive = False
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
        super().destroy()
