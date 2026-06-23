"""
content_library.py — ContentLibraryWidget popup.
Uses data_manager directly (intentional: standalone Toplevel, not a dashboard widget).
"""
import os
import tkinter as tk
import customtkinter as ctk
from ._base import CARD, _resolve


class ContentLibraryWidget(ctk.CTkToplevel):
    """
    Student-facing content library: browse files by subject, preview, download.
    Teacher/Admin: upload new files to S3.
    """
    _ICONS = {"pdf": "📄", "doc": "📝", "docx": "📝", "ppt": "📊",
              "pptx": "📊", "xls": "📈", "xlsx": "📈",
              "jpg": "🖼", "jpeg": "🖼", "png": "🖼",
              "mp4": "🎬", "avi": "🎬", "zip": "📦", "rar": "📦"}

    def __init__(self, parent, student_id: int, role: str = "student",
                 uploader_id: int = None):
        super().__init__(parent)
        self.title("Content Library")
        self.geometry("900x640")
        self.resizable(True, True)
        self._sid      = student_id
        self._role     = role
        self._uploader = uploader_id
        self._alive    = True
        self._files    = []
        self._filter_var = tk.StringVar(value="All Subjects")
        self.after(50, self._center)
        self._build()
        self._load()

    def _center(self):
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h   = self.winfo_width(), self.winfo_height()
        self.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

    def _build(self):
        root = ctk.CTkFrame(self, fg_color=_resolve(CARD), corner_radius=0)
        root.pack(fill="both", expand=True)
        root.grid_rowconfigure(2, weight=1)
        root.grid_columnconfigure(0, weight=1)

        hdr = ctk.CTkFrame(root, fg_color=("#4F46E5", "#4F46E5"),
                           corner_radius=0, height=52)
        hdr.grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(hdr, text="📚  Content Library",
                     font=("Segoe UI", 15, "bold"),
                     text_color="white").pack(side="left", padx=16, pady=12)
        if self._role in ("admin", "teacher"):
            ctk.CTkButton(hdr, text="⬆  Upload File", width=130, height=34,
                          fg_color="white", text_color="#4F46E5",
                          hover_color="#EEF2FF",
                          font=("Segoe UI", 11, "bold"),
                          command=self._upload_dialog).pack(side="right", padx=12)

        bar = ctk.CTkFrame(root, fg_color="transparent")
        bar.grid(row=1, column=0, sticky="ew", padx=16, pady=(10, 0))
        ctk.CTkLabel(bar, text="Filter:", font=("Segoe UI", 11),
                     text_color=("#52525B", "#A1A1AA")).pack(side="left", padx=(0, 6))
        self._filter_menu = ctk.CTkOptionMenu(bar, variable=self._filter_var,
                                              values=["All Subjects"],
                                              width=200, font=("Segoe UI", 11),
                                              command=lambda _: self._render())
        self._filter_menu.pack(side="left")
        ctk.CTkButton(bar, text="Refresh", width=80, height=30,
                      fg_color="transparent",
                      border_width=1, border_color=("#E4E4E7", "#27272A"),
                      text_color=("#52525B", "#A1A1AA"),
                      font=("Segoe UI", 10),
                      command=self._load).pack(side="left", padx=8)

        self._scroll = ctk.CTkScrollableFrame(root, fg_color="transparent",
                                              scrollbar_button_color=("#E4E4E7", "#27272A"))
        self._scroll.grid(row=2, column=0, sticky="nsew", padx=16, pady=12)
        self._scroll.grid_columnconfigure(0, weight=1)

        self._status = ctk.CTkLabel(root, text="Loading…",
                                    font=("Segoe UI", 9),
                                    text_color=("#71717A", "#71717A"))
        self._status.grid(row=3, column=0, sticky="w", padx=16, pady=(0, 8))

    def _load(self):
        import threading
        self._status.configure(text="Loading files…")
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        import data_manager as dm
        self._files = dm.get_content_files()
        if self._alive:
            self.after(0, self._post_load)

    def _post_load(self):
        subjects = sorted({f["subject_name"] for f in self._files if f.get("subject_name")})
        self._filter_menu.configure(values=["All Subjects"] + subjects)
        self._status.configure(text=f"{len(self._files)} file(s) available  ·  Filter by subject above")
        self._render()

    def _render(self):
        for w in self._scroll.winfo_children():
            w.destroy()

        filt  = self._filter_var.get()
        files = [f for f in self._files
                 if filt == "All Subjects" or f.get("subject_name") == filt]

        if not files:
            ctk.CTkLabel(self._scroll,
                         text="No files found.\nUpload materials to get started.",
                         font=("Segoe UI", 12), justify="center",
                         text_color=("#71717A", "#52525B")).pack(pady=60)
            return

        for f in files:
            self._file_row(f)

    def _file_row(self, f):
        ext  = (f.get("filetype") or "").lower().lstrip(".")
        icon = self._ICONS.get(ext, "📎")
        card = ctk.CTkFrame(self._scroll, fg_color=("#FFFFFF", "#18181B"),
                            corner_radius=10, border_width=1,
                            border_color=("#E4E4E7", "#27272A"))
        card.pack(fill="x", pady=4)
        card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(card, text=icon, font=("Segoe UI", 22),
                     width=48).grid(row=0, column=0, rowspan=2, padx=(12, 0), pady=10)
        ctk.CTkLabel(card, text=f.get("title", f.get("filename", "Untitled")),
                     font=("Segoe UI", 12, "bold"),
                     text_color=("#18181B", "#FAFAFA"),
                     anchor="w").grid(row=0, column=1, sticky="w", padx=10, pady=(10, 0))

        meta = (f"Subject: {f.get('subject_name', '—')}  ·  "
                f"Type: {ext.upper() or '—'}  ·  "
                f"Size: {f.get('filesize_kb', 0)} KB  ·  "
                f"By: {f.get('uploader', '—')}  ·  "
                f"{str(f.get('uploaded_at', ''))[:10]}")
        ctk.CTkLabel(card, text=meta, font=("Segoe UI", 9),
                     text_color=("#71717A", "#71717A"),
                     anchor="w").grid(row=1, column=1, sticky="w", padx=10, pady=(0, 10))

        btn_frame = ctk.CTkFrame(card, fg_color="transparent")
        btn_frame.grid(row=0, column=2, rowspan=2, padx=12, pady=10)

        ctk.CTkButton(btn_frame, text="⬇ Download", width=110, height=30,
                      fg_color=("#4F46E5", "#6366F1"),
                      hover_color=("#4338CA", "#4F46E5"),
                      font=("Segoe UI", 10, "bold"),
                      command=lambda fv=f: self._download(fv)).pack(pady=2)

        if self._role in ("admin", "teacher"):
            ctk.CTkButton(btn_frame, text="🗑 Delete", width=110, height=28,
                          fg_color="transparent",
                          border_width=1, border_color="#EF4444",
                          text_color="#EF4444",
                          hover_color=("#FEF2F2", "#2D1515"),
                          font=("Segoe UI", 10),
                          command=lambda fv=f: self._delete(fv)).pack(pady=2)

    def _download(self, f):
        import tkinter.filedialog as fd
        fname = f.get("filename", "file")
        path  = fd.asksaveasfilename(initialfile=fname,
                                     defaultextension=os.path.splitext(fname)[1])
        if not path:
            return
        import threading
        self._status.configure(text=f"Downloading {fname}…")
        def do():
            import cloud_storage as cs
            result = cs.download_file(f["s3_key"], path)
            msg = f"Saved: {path}" if result["ok"] else f"Error: {result.get('error')}"
            if self._alive:
                self.after(0, lambda: self._status.configure(text=msg))
        threading.Thread(target=do, daemon=True).start()

    def _delete(self, f):
        import data_manager as dm
        import cloud_storage as cs
        key = dm.delete_content_file(f["id"])
        if key:
            cs.delete_file(key)
        self._load()

    def _upload_dialog(self):
        import tkinter.filedialog as fd
        import data_manager as dm

        path = fd.askopenfilename(title="Select file to upload",
                                  filetypes=[("All files", "*.*")])
        if not path:
            return

        win = ctk.CTkToplevel(self)
        win.title("Upload File")
        win.geometry("480x340")
        win.resizable(False, False)
        win.grab_set()

        f = ctk.CTkFrame(win, fg_color="transparent")
        f.pack(fill="both", expand=True, padx=24, pady=20)
        f.grid_columnconfigure(1, weight=1)

        def row(label, r, default=""):
            ctk.CTkLabel(f, text=label, font=("Segoe UI", 11),
                         anchor="w").grid(row=r, column=0, sticky="w",
                                          padx=(0, 10), pady=6)
            e = ctk.CTkEntry(f, font=("Segoe UI", 11))
            e.insert(0, default)
            e.grid(row=r, column=1, sticky="ew", pady=6)
            return e

        e_title   = row("Title:",      0, os.path.splitext(os.path.basename(path))[0])
        e_subject = row("Subject ID:", 1, "1")
        e_class   = row("Class ID:",   2, "")

        subjects = dm.get_student_subjects(self._sid) or []
        if subjects:
            ctk.CTkLabel(f, text="Subjects:", font=("Segoe UI", 10),
                         text_color=("#71717A", "#71717A")).grid(row=3, column=0, sticky="w")
            ctk.CTkLabel(f, text=", ".join(f"{s['id']} – {s['subject_name']}" for s in subjects),
                         font=("Segoe UI", 9),
                         text_color=("#71717A", "#71717A"),
                         wraplength=280, anchor="w").grid(row=3, column=1, sticky="w")

        status_lbl = ctk.CTkLabel(f, text="", font=("Segoe UI", 10))
        status_lbl.grid(row=4, column=0, columnspan=2, pady=8)

        def do_upload():
            import cloud_storage as cs
            title    = e_title.get().strip() or os.path.basename(path)
            subj_id  = int(e_subject.get().strip() or 1)
            class_id = int(e_class.get().strip()) if e_class.get().strip() else None
            fname    = os.path.basename(path)
            ext      = os.path.splitext(fname)[1].lstrip(".").lower()
            size_kb  = int(os.path.getsize(path) / 1024)

            status_lbl.configure(text="Uploading…", text_color="#F59E0B")
            win.update_idletasks()

            result = cs.upload_file(path, subj_id, fname)
            if not result["ok"]:
                status_lbl.configure(text=f"Upload failed: {result['error']}",
                                     text_color="#EF4444")
                return

            dm.insert_content_file(
                subj_id, class_id, self._uploader,
                title, fname, result["key"], result["url"],
                ext, size_kb, result["backend"]
            )
            status_lbl.configure(
                text=f"Uploaded via {result['backend'].upper()}",
                text_color="#10B981")
            self.after(800, lambda: (win.destroy(), self._load()))

        ctk.CTkButton(f, text="Upload", width=140, height=36,
                      fg_color=("#4F46E5", "#6366F1"),
                      hover_color=("#4338CA", "#4F46E5"),
                      font=("Segoe UI", 12, "bold"),
                      command=do_upload).grid(row=5, column=0, columnspan=2, pady=8)

    def destroy(self):
        self._alive = False
        super().destroy()
