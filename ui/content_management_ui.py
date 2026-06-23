"""
Content Management UI for Admin - Curriculum & Subject Management
Handles class selection, subject display, and content management
"""

import customtkinter as ctk
import tkinter as tk
from ui.ui_modules import show_success, show_error, show_warning, show_info
import core.data_manager as dm


class ContentManagementUI:
    """Content management UI for admins to manage curriculum and subjects."""
    
    CURRICULUM_STRUCTURE = {
        5: {
            'name': 'Class 5',
            'core_subjects': ['Mathematics', 'English', 'Environmental Studies (EVS)', 'Hindi', 'Second Language'],
            'additional_subjects': ['General Knowledge (GK)', 'Work Experience (SUPW)', 'Physical Education'],
            'description': 'Foundational learning with emphasis on numeracy, literacy, and environmental awareness'
        },
        6: {
            'name': 'Class 6',
            'core_subjects': ['Mathematics', 'Science', 'Social Science', 'English', 'Hindi', 'Second Language'],
            'additional_subjects': ['Computer Science', 'Art Education', 'Physical Education'],
            'description': 'Increased depth in core subjects with introduction to specialized disciplines'
        },
        7: {
            'name': 'Class 7',
            'core_subjects': ['Mathematics', 'Science', 'Social Science', 'English', 'Hindi', 'Second Language'],
            'additional_subjects': ['Computer Science', 'Art Education', 'Physical Education'],
            'description': 'Continued development with focus on critical thinking and analytical skills'
        },
        8: {
            'name': 'Class 8',
            'core_subjects': ['Mathematics', 'Science', 'Social Science', 'English', 'Hindi', 'Second Language'],
            'additional_subjects': ['Computer Science', 'Art Education', 'Physical Education'],
            'description': 'Advanced concepts preparing for secondary education'
        },
        9: {
            'name': 'Class 9',
            'core_subjects': ['Mathematics', 'Science', 'Social Science', 'English', 'Hindi'],
            'electives': ['Computer Applications', 'Information Technology', 'Second Language'],
            'additional_subjects': ['Physical Education'],
            'description': 'Specialized subjects with elective options, preparation for Board Examinations'
        },
        10: {
            'name': 'Class 10',
            'core_subjects': ['Mathematics', 'Science', 'Social Science', 'English', 'Hindi'],
            'electives': ['Computer Applications', 'Information Technology', 'Second Language'],
            'additional_subjects': ['Physical Education'],
            'description': 'CBSE Board Examination curriculum with comprehensive subject coverage'
        },
        '11-Science': {
            'name': 'Class 11 - Science Stream',
            'core_subjects': ['Physics', 'Chemistry', 'Biology', 'Mathematics', 'English', 'Second Language'],
            'additional_subjects': ['Physical Education', 'General Studies'],
            'description': 'Science stream focusing on Physics, Chemistry, Biology, and Mathematics'
        },
        '11-Commerce': {
            'name': 'Class 11 - Commerce Stream',
            'core_subjects': ['Accountancy', 'Business Studies', 'Economics', 'Mathematics', 'English', 'Second Language'],
            'additional_subjects': ['Physical Education', 'General Studies'],
            'description': 'Commerce stream with focus on business and economics'
        },
        '11-Humanities': {
            'name': 'Class 11 - Humanities Stream',
            'core_subjects': ['History', 'Political Science', 'Geography', 'Psychology', 'Sociology', 'English', 'Second Language'],
            'additional_subjects': ['Physical Education', 'General Studies'],
            'description': 'Humanities stream with focus on social sciences and human studies'
        },
        '12-Science': {
            'name': 'Class 12 - Science Stream',
            'core_subjects': ['Physics', 'Chemistry', 'Biology', 'Mathematics', 'English', 'Second Language'],
            'additional_subjects': ['Physical Education', 'General Studies'],
            'description': 'Advanced Science stream for Board Examinations'
        },
        '12-Commerce': {
            'name': 'Class 12 - Commerce Stream',
            'core_subjects': ['Accountancy', 'Business Studies', 'Economics', 'Mathematics', 'English', 'Second Language'],
            'additional_subjects': ['Physical Education', 'General Studies'],
            'description': 'Advanced Commerce stream for Board Examinations'
        },
        '12-Humanities': {
            'name': 'Class 12 - Humanities Stream',
            'core_subjects': ['History', 'Political Science', 'Geography', 'Psychology', 'Sociology', 'English', 'Second Language'],
            'additional_subjects': ['Physical Education', 'General Studies'],
            'description': 'Advanced Humanities stream for Board Examinations'
        }
    }
    
    def __init__(self, parent_frame):
        self.parent_frame = parent_frame
        self.main_frame = None
        self.selected_class = None
        self.selected_class_id = None
        
    def create_ui(self):
        """Create the content management UI."""
        self.main_frame = ctk.CTkFrame(self.parent_frame, fg_color="transparent")
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(
            self.main_frame,
            text="📚 Content Management - Curriculum & Subjects",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color="#FFD700"
        ).pack(pady=15)
        
        self._create_class_selection()
    
    def _create_class_selection(self):
        """Create class selection frame."""
        selection_frame = ctk.CTkFrame(self.main_frame, fg_color="#1E1E2C", corner_radius=10)
        selection_frame.pack(fill="x", pady=10, padx=10)
        
        ctk.CTkLabel(
            selection_frame,
            text="Select Class:",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(side="left", padx=10, pady=10)
        
        class_options = [
            'Class 5', 'Class 6', 'Class 7', 'Class 8',
            'Class 9', 'Class 10',
            'Class 11 - Science', 'Class 11 - Commerce', 'Class 11 - Humanities',
            'Class 12 - Science', 'Class 12 - Commerce', 'Class 12 - Humanities'
        ]
        
        class_map = {
            'Class 5': 5, 'Class 6': 6, 'Class 7': 7, 'Class 8': 8,
            'Class 9': 9, 'Class 10': 10,
            'Class 11 - Science': '11-Science', 'Class 11 - Commerce': '11-Commerce',
            'Class 11 - Humanities': '11-Humanities',
            'Class 12 - Science': '12-Science', 'Class 12 - Commerce': '12-Commerce',
            'Class 12 - Humanities': '12-Humanities'
        }
        
        class_var = tk.StringVar(value=class_options[0])
        class_dropdown = ctk.CTkOptionMenu(
            selection_frame,
            values=class_options,
            variable=class_var,
            width=300
        )
        class_dropdown.pack(side="left", padx=10, pady=10)
        
        def on_class_selected():
            selected_class_name = class_var.get()
            self.selected_class = selected_class_name
            self.selected_class_id = class_map[selected_class_name]
            self._display_curriculum()
        
        ctk.CTkButton(
            selection_frame,
            text="View Curriculum",
            command=on_class_selected,
            fg_color="#00A0A0",
            hover_color="#008080"
        ).pack(side="left", padx=10, pady=10)
    
    def _display_curriculum(self):
        """Display curriculum for selected class."""
        for widget in self.main_frame.winfo_children():
            if widget != self.main_frame.winfo_children()[0]:
                widget.destroy()
        
        self._create_class_selection()
        
        curriculum = self.CURRICULUM_STRUCTURE.get(self.selected_class_id)
        if not curriculum:
            ctk.CTkLabel(
                self.main_frame,
                text="Curriculum not found.",
                text_color="#FF6B6B"
            ).pack(pady=20)
            return
        
        main_content_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        main_content_frame.pack(fill="both", expand=True, pady=10, padx=10)
        
        ctk.CTkLabel(
            main_content_frame,
            text=f"📖 {curriculum['name']}",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#33FFCC"
        ).pack(anchor="w", pady=(0, 5))
        
        ctk.CTkLabel(
            main_content_frame,
            text=curriculum['description'],
            font=ctk.CTkFont(size=11),
            text_color="#AAAAAA"
        ).pack(anchor="w", pady=(0, 15))
        
        scroll_frame = ctk.CTkScrollableFrame(main_content_frame, fg_color="transparent")
        scroll_frame.pack(fill="both", expand=True)
        
        self._create_subject_section(scroll_frame, "Core Subjects", curriculum.get('core_subjects', []), "#00CC00")
        
        if curriculum.get('electives'):
            self._create_subject_section(scroll_frame, "Elective Subjects", curriculum.get('electives', []), "#FFA500")
        
        if curriculum.get('additional_subjects'):
            self._create_subject_section(scroll_frame, "Additional Subjects", curriculum.get('additional_subjects', []), "#1F90FF")
    
    def _create_subject_section(self, parent, section_title, subjects, color):
        """Create a section for subjects."""
        section_frame = ctk.CTkFrame(parent, fg_color="#1E1E2C", corner_radius=10)
        section_frame.pack(fill="x", pady=10, padx=5)
        
        header_frame = ctk.CTkFrame(section_frame, fg_color="transparent")
        header_frame.pack(fill="x", padx=15, pady=(10, 5))
        
        ctk.CTkLabel(
            header_frame,
            text=f"📚 {section_title}",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=color
        ).pack(anchor="w")
        
        subjects_frame = ctk.CTkFrame(section_frame, fg_color="transparent")
        subjects_frame.pack(fill="x", padx=15, pady=(5, 10))
        
        for subject in subjects:
            subject_card = ctk.CTkFrame(subjects_frame, fg_color="#2A2A3A", corner_radius=8)
            subject_card.pack(fill="x", pady=5, padx=5)
            
            content_frame = ctk.CTkFrame(subject_card, fg_color="transparent")
            content_frame.pack(fill="x", padx=10, pady=8)
            content_frame.grid_columnconfigure(1, weight=1)
            
            ctk.CTkLabel(
                content_frame,
                text="✓",
                font=ctk.CTkFont(size=14, weight="bold"),
                text_color=color
            ).grid(row=0, column=0, padx=(0, 10))
            
            ctk.CTkLabel(
                content_frame,
                text=subject,
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color="#FFFFFF"
            ).grid(row=0, column=1, sticky="w")
            
            button_frame = ctk.CTkFrame(subject_card, fg_color="transparent")
            button_frame.pack(fill="x", padx=10, pady=(0, 8))
            
            def create_edit_handler(subj):
                def edit_subject():
                    self._show_subject_edit_dialog(subj, section_title)
                return edit_subject
            
            ctk.CTkButton(
                button_frame,
                text="✏️ Edit",
                command=create_edit_handler(subject),
                fg_color="#00A0A0",
                hover_color="#008080",
                width=100,
                font=ctk.CTkFont(size=10)
            ).pack(side="left", padx=3)
            
            ctk.CTkButton(
                button_frame,
                text="📄 Content",
                command=lambda s=subject: self._show_content_manager(s),
                fg_color="#1F90FF",
                hover_color="#1570CC",
                width=100,
                font=ctk.CTkFont(size=10)
            ).pack(side="left", padx=3)
            
            ctk.CTkButton(
                button_frame,
                text="📋 Chapters",
                command=lambda s=subject: self._show_chapters_manager(s),
                fg_color="#9933FF",
                hover_color="#7722CC",
                width=100,
                font=ctk.CTkFont(size=10)
            ).pack(side="left", padx=3)
    
    def _show_subject_edit_dialog(self, subject_name, section_type):
        """Show dialog to edit subject details."""
        edit_window = ctk.CTkToplevel(self.parent_frame)
        edit_window.title(f"Edit Subject: {subject_name}")
        edit_window.geometry("600x400")
        edit_window.resizable(False, False)
        
        edit_window.update_idletasks()
        screen_width = edit_window.winfo_screenwidth()
        screen_height = edit_window.winfo_screenheight()
        x = (screen_width - 600) // 2
        y = (screen_height - 400) // 2
        edit_window.geometry(f"600x400+{x}+{y}")
        
        form_frame = ctk.CTkFrame(edit_window, fg_color="transparent")
        form_frame.pack(fill="both", expand=True, padx=20, pady=20)
        form_frame.grid_columnconfigure(1, weight=1)
        
        ctk.CTkLabel(
            form_frame,
            text=f"Subject: {subject_name}",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#FFD700"
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 15))
        
        ctk.CTkLabel(form_frame, text="Subject Code:").grid(row=1, column=0, sticky="w", padx=10, pady=10)
        code_entry = ctk.CTkEntry(form_frame, width=400)
        code_entry.grid(row=1, column=1, sticky="ew", padx=10, pady=10)
        code_entry.insert(0, subject_name[:3].upper())
        
        ctk.CTkLabel(form_frame, text="Description:").grid(row=2, column=0, sticky="nw", padx=10, pady=10)
        desc_entry = ctk.CTkTextbox(form_frame, width=400, height=120)
        desc_entry.grid(row=2, column=1, sticky="ew", padx=10, pady=10)
        desc_entry.insert("1.0", f"Comprehensive curriculum for {subject_name}")
        
        ctk.CTkLabel(form_frame, text="Max Score:").grid(row=3, column=0, sticky="w", padx=10, pady=10)
        max_score_entry = ctk.CTkEntry(form_frame, width=400)
        max_score_entry.grid(row=3, column=1, sticky="ew", padx=10, pady=10)
        max_score_entry.insert(0, "100")
        
        button_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        button_frame.grid(row=4, column=0, columnspan=2, sticky="ew", pady=20)
        
        def save_changes():
            code = code_entry.get().strip()
            description = desc_entry.get("1.0", "end").strip()
            max_score = max_score_entry.get().strip()
            
            if not code or not description or not max_score:
                show_warning(edit_window, "Missing Data", "Please fill all fields.")
                return
            
            try:
                int(max_score)
            except ValueError:
                show_error(edit_window, "Invalid Input", "Max Score must be a number.")
                return
            
            show_success(edit_window, "Success", f"✅ Subject '{subject_name}' updated successfully!")
            edit_window.destroy()
        
        ctk.CTkButton(
            button_frame,
            text="💾 Save Changes",
            command=save_changes,
            fg_color="#00CC00",
            hover_color="#00A000",
            width=150
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            button_frame,
            text="❌ Cancel",
            command=edit_window.destroy,
            fg_color="#555555",
            hover_color="#333333",
            width=100
        ).pack(side="left", padx=5)
    
    def _show_content_manager(self, subject_name):
        """Show content manager for subject."""
        content_window = ctk.CTkToplevel(self.parent_frame)
        content_window.title(f"Content Manager: {subject_name}")
        content_window.geometry("700x500")
        
        content_window.update_idletasks()
        screen_width = content_window.winfo_screenwidth()
        screen_height = content_window.winfo_screenheight()
        x = (screen_width - 700) // 2
        y = (screen_height - 500) // 2
        content_window.geometry(f"700x500+{x}+{y}")
        
        ctk.CTkLabel(
            content_window,
            text=f"📄 Learning Materials - {subject_name}",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#FFD700"
        ).pack(pady=15)
        
        content_frame = ctk.CTkFrame(content_window, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=20, pady=10)
        content_frame.grid_columnconfigure(0, weight=1)
        
        ctk.CTkLabel(
            content_frame,
            text="📚 Available Learning Materials:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#33FFCC"
        ).grid(row=0, column=0, sticky="w", pady=(0, 10))
        
        materials = [
            {"name": "Textbook PDF", "type": "PDF", "size": "12.5 MB", "uploaded": "2024-10-15"},
            {"name": "Video Lectures", "type": "Video", "size": "450 MB", "uploaded": "2024-10-14"},
            {"name": "Practice Questions", "type": "Document", "size": "3.2 MB", "uploaded": "2024-10-13"},
            {"name": "Sample Papers", "type": "PDF", "size": "8.7 MB", "uploaded": "2024-10-12"},
        ]
        
        scroll_frame = ctk.CTkScrollableFrame(content_frame, fg_color="transparent")
        scroll_frame.grid(row=1, column=0, sticky="nsew", pady=10)
        content_frame.grid_rowconfigure(1, weight=1)
        
        for material in materials:
            material_card = ctk.CTkFrame(scroll_frame, fg_color="#2A2A3A", corner_radius=8)
            material_card.pack(fill="x", pady=8, padx=5)
            
            info_frame = ctk.CTkFrame(material_card, fg_color="transparent")
            info_frame.pack(fill="x", padx=10, pady=(8, 5))
            info_frame.grid_columnconfigure(1, weight=1)
            
            ctk.CTkLabel(
                info_frame,
                text=f"📎 {material['name']}",
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color="#33FFCC"
            ).grid(row=0, column=0, sticky="w")
            
            ctk.CTkLabel(
                info_frame,
                text=f"{material['type']} | {material['size']} | Uploaded: {material['uploaded']}",
                font=ctk.CTkFont(size=9),
                text_color="#AAAAAA"
            ).grid(row=0, column=1, sticky="e")
            
            button_frame = ctk.CTkFrame(material_card, fg_color="transparent")
            button_frame.pack(fill="x", padx=10, pady=(0, 8))
            
            ctk.CTkButton(
                button_frame,
                text="📥 Download",
                fg_color="#1F90FF",
                hover_color="#1570CC",
                width=100,
                font=ctk.CTkFont(size=9)
            ).pack(side="left", padx=3)
            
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
                text="🗑️ Delete",
                fg_color="#CC3333",
                hover_color="#A02020",
                width=80,
                font=ctk.CTkFont(size=9)
            ).pack(side="left", padx=3)
        
        upload_frame = ctk.CTkFrame(content_window, fg_color="#1E1E2C", corner_radius=10)
        upload_frame.pack(fill="x", padx=20, pady=10)
        
        def open_upload_dialog():
            upload_win = ctk.CTkToplevel(content_window)
            upload_win.title("Upload New Material")
            upload_win.geometry("400x220")
            upload_win.resizable(False, False)
            upload_win.update_idletasks()
            x = (upload_win.winfo_screenwidth() - 400) // 2
            y = (upload_win.winfo_screenheight() - 220) // 2
            upload_win.geometry(f"400x220+{x}+{y}")

            f = ctk.CTkFrame(upload_win, fg_color="transparent")
            f.pack(fill="both", expand=True, padx=20, pady=15)
            f.grid_columnconfigure(1, weight=1)

            ctk.CTkLabel(f, text="File Name:").grid(row=0, column=0, sticky="w", pady=8)
            name_entry = ctk.CTkEntry(f, width=250)
            name_entry.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=8)

            ctk.CTkLabel(f, text="File Type:").grid(row=1, column=0, sticky="w", pady=8)
            type_var = tk.StringVar(value="PDF")
            ctk.CTkOptionMenu(f, values=["PDF", "Video", "Document", "Other"],
                              variable=type_var, width=250).grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=8)

            def do_upload():
                name = name_entry.get().strip()
                if not name:
                    show_warning(upload_win, "Missing Data", "Please enter a file name.")
                    return
                show_success(upload_win, "Uploaded", f"✅ '{name}' uploaded successfully!")
                upload_win.destroy()

            btn_f = ctk.CTkFrame(f, fg_color="transparent")
            btn_f.grid(row=2, column=0, columnspan=2, pady=15)
            ctk.CTkButton(btn_f, text="⬆️ Upload", command=do_upload,
                          fg_color="#00CC00", hover_color="#00A000", width=120).pack(side="left", padx=5)
            ctk.CTkButton(btn_f, text="❌ Cancel", command=upload_win.destroy,
                          fg_color="#555555", hover_color="#333333", width=100).pack(side="left", padx=5)
        
        ctk.CTkButton(
            upload_frame,
            text="⬆️ Upload New Material",
            fg_color="#00CC00",
            hover_color="#00A000",
            font=ctk.CTkFont(size=11, weight="bold"),
            command=open_upload_dialog
        ).pack(pady=10, padx=10)
    
    def _show_chapters_manager(self, subject_name):
        """Show chapters manager for subject."""
        chapters_window = ctk.CTkToplevel(self.parent_frame)
        chapters_window.title(f"Chapters Manager: {subject_name}")
        chapters_window.geometry("700x500")
        
        chapters_window.update_idletasks()
        screen_width = chapters_window.winfo_screenwidth()
        screen_height = chapters_window.winfo_screenheight()
        x = (screen_width - 700) // 2
        y = (screen_height - 500) // 2
        chapters_window.geometry(f"700x500+{x}+{y}")
        
        ctk.CTkLabel(
            chapters_window,
            text=f"📋 Chapters - {subject_name}",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#FFD700"
        ).pack(pady=15)
        
        chapters_frame = ctk.CTkFrame(chapters_window, fg_color="transparent")
        chapters_frame.pack(fill="both", expand=True, padx=20, pady=10)
        chapters_frame.grid_columnconfigure(0, weight=1)
        
        ctk.CTkLabel(
            chapters_frame,
            text="📚 Syllabus Chapters:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#33FFCC"
        ).grid(row=0, column=0, sticky="w", pady=(0, 10))
        
        chapters = [
            {"num": 1, "name": "Introduction & Fundamentals", "topics": 5},
            {"num": 2, "name": "Core Concepts", "topics": 8},
            {"num": 3, "name": "Advanced Topics", "topics": 6},
            {"num": 4, "name": "Applications & Practice", "topics": 7},
            {"num": 5, "name": "Review & Assessment", "topics": 4},
        ]
        
        scroll_frame = ctk.CTkScrollableFrame(chapters_frame, fg_color="transparent")
        scroll_frame.grid(row=1, column=0, sticky="nsew", pady=10)
        chapters_frame.grid_rowconfigure(1, weight=1)
        
        for chapter in chapters:
            chapter_card = ctk.CTkFrame(scroll_frame, fg_color="#2A2A3A", corner_radius=8)
            chapter_card.pack(fill="x", pady=8, padx=5)
            
            info_frame = ctk.CTkFrame(chapter_card, fg_color="transparent")
            info_frame.pack(fill="x", padx=10, pady=(8, 5))
            info_frame.grid_columnconfigure(1, weight=1)
            
            ctk.CTkLabel(
                info_frame,
                text=f"📖 Chapter {chapter['num']}: {chapter['name']}",
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color="#33FFCC"
            ).grid(row=0, column=0, sticky="w")
            
            ctk.CTkLabel(
                info_frame,
                text=f"{chapter['topics']} Topics",
                font=ctk.CTkFont(size=9),
                text_color="#AAAAAA"
            ).grid(row=0, column=1, sticky="e")
            
            button_frame = ctk.CTkFrame(chapter_card, fg_color="transparent")
            button_frame.pack(fill="x", padx=10, pady=(0, 8))
            
            ctk.CTkButton(
                button_frame,
                text="👁️ View Topics",
                fg_color="#1F90FF",
                hover_color="#1570CC",
                width=120,
                font=ctk.CTkFont(size=9)
            ).pack(side="left", padx=3)
            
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
                text="🗑️ Delete",
                fg_color="#CC3333",
                hover_color="#A02020",
                width=80,
                font=ctk.CTkFont(size=9)
            ).pack(side="left", padx=3)
        
        add_frame = ctk.CTkFrame(chapters_window, fg_color="#1E1E2C", corner_radius=10)
        add_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkButton(
            add_frame,
            text="➕ Add New Chapter",
            fg_color="#00CC00",
            hover_color="#00A000",
            font=ctk.CTkFont(size=11, weight="bold")
        ).pack(pady=10, padx=10)