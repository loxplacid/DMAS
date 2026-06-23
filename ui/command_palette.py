"""
command_palette.py
Ctrl+K floating command palette — type to jump to any feature.
"""
import customtkinter as ctk
import tkinter as tk

BG     = "#0B0B0F"
GLASS  = "#1E1E2C"
CARD   = "#1A1A1F"
BORDER = "#2D2D32"
P      = "#4F46E5"
T1     = "#F9FAFB"
T2     = "#9CA3AF"
T3     = "#6B7280"


class CommandPalette(ctk.CTkToplevel):
    """
    Floating search palette opened with Ctrl+K.
    actions: list of {"label": str, "icon": str, "cmd": callable, "tags": [str]}
    """
    def __init__(self, parent, actions: list):
        super().__init__(parent)
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.configure(fg_color=BG)
        self.resizable(False, False)

        # Position centre of parent
        parent.update_idletasks()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        w, h = 520, 420
        self.geometry(f"{w}x{h}+{px + (pw - w)//2}+{py + int(ph * 0.18)}")

        self._actions  = actions
        self._filtered = list(actions)
        self._sel      = 0

        # ── Outer card ────────────────────────────────────────────────────────
        card = ctk.CTkFrame(self, fg_color=GLASS, corner_radius=16,
                            border_width=1, border_color=BORDER)
        card.pack(fill="both", expand=True, padx=2, pady=2)

        # Search row
        search_row = ctk.CTkFrame(card, fg_color="transparent")
        search_row.pack(fill="x", padx=16, pady=(16, 0))
        ctk.CTkLabel(search_row, text="⌘", font=("Segoe UI Emoji", 18),
                     text_color=P).pack(side="left", padx=(0, 8))
        self._entry = ctk.CTkEntry(
            search_row, placeholder_text="Type a command...",
            height=42, fg_color="transparent", border_width=0,
            font=("Segoe UI Emoji", 15), text_color=T1)
        self._entry.pack(side="left", fill="x", expand=True)
        self._entry.focus_set()

        ctk.CTkFrame(card, height=1, fg_color=BORDER).pack(fill="x", padx=16, pady=10)

        # Results list
        self._list_frame = ctk.CTkScrollableFrame(card, fg_color="transparent",
                                                   height=300)
        self._list_frame.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # Hint
        ctk.CTkLabel(card, text="↑↓ navigate   Enter select   Esc close",
                     font=("Segoe UI Emoji", 10), text_color=T3).pack(pady=(0, 8))

        self._entry.bind("<KeyRelease>", self._on_key)
        self._entry.bind("<Return>",     self._on_enter)
        self._entry.bind("<Escape>",     lambda e: self.destroy())
        self._entry.bind("<Up>",         self._on_up)
        self._entry.bind("<Down>",       self._on_down)
        self.bind("<FocusOut>",          lambda e: self.after(150, self._check_focus))

        self._render()

    def _check_focus(self):
        try:
            if str(self.focus_get()) not in (str(self), str(self._entry)):
                self.destroy()
        except Exception:
            pass

    def _on_key(self, _e):
        q = self._entry.get().strip().lower()
        if not q:
            self._filtered = list(self._actions)
        else:
            self._filtered = [
                a for a in self._actions
                if q in a["label"].lower() or
                   any(q in t for t in a.get("tags", []))
            ]
        self._sel = 0
        self._render()

    def _on_up(self, _e):
        self._sel = max(0, self._sel - 1)
        self._render()

    def _on_down(self, _e):
        self._sel = min(len(self._filtered) - 1, self._sel + 1)
        self._render()

    def _on_enter(self, _e):
        if self._filtered:
            self._run(self._filtered[self._sel])

    def _run(self, action):
        self.destroy()
        try:
            action["cmd"]()
        except Exception:
            pass

    def _render(self):
        for w in self._list_frame.winfo_children():
            w.destroy()
        if not self._filtered:
            ctk.CTkLabel(self._list_frame, text="No commands found",
                         font=("Segoe UI Emoji", 13), text_color=T3).pack(pady=20)
            return
        for i, action in enumerate(self._filtered[:12]):
            selected = (i == self._sel)
            bg = "#25252A" if selected else "transparent"
            row = ctk.CTkFrame(self._list_frame, fg_color=bg, corner_radius=8,
                               cursor="hand2")
            row.pack(fill="x", pady=2, padx=4)
            ctk.CTkLabel(row, text=action.get("icon", "▸"),
                         font=("Segoe UI Emoji", 16), text_color=P,
                         width=32).pack(side="left", padx=(10, 4), pady=10)
            ctk.CTkLabel(row, text=action["label"],
                         font=("Segoe UI Emoji", 13), text_color=T1,
                         anchor="w").pack(side="left", pady=10)
            if action.get("shortcut"):
                ctk.CTkLabel(row, text=action["shortcut"],
                             font=("Segoe UI Emoji", 11), text_color=T3).pack(
                             side="right", padx=12)
            row.bind("<Button-1>", lambda e, a=action: self._run(a))
            row.bind("<Enter>",    lambda e, r=row: r.configure(fg_color="#25252A"))
            row.bind("<Leave>",    lambda e, r=row, i2=i:
                     r.configure(fg_color="#25252A" if i2 == self._sel else "transparent"))
