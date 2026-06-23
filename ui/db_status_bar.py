# ui/db_status_bar.py
"""
DBStatusBar — attaches a slim status strip to the bottom of any CTk window.

States
------
mysql  → bar is invisible (zero height, no layout impact)
sqlite → amber "⚠️ Running in Local Offline Mode" strip with retry button
none   → red  "✕ Database Unavailable" strip with retry button

Usage (call once after the dashboard frame is packed):
    from ui.db_status_bar import DBStatusBar
    DBStatusBar.attach(root_window)
"""

import threading
import customtkinter as ctk
from core import db_state


# ── visual constants ──────────────────────────────────────────────────────────
_COLORS = {
    "sqlite": {
        "bg":        ("#FEF3C7", "#292213"),   # amber tint
        "border":    ("#D97706", "#B45309"),
        "dot":       "#D97706",
        "text":      ("#92400E", "#FCD34D"),
        "btn_fg":    ("#D97706", "#B45309"),
        "btn_hover": ("#B45309", "#92400E"),
        "label":     "⚠️  Running in Local Offline Mode  —  changes are saved locally",
    },
    "none": {
        "bg":        ("#FEE2E2", "#2A1010"),
        "border":    ("#DC2626", "#991B1B"),
        "dot":       "#DC2626",
        "text":      ("#991B1B", "#FCA5A5"),
        "btn_fg":    ("#DC2626", "#991B1B"),
        "btn_hover": ("#991B1B", "#7F1D1D"),
        "label":     "✕  Database Unavailable  —  read-only mode",
    },
}
_BAR_HEIGHT = 32   # px when visible
_RETRY_DELAY = 30  # seconds between auto-retry polls


class DBStatusBar:
    """Singleton — call DBStatusBar.attach(window) once per root window."""

    _instance: "DBStatusBar | None" = None

    def __init__(self, window: ctk.CTk) -> None:
        self._window  = window
        self._visible = False
        self._mode    = db_state.get_mode()

        # ── outer container always packed at the bottom ───────────────────────
        self._bar = ctk.CTkFrame(
            window,
            height=0,
            corner_radius=0,
            fg_color="transparent",
            border_width=0,
        )
        self._bar.pack(side="bottom", fill="x")
        self._bar.pack_propagate(False)

        # ── inner row (built lazily on first non-mysql state) ─────────────────
        self._inner: ctk.CTkFrame | None = None

        db_state.subscribe(self._on_mode_change)

        # reflect current state immediately (handles SQLite set before UI loads)
        current = db_state.get_mode()
        if current != "mysql":
            self._window.after(200, lambda: self._on_mode_change(current))

    # ── public ────────────────────────────────────────────────────────────────

    @classmethod
    def attach(cls, window: ctk.CTk) -> "DBStatusBar":
        """Idempotent — safe to call multiple times on the same window."""
        if cls._instance is None:
            cls._instance = cls(window)
        return cls._instance

    @classmethod
    def detach(cls) -> None:
        """Remove the bar (e.g. on logout)."""
        if cls._instance:
            try:
                db_state.unsubscribe(cls._instance._on_mode_change)
                cls._instance._bar.destroy()
            except Exception:
                pass
            cls._instance = None

    # ── private ───────────────────────────────────────────────────────────────

    def _on_mode_change(self, mode: str) -> None:
        """Always called on the Tkinter thread via after()."""
        self._mode = mode
        self._window.after(0, lambda m=mode: self._render(m))

    def _render(self, mode: str) -> None:
        try:
            if mode == "mysql":
                self._hide()
            else:
                self._show(mode)
        except Exception:
            pass

    def _hide(self) -> None:
        if not self._visible:
            return
        self._visible = False
        self._bar.configure(height=0, fg_color="transparent", border_width=0)
        if self._inner:
            self._inner.pack_forget()
        self._animate_height(target=0)

    def _show(self, mode: str) -> None:
        cfg = _COLORS[mode]

        if self._inner is None:
            self._inner = ctk.CTkFrame(self._bar, fg_color="transparent", corner_radius=0)
            self._inner.pack(fill="both", expand=True, padx=0, pady=0)

            # pulsing dot
            self._dot = ctk.CTkFrame(
                self._inner, width=8, height=8,
                corner_radius=4, fg_color=cfg["dot"])
            self._dot.pack(side="left", padx=(14, 6), pady=0)
            self._dot.pack_propagate(False)

            # message label
            self._lbl = ctk.CTkLabel(
                self._inner, text=cfg["label"],
                font=("Segoe UI Variable", 11),
                text_color=cfg["text"],
                anchor="w")
            self._lbl.pack(side="left", padx=(0, 16), pady=0)

            # retry button
            self._btn = ctk.CTkButton(
                self._inner,
                text="Retry MySQL",
                width=90, height=22,
                corner_radius=11,
                font=("Segoe UI Variable", 10),
                fg_color=cfg["btn_fg"],
                hover_color=cfg["btn_hover"],
                text_color=("#FFFFFF", "#FFFFFF"),
                command=self._retry_mysql,
            )
            self._btn.pack(side="right", padx=14, pady=5)

            # dismiss button
            ctk.CTkButton(
                self._inner,
                text="✕",
                width=22, height=22,
                corner_radius=11,
                font=("Segoe UI Variable", 11),
                fg_color="transparent",
                hover_color=(cfg["bg"][0], cfg["bg"][1]),
                text_color=cfg["text"],
                command=self._dismiss,
            ).pack(side="right", padx=(0, 4), pady=5)

        else:
            # update colours if mode changed (sqlite → none or vice-versa)
            self._dot.configure(fg_color=cfg["dot"])
            self._lbl.configure(text=cfg["label"], text_color=cfg["text"])
            self._btn.configure(fg_color=cfg["btn_fg"], hover_color=cfg["btn_hover"])
            self._inner.pack(fill="both", expand=True)

        self._bar.configure(
            fg_color=cfg["bg"],
            border_width=1,
        )

        if not self._visible:
            self._visible = True
            self._animate_height(target=_BAR_HEIGHT)
            self._pulse_dot()
            self._schedule_auto_retry()

    def _animate_height(self, target: int, step: int = 0, steps: int = 8) -> None:
        try:
            current = self._bar.winfo_height()
            new_h = current + (target - current) * (step + 1) // steps
            self._bar.configure(height=max(0, new_h))
            if step < steps - 1:
                self._window.after(14, lambda: self._animate_height(target, step + 1, steps))
        except Exception:
            pass

    def _pulse_dot(self, bright: bool = True) -> None:
        if not self._visible or not self._inner:
            return
        cfg = _COLORS.get(self._mode, _COLORS["sqlite"])
        try:
            self._dot.configure(
                fg_color=cfg["dot"] if bright else ("#78350F", "#78350F"))
            self._window.after(700, lambda: self._pulse_dot(not bright))
        except Exception:
            pass

    def _dismiss(self) -> None:
        """Hide bar until next mode change (doesn't retry)."""
        self._hide()

    def _retry_mysql(self) -> None:
        """Non-blocking — attempts a fresh MySQL connection in a thread."""
        try:
            self._btn.configure(text="Retrying…", state="disabled")
        except Exception:
            pass

        def _attempt() -> None:
            try:
                from core.config import reset_pool, get_pool
                reset_pool()
                pool = get_pool()
                if pool:
                    conn = pool.get_connection()
                    conn.close()
                    db_state.set_mode("mysql")
                    self._window.after(0, lambda: self._on_retry_success())
                    return
            except Exception:
                pass
            # also try direct connect
            try:
                import mysql.connector
                from core.config import DB_CONFIG
                cfg = {k: v for k, v in DB_CONFIG.items() if k != "connection_timeout"}
                conn = mysql.connector.connect(
                    connection_timeout=DB_CONFIG.get("connection_timeout", 10), **cfg)
                conn.close()
                db_state.set_mode("mysql")
                self._window.after(0, lambda: self._on_retry_success())
                return
            except Exception:
                pass
            self._window.after(0, lambda: self._on_retry_fail())

        threading.Thread(target=_attempt, daemon=True).start()

    def _on_retry_success(self) -> None:
        try:
            self._btn.configure(text="Connected!", state="normal",
                                 fg_color=("#059669", "#065F46"))
            self._watch_sync()
        except Exception:
            pass

    def _watch_sync(self) -> None:
        """Poll sync_engine.progress every 400 ms; update label; hide when done."""
        try:
            from core.sync_engine import progress as sp
            if sp.running:
                self._lbl.configure(
                    text=(f"Syncing offline data to MySQL  "
                          f"{sp.synced}/{sp.total} rows"
                          f"  (table: {sp.table or '...'})  "))
                self._window.after(400, self._watch_sync)
            elif sp.done and not sp.error:
                if sp.synced > 0:
                    self._lbl.configure(
                        text=f"Sync complete — {sp.synced} rows pushed to MySQL")
                self._window.after(3000, self._hide)
            elif sp.done and sp.error:
                self._lbl.configure(
                    text=f"Sync error: {sp.error[:60]}")
                self._window.after(5000, self._hide)
            else:
                self._window.after(1500, self._hide)
        except Exception:
            self._window.after(1500, self._hide)

    def _on_retry_fail(self) -> None:
        try:
            self._btn.configure(text="Retry MySQL", state="normal")
        except Exception:
            pass

    def _schedule_auto_retry(self) -> None:
        """Silently poll every 30 s while in offline mode."""
        def _poll() -> None:
            if db_state.get_mode() == "mysql":
                return  # already recovered
            self._retry_mysql()
            if self._visible:
                self._window.after(_RETRY_DELAY * 1000, _poll)
        self._window.after(_RETRY_DELAY * 1000, _poll)
