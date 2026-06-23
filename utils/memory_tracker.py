"""
memory_tracker.py
Ebbinghaus spaced-repetition engine.

Tables
------
memory_items   — one row per (student, resource) study session
  id, student_id, resource_id, topic_label, first_studied_at,
  last_reviewed_at, next_review_date, review_count, retention_pct

Decay formula
-------------
  retention = 100 * exp(-decay_k * days_since_review)
  decay_k   = 0.3  (half-life ≈ 2.3 days without review)

Spaced-repetition intervals (days after each review)
  review 0 → 1 day
  review 1 → 3 days
  review 2 → 7 days
  review 3 → 14 days
  review 4+ → 30 days
"""
from __future__ import annotations
import math
import datetime
import core.data_manager as dm

DECAY_K = 0.3
_INTERVALS = [1, 3, 7, 14, 30]


# ── DB bootstrap ──────────────────────────────────────────────────────────────

def ensure_memory_table():
    conn = dm.get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS memory_items (
            id               INT AUTO_INCREMENT PRIMARY KEY,
            student_id       INT NOT NULL,
            resource_id      INT NOT NULL,
            topic_label      VARCHAR(200) NOT NULL,
            first_studied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_reviewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            next_review_date DATE NOT NULL,
            review_count     INT DEFAULT 0,
            retention_pct    FLOAT DEFAULT 100.0,
            UNIQUE KEY uq_stu_res (student_id, resource_id)
        )
    """)
    conn.commit()
    cur.close()
    conn.close()


# ── Core math ─────────────────────────────────────────────────────────────────

def compute_retention(last_reviewed_at: datetime.datetime,
                      review_count: int = 0) -> float:
    """Return current retention 0-100 using Ebbinghaus decay."""
    now = datetime.datetime.now()
    days = max(0.0, (now - last_reviewed_at).total_seconds() / 86400)
    # Stability grows with review count (each review halves decay rate)
    effective_k = DECAY_K / (1 + review_count * 0.4)
    return round(100.0 * math.exp(-effective_k * days), 1)


def next_interval(review_count: int) -> int:
    """Return days until next review based on review count."""
    idx = min(review_count, len(_INTERVALS) - 1)
    return _INTERVALS[idx]


# ── DB helpers ────────────────────────────────────────────────────────────────

def add_item(student_id: int, resource_id: int, topic_label: str) -> bool:
    """Register a new study item (idempotent — updates label if exists)."""
    ensure_memory_table()
    conn = dm.get_db_connection()
    if not conn:
        return False
    cur = conn.cursor()
    try:
        nrd = (datetime.date.today() +
               datetime.timedelta(days=_INTERVALS[0])).isoformat()
        cur.execute("""
            INSERT INTO memory_items
                (student_id, resource_id, topic_label, next_review_date)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                topic_label = VALUES(topic_label)
        """, (student_id, resource_id, topic_label, nrd))
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        cur.close(); conn.close()


def record_review(student_id: int, resource_id: int) -> dict:
    """
    Mark a review session. Updates retention to 100%, advances next_review_date.
    Returns updated row dict.
    """
    ensure_memory_table()
    conn = dm.get_db_connection()
    if not conn:
        return {}
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT * FROM memory_items
            WHERE student_id=%s AND resource_id=%s
        """, (student_id, resource_id))
        row = cur.fetchone()
        if not row:
            return {}
        new_count = row["review_count"] + 1
        interval  = next_interval(new_count)
        nrd = (datetime.date.today() +
               datetime.timedelta(days=interval)).isoformat()
        cur.execute("""
            UPDATE memory_items
            SET last_reviewed_at = NOW(),
                next_review_date  = %s,
                review_count      = %s,
                retention_pct     = 100.0
            WHERE student_id=%s AND resource_id=%s
        """, (nrd, new_count, student_id, resource_id))
        conn.commit()
        row["review_count"]     = new_count
        row["next_review_date"] = nrd
        row["retention_pct"]    = 100.0
        return row
    except Exception:
        return {}
    finally:
        cur.close(); conn.close()


def get_items_for_student(student_id: int) -> list[dict]:
    """
    Return all memory items with live-computed retention.
    Sorted: due-first (next_review_date ASC), then lowest retention.
    """
    ensure_memory_table()
    conn = dm.get_db_connection()
    if not conn:
        return []
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT mi.*, vr.resource_type, vr.file_path, vr.s3_key,
                   COALESCE(sub.subject_name,'General') AS subject
            FROM memory_items mi
            LEFT JOIN vault_resources vr ON mi.resource_id = vr.resource_id
            LEFT JOIN subjects sub ON vr.subject_id = sub.subject_id
            WHERE mi.student_id = %s
            ORDER BY mi.next_review_date ASC, mi.retention_pct ASC
        """, (student_id,))
        rows = cur.fetchall()
    except Exception:
        rows = []
    finally:
        cur.close(); conn.close()

    # Recompute live retention
    for r in rows:
        lr = r.get("last_reviewed_at")
        if lr:
            if isinstance(lr, str):
                lr = datetime.datetime.fromisoformat(lr)
            r["retention_pct"] = compute_retention(lr, r.get("review_count", 0))
    return rows


def get_due_items(student_id: int) -> list[dict]:
    """Return items whose next_review_date <= today."""
    items = get_items_for_student(student_id)
    today = datetime.date.today()
    due = []
    for r in items:
        nrd = r.get("next_review_date")
        if isinstance(nrd, str):
            try:
                nrd = datetime.date.fromisoformat(nrd)
            except Exception:
                continue
        if nrd and nrd <= today:
            due.append(r)
    return due


# ── Flashcard header extractor ────────────────────────────────────────────────

def extract_flashcard_headers(pdf_path: str, max_cards: int = 8) -> list[str]:
    """
    Pull heading-like lines from a PDF to use as flashcard prompts.
    Returns list of strings (headings / bold-ish lines).
    Falls back to first sentence of each page if no headings found.
    """
    headers = []
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(pdf_path)
        for page in doc:
            blocks = page.get_text("dict")["blocks"]
            for b in blocks:
                if b.get("type") != 0:
                    continue
                for line in b.get("lines", []):
                    for span in line.get("spans", []):
                        text = span.get("text", "").strip()
                        size = span.get("size", 0)
                        flags = span.get("flags", 0)
                        is_bold = bool(flags & 2**4)
                        # Heading heuristic: large font OR bold, 10-120 chars
                        if (size >= 13 or is_bold) and 10 <= len(text) <= 120:
                            if text not in headers:
                                headers.append(text)
                            if len(headers) >= max_cards:
                                return headers
        doc.close()
    except Exception:
        pass

    # Fallback: first sentence per page
    if not headers:
        try:
            import fitz
            doc = fitz.open(pdf_path)
            for page in doc:
                text = page.get_text().strip()
                sentence = text.split(".")[0].strip()
                if 10 <= len(sentence) <= 120 and sentence not in headers:
                    headers.append(sentence)
                if len(headers) >= max_cards:
                    break
            doc.close()
        except Exception:
            pass

    return headers
