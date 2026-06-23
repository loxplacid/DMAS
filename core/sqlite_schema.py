"""
SQLite-compatible schema + versioned migration framework.

Migration ledger
----------------
  sys_migrations(version_id INTEGER PK, label TEXT, applied_at TEXT)

Every schema change is a numbered entry in MIGRATIONS.  On each startup,
run_pending_migrations() reads the highest applied version_id from the
ledger and executes only the entries whose version is higher.  All
statements in a migration run inside a single transaction; on failure the
transaction is rolled back and the version counter is NOT advanced.
"""

SCHEMA_SQL = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS users (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    username    TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role        TEXT NOT NULL DEFAULT 'student',
    branch_id   INTEGER
);

CREATE TABLE IF NOT EXISTS branches (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    code       TEXT NOT NULL UNIQUE,
    status     TEXT NOT NULL DEFAULT 'active',
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS classes (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    home_teacher_id INTEGER,
    branch_id       INTEGER
);

CREATE TABLE IF NOT EXISTS subjects (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    code        TEXT,
    description TEXT,
    class_id    INTEGER
);

CREATE TABLE IF NOT EXISTS class_subjects (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    class_id   INTEGER NOT NULL,
    subject_id INTEGER,
    teacher_id INTEGER,
    UNIQUE(class_id, subject_id)
);

CREATE TABLE IF NOT EXISTS teachers (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id   INTEGER,
    name      TEXT NOT NULL,
    email     TEXT,
    branch_id INTEGER
);

CREATE TABLE IF NOT EXISTS students (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id   INTEGER,
    name      TEXT NOT NULL,
    roll_no   TEXT UNIQUE,
    class_id  INTEGER,
    branch_id INTEGER
);

CREATE TABLE IF NOT EXISTS exams (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    class_id   INTEGER,
    subject_id INTEGER,
    exam_name  TEXT NOT NULL,
    exam_date  TEXT
);

CREATE TABLE IF NOT EXISTS scores (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    exam_id    INTEGER NOT NULL,
    subject_id INTEGER,
    score      REAL NOT NULL,
    max_score  REAL DEFAULT 100
);

CREATE TABLE IF NOT EXISTS attendance (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    date       TEXT NOT NULL,
    status     TEXT NOT NULL DEFAULT 'present',
    UNIQUE(student_id, date)
);

CREATE TABLE IF NOT EXISTS fee_structure (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    class_id INTEGER,
    term     TEXT,
    amount   REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS fee_payments (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id     INTEGER NOT NULL,
    amount         REAL NOT NULL,
    payment_method TEXT DEFAULT 'cash',
    payment_date   TEXT DEFAULT (date('now'))
);

CREATE TABLE IF NOT EXISTS library_books (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    title    TEXT NOT NULL,
    author   TEXT,
    isbn     TEXT UNIQUE,
    quantity INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS library_issues (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id  INTEGER NOT NULL,
    book_id     INTEGER NOT NULL,
    issue_date  TEXT DEFAULT (date('now')),
    due_date    TEXT,
    return_date TEXT
);

CREATE TABLE IF NOT EXISTS exam_schedule (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    class_id   INTEGER,
    subject_id INTEGER,
    exam_date  TEXT,
    start_time TEXT,
    end_time   TEXT,
    room       TEXT
);

CREATE TABLE IF NOT EXISTS notification_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER,
    message    TEXT,
    channel    TEXT,
    sent_at    TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS chapters (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id  INTEGER NOT NULL,
    name        TEXT NOT NULL,
    order_index INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS topics (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    chapter_id INTEGER NOT NULL,
    name       TEXT NOT NULL,
    unit_name  TEXT
);

CREATE TABLE IF NOT EXISTS content (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    topic_id    INTEGER,
    file_name   TEXT NOT NULL,
    file_path   TEXT NOT NULL,
    file_type   TEXT,
    uploader_id INTEGER,
    upload_date TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS content_files (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id   INTEGER,
    class_id     INTEGER,
    uploader_id  INTEGER,
    title        TEXT NOT NULL,
    filename     TEXT NOT NULL,
    s3_key       TEXT,
    file_url     TEXT,
    filetype     TEXT,
    filesize_kb  REAL,
    backend      TEXT,
    uploaded_at  TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS timetable_prefs (
    student_id   INTEGER PRIMARY KEY,
    start_hour   INTEGER DEFAULT 17,
    start_minute INTEGER DEFAULT 0,
    period_mins  INTEGER DEFAULT 45,
    break_mins   INTEGER DEFAULT 10
);

CREATE TABLE IF NOT EXISTS assignments (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    description TEXT,
    subject_id  INTEGER,
    class_id    INTEGER,
    teacher_id  INTEGER,
    due_date    TEXT NOT NULL,
    created_at  TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS submissions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    assignment_id INTEGER NOT NULL,
    student_id    INTEGER NOT NULL,
    file_path     TEXT,
    status        TEXT DEFAULT 'not_started',
    submitted_at  TEXT,
    graded_at     TEXT,
    grade         REAL,
    feedback      TEXT,
    UNIQUE(assignment_id, student_id)
);

CREATE TABLE IF NOT EXISTS doubts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id  INTEGER NOT NULL,
    subject     TEXT NOT NULL DEFAULT 'General',
    question    TEXT NOT NULL,
    priority    TEXT DEFAULT 'Medium',
    resolved    INTEGER DEFAULT 0,
    created_at  TEXT DEFAULT (datetime('now')),
    resolved_at TEXT
);

CREATE TABLE IF NOT EXISTS question_papers (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    subject     TEXT NOT NULL DEFAULT 'General',
    year        INTEGER,
    exam_type   TEXT DEFAULT 'Board',
    file_path   TEXT NOT NULL,
    uploaded_by INTEGER,
    created_at  TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS home_teachers (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    class_id      INTEGER NOT NULL,
    teacher_id    INTEGER NOT NULL,
    assigned_date TEXT DEFAULT (datetime('now')),
    UNIQUE(class_id, teacher_id)
);

CREATE TABLE IF NOT EXISTS parent_student_link (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    parent_id  INTEGER NOT NULL,
    student_id INTEGER NOT NULL,
    UNIQUE(parent_id, student_id)
);

CREATE TABLE IF NOT EXISTS audit_trail (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    score_id   INTEGER,
    student_id INTEGER NOT NULL,
    subject    TEXT NOT NULL,
    score      REAL NOT NULL,
    grade_hash TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER,
    action      TEXT NOT NULL,
    target_type TEXT,
    target_id   INTEGER,
    description TEXT,
    created_at  TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS admin_activity_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    admin_id   INTEGER,
    branch_id  INTEGER,
    action     TEXT NOT NULL,
    detail     TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);
"""


def init_sqlite_schema(conn):
    """
    Execute the full baseline schema against an open sqlite3 connection.
    Safe to call on every startup — all statements use IF NOT EXISTS.
    After applying the baseline, run all pending versioned migrations.
    """
    cur = conn.cursor()
    for statement in SCHEMA_SQL.split(";"):
        stmt = statement.strip()
        if stmt:
            try:
                cur.execute(stmt)
            except Exception as e:
                print(f"[SQLite schema] Warning on: {stmt[:60]}... -> {e}")
    conn.commit()
    cur.close()
    run_pending_migrations(conn)


# ── Migration ledger ──────────────────────────────────────────────────────────
#
# Each entry is a tuple: (version_id: int, label: str, sql: str)
#
# Rules:
#   - version_id must be a unique, monotonically increasing integer (gap-free
#     is conventional but gaps are tolerated — ordering is by version_id).
#   - sql may contain multiple statements separated by semicolons.
#   - Never edit or delete an existing entry; only append new ones.
#   - Use SQLite syntax (TEXT, INTEGER, REAL, no AUTO_INCREMENT).
#
MIGRATIONS: list[tuple[int, str, str]] = [
    (
        1,
        "add _synced to offline tables",
        """
        ALTER TABLE scores       ADD COLUMN _synced INTEGER DEFAULT 0;
        ALTER TABLE attendance   ADD COLUMN _synced INTEGER DEFAULT 0;
        ALTER TABLE fee_payments ADD COLUMN _synced INTEGER DEFAULT 0;
        ALTER TABLE submissions  ADD COLUMN _synced INTEGER DEFAULT 0;
        ALTER TABLE doubts       ADD COLUMN _synced INTEGER DEFAULT 0;
        """,
    ),
    (
        2,
        "add vault_resources table",
        """
        CREATE TABLE IF NOT EXISTS vault_resources (
            resource_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            subject_id   INTEGER,
            class_id     INTEGER,
            uploader_id  INTEGER,
            title        TEXT NOT NULL,
            filename     TEXT NOT NULL,
            s3_key       TEXT,
            file_url     TEXT,
            resource_type TEXT,
            file_path    TEXT,
            filesize_kb  REAL,
            backend      TEXT DEFAULT 'local',
            uploaded_at  TEXT DEFAULT (datetime('now'))
        );
        """,
    ),
    (
        3,
        "add memory_items table",
        """
        CREATE TABLE IF NOT EXISTS memory_items (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id       INTEGER NOT NULL,
            resource_id      INTEGER NOT NULL,
            topic_label      TEXT NOT NULL,
            first_studied_at TEXT DEFAULT (datetime('now')),
            last_reviewed_at TEXT DEFAULT (datetime('now')),
            next_review_date TEXT NOT NULL,
            review_count     INTEGER DEFAULT 0,
            retention_pct    REAL DEFAULT 100.0,
            UNIQUE(student_id, resource_id)
        );
        """,
    ),
    (
        4,
        "add login_fingerprints and security_events tables",
        """
        CREATE TABLE IF NOT EXISTS login_fingerprints (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id      INTEGER NOT NULL,
            device_hash  TEXT NOT NULL,
            ip_address   TEXT,
            hostname     TEXT,
            first_seen   TEXT DEFAULT (datetime('now')),
            last_seen    TEXT DEFAULT (datetime('now')),
            login_count  INTEGER DEFAULT 1,
            UNIQUE(user_id, device_hash)
        );
        CREATE TABLE IF NOT EXISTS security_events (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER,
            event_type  TEXT NOT NULL,
            severity    TEXT DEFAULT 'info',
            detail      TEXT,
            created_at  TEXT DEFAULT (datetime('now')),
            resolved    INTEGER DEFAULT 0
        );
        """,
    ),
    (
        5,
        "add student_gamification and gamification_log tables",
        """
        CREATE TABLE IF NOT EXISTS student_gamification (
            student_id   INTEGER PRIMARY KEY,
            xp           INTEGER DEFAULT 0,
            level        INTEGER DEFAULT 1,
            badges       TEXT DEFAULT '[]',
            streak_days  INTEGER DEFAULT 0,
            last_active  TEXT
        );
        CREATE TABLE IF NOT EXISTS gamification_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id  INTEGER NOT NULL,
            event_type  TEXT NOT NULL,
            xp_earned   INTEGER DEFAULT 0,
            description TEXT,
            created_at  TEXT DEFAULT (datetime('now'))
        );
        """,
    ),
    (
        6,
        "add encrypted_contacts table",
        """
        CREATE TABLE IF NOT EXISTS encrypted_contacts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id  INTEGER NOT NULL UNIQUE,
            payload     TEXT NOT NULL,
            updated_at  TEXT DEFAULT (datetime('now'))
        );
        """,
    ),
    (
        7,
        "add mistake_log table",
        """
        CREATE TABLE IF NOT EXISTS mistake_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id  INTEGER NOT NULL,
            subject     TEXT NOT NULL,
            topic       TEXT,
            description TEXT NOT NULL,
            severity    TEXT DEFAULT 'medium',
            resolved    INTEGER DEFAULT 0,
            created_at  TEXT DEFAULT (datetime('now')),
            resolved_at TEXT
        );
        """,
    ),
    (
        8,
        "add subject_name column alias to subjects and scores.subject_id index",
        """
        CREATE INDEX IF NOT EXISTS idx_scores_student  ON scores(student_id);
        CREATE INDEX IF NOT EXISTS idx_attend_student  ON attendance(student_id);
        CREATE INDEX IF NOT EXISTS idx_doubts_student  ON doubts(student_id);
        CREATE INDEX IF NOT EXISTS idx_submissions_stu ON submissions(student_id);
        """,
    ),
]


# ── Ledger helpers ────────────────────────────────────────────────────────────

def ensure_migrations_table(conn) -> None:
    """Create sys_migrations if it doesn't exist yet."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sys_migrations (
            version_id INTEGER PRIMARY KEY,
            label      TEXT    NOT NULL,
            applied_at TEXT    NOT NULL DEFAULT (datetime('now'))
        )
    """)
    conn.commit()


def get_schema_version(conn) -> int:
    """Return the highest applied version_id, or 0 if the ledger is empty."""
    ensure_migrations_table(conn)
    row = conn.execute(
        "SELECT COALESCE(MAX(version_id), 0) FROM sys_migrations"
    ).fetchone()
    return row[0] if row else 0


def run_pending_migrations(conn) -> list[int]:
    """
    Apply every MIGRATIONS entry whose version_id is above the current
    schema version.  Each migration runs in its own transaction so a
    failure leaves previously applied versions intact.

    Returns the list of version_ids that were successfully applied.
    """
    ensure_migrations_table(conn)
    current = get_schema_version(conn)
    pending = [(v, lbl, sql) for v, lbl, sql in MIGRATIONS if v > current]
    if not pending:
        return []

    applied: list[int] = []
    for version_id, label, sql in sorted(pending, key=lambda x: x[0]):
        try:
            cur = conn.cursor()
            # Execute each semicolon-delimited statement individually
            for stmt in sql.split(";"):
                stmt = stmt.strip()
                if not stmt:
                    continue
                try:
                    cur.execute(stmt)
                except Exception as stmt_err:
                    # ALTER TABLE ADD COLUMN fails if the column already exists;
                    # treat that as non-fatal (idempotent guard)
                    msg = str(stmt_err).lower()
                    if "duplicate column" in msg or "already exists" in msg:
                        continue
                    raise  # re-raise anything else to roll back
            conn.execute(
                "INSERT INTO sys_migrations (version_id, label) VALUES (?, ?)",
                (version_id, label),
            )
            conn.commit()
            applied.append(version_id)
            print(f"[Migration] Applied v{version_id}: {label}")
        except Exception as exc:
            conn.rollback()
            print(f"[Migration] FAILED v{version_id} ({label}): {exc}")
            break  # stop on first failure to preserve sequential ordering

    return applied
