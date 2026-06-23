"""
adaptive_layout.py
LayoutManager — classifies a student as 'struggling', 'average', or 'high_performer'
using student_success.compute_success_score(), then shows/hides dashboard widgets
accordingly.

Usage (inside show_student_dashboard):
    lm = LayoutManager(student_id, body_frame)
    lm.register("radar",    radar_widget,    show_for=["average", "high_performer"])
    lm.register("priority", priority_widget, show_for=["struggling"])
    lm.apply()
"""
from __future__ import annotations
import customtkinter as ctk

_CARD   = ("#FFFFFF", "#161616")
_BG     = ("#FAFAFA", "#0A0A0A")
_BORDER = ("#E4E4E7", "#2D2D2D")


def _resolve(color):
    if isinstance(color, tuple):
        return color[0] if ctk.get_appearance_mode() == "Light" else color[1]
    return color


def classify_student(student_id: int) -> str:
    """
    Returns 'struggling' | 'average' | 'high_performer'
    based on the weighted success score.
    """
    try:
        from student_success import compute_success_score
        result = compute_success_score(student_id)
        if "error" in result:
            return "average"
        score = result.get("success_score", 50)
        if score < 45:
            return "struggling"
        if score >= 75:
            return "high_performer"
        return "average"
    except Exception:
        return "average"


class LayoutManager:
    """
    Manages conditional widget visibility based on student classification.

    register(key, widget, show_for)
        key      — unique string identifier
        widget   — any CTk widget
        show_for — list of statuses that should see this widget
                   e.g. ["struggling"] or ["average", "high_performer"]

    apply()  — hides/shows widgets based on current classification.
    reclassify() — re-runs classification and re-applies (call after score update).
    """

    def __init__(self, student_id: int, parent: ctk.CTkFrame):
        self._sid    = student_id
        self._parent = parent
        self._registry: dict[str, tuple] = {}   # key → (widget, show_for)
        self._status = "average"

    def register(self, key: str, widget, show_for: list[str]):
        self._registry[key] = (widget, show_for)

    def apply(self):
        import threading
        threading.Thread(target=self._classify_and_apply, daemon=True).start()

    def reclassify(self):
        self.apply()

    def _classify_and_apply(self):
        status = classify_student(self._sid)
        self._status = status
        try:
            self._parent.after(0, lambda: self._toggle(status))
        except Exception:
            pass

    def _toggle(self, status: str):
        for key, (widget, show_for) in self._registry.items():
            try:
                if status in show_for:
                    # Restore — use pack if widget was packed, grid otherwise
                    info = widget.pack_info() if hasattr(widget, "_pack_info_cache") else None
                    try:
                        widget.pack_configure()   # re-show if pack-managed
                    except Exception:
                        try:
                            widget.grid_configure()
                        except Exception:
                            pass
                else:
                    try:
                        widget.pack_forget()
                    except Exception:
                        try:
                            widget.grid_remove()
                        except Exception:
                            pass
            except Exception:
                pass


# ── Struggling View: Priority Tasks Card ──────────────────────────────────────

class PriorityTasksCard(ctk.CTkFrame):
    """
    Shown only for 'struggling' students.
    Displays top 3 subjects with lowest scores + encouraging AI tip.
    """

    def __init__(self, parent, student_id: int, **kwargs):
        super().__init__(parent, fg_color=("#FEF2F2", "#2D0A0A"),
                         corner_radius=14, border_width=2,
                         border_color="#EF4444", **kwargs)
        self._sid   = student_id
        self._alive = True

        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=14, pady=(12, 4))
        ctk.CTkLabel(hdr, text="🎯  Priority Focus Areas",
                     font=("Segoe UI Variable", 13, "normal"),
                     text_color=("#EF4444", "#FCA5A5")).pack(side="left")

        ctk.CTkFrame(self, height=1, fg_color=("#FECACA", "#7F1D1D")).pack(fill="x", padx=14)

        self._body = ctk.CTkFrame(self, fg_color="transparent")
        self._body.pack(fill="both", expand=True, padx=14, pady=10)

        self._load()

    def _load(self):
        import threading
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        rows = []
        try:
            import data_manager as dm
            conn = dm.get_db_connection()
            if conn:
                cur = conn.cursor(dictionary=True)
                cur.execute("""
                    SELECT sub.subject_name, AVG(sc.score) AS avg
                    FROM scores sc
                    JOIN subjects sub ON sc.subject_id = sub.subject_id
                    WHERE sc.student_id = %s
                    GROUP BY sc.subject_id
                    ORDER BY avg ASC
                    LIMIT 3
                """, (self._sid,))
                rows = cur.fetchall()
                cur.close(); conn.close()
        except Exception:
            pass
        if self._alive:
            self.after(0, lambda: self._render(rows))

    def _render(self, rows: list):
        for w in self._body.winfo_children():
            w.destroy()

        if not rows:
            ctk.CTkLabel(self._body,
                         text="Complete some assessments to see your focus areas.",
                         font=("Segoe UI Variable", 11),
                         text_color=("#71717A", "#A1A1AA")).pack(pady=10)
            return

        for r in rows:
            avg  = float(r["avg"] or 0)
            gap  = max(0, 60 - avg)   # gap to Grade B
            row  = ctk.CTkFrame(self._body, fg_color="transparent")
            row.pack(fill="x", pady=4)

            ctk.CTkLabel(row, text=r["subject_name"],
                         font=("Segoe UI Variable", 12, "normal"),
                         text_color=("#18181B", "#FAFAFA"),
                         anchor="w", width=140).pack(side="left")

            bar = ctk.CTkProgressBar(row, width=160, height=8,
                                     fg_color=("#E4E4E7", "#27272A"),
                                     progress_color="#EF4444" if avg < 40 else "#F59E0B")
            bar.set(avg / 100)
            bar.pack(side="left", padx=8)

            ctk.CTkLabel(row, text=f"{avg:.0f}%",
                         font=("Segoe UI Variable", 11),
                         text_color=("#EF4444", "#FCA5A5")).pack(side="left")

            if gap > 0:
                ctk.CTkLabel(row,
                             text=f"  ↑ {gap:.0f}% to Grade B",
                             font=("Segoe UI Variable", 10),
                             text_color=("#F59E0B", "#FCD34D")).pack(side="left")

        # Encouraging tip
        if rows:
            worst = rows[0]
            avg   = float(worst["avg"] or 0)
            gap   = max(0, 60 - avg)
            tip   = (f"You're only {gap:.0f}% away from a Grade B in "
                     f"{worst['subject_name']}! A 10-minute session today can make a difference.")
            ctk.CTkLabel(self._body, text=f"💡 {tip}",
                         font=("Segoe UI Variable", 11),
                         text_color=("#92400E", "#FCD34D"),
                         wraplength=460, justify="left",
                         anchor="w").pack(fill="x", pady=(8, 4))

    def destroy(self):
        self._alive = False
        super().destroy()


# ── High Performer View: Peer Benchmark Card ──────────────────────────────────

class PeerBenchmarkCard(ctk.CTkFrame):
    """
    Shown only for 'high_performer' students.
    Compares student avg vs class avg and shows competitive resources.
    """

    def __init__(self, parent, student_id: int, **kwargs):
        super().__init__(parent, fg_color=("#F0FDF4", "#052E16"),
                         corner_radius=14, border_width=2,
                         border_color="#10B981", **kwargs)
        self._sid   = student_id
        self._alive = True

        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=14, pady=(12, 4))
        ctk.CTkLabel(hdr, text="🏆  Peer Benchmarks",
                     font=("Segoe UI Variable", 13, "normal"),
                     text_color=("#10B981", "#34D399")).pack(side="left")

        ctk.CTkFrame(self, height=1, fg_color=("#BBF7D0", "#14532D")).pack(fill="x", padx=14)

        self._body = ctk.CTkFrame(self, fg_color="transparent")
        self._body.pack(fill="both", expand=True, padx=14, pady=10)

        self._load()

    def _load(self):
        import threading
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        data = {}
        try:
            import data_manager as dm
            conn = dm.get_db_connection()
            if conn:
                cur = conn.cursor(dictionary=True)
                # Student avg
                cur.execute("SELECT AVG(score) AS avg FROM scores WHERE student_id=%s",
                            (self._sid,))
                row = cur.fetchone()
                data["my_avg"] = float(row["avg"] or 0) if row else 0

                # Class avg
                cur.execute("""
                    SELECT AVG(sc.score) AS avg
                    FROM scores sc
                    JOIN students s ON sc.student_id = s.id
                    WHERE s.class_id = (SELECT class_id FROM students WHERE id=%s)
                """, (self._sid,))
                row = cur.fetchone()
                data["class_avg"] = float(row["avg"] or 0) if row else 0

                # Rank
                cur.execute("""
                    SELECT COUNT(*) + 1 AS rank
                    FROM (
                        SELECT student_id, AVG(score) AS avg
                        FROM scores
                        GROUP BY student_id
                        HAVING avg > (SELECT AVG(score) FROM scores WHERE student_id=%s)
                    ) t
                """, (self._sid,))
                row = cur.fetchone()
                data["rank"] = row["rank"] if row else "—"

                cur.close(); conn.close()
        except Exception:
            pass
        if self._alive:
            self.after(0, lambda: self._render(data))

    def _render(self, data: dict):
        for w in self._body.winfo_children():
            w.destroy()

        stats_row = ctk.CTkFrame(self._body, fg_color="transparent")
        stats_row.pack(fill="x", pady=4)

        for label, val, color in [
            ("My Average",    f"{data.get('my_avg', 0):.1f}%",    "#10B981"),
            ("Class Average", f"{data.get('class_avg', 0):.1f}%", "#60A5FA"),
            ("Class Rank",    f"#{data.get('rank', '—')}",         "#F59E0B"),
        ]:
            card = ctk.CTkFrame(stats_row, fg_color=("#FFFFFF", "#18181B"),
                                corner_radius=10, border_width=1,
                                border_color=_BORDER)
            card.pack(side="left", expand=True, fill="both", padx=4)
            ctk.CTkLabel(card, text=label,
                         font=("Segoe UI Variable", 10),
                         text_color=("#9CA3AF", "#52525B")).pack(pady=(8, 2))
            ctk.CTkLabel(card, text=val,
                         font=("Segoe UI Variable", 16, "normal"),
                         text_color=color).pack(pady=(0, 8))

        # Competitive resources link
        ctk.CTkLabel(self._body,
                     text="🚀  You're performing above average! Explore advanced resources:",
                     font=("Segoe UI Variable", 11),
                     text_color=("#065F46", "#34D399"),
                     anchor="w").pack(fill="x", pady=(10, 4))

        ctk.CTkButton(self._body, text="📚 Open Resource Vault →",
                      height=32, corner_radius=16,
                      fg_color=("#10B981", "#059669"),
                      hover_color=("#059669", "#047857"),
                      font=("Segoe UI Variable", 11),
                      command=self._open_vault).pack(anchor="w")

    def _open_vault(self):
        try:
            from enhancements import ResourceVaultPanel
            ResourceVaultPanel(self.winfo_toplevel(),
                               mode="student", student_id=self._sid)
        except Exception:
            pass

    def destroy(self):
        self._alive = False
        super().destroy()
