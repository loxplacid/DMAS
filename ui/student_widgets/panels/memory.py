"""
memory.py — RetentionGauge, FlashcardMode, MemoryTrackerPanel widgets.
"""
import tkinter as tk
import customtkinter as ctk
from ..core._base import CARD, BORDER, BG, _resolve


class RetentionGauge(ctk.CTkFrame):
    """
    Circular progress arc that drains from green→amber→red as retention decays.
    'Revise' button bounces it back to 100% and records the review.
    """
    SIZE = 110

    def __init__(self, parent, item: dict, student_id: int,
                 on_revise=None, **kwargs):
        super().__init__(parent, fg_color=CARD, corner_radius=10,
                         border_width=1, border_color=BORDER, **kwargs)
        self._item      = item
        self._sid       = student_id
        self._on_revise = on_revise
        self._pct       = float(item.get("retention_pct", 100.0))
        self._alive     = True

        s = self.SIZE
        self._canvas = tk.Canvas(self, width=s, height=s,
                                 bg=_resolve(CARD), highlightthickness=0)
        self._canvas.pack(pady=(10, 2))

        self._pct_lbl = ctk.CTkLabel(self, text="",
                                     font=("Segoe UI Variable", 9),
                                     text_color=("#52525B", "#A1A1AA"))
        self._pct_lbl.pack()

        ctk.CTkLabel(self, text=item.get("topic_label", "")[:22],
                     font=("Segoe UI Variable", 10, "normal"),
                     text_color=("#18181B", "#FAFAFA"),
                     wraplength=self.SIZE).pack(padx=6)

        ctk.CTkLabel(self, text=item.get("subject", ""),
                     font=("Segoe UI Variable", 9),
                     text_color=("#71717A", "#71717A")).pack()

        self._btn = ctk.CTkButton(
            self, text="Revise ↺", height=26, corner_radius=13,
            fg_color=("#4F46E5", "#6366F1"),
            hover_color=("#4338CA", "#4F46E5"),
            font=("Segoe UI Variable", 10),
            command=self._revise)
        self._btn.pack(pady=(4, 10), padx=10, fill="x")

        self._draw(self._pct)

    def _color_for(self, pct: float) -> str:
        if pct >= 70:
            return "#10B981"
        if pct >= 40:
            return "#F59E0B"
        return "#EF4444"

    def _draw(self, pct: float):
        c = self._canvas
        c.delete("all")
        s  = self.SIZE
        cx = cy = s // 2
        r  = s // 2 - 10

        c.create_oval(cx - r, cy - r, cx + r, cy + r, outline="#27272A", width=8)

        extent = 359.9 * (pct / 100)
        color  = self._color_for(pct)
        c.create_arc(cx - r, cy - r, cx + r, cy + r,
                     start=90, extent=-extent,
                     outline=color, width=8, style="arc")

        c.create_text(cx, cy - 6, text=f"{pct:.0f}%",
                      fill=color, font=("Segoe UI Variable", 16, "bold"))
        c.create_text(cx, cy + 12, text="retention",
                      fill="#52525B", font=("Segoe UI Variable", 8))

        self._pct_lbl.configure(
            text=f"Next review: {self._item.get('next_review_date', '—')}")

    def _bounce(self, target: float, current: float, step: int = 0):
        if not self._alive:
            return
        steps = 18
        if step <= steps:
            t    = step / steps
            ease = 1 - (1 - t) ** 3
            val  = current + (target - current) * ease
            self._pct = val
            self._draw(val)
            self.after(16, lambda: self._bounce(target, current, step + 1))

    def _revise(self):
        import threading
        old = self._pct
        self._btn.configure(state="disabled")

        def _do():
            import utils.memory_tracker as mt
            mt.record_review(self._sid, self._item["resource_id"])
            if self._alive:
                self.after(0, lambda: self._after_revise(old))

        threading.Thread(target=_do, daemon=True).start()

    def _after_revise(self, old: float):
        self._item["retention_pct"] = 100.0
        self._bounce(100.0, old)
        self._btn.configure(state="normal")
        if self._on_revise:
            self._on_revise(self._item)

    def destroy(self):
        self._alive = False
        super().destroy()


class FlashcardMode(ctk.CTkToplevel):
    """
    Pulls PDF headers via memory_tracker.extract_flashcard_headers()
    and presents them one-by-one as flip cards.
    Front: question prompt  |  Back: reveal PDF section
    """

    def __init__(self, parent, resource: dict, student_id: int):
        super().__init__(parent)
        self.title(f"Flashcards — {resource.get('title', '')}")
        self.geometry("520x400")
        self.resizable(False, False)
        self.configure(fg_color=_resolve(BG))
        self.attributes("-topmost", True)
        self._res   = resource
        self._sid   = student_id
        self._cards: list[str] = []
        self._idx   = 0
        self._front = True
        self._alive = True
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw - 520) // 2}+{(sh - 400) // 2}")
        self._build()
        self._load_cards()

    def _build(self):
        root = ctk.CTkFrame(self, fg_color=_resolve(BG), corner_radius=0)
        root.pack(fill="both", expand=True)

        hdr = ctk.CTkFrame(root, fg_color=("#4F46E5", "#4F46E5"),
                           corner_radius=0, height=48)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        ctk.CTkLabel(hdr, text="🃏  Flashcard Mode",
                     font=("Segoe UI Variable", 13, "normal"),
                     text_color="white").pack(side="left", padx=16)
        ctk.CTkButton(hdr, text="✕", width=32, height=32, corner_radius=16,
                      fg_color="transparent", text_color="white",
                      hover_color=("#4338CA", "#4338CA"),
                      command=self.destroy).pack(side="right", padx=12)

        self._card_frame = ctk.CTkFrame(
            root, fg_color=("#FFFFFF", "#18181B"),
            corner_radius=16, border_width=2,
            border_color=("#E4E4E7", "#27272A"))
        self._card_frame.pack(fill="both", expand=True, padx=24, pady=16)

        self._face_lbl = ctk.CTkLabel(
            self._card_frame, text="Loading…",
            font=("Segoe UI Variable", 15, "normal"),
            text_color=("#18181B", "#FAFAFA"),
            wraplength=440, justify="center")
        self._face_lbl.place(relx=0.5, rely=0.42, anchor="center")

        self._hint_lbl = ctk.CTkLabel(
            self._card_frame, text="Click card to reveal",
            font=("Segoe UI Variable", 10),
            text_color=("#9CA3AF", "#52525B"))
        self._hint_lbl.place(relx=0.5, rely=0.72, anchor="center")

        self._card_frame.bind("<Button-1>", lambda e: self._flip())
        self._face_lbl.bind("<Button-1>",   lambda e: self._flip())

        nav = ctk.CTkFrame(root, fg_color="transparent")
        nav.pack(fill="x", padx=24, pady=(0, 16))

        ctk.CTkButton(nav, text="◀ Prev", width=90, height=32,
                      fg_color="transparent",
                      border_width=1, border_color=BORDER,
                      text_color=("#52525B", "#A1A1AA"),
                      font=("Segoe UI Variable", 11),
                      command=self._prev).pack(side="left")

        self._counter = ctk.CTkLabel(nav, text="0 / 0",
                                     font=("Segoe UI Variable", 11),
                                     text_color=("#71717A", "#71717A"))
        self._counter.pack(side="left", expand=True)

        ctk.CTkButton(nav, text="Next ▶", width=90, height=32,
                      fg_color=("#4F46E5", "#6366F1"),
                      hover_color=("#4338CA", "#4F46E5"),
                      font=("Segoe UI Variable", 11),
                      command=self._next).pack(side="right")

    def _load_cards(self):
        import threading
        def _fetch():
            import utils.memory_tracker as mt, os
            path = (self._res.get("local_path") or self._res.get("file_path", ""))
            cards = mt.extract_flashcard_headers(path) if path and os.path.exists(path) else []
            if not cards:
                cards = [
                    f"What is the main topic of '{self._res.get('title', '')}'?",
                    "List 3 key concepts from this resource.",
                    "How does this topic connect to your weakest subject?",
                ]
            if self._alive:
                self.after(0, lambda: self._set_cards(cards))
        threading.Thread(target=_fetch, daemon=True).start()

    def _set_cards(self, cards: list):
        self._cards = cards
        self._idx   = 0
        self._front = True
        self._show()

    def _show(self):
        if not self._cards:
            return
        self._counter.configure(text=f"{self._idx + 1} / {len(self._cards)}")
        if self._front:
            self._face_lbl.configure(
                text=f"❓\n\n{self._cards[self._idx]}",
                text_color=("#18181B", "#FAFAFA"))
            self._hint_lbl.configure(text="Click card to reveal answer")
            self._card_frame.configure(border_color=("#E4E4E7", "#27272A"))
        else:
            self._face_lbl.configure(
                text=f"💡\n\nOpen the resource to review this section:\n\n"
                     f"\"{self._cards[self._idx]}\"",
                text_color=("#4F46E5", "#818CF8"))
            self._hint_lbl.configure(text="Click again to flip back")
            self._card_frame.configure(border_color=("#4F46E5", "#6366F1"))

    def _flip(self):
        self._front = not self._front
        self._show()

    def _next(self):
        if self._cards:
            self._idx   = (self._idx + 1) % len(self._cards)
            self._front = True
            self._show()

    def _prev(self):
        if self._cards:
            self._idx   = (self._idx - 1) % len(self._cards)
            self._front = True
            self._show()

    def destroy(self):
        self._alive = False
        super().destroy()


class MemoryTrackerPanel(ctk.CTkFrame):
    """
    Dashboard card showing all tracked resources as RetentionGauge tiles.
    Due items are highlighted. Header shows count of due items.
    """

    def __init__(self, parent, student_id: int, **kwargs):
        super().__init__(parent, fg_color=CARD, corner_radius=12,
                         border_width=1, border_color=BORDER, **kwargs)
        self._sid   = student_id
        self._alive = True

        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=14, pady=(12, 4))
        ctk.CTkLabel(hdr, text="🧠  Memory Tracker",
                     font=("Segoe UI Variable", 13, "normal"),
                     text_color=("#18181B", "#FAFAFA")).pack(side="left")
        self._due_badge = ctk.CTkLabel(
            hdr, text="",
            font=("Segoe UI Variable", 10),
            fg_color=("#EF4444", "#7F1D1D"),
            text_color="white", corner_radius=10, padx=7, pady=2)
        self._due_badge.pack(side="left", padx=6)
        ctk.CTkButton(hdr, text="↻", width=28, height=28,
                      fg_color="transparent",
                      border_width=1, border_color=BORDER,
                      font=("Segoe UI Variable", 13), corner_radius=14,
                      command=self._load).pack(side="right")

        ctk.CTkFrame(self, height=1, fg_color=BORDER).pack(fill="x", padx=14)

        self._scroll = ctk.CTkScrollableFrame(
            self, fg_color="transparent", orientation="horizontal", height=220)
        self._scroll.pack(fill="x", padx=8, pady=8)

        self._load()

    def _load(self):
        for w in self._scroll.winfo_children():
            w.destroy()
        import threading
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        items = []
        try:
            import utils.memory_tracker as mt
            mt.ensure_memory_table()
            items = mt.get_items_for_student(self._sid)
        except Exception:
            pass
        if self._alive:
            self.after(0, lambda: self._render(items))

    def _render(self, items: list):
        for w in self._scroll.winfo_children():
            w.destroy()

        import datetime as _dt
        today = _dt.date.today()
        due_count = 0

        if not items:
            ctk.CTkLabel(
                self._scroll,
                text="No tracked resources yet.\nOpen a vault resource to start tracking.",
                font=("Segoe UI Variable", 11),
                text_color=("#71717A", "#52525B"),
                justify="center").pack(pady=20, padx=20)
            self._due_badge.configure(text="")
            return

        for item in items:
            nrd = item.get("next_review_date")
            if isinstance(nrd, str):
                try:
                    nrd = _dt.date.fromisoformat(nrd)
                except Exception:
                    nrd = None
            is_due = nrd and nrd <= today
            if is_due:
                due_count += 1

            gauge = RetentionGauge(
                self._scroll, item, self._sid,
                on_revise=lambda _: self._load())
            gauge.pack(side="left", padx=(0, 8), pady=4)

            if is_due:
                accent = ctk.CTkFrame(gauge, height=3,
                                      fg_color="#EF4444", corner_radius=0)
                accent.place(relx=0, rely=0, relwidth=1)

        self._due_badge.configure(text=f"{due_count} due" if due_count else "")

    def destroy(self):
        self._alive = False
        super().destroy()
