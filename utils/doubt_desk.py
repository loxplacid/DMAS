"""
doubt_desk.py  –  Backend for the Doubt Desk / Communication feature.

Table: doubts
  id            INT AUTO_INCREMENT PK
  student_id    INT NOT NULL
  teacher_id    INT NOT NULL          -- assigned teacher (from class)
  subject_id    INT                   -- optional context
  topic         VARCHAR(200)
  question      TEXT
  answer        TEXT
  status        ENUM('open','answered','closed') DEFAULT 'open'
  raised_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP
  answered_at   TIMESTAMP NULL
"""
from __future__ import annotations
import core.data_manager as dm


# ── Schema ────────────────────────────────────────────────────────────────────

def ensure_table() -> None:
    conn = dm.get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS doubts (
            id           INT AUTO_INCREMENT PRIMARY KEY,
            student_id   INT NOT NULL,
            teacher_id   INT NOT NULL,
            subject_id   INT,
            topic        VARCHAR(200) NOT NULL,
            question     TEXT NOT NULL,
            answer       TEXT,
            status       ENUM('open','answered','closed') DEFAULT 'open',
            raised_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            answered_at  TIMESTAMP NULL,
            INDEX idx_student (student_id),
            INDEX idx_teacher (teacher_id),
            INDEX idx_status  (status)
        )
    """)
    conn.commit()
    cur.close()
    conn.close()


# ── Write ─────────────────────────────────────────────────────────────────────

def raise_doubt(student_id: int, teacher_id: int, topic: str,
                question: str, subject_id: int | None = None) -> int | None:
    """Student raises a doubt. Returns new row id."""
    ensure_table()
    conn = dm.get_db_connection()
    if not conn:
        return None
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO doubts (student_id, teacher_id, subject_id, topic, question)
            VALUES (%s, %s, %s, %s, %s)
        """, (student_id, teacher_id, subject_id, topic, question))
        conn.commit()
        return cur.lastrowid
    except Exception:
        return None
    finally:
        cur.close()
        conn.close()


def answer_doubt(doubt_id: int, answer: str) -> bool:
    """Teacher posts an answer; marks status='answered'."""
    conn = dm.get_db_connection()
    if not conn:
        return False
    cur = conn.cursor()
    try:
        cur.execute("""
            UPDATE doubts
            SET answer=(%s), status='answered', answered_at=NOW()
            WHERE id=%s
        """, (answer, doubt_id))
        conn.commit()
        return cur.rowcount > 0
    except Exception:
        return False
    finally:
        cur.close()
        conn.close()


def close_doubt(doubt_id: int) -> None:
    conn = dm.get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    try:
        cur.execute("UPDATE doubts SET status='closed' WHERE id=%s", (doubt_id,))
        conn.commit()
    finally:
        cur.close()
        conn.close()


# ── Read ──────────────────────────────────────────────────────────────────────

def get_doubts_for_student(student_id: int) -> list[dict]:
    ensure_table()
    conn = dm.get_db_connection()
    if not conn:
        return []
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT d.*,
                   sub.subject_name,
                   t.name AS teacher_name
            FROM doubts d
            LEFT JOIN subjects  sub ON d.subject_id = sub.subject_id
            LEFT JOIN teachers  t   ON d.teacher_id = t.id
            WHERE d.student_id = %s
            ORDER BY d.raised_at DESC
        """, (student_id,))
        return cur.fetchall()
    except Exception:
        return []
    finally:
        cur.close()
        conn.close()


def get_doubts_for_teacher(teacher_id: int,
                            status: str | None = None) -> list[dict]:
    ensure_table()
    conn = dm.get_db_connection()
    if not conn:
        return []
    cur = conn.cursor(dictionary=True)
    try:
        if status:
            cur.execute("""
                SELECT d.*,
                       sub.subject_name,
                       s.name AS student_name
                FROM doubts d
                LEFT JOIN subjects sub ON d.subject_id = sub.subject_id
                LEFT JOIN students s   ON d.student_id = s.id
                WHERE d.teacher_id = %s AND d.status = %s
                ORDER BY d.raised_at DESC
            """, (teacher_id, status))
        else:
            cur.execute("""
                SELECT d.*,
                       sub.subject_name,
                       s.name AS student_name
                FROM doubts d
                LEFT JOIN subjects sub ON d.subject_id = sub.subject_id
                LEFT JOIN students s   ON d.student_id = s.id
                WHERE d.teacher_id = %s
                ORDER BY d.status ASC, d.raised_at DESC
            """, (teacher_id,))
        return cur.fetchall()
    except Exception:
        return []
    finally:
        cur.close()
        conn.close()


def count_open_doubts(teacher_id: int) -> int:
    """Used by the teacher dashboard badge."""
    ensure_table()
    conn = dm.get_db_connection()
    if not conn:
        return 0
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT COUNT(*) FROM doubts WHERE teacher_id=%s AND status='open'",
            (teacher_id,))
        return cur.fetchone()[0]
    except Exception:
        return 0
    finally:
        cur.close()
        conn.close()


def get_teacher_id_for_student(student_id: int) -> int | None:
    """Return the home-teacher's id for the student's class."""
    conn = dm.get_db_connection()
    if not conn:
        return None
    cur = conn.cursor()
    try:
        cur.execute("""
            SELECT t.id
            FROM teachers t
            JOIN classes  c ON t.class_id = c.id
            JOIN students s ON s.class_id  = c.id
            WHERE s.id = %s
            LIMIT 1
        """, (student_id,))
        row = cur.fetchone()
        return row[0] if row else None
    except Exception:
        return None
    finally:
        cur.close()
        conn.close()
