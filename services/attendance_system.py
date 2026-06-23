"""Attendance System - Daily Marking & Analytics"""
import core.data_manager as dm
from datetime import datetime, timedelta
import customtkinter as ctk

try:
    import guardian_pulse as _gp
    _GP_AVAILABLE = True
except Exception:
    _GP_AVAILABLE = False

def mark_attendance(student_id, date, status='present'):
    """Mark attendance for a student. Enqueues Guardian Pulse alert if absent."""
    conn = dm.get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO attendance (student_id, date, status)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE status = %s
        """, (student_id, date, status, status))
        conn.commit()
        # Enqueue 30-min delayed parent email if absent
        if status == 'absent' and _GP_AVAILABLE:
            try:
                _gp.enqueue_absence_alert(student_id, str(date))
            except Exception:
                pass
        return True
    except Exception as e:
        conn.rollback()
        return False
    finally:
        conn.close()

def bulk_mark_attendance(class_id, date, attendance_data):
    """Bulk mark attendance for entire class"""
    students = dm.fetch_students_by_class(class_id)
    for student in students:
        status = attendance_data.get(student['id'], 'absent')
        mark_attendance(student['id'], date, status)

def get_attendance_report(class_id, month, year):
    """Generate attendance report for class"""
    conn = dm.get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT s.name, s.roll_no,
               COUNT(CASE WHEN a.status = 'present' THEN 1 END) as present,
               COUNT(CASE WHEN a.status = 'absent' THEN 1 END) as absent,
               COUNT(*) as total
        FROM students s
        LEFT JOIN attendance a ON s.id = a.student_id
        WHERE s.class_id = %s AND MONTH(a.date) = %s AND YEAR(a.date) = %s
        GROUP BY s.id
    """, (class_id, month, year))
    report = cursor.fetchall()
    conn.close()
    return report

def get_attendance_percentage(student_id, days=30):
    """Get attendance percentage for student"""
    conn = dm.get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT COUNT(CASE WHEN status = 'present' THEN 1 END) * 100.0 / COUNT(*) as percentage
        FROM attendance
        WHERE student_id = %s AND date >= DATE_SUB(CURDATE(), INTERVAL %s DAY)
    """, (student_id, days))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result and result[0] else 0

class AttendanceUI:
    def __init__(self, parent, class_id):
        self.parent = parent
        self.class_id = class_id
    
    def create_ui(self):
        main_frame = ctk.CTkFrame(self.parent, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(main_frame, text="📅 Attendance Management",
                    font=ctk.CTkFont(size=20, weight="bold"),
                    text_color="#FFD700").pack(pady=15)
        
        # Date selector
        date_frame = ctk.CTkFrame(main_frame, fg_color="#1E1E2C")
        date_frame.pack(fill="x", pady=10, padx=10)
        
        ctk.CTkLabel(date_frame, text="Date:").pack(side="left", padx=10)
        date_entry = ctk.CTkEntry(date_frame, placeholder_text="YYYY-MM-DD")
        date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
        date_entry.pack(side="left", padx=10)
        
        # Student list
        scroll = ctk.CTkScrollableFrame(main_frame, fg_color="transparent")
        scroll.pack(fill="both", expand=True, pady=10)
        
        students = dm.fetch_students_by_class(self.class_id)
        attendance_vars = {}
        
        for student in students:
            student_frame = ctk.CTkFrame(scroll, fg_color="#2A2A3A", corner_radius=8)
            student_frame.pack(fill="x", pady=5, padx=5)
            
            ctk.CTkLabel(student_frame, text=f"{student['roll_no']} - {student['name']}",
                        font=ctk.CTkFont(size=12)).pack(side="left", padx=15, pady=10)
            
            var = ctk.StringVar(value="present")
            attendance_vars[student['id']] = var
            
            ctk.CTkRadioButton(student_frame, text="Present", variable=var,
                              value="present").pack(side="right", padx=5)
            ctk.CTkRadioButton(student_frame, text="Absent", variable=var,
                              value="absent").pack(side="right", padx=5)
        
        # Submit button
        def submit_attendance():
            date = date_entry.get()
            for student_id, var in attendance_vars.items():
                mark_attendance(student_id, date, var.get())
            from ui_modules import show_success
            show_success(self.parent, "Success", "Attendance marked successfully!")
        
        ctk.CTkButton(main_frame, text="✅ Submit Attendance",
                     command=submit_attendance,
                     fg_color="#00CC00", hover_color="#00A000").pack(pady=15)
