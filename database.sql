-- ============================================================
-- SDMAS — Production MySQL Schema
-- School Data Management and Analytics System
-- All tables: core + multi-tenant + gamification + security
-- Safe to run on a fresh database.  Each statement uses
-- CREATE TABLE IF NOT EXISTS / ALTER ... IF NOT EXISTS so
-- re-running against an existing DB is non-destructive.
-- ============================================================

SET NAMES utf8mb4;
SET foreign_key_checks = 0;

-- ── 1. Branches (multi-tenant) ────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS branches (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    name       VARCHAR(100) NOT NULL,
    code       VARCHAR(20)  NOT NULL UNIQUE,
    status     ENUM('active','inactive') DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Seed default branch so all branch_id = 1 FK references resolve
INSERT IGNORE INTO branches (id, name, code, status)
VALUES (1, 'Main Campus', 'MAIN', 'active');

-- ── 2. Users ──────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role          ENUM('super_admin','admin','teacher','student','parent')
                  NOT NULL DEFAULT 'student',
    branch_id     INT DEFAULT 1,
    INDEX idx_role (role),
    INDEX idx_branch (branch_id)
);

-- ── 3. Classes ────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS classes (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    name            VARCHAR(100) NOT NULL,
    home_teacher_id INT,
    branch_id       INT DEFAULT 1,
    INDEX idx_branch (branch_id)
);

-- ── 4. Subjects ───────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS subjects (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(150) NOT NULL,
    code        VARCHAR(20),
    description TEXT,
    class_id    INT,
    INDEX idx_class (class_id)
);

-- ── 5. Class–Subject–Teacher mapping ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS class_subjects (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    class_id   INT NOT NULL,
    subject_id INT,
    teacher_id INT,
    UNIQUE KEY uq_class_subject (class_id, subject_id),
    INDEX idx_teacher (teacher_id)
);

-- ── 6. Teachers ───────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS teachers (
    id        INT AUTO_INCREMENT PRIMARY KEY,
    user_id   INT,
    name      VARCHAR(150) NOT NULL,
    email     VARCHAR(255),
    branch_id INT DEFAULT 1,
    INDEX idx_user   (user_id),
    INDEX idx_branch (branch_id)
);

-- ── 7. Students ───────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS students (
    id        INT AUTO_INCREMENT PRIMARY KEY,
    user_id   INT,
    name      VARCHAR(150) NOT NULL,
    roll_no   VARCHAR(50) UNIQUE,
    class_id  INT,
    branch_id INT DEFAULT 1,
    INDEX idx_user   (user_id),
    INDEX idx_class  (class_id),
    INDEX idx_branch (branch_id)
);

-- ── 8. Parent–Student link ────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS parent_student_link (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    parent_id  INT NOT NULL,
    student_id INT NOT NULL,
    UNIQUE KEY uq_link (parent_id, student_id),
    INDEX idx_parent  (parent_id),
    INDEX idx_student (student_id)
);

-- ── 9. Exams ──────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS exams (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    class_id   INT,
    subject_id INT,
    exam_name  VARCHAR(200) NOT NULL,
    exam_date  DATE,
    INDEX idx_class   (class_id),
    INDEX idx_subject (subject_id)
);

-- ── 10. Scores ────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS scores (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    exam_id    INT NOT NULL,
    subject_id INT,
    score      FLOAT NOT NULL,
    max_score  FLOAT DEFAULT 100,
    _synced    TINYINT DEFAULT 0,
    INDEX idx_student (student_id),
    INDEX idx_exam    (exam_id)
);

-- ── 11. Attendance ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS attendance (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    date       DATE NOT NULL,
    status     ENUM('present','absent','late') DEFAULT 'present',
    _synced    TINYINT DEFAULT 0,
    UNIQUE KEY uq_attend (student_id, date),
    INDEX idx_student (student_id),
    INDEX idx_date    (date)
);

-- ── 12. Fee structure ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS fee_structure (
    id       INT AUTO_INCREMENT PRIMARY KEY,
    class_id INT,
    term     VARCHAR(50),
    amount   DECIMAL(10,2) NOT NULL,
    INDEX idx_class (class_id)
);

-- ── 13. Fee payments ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS fee_payments (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    student_id     INT NOT NULL,
    amount         DECIMAL(10,2) NOT NULL,
    payment_method VARCHAR(50) DEFAULT 'cash',
    payment_date   DATE DEFAULT (CURDATE()),
    _synced        TINYINT DEFAULT 0,
    INDEX idx_student (student_id)
);

-- ── 14. Library books ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS library_books (
    id       INT AUTO_INCREMENT PRIMARY KEY,
    title    VARCHAR(300) NOT NULL,
    author   VARCHAR(200),
    isbn     VARCHAR(20) UNIQUE,
    quantity INT DEFAULT 1
);

-- ── 15. Library issues ────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS library_issues (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    student_id  INT NOT NULL,
    book_id     INT NOT NULL,
    issue_date  DATE DEFAULT (CURDATE()),
    due_date    DATE,
    return_date DATE,
    INDEX idx_student (student_id),
    INDEX idx_book    (book_id)
);

-- ── 16. Exam schedule ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS exam_schedule (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    class_id   INT,
    subject_id INT,
    exam_date  DATE,
    start_time TIME,
    end_time   TIME,
    room       VARCHAR(50),
    INDEX idx_class (class_id)
);

-- ── 17. Notification log ──────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS notification_log (
    id      INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    message TEXT,
    channel VARCHAR(50),
    sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user (user_id)
);

-- ── 18. Chapters ──────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS chapters (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    subject_id  INT NOT NULL,
    name        VARCHAR(200) NOT NULL,
    order_index INT DEFAULT 0,
    INDEX idx_subject (subject_id)
);

-- ── 19. Topics ────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS topics (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    chapter_id INT NOT NULL,
    name       VARCHAR(200) NOT NULL,
    unit_name  VARCHAR(100),
    INDEX idx_chapter (chapter_id)
);

-- ── 20. Content (topic attachments) ──────────────────────────────────────────
CREATE TABLE IF NOT EXISTS content (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    topic_id    INT,
    file_name   VARCHAR(255) NOT NULL,
    file_path   VARCHAR(500) NOT NULL,
    file_type   VARCHAR(50),
    uploader_id INT,
    upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_topic (topic_id)
);

-- ── 21. Content files (cloud storage) ────────────────────────────────────────
CREATE TABLE IF NOT EXISTS content_files (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    subject_id  INT,
    class_id    INT,
    uploader_id INT,
    title       VARCHAR(255) NOT NULL,
    filename    VARCHAR(255) NOT NULL,
    s3_key      VARCHAR(500),
    file_url    VARCHAR(1000),
    filetype    VARCHAR(50),
    filesize_kb FLOAT,
    backend     VARCHAR(50),
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_subject (subject_id),
    INDEX idx_class   (class_id)
);

-- ── 22. Timetable preferences ─────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS timetable_prefs (
    student_id   INT PRIMARY KEY,
    start_hour   INT DEFAULT 17,
    start_minute INT DEFAULT 0,
    period_mins  INT DEFAULT 45,
    break_mins   INT DEFAULT 10
);

-- ── 23. Assignments ───────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS assignments (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    title       VARCHAR(255) NOT NULL,
    description TEXT,
    subject_id  INT,
    class_id    INT,
    teacher_id  INT,
    due_date    DATETIME NOT NULL,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_class (class_id)
);

-- ── 24. Submissions ───────────────────────────────────────────────────────────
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
    _synced       TINYINT DEFAULT 0,
    UNIQUE KEY uq_sub (assignment_id, student_id),
    INDEX idx_student (student_id)
);

-- ── 25. Doubts ────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS doubts (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    student_id  INT NOT NULL,
    subject     VARCHAR(120) NOT NULL DEFAULT 'General',
    question    TEXT NOT NULL,
    priority    ENUM('High','Medium','Low') DEFAULT 'Medium',
    resolved    TINYINT(1) DEFAULT 0,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP NULL,
    _synced     TINYINT DEFAULT 0,
    INDEX idx_student  (student_id),
    INDEX idx_priority (priority),
    INDEX idx_resolved (resolved)
);

-- ── 26. Question papers ───────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS question_papers (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    title       VARCHAR(255) NOT NULL,
    subject     VARCHAR(120) NOT NULL DEFAULT 'General',
    year        YEAR,
    exam_type   VARCHAR(80) DEFAULT 'Board',
    file_path   VARCHAR(500) NOT NULL,
    uploaded_by INT,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_subject (subject),
    INDEX idx_year    (year)
);

-- ── 27. Home teachers ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS home_teachers (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    class_id      INT NOT NULL,
    teacher_id    INT NOT NULL,
    assigned_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_home (class_id, teacher_id),
    INDEX idx_teacher (teacher_id)
);

-- ── 28. Audit trail (grade integrity ledger) ──────────────────────────────────
CREATE TABLE IF NOT EXISTS audit_trail (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    score_id   INT,
    student_id INT NOT NULL,
    subject    VARCHAR(100) NOT NULL,
    score      FLOAT NOT NULL,
    grade_hash CHAR(64) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_score_id (score_id),
    INDEX idx_student  (student_id)
);

-- ── 29. Audit logs (generic action log) ───────────────────────────────────────
CREATE TABLE IF NOT EXISTS audit_logs (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT,
    action      VARCHAR(200) NOT NULL,
    target_type VARCHAR(80),
    target_id   INT,
    description TEXT,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user (user_id)
);

-- ── 30. Admin activity log ────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS admin_activity_log (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    admin_id   INT NOT NULL,
    branch_id  INT,
    action     VARCHAR(120) NOT NULL,
    detail     TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_admin  (admin_id),
    INDEX idx_branch (branch_id)
);

-- ── 31. Vault / Resource files ────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS vault_resources (
    resource_id   INT AUTO_INCREMENT PRIMARY KEY,
    subject_id    INT,
    class_id      INT,
    uploader_id   INT,
    title         VARCHAR(255) NOT NULL,
    filename      VARCHAR(255) NOT NULL,
    s3_key        VARCHAR(500),
    file_url      VARCHAR(1000),
    resource_type VARCHAR(80),
    file_path     VARCHAR(500),
    filesize_kb   FLOAT,
    backend       VARCHAR(50) DEFAULT 'local',
    uploaded_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_subject (subject_id),
    INDEX idx_class   (class_id)
);

-- ── 32. Memory / spaced-repetition items ─────────────────────────────────────
CREATE TABLE IF NOT EXISTS memory_items (
    id               INT AUTO_INCREMENT PRIMARY KEY,
    student_id       INT NOT NULL,
    resource_id      INT NOT NULL,
    topic_label      VARCHAR(255) NOT NULL,
    first_studied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_reviewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    next_review_date DATE NOT NULL,
    review_count     INT DEFAULT 0,
    retention_pct    FLOAT DEFAULT 100.0,
    UNIQUE KEY uq_mem (student_id, resource_id),
    INDEX idx_student (student_id),
    INDEX idx_review  (next_review_date)
);

-- ── 33. Login fingerprints (zero-trust / device tracking) ────────────────────
CREATE TABLE IF NOT EXISTS login_fingerprints (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT NOT NULL,
    device_hash VARCHAR(64) NOT NULL,
    ip_address  VARCHAR(45),
    hostname    VARCHAR(255),
    first_seen  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_seen   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    login_count INT DEFAULT 1,
    UNIQUE KEY uq_fp (user_id, device_hash),
    INDEX idx_user (user_id)
);

-- ── 34. Security events ledger ────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS security_events (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT,
    event_type VARCHAR(80) NOT NULL,
    severity   ENUM('info','low','medium','high','critical') DEFAULT 'info',
    detail     TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved   TINYINT DEFAULT 0,
    INDEX idx_user     (user_id),
    INDEX idx_severity (severity),
    INDEX idx_resolved (resolved)
);

-- ── 35. Gamification ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS student_gamification (
    student_id  INT PRIMARY KEY,
    xp          INT DEFAULT 0,
    level       INT DEFAULT 1,
    badges      JSON,
    streak_days INT DEFAULT 0,
    last_active DATE
);

CREATE TABLE IF NOT EXISTS gamification_log (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    student_id  INT NOT NULL,
    event_type  VARCHAR(80) NOT NULL,
    xp_earned   INT DEFAULT 0,
    description TEXT,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_student (student_id)
);

-- ── 36. Encrypted contacts (guardian PII) ────────────────────────────────────
CREATE TABLE IF NOT EXISTS encrypted_contacts (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL UNIQUE,
    payload    TEXT NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- ── 37. Mistake log (student self-reflection) ─────────────────────────────────
CREATE TABLE IF NOT EXISTS mistake_log (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    student_id  INT NOT NULL,
    subject     VARCHAR(120) NOT NULL,
    topic       VARCHAR(200),
    description TEXT NOT NULL,
    severity    ENUM('low','medium','high') DEFAULT 'medium',
    resolved    TINYINT DEFAULT 0,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP NULL,
    INDEX idx_student (student_id)
);

-- ── Performance indexes ────────────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_scores_student   ON scores(student_id);
CREATE INDEX IF NOT EXISTS idx_attend_student   ON attendance(student_id);
CREATE INDEX IF NOT EXISTS idx_doubts_student   ON doubts(student_id);
CREATE INDEX IF NOT EXISTS idx_submissions_stu  ON submissions(student_id);

SET foreign_key_checks = 1;
