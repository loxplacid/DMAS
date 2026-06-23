"""
sidebar.py — Student dashboard sidebar navigation.
Highlights the active button and calls on_nav(key) on click.
"""
import customtkinter as ctk
from ui.modern_ui_config import ModernColors, ModernFonts


def _default_toggle():
    if ctk.get_appearance_mode() == "Dark":
        ctk.set_appearance_mode("Light")
    else:
        ctk.set_appearance_mode("Dark")

_NAV = [
    ("🏠", "Dashboard",  "dashboard"),
    ("📊", "Analytics",  "analytics"),
    ("📚", "Academics",  "academics"),
    ("✅", "Tasks",      "tasks"),
    ("🧠", "Tools",      "tools"),
]

_SIDEBAR_BG  = ModernColors.BG_SIDEBAR
_ACTIVE_FG   = ModernColors.PRIMARY_SOFT   # soft indigo tint
_ACTIVE_TEXT = ModernColors.PRIMARY   # deep indigo / light indigo
_IDLE_TEXT   = ModernColors.TEXT_SECONDARY   # slate-600
_HOVER       = ModernColors.BG_ELEVATED   # barely-blue hover


class Sidebar(ctk.CTkFrame):
    """
    220px-wide sidebar.  Calls on_nav(key) when a button is clicked.
    Keyboard shortcuts: Ctrl+1 … Ctrl+5.
    """

    def __init__(self, parent, on_nav, student_name: str = "",
                 on_toggle_theme=None, **kwargs):
        super().__init__(parent, width=220, fg_color=_SIDEBAR_BG,
                         corner_radius=0, border_width=1,
                         border_color=("#E2E8F0", "#27272A"), **kwargs)
        self.pack_propagate(False)
        self._on_nav  = on_nav
        self._buttons: dict[str, ctk.CTkButton] = {}
        self._active  = None

        # ── Brand ─────────────────────────────────────────────────────────────
        from ui.modern_ui_config import Spacing
        ctk.CTkLabel(self, text="SDMAS",
                     font=ModernFonts.logo(),
                     text_color=ModernColors.PRIMARY).pack(
                     pady=(Spacing.MAJOR, Spacing.XS), padx=Spacing.L, anchor="w")
        ctk.CTkLabel(self, text=student_name or "Student Portal",
                     font=ModernFonts.caption(),
                     text_color=ModernColors.TEXT_MUTED).pack(
                     padx=Spacing.L, anchor="w")
        ctk.CTkFrame(self, height=1,
                     fg_color=("#E2E8F0", "#27272A")).pack(
                     fill="x", padx=16, pady=12)

        # ── Nav buttons ───────────────────────────────────────────────────────
        for icon, label, key in _NAV:
            btn = ctk.CTkButton(
                self,
                text=f"  {icon}  {label}",
                anchor="w", height=44,
                fg_color="transparent",
                hover_color=_HOVER,
                border_width=2,
                border_color=ModernColors.PRIMARY[0],
                text_color=_IDLE_TEXT,
                font=ModernFonts.nav(),
                corner_radius=10,
                command=lambda k=key: self._click(k),
            )
            # Hover animation — capture btn and key per iteration
            def on_hover(e, b=btn):
                b.configure(fg_color="#5FA0FF")
            def on_leave(e, b=btn, k=key):
                if k != self._active:
                    b.configure(fg_color="transparent")
            btn.bind("<Enter>", on_hover)
            btn.bind("<Leave>", on_leave)
            btn.pack(fill="x", padx=10, pady=2)
            self._buttons[key] = btn

        # ── Utilities ─────────────────────────────────────────────────────────
        ctk.CTkFrame(self, height=1,
                     fg_color=("#E2E8F0", "#27272A")).pack(
                     fill="x", padx=16, pady=(12, 4))
        ctk.CTkLabel(self, text="UTILITIES",
                     font=ModernFonts.caption(),
                     text_color=ModernColors.TEXT_MUTED).pack(padx=20, anchor="w", pady=(0, 4))
        ctk.CTkButton(
            self, text="  🌙  Dark / Light",
            anchor="w", height=38,
            fg_color="transparent", hover_color=_HOVER,
            text_color=_IDLE_TEXT, font=ModernFonts.nav(),
            corner_radius=10,
            command=on_toggle_theme if on_toggle_theme else _default_toggle,
        ).pack(fill="x", padx=10, pady=2)

        # Keyboard shortcuts are registered externally via register_shortcuts()

    # ── Public ────────────────────────────────────────────────────────────────

    def register_shortcuts(self, root_window):
        """Bind Ctrl+1…5 on the actual tk root window."""
        keys = [k for _, _, k in _NAV]
        for i, k in enumerate(keys, 1):
            root_window.bind(f"<Control-Key-{i}>",
                             lambda e, key=k: self._click(key))

    def set_active(self, key: str):
        """Highlight the button for *key* without triggering on_nav."""
        if self._active:
            try:
                self._buttons[self._active].configure(
                    fg_color="transparent", text_color=_IDLE_TEXT)
            except Exception:
                pass
        self._active = key
        try:
            self._buttons[key].configure(
                fg_color=_ACTIVE_FG, text_color=_ACTIVE_TEXT)
        except Exception:
            pass

    # ── Internal ──────────────────────────────────────────────────────────────

    def _click(self, key: str):
        self.set_active(key)
        self._on_nav(key)
