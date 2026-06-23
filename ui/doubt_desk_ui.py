"""
doubt_desk_ui.py  –  Communication & Doubt Resolution UI

  DoubtDeskPanel      – Student: raise doubts, view replies, mark closed
  TeacherDoubtInbox   – Teacher: see open tickets (badge count), post answers
"""
from __future__ import annotations
import threading
import customtkinter as ctk

_CARD   = dict(fg_color=("white", "#18181B"), corner_radius=14,
               border_width=1, border_color=("#E4E4E7", "#27272A"))
_T1     = dict(text_color=("#09090B", "#FAFAFA"))
_T2     = dict(text_color=("#52525B", "#A1A1AA"))
_BTN    = dict(height=32, corner_radius=8, font=("Segoe UI Variable", 12))

_STATUS_COLOR = {
    "open":     ("#DC2626", "#EF4444"),
    "answered": ("#059669", "#10B981"),
    "closed":   ("#6B7280", "#A1A1AA"),
}


# ══════════════════════════════════════════════════════════════════════════════
class DoubtDeskPanel(ctk.CTkFrame):
    """
    Student-side widget embedded in the student dashboard scrollable body.
    Shows existing doubts + inline form to raise a new one.
    Polls every 15 s for teacher replies and fires an in-app toast on new answer.
    """
    _POLL_MS = 15_000

    def __init__(self, master, student_id: int, tk_root, **kw):
        super().__init__(master, **_CARD, **kw)
        self._sid    = student_id
        self._root   = tk_root
        self._alive  = True
        self._subjects: list[dict] = []
        self._last_answered: set[int] = set()
        self._after_id = None

        self.grid_columnconfigure(0, weight=1)

        # ── header ────────────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 4))
        hdr.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(hdr, text="💬  Doubt Desk",
                     font=("Segoe UI Variable", 15, "bold"), **_T1
                     ).grid(row=0, column=0, sticky="w")
        ctk.CTkButton(hdr, text="+ Raise Doubt", width=110,
                      fg_color=("#4F46E5", "#6366F1"),
                      hover_color=("#4338CA", "#4F46E5"),
                      text_color="white", **_BTN,
                      command=self._open_form).grid(row=0, column=1)

        # ── raise-doubt form (hidden by default) ──────────────────────────────
        self._form = ctk.CTkFrame(self, fg_color=("#F8FAFC", "#1C1C1E"),
                                  corner_radius=10)

        fi = ctk.CTkFrame(self._form, fg_color="transparent")
        fi.pack(fill="x", padx=12, pady=10)
        fi.grid_columnconfigure((0, 1), weight=1)

        self._subj_var  = ctk.StringVar(value="")
        self._topic_var = ctk.StringVar(value="")

        ctk.CTkLabel(fi, text="Subject", **_T2,
                     font=("Segoe UI Variable", 11)
                     ).grid(row=0, column=0, sticky="w")
        self._subj_menu = ctk.CTkOptionMenu(fi, variable=self._subj_var,
                                            values=["Loading…"], width=180,
                                            font=("Segoe UI Variable", 12))
        self._subj_menu.grid(row=1, column=0, sticky="ew",
                             padx=(0, 6), pady=(2, 8))

        ctk.CTkLabel(fi, text="Topic", **_T2,
                     font=("Segoe UI Variable", 11)
                     ).grid(row=0, column=1, sticky="w")
        ctk.CTkEntry(fi, textvariable=self._topic_var,
                     placeholder_text="e.g. Newton's 3rd Law",
                     font=("Segoe UI Variable", 12)
                     ).grid(row=1, column=1, sticky="ew",
                            padx=(6, 0), pady=(2, 8))

        ctk.CTkLabel(fi, text="Your Question", **_T2,
                     font=("Segoe UI Variable", 11)
                     ).grid(row=2, column=0, columnspan=2, sticky="w")
        self._q_box = ctk.CTkTextbox(fi, height=80,
                                     font=("Segoe UI Variable", 12),
                                     border_width=1,
                                     border_color=("#E4E4E7", "#27272A"))
        self._q_box.grid(row=3, column=0, columnspan=2,
                         sticky="ew", pady=(2, 8))

        btn_row = ctk.CTkFrame(fi, fg_color="transparent")
        btn_row.grid(row=4, column=0, columnspan=2, sticky="e")
        ctk.CTkButton(btn_row, text="Cancel", width=80,
                      fg_color="transparent", border_width=1,
                      border_color=("#E4E4E7", "#3F3F46"),
                      text_color=("#52525B", "#A1A1AA"), **_BTN,
                      command=self._close_form).pack(side="left", padx=(0, 6))
        ctk.CTkButton(btn_row, text="Submit", width=80,
                      fg_color=("#4F46E5", "#6366F1"),
                      hover_color=("#4338CA", "#4F46E5"),
                      text_color="white", **_BTN,
                      command=self._submit).pack(side="left")

        # ── ticket list ───────────────────────────────────────────────────────
        self._list = ctk.CTkFrame(self, fg_color="transparent")
        self._list.grid(row=2, column=0, sticky="ew", padx=16, pady=(4, 14))
        self._list.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(self._list, text="Loading…",
                     **_T2, font=("Segoe UI Variable", 12)
                     ).grid(row=0, column=0)

        self._load()
        self._schedule_poll()

    # ── data ──────────────────────────────────────────────────────────────────
    def _load(self):
        def _fetch():
            try:
                import doubt_desk as dd
                import mistake_log as ml
                subjects = ml.get_subjects_for_student(self._sid)
                doubts   = dd.get_doubts_for_student(self._sid)
            except Exception:
                subjects, doubts = [], []
            if self._alive:
                self.after(0, lambda: self._render(subjects, doubts))
        threading.Thread(target=_fetch, daemon=True).start()

    def _render(self, subjects: list[dict], doubts: list[dict]):
        if not self._alive:
            return
        self._subjects = subjects
        names = [s["subject_name"] for s in subjects] or ["General"]
        self._subj_menu.configure(values=names)
        if names:
            self._subj_var.set(names[0])

        for w in self._list.winfo_children():
            w.destroy()

        # detect newly answered doubts → toast
        newly = {r["id"] for r in doubts if r["status"] == "answered"} - self._last_answered
        self._last_answered = {r["id"] for r in doubts if r["status"] == "answered"}
        for did in newly:
            self._toast("💬 Your doubt was answered!")

        if not doubts:
            ctk.CTkLabel(self._list,
                         text="No doubts raised yet — ask away!",
                         **_T2, font=("Segoe UI Variable", 12)
                         ).grid(row=0, column=0, pady=8)
            return

        for idx, r in enumerate(doubts):
            self._render_ticket(idx, r)

    def _render_ticket(self, idx: int, r: dict):
        sc = _STATUS_COLOR.get(r["status"], ("#6B7280", "#A1A1AA"))
        card = ctk.CTkFrame(self._list,
                            fg_color=("#F1F5F9", "#1E1E2E"),
                            corner_radius=8)
        card.grid(row=idx, column=0, sticky="ew", pady=3)
        card.grid_columnconfigure(0, weight=1)

        top = ctk.CTkFrame(card, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=10, pady=(8, 2))
        top.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(top,
                     text=f"{r.get('subject_name') or 'General'}  ·  {r['topic']}",
                     font=("Segoe UI Variable", 12, "bold"), **_T1
                     ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(top, text=r["status"].upper(),
                     font=("Segoe UI Variable", 10),
                     text_color=sc
                     ).grid(row=0, column=1, padx=(8, 0))

        ctk.CTkLabel(card, text=r["question"],
                     font=("Segoe UI Variable", 11), **_T2,
                     wraplength=520, justify="left", anchor="w"
                     ).grid(row=1, column=0, sticky="w", padx=10, pady=(0, 4))

        if r.get("answer"):
            ans_frame = ctk.CTkFrame(card,
                                     fg_color=("#EFF6FF", "#1A2035"),
                                     corner_radius=6)
            ans_frame.grid(row=2, column=0, sticky="ew",
                           padx=10, pady=(0, 4))
            ctk.CTkLabel(ans_frame,
                         text=f"✏️  {r.get('teacher_name','Teacher')}: {r['answer']}",
                         font=("Segoe UI Variable", 11),
                         text_color=("#1D4ED8", "#93C5FD"),
                         wraplength=500, justify="left", anchor="w"
                         ).pack(anchor="w", padx=10, pady=6)

        if r["status"] == "answered":
            ctk.CTkButton(card, text="✓ Mark Closed", width=100,
                          fg_color=("#10B981", "#059669"),
                          hover_color=("#059669", "#047857"),
                          text_color="white", **_BTN,
                          command=lambda did=r["id"]: self._close(did)
                          ).grid(row=3, column=0, sticky="e",
                                 padx=10, pady=(0, 8))

    # ── actions ───────────────────────────────────────────────────────────────
    def _open_form(self):
        self._form.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 8))

    def _close_form(self):
        self._form.grid_forget()

    def _submit(self):
        topic = self._topic_var.get().strip()
        question = self._q_box.get("1.0", "end").strip()
        if not topic or not question:
            return
        subj_name = self._subj_var.get()
        subj_id   = next((s["subject_id"] for s in self._subjects
                          if s["subject_name"] == subj_name), None)

        def _do():
            try:
                import doubt_desk as dd
                teacher_id = dd.get_teacher_id_for_student(self._sid)
                if not teacher_id:
                    return
                dd.raise_doubt(self._sid, teacher_id, topic, question, subj_id)
                # SSE push to teacher
                _push_sse_event("new_doubt", {
                    "teacher_id": teacher_id,
                    "topic": topic,
                })
            except Exception:
                pass
            if self._alive:
                self.after(0, self._reload)
        threading.Thread(target=_do, daemon=True).start()
        self._topic_var.set("")
        self._q_box.delete("1.0", "end")
        self._close_form()

    def _close(self, doubt_id: int):
        def _do():
            try:
                import doubt_desk as dd
                dd.close_doubt(doubt_id)
            except Exception:
                pass
            if self._alive:
                self.after(0, self._reload)
        threading.Thread(target=_do, daemon=True).start()

    def _reload(self):
        for w in self._list.winfo_children():
            w.destroy()
        ctk.CTkLabel(self._list, text="Refreshing…",
                     **_T2, font=("Segoe UI Variable", 12)).grid(row=0, column=0)
        self._load()

    # ── polling ───────────────────────────────────────────────────────────────
    def _schedule_poll(self):
        if not self._alive:
            return
        self._after_id = self.after(self._POLL_MS, self._poll)

    def _poll(self):
        if not self._alive:
            return
        self._load()
        self._schedule_poll()

    def _toast(self, msg: str):
        try:
            self._root._show_toast(msg)
        except Exception:
            pass

    def destroy(self):
        self._alive = False
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
        super().destroy()


# ══════════════════════════════════════════════════════════════════════════════
class TeacherDoubtInbox(ctk.CTkToplevel):
    """
    Teacher opens this from the badge button on their dashboard.
    Lists open/answered doubts; teacher types a reply and submits.
    """
    _POLL_MS = 10_000

    def __init__(self, parent, teacher_id: int, tk_root, **kw):
        super().__init__(parent, **kw)
        self.title("💬  Doubt Inbox")
        self.geometry("620x680")
        self.resizable(False, True)
        self.configure(fg_color=("#FAFAFA", "#09090B"))
        self.attributes("-topmost", True)
        self._tid    = teacher_id
        self._root   = tk_root
        self._alive  = True
        self._after_id = None

        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw-620)//2}+{(sh-680)//2}")

        self._build()
        self._load()
        self._schedule_poll()

    # ── layout ────────────────────────────────────────────────────────────────
    def _build(self):
        hdr = ctk.CTkFrame(self, fg_color=("white", "#18181B"),
                           corner_radius=0, border_width=1,
                           border_color=("#E4E4E7", "#27272A"))
        hdr.pack(fill="x")
        hdr.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(hdr, text="💬  Doubt Inbox",
                     font=("Segoe UI Variable", 18, "bold"), **_T1
                     ).grid(row=0, column=0, sticky="w", padx=16, pady=14)
        self._badge_lbl = ctk.CTkLabel(hdr, text="",
                                       font=("Segoe UI Variable", 12),
                                       text_color=("#DC2626", "#EF4444"))
        self._badge_lbl.grid(row=0, column=1, padx=(0, 16))
        ctk.CTkButton(hdr, text="✕ Close", width=80,
                      fg_color="transparent", border_width=1,
                      border_color=("#E4E4E7", "#3F3F46"),
                      text_color=("#52525B", "#A1A1AA"), **_BTN,
                      command=self.destroy
                      ).grid(row=0, column=2, padx=(0, 16))

        # filter tabs
        tab_row = ctk.CTkFrame(self, fg_color="transparent")
        tab_row.pack(fill="x", padx=16, pady=(10, 0))
        self._filter = ctk.StringVar(value="open")
        for label, val in [("Open", "open"), ("Answered", "answered"),
                           ("All", None)]:
            ctk.CTkRadioButton(tab_row, text=label, variable=self._filter,
                               value=val,
                               font=("Segoe UI Variable", 12),
                               fg_color=("#4F46E5", "#6366F1"),
                               command=self._load
                               ).pack(side="left", padx=(0, 16))

        self._scroll = ctk.CTkScrollableFrame(
            self, fg_color="transparent",
            scrollbar_button_color=("#E4E4E7", "#27272A"),
            scrollbar_button_hover_color=("#52525B", "#A1A1AA"))
        self._scroll.pack(fill="both", expand=True, padx=16, pady=10)
        self._scroll.grid_columnconfigure(0, weight=1)

    # ── data ──────────────────────────────────────────────────────────────────
    def _load(self):
        status = self._filter.get() or None
        def _fetch():
            try:
                import doubt_desk as dd
                doubts = dd.get_doubts_for_teacher(self._tid, status)
                open_n = dd.count_open_doubts(self._tid)
            except Exception:
                doubts, open_n = [], 0
            if self._alive:
                self.after(0, lambda: self._render(doubts, open_n))
        threading.Thread(target=_fetch, daemon=True).start()

    def _render(self, doubts: list[dict], open_n: int):
        if not self._alive:
            return
        self._badge_lbl.configure(
            text=f"● {open_n} open" if open_n else "")

        for w in self._scroll.winfo_children():
            w.destroy()

        if not doubts:
            ctk.CTkLabel(self._scroll,
                         text="No doubts in this category.",
                         **_T2, font=("Segoe UI Variable", 12)
                         ).grid(row=0, column=0, pady=20)
            return

        for idx, r in enumerate(doubts):
            self._render_ticket(idx, r)

    def _render_ticket(self, idx: int, r: dict):
        sc = _STATUS_COLOR.get(r["status"], ("#6B7280", "#A1A1AA"))
        card = ctk.CTkFrame(self._scroll,
                            fg_color=("white", "#18181B"),
                            corner_radius=10, border_width=1,
                            border_color=("#E4E4E7", "#27272A"))
        card.grid(row=idx, column=0, sticky="ew", pady=5)
        card.grid_columnconfigure(0, weight=1)

        # ticket header
        top = ctk.CTkFrame(card, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 2))
        top.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(top,
                     text=f"{r.get('student_name','Student')}  ·  "
                          f"{r.get('subject_name') or 'General'}  ·  {r['topic']}",
                     font=("Segoe UI Variable", 12, "bold"), **_T1
                     ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(top, text=r["status"].upper(),
                     font=("Segoe UI Variable", 10),
                     text_color=sc
                     ).grid(row=0, column=1, padx=(8, 0))

        # question
        ctk.CTkLabel(card, text=r["question"],
                     font=("Segoe UI Variable", 11), **_T2,
                     wraplength=540, justify="left", anchor="w"
                     ).grid(row=1, column=0, sticky="w", padx=12, pady=(0, 6))

        # existing answer
        if r.get("answer"):
            ans_f = ctk.CTkFrame(card,
                                 fg_color=("#EFF6FF", "#1A2035"),
                                 corner_radius=6)
            ans_f.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 6))
            ctk.CTkLabel(ans_f,
                         text=f"Your reply: {r['answer']}",
                         font=("Segoe UI Variable", 11),
                         text_color=("#1D4ED8", "#93C5FD"),
                         wraplength=500, justify="left", anchor="w"
                         ).pack(anchor="w", padx=10, pady=6)

        # reply form (only for open doubts)
        if r["status"] == "open":
            reply_var = ctk.StringVar()
            reply_box = ctk.CTkEntry(card,
                                     textvariable=reply_var,
                                     placeholder_text="Type your answer…",
                                     font=("Segoe UI Variable", 12))
            reply_box.grid(row=3, column=0, sticky="ew",
                           padx=12, pady=(0, 4))
            ctk.CTkButton(card, text="Send Reply ➤", width=120,
                          fg_color=("#4F46E5", "#6366F1"),
                          hover_color=("#4338CA", "#4F46E5"),
                          text_color="white", **_BTN,
                          command=lambda did=r["id"], rv=reply_var,
                                         sid=r["student_id"]:
                              self._send_reply(did, rv, sid)
                          ).grid(row=4, column=0, sticky="e",
                                 padx=12, pady=(0, 10))

    # ── actions ───────────────────────────────────────────────────────────────
    def _send_reply(self, doubt_id: int, reply_var: ctk.StringVar,
                    student_id: int):
        answer = reply_var.get().strip()
        if not answer:
            return
        def _do():
            try:
                import doubt_desk as dd
                dd.answer_doubt(doubt_id, answer)
                # SSE push to student
                _push_sse_event("doubt_answered", {
                    "student_id": student_id,
                    "doubt_id":   doubt_id,
                })
            except Exception:
                pass
            if self._alive:
                self.after(0, self._load)
        threading.Thread(target=_do, daemon=True).start()

    # ── polling ───────────────────────────────────────────────────────────────
    def _schedule_poll(self):
        if not self._alive:
            return
        self._after_id = self.after(self._POLL_MS, self._poll)

    def _poll(self):
        if not self._alive:
            return
        self._load()
        self._schedule_poll()

    def destroy(self):
        self._alive = False
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
        super().destroy()


# ══════════════════════════════════════════════════════════════════════════════
class DoubtBadgeButton(ctk.CTkFrame):
    """
    Compact badge widget for the teacher dashboard header.
    Shows a red dot + count when open doubts exist.
    Refreshes every 30 s automatically.
    """
    _POLL_MS = 30_000

    def __init__(self, master, teacher_id: int, tk_root, **kw):
        super().__init__(master, fg_color="transparent", **kw)
        self._tid    = teacher_id
        self._root   = tk_root
        self._alive  = True
        self._after_id = None
        self._count  = 0

        self._btn = ctk.CTkButton(
            self, text="💬  Doubts",
            width=110, height=34, corner_radius=17,
            fg_color=("white", "#18181B"),
            hover_color=("#F4F4F5", "#27272A"),
            border_width=1, border_color=("#E4E4E7", "#27272A"),
            font=("Segoe UI Variable", 12),
            text_color=("#09090B", "#FAFAFA"),
            command=self._open_inbox)
        self._btn.pack(side="left")

        self._dot = ctk.CTkFrame(
            self, width=18, height=18, corner_radius=9,
            fg_color=("#DC2626", "#EF4444"))
        self._dot.pack_propagate(False)
        self._dot_lbl = ctk.CTkLabel(
            self._dot, text="0",
            font=("Segoe UI Variable", 9, "bold"),
            text_color="white")
        self._dot_lbl.place(relx=0.5, rely=0.5, anchor="center")

        self._refresh()

    def _refresh(self):
        def _fetch():
            try:
                import doubt_desk as dd
                n = dd.count_open_doubts(self._tid)
            except Exception:
                n = 0
            if self._alive:
                self.after(0, lambda: self._update_badge(n))
        threading.Thread(target=_fetch, daemon=True).start()
        if self._alive:
            self._after_id = self.after(self._POLL_MS, self._refresh)

    def _update_badge(self, count: int):
        self._count = count
        self._dot_lbl.configure(text=str(count))
        if count > 0:
            self._dot.pack(side="left", padx=(2, 0))
        else:
            self._dot.pack_forget()

    def _open_inbox(self):
        TeacherDoubtInbox(self._root, self._tid, self._root)

    def destroy(self):
        self._alive = False
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
        super().destroy()


# ── SSE helper (fires-and-forgets into web_server event queue) ────────────────

def _push_sse_event(event_type: str, payload: dict) -> None:
    """Non-blocking: push an event into web_server's SSE broadcast queue."""
    try:
        import web_server as ws
        ws.broadcast_event(event_type, payload)
    except Exception:
        pass
