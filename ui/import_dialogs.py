import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
import core.data_manager as dm
import csv
import json
import os

def show_student_import_dialog(parent_window, report_textbox=None):
    """Show student import dialog with class selection"""
    import_window = ctk.CTkToplevel(parent_window)
    import_window.title("📥 Import Student Data")
    import_window.geometry("600x500")
    import_window.resizable(False, False)
    
    import_window.update_idletasks()
    screen_width = import_window.winfo_screenwidth()
    screen_height = import_window.winfo_screenheight()
    x = (screen_width - 600) // 2
    y = (screen_height - 500) // 2
    import_window.geometry(f"600x500+{x}+{y}")
    
    form_frame = ctk.CTkFrame(import_window, fg_color="transparent")
    form_frame.pack(fill="both", expand=True, padx=20, pady=20)
    form_frame.grid_columnconfigure(1, weight=1)
    
    ctk.CTkLabel(
        form_frame,
        text="📥 Import Student Data",
        font=ctk.CTkFont(size=18, weight="bold"),
        text_color="#FFD700"
    ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 20))
    
    # Step 1: Class selection
    ctk.CTkLabel(
        form_frame,
        text="Step 1: Select Class",
        font=ctk.CTkFont(size=12, weight="bold"),
        text_color="#33FFCC"
    ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(10, 5))
    
    ctk.CTkLabel(form_frame, text="Class:").grid(row=2, column=0, sticky="w", padx=10, pady=10)
    classes = dm.fetch_classes()
    class_names = [c['name'] for c in classes]
    class_ids = {c['name']: c['id'] for c in classes}
    
    class_var = tk.StringVar(value=class_names[0] if class_names else "")
    class_dropdown = ctk.CTkOptionMenu(
        form_frame,
        values=class_names,
        variable=class_var,
        width=300
    )
    class_dropdown.grid(row=2, column=1, sticky="ew", padx=10, pady=10)
    
    # Step 2: File selection
    ctk.CTkLabel(
        form_frame,
        text="Step 2: Select File",
        font=ctk.CTkFont(size=12, weight="bold"),
        text_color="#33FFCC"
    ).grid(row=3, column=0, columnspan=2, sticky="w", pady=(20, 5))
    
    ctk.CTkLabel(form_frame, text="File:").grid(row=4, column=0, sticky="w", padx=10, pady=10)
    file_path_var = tk.StringVar(value="No file selected")
    file_label = ctk.CTkLabel(
        form_frame,
        textvariable=file_path_var,
        text_color="#AAAAAA",
        font=ctk.CTkFont(size=10)
    )
    file_label.grid(row=4, column=1, sticky="ew", padx=10, pady=10)
    
    selected_file = {"path": None}
    
    def browse_file():
        file_path = filedialog.askopenfilename(
            title="Select Student Data File",
            filetypes=(("CSV files", "*.csv"), ("JSON files", "*.json"), ("All files", "*.*"))
        )
        if file_path:
            selected_file["path"] = file_path
            file_path_var.set(os.path.basename(file_path))
    
    ctk.CTkButton(
        form_frame,
        text="Browse",
        command=browse_file,
        fg_color="#00A0A0",
        hover_color="#008080",
        width=100
    ).grid(row=4, column=1, sticky="e", padx=10, pady=10)
    
    # File format info
    ctk.CTkLabel(
        form_frame,
        text="📋 Expected Format:\nCSV: roll_no, name, email\nJSON: [{\"roll_no\": \"...\", \"name\": \"...\", \"email\": \"...\"}]",
        font=ctk.CTkFont(size=9),
        text_color="#AAAAAA",
        justify="left"
    ).grid(row=5, column=0, columnspan=2, sticky="w", padx=10, pady=10)
    
    button_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
    button_frame.grid(row=6, column=0, columnspan=2, sticky="ew", pady=20)
    
    def perform_import():
        """Perform student import with class assignment"""
        if not selected_file["path"]:
            messagebox.showerror("Error", "Please select a file to import.")
            return
        
        class_name = class_var.get()
        class_id = class_ids.get(class_name)
        file_path = selected_file["path"]
        
        if not class_name or not class_id:
            messagebox.showerror("Error", "Please select a class.")
            return
        
        try:
            imported_count = 0
            errors = 0
            
            # Read file
            if file_path.endswith('.csv'):
                with open(file_path, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        try:
                            roll_no = row.get('roll_no', '').strip()
                            name = row.get('name', '').strip()
                            email = row.get('email', '').strip()
                            
                            if roll_no and name:
                                success, msg = dm.insert_student(
                                    name,
                                    roll_no,
                                    class_id,
                                    email
                                )
                                if success:
                                    imported_count += 1
                                else:
                                    errors += 1
                            else:
                                errors += 1
                        except Exception as e:
                            errors += 1
            
            elif file_path.endswith('.json'):
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        for row in data:
                            try:
                                roll_no = row.get('roll_no', '').strip()
                                name = row.get('name', '').strip()
                                email = row.get('email', '').strip()
                                
                                if roll_no and name:
                                    success, msg = dm.insert_student(
                                        name,
                                        roll_no,
                                        class_id,
                                        email
                                    )
                                    if success:
                                        imported_count += 1
                                    else:
                                        errors += 1
                                else:
                                    errors += 1
                            except Exception as e:
                                errors += 1
            
            # Show result
            if imported_count > 0:
                message = f"✅ Imported {imported_count} students to {class_name}"
                if errors > 0:
                    message += f"\n⚠️ {errors} records had errors"
                messagebox.showinfo("Import Complete", message)
            else:
                messagebox.showerror("Import Failed", f"No students imported. {errors} errors found.")
            
            import_window.destroy()
        
        except Exception as e:
            messagebox.showerror("Error", f"Import failed: {str(e)}")
    
    ctk.CTkButton(
        button_frame,
        text="📥 Import",
        command=perform_import,
        fg_color="#00CC00",
        hover_color="#00A000",
        width=150
    ).pack(side="left", padx=5)
    
    ctk.CTkButton(
        button_frame,
        text="❌ Cancel",
        command=import_window.destroy,
        fg_color="#555555",
        hover_color="#333333",
        width=100
    ).pack(side="left", padx=5)

def show_scores_import_dialog(parent_window, report_textbox=None):
    """Show scores import dialog with class selection"""
    import_window = ctk.CTkToplevel(parent_window)
    import_window.title("📥 Import Scores")
    import_window.geometry("600x550")
    import_window.resizable(False, False)
    
    import_window.update_idletasks()
    screen_width = import_window.winfo_screenwidth()
    screen_height = import_window.winfo_screenheight()
    x = (screen_width - 600) // 2
    y = (screen_height - 550) // 2
    import_window.geometry(f"600x550+{x}+{y}")
    
    form_frame = ctk.CTkFrame(import_window, fg_color="transparent")
    form_frame.pack(fill="both", expand=True, padx=20, pady=20)
    form_frame.grid_columnconfigure(1, weight=1)
    
    ctk.CTkLabel(
        form_frame,
        text="📥 Import Student Scores",
        font=ctk.CTkFont(size=18, weight="bold"),
        text_color="#FFD700"
    ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 20))
    
    # Step 1: Class selection
    ctk.CTkLabel(
        form_frame,
        text="Step 1: Select Class",
        font=ctk.CTkFont(size=12, weight="bold"),
        text_color="#33FFCC"
    ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(10, 5))
    
    ctk.CTkLabel(form_frame, text="Class:").grid(row=2, column=0, sticky="w", padx=10, pady=10)
    classes = dm.fetch_classes()
    class_names = [c['name'] for c in classes]
    class_ids = {c['name']: c['id'] for c in classes}
    
    class_var = tk.StringVar(value=class_names[0] if class_names else "")
    class_dropdown = ctk.CTkOptionMenu(
        form_frame,
        values=class_names,
        variable=class_var,
        width=300
    )
    class_dropdown.grid(row=2, column=1, sticky="ew", padx=10, pady=10)
    
    # Step 2: File selection
    ctk.CTkLabel(
        form_frame,
        text="Step 2: Select File",
        font=ctk.CTkFont(size=12, weight="bold"),
        text_color="#33FFCC"
    ).grid(row=3, column=0, columnspan=2, sticky="w", pady=(20, 5))
    
    ctk.CTkLabel(form_frame, text="File:").grid(row=4, column=0, sticky="w", padx=10, pady=10)
    file_path_var = tk.StringVar(value="No file selected")
    file_label = ctk.CTkLabel(
        form_frame,
        textvariable=file_path_var,
        text_color="#AAAAAA",
        font=ctk.CTkFont(size=10)
    )
    file_label.grid(row=4, column=1, sticky="ew", padx=10, pady=10)
    
    selected_file = {"path": None}
    
    def browse_file():
        file_path = filedialog.askopenfilename(
            title="Select Scores File",
            filetypes=(("CSV files", "*.csv"), ("JSON files", "*.json"), ("All files", "*.*"))
        )
        if file_path:
            selected_file["path"] = file_path
            file_path_var.set(os.path.basename(file_path))
    
    ctk.CTkButton(
        form_frame,
        text="Browse",
        command=browse_file,
        fg_color="#00A0A0",
        hover_color="#008080",
        width=100
    ).grid(row=4, column=1, sticky="e", padx=10, pady=10)
    
    # File format info
    ctk.CTkLabel(
        form_frame,
        text="📋 Expected Format:\nCSV: roll_no, subject, score, exam_name\nJSON: [{\"roll_no\": \"...\", \"subject\": \"...\", \"score\": ..., \"exam_name\": \"...\"}]",
        font=ctk.CTkFont(size=9),
        text_color="#AAAAAA",
        justify="left"
    ).grid(row=5, column=0, columnspan=2, sticky="w", padx=10, pady=10)
    
    button_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
    button_frame.grid(row=6, column=0, columnspan=2, sticky="ew", pady=20)
    
    def perform_import():
        """Perform scores import with class assignment"""
        if not selected_file["path"]:
            messagebox.showerror("Error", "Please select a file to import.")
            return
        
        class_name = class_var.get()
        class_id = class_ids.get(class_name)
        file_path = selected_file["path"]
        
        if not class_name or not class_id:
            messagebox.showerror("Error", "Please select a class.")
            return
        
        try:
            imported_count = 0
            errors = 0
            
            # Read file
            if file_path.endswith('.csv'):
                with open(file_path, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        try:
                            roll_no = row.get('roll_no', '').strip()
                            subject = row.get('subject', '').strip()
                            score = float(row.get('score', 0))
                            exam_name = row.get('exam_name', 'Exam').strip()
                            
                            if roll_no and subject and score >= 0:
                                student = dm.get_student_by_roll(roll_no)
                                if student:
                                    success, msg = dm.insert_score_with_class(
                                        student['id'],
                                        subject,
                                        score,
                                        exam_name,
                                        class_id
                                    )
                                    if success:
                                        imported_count += 1
                                    else:
                                        errors += 1
                                else:
                                    errors += 1
                            else:
                                errors += 1
                        except Exception as e:
                            errors += 1
            
            elif file_path.endswith('.json'):
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        for row in data:
                            try:
                                roll_no = row.get('roll_no', '').strip()
                                subject = row.get('subject', '').strip()
                                score = float(row.get('score', 0))
                                exam_name = row.get('exam_name', 'Exam').strip()
                                
                                if roll_no and subject and score >= 0:
                                    student = dm.get_student_by_roll(roll_no)
                                    if student:
                                        success, msg = dm.insert_score_with_class(
                                            student['id'],
                                            subject,
                                            score,
                                            exam_name,
                                            class_id
                                        )
                                        if success:
                                            imported_count += 1
                                        else:
                                            errors += 1
                                    else:
                                        errors += 1
                                else:
                                    errors += 1
                            except Exception as e:
                                errors += 1
            
            # Show result
            if imported_count > 0:
                message = f"✅ Imported {imported_count} score records for {class_name}"
                if errors > 0:
                    message += f"\n⚠️ {errors} records had errors"
                messagebox.showinfo("Import Complete", message)
            else:
                messagebox.showerror("Import Failed", f"No scores imported. {errors} errors found.")
            
            import_window.destroy()
        
        except Exception as e:
            messagebox.showerror("Error", f"Import failed: {str(e)}")
    
    ctk.CTkButton(
        button_frame,
        text="📥 Import",
        command=perform_import,
        fg_color="#00CC00",
        hover_color="#00A000",
        width=150
    ).pack(side="left", padx=5)
    
    ctk.CTkButton(
        button_frame,
        text="❌ Cancel",
        command=import_window.destroy,
        fg_color="#555555",
        hover_color="#333333",
        width=100
    ).pack(side="left", padx=5)
