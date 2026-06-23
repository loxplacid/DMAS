"""
study_planner.py  –  Study OS widgets for the student dashboard.
  • MistakeLogPanel  – log / resolve / delete mistakes per subject
  • DeepWorkTimer    – Pomodoro-style countdown; broadcasts deep_work_active via state_manager
"""
from __future__ import annotations
import threading
import customtkinter as ctk
from state_manager import state

# ── helpers ───────────────────────────────────────────────────────────────────
_CARD = dict(fg_color=("white", "#18181B"), corner_radius=14,
             border_width=1, border_color=("#E4E4E7", "#27272A"))
_LBL  = dict(text_color=("#09090B", "#FAFAFA"))
_SUB  = dict(text_color=("#6B7280", "#A1A1AA"))
_BTN  = dict(height=32, corner_radius=8, font=("Segoe UI Variable", 12))


# ══════════════════════════════════════════════════════════════════════════════
class MistakeLogPanel(ctk.CTkFrame):
    """Card showing open mistakes + inline form to log new ones."""

    def __init__(self, master, student_id: int, **kw):
        super().__init__(master, **_CARD, **kw)
        self._sid   = student_id
        self._alive = True
        self._subjects: list[dict] = []
        self._rows:     list[dict] = []

        self.grid_columnconfigure(0, weight=1)

        # ── header ────────────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 4))
        hdr.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(hdr, text="📝  Mistake Tracker",
                     font=("Segoe UI Variable", 15, "bold"), **_LBL
                     ).grid(row=0, column=0, sticky="w")
        ctk.CTkButton(hdr, text="+ Log Mistake", width=110,
                      fg_color=("#4F46E5", "#6366F1"),
                      hover_color=("#4338CA", "#4F46E5"),
                      text_color="white", **_BTN,
                      command=self._open_form).grid(row=0, column=1)

        # ── log form (hidden by default) ──────────────────────────────────────
        self._form = ctk.CTkFrame(self, fg_color=("#F8FAFC", "#1C1C1E"),
                                  corner_radius=10)
        # not gridded until _open_form()

        self._subj_var  = ctk.StringVar(value="")
        self._topic_var = ctk.StringVar(value="")
        self._type_var  = ctk.StringVar(value="Conceptual")
        self._sol_var   = ctk.StringVar(value="")

        form_inner = ctk.CTkFrame(self._form, fg_color="transparent")
        form_inner.pack(fill="x", padx=12, pady=10)
        form_inner.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(form_inner, text="Subject", **_SUB,
                     font=("Segoe UI Variable", 11)
                     ).grid(row=0, column=0, sticky="w")
        self._subj_menu = ctk.CTkOptionMenu(form_inner, variable=self._subj_var,
                                            values=["Loading…"], width=180,
                                            font=("Segoe UI Variable", 12))
        self._subj_menu.grid(row=1, column=0, sticky="ew", padx=(0, 6), pady=(2, 8))

        ctk.CTkLabel(form_inner, text="Error Type", **_SUB,
                     font=("Segoe UI Variable", 11)
                     ).grid(row=0, column=1, sticky="w")
        ctk.CTkOptionMenu(form_inner, variable=self._type_var,
                          values=["Conceptual", "Calculation", "Silly"],
                          width=160, font=("Segoe UI Variable", 12)
                          ).grid(row=1, column=1, sticky="ew", padx=(6, 0), pady=(2, 8))

        ctk.CTkLabel(form_inner, text="Topic", **_SUB,
                     font=("Segoe UI Variable", 11)
                     ).grid(row=2, column=0, columnspan=2, sticky="w")
        ctk.CTkEntry(form_inner, textvariable=self._topic_var,
                     placeholder_text="e.g. Integration by parts",
                     font=("Segoe UI Variable", 12)
                     ).grid(row=3, column=0, columnspan=2, sticky="ew", pady=(2, 8))

        ctk.CTkLabel(form_inner, text="Correct Solution / Note", **_SUB,
                     font=("Segoe UI Variable", 11)
                     ).grid(row=4, column=0, columnspan=2, sticky="w")
        ctk.CTkEntry(form_inner, textvariable=self._sol_var,
                     placeholder_text="Write the correct approach…",
                     font=("Segoe UI Variable", 12)
                     ).grid(row=5, column=0, columnspan=2, sticky="ew", pady=(2, 8))

        btn_row = ctk.CTkFrame(form_inner, fg_color="transparent")
        btn_row.grid(row=6, column=0, columnspan=2, sticky="e")
        ctk.CTkButton(btn_row, text="Cancel", width=80,
                      fg_color="transparent", border_width=1,
                      border_color=("#E4E4E7", "#3F3F46"),
                      text_color=("#52525B", "#A1A1AA"), **_BTN,
                      command=self._close_form).pack(side="left", padx=(0, 6))
        ctk.CTkButton(btn_row, text="Save", width=80,
                      fg_color=("#10B981", "#059669"),
                      hover_color=("#059669", "#047857"),
                      text_color="white", **_BTN,
                      command=self._save_mistake).pack(side="left")

        # ── list area ─────────────────────────────────────────────────────────
        self._list_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._list_frame.grid(row=2, column=0, sticky="ew", padx=16, pady=(4, 14))
        self._list_frame.grid_columnconfigure(0, weight=1)

        self._status_lbl = ctk.CTkLabel(self._list_frame,
                                        text="Loading…", **_SUB,
                                        font=("Segoe UI Variable", 12))
        self._status_lbl.grid(row=0, column=0)

        self._load_data()

    # ── data loading ──────────────────────────────────────────────────────────
    def _load_data(self):
        def _fetch():
            try:
                import mistake_log as ml
                subjects = ml.get_subjects_for_student(self._sid)
                rows     = ml.get_mistakes(self._sid, resolved=False)
            except Exception:
                subjects, rows = [], []
            if self._alive:
                self.after(0, lambda: self._render(subjects, rows))
        threading.Thread(target=_fetch, daemon=True).start()

    def _render(self, subjects: list[dict], rows: list[dict]):
        if not self._alive:
            return
        self._subjects = subjects
        self._rows     = rows

        # update subject dropdown
        names = [s["subject_name"] for s in subjects] or ["No subjects"]
        self._subj_menu.configure(values=names)
        if names:
            self._subj_var.set(names[0])

        # clear list
        for w in self._list_frame.winfo_children():
            w.destroy()

        if not rows:
            ctk.CTkLabel(self._list_frame,
                         text="✅  No open mistakes — great work!",
                         **_SUB, font=("Segoe UI Variable", 12)
                         ).grid(row=0, column=0, pady=8)
            return

        for idx, r in enumerate(rows):
            self._render_row(idx, r)

    def _render_row(self, idx: int, r: dict):
        row_frame = ctk.CTkFrame(self._list_frame,
                                 fg_color=("#F1F5F9", "#1E1E2E"),
                                 corner_radius=8)
        row_frame.grid(row=idx, column=0, sticky="ew", pady=3)
        row_frame.grid_columnconfigure(0, weight=1)

        _type_colors = {
            "Conceptual": ("#4F46E5", "#818CF8"),
            "Calculation": ("#D97706", "#FCD34D"),
            "Silly":       ("#DC2626", "#F87171"),
        }
        tc = _type_colors.get(r.get("error_type", "Conceptual"), ("#4F46E5", "#818CF8"))

        info = ctk.CTkFrame(row_frame, fg_color="transparent")
        info.grid(row=0, column=0, sticky="ew", padx=10, pady=6)
        info.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(info,
                     text=f"{r.get('subject_name','?')}  ·  {r.get('topic','')}",
                     font=("Segoe UI Variable", 12, "bold"), **_LBL
                     ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(info,
                     text=r.get("error_type", ""),
                     font=("Segoe UI Variable", 11),
                     text_color=tc
                     ).grid(row=1, column=0, sticky="w")
        if r.get("correct_solution"):
            ctk.CTkLabel(info,
                         text=r["correct_solution"],
                         font=("Segoe UI Variable", 11), **_SUB,
                         wraplength=500, justify="left", anchor="w"
                         ).grid(row=2, column=0, sticky="w")

        acts = ctk.CTkFrame(row_frame, fg_color="transparent")
        acts.grid(row=0, column=1, padx=(0, 8))
        mid = r["id"]
        ctk.CTkButton(acts, text="✓ Resolve", width=80,
                      fg_color=("#10B981", "#059669"),
                      hover_color=("#059669", "#047857"),
                      text_color="white", **_BTN,
                      command=lambda m=mid: self._resolve(m)
                      ).pack(side="left", padx=(0, 4))
        ctk.CTkButton(acts, text="🗑", width=36,
                      fg_color="transparent", border_width=1,
                      border_color=("#E4E4E7", "#3F3F46"),
                      text_color=("#DC2626", "#F87171"), **_BTN,
                      command=lambda m=mid: self._delete(m)
                      ).pack(side="left")

    # ── form open/close ───────────────────────────────────────────────────────
    def _open_form(self):
        self._form.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 8))

    def _close_form(self):
        self._form.grid_forget()

    # ── CRUD actions ──────────────────────────────────────────────────────────
    def _save_mistake(self):
        topic = self._topic_var.get().strip()
        if not topic:
            return
        subj_name = self._subj_var.get()
        subj_id   = next((s["subject_id"] for s in self._subjects
                          if s["subject_name"] == subj_name), None)
        if subj_id is None:
            return
        def _do():
            try:
                import mistake_log as ml
                ml.add_mistake(self._sid, subj_id, topic,
                               self._type_var.get(), self._sol_var.get().strip())
            except Exception:
                pass
            if self._alive:
                self.after(0, self._reload)
        threading.Thread(target=_do, daemon=True).start()
        self._topic_var.set("")
        self._sol_var.set("")
        self._close_form()

    def _resolve(self, mistake_id: int):
        def _do():
            try:
                import mistake_log as ml
                ml.resolve_mistake(mistake_id)
            except Exception:
                pass
            if self._alive:
                self.after(0, self._reload)
        threading.Thread(target=_do, daemon=True).start()

    def _delete(self, mistake_id: int):
        def _do():
            try:
                import mistake_log as ml
                ml.delete_mistake(mistake_id)
            except Exception:
                pass
            if self._alive:
                self.after(0, self._reload)
        threading.Thread(target=_do, daemon=True).start()

    def _reload(self):
        for w in self._list_frame.winfo_children():
            w.destroy()
        ctk.CTkLabel(self._list_frame, text="Refreshing…",
                     **_SUB, font=("Segoe UI Variable", 12)).grid(row=0, column=0)
        self._load_data()

    def destroy(self):
        self._alive = False
        super().destroy()


# ══════════════════════════════════════════════════════════════════════════════
class DeepWorkTimer(ctk.CTkFrame):
    """
    Pomodoro-style countdown.
    When active → state.set("deep_work_active", True, tk_root)
    When done/stopped → state.set("deep_work_active", False, tk_root)
    """
    _PRESETS = {"25 min": 25, "45 min": 45, "60 min": 60, "90 min": 90}

    def __init__(self, master, tk_root, **kw):
        super().__init__(master, **_CARD, **kw)
        self._root   = tk_root
        self._alive  = True
        self._active = False
        self._remaining = 0
        self._after_id  = None

        self.grid_columnconfigure(0, weight=1)

        # header
        ctk.CTkLabel(self, text="⏱  Deep Work Timer",
                     font=("Segoe UI Variable", 15, "bold"), **_LBL
                     ).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 4))

        # preset selector
        preset_row = ctk.CTkFrame(self, fg_color="transparent")
        preset_row.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 8))
        ctk.CTkLabel(preset_row, text="Duration:",
                     font=("Segoe UI Variable", 12), **_SUB
                     ).pack(side="left", padx=(0, 8))
        self._preset_var = ctk.StringVar(value="25 min")
        ctk.CTkOptionMenu(preset_row, variable=self._preset_var,
                          values=list(self._PRESETS.keys()),
                          width=110, font=("Segoe UI Variable", 12)
                          ).pack(side="left")

        # countdown display
        self._time_lbl = ctk.CTkLabel(self,
                                      text="25:00",
                                      font=("Segoe UI Variable", 48, "bold"),
                                      text_color=("#4F46E5", "#818CF8"))
        self._time_lbl.grid(row=2, column=0, pady=(4, 8))

        # status label
        self._status_lbl = ctk.CTkLabel(self,
                                        text="Ready to focus",
                                        font=("Segoe UI Variable", 12), **_SUB)
        self._status_lbl.grid(row=3, column=0, pady=(0, 8))

        # control buttons
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.grid(row=4, column=0, pady=(0, 16))
        self._start_btn = ctk.CTkButton(btn_row, text="▶  Start Focus",
                                        width=130,
                                        fg_color=("#4F46E5", "#6366F1"),
                                        hover_color=("#4338CA", "#4F46E5"),
                                        text_color="white", **_BTN,
                                        command=self._start)
        self._start_btn.pack(side="left", padx=(0, 8))
        self._stop_btn  = ctk.CTkButton(btn_row, text="■  Stop",
                                        width=90,
                                        fg_color="transparent", border_width=1,
                                        border_color=("#E4E4E7", "#3F3F46"),
                                        text_color=("#DC2626", "#F87171"), **_BTN,
                                        command=self._stop,
                                        state="disabled")
        self._stop_btn.pack(side="left")

    # ── timer logic ───────────────────────────────────────────────────────────
    def _start(self):
        if self._active:
            return
        minutes = self._PRESETS.get(self._preset_var.get(), 25)
        self._remaining = minutes * 60
        self._active    = True
        state.set("deep_work_active", True, self._root)
        self._start_btn.configure(state="disabled")
        self._stop_btn.configure(state="normal")
        self._status_lbl.configure(text="🔒  Focus mode ON — other tabs locked")
        self._tick()

    def _tick(self):
        if not self._alive or not self._active:
            return
        if self._remaining <= 0:
            self._finish()
            return
        m, s = divmod(self._remaining, 60)
        self._time_lbl.configure(text=f"{m:02d}:{s:02d}")
        self._remaining -= 1
        self._after_id = self.after(1000, self._tick)

    def _finish(self):
        self._active = False
        state.set("deep_work_active", False, self._root)
        self._time_lbl.configure(text="00:00",
                                 text_color=("#10B981", "#34D399"))
        self._status_lbl.configure(text="✅  Session complete! Great work.")
        self._start_btn.configure(state="normal")
        self._stop_btn.configure(state="disabled")

    def _stop(self):
        if self._after_id:
            self.after_cancel(self._after_id)
            self._after_id = None
        self._active = False
        state.set("deep_work_active", False, self._root)
        self._time_lbl.configure(text="--:--",
                                 text_color=("#4F46E5", "#818CF8"))
        self._status_lbl.configure(text="Stopped — ready when you are")
        self._start_btn.configure(state="normal")
        self._stop_btn.configure(state="disabled")

    def destroy(self):
        self._alive = False
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
        if self._active:
            state.set("deep_work_active", False, self._root)
        super().destroy()
