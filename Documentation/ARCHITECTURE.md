# SDMAS — System Architecture

## Table of Contents
1. [Entry Lifecycle](#1-entry-lifecycle)
2. [Database Layer](#2-database-layer)
3. [The Offline-First Engine](#3-the-offline-first-engine)
4. [Reactive State Store](#4-reactive-state-store)
5. [Session Management](#5-session-management)
6. [Security Mechanics](#6-security-mechanics)
7. [Multi-Tenant Architecture](#7-multi-tenant-architecture)

---

## 1. Entry Lifecycle

All execution begins at `bootstrap.py`, which is the sole PyInstaller entry
point. It runs before any UI or database code.

### 1.1 Phase 1 — Base Directory Resolution

```python
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)   # dist/SDMAS/
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))  # project root
os.chdir(BASE_DIR)
```

The `frozen` flag distinguishes a packaged `.exe` from a development run.
`os.chdir(BASE_DIR)` ensures every subsequent relative path resolves correctly
regardless of which working directory the user launched from.

### 1.2 Phase 2 — sys.path Surgery

```python
for _sub in ("core", "ui", "services", "security", "utils", ""):
    _p = os.path.join(BASE_DIR, _sub) if _sub else BASE_DIR
    if _p not in sys.path:
        sys.path.insert(0, _p)
```

Subpackage roots are prepended to `sys.path` so that both `from core.config
import ...` and `import config` resolve correctly inside frozen subpackages
where PyInstaller's internal importer may not honour the package hierarchy.

### 1.3 Phase 3 — Directory Scaffolding

```python
_REQUIRED_DIRS = ["logs", "logs/crash_reports", "backups", "plots",
                  "assets", "assets/papers"]
for _d in _REQUIRED_DIRS:
    os.makedirs(os.path.join(BASE_DIR, _d), exist_ok=True)
```

Called with `exist_ok=True` — safe on every boot. These directories are not
bundled in the installer because they receive runtime writes; the Inno Setup
script creates them with `users-full` ACL permissions.

### 1.4 Phase 4 — SQLite Fallback Initialisation

```python
_raw = sqlite3.connect(_SQLITE_PATH)
_is_empty = _raw.execute(
    "SELECT COUNT(*) FROM sqlite_master WHERE type='table'"
).fetchone()[0] == 0

if _is_empty:
    init_sqlite_schema(_raw)       # writes SCHEMA_SQL + all 8 migrations
else:
    _applied = run_pending_migrations(_raw)  # incremental only
```

`init_sqlite_schema` executes the baseline `SCHEMA_SQL` (all tables without
`_synced` columns) then immediately calls `run_pending_migrations` which walks
the `MIGRATIONS` list. Because the `_synced` columns are absent from the
baseline, Migration 1 adds them cleanly. On subsequent boots only migrations
with `version_id > MAX(sys_migrations.version_id)` are executed.

### 1.5 Phase 5 — Secure Log Chain Installation

```python
_handler = install(log_dir=os.path.join(BASE_DIR, "logs"))
_result  = verify_log_integrity(_handler.baseFilename)
```

`install()` attaches an `HMACHandler` (see §6.2) to the root logger. It then
calls `verify_log_integrity` on the current day's log file before the UI loads.
If the chain is broken, a `LOG_TAMPER_DETECTED` security event is written to the
`security_events` table and the admin dashboard surfaces it on next login.

### 1.6 Phase 6 — Handoff to main.py

```python
import main   # executes App() instantiation at module level
```

`main.py` constructs the `customtkinter.CTk` root window, reads the session
from `session_manager`, and renders the appropriate dashboard. No subprocess is
used — the import executes `main`'s module-level code directly in the same
process.

---

## 2. Database Layer

### 2.1 Connection Strategy (`core/config.py` + `core/data_manager.py`)

`get_db_connection()` attempts three paths in order:

```
1. MySQL pool (5 connections, pool_reset_session=True)
   └─ Retried up to 3× with 0.8s delay on PoolError
2. Direct MySQL connect (bypasses pool — used for DDL and use_db=False calls)
   └─ Aborts immediately on ER_ACCESS_DENIED / ER_BAD_DB_ERROR (no retry)
3. SQLite fallback
   └─ Returns _SqliteWrapper — transparent proxy (see §3.1)
```

`db_state.set_mode()` is called at each successful connection so the UI status
bar can display `MYSQL` or `SQLITE (offline)`.

### 2.2 MySQL Schema

`database.sql` defines 37 tables in dependency order:

| Group | Tables |
|-------|--------|
| Multi-tenant | `branches` |
| Auth | `users`, `parent_student_link` |
| Academic core | `classes`, `subjects`, `class_subjects`, `teachers`, `students` |
| Assessment | `exams`, `scores`, `audit_trail` |
| Attendance / Finance | `attendance`, `fee_structure`, `fee_payments` |
| Library | `library_books`, `library_issues` |
| Scheduling | `exam_schedule`, `timetable_prefs` |
| Content | `chapters`, `topics`, `content`, `content_files`, `vault_resources` |
| Assignments | `assignments`, `submissions` |
| Communication | `doubts`, `question_papers`, `notification_log` |
| Admin / Audit | `audit_logs`, `admin_activity_log`, `home_teachers` |
| Security | `login_fingerprints`, `security_events`, `integrity_chain` |
| Gamification | `student_gamification`, `gamification_log` |
| Encryption | `encrypted_contacts` |
| Learning | `memory_items`, `mistake_log` |
| Migrations | `sys_migrations` |

### 2.3 SQLite Migration Ledger

```
sys_migrations(version_id INTEGER PK, label TEXT, applied_at TEXT)
```

`run_pending_migrations(conn)` is idempotent — every statement catches
`"duplicate column"` / `"already exists"` and continues. A failed migration
rolls back its own transaction and halts the sequence to preserve ordering.

---

## 3. The Offline-First Engine

### 3.1 `_SqliteWrapper` — Transparent MySQL Proxy

```python
class _SqliteWrapper:
    def cursor(self, dictionary=False): return self._c.cursor()
    def commit(self):    self._c.commit()
    def rollback(self):  self._c.rollback()
    def is_connected(self): return True
```

The wrapper intercepts the `dictionary=True` kwarg that mysql-connector accepts
but sqlite3 does not. A `row_factory` is set on the underlying connection:

```python
def _sqlite_row_factory(cursor, row):
    return {col[0]: row[idx] for idx, col in enumerate(cursor.description)}
```

This converts every `sqlite3.Row` into a plain `dict`, making all existing
`row['column_name']` accesses work identically regardless of which database is
active — no conditional code in any caller.

> **Limitation:** SQLite does not support `%s` paramstyle — it uses `?`.
> All queries in `data_manager.py` use `%s` (MySQL style). The wrapper does
> NOT translate these; SQLite mode is intended for read-heavy offline use and
> simple writes to the five synced tables only.

### 3.2 The `_synced` Flag Protocol

Tables that support offline writes carry `_synced INTEGER DEFAULT 0`:

| Table | Conflict policy |
|-------|----------------|
| `scores` | `ON DUPLICATE KEY UPDATE` — offline grade wins |
| `attendance` | `ON DUPLICATE KEY UPDATE` — offline mark wins |
| `fee_payments` | `INSERT IGNORE` — duplicate payments not clobbered |
| `submissions` | `ON DUPLICATE KEY UPDATE` — latest status wins |
| `doubts` | `INSERT IGNORE` — first entry wins |

### 3.3 `sync_engine.py` — Reconciliation

`trigger_sync(sqlite_path, on_progress)` spawns a daemon thread guarded by a
`threading.Lock` — calling it twice while a sync is running is a no-op.

The thread follows this algorithm:

```
1. Open dedicated sqlite3 connection (not the app pool)
2. Open dedicated mysql.connector connection (not the app pool)
3. COUNT(*) WHERE _synced=0 across all 5 tables → SyncProgress.total
4. For each table in FK-safe order:
   a. SELECT id, <columns> WHERE _synced=0
   b. For each row:
      - Execute INSERT IGNORE or INSERT … ON DUPLICATE KEY UPDATE
      - If rowcount == 0: SyncProgress.skipped += 1
      - Else:             SyncProgress.synced  += 1
      - Collect id in synced_ids[]
   c. my.commit() — commits the full table batch
   d. UPDATE <table> SET _synced=1 WHERE id IN (synced_ids)
   e. sl.commit() — marks rows as pushed in SQLite
5. Close both connections, set progress.done = True
```

UI widgets subscribe to `SyncProgress.on_update(callback)` to render a live
progress bar during sync.

**FK-safe execution order:**
`scores` → `attendance` → `fee_payments` → `submissions` → `doubts`

`scores` must precede `submissions` because the UI may display both
simultaneously; all five tables reference `students`/`assignments` which are
read-only in offline mode and therefore never need syncing.

---

## 4. Reactive State Store (`core/state_manager.py`)

The singleton `state` object is an Observer/pub-sub store that decouples the
database layer from the UI.

### 4.1 Key Naming Convention

```
student.<id>.assignments
student.<id>.radar
student.<id>.attendance_heatmap
student.<id>.attendance_counts
student.<id>.doubts
student.<id>.avg_submission_speed
db_status
```

Namespaced keys allow bulk invalidation at logout:

```python
state.invalidate_ns(f"student.{student_id}")
# clears every key whose string starts with "student.<id>."
```

### 4.2 TTL Caching

```python
state.set("student.3.scores", data, ttl=300)  # 5-minute cache
```

`get()` returns `None` for expired entries. `dispatch()` bypasses the in-flight
guard for expired keys, triggering a background re-fetch automatically.

### 4.3 Derived State

```python
state.derive(
    "student.3.attendance_pct",
    ["student.3.attendance_counts"],
    lambda counts: round(counts[0] / counts[1] * 100, 1) if counts[1] else 0
)
```

`derive()` registers a pure function. It fires whenever any dependency key
changes, stores the result under the derived key, and notifies that key's
subscribers. Derived state is recomputed synchronously in the notifying thread.

### 4.4 Deduplication

```python
state.dispatch("student.3.assignments", fetch_fn, tk_root=root, ttl=120)
```

If `"student.3.assignments"` is already in `_inflight`, the call returns
immediately. `fetch_fn` runs in a daemon thread; on completion `set()` is
called which removes the key from `_inflight` and notifies all subscribers.
If `tk_root` is provided, callbacks are scheduled via `root.after(0, ...)` to
ensure they execute on the Tk main thread.

---

## 5. Session Management (`core/session_manager.py`)

### 5.1 Token Format

The desktop app uses a simplified JWT-style token (no external library):

```
base64url(json(payload)) . HMAC-SHA256(secret, base64url(payload))
```

Payload fields: `uid`, `role`, `branch_id`, `exp` (Unix timestamp).

`_SECRET` is derived from `JWT_SECRET_KEY` in `.env`. The key is validated at
module import time — a `RuntimeError` is raised immediately if it is absent or
shorter than 32 characters, preventing startup with an insecure configuration.

### 5.2 Permission Matrix

```python
_PERMISSIONS = {
    "manage_branches":   ["super_admin"],
    "manage_admins":     ["super_admin"],
    "promote_teacher":   ["super_admin", "admin"],
    "manage_students":   ["super_admin", "admin"],
    "view_branch":       ["super_admin", "admin", "teacher"],
    "enter_scores":      ["admin", "teacher"],
    "view_own_data":     ["student", "parent"],
}
```

`has_permission(user_dict, action)` is the single gate used throughout the UI
and API layers. Adding a new permission requires only a new key in this dict.

### 5.3 Idle Lock

`IdleLockManager(on_lock, timeout=1800)` spawns a daemon thread that polls
every 10 seconds. After 30 minutes of inactivity (no call to `reset()`) it
fires `on_lock()`. The UI hooks `reset()` to every `<Motion>` and `<KeyPress>`
binding on the root window.

---

## 6. Security Mechanics

### 6.1 Field Encryption (`security/zero_trust.py`)

**Key derivation:**

```python
key = hashlib.sha256(os.getenv("SDMAS_FIELD_KEY").encode()).digest()
# → 32-byte AES-256 key
```

`SDMAS_FIELD_KEY` is the raw hex string from `.env`. It is SHA-256 hashed to
produce a stable 32-byte key. If the variable is absent, `_get_field_key()`
raises `RuntimeError` immediately — no silent fallback to a weak default.

**Encryption envelope:**

```python
nonce        = os.urandom(12)               # 96-bit random nonce (GCM standard)
ct_with_tag  = AESGCM(key).encrypt(nonce, plaintext.encode(), None)
ct, tag      = ct_with_tag[:-16], ct_with_tag[-16:]
envelope = {"n": b64(nonce), "c": b64(ct), "t": b64(tag), "v": 1}
stored = "ENC:" + b64(json(envelope))
```

The `"ENC:"` prefix allows `decrypt_field()` and `is_encrypted()` to detect
whether a value has been encrypted, enabling safe re-encryption on update.

**Storage:** The `encrypted_contacts` table stores one row per student with
`guardian_enc`, `phone_enc`, and `email_enc` columns. The raw PII never appears
in any other table or log file.

**Score anomaly detection** runs before any `INSERT`/`UPDATE` on the `scores`
table. It applies three rules in order:

1. `score > max_score` → severity HIGH, blocked
2. `score < 0` → severity HIGH, blocked
3. Z-score against student's own history (requires ≥ 3 prior scores):
   - `|z| > 3.5` → severity HIGH, warning shown
   - `|z| > 2.5` → severity LOW, warning shown

### 6.2 HMAC-Chained Log Files (`security/secure_logger.py`)

Every log line is signed:

```
<formatted message> |HMAC:<hex>
```

where `hex = HMAC-SHA256(secret, prev_hmac + message)`.

The chain is seeded by a `.hmac_seed` companion file created on first write:

```python
seed = HMAC-SHA256(secret, logfile_name)   # stable across reboots
```

`verify_log_integrity(path)` re-walks every signed line and recomputes the
expected HMAC from the previous entry's signature. A mismatch at line N means
either line N was edited or a line was deleted between N-1 and N.

The verifier returns a `VerifyResult` dataclass consumed by `bootstrap.py` in
Phase 5. If `ok=False`, a `LOG_TAMPER_DETECTED` security event is written with
the exact line number and content of the first broken entry.

### 6.3 Grade Integrity Hash Chain (`security/blockchain_integrity.py`)

Two-layer protection for grade data:

**Layer 1 — Row-level audit trail** (`data_manager.py`):

```python
hash = SHA-256(f"{student_id}|{score}|{subject.lower()}")
```

Written to `audit_trail` on every `INSERT`/`UPDATE` to `scores`.
`verify_integrity()` recomputes all hashes and returns a list of violations for
any row where the live score no longer matches its sealed hash.

**Layer 2 — Blockchain seal** (`blockchain_integrity.py`):

```python
data_hash  = SHA-256(json(SELECT * FROM scores ORDER BY student_id, exam_id))
block_hash = SHA-256(f"{index}{timestamp}{data_hash}{prev_hash}")
```

Each block commits the hash of the entire `scores` table plus the hash of the
previous block. `verify_chain()` performs two checks:

1. **Internal chain integrity** — each block's `prev_hash` matches
   `chain[i-1].block_hash`, and each `block_hash` matches the recomputation
   of its own fields.
2. **Live data check** — recomputes `data_hash` from the current `scores` table
   and compares it to the latest sealed block. A mismatch means data was
   modified after the last seal without creating a new block.

Admins call `seal_grades()` after each exam cycle to create a new block.

### 6.4 Device Fingerprinting (`security/sentinel.py`)

On every successful login, `record_login(user_id)` computes:

```python
device_hash = SHA-256(f"{uuid.getnode()}:{socket.gethostname()}")[:32]
```

`uuid.getnode()` returns the MAC address as a 48-bit integer — stable across
reboots on the same machine. The hash is stored in `login_fingerprints` with
`UNIQUE KEY uq_user_device (user_id, device_hash)`.

If the computed hash has no existing row for that `user_id`:

1. `new_device = True`
2. A `NEW_DEVICE_LOGIN` row is inserted into `security_events` with severity
   `"warning"`, including the device hash prefix, IP, hostname, and timestamp.
3. A warning dialog is shown to the user comparing the previous hostname to the
   current one.

Bulk export attempts exceeding 50 rows are intercepted by
`check_bulk_export_allowed()`, logged as `BULK_EXPORT_ATTEMPT`, and blocked
pending admin MFA override.

---

## 7. Multi-Tenant Architecture (`security/multi_tenant.py`)

SDMAS supports multiple school branches, each with its own MySQL database.

### 7.1 Tenant Registry

Branch configurations are stored in `.sdmas_tenants.json` in the working
directory — not in MySQL — so the Super Admin can manage tenants even when a
branch DB is unreachable.

```json
{
  "tenants": [
    {
      "id": "a1b2c3d4",
      "name": "North Campus",
      "branch_code": "NORT",
      "db_host": "192.168.1.50",
      "db_name": "sdmas_north"
    }
  ]
}
```

### 7.2 Runtime Tenant Switching

`switch_tenant(tenant_id)` mutates `core.config.DB_CONFIG` at runtime:

```python
config.DB_CONFIG["host"]     = tenant["db_host"]
config.DB_CONFIG["database"] = tenant["db_name"]
```

Because `get_db_connection()` reads from `DB_CONFIG` on every call and the
pool is reset via `reset_pool()`, all subsequent queries are transparently
routed to the selected branch's database with no application restart required.

### 7.3 Tenant Database Bootstrapping

`initialize_tenant_db(tenant_id)` connects directly to the branch server,
creates the database if absent, and executes `database.sql` statement-by-
statement. New branch databases are production-ready within seconds.
