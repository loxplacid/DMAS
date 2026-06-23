"""
student_success.py
Weighted "Student Success Score" model:
  Score = Attendance% × 0.4 + Avg_Score% × 0.4 + (1 - Overdue_Rate) × 0.2

If score < threshold → auto-draft a guardian email placed in the outbox table
for teacher approval before sending.
"""
import datetime
import core.data_manager as dm


RISK_THRESHOLD = 55   # score below this → at-risk
FAIL_THRESHOLD = 40   # score below this → critical


# ── DB setup ──────────────────────────────────────────────────────────────────
def ensure_outbox_table():
    conn = dm.get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS email_outbox (
            id           INT AUTO_INCREMENT PRIMARY KEY,
            student_id   INT NOT NULL,
            to_address   VARCHAR(200),
            subject      VARCHAR(300),
            body         TEXT,
            success_score FLOAT,
            status       ENUM('pending','approved','sent','rejected') DEFAULT 'pending',
            created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            approved_by  INT,
            approved_at  TIMESTAMP NULL
        )
    """)
    conn.commit()
    cur.close()
    conn.close()


# ── Score computation ─────────────────────────────────────────────────────────
def compute_success_score(student_id: int) -> dict:
    """
    Returns:
      {
        "student_id": int, "name": str, "roll_no": str,
        "attendance_pct": float, "avg_score": float, "overdue_books": int,
        "success_score": float, "risk": "ok"|"amber"|"critical",
        "components": {"attendance": float, "academic": float, "library": float}
      }
    """
    try:
        conn = dm.get_db_connection()
        if not conn:
            return {"error": "No DB connection"}
        cur = conn.cursor(dictionary=True)

        # Student info
        cur.execute("""
            SELECT s.id, s.name, s.roll_no, s.class_id
            FROM students s WHERE s.id = %s
        """, (student_id,))
        student = cur.fetchone()
        if not student:
            cur.close(); conn.close()
            return {"error": "Student not found"}

        # Attendance %
        cur.execute("""
            SELECT
              COUNT(*) AS total,
              SUM(CASE WHEN status='present' THEN 1 ELSE 0 END) AS present
            FROM attendance WHERE student_id = %s
        """, (student_id,))
        att = cur.fetchone()
        total_att = att["total"] or 0
        att_pct = (att["present"] / total_att * 100) if total_att > 0 else 75.0

        # Average score
        cur.execute("SELECT AVG(score) AS avg FROM scores WHERE student_id=%s",
                    (student_id,))
        sc = cur.fetchone()
        avg_score = float(sc["avg"]) if sc["avg"] else 70.0

        # Overdue library books
        cur.execute("""
            SELECT COUNT(*) AS n FROM library_issues
            WHERE student_id=%s AND return_date IS NULL
              AND due_date < CURDATE()
        """, (student_id,))
        lib = cur.fetchone()
        overdue = lib["n"] if lib else 0
        # Overdue penalty: each overdue book = -10 pts on library component, min 0
        library_score = max(0.0, 100.0 - overdue * 10)

        cur.close()
        conn.close()
    except Exception as e:
        return {"error": str(e)}

    # Weighted composite
    success_score = att_pct * 0.4 + avg_score * 0.4 + library_score * 0.2

    if success_score < FAIL_THRESHOLD:
        risk = "critical"
    elif success_score < RISK_THRESHOLD:
        risk = "amber"
    else:
        risk = "ok"

    return {
        "student_id": student_id,
        "name": student["name"],
        "roll_no": student["roll_no"],
        "attendance_pct": round(att_pct, 1),
        "avg_score": round(avg_score, 1),
        "overdue_books": overdue,
        "success_score": round(success_score, 1),
        "risk": risk,
        "components": {
            "attendance": round(att_pct * 0.4, 1),
            "academic":   round(avg_score * 0.4, 1),
            "library":    round(library_score * 0.2, 1),
        }
    }


def get_all_at_risk(class_id: int | None = None) -> list[dict]:
    """Return all amber/critical students, optionally filtered by class."""
    try:
        conn = dm.get_db_connection()
        if not conn:
            return []
        cur = conn.cursor(dictionary=True)
        if class_id:
            cur.execute("SELECT id FROM students WHERE class_id=%s", (class_id,))
        else:
            cur.execute("SELECT id FROM students")
        ids = [r["id"] for r in cur.fetchall()]
        cur.close()
        conn.close()
    except Exception:
        return []

    results = []
    for sid in ids:
        r = compute_success_score(sid)
        if "error" not in r and r["risk"] in ("amber", "critical"):
            results.append(r)
    results.sort(key=lambda x: x["success_score"])
    return results


# ── Auto-draft guardian email ─────────────────────────────────────────────────
def draft_guardian_email(student_id: int, guardian_email: str = "") -> dict:
    """
    Compute success score and, if at-risk, draft an email to the guardian.
    The email is placed in email_outbox with status='pending' for teacher approval.
    Returns {"drafted": bool, "outbox_id": int|None, "score": dict}
    """
    ensure_outbox_table()
    score = compute_success_score(student_id)
    if "error" in score or score["risk"] == "ok":
        return {"drafted": False, "outbox_id": None, "score": score}

    risk_word = "critically at risk" if score["risk"] == "critical" else "at risk"
    subject = (f"[SDMAS] Academic Alert: {score['name']} is {risk_word} "
               f"(Score: {score['success_score']}/100)")
    body = f"""Dear Parent/Guardian,

This is an automated alert from the School Data Management & Analytics System (SDMAS).

Student: {score['name']} (Roll No: {score['roll_no']})
Overall Success Score: {score['success_score']}/100  [{risk_word.upper()}]

Breakdown:
  • Attendance contribution : {score['components']['attendance']}/40
  • Academic contribution   : {score['components']['academic']}/40
  • Library contribution    : {score['components']['library']}/20

Details:
  • Attendance rate   : {score['attendance_pct']}%
  • Average score     : {score['avg_score']}%
  • Overdue books     : {score['overdue_books']}

We recommend scheduling a meeting with the class teacher at your earliest convenience.

This email is pending teacher approval before sending.

Regards,
SDMAS Automated Alert System
{datetime.date.today().strftime('%d %B %Y')}"""

    outbox_id = None
    try:
        conn = dm.get_db_connection()
        if conn:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO email_outbox
                  (student_id, to_address, subject, body, success_score)
                VALUES (%s, %s, %s, %s, %s)
            """, (student_id, guardian_email, subject, body, score["success_score"]))
            conn.commit()
            outbox_id = cur.lastrowid
            cur.close()
            conn.close()
    except Exception:
        pass

    return {"drafted": True, "outbox_id": outbox_id, "score": score}


def get_pending_emails() -> list:
    """Return all pending guardian emails awaiting teacher approval."""
    ensure_outbox_table()
    try:
        conn = dm.get_db_connection()
        if not conn:
            return []
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT e.*, s.name AS student_name, s.roll_no
            FROM email_outbox e
            JOIN students s ON e.student_id = s.id
            WHERE e.status = 'pending'
            ORDER BY e.success_score ASC
        """)
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return rows
    except Exception:
        return []


def approve_email(outbox_id: int, approver_id: int):
    """Mark email as approved (ready to send)."""
    try:
        conn = dm.get_db_connection()
        if not conn:
            return
        cur = conn.cursor()
        cur.execute("""
            UPDATE email_outbox
            SET status='approved', approved_by=%s, approved_at=NOW()
            WHERE id=%s
        """, (approver_id, outbox_id))
        conn.commit()
        cur.close()
        conn.close()
    except Exception:
        pass


def reject_email(outbox_id: int):
    try:
        conn = dm.get_db_connection()
        if not conn:
            return
        cur = conn.cursor()
        cur.execute("UPDATE email_outbox SET status='rejected' WHERE id=%s",
                    (outbox_id,))
        conn.commit()
        cur.close()
        conn.close()
    except Exception:
        pass


# ── Parent Meeting Scheduler ──────────────────────────────────────────────────

def ensure_meetings_table():
    conn = dm.get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS parent_meetings (
            id           INT AUTO_INCREMENT PRIMARY KEY,
            student_id   INT NOT NULL,
            student_name VARCHAR(120),
            success_score FLOAT,
            risk_level   VARCHAR(20),
            requested_by INT,
            notes        TEXT,
            status       ENUM('scheduled','completed','cancelled') DEFAULT 'scheduled',
            created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_student (student_id),
            INDEX idx_status  (status)
        )
    """)
    conn.commit()
    cur.close()
    conn.close()


def schedule_parent_meeting(student_id: int, requested_by: int = 0,
                             notes: str = "") -> dict:
    """
    Log a parent meeting request for an at-risk student.
    Returns {"ok": bool, "meeting_id": int|None, "message": str}
    """
    ensure_meetings_table()
    score = compute_success_score(student_id)
    if "error" in score:
        return {"ok": False, "meeting_id": None, "message": score["error"]}

    conn = dm.get_db_connection()
    if not conn:
        return {"ok": False, "meeting_id": None, "message": "No DB connection"}
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO parent_meetings
              (student_id, student_name, success_score, risk_level,
               requested_by, notes)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (student_id, score["name"], score["success_score"],
              score["risk"], requested_by, notes))
        conn.commit()
        mid = cur.lastrowid
        return {"ok": True, "meeting_id": mid,
                "message": f"Meeting scheduled for {score['name']}"}
    except Exception as e:
        return {"ok": False, "meeting_id": None, "message": str(e)}
    finally:
        cur.close()
        conn.close()


def get_meeting_log(limit: int = 50) -> list:
    """Return recent parent meeting requests, newest first."""
    ensure_meetings_table()
    conn = dm.get_db_connection()
    if not conn:
        return []
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT pm.*, u.username AS requested_by_name
            FROM parent_meetings pm
            LEFT JOIN users u ON pm.requested_by = u.id
            ORDER BY pm.created_at DESC LIMIT %s
        """, (limit,))
        return cur.fetchall()
    except Exception:
        return []
    finally:
        cur.close()
        conn.close()


def update_meeting_status(meeting_id: int, status: str):
    """Update meeting status: 'completed' or 'cancelled'."""
    conn = dm.get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    try:
        cur.execute(
            "UPDATE parent_meetings SET status=%s WHERE id=%s",
            (status, meeting_id)
        )
        conn.commit()
    except Exception:
        pass
    finally:
        cur.close()
        conn.close()
