"""
recommendations.py — QuickAccessWidget + RecommendedVaultWidget.
"""
import tkinter as tk
import customtkinter as ctk
from ..core._base import CARD, BORDER, BG, _resolve


class QuickAccessWidget(ctk.CTkFrame):
    """
    Horizontal strip of starred resources from the vault.
    Each pill shows title + type badge; click opens inline PDF viewer or local file.
    """
    TYPE_COLOR = {"pdf": "#EF4444", "lecture": "#4F46E5",
                  "summary": "#10B981", "other": "#6B7280"}
    TYPE_ICON  = {"pdf": "PDF", "lecture": "VID", "summary": "AI", "other": "DOC"}

    def __init__(self, parent, student_id: int, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self._sid   = student_id
        self._alive = True

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=4, pady=(6, 2))
        ctk.CTkLabel(header, text="⭐  Quick Access",
                     font=("Segoe UI Variable", 11, "normal"),
                     text_color=("#52525B", "#A1A1AA")).pack(side="left")
        ctk.CTkButton(header, text="Vault →", width=64, height=22,
                      fg_color="transparent",
                      border_width=1, border_color=BORDER,
                      text_color=("#4F46E5", "#818CF8"),
                      font=("Segoe UI Variable", 10), corner_radius=11,
                      command=self._open_vault).pack(side="right")

        self._strip = ctk.CTkFrame(self, fg_color="transparent")
        self._strip.pack(fill="x", padx=4)

        self._load()

    def _load(self):
        import threading
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        items = []
        try:
            import resource_vault as rv
            rv.ensure_vault_tables()
            items = rv.get_starred_resources(self._sid)
        except Exception:
            pass
        if self._alive:
            self.after(0, lambda: self._render(items))

    def _render(self, items: list):
        for w in self._strip.winfo_children():
            w.destroy()

        if not items:
            ctk.CTkLabel(
                self._strip,
                text="Star resources in the Vault to pin them here",
                font=("Segoe UI Variable", 10),
                text_color=("#71717A", "#52525B")).pack(pady=6)
            return

        for res in items[:6]:
            self._pill(res)

    def _pill(self, res: dict):
        color = self.TYPE_COLOR.get(res["resource_type"], "#6B7280")
        icon  = self.TYPE_ICON.get(res["resource_type"], "DOC")

        pill = ctk.CTkFrame(self._strip, fg_color=CARD,
                            corner_radius=8, border_width=1,
                            border_color=BORDER, cursor="hand2")
        pill.pack(side="left", padx=(0, 6), pady=4)

        badge = ctk.CTkFrame(pill, fg_color=color, width=28, height=20, corner_radius=4)
        badge.pack(side="left", padx=(6, 4), pady=6)
        badge.pack_propagate(False)
        ctk.CTkLabel(badge, text=icon, font=("Segoe UI Variable", 7, "normal"),
                     text_color="white").place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(pill, text=res["title"][:18],
                     font=("Segoe UI Variable", 10),
                     text_color=("#18181B", "#FAFAFA")).pack(side="left", padx=(0, 8), pady=6)

        pill.bind("<Button-1>", lambda e, r=res: self._open(r))
        for child in pill.winfo_children():
            child.bind("<Button-1>", lambda e, r=res: self._open(r))

    def _open(self, res: dict):
        import os
        try:
            import resource_vault as rv
            rv.log_access(res["resource_id"], self._sid)
        except Exception:
            pass

        lpath = res.get("local_path", "")
        if res["resource_type"] == "pdf":
            _launch_pdf_viewer(self.winfo_toplevel(), res)
        elif lpath and os.path.exists(lpath):
            os.startfile(lpath)
        else:
            fpath = res.get("file_path", "")
            if fpath and os.path.exists(fpath):
                os.startfile(fpath)
            elif fpath.startswith("http"):
                import webbrowser
                webbrowser.open(fpath)

    def _open_vault(self):
        try:
            from enhancements import ResourceVaultPanel
            ResourceVaultPanel(self.winfo_toplevel(),
                               mode="student", student_id=self._sid)
        except Exception:
            pass

    def refresh(self):
        self._load()

    def destroy(self):
        self._alive = False
        super().destroy()


class RecommendedVaultWidget(ctk.CTkFrame):
    """
    Context-aware "Recommended for You" panel.

    Pipeline (runs in background thread):
      1. ai_engine.get_weak_subject(student_id)       → weakest subject + avg
      2. resource_vault.get_recommended_resources()   → top-3 vault items
      3. ai_engine.generate_learning_path()           → Daily Learning Path text
    """

    _RISK_COLOR  = {"critical": "#EF4444", "amber": "#F59E0B", "ok": "#10B981"}
    _TYPE_COLOR  = {"pdf": "#EF4444", "lecture": "#4F46E5",
                    "summary": "#10B981", "other": "#6B7280"}
    _TYPE_ICON   = {"pdf": "PDF", "lecture": "VID", "summary": "AI ", "other": "DOC"}
    _TYPE_ACTION = {"pdf": "👁 View", "lecture": "▶ Play",
                    "summary": "📖 Read", "other": "⬇ Save"}

    def __init__(self, parent, student_id: int, **kwargs):
        super().__init__(parent, fg_color=CARD, corner_radius=12,
                         border_width=1, border_color=BORDER, **kwargs)
        self._sid   = student_id
        self._alive = True
        self._weak  = {}
        self._recs  = []
        self._path  = ""

        self._build_skeleton()
        self._load()

    def _build_skeleton(self):
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=14, pady=(12, 6))

        ctk.CTkLabel(hdr, text="🎯  Recommended for You",
                     font=("Segoe UI Variable", 13, "normal"),
                     text_color=("#18181B", "#FAFAFA")).pack(side="left")

        self._subject_pill = ctk.CTkLabel(
            hdr, text="analysing…",
            font=("Segoe UI Variable", 10),
            text_color=("#4F46E5", "#818CF8"),
            fg_color=("#EEF2FF", "#1E1B4B"),
            corner_radius=10, padx=8, pady=3)
        self._subject_pill.pack(side="left", padx=8)

        ctk.CTkButton(hdr, text="↻", width=28, height=28,
                      fg_color="transparent",
                      border_width=1, border_color=BORDER,
                      font=("Segoe UI Variable", 13), corner_radius=14,
                      command=self._load).pack(side="right")

        ctk.CTkFrame(self, height=1, fg_color=BORDER).pack(fill="x", padx=14)

        self._body = ctk.CTkFrame(self, fg_color="transparent")
        self._body.pack(fill="both", expand=True, padx=14, pady=10)

        self._spinner = ctk.CTkLabel(
            self._body, text="⠋  Loading recommendations…",
            font=("Segoe UI Variable", 11),
            text_color=("#71717A", "#52525B"))
        self._spinner.pack(pady=20)
        self._spin_i = 0
        self._spin()

    def _spin(self):
        if not self._alive:
            return
        frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
        try:
            self._spinner.configure(
                text=f"{frames[self._spin_i % len(frames)]}  Loading recommendations…")
            self._spin_i += 1
            self.after(90, self._spin)
        except Exception:
            pass

    def _load(self):
        for w in self._body.winfo_children():
            w.destroy()
        self._spinner = ctk.CTkLabel(
            self._body, text="⠋  Loading recommendations…",
            font=("Segoe UI Variable", 11),
            text_color=("#71717A", "#52525B"))
        self._spinner.pack(pady=20)
        self._spin_i = 0
        self._spin()
        self._subject_pill.configure(text="analysing…")

        import threading
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        weak, recs, path = {}, [], ""
        try:
            from ai_engine import get_weak_subject, generate_learning_path
            import resource_vault as rv
            weak = get_weak_subject(self._sid)
            if "error" not in weak:
                recs = rv.get_recommended_resources(
                    self._sid, weak["subject_name"], limit=3)
                path = generate_learning_path(
                    recs, weak["subject_name"], weak.get("avg_score", 0))
            else:
                path = "📚 No score data yet — complete some assessments first."
        except Exception as exc:
            weak = {"error": str(exc)}
            path = "⚠ Could not load recommendations."

        if self._alive:
            self.after(0, lambda: self._render(weak, recs, path))

    def _render(self, weak: dict, recs: list, path: str):
        self._weak = weak
        self._recs = recs
        self._path = path

        for w in self._body.winfo_children():
            w.destroy()

        if "error" not in weak:
            avg   = weak.get("avg_score", 0)
            color = "#EF4444" if avg < 40 else "#F59E0B" if avg < 60 else "#10B981"
            bg    = "#FEF2F2" if avg < 40 else "#FFFBEB" if avg < 60 else "#F0FDF4"
            bg_d  = "#2D0A0A" if avg < 40 else "#1C1A05" if avg < 60 else "#052E16"
            self._subject_pill.configure(
                text=f"⚠ Weakest: {weak['subject_name']} ({avg:.0f}%)",
                text_color=color, fg_color=(bg, bg_d))
        else:
            self._subject_pill.configure(
                text="No data", text_color=("#71717A", "#52525B"),
                fg_color=("#F4F4F5", "#27272A"))

        path_card = ctk.CTkFrame(
            self._body, fg_color=("#F0F9FF", "#0C1A2E"),
            corner_radius=10, border_width=1,
            border_color=("#BAE6FD", "#1E3A5F"))
        path_card.pack(fill="x", pady=(0, 10))

        dot_col = ctk.CTkFrame(path_card, fg_color="transparent", width=28)
        dot_col.pack(side="left", padx=(10, 0), pady=10)
        dot_col.pack_propagate(False)
        self._ai_dot = ctk.CTkFrame(dot_col, width=10, height=10,
                                    corner_radius=5,
                                    fg_color=("#4F46E5", "#6366F1"))
        self._ai_dot.place(relx=0.5, rely=0.5, anchor="center")
        self._pulse_dot(True)

        ctk.CTkLabel(
            path_card, text=path,
            font=("Segoe UI Variable", 10),
            text_color=("#1E3A5F", "#BAE6FD"),
            justify="left", anchor="w",
            wraplength=460).pack(side="left", padx=(6, 12), pady=10, fill="x", expand=True)

        ctk.CTkFrame(self._body, height=1, fg_color=BORDER).pack(fill="x", pady=(0, 8))

        if not recs:
            ctk.CTkLabel(
                self._body,
                text="No vault resources found for this subject yet.\n"
                     "Ask your teacher to upload materials.",
                font=("Segoe UI Variable", 11),
                text_color=("#71717A", "#52525B"),
                justify="center").pack(pady=10)
            return

        cards_row = ctk.CTkFrame(self._body, fg_color="transparent")
        cards_row.pack(fill="x")
        for col in range(3):
            cards_row.grid_columnconfigure(col, weight=1)

        for i, res in enumerate(recs[:3]):
            self._resource_card(cards_row, res, col=i)

    def _resource_card(self, parent, res: dict, col: int):
        rtype      = res.get("resource_type", "other")
        color      = self._TYPE_COLOR.get(rtype, "#6B7280")
        icon       = self._TYPE_ICON.get(rtype, "DOC")
        action_lbl = self._TYPE_ACTION.get(rtype, "⬇ Save")

        card = ctk.CTkFrame(parent, fg_color=("#FAFAFA", "#18181B"),
                            corner_radius=10, border_width=1, border_color=BORDER)
        card.grid(row=0, column=col, sticky="nsew", padx=(0, 6) if col < 2 else 0)
        card.grid_columnconfigure(0, weight=1)

        badge_row = ctk.CTkFrame(card, fg_color="transparent")
        badge_row.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 4))
        badge = ctk.CTkFrame(badge_row, fg_color=color, width=32, height=20, corner_radius=4)
        badge.pack(side="left")
        badge.pack_propagate(False)
        ctk.CTkLabel(badge, text=icon, font=("Segoe UI Variable", 7, "normal"),
                     text_color="white").place(relx=0.5, rely=0.5, anchor="center")
        ctk.CTkLabel(badge_row, text=res.get("subject", "")[:14],
                     font=("Segoe UI Variable", 9),
                     text_color=("#71717A", "#52525B")).pack(side="left", padx=6)

        ctk.CTkLabel(card, text=res["title"],
                     font=("Segoe UI Variable", 11, "normal"),
                     text_color=("#18181B", "#FAFAFA"),
                     wraplength=150, justify="left", anchor="w"
                     ).grid(row=1, column=0, sticky="w", padx=10, pady=(0, 8))

        ctk.CTkButton(
            card, text=action_lbl, height=28, corner_radius=8,
            fg_color=(color, color),
            hover_color=("#4338CA", "#4338CA") if rtype == "lecture" else (color, color),
            text_color="white",
            font=("Segoe UI Variable", 10),
            command=lambda r=res: self._open_resource(r)
        ).grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 10))

    def _open_resource(self, res: dict):
        import os
        try:
            import resource_vault as rv
            rv.log_access(res["resource_id"], self._sid)
        except Exception:
            pass

        rtype = res.get("resource_type", "other")
        lpath = res.get("local_path", "")
        fpath = res.get("file_path", "")

        if rtype == "pdf":
            _launch_pdf_viewer(self.winfo_toplevel(), res)
            return

        if lpath and os.path.exists(lpath):
            os.startfile(lpath)
        elif fpath and os.path.exists(fpath):
            os.startfile(fpath)
        elif fpath.startswith("http"):
            import webbrowser
            webbrowser.open(fpath)
        else:
            try:
                import resource_vault as rv
                rv.download_resource(res, self._sid,
                                     on_done=lambda ok, p: (
                                         os.startfile(p) if ok and p else None))
            except Exception:
                pass

    def _pulse_dot(self, st: bool):
        if not self._alive:
            return
        try:
            self._ai_dot.configure(
                fg_color=("#4F46E5", "#6366F1") if st else ("#C7D2FE", "#312E81"))
            self.after(700, lambda: self._pulse_dot(not st))
        except Exception:
            pass

    def destroy(self):
        self._alive = False
        super().destroy()


# ── Shared PDF viewer (used by both QuickAccessWidget and RecommendedVaultWidget) ──

def _launch_pdf_viewer(parent, res: dict):
    """Open a CTkToplevel PDF viewer for the given resource dict."""
    import os
    path = res.get("local_path") or res.get("file_path", "")
    if not path or not os.path.exists(path):
        try:
            import resource_vault as rv
            rv.download_resource(
                res, None,
                on_done=lambda ok, p: (
                    parent.after(0, lambda: _launch_pdf_viewer(parent, {**res, "local_path": p}))
                    if ok else None))
        except Exception:
            pass
        return

    try:
        import fitz
    except ImportError:
        os.startfile(path)
        return

    import io
    from PIL import Image, ImageTk

    viewer = ctk.CTkToplevel(parent)
    viewer.title(f"PDF — {res['title']}")
    viewer.geometry("780x900")
    viewer.configure(fg_color=_resolve(BG))
    viewer.attributes("-topmost", True)
    viewer.update_idletasks()
    sw, sh = viewer.winfo_screenwidth(), viewer.winfo_screenheight()
    viewer.geometry(f"+{(sw - 780) // 2}+{(sh - 900) // 2}")

    doc   = fitz.open(path)
    pstate = {"page": 0, "zoom": 1.5, "total": len(doc)}

    toolbar = ctk.CTkFrame(viewer, fg_color=_resolve(CARD), corner_radius=0, height=44)
    toolbar.pack(fill="x")
    toolbar.pack_propagate(False)

    page_lbl = ctk.CTkLabel(toolbar, text="",
                             font=("Segoe UI Variable", 11),
                             text_color=("#52525B", "#A1A1AA"))
    page_lbl.pack(side="left", padx=12)

    frame  = ctk.CTkFrame(viewer, fg_color="#1A1A1A", corner_radius=0)
    frame.pack(fill="both", expand=True)
    canvas = tk.Canvas(frame, bg="#1A1A1A", highlightthickness=0)
    vsb = tk.Scrollbar(frame, orient="vertical",   command=canvas.yview)
    hsb = tk.Scrollbar(frame, orient="horizontal", command=canvas.xview)
    canvas.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
    vsb.pack(side="right",  fill="y")
    hsb.pack(side="bottom", fill="x")
    canvas.pack(fill="both", expand=True)
    canvas.bind("<MouseWheel>",
                lambda e: canvas.yview_scroll(int(-1 * (e.delta / 120)), "units"))

    def _render(pg):
        pg = max(0, min(pstate["total"] - 1, pg))
        pstate["page"] = pg
        mat = fitz.Matrix(pstate["zoom"], pstate["zoom"])
        pix = doc[pg].get_pixmap(matrix=mat, alpha=False)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        tk_img = ImageTk.PhotoImage(img)
        canvas.delete("all")
        canvas.configure(scrollregion=(0, 0, img.width, img.height))
        canvas.create_image(0, 0, anchor="nw", image=tk_img)
        canvas._tk_img = tk_img
        page_lbl.configure(
            text=f"Page {pg + 1}/{pstate['total']}  |  {int(pstate['zoom'] * 100)}%")

    for txt, cmd in [
        ("◀", lambda: _render(pstate["page"] - 1)),
        ("▶", lambda: _render(pstate["page"] + 1)),
        ("＋", lambda: [pstate.update(zoom=min(4.0, pstate["zoom"] + 0.25)), _render(pstate["page"])]),
        ("－", lambda: [pstate.update(zoom=max(0.5, pstate["zoom"] - 0.25)), _render(pstate["page"])]),
    ]:
        ctk.CTkButton(toolbar, text=txt, width=36, height=30, corner_radius=8,
                      fg_color=("#F4F4F5", "#27272A"),
                      hover_color=("#4F46E5", "#6366F1"),
                      font=("Segoe UI Variable", 13),
                      command=cmd).pack(side="left", padx=3, pady=7)

    ctk.CTkButton(toolbar, text="✕", width=36, height=30, corner_radius=8,
                  fg_color="transparent", border_width=1, border_color=BORDER,
                  font=("Segoe UI Variable", 11),
                  command=viewer.destroy).pack(side="right", padx=12, pady=7)

    _render(0)
