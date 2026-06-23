"""
memory_tracker_ui.py
Ebbinghaus Memory Decay UI widgets.

  RetentionGauge   — circular arc that drains over time (Green→Yellow→Red).
                     "Revise" button bounces it back to 100 % and updates DB.
  MemoryTrackerPanel — scrollable list of all memory items for a student.
  FlashcardMode    — popup that quizzes the student on PDF headers before
                     revealing the file.
"""
from __future__ import annotations
import math
import tkinter as tk
import customtkinter as ctk
import utils.memory_tracker as mt

_CARD  = ("#FFFFFF", "#161616")
_BG    = ("#FAFAFA", "#0A0A0A")
_BORDER = ("#E4E4E7", "#2D2D2D")


def _resolve(color):
    if isinstance(color, tuple):
        return color[0] if ctk.get_appearance_mode() == "Light" else color[1]
    return color


# ── Retention Gauge ────────────────────────────────────────────────────────────

class RetentionGauge(ctk.CTkFrame):
    """
    Circular arc gauge showing retention % for one memory item.
    Color shifts: ≥70 → #10B981 (green), ≥40 → #F59E0B (amber), <40 → #EF4444 (red).
    Clicking "Revise" animates the arc back to 100 % and calls mt.record_review().
    """
    SIZE = 110
    THICKNESS = 10

    def __init__(self, parent, student_id: int, item: dict,
                 on_revised=None, **kwargs):
        super().__init__(parent, fg_color=_CARD, corner_radius=12,
                         border_width=1, border_color=_BORDER, **kwargs)
        self._sid      = student_id
        self._item     = item
        self._on_revised = on_revised
        self._retention  = float(item.get("retention_pct", 100))
        self._animating  = False

        self._build()

    def _build(self):
        s = self.SIZE
        self._canvas = tk.Canvas(self, width=s, height=s,
                                 bg=_resolve(_CARD), highlightthickness=0)
        self._canvas.pack(padx=10, pady=(10, 4))

        self._pct_var = tk.StringVar(value=f"{int(self._retention)}%")
        self._pct_lbl = ctk.CTkLabel(self._canvas, textvariable=self._pct_var,
                                     font=("Segoe UI Variable", 14, "normal"),
                                     text_color=self._arc_color(self._retention),
                                     fg_color="transparent")
        self._pct_lbl.place(relx=0.5, rely=0.5, anchor="center")

        topic = self._item.get("topic_label", "")[:22]
        ctk.CTkLabel(self, text=topic,
                     font=("Segoe UI Variable", 10),
                     text_color=("#52525B", "#A1A1AA"),
                     wraplength=self.SIZE).pack(padx=6)

        nrd = str(self._item.get("next_review_date", ""))[:10]
        ctk.CTkLabel(self, text=f"Next: {nrd}",
                     font=("Segoe UI Variable", 9),
                     text_color=("#9CA3AF", "#52525B")).pack()

        ctk.CTkButton(self, text="↺ Revise", height=28, corner_radius=14,
                      fg_color=("#4F46E5", "#6366F1"),
                      hover_color=("#4338CA", "#4F46E5"),
                      font=("Segoe UI Variable", 11),
                      command=self._revise).pack(padx=10, pady=(6, 10))

        self._draw_arc(self._retention)

    # ── Drawing ───────────────────────────────────────────────────────────────

    def _arc_color(self, pct: float) -> str:
        if pct >= 70:
            return "#10B981"
        if pct >= 40:
            return "#F59E0B"
        return "#EF4444"

    def _draw_arc(self, pct: float):
        c = self._canvas
        c.delete("arc")
        s = self.SIZE
        t = self.THICKNESS
        pad = t + 4
        # Background ring
        c.create_arc(pad, pad, s - pad, s - pad,
                     start=90, extent=360,
                     style="arc", outline="#27272A", width=t, tags="arc")
        # Foreground arc
        extent = max(0.0, min(360.0, pct / 100 * 360))
        color  = self._arc_color(pct)
        if extent > 0:
            c.create_arc(pad, pad, s - pad, s - pad,
                         start=90, extent=-extent,
                         style="arc", outline=color, width=t, tags="arc")
        self._pct_var.set(f"{int(pct)}%")
        self._pct_lbl.configure(text_color=color)

    # ── Bounce animation ──────────────────────────────────────────────────────

    def _revise(self):
        if self._animating:
            return
        self._animating = True
        # DB update in background
        import threading
        def _db():
            mt.record_review(self._sid, self._item["resource_id"])
        threading.Thread(target=_db, daemon=True).start()
        self._bounce(start=self._retention, step=0, total=20)

    def _bounce(self, start: float, step: int, total: int):
        t = step / total
        # ease-out: fast rise then settle
        ease = 1 - (1 - t) ** 3
        current = start + (100.0 - start) * ease
        self._draw_arc(current)
        if step < total:
            self.after(16, lambda: self._bounce(start, step + 1, total))
        else:
            self._retention = 100.0
            self._draw_arc(100.0)
            self._animating = False
            if self._on_revised:
                self._on_revised(self._item)


# ── Memory Tracker Panel ───────────────────────────────────────────────────────

class MemoryTrackerPanel(ctk.CTkFrame):
    """
    Dashboard card: shows all memory items as RetentionGauge tiles.
    Items due today are highlighted with a pulsing border.
    """

    def __init__(self, parent, student_id: int, **kwargs):
        super().__init__(parent, fg_color=_CARD, corner_radius=12,
                         border_width=1, border_color=_BORDER, **kwargs)
        self._sid   = student_id
        self._alive = True

        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=14, pady=(12, 6))
        ctk.CTkLabel(hdr, text="🧠  Memory Decay Tracker",
                     font=("Segoe UI Variable", 13, "normal"),
                     text_color=("#18181B", "#FAFAFA")).pack(side="left")
        ctk.CTkButton(hdr, text="↻", width=28, height=28,
                      fg_color="transparent",
                      border_width=1, border_color=_BORDER,
                      font=("Segoe UI Variable", 13), corner_radius=14,
                      command=self._load).pack(side="right")

        ctk.CTkFrame(self, height=1, fg_color=_BORDER).pack(fill="x", padx=14)

        self._body = ctk.CTkScrollableFrame(self, fg_color="transparent",
                                            height=220)
        self._body.pack(fill="both", expand=True, padx=8, pady=8)

        self._load()

    def _load(self):
        for w in self._body.winfo_children():
            w.destroy()
        import threading
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        items = mt.get_items_for_student(self._sid)
        if self._alive:
            self.after(0, lambda: self._render(items))

    def _render(self, items: list):
        for w in self._body.winfo_children():
            w.destroy()

        if not items:
            ctk.CTkLabel(self._body,
                         text="No memory items yet.\nOpen a resource in the Vault to start tracking.",
                         font=("Segoe UI Variable", 11), justify="center",
                         text_color=("#71717A", "#52525B")).pack(pady=20)
            return

        import datetime
        today = datetime.date.today()
        row_frame = ctk.CTkFrame(self._body, fg_color="transparent")
        row_frame.pack(fill="x")

        for i, item in enumerate(items):
            nrd = item.get("next_review_date")
            if isinstance(nrd, str):
                try:
                    nrd = datetime.date.fromisoformat(nrd)
                except Exception:
                    nrd = None
            is_due = nrd and nrd <= today

            gauge = RetentionGauge(row_frame, self._sid, item,
                                   on_revised=lambda _: self._load())
            gauge.grid(row=0, column=i % 4, padx=6, pady=6, sticky="n")

            if is_due:
                self._pulse_due(gauge, True)

        row_frame.grid_columnconfigure(tuple(range(4)), weight=1)

    def _pulse_due(self, widget, state: bool):
        if not self._alive:
            return
        try:
            widget.configure(border_color="#EF4444" if state else "#7F1D1D")
            self.after(700, lambda: self._pulse_due(widget, not state))
        except Exception:
            pass

    def destroy(self):
        self._alive = False
        super().destroy()


# ── Flashcard Mode ─────────────────────────────────────────────────────────────

class FlashcardMode(ctk.CTkToplevel):
    """
    Quiz the student on PDF headers before revealing the file.
    Pulls headers via mt.extract_flashcard_headers().
    After answering all cards, shows a "Reveal Resource" button.
    """

    def __init__(self, parent, student_id: int, resource: dict):
        super().__init__(parent)
        self.title("Flashcard Mode")
        self.geometry("520x400")
        self.resizable(False, False)
        self.configure(fg_color=_resolve(_BG))
        self.attributes("-topmost", True)
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw-520)//2}+{(sh-400)//2}")

        self._sid      = student_id
        self._res      = resource
        self._cards    = []
        self._idx      = 0
        self._revealed = []

        self._build_loading()
        import threading
        threading.Thread(target=self._load_cards, daemon=True).start()

    # ── Loading ───────────────────────────────────────────────────────────────

    def _build_loading(self):
        self._root = ctk.CTkFrame(self, fg_color=_resolve(_CARD), corner_radius=0)
        self._root.pack(fill="both", expand=True)
        ctk.CTkLabel(self._root, text="⠋  Extracting flashcards…",
                     font=("Segoe UI Variable", 13),
                     text_color=("#52525B", "#A1A1AA")).pack(expand=True)

    def _load_cards(self):
        path = self._res.get("local_path") or self._res.get("file_path", "")
        cards = mt.extract_flashcard_headers(path) if path else []
        if not cards:
            cards = [f"What is the main topic of '{self._res.get('title', 'this resource')}'?"]
        self.after(0, lambda: self._start(cards))

    # ── Card UI ───────────────────────────────────────────────────────────────

    def _start(self, cards: list):
        self._cards = cards
        self._idx   = 0
        self._revealed = [False] * len(cards)
        self._show_card()

    def _show_card(self):
        for w in self._root.winfo_children():
            w.destroy()

        idx   = self._idx
        total = len(self._cards)

        # Progress
        ctk.CTkLabel(self._root,
                     text=f"Card {idx + 1} of {total}",
                     font=("Segoe UI Variable", 11),
                     text_color=("#9CA3AF", "#52525B")).pack(pady=(16, 4))

        prog = ctk.CTkProgressBar(self._root, width=460, height=6,
                                  fg_color=("#E4E4E7", "#27272A"),
                                  progress_color="#4F46E5")
        prog.set((idx + 1) / total)
        prog.pack(padx=30)

        # Card face
        card = ctk.CTkFrame(self._root, fg_color=("#EEF2FF", "#1E1B4B"),
                            corner_radius=14, border_width=1,
                            border_color=("#C7D2FE", "#312E81"))
        card.pack(fill="both", expand=True, padx=30, pady=16)

        ctk.CTkLabel(card, text="Do you remember this topic?",
                     font=("Segoe UI Variable", 11),
                     text_color=("#6B7280", "#A1A1AA")).pack(pady=(20, 8))

        ctk.CTkLabel(card, text=self._cards[idx],
                     font=("Segoe UI Variable", 14, "normal"),
                     text_color=("#18181B", "#FAFAFA"),
                     wraplength=420, justify="center").pack(padx=20, pady=8)

        # Answer buttons
        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.pack(pady=(8, 20))

        ctk.CTkButton(btn_row, text="✓  Yes, I remember",
                      width=160, height=36, corner_radius=18,
                      fg_color="#10B981", hover_color="#059669",
                      font=("Segoe UI Variable", 12),
                      command=lambda: self._answer(True)).pack(side="left", padx=8)

        ctk.CTkButton(btn_row, text="✗  Not sure",
                      width=140, height=36, corner_radius=18,
                      fg_color="#EF4444", hover_color="#DC2626",
                      font=("Segoe UI Variable", 12),
                      command=lambda: self._answer(False)).pack(side="left", padx=8)

    def _answer(self, remembered: bool):
        self._revealed[self._idx] = remembered
        self._idx += 1
        if self._idx < len(self._cards):
            self._show_card()
        else:
            self._show_result()

    def _show_result(self):
        for w in self._root.winfo_children():
            w.destroy()

        score = sum(self._revealed)
        total = len(self._revealed)
        pct   = int(score / total * 100) if total else 0
        color = "#10B981" if pct >= 70 else ("#F59E0B" if pct >= 40 else "#EF4444")

        ctk.CTkLabel(self._root, text="Quiz Complete!",
                     font=("Segoe UI Variable", 18, "normal"),
                     text_color=("#18181B", "#FAFAFA")).pack(pady=(30, 8))

        ctk.CTkLabel(self._root, text=f"You remembered {score}/{total} topics ({pct}%)",
                     font=("Segoe UI Variable", 13),
                     text_color=color).pack(pady=4)

        ctk.CTkLabel(self._root,
                     text="Great job! Reviewing this resource will reset your retention to 100%."
                          if pct >= 70 else
                          "Consider reviewing this resource carefully.",
                     font=("Segoe UI Variable", 11),
                     text_color=("#52525B", "#A1A1AA"),
                     wraplength=420, justify="center").pack(padx=30, pady=8)

        btn_row = ctk.CTkFrame(self._root, fg_color="transparent")
        btn_row.pack(pady=16)

        ctk.CTkButton(btn_row, text="📂 Reveal Resource",
                      width=180, height=40, corner_radius=20,
                      fg_color=("#4F46E5", "#6366F1"),
                      hover_color=("#4338CA", "#4F46E5"),
                      font=("Segoe UI Variable", 13, "normal"),
                      command=self._reveal).pack(side="left", padx=8)

        ctk.CTkButton(btn_row, text="Close",
                      width=100, height=40, corner_radius=20,
                      fg_color="transparent", border_width=1,
                      border_color=_BORDER,
                      font=("Segoe UI Variable", 12),
                      command=self.destroy).pack(side="left", padx=8)

    def _reveal(self):
        import os
        # Record review in memory tracker
        import threading
        threading.Thread(
            target=lambda: mt.record_review(self._sid, self._res["resource_id"]),
            daemon=True).start()

        path = self._res.get("local_path") or self._res.get("file_path", "")
        if path and os.path.exists(path):
            os.startfile(path)
        self.destroy()
