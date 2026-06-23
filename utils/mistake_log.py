"""
mistake_log.py  –  Backend for the Mistake Tracker feature.

Table: mistake_log
  id             INT AUTO_INCREMENT PK
  student_id     INT NOT NULL
  subject_id     INT NOT NULL
  topic          VARCHAR(200)
  error_type     ENUM('Conceptual','Calculation','Silly')
  correct_solution TEXT
  logged_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
  resolved       TINYINT(1) DEFAULT 0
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
        CREATE TABLE IF NOT EXISTS mistake_log (
            id               INT AUTO_INCREMENT PRIMARY KEY,
            student_id       INT NOT NULL,
            subject_id       INT NOT NULL,
            topic            VARCHAR(200) NOT NULL,
            error_type       ENUM('Conceptual','Calculation','Silly')
                             NOT NULL DEFAULT 'Conceptual',
            correct_solution TEXT,
            logged_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            resolved         TINYINT(1) DEFAULT 0,
            INDEX idx_student (student_id),
            INDEX idx_subject (subject_id)
        )
    """)
    conn.commit()
    cur.close()
    conn.close()


# ── Write ─────────────────────────────────────────────────────────────────────

def add_mistake(student_id: int, subject_id: int, topic: str,
                error_type: str, correct_solution: str = "") -> int | None:
    """Insert a new mistake. Returns new row id or None on failure."""
    ensure_table()
    conn = dm.get_db_connection()
    if not conn:
        return None
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO mistake_log
                (student_id, subject_id, topic, error_type, correct_solution)
            VALUES (%s, %s, %s, %s, %s)
        """, (student_id, subject_id, topic, error_type, correct_solution))
        conn.commit()
        return cur.lastrowid
    except Exception:
        return None
    finally:
        cur.close()
        conn.close()


def resolve_mistake(mistake_id: int) -> None:
    conn = dm.get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    try:
        cur.execute("UPDATE mistake_log SET resolved=1 WHERE id=%s", (mistake_id,))
        conn.commit()
    finally:
        cur.close()
        conn.close()


def delete_mistake(mistake_id: int) -> None:
    conn = dm.get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM mistake_log WHERE id=%s", (mistake_id,))
        conn.commit()
    finally:
        cur.close()
        conn.close()


# ── Read ──────────────────────────────────────────────────────────────────────

def get_mistakes(student_id: int, resolved: bool | None = None) -> list[dict]:
    """
    Return mistakes for a student.
    resolved=None → all, True → resolved only, False → open only.
    """
    ensure_table()
    conn = dm.get_db_connection()
    if not conn:
        return []
    cur = conn.cursor(dictionary=True)
    try:
        if resolved is None:
            cur.execute("""
                SELECT ml.*, sub.subject_name
                FROM mistake_log ml
                LEFT JOIN subjects sub ON ml.subject_id = sub.subject_id
                WHERE ml.student_id = %s
                ORDER BY ml.resolved ASC, ml.logged_at DESC
            """, (student_id,))
        else:
            cur.execute("""
                SELECT ml.*, sub.subject_name
                FROM mistake_log ml
                LEFT JOIN subjects sub ON ml.subject_id = sub.subject_id
                WHERE ml.student_id = %s AND ml.resolved = %s
                ORDER BY ml.logged_at DESC
            """, (student_id, int(resolved)))
        return cur.fetchall()
    except Exception:
        return []
    finally:
        cur.close()
        conn.close()


def get_mistake_stats(student_id: int) -> dict:
    """
    Returns counts by error_type for charting.
    e.g. {'Conceptual': 4, 'Calculation': 2, 'Silly': 1, 'total': 7, 'open': 5}
    """
    rows = get_mistakes(student_id)
    stats: dict = {"Conceptual": 0, "Calculation": 0, "Silly": 0,
                   "total": len(rows), "open": 0}
    for r in rows:
        et = r.get("error_type", "Conceptual")
        if et in stats:
            stats[et] += 1
        if not r.get("resolved"):
            stats["open"] += 1
    return stats


def get_subjects_for_student(student_id: int) -> list[dict]:
    """Return [{subject_id, subject_name}] for the student's class."""
    conn = dm.get_db_connection()
    if not conn:
        return []
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT DISTINCT sub.subject_id, sub.subject_name
            FROM subjects sub
            JOIN class_subjects cs ON cs.subject_id = sub.subject_id
            JOIN students s        ON s.class_id    = cs.class_id
            WHERE s.id = %s
            ORDER BY sub.subject_name
        """, (student_id,))
        return cur.fetchall()
    except Exception:
        return []
    finally:
        cur.close()
        conn.close()
