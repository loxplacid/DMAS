"""
timetable.py — TimetableWidget popup (settings → grid → PDF export).
Uses data_manager directly (intentional: standalone Toplevel, not a dashboard widget).
"""
import customtkinter as ctk
from ._base import CARD, _resolve


class TimetableWidget(ctk.CTkToplevel):
    """
    Popup: settings dialog -> generates timetable grid -> PDF export.
    """
    DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]

    def __init__(self, parent, student_id: int, student_name: str = "Student"):
        super().__init__(parent)
        self.title("Timetable Generator")
        self.geometry("860x620")
        self.resizable(True, True)
        self._sid      = student_id
        self._name     = student_name
        self._schedule = None
        self._prefs    = {}
        self._alive    = True
        self.after(50, self._center)
        self._build_settings()

    def _center(self):
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h   = self.winfo_width(), self.winfo_height()
        self.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

    def _build_settings(self):
        import data_manager as dm
        self._prefs = dm.get_timetable_prefs(self._sid)

        for w in self.winfo_children():
            w.destroy()

        root = ctk.CTkFrame(self, fg_color=_resolve(CARD), corner_radius=0)
        root.pack(fill="both", expand=True)

        ctk.CTkLabel(root, text="Timetable Settings",
                     font=("Segoe UI", 16, "bold"),
                     text_color=("#18181B", "#FAFAFA")).pack(pady=(20, 4))
        ctk.CTkLabel(root, text="Configure your study schedule preferences",
                     font=("Segoe UI", 10),
                     text_color=("#71717A", "#71717A")).pack(pady=(0, 16))

        form = ctk.CTkFrame(root, fg_color="transparent")
        form.pack(padx=40)
        form.grid_columnconfigure((1, 3), weight=1)

        def lbl(text, row, col):
            ctk.CTkLabel(form, text=text, font=("Segoe UI", 11),
                         text_color=("#52525B", "#A1A1AA"),
                         anchor="w").grid(row=row, column=col, sticky="w",
                                          padx=(0, 8), pady=8)

        def entry(row, col, val, width=100):
            e = ctk.CTkEntry(form, width=width, font=("Segoe UI", 11))
            e.insert(0, str(val))
            e.grid(row=row, column=col, sticky="ew", pady=8)
            return e

        lbl("Start Hour (0-23):", 0, 0); self._e_sh = entry(0, 1, self._prefs.get("start_hour", 17))
        lbl("Start Minute:",       0, 2); self._e_sm = entry(0, 3, self._prefs.get("start_minute", 0))
        lbl("Period (minutes):",   1, 0); self._e_pm = entry(1, 1, self._prefs.get("period_mins", 45))
        lbl("Break (minutes):",    1, 2); self._e_bm = entry(1, 3, self._prefs.get("break_mins", 10))
        lbl("Study hours/day:",    2, 0); self._e_hr = entry(2, 1, 3)

        btn_row = ctk.CTkFrame(root, fg_color="transparent")
        btn_row.pack(pady=20)
        ctk.CTkButton(btn_row, text="Generate Timetable", width=200,
                      fg_color=("#4F46E5", "#6366F1"),
                      hover_color=("#4338CA", "#4F46E5"),
                      font=("Segoe UI", 12, "bold"),
                      command=self._generate).pack(side="left", padx=8)
        ctk.CTkButton(btn_row, text="Cancel", width=100,
                      fg_color="transparent",
                      border_width=1, border_color=("#E4E4E7", "#27272A"),
                      text_color=("#52525B", "#A1A1AA"),
                      command=self.destroy).pack(side="left", padx=8)

    def _generate(self):
        try:
            sh = int(self._e_sh.get()); sm = int(self._e_sm.get())
            pm = int(self._e_pm.get()); bm = int(self._e_bm.get())
            hr = int(self._e_hr.get())
        except ValueError:
            return

        import data_manager as dm
        dm.save_timetable_prefs(self._sid, sh, sm, pm, bm)
        self._prefs = {"start_hour": sh, "start_minute": sm,
                       "period_mins": pm, "break_mins": bm}

        from timetable_generator import generate_personalized_timetable
        result = generate_personalized_timetable(self._sid, hr)
        if isinstance(result, str):
            self._show_error(result)
            return
        self._schedule = result
        self._build_grid()

    def _show_error(self, msg):
        for w in self.winfo_children():
            w.destroy()
        root = ctk.CTkFrame(self, fg_color=_resolve(CARD), corner_radius=0)
        root.pack(fill="both", expand=True)
        ctk.CTkLabel(root, text=msg, text_color="#EF4444",
                     font=("Segoe UI", 12), wraplength=600).pack(pady=40)
        ctk.CTkButton(root, text="Back", command=self._build_settings).pack()

    def _build_grid(self):
        for w in self.winfo_children():
            w.destroy()

        root = ctk.CTkFrame(self, fg_color=_resolve(CARD), corner_radius=0)
        root.pack(fill="both", expand=True)
        root.grid_rowconfigure(1, weight=1)
        root.grid_columnconfigure(0, weight=1)

        hdr = ctk.CTkFrame(root, fg_color=("#4F46E5", "#4F46E5"), corner_radius=0, height=48)
        hdr.grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(hdr, text="Your Personalized Timetable",
                     font=("Segoe UI", 14, "bold"), text_color="white").pack(side="left", padx=16)

        btn_row = ctk.CTkFrame(hdr, fg_color="transparent")
        btn_row.pack(side="right", padx=12)
        ctk.CTkButton(btn_row, text="Export PDF", width=110, height=32,
                      fg_color="white", text_color="#4F46E5",
                      hover_color="#EEF2FF", font=("Segoe UI", 11, "bold"),
                      command=self._export_pdf).pack(side="left", padx=4)
        ctk.CTkButton(btn_row, text="Back", width=70, height=32,
                      fg_color="transparent", text_color="white",
                      border_width=1, border_color="white",
                      command=self._build_settings).pack(side="left", padx=4)

        scroll = ctk.CTkScrollableFrame(root, fg_color="transparent",
                                        scrollbar_button_color=("#E4E4E7", "#27272A"))
        scroll.grid(row=1, column=0, sticky="nsew", padx=16, pady=16)

        DAYS_FULL = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
        DAY_KEYS  = ["Mon", "Tue", "Wed", "Thu", "Fri"]
        COLORS    = ["#EEF2FF", "#F0FDF4", "#FFF7ED", "#FDF4FF", "#F0F9FF", "#FFFBEB"]

        all_subj = sorted({s for slots in self._schedule.values() for _, _, s in slots})
        sc_map   = {s: COLORS[i % len(COLORS)] for i, s in enumerate(all_subj)}

        scroll.grid_columnconfigure(tuple(range(6)), weight=1)
        for c, day in enumerate(["Time"] + DAYS_FULL):
            bg = "#4F46E5" if c == 0 else "#6366F1"
            ctk.CTkFrame(scroll, fg_color=bg, corner_radius=6, height=36).grid(
                row=0, column=c, sticky="ew", padx=2, pady=(0, 4))
            ctk.CTkLabel(scroll, text=day, font=("Segoe UI", 10, "bold"),
                         text_color="white").grid(row=0, column=c, sticky="ew",
                                                   padx=2, pady=(0, 4))

        max_slots = max((len(v) for v in self._schedule.values()), default=0)
        sh = self._prefs.get("start_hour", 17)
        sm = self._prefs.get("start_minute", 0)
        pm = self._prefs.get("period_mins", 45)
        bm = self._prefs.get("break_mins", 10)

        def fmt_time(idx):
            total = sh * 60 + sm + idx * (pm + bm)
            end   = total + pm
            def f(m):
                h, mn = (m // 60) % 24, m % 60
                return f"{h % 12 or 12}:{mn:02d}{'AM' if h < 12 else 'PM'}"
            return f"{f(total)}\n{f(end)}"

        for slot_idx in range(max_slots):
            row = slot_idx + 1
            t_cell = ctk.CTkFrame(scroll, fg_color=("#EEF2FF", "#1E1B4B"),
                                  corner_radius=6, height=52)
            t_cell.grid(row=row, column=0, sticky="ew", padx=2, pady=2)
            ctk.CTkLabel(t_cell, text=fmt_time(slot_idx),
                         font=("Segoe UI", 8), justify="center",
                         text_color=("#4F46E5", "#818CF8")).place(relx=0.5, rely=0.5, anchor="center")

            for ci, day_key in enumerate(DAY_KEYS):
                day_slots = {si: s for si, _, s in self._schedule.get(day_key, [])}
                subj = day_slots.get(slot_idx, "")
                bg   = sc_map.get(subj, "#F4F4F5") if subj else "#F4F4F5"
                cell = ctk.CTkFrame(scroll, fg_color=(bg, "#27272A"),
                                    corner_radius=6, height=52)
                cell.grid(row=row, column=ci + 1, sticky="ew", padx=2, pady=2)
                if subj:
                    ctk.CTkLabel(cell, text=subj, font=("Segoe UI", 9),
                                 text_color=("#18181B", "#FAFAFA"),
                                 wraplength=110, justify="center").place(
                                     relx=0.5, rely=0.5, anchor="center")

    def _export_pdf(self):
        import tkinter.filedialog as fd
        path = fd.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
            initialfile=f"timetable_{self._name.replace(' ', '_')}.pdf",
        )
        if not path:
            return
        from timetable_generator import export_timetable_pdf
        ok  = export_timetable_pdf(self._name, self._schedule, self._prefs, path)
        msg = f"Saved to {path}" if ok else "PDF export failed."
        ctk.CTkLabel(self, text=msg,
                     text_color="#10B981" if ok else "#EF4444",
                     font=("Segoe UI", 10)).pack(pady=4)

    def destroy(self):
        self._alive = False
        super().destroy()
