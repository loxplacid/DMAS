"""Library Management - Book Tracking & Fine Calculation"""
import core.data_manager as dm
from datetime import datetime, timedelta
import customtkinter as ctk

def add_book(isbn, title, author, quantity):
    """Add book to library catalog"""
    conn = dm.get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO library_books (isbn, title, author, quantity, available)
            VALUES (%s, %s, %s, %s, %s)
        """, (isbn, title, author, quantity, quantity))
        conn.commit()
        return True, cursor.lastrowid
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()

def issue_book(student_id, book_id, due_date):
    """Issue book to student"""
    conn = dm.get_db_connection()
    cursor = conn.cursor()
    try:
        # Check availability
        cursor.execute("SELECT available FROM library_books WHERE id = %s", (book_id,))
        result = cursor.fetchone()
        if not result or result[0] <= 0:
            return False, "Book not available"
        
        # Issue book
        cursor.execute("""
            INSERT INTO library_issues (student_id, book_id, issue_date, due_date, status)
            VALUES (%s, %s, NOW(), %s, 'issued')
        """, (student_id, book_id, due_date))
        
        # Update availability
        cursor.execute("UPDATE library_books SET available = available - 1 WHERE id = %s", (book_id,))
        conn.commit()
        return True, cursor.lastrowid
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()

def return_book(issue_id):
    """Return book and calculate fine"""
    conn = dm.get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        # Get issue details
        cursor.execute("""
            SELECT li.*, lb.id as book_id
            FROM library_issues li
            JOIN library_books lb ON li.book_id = lb.id
            WHERE li.id = %s
        """, (issue_id,))
        issue = cursor.fetchone()
        
        if not issue:
            return False, "Issue not found", 0
        
        # Calculate fine (₹5 per day after due date)
        due_date = issue['due_date']
        days_overdue = max(0, (datetime.now().date() - due_date).days)
        fine = days_overdue * 5
        
        # Update issue status
        cursor.execute("""
            UPDATE library_issues
            SET status = 'returned', return_date = NOW(), fine = %s
            WHERE id = %s
        """, (fine, issue_id))
        
        # Update availability
        cursor.execute("UPDATE library_books SET available = available + 1 WHERE id = %s", (issue['book_id'],))
        conn.commit()
        return True, "Book returned successfully", fine
    except Exception as e:
        conn.rollback()
        return False, str(e), 0
    finally:
        conn.close()

def search_books(query):
    """Search books by title, author, or ISBN"""
    conn = dm.get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT * FROM library_books
        WHERE title LIKE %s OR author LIKE %s OR isbn LIKE %s
    """, (f"%{query}%", f"%{query}%", f"%{query}%"))
    books = cursor.fetchall()
    conn.close()
    return books

def get_student_borrowing_history(student_id):
    """Get borrowing history for student"""
    conn = dm.get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT li.*, lb.title, lb.author, lb.isbn
        FROM library_issues li
        JOIN library_books lb ON li.book_id = lb.id
        WHERE li.student_id = %s
        ORDER BY li.issue_date DESC
    """, (student_id,))
    history = cursor.fetchall()
    conn.close()
    return history

class LibraryUI:
    def __init__(self, parent):
        self.parent = parent
    
    def create_ui(self):
        main_frame = ctk.CTkFrame(self.parent, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(main_frame, text="📚 Library Management",
                    font=ctk.CTkFont(size=20, weight="bold"),
                    text_color="#FFD700").pack(pady=15)
        
        # Search bar
        search_frame = ctk.CTkFrame(main_frame, fg_color="#1E1E2C")
        search_frame.pack(fill="x", pady=10, padx=10)
        
        search_entry = ctk.CTkEntry(search_frame, placeholder_text="Search books...", width=400)
        search_entry.pack(side="left", padx=10, pady=10)
        
        def search_action():
            query = search_entry.get()
            books = search_books(query)
            # Display results
            for widget in results_frame.winfo_children():
                widget.destroy()
            
            for book in books:
                book_frame = ctk.CTkFrame(results_frame, fg_color="#2A2A3A", corner_radius=8)
                book_frame.pack(fill="x", pady=5, padx=5)
                
                ctk.CTkLabel(book_frame, text=f"📖 {book['title']} by {book['author']}",
                            font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=15, pady=5)
                ctk.CTkLabel(book_frame, text=f"ISBN: {book['isbn']} | Available: {book['available']}/{book['quantity']}",
                            font=ctk.CTkFont(size=10), text_color="#AAAAAA").pack(anchor="w", padx=15, pady=5)
        
        ctk.CTkButton(search_frame, text="🔍 Search",
                     command=search_action,
                     fg_color="#00A0A0", hover_color="#008080").pack(side="left", padx=10)
        
        # Results
        results_frame = ctk.CTkScrollableFrame(main_frame, fg_color="transparent")
        results_frame.pack(fill="both", expand=True, pady=10)
