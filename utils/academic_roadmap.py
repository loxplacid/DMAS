"""
academic_roadmap.py — Backend for Academic Roadmap feature.
Tables: roadmap_events
"""
import core.data_manager as dm


def ensure_roadmap_table():
    conn = dm.get_db_connection()
    if not conn: return
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS roadmap_events (
            event_id    INT AUTO_INCREMENT PRIMARY KEY,
            title       VARCHAR(200) NOT NULL,
            event_date  DATE NOT NULL,
            event_type  ENUM('exam','project','fee','other') DEFAULT 'other',
            class_id    INT DEFAULT NULL,
            created_by  INT DEFAULT NULL,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    cur.close(); conn.close()


def get_events_for_student(student_id: int) -> list:
    """Return upcoming events for the student's class, sorted by date."""
    try:
        conn = dm.get_db_connection()
        if not conn: return []
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT re.event_id, re.title, re.event_date, re.event_type
            FROM roadmap_events re
            JOIN students s ON (re.class_id IS NULL OR re.class_id = s.class_id)
            WHERE s.student_id = %s AND re.event_date >= CURDATE()
            ORDER BY re.event_date ASC LIMIT 30
        """, (student_id,))
        rows = cur.fetchall()
        cur.close(); conn.close()
        return rows
    except Exception:
        return []


def get_all_events() -> list:
    """Admin: all events ordered by date."""
    try:
        conn = dm.get_db_connection()
        if not conn: return []
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT re.event_id, re.title, re.event_date, re.event_type,
                   COALESCE(c.class_name,'All Classes') AS class_name
            FROM roadmap_events re
            LEFT JOIN classes c ON re.class_id = c.class_id
            ORDER BY re.event_date ASC
        """)
        rows = cur.fetchall()
        cur.close(); conn.close()
        return rows
    except Exception:
        return []


def add_event(title: str, event_date: str, event_type: str,
              class_id=None, created_by=None) -> bool:
    try:
        ensure_roadmap_table()
        conn = dm.get_db_connection()
        if not conn: return False
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO roadmap_events (title, event_date, event_type, class_id, created_by)
            VALUES (%s, %s, %s, %s, %s)
        """, (title, event_date, event_type, class_id, created_by))
        conn.commit()
        cur.close(); conn.close()
        return True
    except Exception:
        return False


def delete_event(event_id: int) -> bool:
    try:
        conn = dm.get_db_connection()
        if not conn: return False
        cur = conn.cursor()
        cur.execute("DELETE FROM roadmap_events WHERE event_id=%s", (event_id,))
        conn.commit()
        cur.close(); conn.close()
        return True
    except Exception:
        return False


def get_classes() -> list:
    try:
        conn = dm.get_db_connection()
        if not conn: return []
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT class_id, class_name FROM classes ORDER BY class_name")
        rows = cur.fetchall()
        cur.close(); conn.close()
        return rows
    except Exception:
        return []
