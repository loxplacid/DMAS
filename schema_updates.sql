-- ============================================================
-- SDMAS Multi-Branch Schema Updates
-- Run once against project_db. Safe to re-run.
-- ============================================================

-- 1. Branches table
CREATE TABLE IF NOT EXISTS branches (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    name       VARCHAR(100) NOT NULL,
    code       VARCHAR(20)  NOT NULL UNIQUE,
    status     ENUM('active','inactive') DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Seed default branch so existing data keeps working
INSERT IGNORE INTO branches (id, name, code, status)
VALUES (1, 'Main Campus', 'MAIN', 'active');

-- 3. Widen role ENUM on users to include super_admin and parent
-- (MySQL requires full ENUM redefinition)
ALTER TABLE users
    MODIFY COLUMN role ENUM('super_admin','admin','teacher','student','parent')
    NOT NULL DEFAULT 'student';

-- 4. Add branch_id to users (nullable; existing rows default to branch 1)
ALTER TABLE users
    ADD COLUMN IF NOT EXISTS branch_id INT DEFAULT 1;

-- 5. Add branch_id to core tables
ALTER TABLE students ADD COLUMN IF NOT EXISTS branch_id INT DEFAULT 1;
ALTER TABLE teachers ADD COLUMN IF NOT EXISTS branch_id INT DEFAULT 1;
ALTER TABLE classes  ADD COLUMN IF NOT EXISTS branch_id INT DEFAULT 1;

-- 6. Backfill branch_id = 1 for all existing rows
UPDATE users    SET branch_id = 1 WHERE branch_id IS NULL;
UPDATE students SET branch_id = 1 WHERE branch_id IS NULL;
UPDATE teachers SET branch_id = 1 WHERE branch_id IS NULL;
UPDATE classes  SET branch_id = 1 WHERE branch_id IS NULL;

-- 7. Admin activity log (Super Admin audit trail)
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

-- 8. Seed a Super Admin user (password: superadmin123)
-- bcrypt hash generated for 'superadmin123'
-- Replace password_hash below if you want a different password;
-- the app will also auto-seed this on first run via Python.
INSERT IGNORE INTO users (username, password_hash, role, branch_id)
VALUES ('Super Admin Global', '$2b$12$placeholder_run_python_seed', 'super_admin', NULL);
