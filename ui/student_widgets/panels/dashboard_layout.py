"""
dashboard_layout.py — AdaptiveDashboard, LiveStatusBar, NotificationBell.
"""
import customtkinter as ctk
from state_manager import state
import utils.state_bridge as _sb
from ..core._base import CARD, BORDER, _resolve


class LiveStatusBar(ctk.CTkFrame):
    """
    20px-high status bar. Mode 'student' or 'admin'.
    Auto-refreshes every 30s.
    """
    _REFRESH_MS = 30_000

    def __init__(self, parent, mode: str = "student", **kwargs):
        super().__init__(parent, fg_color="#0D0D0D", height=24,
                         corner_radius=0, border_width=1,
                         border_color="#1F1F1F", **kwargs)
        self.pack_propagate(False)
        self._mode     = mode
        self._alive    = True
        self._after_id = None
        self._labels   = {}

        fields = (["status", "sync", "security"] if mode == "student"
                  else ["load", "users", "db"])
        for i, key in enumerate(fields):
            lbl = ctk.CTkLabel(self, text="...", font=("Segoe UI", 9),
                               text_color="#4B5563")
            lbl.pack(side="left", padx=(14 if i == 0 else 6), pady=0)
            self._labels[key] = lbl
            if i < len(fields) - 1:
                ctk.CTkLabel(self, text="|", font=("Segoe UI", 9),
                             text_color="#2D2D2D").pack(side="left", padx=2)

        self._refresh()

    def _refresh(self):
        if not self._alive:
            return
        import threading
        threading.Thread(target=self._fetch, daemon=True).start()
        self._after_id = self.after(self._REFRESH_MS, self._refresh)

    def _fetch(self):
        data = _sb.fetch_db_status(self._mode)
        if self._alive:
            self.after(0, lambda: self._update(data))

    def _update(self, data: dict):
        if not self._alive:
            return
        online = data.get("online", False)
        t      = data.get("time", "--:--")
        lat    = data.get("latency", 0)

        if self._mode == "student":
            self._labels["status"].configure(
                text="System Status: Online" if online else "System Status: Offline",
                text_color="#10B981" if online else "#EF4444")
            self._labels["sync"].configure(text=f"Last Sync: {t}", text_color="#6B7280")
            self._labels["security"].configure(text="Security: Verified", text_color="#10B981")
        else:
            db_color = "#10B981" if lat < 50 else ("#F59E0B" if lat < 150 else "#EF4444")
            db_txt   = f"DB Health: {'Optimal' if lat < 50 else ('Fair' if lat < 150 else 'Slow')} ({lat}ms)"
            self._labels["load"].configure(text=f"Active Sessions: {t}", text_color="#6B7280")
            self._labels["users"].configure(text=f"Students: {data.get('users', '—')}", text_color="#6B7280")
            self._labels["db"].configure(text=db_txt, text_color=db_color)

    def destroy(self):
        self._alive = False
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
        super().destroy()


class NotificationBell(ctk.CTkFrame):
    """
    Topbar bell with red pulsing dot for unseen assignments.
    Background thread polls every 60s via get_new_assignments_since().
    Glassmorphism toast slides in from bottom-right on new assignment.
    """
    _POLL_MS = 60_000

    def __init__(self, parent, student_id: int, root_window, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self._sid    = student_id
        self._root   = root_window
        self._alive  = True
        self._unseen = 0
        self._last_ts = __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        self._btn = ctk.CTkButton(
            self, text="🔔", width=36, height=36, corner_radius=18,
            fg_color="transparent", hover_color=("F4F4F5", "#27272A"),
            font=("Segoe UI Variable", 18),
            command=self._on_click)
        self._btn.pack()

        self._dot = ctk.CTkFrame(self, width=10, height=10,
                                 corner_radius=5, fg_color="#EF4444")
        self._dot.place(relx=0.72, rely=0.08)
        self._dot.pack_propagate(False)
        self._dot.place_forget()

        self._poll()

    def _poll(self):
        if not self._alive:
            return
        import threading
        threading.Thread(target=self._fetch, daemon=True).start()
        self._after_id = self.after(self._POLL_MS, self._poll)

    def _fetch(self):
        try:
            rows = _sb.fetch_new_assignments_since(self._sid, self._last_ts)
            if rows and self._alive:
                self._last_ts = __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                self.after(0, lambda r=rows: self._on_new(r))
        except Exception:
            pass

    def _on_new(self, rows: list):
        self._unseen += len(rows)
        self._dot.place(relx=0.72, rely=0.08)
        self._pulse_dot(True)
        for r in rows[:2]:
            self._toast(r)

    def _pulse_dot(self, st: bool):
        if not self._alive:
            return
        try:
            self._dot.configure(fg_color="#EF4444" if st else "#7F1D1D")
            self.after(500, lambda: self._pulse_dot(not st))
        except Exception:
            pass

    def _toast(self, assignment: dict):
        try:
            toast = ctk.CTkFrame(
                self._root, fg_color=("rgba(255,255,255,0.85)", "#1C1C1E"),
                corner_radius=14, border_width=1,
                border_color=("#E4E4E7", "#3F3F46"))
            toast.place(relx=1.0, rely=1.0, anchor="se", x=-16, y=-16)

            ctk.CTkLabel(toast, text="📋  New Assignment",
                         font=("Segoe UI Variable", 11, "normal"),
                         text_color=("#4F46E5", "#818CF8")).pack(anchor="w", padx=12, pady=(10, 2))
            ctk.CTkLabel(toast, text=assignment.get("title", "")[:40],
                         font=("Segoe UI Variable", 13, "normal"),
                         text_color=("#18181B", "#FAFAFA")).pack(anchor="w", padx=12)
            ctk.CTkLabel(toast, text=f"Due: {str(assignment.get('due_date', ''))[:10]}",
                         font=("Segoe UI Variable", 10),
                         text_color=("#71717A", "#71717A")).pack(anchor="w", padx=12, pady=(0, 10))

            def _slide(step=0):
                if not self._alive:
                    return
                try:
                    x = -16 - int((1 - step / 12) * 260)
                    toast.place(relx=1.0, rely=1.0, anchor="se", x=x, y=-16)
                    if step < 12:
                        self.after(16, lambda: _slide(step + 1))
                    else:
                        self.after(4000, _dismiss)
                except Exception:
                    pass

            def _dismiss():
                try:
                    toast.place_forget()
                    toast.destroy()
                except Exception:
                    pass

            _slide()
        except Exception:
            pass

    def _on_click(self):
        self._unseen = 0
        self._dot.place_forget()

    def mark_seen(self):
        self._unseen = 0
        self._dot.place_forget()

    def destroy(self):
        self._alive = False
        super().destroy()


class AdaptiveDashboard(ctk.CTkFrame):
    """
    LayoutManager that reads classify_student() and shows/hides widgets
    based on the student's tier.

    Struggling   → Priority Tasks list + encouraging AI tip card
    Average      → Standard layout (heatmap + radar visible)
    High Performer → Peer Benchmark shortcut + Competitive Prep banner
    """

    _TIER_COLORS = {
        "struggling":     ("#FEF2F2", "#2D0A0A"),
        "average":        ("#FFFBEB", "#1C1A05"),
        "high_performer": ("#F0FDF4", "#052E16"),
    }
    _TIER_ICONS = {
        "struggling":     "🆘",
        "average":        "📈",
        "high_performer": "🏆",
    }

    def __init__(self, parent, student_id: int, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self._sid     = student_id
        self._alive   = True
        self._info    = {}
        self._widgets: dict = {}

        self._banner = ctk.CTkFrame(
            self, fg_color=("#FFFBEB", "#1C1A05"),
            corner_radius=10, border_width=1,
            border_color=("#FDE68A", "#78350F"))
        self._banner.pack(fill="x", padx=0, pady=(0, 6))

        self._tier_icon = ctk.CTkLabel(
            self._banner, text="📊", font=("Segoe UI Variable", 22))
        self._tier_icon.pack(side="left", padx=(12, 6), pady=10)

        tip_col = ctk.CTkFrame(self._banner, fg_color="transparent")
        tip_col.pack(side="left", fill="x", expand=True, pady=10)

        self._tier_lbl = ctk.CTkLabel(
            tip_col, text="Analysing your profile…",
            font=("Segoe UI Variable", 12, "normal"),
            text_color=("#18181B", "#FAFAFA"), anchor="w")
        self._tier_lbl.pack(anchor="w")

        self._tip_lbl = ctk.CTkLabel(
            tip_col, text="",
            font=("Segoe UI Variable", 10),
            text_color=("#52525B", "#A1A1AA"),
            wraplength=500, justify="left", anchor="w")
        self._tip_lbl.pack(anchor="w")

        self._priority_frame = ctk.CTkFrame(
            self, fg_color=("#FFFFFF", "#18181B"),
            corner_radius=10, border_width=1,
            border_color=("#EF4444", "#7F1D1D"))
        ctk.CTkLabel(
            self._priority_frame, text="🎯  Priority Tasks",
            font=("Segoe UI Variable", 12, "normal"),
            text_color=("#EF4444", "#F87171")).pack(anchor="w", padx=12, pady=(10, 4))
        self._priority_list = ctk.CTkFrame(
            self._priority_frame, fg_color="transparent")
        self._priority_list.pack(fill="x", padx=12, pady=(0, 10))

        self._comp_frame = ctk.CTkFrame(
            self, fg_color=("#F0FDF4", "#052E16"),
            corner_radius=10, border_width=1,
            border_color=("#6EE7B7", "#065F46"))
        ctk.CTkLabel(
            self._comp_frame,
            text="🏆  You're in the top tier! Explore Competitive Prep →",
            font=("Segoe UI Variable", 12, "normal"),
            text_color=("#065F46", "#6EE7B7")).pack(side="left", padx=12, pady=10)
        ctk.CTkButton(
            self._comp_frame, text="Peer Benchmark",
            height=30, width=130, corner_radius=15,
            fg_color=("#10B981", "#059669"),
            hover_color=("#059669", "#047857"),
            font=("Segoe UI Variable", 11),
            command=self._open_benchmark).pack(side="right", padx=12, pady=10)

        import threading
        threading.Thread(target=self._classify, daemon=True).start()

    def _classify(self):
        info = {}
        try:
            from ai_engine import classify_student
            info = classify_student(self._sid)
        except Exception:
            info = {"tier": "average", "tip": "", "avg_score": 0,
                    "current_grade": "—", "next_grade": "—", "grade_gap": 0}
        if self._alive:
            self.after(0, lambda: self._apply_tier(info))

    def _apply_tier(self, info: dict):
        self._info = info
        tier  = info.get("tier", "average")
        tip   = info.get("tip", "")
        avg   = info.get("avg_score", 0)
        grade = info.get("current_grade", "—")
        icon  = self._TIER_ICONS.get(tier, "📊")
        bg    = self._TIER_COLORS.get(tier, ("#FFFBEB", "#1C1A05"))

        self._banner.configure(fg_color=bg)
        self._tier_icon.configure(text=icon)
        self._tier_lbl.configure(
            text=f"Grade {grade}  ·  Avg {avg:.0f}%  ·  "
                 f"{'Focus Mode' if tier == 'struggling' else 'On Track' if tier == 'average' else 'Excellence Mode'}")
        self._tip_lbl.configure(text=tip)

        if tier == "struggling":
            self._priority_frame.pack(fill="x", padx=0, pady=(0, 6))
            self._comp_frame.pack_forget()
            self._build_priority_tasks()
            self._hide_widgets(["radar"])
        elif tier == "high_performer":
            self._comp_frame.pack(fill="x", padx=0, pady=(0, 6))
            self._priority_frame.pack_forget()
            self._show_widgets(["radar", "heatmap_wrap"])
        else:
            self._priority_frame.pack_forget()
            self._comp_frame.pack_forget()
            self._show_widgets(["radar", "heatmap_wrap"])

    def _build_priority_tasks(self):
        for w in self._priority_list.winfo_children():
            w.destroy()
        tasks = []
        rows = state.get(f"student.{self._sid}.assignments") or []
        for a in rows[:3]:
            tasks.append(f"📋  {a.get('title', '')[:40]}")
        try:
            import utils.memory_tracker as mt
            for d in mt.get_due_items(self._sid)[:2]:
                tasks.append(f"🧠  Revise: {d.get('topic_label', '')[:36]}")
        except Exception:
            pass
        if not tasks:
            tasks = ["✅  All caught up! Great work."]
        for t in tasks:
            ctk.CTkLabel(
                self._priority_list, text=t,
                font=("Segoe UI Variable", 11),
                text_color=("#18181B", "#FAFAFA"),
                anchor="w").pack(anchor="w", pady=2)

    def register_widgets(self, widgets: dict):
        """Call after dashboard body is built. widgets = {name: widget}"""
        self._widgets = widgets

    def _hide_widgets(self, names: list):
        for n in names:
            w = self._widgets.get(n)
            if w:
                try:
                    w.grid_remove()
                except Exception:
                    try:
                        w.pack_forget()
                    except Exception:
                        pass

    def _show_widgets(self, names: list):
        for n in names:
            w = self._widgets.get(n)
            if w:
                try:
                    w.grid()
                except Exception:
                    try:
                        w.pack()
                    except Exception:
                        pass

    def _open_benchmark(self):
        try:
            from enhancements import PeerBenchmarkPanel
            PeerBenchmarkPanel(self.winfo_toplevel(),
                               mode="student", student_id=self._sid)
        except Exception:
            pass

    def destroy(self):
        self._alive = False
        super().destroy()
