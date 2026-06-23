"""
attendance.py — AttendanceCalculator widget.
"""
import tkinter as tk
import customtkinter as ctk
from state_manager import state
import utils.state_bridge as _sb
from ..core._base import CARD, BORDER


class AttendanceCalculator(ctk.CTkFrame):
    """
    Attendance Requirement Calculator.

    Two modes (auto-detected from current %):
      BELOW target → "You need to attend x more classes to reach Y%"
      ABOVE target → "You can safely skip x classes and stay above Y%"

    Math:
      Need more:  x = ceil((target*T - A) / (1 - target))
      Can skip:   x = floor((A - target*T) / target)
    """

    _TARGET_PRESETS = [("75%", 0.75), ("80%", 0.80), ("85%", 0.85), ("90%", 0.90)]

    def __init__(self, parent, student_id: int, **kwargs):
        super().__init__(parent, fg_color=CARD, corner_radius=12,
                         border_width=1, border_color=BORDER, **kwargs)
        self._sid    = student_id
        self._alive  = True
        self._A      = 0
        self._T      = 0
        self._target = tk.DoubleVar(value=0.75)

        self._build()
        self._load_attendance()

    def _build(self):
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=14, pady=(12, 4))
        ctk.CTkLabel(hdr, text="📊  Attendance Calculator",
                     font=("Segoe UI Variable", 13, "normal"),
                     text_color=("#18181B", "#FAFAFA")).pack(side="left")
        ctk.CTkButton(hdr, text="↻", width=28, height=28,
                      fg_color="transparent",
                      border_width=1, border_color=BORDER,
                      font=("Segoe UI Variable", 13), corner_radius=14,
                      command=self._load_attendance).pack(side="right")

        ctk.CTkFrame(self, height=1, fg_color=BORDER).pack(fill="x", padx=14)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="x", padx=16, pady=12)
        body.grid_columnconfigure((0, 1), weight=1)

        stats = ctk.CTkFrame(body, fg_color=("#EEF2FB", "#27272A"), corner_radius=10)
        stats.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        stats.grid_columnconfigure((0, 1, 2), weight=1)

        self._lbl_attended = ctk.CTkLabel(
            stats, text="—", font=("Segoe UI Variable", 22, "normal"),
            text_color=("#18181B", "#FAFAFA"))
        self._lbl_attended.grid(row=0, column=0, pady=(10, 2))
        ctk.CTkLabel(stats, text="Attended", font=("Segoe UI Variable", 10),
                     text_color=("#71717A", "#71717A")).grid(row=1, column=0, pady=(0, 10))

        self._lbl_total = ctk.CTkLabel(
            stats, text="—", font=("Segoe UI Variable", 22, "normal"),
            text_color=("#18181B", "#FAFAFA"))
        self._lbl_total.grid(row=0, column=1, pady=(10, 2))
        ctk.CTkLabel(stats, text="Total", font=("Segoe UI Variable", 10),
                     text_color=("#71717A", "#71717A")).grid(row=1, column=1, pady=(0, 10))

        self._lbl_pct = ctk.CTkLabel(
            stats, text="—", font=("Segoe UI Variable", 22, "normal"),
            text_color=("#18181B", "#FAFAFA"))
        self._lbl_pct.grid(row=0, column=2, pady=(10, 2))
        ctk.CTkLabel(stats, text="Current %", font=("Segoe UI Variable", 10),
                     text_color=("#71717A", "#71717A")).grid(row=1, column=2, pady=(0, 10))

        self._progress = ctk.CTkProgressBar(
            body, height=8, corner_radius=4,
            fg_color=("#E2E8F0", "#27272A"), progress_color="#059669")
        self._progress.set(0)
        self._progress.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 12))

        tgt_row = ctk.CTkFrame(body, fg_color="transparent")
        tgt_row.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        ctk.CTkLabel(tgt_row, text="Target:",
                     font=("Segoe UI Variable", 11),
                     text_color=("#52525B", "#A1A1AA")).pack(side="left", padx=(0, 8))

        for label, val in self._TARGET_PRESETS:
            ctk.CTkButton(
                tgt_row, text=label, width=52, height=28, corner_radius=14,
                fg_color=("#EEF2FF", "#1E1B4B"),
                hover_color=("#4F46E5", "#6366F1"),
                text_color=("#4F46E5", "#818CF8"),
                font=("Segoe UI Variable", 11),
                command=lambda v=val: self._set_target(v)
            ).pack(side="left", padx=3)

        self._custom_entry = ctk.CTkEntry(
            tgt_row, width=56, height=28,
            font=("Segoe UI Variable", 11), placeholder_text="e.g. 66")
        self._custom_entry.pack(side="left", padx=(6, 4))
        ctk.CTkButton(tgt_row, text="Set", width=40, height=28, corner_radius=14,
                      fg_color=("#4F46E5", "#6366F1"),
                      hover_color=("#4338CA", "#4F46E5"),
                      font=("Segoe UI Variable", 11),
                      command=self._set_custom_target).pack(side="left")

        self._result_card = ctk.CTkFrame(
            body, fg_color=("#F0FDF4", "#052E16"),
            corner_radius=10, border_width=1,
            border_color=("#6EE7B7", "#065F46"))
        self._result_card.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(4, 0))

        self._result_icon = ctk.CTkLabel(
            self._result_card, text="📊", font=("Segoe UI Variable", 28))
        self._result_icon.pack(side="left", padx=(14, 6), pady=12)

        result_text_col = ctk.CTkFrame(self._result_card, fg_color="transparent")
        result_text_col.pack(side="left", fill="x", expand=True, pady=12)

        self._result_headline = ctk.CTkLabel(
            result_text_col, text="Loading…",
            font=("Segoe UI Variable", 13, "normal"),
            text_color=("#065F46", "#6EE7B7"), anchor="w")
        self._result_headline.pack(anchor="w")

        self._result_sub = ctk.CTkLabel(
            result_text_col, text="",
            font=("Segoe UI Variable", 10),
            text_color=("#52525B", "#A1A1AA"),
            wraplength=420, justify="left", anchor="w")
        self._result_sub.pack(anchor="w")

    def _load_attendance(self):
        import threading
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        key = _sb.dispatch_attendance_counts(self._sid, self.winfo_toplevel())
        state.invalidate(key)
        state.subscribe(key, lambda counts: (
            self.after(0, lambda c=counts: self._update_stats(*(c or (0, 0))))
            if self._alive else None
        ))

    def _update_stats(self, A: int, T: int):
        self._A = A
        self._T = T
        pct = (A / T * 100) if T else 0
        self._lbl_attended.configure(text=str(A))
        self._lbl_total.configure(text=str(T))
        pct_color = ("#059669" if pct >= 75 else "#5E72E4" if pct >= 60 else "#DC2626")
        self._lbl_pct.configure(text=f"{pct:.1f}%", text_color=pct_color)
        self._progress.configure(progress_color=pct_color)
        self._progress.set(min(1.0, pct / 100))
        self._compute()

    def _set_target(self, val: float):
        self._target.set(val)
        self._custom_entry.delete(0, "end")
        self._compute()

    def _set_custom_target(self):
        raw = self._custom_entry.get().strip().rstrip("%")
        try:
            v = float(raw)
            if not (1 <= v <= 100):
                raise ValueError
            self._target.set(v / 100)
            self._compute()
        except ValueError:
            self._result_headline.configure(
                text="Enter a valid percentage (1–100).",
                text_color=("#EF4444", "#F87171"))
            self._result_sub.configure(text="")

    def _compute(self):
        import math
        A, T, target = self._A, self._T, self._target.get()
        tpct = target * 100

        if T == 0:
            self._set_result("📭", "No classes recorded yet.",
                             "Attendance data will appear once classes are logged.",
                             neutral=True)
            return

        current_pct = A / T

        if target >= 1.0:
            if current_pct >= 1.0:
                self._set_result("🏆", "Perfect attendance!",
                                 "You have attended every class. Keep it up!", good=True)
            else:
                self._set_result("⚠️", "You must attend every remaining class.",
                                 "A 100% target means zero absences are allowed.", good=False)
            return

        if current_pct >= target:
            can_skip = math.floor((A - target * T) / target)
            if can_skip <= 0:
                self._set_result("✅", f"You're at {current_pct*100:.1f}% — just above {tpct:.0f}%.",
                                 "Attend all upcoming classes to stay safe.", good=True)
            else:
                self._set_result(
                    "😎",
                    f"You can skip the next {can_skip} class{'es' if can_skip != 1 else ''} "
                    f"and still stay above {tpct:.0f}%.",
                    f"Current: {A}/{T} ({current_pct*100:.1f}%)  ·  "
                    f"After skipping {can_skip}: {A}/{T+can_skip} = {A/(T+can_skip)*100:.1f}%",
                    good=True)
        else:
            need = math.ceil((target * T - A) / (1 - target))
            if need <= 0:
                self._set_result("✅", f"You've just reached {tpct:.0f}%!",
                                 "Keep attending to stay above the threshold.", good=True)
            else:
                new_A, new_T = A + need, T + need
                self._set_result(
                    "📚",
                    f"Attend the next {need} class{'es' if need != 1 else ''} to reach {tpct:.0f}%.",
                    f"Current: {A}/{T} ({current_pct*100:.1f}%)  ·  "
                    f"After attending {need}: {new_A}/{new_T} = {new_A/new_T*100:.1f}%",
                    good=False)

    def _set_result(self, icon: str, headline: str, sub: str,
                    good: bool = True, neutral: bool = False):
        if neutral:
            card_bg, card_bdr = ("#F4F4F5", "#27272A"), ("#E4E4E7", "#3F3F46")
            h_color = ("#52525B", "#A1A1AA")
        elif good:
            card_bg, card_bdr = ("#F0FDF4", "#052E16"), ("#6EE7B7", "#065F46")
            h_color = ("#065F46", "#6EE7B7")
        else:
            card_bg, card_bdr = ("#EEF2FF", "#1E1B4B"), ("#C7D2FE", "#3730A3")
            h_color = ("#3730A3", "#C7D2FE")

        self._result_card.configure(fg_color=card_bg, border_color=card_bdr)
        self._result_icon.configure(text=icon)
        self._result_headline.configure(text=headline, text_color=h_color)
        self._result_sub.configure(text=sub)

    def destroy(self):
        self._alive = False
        super().destroy()
