"""
views/teacher/attendance_view.py
Attendance tab — mark today's attendance inline + view history.
"""
from __future__ import annotations
import datetime
import customtkinter as ctk
import tkinter as tk

_F       = ("Segoe UI Variable", 13)
_CARD_BG = ("#FFFFFF", "#18181B")
_BORDER  = ("#E2E8F0", "#27272A")
_MUTED   = ("#718096", "#718096")
_PRIMARY = ("#1A202C", "#FAFAFA")
_INDIGO  = ("#4318FF", "#6366F1")


class AttendanceView(ctk.CTkFrame):
    def __init__(self, parent, teacher_id: int, teacher_data: dict, **kwargs):
        super().__init__(parent, fg_color=("#F4F7FE", "#09090B"), **kwargs)
        self._tid    = teacher_id
        self._data   = teacher_data
        self._vars:  dict[int, tk.StringVar] = {}
        self._loaded = False

    def on_show(self):
        if not self._loaded:
            self._loaded = True
            self.after(0, self._build)

    def _build(self):
        import core.data_manager as dm

        class_id   = self._data.get("class_id")
        class_name = self._data.get("class_name", "—")

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent",
                                        scrollbar_button_color=_BORDER)
        scroll.pack(fill="both", expand=True, padx=24, pady=24)

        ctk.CTkLabel(scroll, text="Attendance",
                     font=("Segoe UI Variable", 20, "bold"),
                     text_color=_PRIMARY).pack(anchor="w", pady=(0, 4))
        ctk.CTkLabel(scroll, text=f"{class_name}  ·  {datetime.date.today().strftime('%d %b %Y')}",
                     font=("Segoe UI Variable", 12), text_color=_MUTED).pack(anchor="w", pady=(0, 16))

        if not class_id:
            ctk.CTkLabel(scroll, text="No class assigned.", text_color=_MUTED).pack(pady=40)
            return

        try:
            students = dm.fetch_students_by_class(class_id) or []
        except Exception:
            students = []

        if not students:
            ctk.CTkLabel(scroll, text="No students in class.", text_color=_MUTED).pack(pady=40)
            return

        # ── Mark attendance ───────────────────────────────────────────────────
        mark_card = ctk.CTkFrame(scroll, fg_color=_CARD_BG, corner_radius=15,
                                 border_width=1, border_color=_BORDER)
        mark_card.pack(fill="x", pady=(0, 16))

        ctk.CTkLabel(mark_card, text="Mark Today's Attendance",
                     font=("Segoe UI Variable", 14, "bold"),
                     text_color=_PRIMARY).pack(anchor="w", padx=16, pady=(12, 8))

        hdr = ctk.CTkFrame(mark_card, fg_color=_INDIGO, corner_radius=6)
        hdr.pack(fill="x", padx=16, pady=(0, 4))
        for txt, w in [("Roll No", 110), ("Name", 0), ("Status", 200)]:
            ctk.CTkLabel(hdr, text=txt, width=w, anchor="w",
                         font=("Segoe UI Variable", 11, "normal"),
                         text_color="white").pack(side="left", padx=10, pady=6)

        self._vars.clear()
        for i, s in enumerate(students):
            bg = _CARD_BG if i % 2 == 0 else ("#EEF2FB", "#27272A")
            row = ctk.CTkFrame(mark_card, fg_color=bg, corner_radius=4)
            row.pack(fill="x", padx=16, pady=1)

            var = tk.StringVar(value="present")
            self._vars[s["id"]] = var

            ctk.CTkLabel(row, text=s.get("roll_no", ""), width=110, anchor="w",
                         font=_F, text_color=_MUTED).pack(side="left", padx=10, pady=8)
            ctk.CTkLabel(row, text=s.get("name", ""), anchor="w",
                         font=_F, text_color=_PRIMARY).pack(side="left", padx=4, fill="x", expand=True)

            btn_row = ctk.CTkFrame(row, fg_color="transparent")
            btn_row.pack(side="right", padx=10)
            for val, color in [("present", "#10B981"), ("absent", "#EF4444"), ("late", "#F59E0B")]:
                ctk.CTkRadioButton(btn_row, text=val.capitalize(),
                                   variable=var, value=val,
                                   fg_color=color, hover_color=color,
                                   font=("Segoe UI Variable", 11)).pack(side="left", padx=6)

        def _save():
            today = datetime.date.today()
            saved = 0
            try:
                conn = dm.get_db_connection()
                cur  = conn.cursor()
                for sid, var in self._vars.items():
                    cur.execute(
                        "INSERT INTO attendance (student_id, date, status) VALUES (%s,%s,%s) "
                        "ON DUPLICATE KEY UPDATE status=%s",
                        (sid, today, var.get(), var.get()))
                    saved += 1
                conn.commit(); cur.close(); conn.close()
                status_lbl.configure(text=f"✅  Saved {saved} records for {today}",
                                     text_color=("#059669", "#34D399"))
            except Exception as e:
                status_lbl.configure(text=f"❌  {e}", text_color=("#DC2626", "#EF4444"))

        btn_row2 = ctk.CTkFrame(mark_card, fg_color="transparent")
        btn_row2.pack(fill="x", padx=16, pady=12)
        ctk.CTkButton(btn_row2, text="💾  Save Attendance", command=_save,
                      fg_color=("#059669", "#10B981"), hover_color=("#047857", "#059669"),
                      corner_radius=20, height=38,
                      font=("Segoe UI Variable", 13)).pack(side="left")
        status_lbl = ctk.CTkLabel(btn_row2, text="", font=("Segoe UI Variable", 12))
        status_lbl.pack(side="left", padx=16)

        # ── History summary ───────────────────────────────────────────────────
        ctk.CTkLabel(scroll, text="Attendance Summary (Last 7 Days)",
                     font=("Segoe UI Variable", 14, "bold"),
                     text_color=_PRIMARY).pack(anchor="w", pady=(8, 8))

        try:
            conn2 = dm.get_db_connection()
            cur2  = conn2.cursor()
            cur2.execute(
                "SELECT a.date, "
                "SUM(a.status='present') AS p, "
                "SUM(a.status='absent')  AS ab, "
                "COUNT(*) AS total "
                "FROM attendance a JOIN students s ON a.student_id=s.id "
                "WHERE s.class_id=%s AND a.date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY) "
                "GROUP BY a.date ORDER BY a.date DESC",
                (class_id,))
            rows = cur2.fetchall()
            cur2.close(); conn2.close()
        except Exception:
            rows = []

        if not rows:
            ctk.CTkLabel(scroll, text="No attendance records yet.",
                         text_color=_MUTED).pack(pady=12)
            return

        for date, present, absent, total in rows:
            pct = round(present / total * 100) if total else 0
            color = "#059669" if pct >= 90 else ("#D97706" if pct >= 75 else "#DC2626")
            row_f = ctk.CTkFrame(scroll, fg_color=_CARD_BG, corner_radius=8,
                                 border_width=1, border_color=_BORDER)
            row_f.pack(fill="x", pady=3)
            ctk.CTkLabel(row_f, text=str(date), width=110, anchor="w",
                         font=_F, text_color=_MUTED).pack(side="left", padx=14, pady=8)
            ctk.CTkLabel(row_f, text=f"{present}/{total} present",
                         font=_F, text_color=_PRIMARY).pack(side="left", padx=4)
            ctk.CTkLabel(row_f, text=f"{pct}%",
                         font=("Segoe UI Variable", 13, "normal"),
                         text_color=color).pack(side="right", padx=14)
            bar = ctk.CTkProgressBar(row_f, height=4, width=120, corner_radius=2,
                                     fg_color=_BORDER, progress_color=color)
            bar.set(pct / 100)
            bar.pack(side="right", padx=8)
