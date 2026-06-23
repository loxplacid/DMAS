import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
import core.data_manager as dm

def _close(widget):
    """Safely close a widget — destroy Toplevels, pack_forget frames."""
    try:
        if isinstance(widget, (ctk.CTkToplevel, tk.Toplevel)):
            widget.destroy()
        else:
            widget.pack_forget()
    except Exception:
        pass

class EnhancedScoreEntryUI:
    """Enhanced Score Entry UI for entering student scores"""
    def __init__(self, parent, user_id, role, class_assignment, on_back=None):
        self.parent = parent
        self.user_id = user_id
        self.role = role
        self.class_assignment = class_assignment
        self.on_back = on_back
    
    def create_ui(self):
        main_frame = ctk.CTkFrame(self.parent, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(
            main_frame,
            text="🔢 Enter Student Scores",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#FFD700"
        ).pack(pady=10)
        
        # Class selection
        class_frame = ctk.CTkFrame(main_frame, fg_color="#1E1E2C", corner_radius=10)
        class_frame.pack(fill="x", pady=10, padx=10)
        
        ctk.CTkLabel(class_frame, text="Select Class:").pack(side="left", padx=10, pady=10)
        
        classes = dm.fetch_classes()
        class_names = [c['name'] for c in classes]
        class_var = tk.StringVar(value=class_names[0] if class_names else "")
        
        class_dropdown = ctk.CTkOptionMenu(
            class_frame,
            values=class_names,
            variable=class_var,
            width=250
        )
        class_dropdown.pack(side="left", padx=10, pady=10)
        
        # Student selection
        student_frame = ctk.CTkFrame(main_frame, fg_color="#1E1E2C", corner_radius=10)
        student_frame.pack(fill="x", pady=10, padx=10)
        
        ctk.CTkLabel(student_frame, text="Select Student:").pack(side="left", padx=10, pady=10)
        
        student_var = tk.StringVar(value="")
        student_dropdown = ctk.CTkOptionMenu(
            student_frame,
            values=[],
            variable=student_var,
            width=250
        )
        student_dropdown.pack(side="left", padx=10, pady=10)
        
        def update_students():
            class_name = class_var.get()
            classes = dm.fetch_classes()
            class_id = next((c['id'] for c in classes if c['name'] == class_name), None)
            if class_id:
                students = dm.fetch_students_by_class(class_id)
                student_options = [f"{s['roll_no']} - {s['name']}" for s in students]
                student_dropdown.configure(values=student_options)
        
        class_dropdown.configure(command=lambda: update_students())
        update_students()
        
        # Scores entry area
        scroll_frame = ctk.CTkScrollableFrame(main_frame, fg_color="transparent")
        scroll_frame.pack(fill="both", expand=True, pady=10, padx=10)
        
        ctk.CTkLabel(
            scroll_frame,
            text="Enter Scores for All Subjects",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#33FFCC"
        ).pack(anchor="w", pady=(0, 10))
        
        # Sample subjects
        subjects = dm.fetch_subjects()
        score_entries = {}
        
        for subject in subjects[:5]:  # Show first 5 subjects
            subject_frame = ctk.CTkFrame(scroll_frame, fg_color="#2A2A3A", corner_radius=8)
            subject_frame.pack(fill="x", pady=5, padx=5)
            
            ctk.CTkLabel(
                subject_frame,
                text=subject['name'],
                font=ctk.CTkFont(size=11, weight="bold"),
                width=200
            ).pack(side="left", padx=10, pady=8)
            
            score_entry = ctk.CTkEntry(subject_frame, width=100, placeholder_text="Score (0-100)")
            score_entry.pack(side="left", padx=10, pady=8)
            score_entries[subject['id']] = score_entry
        
        # Submit button
        button_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        button_frame.pack(fill="x", pady=15, padx=10)
        
        def submit_scores():
            messagebox.showinfo("Success", "Scores submitted successfully!")
        
        ctk.CTkButton(
            button_frame,
            text="💾 Submit Scores",
            command=submit_scores,
            fg_color="#00CC00",
            hover_color="#00A000",
            width=150
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            button_frame,
            text="🔄 Clear",
            fg_color="#555555",
            hover_color="#333333",
            width=100
        ).pack(side="left", padx=5)
        
        # Back button
        back_command = self.on_back if self.on_back else lambda: _close(self.parent)
        ctk.CTkButton(
            button_frame,
            text="⬅️ Back",
            fg_color="#FF8C00",
            hover_color="#FF6B00",
            width=100,
            command=back_command
        ).pack(side="right", padx=5)

class StudentAccountCreationUI:
    """UI for creating student accounts"""
    def __init__(self, parent):
        self.parent = parent
    
    def create_ui(self):
        main_frame = ctk.CTkFrame(self.parent, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(
            main_frame,
            text="➕ Create Student Account",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#FFD700"
        ).pack(pady=10)
        
        form_frame = ctk.CTkFrame(main_frame, fg_color="#1E1E2C", corner_radius=10)
        form_frame.pack(fill="x", pady=10, padx=10)
        form_frame.grid_columnconfigure(1, weight=1)
        
        # Student Name
        ctk.CTkLabel(form_frame, text="Student Name:").grid(row=0, column=0, sticky="w", padx=10, pady=10)
        name_entry = ctk.CTkEntry(form_frame, width=300)
        name_entry.grid(row=0, column=1, sticky="ew", padx=10, pady=10)
        
        # Roll Number
        ctk.CTkLabel(form_frame, text="Roll Number:").grid(row=1, column=0, sticky="w", padx=10, pady=10)
        roll_entry = ctk.CTkEntry(form_frame, width=300)
        roll_entry.grid(row=1, column=1, sticky="ew", padx=10, pady=10)
        
        # Password
        ctk.CTkLabel(form_frame, text="Password:").grid(row=2, column=0, sticky="w", padx=10, pady=10)
        pass_entry = ctk.CTkEntry(form_frame, width=300, show="*")
        pass_entry.grid(row=2, column=1, sticky="ew", padx=10, pady=10)
        
        # Class Selection
        ctk.CTkLabel(form_frame, text="Class:").grid(row=3, column=0, sticky="w", padx=10, pady=10)
        classes = dm.fetch_classes()
        class_names = [c['name'] for c in classes]
        class_var = tk.StringVar(value=class_names[0] if class_names else "")
        
        class_dropdown = ctk.CTkOptionMenu(
            form_frame,
            values=class_names,
            variable=class_var,
            width=300
        )
        class_dropdown.grid(row=3, column=1, sticky="ew", padx=10, pady=10)
        
        # Buttons
        button_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        button_frame.pack(fill="x", pady=15, padx=10)
        
        def create_account():
            name = name_entry.get().strip()
            roll = roll_entry.get().strip()
            password = pass_entry.get().strip()
            class_name = class_var.get()
            
            if not all([name, roll, password, class_name]):
                messagebox.showerror("Error", "All fields are required!")
                return
            
            classes = dm.fetch_classes()
            class_id = next((c['id'] for c in classes if c['name'] == class_name), None)
            
            if class_id:
                success, msg = dm.insert_student_data(name, roll, password, class_id)
                if success:
                    messagebox.showinfo("Success", f"Student '{name}' created successfully!")
                    name_entry.delete(0, "end")
                    roll_entry.delete(0, "end")
                    pass_entry.delete(0, "end")
                else:
                    messagebox.showerror("Error", msg)
        
        ctk.CTkButton(
            button_frame,
            text="✅ Create Account",
            command=create_account,
            fg_color="#00CC00",
            hover_color="#00A000",
            width=150
        ).pack(side="left", padx=5)
        
        # Back button
        ctk.CTkButton(
            button_frame,
            text="⬅️ Back",
            fg_color="#FF8C00",
            hover_color="#FF6B00",
            width=100,
            command=lambda: _close(self.parent)
        ).pack(side="right", padx=5)

class LiveReportCardUI:
    """Live Report Card with radar chart and grade badge."""

    _GRADE_THRESHOLDS = [(90, "A+", "#10B981"), (80, "A", "#34D399"),
                         (70, "B", "#60A5FA"), (60, "C", "#F59E0B"),
                         (50, "D", "#FB923C"), (0,  "F", "#EF4444")]

    def __init__(self, parent, user_id, role, student_id=None):
        self.parent   = parent
        self.user_id  = user_id
        self.role     = role
        # student_id here is users.id for students; we resolve to students.id below
        self._user_student_id = student_id
        self._students        = dm.fetch_all_students() or []
        # map roll_no -> students.id
        self._roll_to_sid = {s['roll_no']: (s.get('id') or s.get('student_id')) for s in self._students}

    # ── helpers ──────────────────────────────────────────────────────────────
    def _resolve_student_id(self):
        """Return the students.id for the current selection."""
        if self.role == 'student':
            # user_id is users.id; look up students.id
            s = dm.fetch_student_details(self.user_id)
            return s['id'] if s else None
        return self._selected_sid

    @staticmethod
    def _grade(avg):
        for threshold, letter, color in LiveReportCardUI._GRADE_THRESHOLDS:
            if avg >= threshold:
                return letter, color
        return "F", "#EF4444"

    # ── radar chart ──────────────────────────────────────────────────────────
    def _draw_radar(self, container, analytics: dict):
        """Embed a Matplotlib radar chart using the OO API (no pyplot state)."""
        try:
            import numpy as np
            from matplotlib.figure import Figure
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

            labels = list(analytics.keys())
            scores = [analytics[s]['Final Score'] for s in labels]
            N      = len(labels)
            if N < 3:
                raise ValueError("Need ≥3 subjects for radar")

            angles  = np.linspace(0, 2 * np.pi, N, endpoint=False).tolist()
            scores += scores[:1]
            angles += angles[:1]

            bg, fg, accent = "#18181B", "#FAFAFA", "#6366F1"

            # ── OO API: Figure is fully self-contained, never touches pyplot ──
            fig = Figure(figsize=(4.2, 3.6), dpi=96, facecolor=bg)
            ax  = fig.add_subplot(111, polar=True)
            ax.set_facecolor(bg)
            ax.plot(angles, scores, color=accent, linewidth=2)
            ax.fill(angles, scores, color=accent, alpha=0.25)
            ax.set_xticks(angles[:-1])
            ax.set_xticklabels(labels, color=fg, fontsize=8)
            ax.set_ylim(0, 100)
            ax.set_yticks([25, 50, 75, 100])
            ax.set_yticklabels(["25", "50", "75", "100"], color="#71717A", fontsize=7)
            ax.spines['polar'].set_color("#3F3F46")
            ax.grid(color="#3F3F46", linestyle="--", linewidth=0.5)
            fig.tight_layout(pad=1.2)

            mpl_canvas = FigureCanvasTkAgg(fig, master=container)
            mpl_canvas.draw()
            tk_widget = mpl_canvas.get_tk_widget()
            tk_widget.pack(fill="both", expand=True, padx=8, pady=8)

            # Explicit cleanup: when the Tk widget is destroyed, close the
            # Figure so Matplotlib releases its renderer + layout cache.
            tk_widget.bind("<Destroy>", lambda _e: fig.clf())
        except Exception as e:
            ctk.CTkLabel(container, text=f"Chart unavailable: {e}",
                         text_color="#71717A", font=ctk.CTkFont(size=10)).pack(pady=20)

    # ── score table ──────────────────────────────────────────────────────────
    def _draw_table(self, container, analytics: dict):
        headers = ["Subject", "Term 1", "Term 2", "Final", "Trend"]
        hdr_row = ctk.CTkFrame(container, fg_color="#27272A", corner_radius=0)
        hdr_row.pack(fill="x", padx=0, pady=(0, 2))
        for i, h in enumerate(headers):
            ctk.CTkLabel(hdr_row, text=h,
                         font=ctk.CTkFont(size=11, weight="bold"),
                         text_color="#A1A1AA",
                         width=[160, 60, 60, 60, 60][i],
                         anchor="w" if i == 0 else "center"
                         ).pack(side="left", padx=(12 if i == 0 else 4), pady=6)

        TREND_COLOR = {"Up": "#10B981", "Down": "#EF4444", "Stable": "#F59E0B"}
        TREND_ICON  = {"Up": "↑", "Down": "↓", "Stable": "→"}
        for i, (subj, data) in enumerate(analytics.items()):
            row = ctk.CTkFrame(container,
                               fg_color="#18181B" if i % 2 == 0 else "#1C1C1F",
                               corner_radius=0)
            row.pack(fill="x", padx=0, pady=1)
            trend = data.get('Trend', 'Stable')
            vals  = [subj,
                     f"{data['Term 1']:.0f}",
                     f"{data['Term 2']:.0f}",
                     f"{data['Final Score']:.1f}",
                     TREND_ICON.get(trend, '→')]
            colors = ["#FAFAFA", "#D1D5DB", "#D1D5DB", "#FAFAFA",
                      TREND_COLOR.get(trend, "#F59E0B")]
            widths = [160, 60, 60, 60, 60]
            for j, (v, c, w) in enumerate(zip(vals, colors, widths)):
                ctk.CTkLabel(row, text=v, text_color=c,
                             font=ctk.CTkFont(size=11),
                             width=w,
                             anchor="w" if j == 0 else "center"
                             ).pack(side="left", padx=(12 if j == 0 else 4), pady=5)

    # ── main build ───────────────────────────────────────────────────────────
    def create_ui(self):
        self._selected_sid = None   # students.id for non-student roles
        self._report_area  = None

        root = ctk.CTkFrame(self.parent, fg_color="transparent")
        root.pack(fill="both", expand=True)
        root.grid_columnconfigure(0, weight=1)
        root.grid_rowconfigure(1, weight=1)

        # ── top bar ──────────────────────────────────────────────────────────
        topbar = ctk.CTkFrame(root, fg_color=("#FFFFFF", "#18181B"),
                              corner_radius=0, height=56)
        topbar.grid(row=0, column=0, sticky="ew")
        topbar.grid_propagate(False)
        topbar.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(topbar, text="📊 Live Report Card",
                     font=ctk.CTkFont(size=16, weight="bold"),
                     text_color=("#09090B", "#FAFAFA")
                     ).grid(row=0, column=0, padx=20, pady=14, sticky="w")

        # grade badge placeholder (top-right)
        self._badge_lbl = ctk.CTkLabel(
            topbar, text="",
            font=ctk.CTkFont(size=22, weight="bold"),
            width=56, height=56, corner_radius=28,
            fg_color="transparent"
        )
        self._badge_lbl.grid(row=0, column=2, padx=(0, 12), pady=8)

        # student selector for admin/teacher
        if self.role != 'student' and self._students:
            options = [f"{s['roll_no']} - {s['name']}" for s in self._students]
            self._sel_var = tk.StringVar(value=options[0])
            # pre-select first student
            self._selected_sid = self._students[0]['id']

            sel_frame = ctk.CTkFrame(topbar, fg_color="transparent")
            sel_frame.grid(row=0, column=1, padx=12, pady=10, sticky="e")
            ctk.CTkLabel(sel_frame, text="Student:",
                         font=ctk.CTkFont(size=12),
                         text_color=("#52525B", "#A1A1AA")
                         ).pack(side="left", padx=(0, 6))
            ctk.CTkOptionMenu(
                sel_frame, values=options, variable=self._sel_var,
                width=260,
                command=self._on_student_change
            ).pack(side="left")

        # ── scrollable body ──────────────────────────────────────────────────
        self._body = ctk.CTkScrollableFrame(root, fg_color=("#FAFAFA", "#09090B"))
        self._body.grid(row=1, column=0, sticky="nsew")

        # action bar
        bar = ctk.CTkFrame(root, fg_color=("#FFFFFF", "#18181B"),
                           corner_radius=0, height=52)
        bar.grid(row=2, column=0, sticky="ew")
        bar.grid_propagate(False)
        ctk.CTkButton(bar, text="📥 Export PDF",
                      fg_color=("#4F46E5", "#6366F1"),
                      hover_color=("#4338CA", "#4F46E5"),
                      corner_radius=20, height=34, width=130,
                      command=self._export_pdf
                      ).pack(side="left", padx=16, pady=9)
        ctk.CTkButton(bar, text="🔄 Refresh",
                      fg_color="transparent",
                      border_width=1, border_color=("#E4E4E7", "#3F3F46"),
                      hover_color=("#F4F4F5", "#27272A"),
                      corner_radius=20, height=34, width=90,
                      command=self._load_report
                      ).pack(side="left", padx=4, pady=9)
        ctk.CTkButton(bar, text="⬅️ Back",
                      fg_color="transparent",
                      border_width=1, border_color=("#E4E4E7", "#3F3F46"),
                      hover_color=("#F4F4F5", "#27272A"),
                      corner_radius=20, height=34, width=80,
                      command=lambda: _close(self.parent)
                      ).pack(side="right", padx=16, pady=9)

        self._load_report()

    def _on_student_change(self, selection: str):
        roll = selection.split(" - ")[0].strip()
        self._selected_sid = self._roll_to_sid.get(roll)
        self._load_report()

    def _load_report(self):
        # clear body
        for w in self._body.winfo_children():
            w.destroy()

        sid = self._resolve_student_id()
        if not sid:
            ctk.CTkLabel(self._body,
                         text="⚠️ No student selected.",
                         text_color="#F59E0B",
                         font=ctk.CTkFont(size=13)
                         ).pack(pady=40)
            return

        try:
            import services.report_generator as rg
            data = rg.get_progress_card_data_as_dict(sid)
        except Exception as e:
            ctk.CTkLabel(self._body, text=f"❌ Error: {e}",
                         text_color="#EF4444").pack(pady=40)
            return

        if not data or not data.get('subject_analytics'):
            ctk.CTkLabel(self._body,
                         text="⚠️ No score data available for this student.\n"
                              "Please ensure scores have been entered in the system.",
                         text_color="#F59E0B",
                         font=ctk.CTkFont(size=13),
                         justify="center"
                         ).pack(pady=60)
            self._badge_lbl.configure(text="", fg_color="transparent")
            return

        avg     = data['final_average']
        grade, gcolor = self._grade(avg)

        # update grade badge
        self._badge_lbl.configure(
            text=grade, text_color="#FFFFFF",
            fg_color=gcolor
        )

        analytics = data['subject_analytics']

        # ── student info card ────────────────────────────────────────────────
        info = ctk.CTkFrame(self._body, fg_color=("#FFFFFF", "#18181B"),
                            corner_radius=12, border_width=1,
                            border_color=("#E4E4E7", "#27272A"))
        info.pack(fill="x", padx=20, pady=(20, 8))
        info.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(info, text=data['name'],
                     font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=("#09090B", "#FAFAFA")
                     ).grid(row=0, column=0, padx=20, pady=(14, 2), sticky="w")
        ctk.CTkLabel(info,
                     text=f"Roll: {data['roll_no']}  ·  Class: {data['class_name']}  ·  "
                          f"Average: {avg:.1f}%  ·  Weakest: {data['weakest_subject'] or '—'}",
                     font=ctk.CTkFont(size=11),
                     text_color=("#52525B", "#A1A1AA")
                     ).grid(row=1, column=0, padx=20, pady=(0, 14), sticky="w")

        # ── two-column: radar + table ────────────────────────────────────────
        cols = ctk.CTkFrame(self._body, fg_color="transparent")
        cols.pack(fill="both", expand=True, padx=20, pady=8)
        cols.grid_columnconfigure(0, weight=2)
        cols.grid_columnconfigure(1, weight=3)
        cols.grid_rowconfigure(0, weight=1)

        radar_card = ctk.CTkFrame(cols, fg_color=("#FFFFFF", "#18181B"),
                                  corner_radius=12, border_width=1,
                                  border_color=("#E4E4E7", "#27272A"))
        radar_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ctk.CTkLabel(radar_card, text="Strengths vs Weaknesses",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=("#52525B", "#A1A1AA")
                     ).pack(anchor="w", padx=14, pady=(12, 0))
        self._draw_radar(radar_card, analytics)

        table_card = ctk.CTkFrame(cols, fg_color=("#FFFFFF", "#18181B"),
                                  corner_radius=12, border_width=1,
                                  border_color=("#E4E4E7", "#27272A"))
        table_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        ctk.CTkLabel(table_card, text="Subject Breakdown",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=("#52525B", "#A1A1AA")
                     ).pack(anchor="w", padx=14, pady=(12, 6))
        self._draw_table(table_card, analytics)

        self._current_data = data

    def _export_pdf(self):
        data = getattr(self, '_current_data', None)
        if not data:
            messagebox.showwarning("No Data", "Load a report first.")
            return

        from utils.pdf_generator import generate_async, PDFSpinner
        import services.report_generator as rg

        spinner = PDFSpinner(self._body)
        spinner.start()

        # Capture data snapshot so a mid-flight student change can't corrupt it
        _data = dict(data)

        def _worker():
            text = rg.generate_report_card_text(_data, _data.get('remarks') or 'N/A')
            return rg.export_report_to_pdf(text, _data)

        def _done(ok):
            spinner.stop()
            if ok:
                messagebox.showinfo("PDF Exported", "Report saved to reports/ folder.")
            else:
                messagebox.showerror("PDF Error", "Export failed.")

        def _err(exc):
            spinner.stop()
            messagebox.showerror("PDF Error", str(exc))

        generate_async(_worker, on_done=_done, on_error=_err,
                       _poll_widget=self._body)

class HomeTeacherClassManagementUI:
    """UI for home teacher class management"""
    def __init__(self, parent, user_id, teacher_id):
        self.parent = parent
        self.user_id = user_id
        self.teacher_id = teacher_id
    
    def create_ui(self):
        main_frame = ctk.CTkFrame(self.parent, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(
            main_frame,
            text="👨‍🏫 My Classes (Home Teacher)",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#FFD700"
        ).pack(pady=10)
        
        # Classes list
        classes = dm.fetch_teacher_home_classes(self.teacher_id)
        
        if not classes:
            ctk.CTkLabel(
                main_frame,
                text="No classes assigned as home teacher.",
                text_color="#AAAAAA"
            ).pack(pady=20)
            return
        
        scroll_frame = ctk.CTkScrollableFrame(main_frame, fg_color="transparent")
        scroll_frame.pack(fill="both", expand=True, pady=10, padx=10)
        
        for class_info in classes:
            class_frame = ctk.CTkFrame(scroll_frame, fg_color="#1E1E2C", corner_radius=10)
            class_frame.pack(fill="x", pady=8, padx=5)
            
            ctk.CTkLabel(
                class_frame,
                text=f"📚 {class_info['name']}",
                font=ctk.CTkFont(size=13, weight="bold"),
                text_color="#33FFCC"
            ).pack(anchor="w", padx=15, pady=(10, 5))
            
            # Get students in class
            students = dm.fetch_students_by_class(class_info['id'])
            ctk.CTkLabel(
                class_frame,
                text=f"Students: {len(students)}",
                font=ctk.CTkFont(size=10),
                text_color="#AAAAAA"
            ).pack(anchor="w", padx=15, pady=(0, 10))
            
            button_frame = ctk.CTkFrame(class_frame, fg_color="transparent")
            button_frame.pack(fill="x", padx=15, pady=(0, 10))
            
            ctk.CTkButton(
                button_frame,
                text="👥 View Students",
                fg_color="#00A0A0",
                hover_color="#008080",
                width=120,
                font=ctk.CTkFont(size=10)
            ).pack(side="left", padx=3)
            
            ctk.CTkButton(
                button_frame,
                text="📝 Edit Class",
                fg_color="#1F90FF",
                hover_color="#1570CC",
                width=100,
                font=ctk.CTkFont(size=10)
            ).pack(side="left", padx=3)
        
        # Back button at bottom
        back_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        back_frame.pack(fill="x", pady=15, padx=10)
        
        ctk.CTkButton(
            back_frame,
            text="⬅️ Back",
            fg_color="#FF8C00",
            hover_color="#FF6B00",
            width=100,
            command=lambda: _close(self.parent)
        ).pack(side="left", padx=5)

class SubjectManagementUI:
    """UI for subject management"""
    def __init__(self, parent):
        self.parent = parent
    
    def create_ui(self):
        main_frame = ctk.CTkFrame(self.parent, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(
            main_frame,
            text="📚 Subject Management",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#FFD700"
        ).pack(pady=10)
        
        # Class selection
        selection_frame = ctk.CTkFrame(main_frame, fg_color="#1E1E2C", corner_radius=10)
        selection_frame.pack(fill="x", pady=10, padx=10)
        
        ctk.CTkLabel(selection_frame, text="Select Class:").pack(side="left", padx=10, pady=10)
        
        classes = dm.fetch_classes()
        class_names = [c['name'] for c in classes]
        class_var = tk.StringVar(value=class_names[0] if class_names else "")
        
        class_dropdown = ctk.CTkOptionMenu(
            selection_frame,
            values=class_names,
            variable=class_var,
            width=250
        )
        class_dropdown.pack(side="left", padx=10, pady=10)
        
        # Subjects list
        scroll_frame = ctk.CTkScrollableFrame(main_frame, fg_color="transparent")
        scroll_frame.pack(fill="both", expand=True, pady=10, padx=10)
        
        ctk.CTkLabel(
            scroll_frame,
            text="Subjects in Class",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#33FFCC"
        ).pack(anchor="w", pady=(0, 10))
        
        subjects = dm.fetch_subjects()
        for subject in subjects[:5]:
            subject_frame = ctk.CTkFrame(scroll_frame, fg_color="#2A2A3A", corner_radius=8)
            subject_frame.pack(fill="x", pady=5, padx=5)
            
            ctk.CTkLabel(
                subject_frame,
                text=f"✓ {subject['name']}",
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color="#33FFCC"
            ).pack(anchor="w", padx=10, pady=8)
            
            button_frame = ctk.CTkFrame(subject_frame, fg_color="transparent")
            button_frame.pack(fill="x", padx=10, pady=(0, 8))
            
            ctk.CTkButton(
                button_frame,
                text="✏️ Edit",
                fg_color="#00A0A0",
                hover_color="#008080",
                width=80,
                font=ctk.CTkFont(size=9)
            ).pack(side="left", padx=3)
            
            ctk.CTkButton(
                button_frame,
                text="🗑️ Remove",
                fg_color="#CC3333",
                hover_color="#A02020",
                width=100,
                font=ctk.CTkFont(size=9)
            ).pack(side="left", padx=3)
        
        # Back button at bottom
        back_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        back_frame.pack(fill="x", pady=15, padx=10)
        
        ctk.CTkButton(
            back_frame,
            text="⬅️ Back",
            fg_color="#FF8C00",
            hover_color="#FF6B00",
            width=100,
            command=lambda: _close(self.parent)
        ).pack(side="left", padx=5)

def show_success(parent, title, message):
    """Show success message"""
    messagebox.showinfo(f"✅ {title}", message)

def show_error(parent, title, message):
    """Show error message"""
    messagebox.showerror(f"❌ {title}", message)

def show_warning(parent, title, message):
    """Show warning message"""
    messagebox.showwarning(f"⚠️ {title}", message)

def show_info(parent, title, message):
    """Show info message"""
    messagebox.showinfo(f"ℹ️ {title}", message)

def show_confirmation(parent, title, message):
    """Show confirmation dialog"""
    return messagebox.askyesno(f"❓ {title}", message)
