# core/sync_engine.py
"""
SQLite -> MySQL Reconciliation Engine
======================================
Triggered automatically when db_state transitions from "sqlite" to "mysql".

Design
------
- Each write-heavy SQLite table carries a `_synced INTEGER DEFAULT 0` flag.
- On reconnection, a background daemon thread reads all rows WHERE _synced=0,
  pushes them to MySQL inside per-table transactions, resolves PK conflicts
  with INSERT IGNORE / ON DUPLICATE KEY UPDATE, then flips _synced=1.
- Progress is reported through a SyncProgress dataclass that the UI can poll.
- The engine is idempotent: running it twice on an already-synced DB is a no-op.

Tables synced (ordered by foreign-key dependency)
--------------------------------------------------
  scores        student_id, exam_id, score, max_score
  attendance    student_id, date, status
  fee_payments  student_id, amount, payment_method, payment_date
  submissions   assignment_id, student_id, status, file_path,
                submitted_at, graded_at, grade, feedback
  doubts        student_id, subject, question, priority,
                resolved, created_at, resolved_at
"""

import sqlite3
import threading
import logging
from dataclasses import dataclass, field
from typing import Callable, Optional

log = logging.getLogger(__name__)

# ── Progress dataclass (polled by the UI) ─────────────────────────────────────

@dataclass
class SyncProgress:
    running:   bool  = False
    done:      bool  = False
    error:     str   = ""
    table:     str   = ""          # currently syncing table name
    synced:    int   = 0           # rows pushed so far
    total:     int   = 0           # total unsynced rows found
    skipped:   int   = 0           # rows that already existed in MySQL
    callbacks: list  = field(default_factory=list, repr=False)

    def _notify(self) -> None:
        for cb in self.callbacks:
            try:
                cb(self)
            except Exception:
                pass

    def on_update(self, cb: Callable[["SyncProgress"], None]) -> None:
        self.callbacks.append(cb)


# Module-level progress singleton — UI imports this to watch state
progress = SyncProgress()

# Guard: only one sync thread at a time
_lock = threading.Lock()


# ── Table descriptors ─────────────────────────────────────────────────────────

# Each entry: (sqlite_table, mysql_columns_tuple, conflict_resolution)
# conflict_resolution: "ignore" | "update"
# "ignore"  → INSERT IGNORE (keeps the MySQL version if PK exists)
# "update"  → INSERT ... ON DUPLICATE KEY UPDATE (SQLite wins on conflict)

_TABLES = [
    (
        "scores",
        ("student_id", "exam_id", "score", "max_score"),
        "update",   # SQLite grade entered offline should overwrite stale MySQL value
    ),
    (
        "attendance",
        ("student_id", "date", "status"),
        "update",
    ),
    (
        "fee_payments",
        ("student_id", "amount", "payment_method", "payment_date"),
        "ignore",   # duplicate payment rows should not clobber MySQL
    ),
    (
        "submissions",
        ("assignment_id", "student_id", "status", "file_path",
         "submitted_at", "graded_at", "grade", "feedback"),
        "update",
    ),
    (
        "doubts",
        ("student_id", "subject", "question", "priority",
         "resolved", "created_at", "resolved_at"),
        "ignore",
    ),
]


# ── Public API ─────────────────────────────────────────────────────────────────

def trigger_sync(sqlite_path: str,
                 on_progress: Optional[Callable[[SyncProgress], None]] = None) -> None:
    """
    Spawn the background sync thread.  Safe to call from any thread.
    Silently does nothing if a sync is already running.
    """
    global progress

    if not _lock.acquire(blocking=False):
        log.info("[Sync] Already running — skipped duplicate trigger.")
        return

    progress = SyncProgress()
    if on_progress:
        progress.on_update(on_progress)

    def _run() -> None:
        try:
            _sync(sqlite_path)
        finally:
            _lock.release()

    threading.Thread(target=_run, daemon=True, name="sdmas-sync").start()


def get_unsynced_count(sqlite_path: str) -> int:
    """Return the total number of unsynced rows across all tracked tables."""
    try:
        conn = sqlite3.connect(sqlite_path)
        cur  = conn.cursor()
        total = 0
        for table, _, _ in _TABLES:
            try:
                cur.execute(f"SELECT COUNT(*) FROM {table} WHERE _synced=0")
                total += cur.fetchone()[0]
            except Exception:
                pass
        conn.close()
        return total
    except Exception:
        return 0


# ── Core sync logic ────────────────────────────────────────────────────────────

def _sync(sqlite_path: str) -> None:
    global progress

    log.info("[Sync] Starting SQLite -> MySQL reconciliation.")
    progress.running = True
    progress._notify()

    # -- open a dedicated SQLite connection (not the app's pooled one) ---------
    try:
        sl = sqlite3.connect(sqlite_path, check_same_thread=False)
        sl.row_factory = lambda cur, row: dict(
            zip([c[0] for c in cur.description], row))
    except Exception as e:
        _fail(f"Cannot open SQLite: {e}")
        return

    # -- open a dedicated MySQL connection (bypasses pool) ---------------------
    try:
        import mysql.connector
        from core.config import DB_CONFIG
        cfg = {k: v for k, v in DB_CONFIG.items() if k != "connection_timeout"}
        my = mysql.connector.connect(
            connection_timeout=DB_CONFIG.get("connection_timeout", 10), **cfg)
        my.autocommit = False
    except Exception as e:
        sl.close()
        _fail(f"Cannot open MySQL: {e}")
        return

    # -- count total work ------------------------------------------------------
    sl_cur = sl.cursor()
    total = 0
    for table, _, _ in _TABLES:
        try:
            sl_cur.execute(f"SELECT COUNT(*) FROM {table} WHERE _synced=0")
            total += sl_cur.fetchone()["COUNT(*)"]
        except Exception:
            pass
    progress.total = total

    if total == 0:
        log.info("[Sync] Nothing to sync.")
        _done(sl, my)
        return

    log.info(f"[Sync] {total} unsynced rows found across {len(_TABLES)} tables.")

    # -- sync each table -------------------------------------------------------
    my_cur = my.cursor()

    for table, columns, conflict in _TABLES:
        progress.table = table
        progress._notify()

        try:
            sl_cur.execute(
                f"SELECT id, {', '.join(columns)} FROM {table} WHERE _synced=0")
            rows = sl_cur.fetchall()
        except Exception as e:
            log.warning(f"[Sync] Cannot read {table}: {e}")
            continue

        if not rows:
            continue

        log.info(f"[Sync] {table}: {len(rows)} rows to push.")

        cols_sql   = ", ".join(columns)
        placeholders = ", ".join(["%s"] * len(columns))
        synced_ids = []

        for row in rows:
            values = tuple(row[c] for c in columns)
            try:
                if conflict == "ignore":
                    sql = (f"INSERT IGNORE INTO {table} ({cols_sql}) "
                           f"VALUES ({placeholders})")
                    my_cur.execute(sql, values)
                else:
                    update_clause = ", ".join(
                        f"{c}=VALUES({c})" for c in columns)
                    sql = (f"INSERT INTO {table} ({cols_sql}) "
                           f"VALUES ({placeholders}) "
                           f"ON DUPLICATE KEY UPDATE {update_clause}")
                    my_cur.execute(sql, values)

                if my_cur.rowcount == 0:
                    progress.skipped += 1
                else:
                    progress.synced += 1

                synced_ids.append(row["id"])

            except Exception as e:
                log.warning(f"[Sync] Row skip in {table} id={row.get('id')}: {e}")
                my.rollback()
                continue

        # commit this table's batch to MySQL
        try:
            my.commit()
        except Exception as e:
            log.error(f"[Sync] MySQL commit failed for {table}: {e}")
            my.rollback()
            continue

        # flip _synced=1 in SQLite for all successfully pushed rows
        if synced_ids:
            placeholders_ids = ", ".join("?" * len(synced_ids))
            try:
                sl_cur.execute(
                    f"UPDATE {table} SET _synced=1 "
                    f"WHERE id IN ({placeholders_ids})",
                    synced_ids,
                )
                sl.commit()
            except Exception as e:
                log.error(f"[Sync] SQLite flag update failed for {table}: {e}")

        progress._notify()

    _done(sl, my)


def _done(sl, my) -> None:
    global progress
    try:
        sl.close()
    except Exception:
        pass
    try:
        my.close()
    except Exception:
        pass
    progress.running = False
    progress.done    = True
    progress.table   = ""
    progress._notify()
    log.info(
        f"[Sync] Complete. "
        f"pushed={progress.synced}  skipped={progress.skipped}  "
        f"total={progress.total}"
    )


def _fail(msg: str) -> None:
    global progress
    progress.running = False
    progress.done    = True
    progress.error   = msg
    progress._notify()
    log.error(f"[Sync] FAILED: {msg}")
