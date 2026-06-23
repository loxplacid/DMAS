"""Parent Portal - Multi-child Monitoring Dashboard with Contextual Alerts"""
from __future__ import annotations
import threading
import customtkinter as ctk
from datetime import datetime

# ── Colour tokens (match teacher_widgets palette) ─────────────────────────────
_CARD   = ("#FFFFFF", "#18181B")
_BORDER = ("#E4E4E7", "#27272A")
_GREEN  = "#10B981"
_AMBER  = "#F59E0B"
_RED    = "#EF4444"
_BLUE   = "#3B82F6"
_MUTED  = ("#71717A", "#71717A")

# severity → (icon, colour)
_SEV = {
    "critical": ("🚨", _RED),
    "warning":  ("⚠️",  _AMBER),
    "info":     ("ℹ️",  _BLUE),
    "good":     ("✅", _GREEN),
}


# ══════════════════════════════════════════════════════════════════════════════
# Alert engine  (pure function — no DB calls)
# ══════════════════════════════════════════════════════════════════════════════

def _parent_alerts(snap: dict) -> list[dict]:
    """
    Derive contextual alerts + action suggestions from a snapshot dict.
    Returns list of {severity, title, context, action} sorted critical-first.
    """
    alerts: list[dict] = []
    now = datetime.now()

    # ── Attendance ────────────────────────────────────────────────────────────
    att = snap["attendance"]
    if att["total"] > 0:
        pct = att["present"] / att["total"] * 100
        if pct < 75:
            alerts.append({
                "severity": "critical",
                "title":    "Attendance below 75%",
                "context":  f"{att['present']}/{att['total']} days present ({pct:.0f}%). "
                            f"Minimum required is 75% for exam eligibility.",
                "action":   "Contact the class teacher to discuss an attendance improvement plan "
                            "and check if any absences can be regularised.",
            })
        elif pct < 85:
            alerts.append({
                "severity": "warning",
                "title":    "Attendance needs attention",
                "context":  f"{pct:.0f}% attendance — slipping toward the 75% threshold.",
                "action":   "Ensure your child attends all remaining classes. "
                            "Even 2–3 more absences could cross the critical boundary.",
            })

    # ── Academic trend ────────────────────────────────────────────────────────
    trend = snap["recent_trend"]
    scores = snap["scores"]
    if scores:
        avg = sum(s["score"] for s in scores) / len(scores)
        if trend == "declining":
            alerts.append({
                "severity": "warning",
                "title":    "Score trend declining",
                "context":  f"Recent average {avg:.1f}% — scores have dropped compared to earlier results.",
                "action":   "Schedule a meeting with subject teachers to identify weak areas. "
                            "Consider arranging extra tuition or study sessions at home.",
            })
        elif avg < 50:
            alerts.append({
                "severity": "critical",
                "title":    "Average score below 50%",
                "context":  f"Overall average is {avg:.1f}% across {len(scores)} assessments.",
                "action":   "Request a parent-teacher meeting urgently. "
                            "Ask for a subject-wise breakdown to target the weakest areas first.",
            })
        elif trend == "improving":
            alerts.append({
                "severity": "good",
                "title":    "Performance improving",
                "context":  f"Scores are trending upward — current average {avg:.1f}%.",
                "action":   "Encourage your child to maintain this momentum. "
                            "Acknowledge their effort to reinforce the positive habit.",
            })

    # ── Assignments ───────────────────────────────────────────────────────────
    overdue, due_soon, not_started_soon = [], [], []
    for a in snap["assignments"]:
        due = a["due_date"]
        if isinstance(due, str):
            try:
                due = datetime.fromisoformat(due)
            except Exception:
                continue
        hours_left = (due - now).total_seconds() / 3600
        status = a.get("status", "not_started")
        if hours_left < 0 and status not in ("completed", "under_review"):
            overdue.append(a["title"])
        elif 0 <= hours_left <= 48 and status == "not_started":
            due_soon.append(a["title"])
        elif 0 <= hours_left <= 72 and status == "not_started":
            not_started_soon.append(a["title"])

    if overdue:
        titles = ", ".join(overdue[:3]) + ("…" if len(overdue) > 3 else "")
        alerts.append({
            "severity": "critical",
            "title":    f"{len(overdue)} overdue assignment(s)",
            "context":  f"Not submitted: {titles}",
            "action":   "Talk to your child tonight about completing these immediately. "
                        "Contact the teacher to ask if late submission is still accepted.",
        })
    if due_soon:
        titles = ", ".join(due_soon[:3]) + ("…" if len(due_soon) > 3 else "")
        alerts.append({
            "severity": "warning",
            "title":    f"{len(due_soon)} assignment(s) due within 48 h — not started",
            "context":  f"{titles}",
            "action":   "Sit with your child this evening to start these assignments. "
                        "Even a draft submission is better than none.",
        })
    elif not_started_soon:
        titles = ", ".join(not_started_soon[:2])
        alerts.append({
            "severity": "info",
            "title":    "Upcoming assignments not yet started",
            "context":  f"{titles} — due within 3 days.",
            "action":   "Remind your child to begin these assignments today to avoid last-minute stress.",
        })

    # ── Fee ───────────────────────────────────────────────────────────────────
    if snap["fee_due"] > 0:
        alerts.append({
            "severity": "warning",
            "title":    f"Fee payment due: ₹{snap['fee_due']:,.0f}",
            "context":  "Outstanding balance on the student's fee account.",
            "action":   "Visit the school accounts office or use the online payment portal "
                        "to clear the balance and avoid a late-payment penalty.",
        })

    # ── Nothing bad ───────────────────────────────────────────────────────────
    if not alerts:
        alerts.append({
            "severity": "good",
            "title":    "Everything looks good!",
            "context":  "No attendance, academic, assignment, or fee concerns at this time.",
            "action":   "Keep encouraging your child and stay engaged with their progress.",
        })

    # Sort: critical → warning → info → good
    _order = {"critical": 0, "warning": 1, "info": 2, "good": 3}
    alerts.sort(key=lambda a: _order.get(a["severity"], 9))
    return alerts


# ══════════════════════════════════════════════════════════════════════════════
# UI
# ══════════════════════════════════════════════════════════════════════════════

class ParentPortalUI:
    def __init__(self, parent, parent_user_id):
        self.parent         = parent
        self.parent_user_id = parent_user_id
        self.children       = self._fetch_children()

    def _fetch_children(self):
        try:
            import data_manager as dm
            conn = dm.get_db_connection()
            if not conn:
                return []
            cur = conn.cursor(dictionary=True)
            cur.execute("""
                SELECT s.id, s.name, s.roll_no, c.name AS class_name
                FROM students s
                JOIN classes c ON s.class_id = c.id
                JOIN parent_student_link psl ON s.id = psl.student_id
                WHERE psl.parent_id = %s
            """, (self.parent_user_id,))
            children = cur.fetchall()
            cur.close(); conn.close()
            return children
        except Exception:
            return []

    def create_ui(self):
        main_frame = ctk.CTkFrame(self.parent, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(main_frame, text="👨‍👩‍👧‍👦 Parent Portal",
                     font=ctk.CTkFont(size=24, weight="bold"),
                     text_color="#FFD700").pack(pady=15)

        if not self.children:
            ctk.CTkLabel(main_frame, text="No children linked to this account.",
                         text_color="#AAAAAA").pack(pady=20)
            return

        tab_view = ctk.CTkTabview(main_frame, fg_color="#1E1E2C")
        tab_view.pack(fill="both", expand=True, pady=10)

        for child in self.children:
            tab = tab_view.add(child["name"])
            _ChildDashboard(tab, child)


# ── Per-child dashboard widget ────────────────────────────────────────────────

class _ChildDashboard(ctk.CTkFrame):
    def __init__(self, parent, child: dict):
        super().__init__(parent, fg_color="transparent")
        self.pack(fill="both", expand=True)
        self._child   = child
        self._scroll  = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self._scroll.pack(fill="both", expand=True, padx=10, pady=10)
        self._loading_lbl = ctk.CTkLabel(
            self._scroll, text="Loading…", text_color=_MUTED)
        self._loading_lbl.pack(pady=20)
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        try:
            import data_manager as dm
            snap = dm.fetch_parent_child_snapshot(self._child["id"])
        except Exception:
            snap = {"scores": [], "attendance": {"present": 0, "absent": 0, "total": 0},
                    "assignments": [], "fee_due": 0.0, "recent_trend": None}
        self.after(0, lambda s=snap: self._render(s))

    def _render(self, snap: dict):
        self._loading_lbl.destroy()
        scroll = self._scroll

        # ── Header strip ─────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(scroll, fg_color="#2A2A3C", corner_radius=10)
        hdr.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(hdr,
                     text=f"{self._child['name']}  ·  {self._child['class_name']}  ·  {self._child['roll_no']}",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color="#FFFFFF").pack(anchor="w", padx=15, pady=10)

        # ── Alerts & Actions card ─────────────────────────────────────────────
        alerts = _parent_alerts(snap)
        alert_card = ctk.CTkFrame(scroll, fg_color=_CARD, corner_radius=10,  # noqa
                                  border_width=1, border_color=_BORDER)
        alert_card.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(alert_card, text="🔔  Alerts & Actions",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color="#33FFCC").pack(anchor="w", padx=15, pady=(12, 6))

        for al in alerts:
            icon, colour = _SEV[al["severity"]]
            row = ctk.CTkFrame(alert_card, fg_color="transparent")
            row.pack(fill="x", padx=15, pady=4)

            # Left colour bar
            ctk.CTkFrame(row, width=4, corner_radius=2,
                         fg_color=(colour, colour)).pack(side="left", fill="y", padx=(0, 10))

            body = ctk.CTkFrame(row, fg_color="transparent")
            body.pack(side="left", fill="x", expand=True)

            ctk.CTkLabel(body,
                         text=f"{icon}  {al['title']}",
                         font=ctk.CTkFont(size=12, weight="bold"),
                         text_color=(colour, colour),
                         anchor="w").pack(anchor="w")
            ctk.CTkLabel(body,
                         text=al["context"],
                         font=ctk.CTkFont(size=11),
                         text_color=_MUTED,
                         wraplength=520, justify="left", anchor="w").pack(anchor="w")
            ctk.CTkLabel(body,
                         text=f"→ {al['action']}",
                         font=ctk.CTkFont(size=11),
                         text_color=("#374151", "#D1D5DB"),
                         wraplength=520, justify="left", anchor="w").pack(anchor="w", pady=(2, 6))

        # ── Stats row ─────────────────────────────────────────────────────────
        stats_row = ctk.CTkFrame(scroll, fg_color="transparent")
        stats_row.pack(fill="x", pady=(0, 10))
        stats_row.grid_columnconfigure((0, 1, 2), weight=1)

        scores = snap["scores"]
        avg    = sum(s["score"] for s in scores) / len(scores) if scores else 0
        att    = snap["attendance"]
        att_pct = (att["present"] / att["total"] * 100) if att["total"] else 0

        for col, (label, value, colour) in enumerate([
            ("📊 Avg Score",   f"{avg:.1f}%",
             _GREEN if avg >= 75 else (_AMBER if avg >= 50 else _RED)),
            ("📅 Attendance",  f"{att_pct:.0f}%",
             _GREEN if att_pct >= 85 else (_AMBER if att_pct >= 75 else _RED)),
            ("💰 Fee Due",     f"₹{snap['fee_due']:,.0f}",
             _GREEN if snap["fee_due"] == 0 else _AMBER),
        ]):
            card = ctk.CTkFrame(stats_row, fg_color=_CARD, corner_radius=10,
                                border_width=1, border_color=_BORDER)
            card.grid(row=0, column=col, padx=4, sticky="nsew")
            ctk.CTkLabel(card, text=label,
                         font=ctk.CTkFont(size=11),
                         text_color=_MUTED).pack(pady=(10, 2))
            ctk.CTkLabel(card, text=value,
                         font=ctk.CTkFont(size=20, weight="bold"),
                         text_color=(colour, colour)).pack(pady=(0, 10))

        # ── Recent scores ─────────────────────────────────────────────────────
        if scores:
            sc_card = ctk.CTkFrame(scroll, fg_color=_CARD, corner_radius=10,
                                   border_width=1, border_color=_BORDER)
            sc_card.pack(fill="x", pady=(0, 10))
            ctk.CTkLabel(sc_card, text="📝 Recent Scores",
                         font=ctk.CTkFont(size=13, weight="bold"),
                         text_color="#33FFCC").pack(anchor="w", padx=15, pady=(10, 4))
            for s in scores[:6]:
                r = ctk.CTkFrame(sc_card, fg_color="transparent")
                r.pack(fill="x", padx=15, pady=2)
                pct = s["score"] / (s["max_score"] or 100) * 100
                col = _GREEN if pct >= 75 else (_AMBER if pct >= 50 else _RED)
                date_str = s["exam_date"].strftime("%b %d") if hasattr(s["exam_date"], "strftime") else str(s["exam_date"])[:10]
                ctk.CTkLabel(r, text=f"{s['subject_name']}  ·  {date_str}",
                             font=ctk.CTkFont(size=11), text_color=_MUTED,
                             anchor="w").pack(side="left")
                ctk.CTkLabel(r, text=f"{s['score']:.0f}/{s['max_score'] or 100}",
                             font=ctk.CTkFont(size=12, weight="bold"),
                             text_color=(col, col)).pack(side="right")
            ctk.CTkFrame(sc_card, height=8, fg_color="transparent").pack()

        # ── Assignments ───────────────────────────────────────────────────────
        asgns = snap["assignments"]
        if asgns:
            asgn_card = ctk.CTkFrame(scroll, fg_color=_CARD, corner_radius=10,
                                     border_width=1, border_color=_BORDER)
            asgn_card.pack(fill="x", pady=(0, 10))
            ctk.CTkLabel(asgn_card, text="📋 Assignments (±7 days)",
                         font=ctk.CTkFont(size=13, weight="bold"),
                         text_color="#33FFCC").pack(anchor="w", padx=15, pady=(10, 4))
            _STATUS_COLOUR = {
                "completed":    _GREEN,
                "under_review": _BLUE,
                "drafting":     _AMBER,
                "not_started":  _RED,
            }
            for a in asgns:
                r = ctk.CTkFrame(asgn_card, fg_color="transparent")
                r.pack(fill="x", padx=15, pady=2)
                due = a["due_date"]
                due_str = due.strftime("%b %d") if hasattr(due, "strftime") else str(due)[:10]
                ctk.CTkLabel(r, text=f"{a['title'][:40]}  ·  {a['subject_name']}  ·  Due {due_str}",
                             font=ctk.CTkFont(size=11), text_color=_MUTED,
                             anchor="w").pack(side="left")
                status = a.get("status", "not_started")
                col = _STATUS_COLOUR.get(status, _MUTED[0])
                ctk.CTkLabel(r, text=status.replace("_", " ").title(),
                             font=ctk.CTkFont(size=11, weight="bold"),
                             text_color=(col, col)).pack(side="right")
            ctk.CTkFrame(asgn_card, height=8, fg_color="transparent").pack()
