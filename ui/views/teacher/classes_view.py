"""
views/teacher/classes_view.py
My Classes tab — class list + inline student roster (no new window).
"""
from __future__ import annotations
import customtkinter as ctk

_F       = ("Segoe UI Variable", 13)
_CARD_BG = ("#FFFFFF", "#18181B")
_BORDER  = ("#E2E8F0", "#27272A")
_MUTED   = ("#718096", "#718096")
_PRIMARY = ("#1A202C", "#FAFAFA")
_HOVER   = ("#EEF2FB", "#27272A")
_INDIGO  = ("#4318FF", "#6366F1")


class ClassesView(ctk.CTkFrame):
    def __init__(self, parent, teacher_id: int, teacher_data: dict, **kwargs):
        super().__init__(parent, fg_color=("#F4F7FE", "#09090B"), **kwargs)
        self._tid    = teacher_id
        self._data   = teacher_data
        self._loaded = False

    def on_show(self):
        if not self._loaded:
            self._loaded = True
            self.after(0, self._build)

    def _build(self):
        import core.data_manager as dm

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(scroll, text="My Classes",
                     font=("Segoe UI Variable", 20, "bold"),
                     text_color=_PRIMARY).pack(anchor="w", pady=(0, 16))

        try:
            classes = dm.fetch_teacher_assigned_classes(self._tid) or []
        except Exception:
            classes = []

        if not classes:
            ctk.CTkLabel(scroll, text="No classes assigned.",
                         text_color=_MUTED).pack(pady=40)
            return

        for cls in classes:
            self._class_card(scroll, cls, dm)

    def _class_card(self, parent, cls: dict, dm):
        cid   = cls.get("id") or cls.get("class_id")
        cname = cls.get("name") or cls.get("class_name", "Unknown")

        card = ctk.CTkFrame(parent, fg_color=_CARD_BG, corner_radius=15,
                            border_width=1, border_color=_BORDER)
        card.pack(fill="x", pady=8)

        # ── Card header ───────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(card, fg_color="transparent")
        hdr.pack(fill="x", padx=16, pady=(12, 4))

        ctk.CTkLabel(hdr, text=f"🏫  {cname}",
                     font=("Segoe UI Variable", 15, "bold"),
                     text_color=_PRIMARY).pack(side="left")

        # toggle button
        roster_frame = ctk.CTkFrame(card, fg_color="transparent")
        toggle_btn = ctk.CTkButton(
            hdr, text="▶  View Roster", width=120, height=30,
            fg_color="transparent", border_width=1, border_color=_BORDER,
            hover_color=_HOVER, text_color=_MUTED,
            font=("Segoe UI Variable", 12), corner_radius=15,
            command=lambda rf=roster_frame, tb=None, c=cid, n=cname: self._toggle(rf, tb, c, n, dm)
        )
        toggle_btn.pack(side="right")
        # patch reference so toggle can update button text
        toggle_btn.configure(command=lambda rf=roster_frame, tb=toggle_btn, c=cid, n=cname:
                             self._toggle(rf, tb, c, n, dm))

        roster_frame.pack(fill="x", padx=16, pady=(0, 12))
        roster_frame._open = False  # type: ignore[attr-defined]

    def _toggle(self, roster_frame, toggle_btn, class_id, class_name, dm):
        if roster_frame._open:  # type: ignore[attr-defined]
            for w in roster_frame.winfo_children():
                w.destroy()
            roster_frame._open = False  # type: ignore[attr-defined]
            if toggle_btn:
                toggle_btn.configure(text="▶  View Roster")
            return

        roster_frame._open = True  # type: ignore[attr-defined]
        if toggle_btn:
            toggle_btn.configure(text="▼  Hide Roster")

        try:
            students = dm.fetch_students_by_class(class_id) or []
        except Exception:
            students = []

        if not students:
            ctk.CTkLabel(roster_frame, text="No students enrolled.",
                         text_color=_MUTED).pack(pady=8)
            return

        # Header
        hdr = ctk.CTkFrame(roster_frame, fg_color=_INDIGO, corner_radius=6)
        hdr.pack(fill="x", pady=(4, 2))
        for txt, w in [("Roll No", 120), ("Name", 0), ("Avg", 80)]:
            ctk.CTkLabel(hdr, text=txt, width=w, anchor="w",
                         font=("Segoe UI Variable", 11, "normal"),
                         text_color="white").pack(side="left", padx=10, pady=6)

        for i, s in enumerate(students):
            bg = _CARD_BG if i % 2 == 0 else ("#EEF2FB", "#27272A")
            row = ctk.CTkFrame(roster_frame, fg_color=bg, corner_radius=4)
            row.pack(fill="x", pady=1)

            avg = "—"
            try:
                sc = dm.fetch_scores_by_student(s["id"])
                if sc:
                    avg = f"{sum(r['score'] for r in sc)/len(sc):.0f}%"
            except Exception:
                pass

            ctk.CTkLabel(row, text=s.get("roll_no", ""), width=120, anchor="w",
                         font=_F, text_color=_MUTED).pack(side="left", padx=10, pady=6)
            ctk.CTkLabel(row, text=s.get("name", ""), anchor="w",
                         font=_F, text_color=_PRIMARY).pack(side="left", padx=4, fill="x", expand=True)
            ctk.CTkLabel(row, text=avg, width=80, anchor="e",
                         font=_F, text_color=_MUTED).pack(side="right", padx=10)
