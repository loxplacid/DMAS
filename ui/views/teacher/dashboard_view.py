"""
views/teacher/dashboard_view.py
Dashboard tab — KPI pulse row + recent class activity table.
"""
from __future__ import annotations
import customtkinter as ctk
from ui.modern_ui_config import ModernFonts, ModernColors

_F = ModernFonts.body()
_CARD_BG   = ModernColors.BG_CARD
_BORDER    = ModernColors.BORDER
_MUTED     = ModernColors.TEXT_MUTED
_PRIMARY   = ModernColors.TEXT_PRIMARY
_INDIGO    = ModernColors.PRIMARY
_INDIGO_H  = ModernColors.PRIMARY_HOVER


def _kpi_card(parent, col: int, icon: str, value: str, label: str,
              accent: str, progress: float | None = None):
    # Glow layer outer frame per glassmorphism feedback
    glow_outer = ctk.CTkFrame(parent, fg_color="transparent")
    glow_outer.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 8, 0))
    
    # Subtle glow border
    card = ctk.CTkFrame(glow_outer, fg_color=_CARD_BG, corner_radius=15,
                        border_width=1, border_color=accent)
    card.pack(fill="both", expand=True, padx=1, pady=1)
    ctk.CTkFrame(card, height=3, fg_color=accent, corner_radius=0).pack(fill="x")
    inner = ctk.CTkFrame(card, fg_color="transparent")
    inner.pack(fill="both", padx=18, pady=14)
    ctk.CTkLabel(inner, text=icon, font=ModernFonts.subheader()).pack(anchor="w")
    ctk.CTkLabel(inner, text=value,
                 font=ModernFonts.header(),
                 text_color=_PRIMARY).pack(anchor="w", pady=(4, 0))
    ctk.CTkLabel(inner, text=label,
                 font=ModernFonts.caption(),
                 text_color=_MUTED).pack(anchor="w")
    if progress is not None:
        bar = ctk.CTkProgressBar(inner, height=5, corner_radius=3,
                                 fg_color=_BORDER, progress_color=accent)
        bar.set(max(0.0, min(1.0, progress)))
        bar.pack(fill="x", pady=(6, 0))


class DashboardView(ctk.CTkFrame):
    def __init__(self, parent, teacher_id: int, teacher_data: dict,
                 callbacks: dict, **kwargs):
        super().__init__(parent, fg_color=("#F4F7FE", "#09090B"), **kwargs)
        self._tid    = teacher_id
        self._data   = teacher_data
        self._cb     = callbacks
        self._loaded = False

    def on_show(self):
        if not self._loaded:
            self._loaded = True
            self.after(0, self._build)

    def _build(self):
        import core.data_manager as dm
        teacher_id = self._tid
        class_id   = self._data.get("class_id")
        class_name = self._data.get("class_name", "—")

        total_students = 0
        att_pct        = 0
        pending_grades = 0
        at_risk        = 0

        try:
            if class_id:
                rows = dm.fetch_students_by_class(class_id) or []
                total_students = len(rows)
        except Exception:
            pass

        try:
            conn = dm.get_db_connection()
            cur  = conn.cursor()
            if class_id:
                cur.execute(
                    "SELECT COUNT(*) FROM attendance a "
                    "JOIN students s ON a.student_id=s.id "
                    "WHERE s.class_id=%s AND a.date=CURDATE() AND a.status='present'",
                    (class_id,))
                present = cur.fetchone()[0]
                cur.execute(
                    "SELECT COUNT(*) FROM attendance a "
                    "JOIN students s ON a.student_id=s.id "
                    "WHERE s.class_id=%s AND a.date=CURDATE()",
                    (class_id,))
                total_today = cur.fetchone()[0]
                att_pct = round(present / total_today * 100) if total_today else 0

                # pending = students in class with no score this term
                cur.execute(
                    "SELECT COUNT(DISTINCT s.id) FROM students s "
                    "LEFT JOIN scores sc ON sc.student_id=s.id "
                    "WHERE s.class_id=%s AND sc.id IS NULL",
                    (class_id,))
                pending_grades = cur.fetchone()[0]

                # at-risk = avg score < 40
                cur.execute(
                    "SELECT COUNT(*) FROM ("
                    "  SELECT s.id, AVG(sc.score) avg "
                    "  FROM students s "
                    "  JOIN scores sc ON sc.student_id=s.id "
                    "  WHERE s.class_id=%s GROUP BY s.id HAVING avg < 40"
                    ") t",
                    (class_id,))
                at_risk = cur.fetchone()[0]
            cur.close(); conn.close()
        except Exception:
            pass

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent",
                                        scrollbar_button_color=_BORDER,
                                        scrollbar_button_hover_color=("#4A5568", "#A1A1AA"))
        from ui.modern_ui_config import Spacing
        scroll.pack(fill="both", expand=True, padx=Spacing.PAGE, pady=Spacing.PAGE)

        # ── Section title ─────────────────────────────────────────────────────
        ctk.CTkLabel(scroll, text=f"Dashboard  ·  {class_name}",
                     font=ModernFonts.header(),
                     text_color=_PRIMARY).pack(anchor="w", pady=(0, 16))

        # ── KPI row ───────────────────────────────────────────────────────────
        kpi_row = ctk.CTkFrame(scroll, fg_color="transparent")
        kpi_row.pack(fill="x", pady=(0, Spacing.SECTION))
        kpi_row.grid_columnconfigure((0, 1, 2, 3), weight=1)

        att_color = "#059669" if att_pct >= 90 else ("#D97706" if att_pct >= 75 else "#DC2626")
        _kpi_card(kpi_row, 0, "🎓", str(total_students), "Total Students",  _INDIGO[0])
        _kpi_card(kpi_row, 1, "📅", f"{att_pct}%",       "Attendance Today", att_color,
                  progress=att_pct / 100)
        _kpi_card(kpi_row, 2, "📝", str(pending_grades), "Pending Grades",   "#D97706")
        _kpi_card(kpi_row, 3, "⚠️", str(at_risk),        "At-Risk Students", "#DC2626")

        # ── Recent students table ─────────────────────────────────────────────
        ctk.CTkLabel(scroll, text="Class Overview",
                     font=ModernFonts.subheader(),
                     text_color=_PRIMARY).pack(anchor="w", pady=(0, 8))

        try:
            students = dm.fetch_students_by_class(class_id) if class_id else []
        except Exception:
            students = []

        if not students:
            ctk.CTkLabel(scroll, text="No students in assigned class.",
                         text_color=_MUTED).pack(pady=20)
            return

        # Header row
        hdr = ctk.CTkFrame(scroll, fg_color=_INDIGO, corner_radius=8)
        hdr.pack(fill="x", pady=(0, Spacing.S))
        for col_txt, w in [("Roll No", 120), ("Name", 0), ("Avg Score", 100)]:
            ctk.CTkLabel(hdr, text=col_txt, width=w, anchor="w",
                         font=ModernFonts.nav(),
                         text_color="white").pack(side="left", padx=12, pady=8)

        for i, s in enumerate(students[:20]):
            bg = _CARD_BG if i % 2 == 0 else ("#EEF2FB", "#27272A")
            row = ctk.CTkFrame(scroll, fg_color=bg, corner_radius=6)
            row.pack(fill="x", pady=Spacing.S)

            # fetch avg score for this class only
            avg = "—"
            try:
                scores = dm.fetch_scores_by_student(s["id"])
                if scores:
                    avg = f"{sum(r['score'] for r in scores) / len(scores):.1f}%"
            except Exception:
                pass

            ctk.CTkLabel(row, text=s.get("roll_no", ""), width=120, anchor="w",
                         font=_F, text_color=_MUTED).pack(side="left", padx=12, pady=8)
            ctk.CTkLabel(row, text=s.get("name", ""), anchor="w",
                         font=_F, text_color=_PRIMARY).pack(side="left", padx=4, fill="x", expand=True)
            score_color = ModernColors.STATUS_ACTIVE if avg != "—" and float(avg[:-1]) >= 40 else ModernColors.STATUS_DANGER
            ctk.CTkLabel(row, text=avg, width=100, anchor="e",
                         font=_F, text_color=score_color).pack(side="right", padx=12)
