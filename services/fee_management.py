"""Fee Management - Payment Tracking & Receipt Generation"""
import core.data_manager as dm
from datetime import datetime
import customtkinter as ctk
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table
from reportlab.lib.styles import getSampleStyleSheet

def create_fee_structure(class_id, amount, term, due_date):
    """Create fee structure for a class"""
    conn = dm.get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO fee_structure (class_id, amount, term, due_date)
            VALUES (%s, %s, %s, %s)
        """, (class_id, amount, term, due_date))
        conn.commit()
        return True, cursor.lastrowid
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()

def record_payment(student_id, amount, payment_mode, transaction_id=None):
    """Record fee payment"""
    conn = dm.get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO fee_payments (student_id, amount, payment_date, payment_mode, transaction_id)
            VALUES (%s, %s, NOW(), %s, %s)
        """, (student_id, amount, payment_mode, transaction_id))
        conn.commit()
        return True, cursor.lastrowid
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()

def get_fee_status(student_id):
    """Get fee status for student"""
    conn = dm.get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT 
            COALESCE(SUM(fs.amount), 0) as total_due,
            COALESCE(SUM(fp.amount), 0) as total_paid
        FROM students s
        JOIN fee_structure fs ON s.class_id = fs.class_id
        LEFT JOIN fee_payments fp ON s.id = fp.student_id
        WHERE s.id = %s
    """, (student_id,))
    result = cursor.fetchone()
    conn.close()
    
    if result:
        due = result['total_due'] - result['total_paid']
        return {'paid': due <= 0, 'due': max(0, due), 'total_paid': result['total_paid']}
    return {'paid': True, 'due': 0, 'total_paid': 0}

def generate_receipt(payment_id, student_id):
    """Generate payment receipt PDF"""
    conn = dm.get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT fp.*, s.name, s.roll_no, c.name as class_name
        FROM fee_payments fp
        JOIN students s ON fp.student_id = s.id
        JOIN classes c ON s.class_id = c.id
        WHERE fp.id = %s
    """, (payment_id,))
    payment = cursor.fetchone()
    conn.close()
    
    if not payment:
        return False, "Payment not found"
    
    filename = f"receipts/receipt_{payment_id}_{int(datetime.now().timestamp())}.pdf"
    doc = SimpleDocTemplate(filename, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    story.append(Paragraph("FEE PAYMENT RECEIPT", styles['Title']))
    story.append(Paragraph(f"Receipt No: {payment_id}", styles['Normal']))
    story.append(Paragraph(f"Student: {payment['name']} ({payment['roll_no']})", styles['Normal']))
    story.append(Paragraph(f"Class: {payment['class_name']}", styles['Normal']))
    story.append(Paragraph(f"Amount: ₹{payment['amount']}", styles['Normal']))
    story.append(Paragraph(f"Date: {payment['payment_date']}", styles['Normal']))
    story.append(Paragraph(f"Mode: {payment['payment_mode']}", styles['Normal']))
    
    doc.build(story)
    return True, filename

class FeeManagementUI:
    def __init__(self, parent):
        self.parent = parent
    
    def create_ui(self):
        main_frame = ctk.CTkFrame(self.parent, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(main_frame, text="💰 Fee Management",
                    font=ctk.CTkFont(size=20, weight="bold"),
                    text_color="#FFD700").pack(pady=15)
        
        # Payment form
        form_frame = ctk.CTkFrame(main_frame, fg_color="#1E1E2C", corner_radius=10)
        form_frame.pack(fill="x", pady=10, padx=10)
        form_frame.grid_columnconfigure(1, weight=1)
        
        ctk.CTkLabel(form_frame, text="Student Roll No:").grid(row=0, column=0, padx=10, pady=10, sticky="w")
        roll_entry = ctk.CTkEntry(form_frame, width=200)
        roll_entry.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        
        ctk.CTkLabel(form_frame, text="Amount:").grid(row=1, column=0, padx=10, pady=10, sticky="w")
        amount_entry = ctk.CTkEntry(form_frame, width=200)
        amount_entry.grid(row=1, column=1, padx=10, pady=10, sticky="ew")
        
        ctk.CTkLabel(form_frame, text="Payment Mode:").grid(row=2, column=0, padx=10, pady=10, sticky="w")
        mode_var = ctk.StringVar(value="Cash")
        mode_menu = ctk.CTkOptionMenu(form_frame, values=["Cash", "Online", "Cheque"], variable=mode_var)
        mode_menu.grid(row=2, column=1, padx=10, pady=10, sticky="ew")
        
        def process_payment():
            roll_no = roll_entry.get()
            amount = float(amount_entry.get())
            mode = mode_var.get()
            
            student = dm.get_student_by_roll(roll_no)
            if student:
                success, payment_id = record_payment(student['id'], amount, mode)
                if success:
                    generate_receipt(payment_id, student['id'])
                    from ui_modules import show_success
                    show_success(self.parent, "Success", f"Payment recorded! Receipt generated.")
        
        ctk.CTkButton(form_frame, text="💳 Process Payment",
                     command=process_payment,
                     fg_color="#00CC00", hover_color="#00A000").grid(row=3, column=0, columnspan=2, pady=15)
