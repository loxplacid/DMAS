"""
assignments.py — AssignmentBoard dashboard card + SubmissionBlade slide-in panel.
"""
import math
import datetime
import customtkinter as ctk
from state_manager import state
import utils.state_bridge as _sb
from ..core._base import CARD, BORDER, _resolve


# ── Assignment Priority Engine ────────────────────────────────────────────────
#
# priority_score = 0.5 × urgency  +  0.3 × difficulty  +  0.2 × weakness
#
# All three components are normalised to [0, 1] so the weights are meaningful.
#
#   urgency    — how close the deadline is, using a smooth exponential decay
#                so the score doesn't explode for very short deadlines
#   difficulty — how hard this subject is FOR THIS STUDENT relative to peers
#                = max(0, class_avg - student_avg) / 100
#   weakness   — how weak the student is in this subject in absolute terms
#                = max(0, 100 - student_avg) / 100
#
# Higher priority_score → show first in the list.

def _urgency_score(hours_left: float | None) -> float:
    """
    Map hours_left → [0, 1] using exponential decay.
    Overdue (hours_left < 0) → 1.0
    Due in 1h  → ~0.98
    Due in 24h → ~0.67
    Due in 72h → ~0.30
    Due in 168h (1 week) → ~0.10
    """
    if hours_left is None or hours_left <= 0:
        return 1.0
    # decay constant k chosen so that 72h → ~0.30
    k = 0.017
    return round(math.exp(-k * hours_left), 4)


def _intelligence(assignment: dict,
                  avg_speed_h: float | None,
                  subject_avgs: dict | None,
                  class_avgs: dict | None = None) -> dict:
    """
    Pure function — no DB calls.

    Parameters
    ----------
    assignment   : assignment row dict from data_manager
    avg_speed_h  : student's historical avg hours to complete (or None)
    subject_avgs : {subject_name: student_avg_score}  (or None)
    class_avgs   : {subject_name: class_avg_score}    (or None)

    Returns
    -------
    {
        priority_score : float  [0, 1]  — higher = do first
        urgency        : float  [0, 1]
        difficulty     : float  [0, 1]
        weakness       : float  [0, 1]
        risk_pct       : float  0-100   — late-submission probability
        risk_label     : "High" | "Medium" | "Low"
        schedule_hint  : str
    }
    """
    now = datetime.datetime.now()
    due = assignment.get("due_date")
    if isinstance(due, str):
        try:
            due = datetime.datetime.fromisoformat(due)
        except Exception:
            due = None

    hours_left = (due - now).total_seconds() / 3600 if due else None
    subj = assignment.get("subject_name", "")

    # ── Component 1: Urgency [0, 1] ───────────────────────────────────────────
    urgency = _urgency_score(hours_left)

    # ── Component 2: Difficulty [0, 1] ────────────────────────────────────────
    # How much harder is this subject for this student vs the class?
    # If no class data, fall back to 0.5 (neutral).
    student_avg = (subject_avgs or {}).get(subj)
    class_avg   = (class_avgs  or {}).get(subj)
    if student_avg is not None and class_avg is not None:
        # Positive when student is below class average
        difficulty = max(0.0, (class_avg - student_avg) / 100.0)
    elif student_avg is not None:
        # No class data: use absolute score as proxy (lower score = harder)
        difficulty = max(0.0, (70.0 - student_avg) / 100.0)
    else:
        difficulty = 0.5
    difficulty = min(1.0, difficulty)

    # ── Component 3: Weakness [0, 1] ──────────────────────────────────────────
    # How weak is the student in this subject in absolute terms?
    if student_avg is not None:
        weakness = max(0.0, min(1.0, (100.0 - student_avg) / 100.0))
    else:
        weakness = 0.5

    # ── Weighted priority score ───────────────────────────────────────────────
    priority_score = 0.5 * urgency + 0.3 * difficulty + 0.2 * weakness

    # ── Late-submission risk (for display, not ranking) ───────────────────────
    if hours_left is None or hours_left <= 0:
        risk_pct = 100.0
    elif avg_speed_h and avg_speed_h > 0:
        risk_pct = min(100.0, (avg_speed_h / max(hours_left, 0.1)) * 100)
    else:
        # No history: use urgency as proxy
        risk_pct = urgency * 100

    risk_label = "High" if risk_pct >= 65 else ("Medium" if risk_pct >= 30 else "Low")

    # ── Schedule hint ─────────────────────────────────────────────────────────
    if hours_left is None or hours_left <= 0:
        hint = "Submit now or request an extension"
    elif hours_left < 4:
        hint = "Work on this immediately — due very soon"
    elif hours_left < 24:
        est_h = round(min(hours_left * 0.8, avg_speed_h or 2.0), 1)
        start_t = (now + datetime.timedelta(hours=0.5)).strftime("%I:%M %p").lstrip("0")
        hint = f"Start at {start_t} — {est_h}h block needed"
    else:
        needed_h = (avg_speed_h or 3.0) * 1.2
        latest_start = due - datetime.timedelta(hours=needed_h + 12)
        if latest_start < now:
            latest_start = now + datetime.timedelta(hours=1)
        mins = latest_start.minute
        latest_start = latest_start.replace(
            minute=0 if mins < 30 else 30, second=0, microsecond=0)
        day_str = "today" if latest_start.date() == now.date() else latest_start.strftime("%a")
        hint = f"Start {day_str} at {latest_start.strftime('%I:%M %p').lstrip('0')} — {needed_h:.1f}h block"

    return {
        "priority_score": round(priority_score, 4),
        "urgency":        round(urgency, 4),
        "difficulty":     round(difficulty, 4),
        "weakness":       round(weakness, 4),
        "risk_pct":       round(risk_pct, 1),
        "risk_label":     risk_label,
        "schedule_hint":  hint,
    }


class SubmissionBlade(ctk.CTkToplevel):
    """
    Slide-in panel for a single assignment.
    Shows 4-state tracker + Time-to-Complete estimate.
    """
    _STATES = [
        ("not_started",  "⚪", "Not Started",  "#6B7280"),
        ("drafting",     "🔵", "Drafting",      "#3B82F6"),
        ("under_review", "🟡", "Under Review",  "#F59E0B"),
        ("completed",    "✅", "Completed",     "#10B981"),
    ]

    def __init__(self, parent, assignment: dict, student_id: int):
        super().__init__(parent)
        self.title(assignment.get("title", "Assignment"))
        self.geometry("480x560")
        self.resizable(False, False)
        self.configure(fg_color=("#FAFAFA", "#0A0A0A"))
        self.attributes("-topmost", True)
        self._sid  = student_id
        self._asgn = assignment
        self._alive = True
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{sw - 500}+{(sh - 560) // 2}")
        self._build()

    def _build(self):
        a = self._asgn
        root = ctk.CTkFrame(self, fg_color=("#FAFAFA", "#0A0A0A"), corner_radius=0)
        root.pack(fill="both", expand=True)

        # Fetch intelligence inputs from state (no DB calls)
        avg_h = state.get(f"student.{self._sid}.avg_submission_speed")
        if avg_h is None:
            avg_h = _sb.fetch_avg_submission_speed(self._sid)
            if avg_h is not None:
                state.set(f"student.{self._sid}.avg_submission_speed", avg_h,
                          ttl=_sb.TTL_AVG_SPEED)
        subj_avgs  = state.get(f"student.{self._sid}.subject_avgs")
        class_avgs = state.get(f"student.{self._sid}.class_subject_avgs")
        intel = _intelligence(a, avg_h, subj_avgs, class_avgs)

        # Header colour reflects risk
        hdr_color = {"High": "#DC2626", "Medium": "#D97706", "Low": "#4F46E5"}[intel["risk_label"]]

        hdr = ctk.CTkFrame(root, fg_color=(hdr_color, hdr_color),
                           corner_radius=0, height=56)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        ctk.CTkLabel(hdr, text=a.get("title", "")[:42],
                     font=("Segoe UI Variable", 14, "normal"),
                     text_color="white").pack(side="left", padx=16, pady=14)
        ctk.CTkButton(hdr, text="✕", width=32, height=32, corner_radius=16,
                      fg_color="transparent", text_color="white",
                      hover_color=("#4338CA", "#4338CA"),
                      command=self.destroy).pack(side="right", padx=12)

        body = ctk.CTkScrollableFrame(root, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=16, pady=12)

        import datetime as _dt
        due = a.get("due_date")
        now = _dt.datetime.now()
        if due and isinstance(due, str):
            try:
                due = _dt.datetime.fromisoformat(due)
            except Exception:
                due = None
        days_left = (due - now).total_seconds() / 86400 if due else None

        meta_card = ctk.CTkFrame(body, fg_color=("#FFFFFF", "#18181B"),
                                 corner_radius=10, border_width=1,
                                 border_color=("#E4E4E7", "#27272A"))
        meta_card.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(meta_card,
                     text=f"📚  {a.get('subject_name', 'General')}",
                     font=("Segoe UI Variable", 12),
                     text_color=("#52525B", "#A1A1AA")).pack(anchor="w", padx=12, pady=(10, 2))
        if days_left is not None:
            if days_left < 0:
                due_txt, due_color = "⛔  Overdue", "#EF4444"
            elif days_left < 1:
                due_txt, due_color = f"⚠  Due in {int(days_left * 24)}h", "#EF4444"
            else:
                due_txt  = f"📅  Due in {int(days_left)}d  ({due.strftime('%b %d')})"
                due_color = "#F59E0B" if days_left < 3 else "#10B981"
            ctk.CTkLabel(meta_card, text=due_txt,
                         font=("Segoe UI Variable", 12, "normal"),
                         text_color=due_color).pack(anchor="w", padx=12, pady=(0, 10))

        desc = (a.get("description") or "").strip()
        if desc:
            ctk.CTkLabel(body, text=desc,
                         font=("Segoe UI Variable", 11),
                         text_color=("#52525B", "#A1A1AA"),
                         wraplength=420, justify="left", anchor="w").pack(
                         fill="x", pady=(0, 10))

        ctk.CTkLabel(body, text="Progress Tracker",
                     font=("Segoe UI Variable", 12, "normal"),
                     text_color=("#18181B", "#FAFAFA")).pack(anchor="w", pady=(4, 6))

        current_status = a.get("status", "not_started")
        state_idx = next((i for i, s in enumerate(self._STATES)
                          if s[0] == current_status), 0)

        tracker = ctk.CTkFrame(body, fg_color=("#FFFFFF", "#18181B"),
                               corner_radius=10, border_width=1,
                               border_color=("#E4E4E7", "#27272A"))
        tracker.pack(fill="x", pady=(0, 10))

        for i, (key, icon, label, color) in enumerate(self._STATES):
            active = i <= state_idx
            row = ctk.CTkFrame(tracker, fg_color="transparent")
            row.pack(fill="x", padx=12, pady=6)
            dot = ctk.CTkFrame(row, width=28, height=28, corner_radius=14,
                               fg_color=color if active else ("#E4E4E7", "#27272A"))
            dot.pack(side="left")
            dot.pack_propagate(False)
            ctk.CTkLabel(dot, text=icon if active else "○",
                         font=("Segoe UI Variable", 12)).place(
                         relx=0.5, rely=0.5, anchor="center")
            ctk.CTkLabel(row, text=label,
                         font=("Segoe UI Variable", 12, "normal"),
                         text_color=color if active else ("#9CA3AF", "#52525B")
                         ).pack(side="left", padx=10)
            if i == state_idx:
                ctk.CTkLabel(row, text="← current",
                             font=("Segoe UI Variable", 9),
                             text_color=("#9CA3AF", "#52525B")).pack(side="right")

        # ── Intelligence panel ─────────────────────────────────────────────
        ctk.CTkLabel(body, text="Assignment Intelligence",
                     font=("Segoe UI Variable", 12, "normal"),
                     text_color=("#18181B", "#FAFAFA")).pack(anchor="w", pady=(8, 4))

        risk_color = {"High": "#EF4444", "Medium": "#F59E0B", "Low": "#10B981"}[intel["risk_label"]]
        intel_card = ctk.CTkFrame(body, fg_color=("#FFFFFF", "#18181B"),
                                  corner_radius=10, border_width=1,
                                  border_color=(risk_color, risk_color))
        intel_card.pack(fill="x", pady=(0, 10))

        # Risk row
        risk_row = ctk.CTkFrame(intel_card, fg_color="transparent")
        risk_row.pack(fill="x", padx=12, pady=(10, 4))
        ctk.CTkLabel(risk_row, text="Late-submission risk",
                     font=("Segoe UI Variable", 11),
                     text_color=("#52525B", "#A1A1AA")).pack(side="left")
        ctk.CTkLabel(risk_row,
                     text=f"{intel['risk_label']}  {intel['risk_pct']:.0f}%",
                     font=("Segoe UI Variable", 11, "normal"),
                     text_color=risk_color).pack(side="right")

        # Risk bar
        bar_bg = ctk.CTkFrame(intel_card, height=6, corner_radius=3,
                              fg_color=("#E4E4E7", "#27272A"))
        bar_bg.pack(fill="x", padx=12, pady=(0, 6))
        bar_bg.update_idletasks()
        fill_w = max(4, int(bar_bg.winfo_reqwidth() * intel["risk_pct"] / 100))
        ctk.CTkFrame(bar_bg, height=6, width=fill_w, corner_radius=3,
                     fg_color=(risk_color, risk_color)).place(x=0, y=0)

        # Schedule hint
        ctk.CTkLabel(intel_card,
                     text=f"📅  {intel['schedule_hint']}",
                     font=("Segoe UI Variable", 11),
                     text_color=("#18181B", "#E4E4E7"),
                     wraplength=400, justify="left", anchor="w"
                     ).pack(anchor="w", padx=12, pady=(0, 6))

        # Component breakdown
        breakdown = ctk.CTkFrame(intel_card, fg_color="transparent")
        breakdown.pack(fill="x", padx=12, pady=(0, 10))
        for label, val, colour in [
            ("Urgency",    intel["urgency"],    "#EF4444"),
            ("Difficulty", intel["difficulty"], "#F59E0B"),
            ("Weakness",   intel["weakness"],   "#6366F1"),
        ]:
            col = ctk.CTkFrame(breakdown, fg_color="transparent")
            col.pack(side="left", expand=True, fill="x", padx=4)
            ctk.CTkLabel(col, text=label,
                         font=("Segoe UI Variable", 9),
                         text_color=("#71717A", "#71717A")).pack()
            ctk.CTkLabel(col, text=f"{val*100:.0f}%",
                         font=("Segoe UI Variable", 11, "normal"),
                         text_color=(colour, colour)).pack()

        if avg_h is not None:
            ctk.CTkLabel(body,
                         text=f"⏱  Avg. completion time: {avg_h:.1f} hours",
                         font=("Segoe UI Variable", 11),
                         text_color=("#71717A", "#71717A")).pack(anchor="w", pady=(0, 8))

        ctk.CTkLabel(body, text="Update Status",
                     font=("Segoe UI Variable", 12, "normal"),
                     text_color=("#18181B", "#FAFAFA")).pack(anchor="w", pady=(4, 6))

        btn_row = ctk.CTkFrame(body, fg_color="transparent")
        btn_row.pack(fill="x")
        for key, icon, label, color in self._STATES:
            if key == current_status:
                continue
            ctk.CTkButton(
                btn_row, text=f"{icon} {label}", height=32,
                fg_color=(color, color), hover_color=(color, color),
                text_color="white", corner_radius=16,
                font=("Segoe UI Variable", 11),
                command=lambda k=key: self._update_status(k)
            ).pack(side="left", padx=(0, 6), pady=4)

    def _update_status(self, new_status: str):
        _sb.upsert_submission(self._asgn["id"], self._sid, new_status)
        self._asgn["status"] = new_status
        for w in self.winfo_children():
            w.destroy()
        self._build()

    def destroy(self):
        self._alive = False
        super().destroy()


class AssignmentBoard(ctk.CTkFrame):
    """
    Dashboard card listing all active assignments sorted by urgency.
    Urgency gradient:
      >3 days  → subtle border  (#27272A)
      <24h     → pulsing red    (#EF4444)
      overdue  → semi-transparent + 🔒 + "Request Extension"
    Click any card → opens SubmissionBlade.
    """

    def __init__(self, parent, student_id: int, **kwargs):
        super().__init__(parent, fg_color=("#FFFFFF", "#161616"),
                         corner_radius=12, border_width=1,
                         border_color=("#E2E8F0", "#2D2D2D"), **kwargs)
        self._sid   = student_id
        self._alive = True

        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=14, pady=(12, 4))
        ctk.CTkLabel(hdr, text="📋  Assignments",
                     font=("Segoe UI Variable", 13, "normal"),
                     text_color=("#18181B", "#FAFAFA")).pack(side="left")
        ctk.CTkButton(hdr, text="↻", width=28, height=28,
                      fg_color="transparent",
                      border_width=1, border_color=BORDER,
                      font=("Segoe UI Variable", 13), corner_radius=14,
                      command=self._load).pack(side="right")

        ctk.CTkFrame(self, height=1, fg_color=BORDER).pack(fill="x", padx=14)

        self._scroll = ctk.CTkScrollableFrame(self, fg_color="transparent", height=260)
        self._scroll.pack(fill="both", expand=True, padx=8, pady=8)
        self._scroll.grid_columnconfigure(0, weight=1)

        self._load()

    def _load(self):
        for w in self._scroll.winfo_children():
            w.destroy()
        import threading
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        key = _sb.dispatch_assignments(self._sid, self.winfo_toplevel())
        state.invalidate(key)
        state.subscribe(key, lambda rows: (
            self.after(0, lambda r=rows: self._render(r or []))
            if self._alive else None
        ))

    def _render(self, rows: list):
        for w in self._scroll.winfo_children():
            w.destroy()

        if not rows:
            ctk.CTkLabel(self._scroll,
                         text="No active assignments 🎉",
                         font=("Segoe UI Variable", 11),
                         text_color=("#71717A", "#52525B")).pack(pady=20)
            return

        now = datetime.datetime.now()
        avg_h      = state.get(f"student.{self._sid}.avg_submission_speed")
        subj_avgs  = state.get(f"student.{self._sid}.subject_avgs")
        class_avgs = state.get(f"student.{self._sid}.class_subject_avgs")

        # Sort by priority_score descending (most urgent first)
        rows = sorted(
            rows,
            key=lambda a: _intelligence(a, avg_h, subj_avgs, class_avgs)["priority_score"],
            reverse=True,
        )

        for a in rows:
            due = a.get("due_date")
            if isinstance(due, str):
                try:
                    due = datetime.datetime.fromisoformat(due)
                except Exception:
                    due = None
            days_left = (due - now).total_seconds() / 86400 if due else 999
            overdue   = days_left < 0
            urgent    = 0 <= days_left < 1

            border_color = ("#EF4444" if urgent or overdue else ("#E4E4E7", "#27272A"))
            fg = ("#FFFFFF", "#18181B")
            if overdue:
                fg = ("#F9FAFB", "#111111")

            card = ctk.CTkFrame(self._scroll,
                                fg_color=fg, corner_radius=10,
                                border_width=2 if (urgent or overdue) else 1,
                                border_color=border_color,
                                cursor="hand2")
            card.pack(fill="x", pady=4)
            card.grid_columnconfigure(0, weight=1)

            title_row = ctk.CTkFrame(card, fg_color="transparent")
            title_row.pack(fill="x", padx=12, pady=(10, 2))

            if overdue:
                ctk.CTkLabel(title_row, text="🔒",
                             font=("Segoe UI Variable", 13)).pack(side="left", padx=(0, 4))

            ctk.CTkLabel(title_row,
                         text=a.get("title", "")[:44],
                         font=("Segoe UI Variable", 12, "normal"),
                         text_color=("#18181B", "#FAFAFA"),
                         anchor="w").pack(side="left", fill="x", expand=True)

            status = a.get("status", "not_started")
            s_map = {"not_started": ("⚪", "#6B7280"),
                     "drafting":    ("🔵", "#3B82F6"),
                     "under_review":("🟡", "#F59E0B"),
                     "completed":   ("✅", "#10B981")}
            s_icon, _ = s_map.get(status, ("⚪", "#6B7280"))
            ctk.CTkLabel(title_row, text=s_icon,
                         font=("Segoe UI Variable", 12)).pack(side="right")

            meta_row = ctk.CTkFrame(card, fg_color="transparent")
            meta_row.pack(fill="x", padx=12, pady=(0, 6))

            ctk.CTkLabel(meta_row, text=a.get("subject_name", "General"),
                         font=("Segoe UI Variable", 10),
                         text_color=("#71717A", "#71717A")).pack(side="left")

            # Intelligence badge
            intel = _intelligence(a, avg_h, subj_avgs, class_avgs)
            risk_color = {"High": "#EF4444", "Medium": "#F59E0B", "Low": "#10B981"}[intel["risk_label"]]
            ctk.CTkLabel(meta_row,
                         text=f"● {intel['risk_label']} risk",
                         font=("Segoe UI Variable", 9),
                         text_color=risk_color).pack(side="right", padx=(4, 0))

            if overdue:
                ctk.CTkLabel(meta_row, text="Overdue",
                             font=("Segoe UI Variable", 10, "normal"),
                             text_color="#EF4444").pack(side="right")
                ctk.CTkButton(meta_row, text="Request Extension",
                              height=22, width=130, corner_radius=11,
                              fg_color="transparent",
                              border_width=1, border_color="#EF4444",
                              text_color="#EF4444",
                              font=("Segoe UI Variable", 9),
                              command=lambda aid=a["id"]: self._request_ext(aid)
                              ).pack(side="right", padx=(0, 6))
            elif urgent:
                ctk.CTkLabel(meta_row,
                             text=f"< {int(days_left * 24)}h left",
                             font=("Segoe UI Variable", 10, "normal"),
                             text_color="#EF4444").pack(side="right")
            elif due:
                ctk.CTkLabel(meta_row,
                             text=f"{int(days_left)}d left",
                             font=("Segoe UI Variable", 10),
                             text_color=("#9CA3AF", "#52525B")).pack(side="right")

            for widget in [card] + card.winfo_children():
                widget.bind("<Button-1>",
                            lambda e, row=a: self._open_blade(row))

            if urgent:
                self._pulse_border(card, True)

    def _pulse_border(self, card, st: bool):
        if not self._alive:
            return
        try:
            card.configure(border_color="#EF4444" if st else "#7F1D1D")
            self.after(600, lambda: self._pulse_border(card, not st))
        except Exception:
            pass

    def _open_blade(self, assignment: dict):
        SubmissionBlade(self.winfo_toplevel(), assignment, self._sid)

    def _request_ext(self, assignment_id: int):
        _sb.upsert_submission(assignment_id, self._sid, "drafting")
        self._load()

    def destroy(self):
        self._alive = False
        super().destroy()
