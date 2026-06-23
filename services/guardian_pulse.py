"""
guardian_pulse.py
Automated parent communication queue.
- Enqueues a dispatch when a student is marked absent
- Background thread fires after 30-min delay via smtplib
- Admin can view pending / sent / failed history
"""
import threading
import time
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import core.data_manager as dm

_DELAY_SECONDS = 30 * 60   # 30 minutes


# ── Schema ────────────────────────────────────────────────────────────────────

def ensure_pulse_table():
    conn = dm.get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS guardian_pulse_queue (
            id           INT AUTO_INCREMENT PRIMARY KEY,
            student_id   INT NOT NULL,
            student_name VARCHAR(120),
            parent_email VARCHAR(200),
            subject      VARCHAR(200),
            body         TEXT,
            status       ENUM('pending','sent','failed','cancelled') DEFAULT 'pending',
            status_msg   VARCHAR(255),
            scheduled_at TIMESTAMP NOT NULL,
            sent_at      TIMESTAMP NULL,
            created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_status (status),
            INDEX idx_scheduled (scheduled_at)
        )
    """)
    conn.commit()
    cur.close()
    conn.close()


# ── Email template ────────────────────────────────────────────────────────────

def _build_email_body(student_name: str, date: str) -> str:
    return f"""
<html><body style="font-family:Segoe UI,sans-serif;background:#f9fafb;padding:32px">
<div style="max-width:520px;margin:auto;background:#fff;border-radius:12px;
            border:1px solid #e5e7eb;padding:32px">
  <h2 style="color:#1f2937;margin:0 0 8px">Absence Notification</h2>
  <p style="color:#6b7280;margin:0 0 24px;font-size:13px">
    School Data Management System
  </p>
  <p style="color:#374151">Dear Parent / Guardian,</p>
  <p style="color:#374151">
    This is an automated notice that <strong>{student_name}</strong>
    was marked <strong style="color:#ef4444">Absent</strong> on
    <strong>{date}</strong>.
  </p>
  <p style="color:#374151">
    If this absence was planned, no action is needed.<br>
    If this is unexpected, please contact the school office.
  </p>
  <hr style="border:none;border-top:1px solid #e5e7eb;margin:24px 0">
  <p style="color:#9ca3af;font-size:11px">
    This message was sent automatically by SDMAS Guardian Pulse.
    Do not reply to this email.
  </p>
</div>
</body></html>
"""


# ── Enqueue ───────────────────────────────────────────────────────────────────

def enqueue_absence_alert(student_id: int, date: str):
    """
    Called by mark_attendance when status='absent'.
    Looks up parent email, writes a pending row, starts a timer thread.
    """
    ensure_pulse_table()
    conn = dm.get_db_connection()
    if not conn:
        return
    cur = conn.cursor(dictionary=True)
    try:
        # Get student name + parent email via parent_student_link
        cur.execute("""
            SELECT s.name AS student_name,
                   u.email AS parent_email
            FROM students s
            LEFT JOIN parent_student_link psl ON psl.student_id = s.id
            LEFT JOIN users u ON u.id = psl.parent_id
            WHERE s.id = %s
            LIMIT 1
        """, (student_id,))
        row = cur.fetchone()
        if not row:
            return

        student_name = row["student_name"] or f"Student #{student_id}"
        parent_email = row["parent_email"] or ""

        subject = f"Absence Alert: {student_name} — {date}"
        body    = _build_email_body(student_name, date)

        cur.execute("""
            INSERT INTO guardian_pulse_queue
              (student_id, student_name, parent_email, subject, body,
               status, scheduled_at)
            VALUES (%s, %s, %s, %s, %s, 'pending',
                    DATE_ADD(NOW(), INTERVAL 30 MINUTE))
        """, (student_id, student_name, parent_email, subject, body))
        conn.commit()
        queue_id = cur.lastrowid
    finally:
        cur.close()
        conn.close()

    # Start background timer thread
    t = threading.Timer(_DELAY_SECONDS, _dispatch, args=(queue_id,))
    t.daemon = True
    t.start()


# ── Dispatcher ────────────────────────────────────────────────────────────────

def _dispatch(queue_id: int):
    """Fired by the timer thread after the delay. Sends email and updates row."""
    conn = dm.get_db_connection()
    if not conn:
        return
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT * FROM guardian_pulse_queue WHERE id = %s
        """, (queue_id,))
        job = cur.fetchone()
    finally:
        cur.close()
        conn.close()

    if not job or job["status"] != "pending":
        return   # cancelled or already processed

    success, msg = _send_email(
        job["parent_email"], job["subject"], job["body"]
    )
    _update_status(queue_id, "sent" if success else "failed", msg)


def _send_email(to_email: str, subject: str, body: str):
    if not to_email:
        return False, "No parent email on file"

    smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    smtp_port   = int(os.getenv("SMTP_PORT", 587))
    smtp_user   = os.getenv("SMTP_USER", "")
    smtp_pass   = os.getenv("SMTP_PASS", "")

    if not smtp_user:
        return False, "SMTP not configured"

    try:
        msg = MIMEMultipart("alternative")
        msg["From"]    = smtp_user
        msg["To"]      = to_email
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "html"))

        with smtplib.SMTP(smtp_server, smtp_port, timeout=15) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)
        return True, "Delivered"
    except Exception as e:
        return False, str(e)[:200]


def _update_status(queue_id: int, status: str, msg: str):
    conn = dm.get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    try:
        cur.execute("""
            UPDATE guardian_pulse_queue
            SET status = %s, status_msg = %s,
                sent_at = CASE WHEN %s = 'sent' THEN NOW() ELSE NULL END
            WHERE id = %s
        """, (status, msg[:255], status, queue_id))
        conn.commit()
    finally:
        cur.close()
        conn.close()


# ── Admin query API ───────────────────────────────────────────────────────────

def fetch_queue(status_filter: str = None, limit: int = 100) -> list:
    """
    Fetch dispatch queue rows.
    status_filter: 'pending' | 'sent' | 'failed' | 'cancelled' | None (all)
    """
    ensure_pulse_table()
    conn = dm.get_db_connection()
    if not conn:
        return []
    cur = conn.cursor(dictionary=True)
    try:
        if status_filter:
            cur.execute("""
                SELECT * FROM guardian_pulse_queue
                WHERE status = %s
                ORDER BY created_at DESC LIMIT %s
            """, (status_filter, limit))
        else:
            cur.execute("""
                SELECT * FROM guardian_pulse_queue
                ORDER BY created_at DESC LIMIT %s
            """, (limit,))
        return cur.fetchall()
    except Exception:
        return []
    finally:
        cur.close()
        conn.close()


def cancel_dispatch(queue_id: int):
    """Cancel a pending dispatch before it fires."""
    _update_status(queue_id, "cancelled", "Cancelled by admin")


def retry_dispatch(queue_id: int):
    """Re-queue a failed dispatch immediately."""
    conn = dm.get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    try:
        cur.execute("""
            UPDATE guardian_pulse_queue
            SET status = 'pending', status_msg = 'Retrying...',
                scheduled_at = DATE_ADD(NOW(), INTERVAL 1 MINUTE)
            WHERE id = %s AND status IN ('failed', 'cancelled')
        """, (queue_id,))
        conn.commit()
    finally:
        cur.close()
        conn.close()
    t = threading.Timer(60, _dispatch, args=(queue_id,))
    t.daemon = True
    t.start()


def get_stats() -> dict:
    """Return counts per status for the dashboard header."""
    ensure_pulse_table()
    conn = dm.get_db_connection()
    if not conn:
        return {}
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT status, COUNT(*) AS n
            FROM guardian_pulse_queue
            GROUP BY status
        """)
        return {r["status"]: r["n"] for r in cur.fetchall()}
    except Exception:
        return {}
    finally:
        cur.close()
        conn.close()


# ── Startup: re-arm any pending rows that survived a restart ─────────────────

def rearm_pending_on_startup():
    """
    Called once at app start. Any 'pending' rows whose scheduled_at is in
    the future get a new timer thread. Overdue rows are dispatched immediately.
    """
    ensure_pulse_table()
    conn = dm.get_db_connection()
    if not conn:
        return
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT id, scheduled_at FROM guardian_pulse_queue
            WHERE status = 'pending'
        """)
        rows = cur.fetchall()
    finally:
        cur.close()
        conn.close()

    import datetime
    now = datetime.datetime.now()
    for row in rows:
        sched = row["scheduled_at"]
        if isinstance(sched, str):
            sched = datetime.datetime.fromisoformat(sched)
        delay = max(0, (sched - now).total_seconds())
        t = threading.Timer(delay, _dispatch, args=(row["id"],))
        t.daemon = True
        t.start()
