import time
import sqlite3
import os
import mysql.connector
from mysql.connector import errorcode
import bcrypt
from core.config import DB_CONFIG

# Resolve backups/ relative to the executable (frozen) or project root (dev)
import sys as _sys
_SQLITE_PATH = os.path.normpath(os.path.join(
    os.path.dirname(_sys.executable) if getattr(_sys, 'frozen', False)
    else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'),
    'backups', 'sdmas_local.db'
))
del _sys

def _sqlite_row_factory(cursor, row):
    return {col[0]: row[idx] for idx, col in enumerate(cursor.description)}

class _SqliteWrapper:
    """Makes sqlite3 quack like mysql.connector so all existing callers work unchanged."""
    def __init__(self, raw):
        self._c = raw
        self._c.row_factory = _sqlite_row_factory
    def cursor(self, dictionary=False):
        return self._c.cursor()
    def commit(self):    self._c.commit()
    def rollback(self):  self._c.rollback()
    def close(self):     self._c.close()
    def is_connected(self): return True

def initialize_database_from_sql_file():
    """
    Creates the database and tables from database.sql if they don't exist.
    This is a convenience wrapper around the db_cli functionality.
    """
    # This function can be simplified or delegate to db_cli.py
    # For now, we'll keep a direct implementation.
    try:
        conn = get_db_connection(use_db=False)
        if not conn:
            print("initialize_database_from_sql_file: could not connect to MySQL. Check credentials and that MySQL is running.")
            return
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']} DEFAULT CHARACTER SET 'utf8'")
        print(f"Database '{DB_CONFIG['database']}' is ready.")
        cursor.execute(f"USE {DB_CONFIG['database']}")

        # Guard: if core table 'users' exists, assume schema is present and skip executing file
        cursor.execute("""
            SELECT COUNT(*)
            FROM information_schema.tables 
            WHERE table_schema = %s AND table_name = 'users'
        """, (DB_CONFIG['database'],))
        users_table_exists = cursor.fetchone()[0] > 0

        if users_table_exists:
            print("Schema already present. Skipping database.sql execution.")
        else:
            # Read SQL file and execute commands
            with open('database.sql', 'r', encoding='utf-8') as f:
                sql_script = f.read()
                # Split on semicolon
                commands = [cmd for cmd in sql_script.split(';') if cmd.strip()]
                for command in commands:
                    cursor.execute(command)

        conn.commit()
        print("Database schema has been initialized/verified.")
    except mysql.connector.Error as err:
        print(f"Failed to initialize database: {err}")
    except FileNotFoundError:
        print("Error: 'database.sql' not found. Cannot initialize schema.")
    finally:
        if 'conn' in locals() and conn and conn.is_connected():
            cursor.close()
            conn.close()

def get_db_connection(use_db=True):
    """
    Returns a connection, trying in order:
      1. MySQL pool       (retried up to 3x, handles pool-exhausted / timeout)
      2. Direct MySQL     (retried up to 3x, used for DDL / no-db ops)
      3. SQLite fallback  (keeps the app alive when MySQL is down)
    Returns None only when all three paths fail.
    """
    _RETRIES = 3
    _DELAY   = 0.8  # seconds between retries

    # -- 1. Pool path ---------------------------------------------------------
    if use_db:
        from core.config import get_pool, reset_pool
        from core import db_state
        for attempt in range(_RETRIES):
            try:
                pool = get_pool()
                if pool:
                    conn = pool.get_connection()
                    db_state.set_mode("mysql")
                    return conn
                break  # pool is None (MySQL unreachable at startup) - skip retries
            except mysql.connector.errors.PoolError:
                print(f"[DB] Pool exhausted (attempt {attempt+1}/{_RETRIES}), retrying...")
                time.sleep(_DELAY)
            except Exception as e:
                print(f"[DB] Pool error (attempt {attempt+1}/{_RETRIES}): {e}")
                reset_pool()
                time.sleep(_DELAY)

    # -- 2. Direct MySQL path (also the only path when use_db=False) ----------
    for attempt in range(_RETRIES):
        try:
            cfg = {k: v for k, v in DB_CONFIG.items() if k != 'connection_timeout'}
            if not use_db:
                cfg.pop('database', None)
            conn = mysql.connector.connect(
                connection_timeout=DB_CONFIG.get('connection_timeout', 10),
                **cfg
            )
            try:
                from core import db_state
                db_state.set_mode("mysql")
            except Exception:
                pass
            return conn
        except mysql.connector.Error as err:
            if err.errno in (errorcode.ER_ACCESS_DENIED_ERROR, errorcode.ER_BAD_DB_ERROR):
                print(f"[DB] Fatal MySQL error: {err}")
                return None  # wrong creds / db name - no point retrying
            print(f"[DB] MySQL connect failed (attempt {attempt+1}/{_RETRIES}): {err}")
            time.sleep(_DELAY)
        except Exception as e:
            print(f"[DB] Unexpected connect error (attempt {attempt+1}/{_RETRIES}): {e}")
            time.sleep(_DELAY)

    # -- 3. SQLite fallback ---------------------------------------------------
    if use_db:
        print("[DB] WARNING: MySQL unavailable - switching to SQLite fallback.")
        try:
            os.makedirs(os.path.dirname(_SQLITE_PATH), exist_ok=True)
            _needs_init = not os.path.exists(_SQLITE_PATH) or os.path.getsize(_SQLITE_PATH) == 0
            _raw = sqlite3.connect(_SQLITE_PATH, check_same_thread=False)
            if _needs_init:
                from core.sqlite_schema import init_sqlite_schema
                init_sqlite_schema(_raw)
            try:
                from core import db_state
                db_state.set_mode("sqlite")
            except Exception:
                pass
            return _SqliteWrapper(_raw)
        except Exception as e:
            print(f"[DB] SQLite fallback also failed: {e}")
            try:
                from core import db_state
                db_state.set_mode("none")
            except Exception:
                pass

    return None


def _grade_hash(student_id, score, subject):
    import hashlib
    payload = str(student_id) + "|" + str(score) + "|" + subject.strip().lower()
    return hashlib.sha256(payload.encode()).hexdigest()


def ensure_audit_trail_table():
    conn = get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    cur.execute(
        "CREATE TABLE IF NOT EXISTS audit_trail ("
        "id INT AUTO_INCREMENT PRIMARY KEY,"
        "score_id INT,"
        "student_id INT NOT NULL,"
        "subject VARCHAR(100) NOT NULL,"
        "score FLOAT NOT NULL,"
        "grade_hash CHAR(64) NOT NULL,"
        "created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,"
        "INDEX idx_score_id (score_id),"
        "INDEX idx_student (student_id))"
    )
    conn.commit()
    cur.close()
    conn.close()


def _write_audit_trail(cur, score_id, student_id, score, subject):
    h = _grade_hash(student_id, score, subject)
    cur.execute(
        "INSERT INTO audit_trail (score_id, student_id, subject, score, grade_hash)"
        " VALUES (%s, %s, %s, %s, %s)",
        (score_id, student_id, subject, score, h)
    )


def hash_password(password):
    """Hashes a password using bcrypt."""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

def authenticate_user(username, password):
    """
    Securely authenticates a user against the database.
    - Fetches user by username.
    - Uses bcrypt to verify the password against the stored hash.
    - NO fallback logic. Authentication fails if the hash does not match.
    - Returns role-specific details on success.
    """
    # Basic input validation and normalization
    if username is None or password is None:
        return None, None, None, False, None
    username = username.strip()
    
    conn = get_db_connection()
    if not conn:
        print("Authentication failed: Database connection error")
        return None, None, None, False, None  # role, details_id, class_name, success, branch_id

    cursor = conn.cursor(dictionary=True)
    try:
        # Step 1: Fetch user by username.
        cursor.execute("SELECT id, password_hash, role FROM users WHERE username = %s", (username,))
        user = cursor.fetchone()

        if not user:
            print(f"Authentication failed: User '{username}' not found in database")
            return None, None, None, False, None

        # Check password hash
        stored_hash = user['password_hash']
        if isinstance(stored_hash, str):
            stored_hash = stored_hash.encode('utf-8')
        password_valid = bcrypt.checkpw(password.encode('utf-8'), stored_hash)
        if not password_valid:
            print(f"Authentication failed: Invalid password for user '{username}'")
            return None, None, None, False, None

        # Step 2: Authentication successful. Fetch role-specific details.
        print(f"Authentication successful for user '{username}' with role '{user['role']}'")
        user_id = user['id']
        role = user['role']

        # Fetch branch_id for this user
        cursor.execute("SELECT branch_id FROM users WHERE id = %s", (user_id,))
        branch_row = cursor.fetchone()
        branch_id = branch_row['branch_id'] if branch_row else None

        if role == 'super_admin':
            return user['id'], role, 'All', True, None
        elif role == 'student':
            cursor.execute("""
                SELECT s.id, c.name as class_name
                FROM students s
                LEFT JOIN classes c ON s.class_id = c.id
                WHERE s.user_id = %s
            """, (user_id,))
            student_details = cursor.fetchone()
            if student_details:
                print(f"Student authentication: Found student record with class '{student_details['class_name']}'")
                return user['id'], role, student_details['class_name'], True, branch_id
            else:
                print(f"Student authentication failed: No student record found for user_id {user_id}")
                return None, None, None, False, None
        elif role == 'teacher':
            cursor.execute("""
                SELECT t.id, t.name, c.name as class_name
                FROM teachers t
                LEFT JOIN class_subjects cs ON t.id = cs.teacher_id
                LEFT JOIN classes c ON cs.class_id = c.id
                WHERE t.user_id = %s
                LIMIT 1
            """, (user_id,))
            teacher_details = cursor.fetchone()
            if teacher_details:
                print(f"Teacher authentication: Found teacher record '{teacher_details['name']}' with class '{teacher_details['class_name']}'")
                return user['id'], role, teacher_details['class_name'], True, branch_id
            else:
                print(f"Teacher authentication failed: No teacher record found for user_id {user_id}")
                return None, None, None, False, None
        elif role == 'admin':
            return user['id'], role, 'All', True, branch_id

    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def debug_database_state():
    """Debug function to check what's in the database."""
    conn = get_db_connection()
    if not conn:
        print("Failed to connect to database for debug")
        return
    
    cursor = conn.cursor(dictionary=True)
    try:
        print("=== DATABASE DEBUG INFO ===")
        
        # Check users
        cursor.execute("SELECT id, username, role FROM users")
        users = cursor.fetchall()
        print(f"Users in database: {len(users)}")
        for user in users:
            print(f"  - ID: {user['id']}, Username: '{user['username']}', Role: {user['role']}")
        
        # Check teachers
        cursor.execute("SELECT id, user_id, name FROM teachers")
        teachers = cursor.fetchall()
        print(f"Teachers in database: {len(teachers)}")
        for teacher in teachers:
            print(f"  - ID: {teacher['id']}, User ID: {teacher['user_id']}, Name: '{teacher['name']}'")
        
        # Check students
        cursor.execute("SELECT id, user_id, name, roll_no, class_id FROM students")
        students = cursor.fetchall()
        print(f"Students in database: {len(students)}")
        for student in students:
            print(f"  - ID: {student['id']}, User ID: {student['user_id']}, Name: '{student['name']}', Roll: '{student['roll_no']}', Class ID: {student['class_id']}")
        
        print("=== END DEBUG INFO ===")
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def seed_default_data():
    """
    Seeds the database with default users and sample data if empty.
    All credentials are read from environment variables set in .env.
    """
    conn = get_db_connection()
    if not conn:
        print("Failed to connect to database for seeding")
        return False

    cursor = conn.cursor()
    try:
        cursor.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] > 0:
            print("Database already has users, skipping seeding")
            debug_database_state()
            return True

        print("Seeding database with default data...")

        admin_user    = os.getenv('SEED_ADMIN_USER',    'Super Admin')
        admin_pass    = os.getenv('SEED_ADMIN_PASS',    'password')
        teacher_user  = os.getenv('SEED_TEACHER_USER',  'Mr. David Lee')
        teacher_pass  = os.getenv('SEED_TEACHER_PASS',  'pass_t001')
        teacher_email = os.getenv('SEED_TEACHER_EMAIL', 'david.lee@school.edu')
        student_user  = os.getenv('SEED_STUDENT_USER',  'Alice Smith')
        student_pass  = os.getenv('SEED_STUDENT_PASS',  'C10-001')
        student_roll  = os.getenv('SEED_STUDENT_ROLL',  'C10-001')
        parent_user   = os.getenv('SEED_PARENT_USER',   'parent_demo')
        parent_pass   = os.getenv('SEED_PARENT_PASS',   'password')

        for username, password, role in [
            (admin_user,   admin_pass,   'admin'),
            (teacher_user, teacher_pass, 'teacher'),
            (student_user, student_pass, 'student'),
            (parent_user,  parent_pass,  'parent'),
        ]:
            hashed_pw = hash_password(password)
            cursor.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s)",
                (username, hashed_pw.decode('utf-8'), role),
            )

        class_ids = {}
        for class_name in ['Class 10', 'Class 11', 'Class 12']:
            cursor.execute("INSERT INTO classes (name) VALUES (%s)", (class_name,))
            class_ids[class_name] = cursor.lastrowid

        subject_ids = {}
        for name, code, desc in [
            ('Mathematics',      'MATH', 'Core mathematics curriculum'),
            ('Physics',          'PHYS', 'Physics fundamentals'),
            ('Chemistry',        'CHEM', 'Chemical principles'),
            ('Computer Science', 'CS',   'Programming and algorithms'),
            ('English',          'ENG',  'Language and literature'),
        ]:
            cursor.execute(
                "INSERT INTO subjects (name, code, description) VALUES (%s, %s, %s)",
                (name, code, desc),
            )
            subject_ids[name] = cursor.lastrowid

        cursor.execute("SELECT id FROM users WHERE username = %s", (teacher_user,))
        teacher_user_id = cursor.fetchone()[0]
        cursor.execute(
            "INSERT INTO teachers (user_id, name, email) VALUES (%s, %s, %s)",
            (teacher_user_id, teacher_user, teacher_email),
        )
        teacher_db_id = cursor.lastrowid

        cursor.execute("SELECT id FROM users WHERE username = %s", (student_user,))
        student_user_id = cursor.fetchone()[0]
        cursor.execute(
            "INSERT INTO students (user_id, name, roll_no, class_id) VALUES (%s, %s, %s, %s)",
            (student_user_id, student_user, student_roll, class_ids['Class 10']),
        )

        for _, subject_id in subject_ids.items():
            cursor.execute(
                "INSERT INTO class_subjects (class_id, subject_id, teacher_id) VALUES (%s, %s, %s)",
                (class_ids['Class 10'], subject_id, teacher_db_id),
            )

        conn.commit()
        print("Database seeded successfully!")
        return True

    except mysql.connector.Error as err:
        print(f"Error seeding database: {err}")
        conn.rollback()
        return False
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()


def delete_student_records(student_id):
    """Delete all records for a student (scores, attendance, fees, library, user account)."""
    conn = get_db_connection()
    if not conn:
        return False, "Database connection failed."
    cursor = conn.cursor()
    try:
        # Delete dependent records first
        for table, col in [
            ("scores",           "student_id"),
            ("attendance",       "student_id"),
            ("fee_payments",     "student_id"),
            ("library_issues",   "student_id"),
            ("encrypted_contacts", "student_id"),
            ("student_gamification", "student_id"),
            ("gamification_log", "student_id"),
            ("submissions",      "student_id"),
            ("doubts",           "student_id"),
        ]:
            try:
                cursor.execute(f"DELETE FROM {table} WHERE {col} = %s", (student_id,))
            except Exception:
                pass  # table may not exist yet
        # Fetch user_id before deleting student row
        cursor.execute("SELECT user_id FROM students WHERE id = %s", (student_id,))
        row = cursor.fetchone()
        cursor.execute("DELETE FROM students WHERE id = %s", (student_id,))
        if row and row[0]:
            cursor.execute("DELETE FROM users WHERE id = %s", (row[0],))
        conn.commit()
        return True, "Student and all related records deleted."
    except Exception as err:
        conn.rollback()
        return False, f"Error: {err}"
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()


def insert_teacher_user(name, roll_no, password, class_name):
    """Create a teacher user account and link to a class."""
    conn = get_db_connection()
    if not conn:
        return False, "Database connection failed."
    cursor = conn.cursor()
    try:
        hashed_pw = hash_password(password)
        cursor.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, 'teacher')",
            (name, hashed_pw.decode('utf-8'))
        )
        user_id = cursor.lastrowid
        cursor.execute(
            "INSERT INTO teachers (user_id, name, email) VALUES (%s, %s, %s)",
            (user_id, name, f"{name.lower().replace(' ', '.')}@school.edu")
        )
        teacher_id = cursor.lastrowid
        # Link to class via class_subjects if class exists
        cursor.execute("SELECT id FROM classes WHERE name = %s LIMIT 1", (class_name,))
        cls = cursor.fetchone()
        if cls:
            cursor.execute(
                "INSERT IGNORE INTO class_subjects (class_id, teacher_id) VALUES (%s, %s)",
                (cls[0], teacher_id)
            )
        conn.commit()
        return True, f"Teacher '{name}' created and assigned to {class_name}."
    except Exception as err:
        conn.rollback()
        return False, f"Error: {err}"
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()


def update_teacher_role(teacher_name, action):
    """Promote or demote a teacher's role. action: 'promote' | 'demote'."""
    conn = get_db_connection()
    if not conn:
        return False, "Database connection failed."
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT u.id, u.role FROM users u "
            "JOIN teachers t ON t.user_id = u.id "
            "WHERE t.name = %s LIMIT 1",
            (teacher_name,)
        )
        row = cursor.fetchone()
        if not row:
            return False, f"Teacher '{teacher_name}' not found."
        new_role = "admin" if action == "promote" else "teacher"
        cursor.execute("UPDATE users SET role = %s WHERE id = %s", (new_role, row["id"]))
        conn.commit()
        label = "promoted to Admin" if action == "promote" else "demoted to Teacher"
        return True, f"'{teacher_name}' {label} successfully."
    except Exception as err:
        conn.rollback()
        return False, f"Error: {err}"
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()



def fetch_teacher_details(user_id):
    """Fetch teacher details by user_id."""
    conn = get_db_connection()
    if not conn: return None
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM teachers WHERE user_id = %s", (user_id,))
        teacher = cursor.fetchone()
        return teacher
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def fetch_student_details(user_id):
    """Fetch student details by user_id."""
    conn = get_db_connection()
    if not conn: return None
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT s.id, s.user_id, s.name, s.roll_no, s.class_id, c.name as class_name 
            FROM students s 
            LEFT JOIN classes c ON s.class_id = c.id 
            WHERE s.user_id = %s
        """, (user_id,))
        student = cursor.fetchone()
        return student
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def fetch_student_by_id(student_id):
    """Fetch student details by student ID."""
    conn = get_db_connection()
    if not conn: return None
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT s.id, s.user_id, s.name, s.roll_no, s.class_id, c.name as class_name 
            FROM students s 
            LEFT JOIN classes c ON s.class_id = c.id 
            WHERE s.id = %s
        """, (student_id,))
        student = cursor.fetchone()
        return student
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def fetch_subjects():
    """Fetch all subjects from the database."""
    conn = get_db_connection()
    if not conn: return []
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id, name, code, description FROM subjects ORDER BY name")
        subjects = cursor.fetchall()
        return subjects
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def fetch_all_subjects_and_chapters():
    """Fetch subjects with their chapters."""
    conn = get_db_connection()
    if not conn: return {}
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT s.name as subject_name, c.name as chapter_name
            FROM subjects s
            LEFT JOIN chapters c ON s.id = c.subject_id
            ORDER BY s.name, c.order_index
        """)
        results = cursor.fetchall()
        
        # Group chapters by subject
        subjects_dict = {}
        for row in results:
            subject_name = row['subject_name']
            if subject_name not in subjects_dict:
                subjects_dict[subject_name] = []
            if row['chapter_name']:
                subjects_dict[subject_name].append(row['chapter_name'])
        
        return subjects_dict
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def fetch_all_students():
    conn = get_db_connection()
    if not conn: return []
    cursor = conn.cursor(dictionary=True)
    query = """
    SELECT s.roll_no, s.name, c.name as class_name
    FROM students s
    LEFT JOIN classes c ON s.class_id = c.id
    ORDER BY c.name, s.name
    """
    cursor.execute(query)
    students = cursor.fetchall()
    conn.close()
    return students

def insert_student_data(name, roll_no, password, class_id):
    """
    Placeholder function to insert a new student.
    This involves creating a user and then a student record.
    """
    conn = get_db_connection()
    if not conn: return False, "Database connection failed."
    cursor = conn.cursor()
    try:
        # Create a user record for the student
        hashed_pw = hash_password(password)
        user_query = "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, 'student')"
        cursor.execute(user_query, (name, hashed_pw.decode('utf-8')))
        user_id = cursor.lastrowid

        # Insert into students table
        student_query = "INSERT INTO students (user_id, name, roll_no, class_id) VALUES (%s, %s, %s, %s)"
        cursor.execute(student_query, (user_id, name, roll_no, class_id))

        conn.commit()
        return True, f"Student {name} inserted."
    except mysql.connector.Error as err:
        conn.rollback()
        return False, f"Error: {err}"
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def fetch_classes():
    """Fetch all classes from the database."""
    conn = get_db_connection()
    if not conn: return []
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id, name FROM classes ORDER BY name")
        classes = cursor.fetchall()
        return classes
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def fetch_students_by_class(class_id):
    """Fetch all students in a specific class."""
    conn = get_db_connection()
    if not conn: return []
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT s.id, s.user_id, s.name, s.roll_no, s.class_id
            FROM students s
            WHERE s.class_id = %s
            ORDER BY s.roll_no
        """, (class_id,))
        students = cursor.fetchall()
        return students
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def fetch_teacher_assigned_classes(teacher_id):
    """Fetch all classes assigned to a teacher (via class_subjects)."""
    conn = get_db_connection()
    if not conn: return []
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT DISTINCT c.id, c.name
            FROM classes c
            INNER JOIN class_subjects cs ON c.id = cs.class_id
            WHERE cs.teacher_id = %s
            ORDER BY c.name
        """, (teacher_id,))
        classes = cursor.fetchall()
        return classes
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def fetch_teacher_id_by_user_id(user_id):
    """Fetch teacher ID from user ID."""
    conn = get_db_connection()
    if not conn: return None
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id FROM teachers WHERE user_id = %s", (user_id,))
        result = cursor.fetchone()
        return result['id'] if result else None
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def insert_exam(class_id, subject_id, exam_name, exam_date):
    """Insert a new exam record."""
    conn = get_db_connection()
    if not conn: return False, None
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO exams (class_id, subject_id, exam_name, exam_date)
            VALUES (%s, %s, %s, %s)
        """, (class_id, subject_id, exam_name, exam_date))
        exam_id = cursor.lastrowid
        conn.commit()
        return True, exam_id
    except mysql.connector.Error as err:
        conn.rollback()
        return False, str(err)
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def insert_score(student_id, exam_id, score, max_score=100):
    """Insert or update a score for a student in an exam."""
    conn = get_db_connection()
    if not conn: return False, "Database connection failed."
    cursor = conn.cursor()
    try:
        # Check if score already exists
        cursor.execute("""
            SELECT id FROM scores WHERE student_id = %s AND exam_id = %s
        """, (student_id, exam_id))
        existing = cursor.fetchone()
        
        if existing:
            # Update existing score
            cursor.execute("""
                UPDATE scores SET score = %s, max_score = %s
                WHERE student_id = %s AND exam_id = %s
            """, (score, max_score, student_id, exam_id))
        else:
            # Insert new score
            cursor.execute("""
                INSERT INTO scores (student_id, exam_id, score, max_score)
                VALUES (%s, %s, %s, %s)
            """, (student_id, exam_id, score, max_score))
        
        ensure_audit_trail_table()
        score_row_id = cursor.lastrowid if not existing else existing[0]
        _write_audit_trail(cursor, score_row_id, student_id, score, str(exam_id))
        conn.commit()
        return True, "Score saved successfully."
    except mysql.connector.Error as err:
        conn.rollback()
        return False, f"Error: {err}"
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def fetch_scores_by_student(student_id):
    """Fetch all scores for a student."""
    conn = get_db_connection()
    if not conn: return []
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT s.id, s.score, s.max_score, e.exam_name, e.exam_date, subj.name as subject_name
            FROM scores s
            INNER JOIN exams e ON s.exam_id = e.id
            INNER JOIN subjects subj ON e.subject_id = subj.id
            WHERE s.student_id = %s
            ORDER BY e.exam_date DESC
        """, (student_id,))
        scores = cursor.fetchall()
        return scores
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def fetch_exams_by_class_subject(class_id, subject_id):
    """Fetch all exams for a class and subject."""
    conn = get_db_connection()
    if not conn: return []
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT id, exam_name, exam_date, class_id, subject_id
            FROM exams
            WHERE class_id = %s AND subject_id = %s
            ORDER BY exam_date DESC
        """, (class_id, subject_id))
        exams = cursor.fetchall()
        return exams
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def fetch_all_teachers():
    """Fetch all teachers with their details."""
    conn = get_db_connection()
    if not conn: return {}
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id, user_id, name, email FROM teachers ORDER BY name")
        teachers = cursor.fetchall()
        return {t['id']: t for t in teachers}
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def fetch_teacher_home_classes(teacher_id):
    """Fetch all classes where teacher is home teacher."""
    conn = get_db_connection()
    if not conn: return []
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT c.id, c.name
            FROM classes c
            INNER JOIN home_teachers ht ON c.id = ht.class_id
            WHERE ht.teacher_id = %s
            ORDER BY c.name
        """, (teacher_id,))
        classes = cursor.fetchall()
        return classes
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def add_home_teacher_to_class(class_id, teacher_id):
    """Assign a teacher as home teacher for a class."""
    conn = get_db_connection()
    if not conn: return False, "Database connection failed."
    cursor = conn.cursor()
    try:
        # Check if home_teachers table exists, if not create it
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS home_teachers (
                id INT AUTO_INCREMENT PRIMARY KEY,
                class_id INT NOT NULL,
                teacher_id INT NOT NULL,
                assigned_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE CASCADE,
                FOREIGN KEY (teacher_id) REFERENCES teachers(id) ON DELETE CASCADE,
                UNIQUE (class_id, teacher_id)
            )
        """)
        
        cursor.execute("""
            INSERT INTO home_teachers (class_id, teacher_id)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE assigned_date = CURRENT_TIMESTAMP
        """, (class_id, teacher_id))
        
        conn.commit()
        return True, "Home teacher assigned successfully."
    except mysql.connector.Error as err:
        conn.rollback()
        return False, f"Error: {err}"
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def fetch_home_teacher_for_class(class_id):
    """Fetch the home teacher for a class."""
    conn = get_db_connection()
    if not conn: return None
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT ht.id, t.id as teacher_id, t.name, t.email, u.id as user_id
            FROM home_teachers ht
            INNER JOIN teachers t ON ht.teacher_id = t.id
            INNER JOIN users u ON t.user_id = u.id
            WHERE ht.class_id = %s
            LIMIT 1
        """, (class_id,))
        result = cursor.fetchone()
        return result
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def is_home_teacher_for_class(teacher_id, class_id):
    """Check if a teacher is the home teacher for a class."""
    conn = get_db_connection()
    if not conn: return False
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT COUNT(*) FROM home_teachers
            WHERE teacher_id = %s AND class_id = %s
        """, (teacher_id, class_id))
        result = cursor.fetchone()
        return result[0] > 0 if result else False
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def update_student_data(student_id, name=None, roll_no=None, class_id=None):
    """Update student data (for home teacher edits)."""
    conn = get_db_connection()
    if not conn: return False, "Database connection failed."
    cursor = conn.cursor()
    try:
        updates = []
        params = []
        
        if name is not None:
            updates.append("name = %s")
            params.append(name)
        if roll_no is not None:
            updates.append("roll_no = %s")
            params.append(roll_no)
        if class_id is not None:
            updates.append("class_id = %s")
            params.append(class_id)
        
        if not updates:
            return False, "No data to update."
        
        params.append(student_id)
        query = f"UPDATE students SET {', '.join(updates)} WHERE id = %s"
        cursor.execute(query, params)
        conn.commit()
        return True, "Student data updated successfully."
    except mysql.connector.Error as err:
        conn.rollback()
        return False, f"Error: {err}"
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def add_subject_to_class(class_id, subject_name, subject_code, description=""):
    """Add a subject to a class."""
    conn = get_db_connection()
    if not conn: return False, "Database connection failed."
    cursor = conn.cursor()
    try:
        # Check if subject exists, if not create it
        cursor.execute("SELECT id FROM subjects WHERE name = %s", (subject_name,))
        subject = cursor.fetchone()
        
        if subject:
            subject_id = subject[0]
        else:
            cursor.execute(
                "INSERT INTO subjects (name, code, description) VALUES (%s, %s, %s)",
                (subject_name, subject_code, description)
            )
            subject_id = cursor.lastrowid
        
        # Add to class_subjects
        cursor.execute(
            "INSERT IGNORE INTO class_subjects (class_id, subject_id) VALUES (%s, %s)",
            (class_id, subject_id)
        )
        conn.commit()
        return True, f"Subject '{subject_name}' added successfully."
    except mysql.connector.Error as err:
        conn.rollback()
        return False, f"Error: {err}"
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def delete_subject_from_class(class_id, subject_id):
    """Remove a subject from a class."""
    conn = get_db_connection()
    if not conn: return False, "Database connection failed."
    cursor = conn.cursor()
    try:
        cursor.execute(
            "DELETE FROM class_subjects WHERE class_id = %s AND subject_id = %s",
            (class_id, subject_id)
        )
        conn.commit()
        return True, "Subject removed successfully."
    except mysql.connector.Error as err:
        conn.rollback()
        return False, f"Error: {err}"
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def update_subject(subject_id, name, code):
    """Update subject details."""
    conn = get_db_connection()
    if not conn: return False, "Database connection failed."
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE subjects SET name = %s, code = %s WHERE id = %s",
            (name, code, subject_id)
        )
        conn.commit()
        return True, "Subject updated successfully."
    except mysql.connector.Error as err:
        conn.rollback()
        return False, f"Error: {err}"
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def fetch_chapters_by_subject(subject_id):
    """Fetch all chapters for a subject."""
    conn = get_db_connection()
    if not conn: return []
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT id, name, order_index FROM chapters WHERE subject_id = %s ORDER BY order_index",
            (subject_id,)
        )
        chapters = cursor.fetchall()
        return chapters
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def add_chapter_to_subject(subject_id, chapter_name):
    """Add a chapter to a subject."""
    conn = get_db_connection()
    if not conn: return False, "Database connection failed."
    cursor = conn.cursor()
    try:
        # Get max order_index
        cursor.execute("SELECT MAX(order_index) FROM chapters WHERE subject_id = %s", (subject_id,))
        result = cursor.fetchone()
        max_order = (result[0] or 0) + 1
        
        cursor.execute(
            "INSERT INTO chapters (subject_id, name, order_index) VALUES (%s, %s, %s)",
            (subject_id, chapter_name, max_order)
        )
        conn.commit()
        return True, f"Chapter '{chapter_name}' added successfully."
    except mysql.connector.Error as err:
        conn.rollback()
        return False, f"Error: {err}"
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()


# CONTENT MANAGEMENT FUNCTIONS
def fetch_materials_for_subject(subject_id):
    """Fetch all materials (content) for a subject from database."""
    conn = get_db_connection()
    if not conn:
        return []
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT c.id, c.file_name, c.file_path, c.file_type, c.upload_date, u.username as uploader
            FROM content c
            LEFT JOIN users u ON c.uploader_id = u.id
            WHERE c.topic_id IN (
                SELECT t.id FROM topics t
                WHERE t.subject_id = %s
            )
            ORDER BY c.upload_date DESC
        """, (subject_id,))
        return cursor.fetchall()
    except Exception as err:
        print(f"Error fetching materials: {err}")
        return []
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()


def insert_content(topic_id, file_name, file_path, file_type, uploader_id=None):
    """Insert content (material) into database."""
    conn = get_db_connection()
    if not conn:
        return False, "Database connection failed."
    cursor = conn.cursor()
    try:
        cursor.execute(
            """INSERT INTO content (topic_id, file_name, file_path, file_type, uploader_id)
               VALUES (%s, %s, %s, %s, %s)""",
            (topic_id, file_name, file_path, file_type, uploader_id)
        )
        conn.commit()
        content_id = cursor.lastrowid
        return True, content_id
    except Exception as err:
        conn.rollback()
        return False, f"Error inserting content: {err}"
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()


def delete_content(content_id):
    """Delete content from database."""
    conn = get_db_connection()
    if not conn:
        return False, "Database connection failed."
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM content WHERE id = %s", (content_id,))
        conn.commit()
        return True, "Content deleted successfully."
    except Exception as err:
        conn.rollback()
        return False, f"Error deleting content: {err}"
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()


def fetch_subjects_for_class(class_id):
    """Fetch all subjects for a class."""
    conn = get_db_connection()
    if not conn:
        return []
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT s.id, s.name, s.code
            FROM subjects s
            JOIN class_subjects cs ON s.id = cs.subject_id
            WHERE cs.class_id = %s
            ORDER BY s.name
        """, (class_id,))
        return cursor.fetchall()
    except Exception as err:
        print(f"Error fetching subjects for class: {err}")
        return []
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()


def fetch_chapters_for_subject(subject_id):
    """Fetch all chapters for a subject."""
    conn = get_db_connection()
    if not conn:
        return []
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT id, name, order_index
            FROM chapters
            WHERE subject_id = %s
            ORDER BY order_index
        """, (subject_id,))
        return cursor.fetchall()
    except Exception as err:
        print(f"Error fetching chapters: {err}")
        return []
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()


def fetch_topics_for_chapter(chapter_id):
    """Fetch all topics for a chapter."""
    conn = get_db_connection()
    if not conn:
        return []
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT id, name, unit_name
            FROM topics
            WHERE chapter_id = %s
            ORDER BY id
        """, (chapter_id,))
        return cursor.fetchall()
    except Exception as err:
        print(f"Error fetching topics: {err}")
        return []
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()


# IMPORT HELPER FUNCTIONS
def insert_student(name, roll_no, class_id, email=None):
    """Insert a new student record with class assignment."""
    conn = get_db_connection()
    if not conn:
        return False, "Database connection failed."
    cursor = conn.cursor()
    try:
        cursor.execute(
            """INSERT INTO students (name, roll_no, class_id)
               VALUES (%s, %s, %s)""",
            (name, roll_no, class_id)
        )
        conn.commit()
        return True, f"Student '{name}' added to class successfully."
    except Exception as err:
        conn.rollback()
        return False, f"Error: {err}"
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()


def get_student_by_roll(roll_no):
    """Get student details by roll number."""
    conn = get_db_connection()
    if not conn:
        return None
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT id, name, roll_no, class_id FROM students WHERE roll_no = %s",
            (roll_no,)
        )
        return cursor.fetchone()
    except Exception as err:
        print(f"Error fetching student: {err}")
        return None
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()


def insert_score_with_class(student_id, subject_name, score, exam_name, class_id):
    """Insert score with class context."""
    conn = get_db_connection()
    if not conn:
        return False, "Database connection failed."
    cursor = conn.cursor()
    try:
        # Get or create exam
        cursor.execute(
            "SELECT id FROM exams WHERE exam_name = %s AND class_id = %s LIMIT 1",
            (exam_name, class_id)
        )
        exam = cursor.fetchone()
        
        if not exam:
            cursor.execute(
                "INSERT INTO exams (exam_name, class_id) VALUES (%s, %s)",
                (exam_name, class_id)
            )
            exam_id = cursor.lastrowid
        else:
            exam_id = exam[0]
        
        # Get subject id
        cursor.execute(
            "SELECT id FROM subjects WHERE name = %s LIMIT 1",
            (subject_name,)
        )
        subject = cursor.fetchone()
        
        if not subject:
            cursor.execute(
                "INSERT INTO subjects (name, code) VALUES (%s, %s)",
                (subject_name, subject_name[:3].upper())
            )
            subject_id = cursor.lastrowid
        else:
            subject_id = subject[0]
        
        # Insert score
        cursor.execute(
            """INSERT INTO scores (student_id, exam_id, subject_id, score)
               VALUES (%s, %s, %s, %s)
               ON DUPLICATE KEY UPDATE score = %s""",
            (student_id, exam_id, subject_id, score, score)
        )
        ensure_audit_trail_table()
        _write_audit_trail(cursor, cursor.lastrowid, student_id, score, subject_name)
        conn.commit()
        return True, "Score recorded for student."
    except Exception as err:
        conn.rollback()
        return False, f"Error: {err}"
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

# TEACHER DASHBOARD FUNCTIONS
def fetch_teacher_homeroom_class(teacher_id):
    """Fetch the homeroom class for a teacher."""
    conn = get_db_connection()
    if not conn:
        return None
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """SELECT c.id, c.name, COUNT(s.id) as student_count
               FROM classes c
               LEFT JOIN students s ON c.id = s.class_id
               WHERE c.home_teacher_id = (SELECT id FROM teachers WHERE id = %s)
               GROUP BY c.id, c.name
               LIMIT 1""",
            (teacher_id,)
        )
        return cursor.fetchone()
    except Exception as err:
        print(f"Error fetching homeroom class: {err}")
        return None
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()


def fetch_class_performance_report(class_id):
    """Fetch performance report for entire class."""
    conn = get_db_connection()
    if not conn:
        return None
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """SELECT 
                c.id, c.name,
                COUNT(DISTINCT s.id) as total_students,
                COUNT(DISTINCT sc.id) as total_scores,
                AVG(sc.score) as class_average,
                MIN(sc.score) as lowest_score,
                MAX(sc.score) as highest_score,
                SUM(CASE WHEN sc.score >= 75 THEN 1 ELSE 0 END) as excellent_count,
                SUM(CASE WHEN sc.score >= 50 AND sc.score < 75 THEN 1 ELSE 0 END) as good_count,
                SUM(CASE WHEN sc.score < 50 THEN 1 ELSE 0 END) as poor_count
               FROM classes c
               LEFT JOIN students s ON c.id = s.class_id
               LEFT JOIN scores sc ON s.id = sc.student_id
               WHERE c.id = %s
               GROUP BY c.id, c.name""",
            (class_id,)
        )
        return cursor.fetchone()
    except Exception as err:
        print(f"Error fetching class performance: {err}")
        return None
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()


def fetch_class_subject_performance(class_id):
    """Fetch performance report by subject for a class. Returns dict keyed by subject name."""
    conn = get_db_connection()
    if not conn:
        return {}
    cursor = conn.cursor(dictionary=True)
    try:
        # Average score per subject for students in this class
        # Join through student class membership (not exam class_id) for compatibility
        cursor.execute(
            """
            SELECT s.name AS subject_name,
                   AVG(sc.score)  AS average,
                   MAX(sc.score)  AS highest_score,
                   MIN(sc.score)  AS lowest_score,
                   COUNT(sc.id)   AS score_count
            FROM subjects s
            JOIN class_subjects cs ON s.id = cs.subject_id AND cs.class_id = %s
            JOIN exams e  ON e.subject_id = s.id
            JOIN scores sc ON sc.exam_id = e.id
            JOIN students st ON sc.student_id = st.id AND st.class_id = %s
            GROUP BY s.id, s.name
            ORDER BY average DESC
            """,
            (class_id, class_id)
        )
        rows = cursor.fetchall()

        # Top student per subject
        cursor.execute(
            """
            SELECT s.name AS subject_name, st.name AS student_name,
                   AVG(sc.score) AS avg_score
            FROM subjects s
            JOIN class_subjects cs ON s.id = cs.subject_id AND cs.class_id = %s
            JOIN exams e  ON e.subject_id = s.id
            JOIN scores sc ON sc.exam_id = e.id
            JOIN students st ON sc.student_id = st.id AND st.class_id = %s
            GROUP BY s.id, s.name, st.id, st.name
            ORDER BY s.name, avg_score DESC
            """,
            (class_id, class_id)
        )
        top_rows = cursor.fetchall()
        top_map = {}
        for r in top_rows:
            if r["subject_name"] not in top_map:
                top_map[r["subject_name"]] = r["student_name"]

        result = {}
        for r in rows:
            sn = r["subject_name"]
            result[sn] = {
                "average":       round(float(r["average"] or 0), 1),
                "highest_score": float(r["highest_score"] or 0),
                "lowest_score":  float(r["lowest_score"] or 0),
                "score_count":   r["score_count"],
                "top_student":   top_map.get(sn, "—"),
            }
        return result
    except Exception as err:
        print(f"Error fetching subject performance: {err}")
        return {}
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def verify_integrity():
    """
    Re-hash every row in scores and compare against audit_trail.
    Returns list of violation dicts; empty list means ledger is clean.
    Each dict keys: score_id, student_id, subject, score,
                    stored_hash, computed_hash, reason
    """
    ensure_audit_trail_table()
    violations = []
    conn = get_db_connection()
    if not conn:
        return violations
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT at.score_id, at.student_id, at.subject,
                   at.score AS trail_score, at.grade_hash AS stored_hash,
                   s.score AS live_score
            FROM audit_trail at
            LEFT JOIN scores s ON at.score_id = s.id
            ORDER BY at.score_id
        """)
        rows = cur.fetchall()
    finally:
        cur.close()
        conn.close()

    for row in rows:
        if row["live_score"] is None:
            violations.append({
                "score_id":      row["score_id"],
                "student_id":    row["student_id"],
                "subject":       row["subject"],
                "score":         row["trail_score"],
                "stored_hash":   row["stored_hash"],
                "computed_hash": None,
                "reason":        "Score row deleted from database",
            })
            continue

        computed = _grade_hash(row["student_id"], row["live_score"], row["subject"])
        if computed != row["stored_hash"]:
            violations.append({
                "score_id":      row["score_id"],
                "student_id":    row["student_id"],
                "subject":       row["subject"],
                "score":         row["live_score"],
                "stored_hash":   row["stored_hash"],
                "computed_hash": computed,
                "reason":        "Hash mismatch - score may have been tampered with",
            })

    return violations


# ── Content Files (cloud storage) ─────────────────────────────────────────────

def get_content_files(subject_id=None, class_id=None):
    """Return list of content_files rows, optionally filtered."""
    conn = get_db_connection()
    if not conn:
        return []
    cur = conn.cursor(dictionary=True)
    try:
        where, params = [], []
        if subject_id:
            where.append("cf.subject_id = %s"); params.append(subject_id)
        if class_id:
            where.append("cf.class_id = %s"); params.append(class_id)
        clause = ("WHERE " + " AND ".join(where)) if where else ""
        cur.execute(f"""
            SELECT cf.*, s.name AS subject_name, u.username AS uploader
            FROM content_files cf
            LEFT JOIN subjects s ON cf.subject_id = s.id
            LEFT JOIN users    u ON cf.uploader_id = u.id
            {clause}
            ORDER BY cf.uploaded_at DESC
        """, params)
        return cur.fetchall()
    except Exception:
        return []
    finally:
        cur.close(); conn.close()


def insert_content_file(subject_id, class_id, uploader_id,
                        title, filename, s3_key, file_url,
                        filetype, filesize_kb, backend):
    """Insert a new content_files row. Returns new row id or None."""
    conn = get_db_connection()
    if not conn:
        return None
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO content_files
                (subject_id, class_id, uploader_id, title, filename,
                 s3_key, file_url, filetype, filesize_kb, backend)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (subject_id, class_id, uploader_id, title, filename,
              s3_key, file_url, filetype, filesize_kb, backend))
        conn.commit()
        return cur.lastrowid
    except Exception:
        conn.rollback()
        return None
    finally:
        cur.close(); conn.close()


def delete_content_file(file_id):
    """Delete a content_files row. Returns the s3_key so caller can remove from storage."""
    conn = get_db_connection()
    if not conn:
        return None
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT s3_key FROM content_files WHERE id=%s", (file_id,))
        row = cur.fetchone()
        if not row:
            return None
        cur.execute("DELETE FROM content_files WHERE id=%s", (file_id,))
        conn.commit()
        return row["s3_key"]
    except Exception:
        conn.rollback()
        return None
    finally:
        cur.close(); conn.close()


# ── Timetable Preferences ─────────────────────────────────────────────────────

def get_timetable_prefs(student_id):
    """Return timetable_prefs row as dict, or defaults if not set."""
    conn = get_db_connection()
    if not conn:
        return {"start_hour": 17, "start_minute": 0, "period_mins": 45, "break_mins": 10}
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT * FROM timetable_prefs WHERE student_id=%s", (student_id,))
        row = cur.fetchone()
        return row if row else {"start_hour": 17, "start_minute": 0,
                                "period_mins": 45, "break_mins": 10}
    except Exception:
        return {"start_hour": 17, "start_minute": 0, "period_mins": 45, "break_mins": 10}
    finally:
        cur.close(); conn.close()


def save_timetable_prefs(student_id, start_hour, start_minute, period_mins, break_mins):
    """Upsert timetable preferences for a student."""
    conn = get_db_connection()
    if not conn:
        return False
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO timetable_prefs
                (student_id, start_hour, start_minute, period_mins, break_mins)
            VALUES (%s,%s,%s,%s,%s)
            ON DUPLICATE KEY UPDATE
                start_hour=%s, start_minute=%s, period_mins=%s, break_mins=%s
        """, (student_id, start_hour, start_minute, period_mins, break_mins,
              start_hour, start_minute, period_mins, break_mins))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        return False
    finally:
        cur.close(); conn.close()


def get_student_subjects(student_id):
    """Return list of subject names enrolled by the student's class."""
    conn = get_db_connection()
    if not conn:
        return []
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT DISTINCT s.id, s.name AS subject_name
            FROM subjects s
            JOIN class_subjects cs ON s.id = cs.subject_id
            JOIN students st ON st.class_id = cs.class_id
            WHERE st.id = %s
            ORDER BY s.name
        """, (student_id,))
        return cur.fetchall()
    except Exception:
        return []
    finally:
        cur.close(); conn.close()


# ── Assignments & Submissions ─────────────────────────────────────────────────

def ensure_assignment_tables():
    """Create assignments + submissions tables if they don't exist."""
    conn = get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS assignments (
            id          INT AUTO_INCREMENT PRIMARY KEY,
            title       VARCHAR(255) NOT NULL,
            description TEXT,
            subject_id  INT,
            class_id    INT,
            teacher_id  INT,
            due_date    DATETIME NOT NULL,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS submissions (
            id            INT AUTO_INCREMENT PRIMARY KEY,
            assignment_id INT NOT NULL,
            student_id    INT NOT NULL,
            file_path     VARCHAR(500),
            status        ENUM('not_started','drafting','under_review','completed')
                          DEFAULT 'not_started',
            submitted_at  TIMESTAMP NULL,
            graded_at     TIMESTAMP NULL,
            grade         FLOAT,
            feedback      TEXT,
            UNIQUE KEY uq_sub (assignment_id, student_id)
        )
    """)
    conn.commit()
    cur.close()
    conn.close()


def get_assignments_for_student(student_id: int) -> list:
    """
    Return all active assignments for the student's class,
    joined with their submission status (NULL = not started).
    Sorted by due_date ASC (most urgent first).
    """
    try:
        conn = get_db_connection()
        if not conn:
            return []
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT a.id, a.title, a.description, a.due_date, a.created_at,
                   COALESCE(subj.name, 'General') AS subject_name,
                   COALESCE(sm.status, 'not_started')    AS status,
                   sm.submitted_at, sm.graded_at,
                   sm.grade, sm.feedback, sm.file_path,
                   sm.id AS submission_id
            FROM assignments a
            JOIN students st ON (a.class_id IS NULL OR a.class_id = st.class_id)
            LEFT JOIN subjects subj ON a.subject_id = subj.id
            LEFT JOIN submissions sm
                   ON sm.assignment_id = a.id AND sm.student_id = %s
            WHERE st.id = %s
              AND a.due_date >= DATE_SUB(NOW(), INTERVAL 7 DAY)
            ORDER BY a.due_date ASC
        """, (student_id, student_id))
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return rows
    except Exception:
        return []


def get_new_assignments_since(student_id: int, since_ts: str) -> list:
    """
    Return assignments created after `since_ts` (ISO string) for the student.
    Used by the 60-second poller.
    """
    try:
        conn = get_db_connection()
        if not conn:
            return []
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT a.id, a.title, a.due_date,
                   COALESCE(subj.name, 'General') AS subject_name
            FROM assignments a
            JOIN students st ON (a.class_id IS NULL OR a.class_id = st.class_id)
            LEFT JOIN subjects subj ON a.subject_id = subj.id
            WHERE st.id = %s AND a.created_at > %s
            ORDER BY a.created_at DESC
        """, (student_id, since_ts))
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return rows
    except Exception:
        return []


def upsert_submission_status(assignment_id: int, student_id: int,
                              status: str, file_path: str = None) -> bool:
    """Create or update a submission row."""
    try:
        conn = get_db_connection()
        if not conn:
            return False
        cur = conn.cursor()
        cur.execute(f"""
            INSERT INTO submissions (assignment_id, student_id, status, file_path, submitted_at)
            VALUES (%s, %s, %s, %s, {'NOW()' if status in ('under_review','completed') else 'NULL'})
            ON DUPLICATE KEY UPDATE
                status       = VALUES(status),
                file_path    = COALESCE(VALUES(file_path), file_path),
                submitted_at = CASE
                    WHEN VALUES(status) IN ('under_review','completed') THEN NOW()
                    ELSE submitted_at END
        """, (assignment_id, student_id, status, file_path))
        conn.commit()
        cur.close()
        conn.close()
        return True
    except Exception:
        return False


def get_avg_submission_speed(student_id: int) -> float:
    """
    Return average hours between assignment creation and submission
    for this student's completed/reviewed submissions.
    Returns None if no history.
    """
    try:
        conn = get_db_connection()
        if not conn:
            return None
        cur = conn.cursor()
        cur.execute("""
            SELECT AVG(TIMESTAMPDIFF(HOUR, a.created_at, sm.submitted_at))
            FROM submissions sm
            JOIN assignments a ON sm.assignment_id = a.id
            WHERE sm.student_id = %s
              AND sm.submitted_at IS NOT NULL
              AND sm.status IN ('under_review', 'completed')
        """, (student_id,))
        row = cur.fetchone()
        cur.close()
        conn.close()
        return float(row[0]) if row and row[0] is not None else None
    except Exception:
        return None


# ── Doubt Bookmarking ─────────────────────────────────────────────────────────

def ensure_doubt_table():
    conn = get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS doubts (
            id          INT AUTO_INCREMENT PRIMARY KEY,
            student_id  INT NOT NULL,
            subject     VARCHAR(120) NOT NULL DEFAULT 'General',
            question    TEXT NOT NULL,
            priority    ENUM('High','Medium','Low') DEFAULT 'Medium',
            resolved    TINYINT(1) DEFAULT 0,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            resolved_at TIMESTAMP NULL,
            INDEX idx_student (student_id),
            INDEX idx_priority (priority),
            INDEX idx_resolved (resolved)
        )
    """)
    conn.commit()
    cur.close()
    conn.close()


def add_doubt(student_id: int, subject: str, question: str,
              priority: str = "Medium") -> int:
    """Insert a new doubt. Returns new row id or 0."""
    conn = get_db_connection()
    if not conn:
        return 0
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO doubts (student_id, subject, question, priority) "
            "VALUES (%s, %s, %s, %s)",
            (student_id, subject or "General", question, priority)
        )
        conn.commit()
        return cur.lastrowid
    except Exception:
        conn.rollback()
        return 0
    finally:
        cur.close()
        conn.close()


def get_doubts_for_student(student_id: int) -> list:
    """
    Return all doubts for a student sorted by:
      1. Unresolved first
      2. Priority (High → Medium → Low)
      3. Newest first
    """
    conn = get_db_connection()
    if not conn:
        return []
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT id, subject, question, priority, resolved, created_at, resolved_at
            FROM doubts
            WHERE student_id = %s
            ORDER BY
                resolved ASC,
                FIELD(priority, 'High', 'Medium', 'Low'),
                created_at DESC
        """, (student_id,))
        return cur.fetchall()
    except Exception:
        return []
    finally:
        cur.close()
        conn.close()


def resolve_doubt(doubt_id: int) -> bool:
    conn = get_db_connection()
    if not conn:
        return False
    cur = conn.cursor()
    try:
        cur.execute(
            "UPDATE doubts SET resolved=1, resolved_at=NOW() WHERE id=%s",
            (doubt_id,)
        )
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        return False
    finally:
        cur.close()
        conn.close()


def delete_doubt(doubt_id: int) -> bool:
    conn = get_db_connection()
    if not conn:
        return False
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM doubts WHERE id=%s", (doubt_id,))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        return False
    finally:
        cur.close()
        conn.close()


# ── Previous Question Paper Bank ──────────────────────────────────────────────

def ensure_papers_table():
    conn = get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS question_papers (
            id          INT AUTO_INCREMENT PRIMARY KEY,
            title       VARCHAR(255) NOT NULL,
            subject     VARCHAR(120) NOT NULL DEFAULT 'General',
            year        YEAR,
            exam_type   VARCHAR(80)  DEFAULT 'Board',
            file_path   VARCHAR(500) NOT NULL,
            uploaded_by INT,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_subject (subject),
            INDEX idx_year    (year)
        )
    """)
    conn.commit()
    cur.close()
    conn.close()


def add_paper(title: str, subject: str, year: int,
              exam_type: str, file_path: str,
              uploaded_by: int = None) -> int:
    """Insert a paper record. Returns new row id or 0."""
    conn = get_db_connection()
    if not conn:
        return 0
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO question_papers "
            "(title, subject, year, exam_type, file_path, uploaded_by) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (title, subject or "General", year or None,
             exam_type or "Board", file_path, uploaded_by)
        )
        conn.commit()
        return cur.lastrowid
    except Exception:
        conn.rollback()
        return 0
    finally:
        cur.close()
        conn.close()


def get_papers(subject: str = None, keyword: str = None) -> list:
    """
    Return all papers, optionally filtered by subject and/or keyword
    (matched against title, subject, exam_type).
    Sorted: newest year first, then alphabetically by title.
    """
    conn = get_db_connection()
    if not conn:
        return []
    cur = conn.cursor(dictionary=True)
    try:
        where, params = [], []
        if subject:
            where.append("subject = %s")
            params.append(subject)
        if keyword:
            like = f"%{keyword}%"
            where.append("(title LIKE %s OR subject LIKE %s OR exam_type LIKE %s)")
            params.extend([like, like, like])
        clause = ("WHERE " + " AND ".join(where)) if where else ""
        cur.execute(f"""
            SELECT id, title, subject, year, exam_type, file_path, created_at
            FROM question_papers
            {clause}
            ORDER BY year DESC, title ASC
        """, params)
        return cur.fetchall()
    except Exception:
        return []
    finally:
        cur.close()
        conn.close()


def delete_paper(paper_id: int) -> str:
    """Delete a paper record. Returns file_path so caller can remove the file."""
    conn = get_db_connection()
    if not conn:
        return ""
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT file_path FROM question_papers WHERE id=%s", (paper_id,))
        row = cur.fetchone()
        if not row:
            return ""
        cur.execute("DELETE FROM question_papers WHERE id=%s", (paper_id,))
        conn.commit()
        return row["file_path"]
    except Exception:
        conn.rollback()
        return ""
    finally:
        cur.close()
        conn.close()


# ── Parent Portal Snapshot ────────────────────────────────────────────────────

def fetch_parent_child_snapshot(student_id: int) -> dict:
    """
    Single-connection snapshot for the parent alert engine.
    Returns:
        scores       list[{subject_name, score, max_score, exam_date}]
        attendance   {present, absent, total}
        assignments  list[{title, due_date, status, subject_name}]
        fee_due      float
        recent_trend 'improving' | 'declining' | 'stable' | None
    """
    snap = {
        "scores": [],
        "attendance": {"present": 0, "absent": 0, "total": 0},
        "assignments": [],
        "fee_due": 0.0,
        "recent_trend": None,
    }
    conn = get_db_connection()
    if not conn:
        return snap
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT subj.name AS subject_name, sc.score, sc.max_score, e.exam_date
            FROM scores sc
            JOIN exams e    ON sc.exam_id    = e.id
            JOIN subjects subj ON e.subject_id = subj.id
            WHERE sc.student_id = %s
            ORDER BY e.exam_date DESC
            LIMIT 30
        """, (student_id,))
        snap["scores"] = cur.fetchall()

        cur.execute("""
            SELECT
                SUM(status = 'present') AS present,
                SUM(status = 'absent')  AS absent,
                COUNT(*)                AS total
            FROM attendance
            WHERE student_id = %s
        """, (student_id,))
        row = cur.fetchone()
        if row and row["total"]:
            snap["attendance"] = {
                "present": int(row["present"] or 0),
                "absent":  int(row["absent"]  or 0),
                "total":   int(row["total"]   or 0),
            }

        cur.execute("""
            SELECT a.title, a.due_date,
                   COALESCE(sub.status, 'not_started') AS status,
                   COALESCE(subj.name, 'General')      AS subject_name
            FROM assignments a
            JOIN students st ON (a.class_id IS NULL OR a.class_id = st.class_id)
            LEFT JOIN subjects subj ON a.subject_id = subj.id
            LEFT JOIN submissions sub
                   ON sub.assignment_id = a.id AND sub.student_id = %s
            WHERE st.id = %s
              AND a.due_date BETWEEN DATE_SUB(NOW(), INTERVAL 7 DAY)
                                 AND DATE_ADD(NOW(), INTERVAL 7 DAY)
            ORDER BY a.due_date ASC
        """, (student_id, student_id))
        snap["assignments"] = cur.fetchall()

        try:
            cur.execute("""
                SELECT COALESCE(SUM(fs.amount), 0) -
                       COALESCE((SELECT SUM(amount) FROM fee_payments
                                  WHERE student_id = %s), 0) AS due
                FROM fee_structure fs
                WHERE fs.class_id = (SELECT class_id FROM students WHERE id = %s)
            """, (student_id, student_id))
            fee_row = cur.fetchone()
            snap["fee_due"] = max(0.0, float(fee_row["due"] or 0))
        except Exception:
            snap["fee_due"] = 0.0

        if len(snap["scores"]) >= 6:
            recent = [s["score"] for s in snap["scores"][:5]]
            older  = [s["score"] for s in snap["scores"][5:10]]
            if older:
                diff = sum(recent) / len(recent) - sum(older) / len(older)
                snap["recent_trend"] = (
                    "improving" if diff > 3 else
                    "declining" if diff < -3 else
                    "stable"
                )
    except Exception:
        pass
    finally:
        cur.close()
        conn.close()
    return snap


# ── Branch Management ─────────────────────────────────────────────────────────

def fetch_all_branches() -> list:
    """Return all branches as list of dicts."""
    conn = get_db_connection()
    if not conn:
        return []
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT id, name, code, status, created_at FROM branches ORDER BY name")
        return cur.fetchall()
    except Exception:
        return []
    finally:
        cur.close(); conn.close()


def create_branch(name: str, code: str) -> tuple:
    """Insert a new branch. Returns (ok, message, new_id)."""
    conn = get_db_connection()
    if not conn:
        return False, "DB connection failed.", None
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO branches (name, code) VALUES (%s, %s)",
            (name, code.upper())
        )
        conn.commit()
        return True, f"Branch '{name}' created.", cur.lastrowid
    except Exception as e:
        conn.rollback()
        return False, str(e), None
    finally:
        cur.close(); conn.close()


def update_branch_status(branch_id: int, status: str) -> tuple:
    """Set branch status to 'active' or 'inactive'."""
    conn = get_db_connection()
    if not conn:
        return False, "DB connection failed."
    cur = conn.cursor()
    try:
        cur.execute("UPDATE branches SET status=%s WHERE id=%s", (status, branch_id))
        conn.commit()
        return True, f"Branch status updated to '{status}'."
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        cur.close(); conn.close()


def fetch_branch_stats(branch_id: int) -> dict:
    """Return student_count, teacher_count, class_count for a branch."""
    conn = get_db_connection()
    if not conn:
        return {}
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT COUNT(*) AS cnt FROM students WHERE branch_id=%s", (branch_id,))
        students = cur.fetchone()["cnt"]
        cur.execute("SELECT COUNT(*) AS cnt FROM teachers WHERE branch_id=%s", (branch_id,))
        teachers = cur.fetchone()["cnt"]
        cur.execute("SELECT COUNT(*) AS cnt FROM classes WHERE branch_id=%s", (branch_id,))
        classes = cur.fetchone()["cnt"]
        return {"students": students, "teachers": teachers, "classes": classes}
    except Exception:
        return {"students": 0, "teachers": 0, "classes": 0}
    finally:
        cur.close(); conn.close()


def fetch_global_stats() -> dict:
    """Aggregate stats across all branches for Super Admin dashboard."""
    conn = get_db_connection()
    if not conn:
        return {}
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT COUNT(*) AS cnt FROM students")
        total_students = cur.fetchone()["cnt"]
        cur.execute("SELECT COUNT(*) AS cnt FROM teachers")
        total_teachers = cur.fetchone()["cnt"]
        cur.execute("SELECT COUNT(*) AS cnt FROM branches WHERE status='active'")
        active_branches = cur.fetchone()["cnt"]
        cur.execute("SELECT COALESCE(SUM(amount),0) AS rev FROM fee_payments")
        total_revenue = cur.fetchone()["rev"]
        return {
            "total_students":  total_students,
            "total_teachers":  total_teachers,
            "active_branches": active_branches,
            "total_revenue":   float(total_revenue),
        }
    except Exception:
        return {"total_students": 0, "total_teachers": 0,
                "active_branches": 0, "total_revenue": 0.0}
    finally:
        cur.close(); conn.close()


# ── Admin Management (Super Admin only) ───────────────────────────────────────

def fetch_all_admins() -> list:
    """Return all users with role='admin', joined with branch name."""
    conn = get_db_connection()
    if not conn:
        return []
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT u.id, u.username, u.role, u.branch_id,
                   COALESCE(b.name, 'Unassigned') AS branch_name,
                   b.status AS branch_status
            FROM users u
            LEFT JOIN branches b ON u.branch_id = b.id
            WHERE u.role = 'admin'
            ORDER BY u.username
        """)
        return cur.fetchall()
    except Exception:
        return []
    finally:
        cur.close(); conn.close()


def create_admin_user(username: str, password: str, branch_id: int) -> tuple:
    """Create a new admin user assigned to a branch."""
    conn = get_db_connection()
    if not conn:
        return False, "DB connection failed."
    cur = conn.cursor()
    try:
        hashed = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, branch_id) "
            "VALUES (%s, %s, 'admin', %s)",
            (username, hashed.decode("utf-8"), branch_id)
        )
        conn.commit()
        return True, f"Admin '{username}' created."
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        cur.close(); conn.close()


def assign_admin_to_branch(user_id: int, branch_id: int) -> tuple:
    """Reassign an admin to a different branch."""
    conn = get_db_connection()
    if not conn:
        return False, "DB connection failed."
    cur = conn.cursor()
    try:
        cur.execute("UPDATE users SET branch_id=%s WHERE id=%s AND role='admin'",
                    (branch_id, user_id))
        conn.commit()
        return True, "Admin reassigned."
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        cur.close(); conn.close()


def reset_user_password(user_id: int, new_password: str) -> tuple:
    """Reset any user's password (Super Admin action)."""
    conn = get_db_connection()
    if not conn:
        return False, "DB connection failed."
    cur = conn.cursor()
    try:
        hashed = hash_password(new_password)
        cur.execute("UPDATE users SET password_hash=%s WHERE id=%s",
                    (hashed.decode("utf-8"), user_id))
        conn.commit()
        return True, "Password reset successfully."
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        cur.close(); conn.close()


def log_admin_activity(admin_id: int, branch_id, action: str, detail: str = "") -> None:
    """Write a row to admin_activity_log (best-effort, never raises)."""
    try:
        conn = get_db_connection()
        if not conn:
            return
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO admin_activity_log (admin_id, branch_id, action, detail) "
            "VALUES (%s, %s, %s, %s)",
            (admin_id, branch_id, action, detail)
        )
        conn.commit()
        cur.close(); conn.close()
    except Exception:
        pass


def fetch_admin_activity_log(limit: int = 100) -> list:
    """Fetch recent admin activity for Super Admin security panel."""
    conn = get_db_connection()
    if not conn:
        return []
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT al.id, al.action, al.detail, al.created_at,
                   u.username AS admin_name,
                   COALESCE(b.name, 'Global') AS branch_name
            FROM admin_activity_log al
            LEFT JOIN users    u ON al.admin_id  = u.id
            LEFT JOIN branches b ON al.branch_id = b.id
            ORDER BY al.created_at DESC
            LIMIT %s
        """, (limit,))
        return cur.fetchall()
    except Exception:
        return []
    finally:
        cur.close(); conn.close()


# ── Super Admin seeding ───────────────────────────────────────────────────────

def seed_super_admin() -> None:
    """
    Ensure a Super Admin account exists.
    Credentials read from SEED_SUPERADMIN_USER / SEED_SUPERADMIN_PASS in .env.
    Only inserts if no super_admin row exists yet.
    """
    conn = get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    try:
        cur.execute("SELECT COUNT(*) FROM users WHERE role='super_admin'")
        if cur.fetchone()[0] > 0:
            return
        _sa_pass = os.getenv('SEED_SUPERADMIN_PASS')
        if not _sa_pass:
            print("[SDMAS] SEED_SUPERADMIN_PASS not set in .env — skipping super admin seed.")
            return
        hashed = hash_password(_sa_pass)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, branch_id) "
            "VALUES (%s, %s, 'super_admin', NULL)",
            (os.getenv('SEED_SUPERADMIN_USER', 'Super Admin Global'), hashed.decode("utf-8"))
        )
        conn.commit()
        print("[SDMAS] Super Admin seeded. Set SEED_SUPERADMIN_PASS in .env before first run.")
    except Exception as e:
        print(f"seed_super_admin error: {e}")
        conn.rollback()
    finally:
        cur.close(); conn.close()
