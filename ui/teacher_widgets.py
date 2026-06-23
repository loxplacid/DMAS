"""
teacher_widgets.py
==================
Three teacher-efficiency widgets:

  BulkGradingPanel       — grade every ungraded submission in one screen
  AutoFeedbackEngine     — generate personalised written feedback (no API)
  AssignmentAnalyticsPanel — submission-rate charts + at-risk list
"""
from __future__ import annotations
import datetime
import threading
import customtkinter as ctk

# ── Colour tokens ──────────────────────────────────────────────────────────────
_CARD   = ("#FFFFFF", "#18181B")
_BORDER = ("#E4E4E7", "#27272A")
_INDIGO = ("#4F46E5", "#6366F1")
_GREEN  = "#10B981"
_AMBER  = "#F59E0B"
_RED    = "#EF4444"
_MUTED  = ("#71717A", "#71717A")


# ══════════════════════════════════════════════════════════════════════════════
# 1.  Auto-Feedback Engine  (pure function — no external API)
# ══════════════════════════════════════════════════════════════════════════════

_OPENERS = {
    "excellent": [
        "Outstanding performance — you've clearly mastered this material.",
        "Excellent work! Your understanding of the subject is impressive.",
        "Top marks — this reflects real dedication and effort.",
    ],
    "good": [
        "Good effort overall — you're on the right track.",
        "Solid work. A few more practice sessions will push you higher.",
        "Well done! You've shown a good grasp of the core concepts.",
    ],
    "average": [
        "A fair attempt — there's clear room to grow here.",
        "You've covered the basics, but deeper revision is needed.",
        "Reasonable effort, though some key areas need more attention.",
    ],
    "poor": [
        "This needs significant improvement — let's work on it together.",
        "The fundamentals need revisiting before moving forward.",
        "A challenging result — please come for extra help this week.",
    ],
}

_TREND_SUFFIX = {
    "improving": "Your scores are trending upward — keep the momentum going!",
    "declining": "Your recent scores have dipped; let's identify what's blocking you.",
    "stable":    "Your performance is consistent; push for the next grade boundary.",
    None:        "Keep practising regularly to consolidate your understanding.",
}

_SUBJECT_TIP = {
    "Mathematics":        "Focus on practising problem sets daily — repetition is key.",
    "Physics":            "Draw diagrams for every problem; visualisation unlocks clarity.",
    "Chemistry":          "Memorise equations in context, not in isolation.",
    "Computer Science":   "Write code every day — even 20 minutes of practice compounds fast.",
    "English":            "Read one article aloud daily to improve both comprehension and expression.",
}


def generate_feedback(score: float, subject: str = "", trend: str | None = None) -> str:
    """
    Return a 2–3 sentence personalised feedback string.
    Pure function — no DB calls, no external API.
    """
    if score >= 85:
        tier = "excellent"
    elif score >= 65:
        tier = "good"
    elif score >= 45:
        tier = "average"
    else:
        tier = "poor"

    import random
    opener = random.choice(_OPENERS[tier])
    trend_line = _TREND_SUFFIX.get(trend, _TREND_SUFFIX[None])
    tip = _SUBJECT_TIP.get(subject, "")

    parts = [opener, trend_line]
    if tip:
        parts.append(tip)
    return "  ".join(parts)


# ══════════════════════════════════════════════════════════════════════════════
# 2.  Bulk Grading Panel
# ══════════════════════════════════════════════════════════════════════════════

class BulkGradingPanel(ctk.CTkFrame):
    """
    Lists every ungraded submission for the teacher's class.
    Each row: student name | assignment title | score entry | auto-feedback | Save
    "Grade All" applies a default score to every blank row at once.
    """

    def __init__(self, parent, teacher_id: int, **kwargs):
        super().__init__(parent, fg_color=("FAFAFA", "#09090B"),
                         corner_radius=0, **kwargs)
        self._tid   = teacher_id
        self._rows  = []   # list of (assignment_id, student_id, score_var, fb_var)
        self._alive = True
        self._build_header()
        self._scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self._scroll.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        self._scroll.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)
        self._load()

    # ── Header ────────────────────────────────────────────────────────────────
    def _build_header(self):
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=16, pady=(16, 8))

        ctk.CTkLabel(hdr, text="📝  Bulk Grading",
                     font=("Segoe UI Variable", 16, "normal"),
                     text_color=("#09090B", "#FAFAFA")).pack(side="left")

        self._status_lbl = ctk.CTkLabel(hdr, text="",
                                         font=("Segoe UI Variable", 11),
                                         text_color=_MUTED)
        self._status_lbl.pack(side="left", padx=12)

        ctk.CTkButton(hdr, text="↻ Refresh", width=90, height=30,
                      corner_radius=15, fg_color="transparent",
                      border_width=1, border_color=_BORDER,
                      font=("Segoe UI Variable", 11),
                      command=self._load).pack(side="right", padx=(8, 0))

        ctk.CTkButton(hdr, text="✔ Grade All", width=100, height=30,
                      corner_radius=15,
                      fg_color=_INDIGO, hover_color=_INDIGO,
                      text_color="white",
                      font=("Segoe UI Variable", 11),
                      command=self._grade_all).pack(side="right")

        ctk.CTkFrame(self, height=1, fg_color=_BORDER).pack(fill="x", padx=16)

        # Column headers
        col_hdr = ctk.CTkFrame(self, fg_color="transparent")
        col_hdr.pack(fill="x", padx=16, pady=(6, 2))
        col_hdr.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)
        for col, txt in enumerate(["Student", "Assignment", "Score /100",
                                    "Auto-Feedback", ""]):
            ctk.CTkLabel(col_hdr, text=txt,
                         font=("Segoe UI Variable", 10),
                         text_color=_MUTED, anchor="w").grid(
                         row=0, column=col, sticky="w", padx=6)

    # ── Data loading ──────────────────────────────────────────────────────────
    def _load(self):
        for w in self._scroll.winfo_children():
            w.destroy()
        self._rows.clear()
        self._status_lbl.configure(text="Loading…")
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        try:
            import data_manager as dm
            conn = dm.get_db_connection()
            if not conn:
                self.after(0, lambda: self._status_lbl.configure(text="DB unavailable"))
                return
            cur = conn.cursor(dictionary=True)
            # All assignments for classes this teacher teaches
            cur.execute("""
                SELECT a.id AS asgn_id, a.title, a.due_date,
                       s.id AS student_id, s.name AS student_name,
                       sub.id AS sub_id, sub.status,
                       sub.grade, sub.feedback,
                       subj.name AS subject_name
                FROM assignments a
                JOIN class_subjects cs ON a.class_id = cs.class_id
                JOIN students s        ON s.class_id  = a.class_id
                LEFT JOIN submissions sub
                       ON sub.assignment_id = a.id AND sub.student_id = s.id
                LEFT JOIN subjects subj ON a.subject_id = subj.id
                WHERE cs.teacher_id = %s
                  AND (sub.grade IS NULL OR sub.status != 'completed')
                  AND a.due_date < NOW()
                ORDER BY a.due_date DESC, s.name
            """, (self._tid,))
            rows = cur.fetchall()
            cur.close(); conn.close()
        except Exception as e:
            rows = []
        self.after(0, lambda r=rows: self._render(r))

    def _render(self, rows: list):
        for w in self._scroll.winfo_children():
            w.destroy()
        self._rows.clear()

        if not rows:
            ctk.CTkLabel(self._scroll,
                         text="✅  All submissions graded — nothing pending.",
                         font=("Segoe UI Variable", 12),
                         text_color=_GREEN).pack(pady=24)
            self._status_lbl.configure(text="0 pending")
            return

        self._status_lbl.configure(text=f"{len(rows)} pending")

        for i, r in enumerate(rows):
            bg = ("#FFFFFF", "#18181B") if i % 2 == 0 else ("#F9FAFB", "#1C1C1F")
            row_frame = ctk.CTkFrame(self._scroll, fg_color=bg, corner_radius=8)
            row_frame.pack(fill="x", pady=2)
            row_frame.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)

            # Student name
            ctk.CTkLabel(row_frame, text=r["student_name"][:22],
                         font=("Segoe UI Variable", 12),
                         text_color=("#09090B", "#FAFAFA"),
                         anchor="w").grid(row=0, column=0, sticky="w",
                                          padx=(10, 4), pady=8)

            # Assignment title + due badge
            due = r.get("due_date")
            due_str = due.strftime("%b %d") if hasattr(due, "strftime") else str(due)[:10]
            ctk.CTkLabel(row_frame,
                         text=f"{r['title'][:28]}\n{due_str}",
                         font=("Segoe UI Variable", 11),
                         text_color=_MUTED, anchor="w",
                         justify="left").grid(row=0, column=1, sticky="w", padx=4, pady=8)

            # Score entry
            score_var = ctk.StringVar(value=str(r["grade"]) if r["grade"] else "")
            score_entry = ctk.CTkEntry(row_frame, textvariable=score_var,
                                       width=70, height=30,
                                       font=("Segoe UI Variable", 12),
                                       fg_color=("#FFFFFF", "#27272A"),
                                       border_color=_BORDER)
            score_entry.grid(row=0, column=2, padx=4, pady=8)

            # Auto-feedback text box
            fb_var = ctk.StringVar()
            fb_entry = ctk.CTkEntry(row_frame, textvariable=fb_var,
                                    width=220, height=30,
                                    font=("Segoe UI Variable", 10),
                                    fg_color=("#FFFFFF", "#27272A"),
                                    border_color=_BORDER)
            fb_entry.grid(row=0, column=3, padx=4, pady=8, sticky="ew")

            # Wire score → auto-feedback on focus-out
            def _on_score_change(event, sv=score_var, fv=fb_var,
                                  subj=r.get("subject_name", "")):
                try:
                    sc = float(sv.get())
                    fv.set(generate_feedback(sc, subj))
                except ValueError:
                    pass
            score_entry.bind("<FocusOut>", _on_score_change)
            score_entry.bind("<Return>",   _on_score_change)

            # Save button
            ctk.CTkButton(
                row_frame, text="Save", width=60, height=28,
                corner_radius=14,
                fg_color=_GREEN, hover_color=_GREEN,
                text_color="white",
                font=("Segoe UI Variable", 11),
                command=lambda aid=r["asgn_id"], sid=r["student_id"],
                               sv=score_var, fv=fb_var: self._save_grade(aid, sid, sv, fv)
            ).grid(row=0, column=4, padx=(4, 10), pady=8)

            self._rows.append((r["asgn_id"], r["student_id"], score_var, fb_var))

    # ── Actions ───────────────────────────────────────────────────────────────
    def _save_grade(self, assignment_id: int, student_id: int,
                    score_var: ctk.StringVar, fb_var: ctk.StringVar):
        try:
            score = float(score_var.get())
        except ValueError:
            return
        feedback = fb_var.get().strip()
        threading.Thread(
            target=self._write_grade,
            args=(assignment_id, student_id, score, feedback),
            daemon=True
        ).start()

    def _write_grade(self, assignment_id: int, student_id: int,
                     score: float, feedback: str):
        try:
            import data_manager as dm
            conn = dm.get_db_connection()
            if not conn:
                return
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO submissions (assignment_id, student_id, status, grade, feedback, graded_at)
                VALUES (%s, %s, 'completed', %s, %s, NOW())
                ON DUPLICATE KEY UPDATE
                    grade      = VALUES(grade),
                    feedback   = VALUES(feedback),
                    status     = 'completed',
                    graded_at  = NOW()
            """, (assignment_id, student_id, score, feedback))
            conn.commit()
            cur.close(); conn.close()
        except Exception:
            pass
        self.after(0, self._load)

    def _grade_all(self):
        """Apply auto-feedback to all blank feedback fields, then save all."""
        for aid, sid, sv, fv in self._rows:
            if not fv.get().strip():
                try:
                    sc = float(sv.get())
                    fv.set(generate_feedback(sc))
                except ValueError:
                    pass
            self._save_grade(aid, sid, sv, fv)

    def destroy(self):
        self._alive = False
        super().destroy()


# ══════════════════════════════════════════════════════════════════════════════
# 3.  Assignment Analytics Panel
# ══════════════════════════════════════════════════════════════════════════════

class AssignmentAnalyticsPanel(ctk.CTkFrame):
    """
    For each assignment in the teacher's classes shows:
      • Submission rate %  (progress bar)
      • Avg days early / late
      • Not-started student list
    A matplotlib bar chart shows completion rates across all assignments.
    """

    def __init__(self, parent, teacher_id: int, **kwargs):
        super().__init__(parent, fg_color=("FAFAFA", "#09090B"),
                         corner_radius=0, **kwargs)
        self._tid   = teacher_id
        self._alive = True
        self._build()

    def _build(self):
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=16, pady=(16, 8))
        ctk.CTkLabel(hdr, text="📊  Assignment Analytics",
                     font=("Segoe UI Variable", 16, "normal"),
                     text_color=("#09090B", "#FAFAFA")).pack(side="left")
        ctk.CTkButton(hdr, text="↻", width=32, height=30,
                      corner_radius=15, fg_color="transparent",
                      border_width=1, border_color=_BORDER,
                      font=("Segoe UI Variable", 13),
                      command=self._reload).pack(side="right")
        ctk.CTkFrame(self, height=1, fg_color=_BORDER).pack(fill="x", padx=16)

        self._body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self._body.pack(fill="both", expand=True, padx=16, pady=8)
        self._reload()

    def _reload(self):
        for w in self._body.winfo_children():
            w.destroy()
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        try:
            import data_manager as dm
            conn = dm.get_db_connection()
            if not conn:
                return
            cur = conn.cursor(dictionary=True)
            cur.execute("""
                SELECT a.id, a.title, a.due_date,
                       COUNT(DISTINCT s.id)                                    AS total_students,
                       COUNT(DISTINCT sub.student_id)                          AS submitted,
                       COUNT(DISTINCT CASE WHEN sub.status='completed'
                                           THEN sub.student_id END)            AS completed,
                       AVG(TIMESTAMPDIFF(HOUR, sub.submitted_at, a.due_date))  AS avg_hrs_early
                FROM assignments a
                JOIN class_subjects cs ON a.class_id = cs.class_id
                JOIN students s        ON s.class_id  = a.class_id
                LEFT JOIN submissions sub
                       ON sub.assignment_id = a.id AND sub.student_id = s.id
                WHERE cs.teacher_id = %s
                GROUP BY a.id
                ORDER BY a.due_date DESC
                LIMIT 20
            """, (self._tid,))
            assignments = cur.fetchall()

            # Not-started per assignment (top 3 assignments only)
            not_started = {}
            for a in assignments[:3]:
                cur.execute("""
                    SELECT s.name
                    FROM students s
                    JOIN class_subjects cs ON s.class_id = cs.class_id
                    LEFT JOIN submissions sub
                           ON sub.assignment_id = %s AND sub.student_id = s.id
                    WHERE cs.teacher_id = %s
                      AND (sub.id IS NULL OR sub.status = 'not_started')
                    ORDER BY s.name
                    LIMIT 10
                """, (a["id"], self._tid))
                not_started[a["id"]] = [r["name"] for r in cur.fetchall()]

            cur.close(); conn.close()
        except Exception:
            assignments, not_started = [], {}
        self.after(0, lambda a=assignments, ns=not_started: self._render(a, ns))

    def _render(self, assignments: list, not_started: dict):
        for w in self._body.winfo_children():
            w.destroy()

        if not assignments:
            ctk.CTkLabel(self._body,
                         text="No assignment data yet.",
                         font=("Segoe UI Variable", 12),
                         text_color=_MUTED).pack(pady=24)
            return

        # ── Matplotlib bar chart ──────────────────────────────────────────────
        try:
            from matplotlib.figure import Figure
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
            import customtkinter as _ctk

            labels = [a["title"][:18] for a in assignments]
            rates  = [
                round(a["submitted"] / a["total_students"] * 100)
                if a["total_students"] else 0
                for a in assignments
            ]
            is_dark = _ctk.get_appearance_mode() == "Dark"
            bg = "#18181B" if is_dark else "#FFFFFF"
            fg = "#FAFAFA" if is_dark else "#09090B"

            fig = Figure(figsize=(7, 2.6), dpi=96, facecolor=bg)
            ax  = fig.add_subplot(111, facecolor=bg)
            colors = ["#10B981" if r >= 75 else ("#F59E0B" if r >= 40 else "#EF4444")
                      for r in rates]
            ax.barh(labels, rates, color=colors, height=0.55)
            ax.set_xlim(0, 100)
            ax.set_xlabel("Submission rate %", color=fg, fontsize=9)
            ax.tick_params(colors=fg, labelsize=8)
            for spine in ax.spines.values():
                spine.set_color("#27272A" if is_dark else "#E4E4E7")
            fig.tight_layout(pad=1.2)

            chart_frame = ctk.CTkFrame(self._body, fg_color=bg, corner_radius=10)
            chart_frame.pack(fill="x", pady=(0, 12))
            canvas = FigureCanvasTkAgg(fig, master=chart_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="x", padx=8, pady=8)
        except Exception:
            pass  # matplotlib not available — skip chart

        # ── Per-assignment cards ──────────────────────────────────────────────
        for a in assignments:
            total = a["total_students"] or 1
            sub_rate = round(a["submitted"] / total * 100)
            comp_rate = round(a["completed"] / total * 100)
            avg_h = a.get("avg_hrs_early")

            card = ctk.CTkFrame(self._body, fg_color=_CARD, corner_radius=10,
                                border_width=1, border_color=_BORDER)
            card.pack(fill="x", pady=4)

            # Title row
            title_row = ctk.CTkFrame(card, fg_color="transparent")
            title_row.pack(fill="x", padx=12, pady=(10, 4))
            ctk.CTkLabel(title_row, text=a["title"][:50],
                         font=("Segoe UI Variable", 12, "normal"),
                         text_color=("#09090B", "#FAFAFA"),
                         anchor="w").pack(side="left")
            due = a.get("due_date")
            due_str = due.strftime("%b %d") if hasattr(due, "strftime") else str(due)[:10]
            ctk.CTkLabel(title_row, text=f"Due {due_str}",
                         font=("Segoe UI Variable", 10),
                         text_color=_MUTED).pack(side="right")

            # Stats row
            stats_row = ctk.CTkFrame(card, fg_color="transparent")
            stats_row.pack(fill="x", padx=12, pady=(0, 4))

            bar_color = _GREEN if sub_rate >= 75 else (_AMBER if sub_rate >= 40 else _RED)
            ctk.CTkLabel(stats_row,
                         text=f"Submitted: {a['submitted']}/{total}  ({sub_rate}%)",
                         font=("Segoe UI Variable", 11),
                         text_color=bar_color).pack(side="left")

            if avg_h is not None:
                sign = "early" if avg_h >= 0 else "late"
                ctk.CTkLabel(stats_row,
                             text=f"Avg {abs(avg_h):.0f}h {sign}",
                             font=("Segoe UI Variable", 10),
                             text_color=_MUTED).pack(side="right")

            # Submission progress bar
            bar_bg = ctk.CTkFrame(card, height=6, corner_radius=3,
                                  fg_color=("#E4E4E7", "#27272A"))
            bar_bg.pack(fill="x", padx=12, pady=(0, 6))
            bar_bg.update_idletasks()
            fill_w = max(4, int(bar_bg.winfo_reqwidth() * sub_rate / 100))
            ctk.CTkFrame(bar_bg, height=6, width=fill_w, corner_radius=3,
                         fg_color=(bar_color, bar_color)).place(x=0, y=0)

            # Not-started list (only for first 3 assignments)
            ns = not_started.get(a["id"], [])
            if ns:
                ns_row = ctk.CTkFrame(card, fg_color="transparent")
                ns_row.pack(fill="x", padx=12, pady=(0, 8))
                ctk.CTkLabel(ns_row,
                             text=f"⚠ Not started: {', '.join(ns[:5])}"
                                  + (" …" if len(ns) > 5 else ""),
                             font=("Segoe UI Variable", 10),
                             text_color=_AMBER,
                             wraplength=560, justify="left", anchor="w").pack(anchor="w")

    def destroy(self):
        self._alive = False
        super().destroy()
