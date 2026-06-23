"""
doubts.py — DoubtBoard sticky-note style doubt bookmarking panel.
"""
import tkinter as tk
import customtkinter as ctk
from state_manager import state
import utils.state_bridge as _sb
from ..core._base import CARD, BORDER, BG, _resolve


class DoubtBoard(ctk.CTkFrame):
    """
    Sticky-note style doubt bookmarking panel.

    Unresolved doubts → yellow sticky (#FEF08A bg, #CA8A04 border)
    Resolved doubts   → muted grey card
    Priority badge:   High=red  Medium=amber  Low=green
    Sorted: unresolved first, then High→Medium→Low, then newest.

    Actions per card: ✅ Resolve  🗑 Delete
    Header: [+ Add Doubt] button opens inline form.
    """

    _PRIORITY_COLOR = {
        "High":   ("#DC2626", "#F87171"),
        "Medium": ("#5E72E4", "#818CF8"),
        "Low":    ("#059669", "#34D399"),
    }
    _STICKY_BG     = ("#EEF2FF", "#1E1B4B")   # soft indigo tint instead of yellow
    _STICKY_BORDER = ("#C7D2FE", "#3730A3")   # indigo-200 / indigo-800

    def __init__(self, parent, student_id: int, **kwargs):
        super().__init__(parent, fg_color=CARD, corner_radius=12,
                         border_width=1, border_color=BORDER, **kwargs)
        self._sid   = student_id
        self._alive = True

        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=14, pady=(12, 4))

        ctk.CTkLabel(hdr, text="📌  Doubt Bookmarks",
                     font=("Segoe UI Variable", 13, "normal"),
                     text_color=("#18181B", "#FAFAFA")).pack(side="left")

        self._count_badge = ctk.CTkLabel(
            hdr, text="",
            font=("Segoe UI Variable", 10),
            fg_color=("#EF4444", "#7F1D1D"),
            text_color="white", corner_radius=10,
            padx=7, pady=2)
        self._count_badge.pack(side="left", padx=6)

        ctk.CTkButton(hdr, text="+ Add Doubt", width=90, height=28,
                      corner_radius=14,
                      fg_color=("#4F46E5", "#6366F1"),
                      hover_color=("#4338CA", "#4F46E5"),
                      font=("Segoe UI Variable", 11),
                      command=self._open_add_form).pack(side="right")

        ctk.CTkButton(hdr, text="↻", width=28, height=28,
                      fg_color="transparent",
                      border_width=1, border_color=BORDER,
                      font=("Segoe UI Variable", 13), corner_radius=14,
                      command=self._load).pack(side="right", padx=(0, 6))

        ctk.CTkFrame(self, height=1, fg_color=BORDER).pack(fill="x", padx=14)

        self._scroll = ctk.CTkScrollableFrame(self, fg_color="transparent", height=300)
        self._scroll.pack(fill="both", expand=True, padx=8, pady=8)
        self._scroll.grid_columnconfigure(0, weight=1)

        self._load()

    def _load(self):
        for w in self._scroll.winfo_children():
            w.destroy()
        import threading
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        key = _sb.dispatch_doubts(self._sid, self.winfo_toplevel())
        state.invalidate(key)
        state.subscribe(key, lambda rows: (
            self.after(0, lambda r=rows: self._render(r or []))
            if self._alive else None
        ))

    def _render(self, rows: list):
        for w in self._scroll.winfo_children():
            w.destroy()

        unresolved = [r for r in rows if not r.get("resolved")]
        resolved   = [r for r in rows if r.get("resolved")]

        self._count_badge.configure(
            text=f"{len(unresolved)} open" if unresolved else "")

        if not rows:
            ctk.CTkLabel(self._scroll,
                         text="No doubts yet.\nTap '+ Add Doubt' to bookmark a question.",
                         font=("Segoe UI Variable", 11),
                         text_color=("#71717A", "#52525B"),
                         justify="center").pack(pady=24)
            return

        for doubt in unresolved:
            self._doubt_card(doubt, resolved=False)

        if resolved:
            ctk.CTkLabel(self._scroll, text="✅  Resolved",
                         font=("Segoe UI Variable", 10),
                         text_color=("#71717A", "#52525B")).pack(
                         anchor="w", padx=4, pady=(8, 2))
            for doubt in resolved:
                self._doubt_card(doubt, resolved=True)

    def _doubt_card(self, doubt: dict, resolved: bool):
        fg  = ("#FFFFFF", "#18181B") if resolved else self._STICKY_BG
        bdr = ("#E2E8F0", "#27272A") if resolved else self._STICKY_BORDER
        bw  = 1 if resolved else 2

        card = ctk.CTkFrame(self._scroll,
                            fg_color=fg, corner_radius=10,
                            border_width=bw, border_color=bdr)
        card.pack(fill="x", pady=4)
        card.grid_columnconfigure(0, weight=1)

        top = ctk.CTkFrame(card, fg_color="transparent")
        top.pack(fill="x", padx=10, pady=(8, 2))

        priority = doubt.get("priority", "Medium")
        p_color  = self._PRIORITY_COLOR.get(priority, self._PRIORITY_COLOR["Medium"])
        badge = ctk.CTkFrame(top, fg_color=p_color, width=46, height=18, corner_radius=9)
        badge.pack(side="left")
        badge.pack_propagate(False)
        ctk.CTkLabel(badge, text=priority,
                     font=("Segoe UI Variable", 8, "normal"),
                     text_color="white").place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(top, text=doubt.get("subject", "General"),
                     font=("Segoe UI Variable", 10),
                     text_color=("#52525B", "#A1A1AA")).pack(side="left", padx=6)
        ctk.CTkLabel(top, text=str(doubt.get("created_at", ""))[:10],
                     font=("Segoe UI Variable", 9),
                     text_color=("#9CA3AF", "#52525B")).pack(side="right")

        q_color = ("#18181B", "#FAFAFA") if not resolved else ("#6B7280", "#6B7280")
        ctk.CTkLabel(card, text=doubt.get("question", ""),
                     font=("Segoe UI Variable", 12, "normal"),
                     text_color=q_color,
                     wraplength=480, justify="left", anchor="w").pack(
                     fill="x", padx=10, pady=(0, 6))

        act = ctk.CTkFrame(card, fg_color="transparent")
        act.pack(fill="x", padx=10, pady=(0, 8))

        if not resolved:
            ctk.CTkButton(act, text="✅ Resolve", height=26, width=90,
                          corner_radius=13,
                          fg_color=("#10B981", "#059669"),
                          hover_color=("#059669", "#047857"),
                          font=("Segoe UI Variable", 10),
                          command=lambda did=doubt["id"]: self._resolve(did)
                          ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(act, text="🗑",
                      height=26 if not resolved else 24,
                      width=36,
                      corner_radius=13 if not resolved else 12,
                      fg_color="transparent",
                      border_width=1,
                      border_color=("#EF4444", "#7F1D1D") if not resolved else ("#E4E4E7", "#27272A"),
                      text_color=("#EF4444", "#F87171") if not resolved else ("#9CA3AF", "#52525B"),
                      font=("Segoe UI Variable", 11 if not resolved else 10),
                      command=lambda did=doubt["id"]: self._delete(did)
                      ).pack(side="left")

    def _resolve(self, doubt_id: int):
        import threading
        def _do():
            _sb.resolve_doubt(doubt_id, self._sid)
            if self._alive:
                self.after(0, self._load)
        threading.Thread(target=_do, daemon=True).start()

    def _delete(self, doubt_id: int):
        import threading
        def _do():
            _sb.delete_doubt(doubt_id, self._sid)
            if self._alive:
                self.after(0, self._load)
        threading.Thread(target=_do, daemon=True).start()

    def _open_add_form(self):
        win = ctk.CTkToplevel(self.winfo_toplevel())
        win.title("Add Doubt")
        win.geometry("500x400")
        win.resizable(False, False)
        win.configure(fg_color=_resolve(BG))
        win.attributes("-topmost", True)
        win.update_idletasks()
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        win.geometry(f"+{(sw - 500) // 2}+{(sh - 400) // 2}")

        root = ctk.CTkFrame(win, fg_color=_resolve(CARD), corner_radius=0)
        root.pack(fill="both", expand=True)

        hdr = ctk.CTkFrame(root, fg_color=("#EEF2FF", "#1E1B4B"),
                           corner_radius=0, height=52)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        ctk.CTkLabel(hdr, text="📌  New Doubt",
                     font=("Segoe UI Variable", 14, "normal"),
                     text_color=("#3730A3", "#C7D2FE")).pack(
                     side="left", padx=16, pady=14)
        ctk.CTkButton(hdr, text="✕", width=32, height=32, corner_radius=16,
                      fg_color="transparent",
                      text_color=("#3730A3", "#C7D2FE"),
                      hover_color=("#E0E7FF", "#312E81"),
                      command=win.destroy).pack(side="right", padx=12)

        body = ctk.CTkFrame(root, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=20, pady=16)
        body.grid_columnconfigure(1, weight=1)

        def lbl(text, row):
            ctk.CTkLabel(body, text=text,
                         font=("Segoe UI Variable", 11),
                         text_color=("#52525B", "#A1A1AA"),
                         anchor="w").grid(row=row, column=0,
                                          sticky="w", padx=(0, 10), pady=6)

        lbl("Subject:", 0)
        e_subj = ctk.CTkEntry(body, font=("Segoe UI Variable", 11),
                              placeholder_text="e.g. Mathematics")
        e_subj.grid(row=0, column=1, sticky="ew", pady=6)

        lbl("Priority:", 1)
        prio_var = tk.StringVar(value="Medium")
        ctk.CTkOptionMenu(body, variable=prio_var,
                          values=["High", "Medium", "Low"],
                          font=("Segoe UI Variable", 11),
                          fg_color=("#F4F4F5", "#27272A"),
                          button_color=("#4F46E5", "#6366F1"),
                          dropdown_fg_color=("#FFFFFF", "#18181B")
                          ).grid(row=1, column=1, sticky="ew", pady=6)

        lbl("Question:", 2)
        e_q = ctk.CTkTextbox(body, height=100,
                             font=("Segoe UI Variable", 11),
                             fg_color=("#FFFFFF", "#18181B"),
                             border_width=1,
                             border_color=("#E4E4E7", "#27272A"))
        e_q.grid(row=2, column=0, columnspan=2, sticky="ew", pady=6)

        err_lbl = ctk.CTkLabel(body, text="",
                               font=("Segoe UI Variable", 10),
                               text_color=("#EF4444", "#F87171"))
        err_lbl.grid(row=3, column=0, columnspan=2)

        def _save():
            subj = e_subj.get().strip() or "General"
            q    = e_q.get("1.0", "end").strip()
            prio = prio_var.get()
            if not q:
                err_lbl.configure(text="Question cannot be empty.")
                return
            _sb.add_doubt(self._sid, subj, q, prio)
            win.destroy()
            self._load()

        ctk.CTkButton(body, text="Save Doubt", height=38, corner_radius=19,
                      fg_color=("#4F46E5", "#6366F1"),
                      hover_color=("#4338CA", "#4F46E5"),
                      font=("Segoe UI Variable", 12),
                      command=_save).grid(row=4, column=0, columnspan=2,
                                          sticky="ew", pady=(12, 0))

    def destroy(self):
        self._alive = False
        super().destroy()
