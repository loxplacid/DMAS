"""
question_paper_bank.py
Previous Question Paper Bank — Feature 11.

Layout
------
  ┌─────────────────────────────────────────────────────────────┐
  │  📄 Question Paper Bank          [Subject ▾]  [Upload] (A/T)│
  │  ─────────────────────────────────────────────────────────  │
  │  🔍 Search…                                                  │
  │  ─────────────────────────────────────────────────────────  │
  │  [card] [card] [card] …  (scrollable grid)                  │
  └─────────────────────────────────────────────────────────────┘

Storage: PDFs live in  <project_root>/assets/papers/
         DB stores only the relative path string.
"""
from __future__ import annotations
import os
import shutil
import threading
import tkinter as tk
import customtkinter as ctk
import core.data_manager as dm

# ── Constants ─────────────────────────────────────────────────────────────────

_ROOT      = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PAPERS_DIR = os.path.join(_ROOT, "assets", "papers")

_CARD  = ("#FFFFFF", "#161616")
_BG    = ("#FAFAFA", "#0A0A0A")
_BORDER = ("#E4E4E7", "#2D2D2D")

_EXAM_TYPES = ["Board", "Mid-Term", "Pre-Board", "Unit Test", "Mock", "Other"]
_SUBJECTS   = ["All Subjects", "Mathematics", "Physics", "Chemistry",
               "Biology", "English", "History", "Geography",
               "Computer Science", "Economics", "Other"]


def _resolve(color):
    if isinstance(color, tuple):
        return color[0] if ctk.get_appearance_mode() == "Light" else color[1]
    return color


def _ensure_papers_dir():
    os.makedirs(_PAPERS_DIR, exist_ok=True)


# ── Main Panel ────────────────────────────────────────────────────────────────

class QuestionPaperBank(ctk.CTkToplevel):
    """
    Standalone Toplevel window for the Question Paper Bank.

    role : "student" | "teacher" | "admin"
    user_id : uploader id (used when adding papers)
    """

    _COLS = 3   # cards per row

    def __init__(self, parent, role: str = "student", user_id: int = None):
        super().__init__(parent)
        self.title("📄  Question Paper Bank")
        self.geometry("920x640")
        self.resizable(True, True)
        self.configure(fg_color=_resolve(_BG))
        self.attributes("-topmost", True)

        self._role    = role
        self._uid     = user_id
        self._papers  = []          # full list from DB
        self._alive   = True

        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw-920)//2}+{(sh-640)//2}")

        dm.ensure_papers_table()
        _ensure_papers_dir()

        self._build()
        self._load()

    # ── Layout ────────────────────────────────────────────────────────────────

    def _build(self):
        root = ctk.CTkFrame(self, fg_color=_resolve(_BG), corner_radius=0)
        root.pack(fill="both", expand=True)
        root.grid_rowconfigure(2, weight=1)
        root.grid_columnconfigure(0, weight=1)

        # ── Header ────────────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(root, fg_color=("#4F46E5", "#4F46E5"),
                           corner_radius=0, height=56)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(hdr, text="📄  Question Paper Bank",
                     font=("Segoe UI Variable", 16, "normal"),
                     text_color="white").pack(side="left", padx=18, pady=14)

        # Subject filter
        self._subj_var = tk.StringVar(value="All Subjects")
        subj_menu = ctk.CTkOptionMenu(
            hdr, variable=self._subj_var,
            values=_SUBJECTS,
            width=160, height=32,
            fg_color=("#6366F1", "#6366F1"),
            button_color=("#4F46E5", "#4F46E5"),
            button_hover_color=("#4338CA", "#4338CA"),
            text_color="white",
            font=("Segoe UI Variable", 11),
            command=lambda _: self._apply_filter())
        subj_menu.pack(side="right", padx=(0, 8), pady=12)

        if self._role in ("admin", "teacher"):
            ctk.CTkButton(
                hdr, text="⬆  Upload Paper",
                width=130, height=32,
                fg_color="white", text_color="#4F46E5",
                hover_color="#EEF2FF",
                font=("Segoe UI Variable", 11, "normal"),
                command=self._upload_dialog
            ).pack(side="right", padx=(0, 6), pady=12)

        # ── Search bar ────────────────────────────────────────────────────────
        search_bar = ctk.CTkFrame(root, fg_color=_resolve(_CARD),
                                  corner_radius=0, height=48,
                                  border_width=1, border_color=_BORDER)
        search_bar.grid(row=1, column=0, sticky="ew")
        search_bar.grid_propagate(False)
        search_bar.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(search_bar, text="🔍",
                     font=("Segoe UI Variable", 16),
                     text_color=("#9CA3AF", "#52525B")).grid(
            row=0, column=0, padx=(14, 4), pady=10)

        self._search_var = tk.StringVar()
        self._search_var.trace_add("write", lambda *_: self._apply_filter())
        ctk.CTkEntry(
            search_bar,
            textvariable=self._search_var,
            placeholder_text="Search by title, subject, year, exam type…",
            border_width=0,
            fg_color="transparent",
            font=("Segoe UI Variable", 13),
            text_color=("#18181B", "#FAFAFA")
        ).grid(row=0, column=1, sticky="ew", padx=(0, 14), pady=8)

        # ── Scrollable card grid ───────────────────────────────────────────────
        self._scroll = ctk.CTkScrollableFrame(
            root, fg_color=_resolve(_BG),
            scrollbar_button_color=_BORDER,
            scrollbar_button_hover_color=("#52525B", "#A1A1AA"))
        self._scroll.grid(row=2, column=0, sticky="nsew", padx=0, pady=0)
        for c in range(self._COLS):
            self._scroll.grid_columnconfigure(c, weight=1)

        # ── Status bar ────────────────────────────────────────────────────────
        self._status = ctk.CTkLabel(
            root, text="Loading…",
            font=("Segoe UI Variable", 9),
            text_color=("#71717A", "#52525B"))
        self._status.grid(row=3, column=0, sticky="w", padx=14, pady=(2, 6))

    # ── Data loading ──────────────────────────────────────────────────────────

    def _load(self):
        self._status.configure(text="Loading papers…")
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        papers = dm.get_papers()
        if self._alive:
            self.after(0, lambda: self._post_load(papers))

    def _post_load(self, papers: list):
        self._papers = papers
        self._apply_filter()

    # ── Filter & render ───────────────────────────────────────────────────────

    def _apply_filter(self):
        kw    = self._search_var.get().strip().lower()
        subj  = self._subj_var.get()

        filtered = []
        for p in self._papers:
            if subj != "All Subjects" and p.get("subject", "") != subj:
                continue
            if kw:
                haystack = " ".join([
                    str(p.get("title", "")),
                    str(p.get("subject", "")),
                    str(p.get("year", "")),
                    str(p.get("exam_type", "")),
                ]).lower()
                if kw not in haystack:
                    continue
            filtered.append(p)

        self._render(filtered)

    def _render(self, papers: list):
        for w in self._scroll.winfo_children():
            w.destroy()

        if not papers:
            ctk.CTkLabel(
                self._scroll,
                text="No papers found.\n"
                     + ("Upload a paper to get started." if self._role != "student"
                        else "Ask your teacher to upload papers."),
                font=("Segoe UI Variable", 13),
                text_color=("#71717A", "#52525B"),
                justify="center"
            ).grid(row=0, column=0, columnspan=self._COLS, pady=60)
            self._status.configure(text="0 papers")
            return

        for i, paper in enumerate(papers):
            self._paper_card(paper, row=i // self._COLS, col=i % self._COLS)

        self._status.configure(
            text=f"{len(papers)} paper{'s' if len(papers) != 1 else ''} found")

    # ── Paper card ────────────────────────────────────────────────────────────

    def _paper_card(self, p: dict, row: int, col: int):
        exists = os.path.exists(p.get("file_path", ""))

        card = ctk.CTkFrame(
            self._scroll,
            fg_color=_resolve(_CARD),
            corner_radius=12,
            border_width=1,
            border_color=_BORDER,
            cursor="hand2")
        card.grid(row=row, column=col, sticky="nsew", padx=8, pady=8)
        card.grid_columnconfigure(0, weight=1)

        # Top colour strip by exam type
        _TYPE_COLOR = {
            "Board":     "#4F46E5",
            "Pre-Board": "#7C3AED",
            "Mid-Term":  "#0891B2",
            "Unit Test": "#059669",
            "Mock":      "#D97706",
        }
        strip_color = _TYPE_COLOR.get(p.get("exam_type", ""), "#6B7280")
        strip = ctk.CTkFrame(card, height=4, fg_color=strip_color,
                             corner_radius=0)
        strip.grid(row=0, column=0, sticky="ew")

        # Exam type badge
        badge_row = ctk.CTkFrame(card, fg_color="transparent")
        badge_row.grid(row=1, column=0, sticky="ew", padx=12, pady=(10, 4))

        badge = ctk.CTkFrame(badge_row, fg_color=strip_color,
                             corner_radius=6, height=22)
        badge.pack(side="left")
        badge.pack_propagate(False)
        ctk.CTkLabel(badge,
                     text=p.get("exam_type", "Paper"),
                     font=("Segoe UI Variable", 9),
                     text_color="white",
                     padx=8).pack(expand=True)

        year = p.get("year")
        if year:
            ctk.CTkLabel(badge_row,
                         text=str(year),
                         font=("Segoe UI Variable", 10),
                         text_color=("#9CA3AF", "#52525B")).pack(
                side="right")

        # Title
        ctk.CTkLabel(card,
                     text=p.get("title", "Untitled"),
                     font=("Segoe UI Variable", 12, "normal"),
                     text_color=("#18181B", "#FAFAFA"),
                     wraplength=240, justify="left", anchor="w"
                     ).grid(row=2, column=0, sticky="w", padx=12, pady=(0, 4))

        # Subject
        ctk.CTkLabel(card,
                     text=p.get("subject", "General"),
                     font=("Segoe UI Variable", 10),
                     text_color=("#6B7280", "#71717A"),
                     anchor="w"
                     ).grid(row=3, column=0, sticky="w", padx=12, pady=(0, 10))

        # Action buttons
        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.grid(row=4, column=0, sticky="ew", padx=10, pady=(0, 10))

        if exists:
            ctk.CTkButton(
                btn_row, text="👁  Open",
                height=30, corner_radius=15,
                fg_color=("#4F46E5", "#6366F1"),
                hover_color=("#4338CA", "#4F46E5"),
                font=("Segoe UI Variable", 11),
                command=lambda fp=p["file_path"]: self._open_paper(fp)
            ).pack(side="left", padx=(0, 6))
        else:
            ctk.CTkLabel(btn_row, text="⚠ File missing",
                         font=("Segoe UI Variable", 10),
                         text_color="#EF4444").pack(side="left")

        if self._role in ("admin", "teacher"):
            ctk.CTkButton(
                btn_row, text="🗑",
                width=30, height=30, corner_radius=15,
                fg_color="transparent",
                border_width=1, border_color="#EF4444",
                text_color="#EF4444",
                hover_color=("#FEF2F2", "#2D0A0A"),
                font=("Segoe UI Variable", 12),
                command=lambda pid=p["id"]: self._delete_paper(pid)
            ).pack(side="right")

        # Click whole card to open
        if exists:
            for widget in [card, strip, badge_row]:
                widget.bind("<Button-1>",
                            lambda e, fp=p["file_path"]: self._open_paper(fp))

    # ── Open paper ────────────────────────────────────────────────────────────

    def _open_paper(self, file_path: str):
        if not os.path.exists(file_path):
            from tkinter import messagebox
            messagebox.showerror("File Not Found",
                                 f"Cannot find:\n{file_path}", parent=self)
            return
        # Try inline PDF viewer first, fall back to OS open
        try:
            import fitz  # PyMuPDF
            _PDFViewer(self, file_path)
        except ImportError:
            os.startfile(file_path)

    # ── Delete paper ──────────────────────────────────────────────────────────

    def _delete_paper(self, paper_id: int):
        from tkinter import messagebox
        if not messagebox.askyesno("Delete Paper",
                                   "Delete this paper record?\n"
                                   "(The file on disk will also be removed.)",
                                   parent=self):
            return
        file_path = dm.delete_paper(paper_id)
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass
        self._load()

    # ── Upload dialog ─────────────────────────────────────────────────────────

    def _upload_dialog(self):
        import tkinter.filedialog as fd
        src = fd.askopenfilename(
            title="Select Question Paper (PDF)",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
            parent=self)
        if not src:
            return

        win = ctk.CTkToplevel(self)
        win.title("Upload Question Paper")
        win.geometry("460x360")
        win.resizable(False, False)
        win.grab_set()
        win.attributes("-topmost", True)
        win.update_idletasks()
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        win.geometry(f"+{(sw-460)//2}+{(sh-360)//2}")

        f = ctk.CTkFrame(win, fg_color="transparent")
        f.pack(fill="both", expand=True, padx=24, pady=20)
        f.grid_columnconfigure(1, weight=1)

        def _row(label, r, default=""):
            ctk.CTkLabel(f, text=label, font=("Segoe UI Variable", 11),
                         anchor="w").grid(row=r, column=0, sticky="w",
                                          padx=(0, 10), pady=6)
            e = ctk.CTkEntry(f, font=("Segoe UI Variable", 11))
            e.insert(0, default)
            e.grid(row=r, column=1, sticky="ew", pady=6)
            return e

        import os as _os
        default_title = _os.path.splitext(_os.path.basename(src))[0]
        e_title = _row("Title:",     0, default_title)
        e_year  = _row("Year:",      1, "")

        # Subject dropdown
        ctk.CTkLabel(f, text="Subject:", font=("Segoe UI Variable", 11),
                     anchor="w").grid(row=2, column=0, sticky="w",
                                      padx=(0, 10), pady=6)
        subj_var = tk.StringVar(value="Mathematics")
        ctk.CTkOptionMenu(f, variable=subj_var,
                          values=_SUBJECTS[1:],   # skip "All Subjects"
                          font=("Segoe UI Variable", 11)
                          ).grid(row=2, column=1, sticky="ew", pady=6)

        # Exam type dropdown
        ctk.CTkLabel(f, text="Exam Type:", font=("Segoe UI Variable", 11),
                     anchor="w").grid(row=3, column=0, sticky="w",
                                      padx=(0, 10), pady=6)
        type_var = tk.StringVar(value="Board")
        ctk.CTkOptionMenu(f, variable=type_var,
                          values=_EXAM_TYPES,
                          font=("Segoe UI Variable", 11)
                          ).grid(row=3, column=1, sticky="ew", pady=6)

        status_lbl = ctk.CTkLabel(f, text="", font=("Segoe UI Variable", 10))
        status_lbl.grid(row=4, column=0, columnspan=2, pady=6)

        def _do_upload():
            title = e_title.get().strip() or default_title
            try:
                year = int(e_year.get().strip()) if e_year.get().strip() else None
            except ValueError:
                status_lbl.configure(text="Year must be a number.",
                                     text_color="#EF4444")
                return

            _ensure_papers_dir()
            # Copy file to assets/papers/ with a safe name
            safe = "".join(c if c.isalnum() or c in "._- " else "_"
                           for c in title)[:60]
            ext  = _os.path.splitext(src)[1] or ".pdf"
            dest = _os.path.join(_PAPERS_DIR, f"{safe}{ext}")
            # Avoid overwrite
            counter = 1
            while _os.path.exists(dest):
                dest = _os.path.join(_PAPERS_DIR, f"{safe}_{counter}{ext}")
                counter += 1

            try:
                shutil.copy2(src, dest)
            except Exception as e:
                status_lbl.configure(text=f"Copy failed: {e}",
                                     text_color="#EF4444")
                return

            pid = dm.add_paper(
                title=title,
                subject=subj_var.get(),
                year=year,
                exam_type=type_var.get(),
                file_path=dest,
                uploaded_by=self._uid)

            if pid:
                status_lbl.configure(
                    text=f"✓ Uploaded successfully (ID {pid})",
                    text_color="#10B981")
                self.after(800, lambda: (win.destroy(), self._load()))
            else:
                status_lbl.configure(text="DB insert failed.",
                                     text_color="#EF4444")

        ctk.CTkButton(f, text="Upload", height=38, corner_radius=19,
                      fg_color=("#4F46E5", "#6366F1"),
                      hover_color=("#4338CA", "#4F46E5"),
                      font=("Segoe UI Variable", 13, "normal"),
                      command=_do_upload
                      ).grid(row=5, column=0, columnspan=2,
                             sticky="ew", pady=(8, 0))

    def destroy(self):
        self._alive = False
        super().destroy()


# ── Inline PDF Viewer ─────────────────────────────────────────────────────────

class _PDFViewer(ctk.CTkToplevel):
    """Lightweight PDF viewer using PyMuPDF (fitz). Falls back to os.startfile."""

    def __init__(self, parent, path: str):
        super().__init__(parent)
        self.title(f"📄  {os.path.basename(path)}")
        self.geometry("800x920")
        self.configure(fg_color=_resolve(_BG))
        self.attributes("-topmost", True)
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw-800)//2}+{(sh-920)//2}")

        import fitz, io
        from PIL import Image, ImageTk

        doc   = fitz.open(path)
        state = {"page": 0, "zoom": 1.5, "total": len(doc)}

        # Toolbar
        tb = ctk.CTkFrame(self, fg_color=_resolve(_CARD),
                          corner_radius=0, height=44)
        tb.pack(fill="x")
        tb.pack_propagate(False)

        page_lbl = ctk.CTkLabel(tb, text="",
                                font=("Segoe UI Variable", 11),
                                text_color=("#52525B", "#A1A1AA"))
        page_lbl.pack(side="left", padx=12)

        # Canvas
        frame  = ctk.CTkFrame(self, fg_color="#1A1A1A", corner_radius=0)
        frame.pack(fill="both", expand=True)
        canvas = tk.Canvas(frame, bg="#1A1A1A", highlightthickness=0)
        vsb = tk.Scrollbar(frame, orient="vertical",   command=canvas.yview)
        hsb = tk.Scrollbar(frame, orient="horizontal", command=canvas.xview)
        canvas.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        vsb.pack(side="right",  fill="y")
        hsb.pack(side="bottom", fill="x")
        canvas.pack(fill="both", expand=True)
        canvas.bind("<MouseWheel>",
                    lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), "units"))

        def _render(pg):
            pg = max(0, min(state["total"] - 1, pg))
            state["page"] = pg
            mat = fitz.Matrix(state["zoom"], state["zoom"])
            pix = doc[pg].get_pixmap(matrix=mat, alpha=False)
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            tk_img = ImageTk.PhotoImage(img)
            canvas.delete("all")
            canvas.configure(scrollregion=(0, 0, img.width, img.height))
            canvas.create_image(0, 0, anchor="nw", image=tk_img)
            canvas._tk_img = tk_img
            page_lbl.configure(
                text=f"Page {pg+1}/{state['total']}  |  {int(state['zoom']*100)}%")

        for txt, cmd in [
            ("◀", lambda: _render(state["page"] - 1)),
            ("▶", lambda: _render(state["page"] + 1)),
            ("＋", lambda: [state.update(zoom=min(4.0, state["zoom"]+0.25)),
                            _render(state["page"])]),
            ("－", lambda: [state.update(zoom=max(0.5, state["zoom"]-0.25)),
                            _render(state["page"])]),
        ]:
            ctk.CTkButton(tb, text=txt, width=36, height=30,
                          corner_radius=8,
                          fg_color=("#F4F4F5", "#27272A"),
                          hover_color=("#4F46E5", "#6366F1"),
                          font=("Segoe UI Variable", 13),
                          command=cmd).pack(side="left", padx=3, pady=7)

        ctk.CTkButton(tb, text="✕", width=36, height=30,
                      corner_radius=8, fg_color="transparent",
                      border_width=1, border_color=_BORDER,
                      font=("Segoe UI Variable", 11),
                      command=self.destroy).pack(side="right", padx=12, pady=7)

        _render(0)
