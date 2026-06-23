"""Exam Scheduler - Automated Timetable with Conflict Detection"""
import core.data_manager as dm
from datetime import datetime, timedelta
import customtkinter as ctk

def check_conflicts(date, time_slot, teacher_id=None, room_id=None):
    """Check for scheduling conflicts"""
    conn = dm.get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    conflicts = []
    
    # Teacher conflict
    if teacher_id:
        cursor.execute("""
            SELECT COUNT(*) as count FROM exam_schedule
            WHERE date = %s AND time_slot = %s AND teacher_id = %s
        """, (date, time_slot, teacher_id))
        if cursor.fetchone()['count'] > 0:
            conflicts.append("Teacher already scheduled")
    
    # Room conflict
    if room_id:
        cursor.execute("""
            SELECT COUNT(*) as count FROM exam_schedule
            WHERE date = %s AND time_slot = %s AND room_id = %s
        """, (date, time_slot, room_id))
        if cursor.fetchone()['count'] > 0:
            conflicts.append("Room already booked")
    
    conn.close()
    return conflicts

def schedule_exam(subject_id, class_id, date, time_slot, teacher_id, room_id, exam_type='midterm'):
    """Schedule an exam with conflict detection"""
    conflicts = check_conflicts(date, time_slot, teacher_id, room_id)
    if conflicts:
        return False, f"Conflicts: {', '.join(conflicts)}"
    
    conn = dm.get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO exam_schedule (subject_id, class_id, date, time_slot, teacher_id, room_id, exam_type)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (subject_id, class_id, date, time_slot, teacher_id, room_id, exam_type))
        conn.commit()
        return True, cursor.lastrowid
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()

def generate_exam_timetable(class_id, start_date, exam_type='midterm'):
    """Auto-generate exam timetable for a class"""
    subjects = dm.fetch_subjects_for_class(class_id)
    time_slots = ['09:00-11:00', '11:30-13:30', '14:00-16:00']
    
    schedule = []
    current_date = datetime.strptime(start_date, '%Y-%m-%d')
    slot_index = 0
    
    for subject in subjects:
        # Find available teacher
        teacher = dm.fetch_teacher_for_subject(subject['id'], class_id)
        
        # Find available room
        room_id = 1  # Simplified - should query available rooms
        
        # Schedule exam
        while True:
            time_slot = time_slots[slot_index % len(time_slots)]
            conflicts = check_conflicts(current_date.strftime('%Y-%m-%d'), time_slot, 
                                       teacher['id'] if teacher else None, room_id)
            
            if not conflicts:
                success, result = schedule_exam(
                    subject['id'], class_id, 
                    current_date.strftime('%Y-%m-%d'),
                    time_slot, teacher['id'] if teacher else None,
                    room_id, exam_type
                )
                if success:
                    schedule.append({
                        'subject': subject['name'],
                        'date': current_date.strftime('%Y-%m-%d'),
                        'time': time_slot
                    })
                    break
            
            slot_index += 1
            if slot_index % len(time_slots) == 0:
                current_date += timedelta(days=1)
                # Skip weekends
                while current_date.weekday() >= 5:
                    current_date += timedelta(days=1)
    
    return schedule

def get_exam_schedule(class_id, start_date=None, end_date=None):
    """Get exam schedule for a class"""
    conn = dm.get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    query = """
        SELECT es.*, s.name as subject_name, t.name as teacher_name
        FROM exam_schedule es
        JOIN subjects s ON es.subject_id = s.id
        LEFT JOIN teachers t ON es.teacher_id = t.id
        WHERE es.class_id = %s
    """
    params = [class_id]
    
    if start_date:
        query += " AND es.date >= %s"
        params.append(start_date)
    if end_date:
        query += " AND es.date <= %s"
        params.append(end_date)
    
    query += " ORDER BY es.date, es.time_slot"
    
    cursor.execute(query, params)
    schedule = cursor.fetchall()
    conn.close()
    return schedule

class ExamSchedulerUI:
    def __init__(self, parent):
        self.parent = parent
    
    def create_ui(self):
        main_frame = ctk.CTkFrame(self.parent, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(main_frame, text="📅 Exam Scheduler",
                    font=ctk.CTkFont(size=20, weight="bold"),
                    text_color="#FFD700").pack(pady=15)
        
        # Auto-generate form
        form_frame = ctk.CTkFrame(main_frame, fg_color="#1E1E2C", corner_radius=10)
        form_frame.pack(fill="x", pady=10, padx=10)
        form_frame.grid_columnconfigure(1, weight=1)
        
        ctk.CTkLabel(form_frame, text="Class:").grid(row=0, column=0, padx=10, pady=10, sticky="w")
        classes = dm.fetch_classes()
        class_var = ctk.StringVar(value=classes[0]['name'] if classes else "")
        class_menu = ctk.CTkOptionMenu(form_frame, values=[c['name'] for c in classes], variable=class_var)
        class_menu.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        
        ctk.CTkLabel(form_frame, text="Start Date:").grid(row=1, column=0, padx=10, pady=10, sticky="w")
        date_entry = ctk.CTkEntry(form_frame, placeholder_text="YYYY-MM-DD")
        date_entry.grid(row=1, column=1, padx=10, pady=10, sticky="ew")
        
        def generate_action():
            class_name = class_var.get()
            class_id = next((c['id'] for c in classes if c['name'] == class_name), None)
            start_date = date_entry.get()
            
            if class_id and start_date:
                schedule = generate_exam_timetable(class_id, start_date)
                from ui_modules import show_success
                show_success(self.parent, "Success", f"Generated timetable for {len(schedule)} exams!")
        
        ctk.CTkButton(form_frame, text="🔄 Auto-Generate Timetable",
                     command=generate_action,
                     fg_color="#00CC00", hover_color="#00A000").grid(row=2, column=0, columnspan=2, pady=15)
