# SDMAS — Developer Handoff Guide

## Table of Contents
1. [Adding a New Navigation Page](#1-adding-a-new-navigation-page)
2. [Adding a New Data Stream to the State Store](#2-adding-a-new-data-stream-to-the-state-store)
3. [REST API Reference](#3-rest-api-reference)
4. [Extending the Database Schema](#4-extending-the-database-schema)
5. [Adding a New Security Event Type](#5-adding-a-new-security-event-type)
6. [Environment Variables Reference](#6-environment-variables-reference)

---

## 1. Adding a New Navigation Page

All dashboard views use a page-cache pattern. The sidebar registers named pages
and the view manager instantiates them lazily on first navigation, then keeps
the frame alive in `_page_cache` so subsequent visits do not re-query the DB.

### Step 1 — Create the view class

Create `ui/views/student/my_new_page.py` (or the appropriate role subfolder):

```python
import customtkinter as ctk
from core.state_manager import state

class MyNewPage(ctk.CTkFrame):
    def __init__(self, parent, user_id: int, **kwargs):
        super().__init__(parent, **kwargs)
        self._user_id = user_id
        self._build()
        # Subscribe to a state key so the UI updates when data changes
        state.subscribe(f"student.{user_id}.my_data", self._on_data)

    def _build(self):
        self._label = ctk.CTkLabel(self, text="Loading…")
        self._label.pack(padx=20, pady=20)
        # Trigger an async fetch — UI is non-blocking
        state.dispatch(
            f"student.{self._user_id}.my_data",
            lambda: self._fetch(),
            tk_root=self.winfo_toplevel(),
            ttl=300,  # cache for 5 minutes
        )

    def _fetch(self) -> list:
        from core.data_manager import get_db_connection
        conn = get_db_connection()
        if not conn:
            return []
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM my_table WHERE student_id = %s",
                    (self._user_id,))
        rows = cur.fetchall()
        cur.close(); conn.close()
        return rows

    def _on_data(self, rows: list):
        # Called on the Tk main thread via after(0, ...)
        self._label.configure(text=f"{len(rows)} items found")

    def destroy(self):
        state.unsubscribe(f"student.{self._user_id}.my_data", self._on_data)
        super().destroy()
```

Always call `state.unsubscribe` in `destroy()` to prevent memory leaks when
the page is evicted from the cache.

### Step 2 — Register in the view manager

Open `ui/view_manager.py` and add to the page registry dict:

```python
from ui.views.student.my_new_page import MyNewPage

_PAGE_REGISTRY = {
    # ... existing entries ...
    "my_new_page": MyNewPage,
}
```

### Step 3 — Add a sidebar button

In the relevant dashboard file (e.g., `student_dashboard.py`), add a button
entry in the sidebar configuration list:

```python
{"label": "My New Page", "key": "my_new_page", "icon": "📋"}
```

The sidebar iterates this list and calls `view_manager.show("my_new_page")`
on click. The view manager checks `_page_cache` first:

```python
def show(self, key: str):
    if key not in self._page_cache:
        cls = _PAGE_REGISTRY[key]
        self._page_cache[key] = cls(self._container, user_id=self._user_id)
    self._page_cache[key].tkraise()
```

That is the complete integration — no other files need modification.

---

## 2. Adding a New Data Stream to the State Store

The reactive store (`core/state_manager.py`) uses namespaced string keys. A
"data stream" is simply a key that a background fetch populates and one or more
UI widgets subscribe to.

### Pattern — non-derived stream

```python
# In any module that needs to trigger a refresh:
from core.state_manager import state

def load_fee_summary(student_id: int, tk_root):
    state.dispatch(
        f"student.{student_id}.fee_summary",
        fetch_fn=lambda: _query_fee_summary(student_id),
        tk_root=tk_root,
        ttl=600,   # cache 10 minutes
    )
```

Any widget that called `state.subscribe(f"student.{id}.fee_summary", cb)`
will have `cb(data)` called on the Tk thread when the fetch completes.

### Pattern — derived stream

Derived streams recompute automatically whenever a dependency changes:

```python
# Register once at dashboard init:
state.derive(
    f"student.{sid}.grade_letter",
    deps=[f"student.{sid}.scores"],
    fn=lambda scores: _compute_grade_letter(scores),
)
```

`fn` is called with the current value of each dep in order. The result is
stored under the derived key and pushed to its subscribers. Derived state is
always synchronous and should be a pure function (no I/O, no side effects).

### Invalidating on logout

The view manager calls this at logout to prevent stale data appearing for the
next user:

```python
state.invalidate_ns(f"student.{student_id}")
# Clears: student.<id>.scores, student.<id>.assignments, etc.
```

---

## 3. REST API Reference

The mobile API is served by `services/mobile_api.py` using Flask + Flask-JWT-
Extended. It auto-discovers a free port starting at 5000 and binds to
`0.0.0.0` for LAN access.

**Base URL:** `http://<server-ip>:<port>/api`

**All endpoints except `/api/login` require:**
```
Authorization: Bearer <JWT_ACCESS_TOKEN>
```

Tokens expire after **24 hours**. Re-authenticate to get a new token.

---

### POST `/api/login`

Authenticate a user and receive a JWT token.

**Request:**
```json
{
  "username": "Alice Smith",
  "password": "C10-001"
}
```

**Response 200:**
```json
{
  "token": "eyJ0eXAiOiJKV1Qi...",
  "role": "student",
  "user_id": 3
}
```

**Response 401:**
```json
{ "error": "Invalid credentials" }
```

---

### GET `/api/student/<student_id>`

Fetch full profile for a student.

**Path parameter:** `student_id` — integer primary key from the `students` table.

**Response 200:**
```json
{
  "id": 3,
  "user_id": 4,
  "name": "Alice Smith",
  "roll_no": "C10-001",
  "class_id": 1,
  "class_name": "Class 10",
  "branch_id": 1
}
```

**Response 404:** Empty body — student not found.

---

### GET `/api/student/<student_id>/scores`

Fetch all exam scores for a student, newest first.

**Response 200:**
```json
[
  {
    "id": 12,
    "score": 87.0,
    "max_score": 100.0,
    "exam_name": "Mid-Term 1",
    "exam_date": "2026-03-15",
    "subject_name": "Mathematics"
  }
]
```

Returns an empty array `[]` if no scores exist.

---

### GET `/api/classes`

List all classes.

**Response 200:**
```json
[
  { "id": 1, "name": "Class 10" },
  { "id": 2, "name": "Class 11" },
  { "id": 3, "name": "Class 12" }
]
```

---

### POST `/api/attendance`

Mark attendance for a student on a given date.

**Request:**
```json
{
  "student_id": 3,
  "date": "2026-06-22",
  "status": "present"
}
```

`status` must be one of: `present`, `absent`, `late`.

**Response 200:**
```json
{ "success": true }
```

**Response 200 (failure):**
```json
{ "success": false }
```

---

### POST `/api/notifications`

Send a push / email / SMS notification to a user.

**Request:**
```json
{
  "user_id": 4,
  "title": "Exam Tomorrow",
  "message": "Mathematics exam at 9:00 AM in Hall A."
}
```

**Response 200:**
```json
{ "success": true }
```

Notification delivery is non-blocking. The endpoint returns `200` once the
notification is queued, regardless of delivery success. Check
`notification_log` for delivery status.

---

### Error Responses

| HTTP Code | Meaning |
|-----------|---------|
| 401 | Missing or invalid `Authorization` header |
| 422 | JWT token expired or malformed |
| 404 | Requested resource not found |
| 500 | Unhandled server error (check server logs) |

---

### Running the API

```bash
# Development (auto-reload)
DEBUG_MODE=True python services/mobile_api.py

# Production (behind a reverse proxy)
gunicorn -w 4 -b 0.0.0.0:5000 "services.mobile_api:app"
```

For LAN deployment, ensure port 5000 (or the auto-selected port) is open in
the server's firewall.

---

## 4. Extending the Database Schema

### MySQL

Add the new table to `database.sql` using `CREATE TABLE IF NOT EXISTS`, then
add a corresponding `CREATE TABLE IF NOT EXISTS` in the SQLite schema if the
table needs offline support.

### SQLite migrations

Append a new tuple to the `MIGRATIONS` list in `core/sqlite_schema.py`:

```python
MIGRATIONS: list[tuple[int, str, str]] = [
    # ... existing entries (never edit these) ...
    (
        9,
        "add parent_messages table",
        """
        CREATE TABLE IF NOT EXISTS parent_messages (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            parent_id   INTEGER NOT NULL,
            teacher_id  INTEGER NOT NULL,
            message     TEXT NOT NULL,
            sent_at     TEXT DEFAULT (datetime('now')),
            read        INTEGER DEFAULT 0
        );
        """,
    ),
]
```

Rules:
- `version_id` must be higher than the current maximum.
- Never edit or delete an existing entry.
- Use SQLite syntax (`INTEGER`, `TEXT`, `REAL`, not `INT AUTO_INCREMENT`).

The migration runs automatically on next `bootstrap.py` startup.

---

## 5. Adding a New Security Event Type

Security events are free-form strings stored in `security_events.event_type`.
To add a new one, simply call the existing logger:

```python
from security.sentinel import log_security_event

log_security_event(
    user_id=current_user_id,
    event_type="SUSPICIOUS_SCORE_EDIT",
    severity="warning",          # "info" | "warning" | "critical"
    detail=f"Student {sid} score changed from {old} to {new} by {editor}",
)
```

The admin security panel queries `security_events WHERE resolved=0` and
displays all unresolved events regardless of `event_type`. No registration or
enum change is needed.

To programmatically resolve an event:

```python
from security.sentinel import resolve_event
resolve_event(event_id)
```

---

## 6. Environment Variables Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `DB_HOST` | Yes | MySQL host (`localhost` or RDS endpoint) |
| `DB_USER` | Yes | MySQL username |
| `DB_PASSWORD` | Yes | MySQL password |
| `DB_NAME` | Yes | Database name (`project_db`) |
| `JWT_SECRET_KEY` | **Yes** | ≥32-char secret for session tokens. App refuses to start without it. |
| `SDMAS_FIELD_KEY` | **Yes** | ≥32-char secret for AES-256-GCM field encryption. App refuses to start without it. |
| `SMTP_SERVER` | No | SMTP host for email notifications |
| `SMTP_PORT` | No | SMTP port (default `587`) |
| `SMTP_USER` | No | SMTP username / email address |
| `SMTP_PASS` | No | SMTP app password |
| `TWILIO_SID` | No | Twilio Account SID for SMS |
| `TWILIO_TOKEN` | No | Twilio Auth Token |
| `TWILIO_PHONE` | No | Twilio source phone number (E.164 format) |
| `FIREBASE_CREDENTIALS_PATH` | No | Path to Firebase service account JSON |
| `AWS_S3_BUCKET` | No | S3 bucket name for content file storage |
| `AWS_ACCESS_KEY_ID` | No | AWS IAM access key |
| `AWS_SECRET_ACCESS_KEY` | No | AWS IAM secret key |
| `AWS_REGION` | No | AWS region (default `ap-south-1`) |
| `AWS_S3_PREFIX` | No | S3 key prefix (default `sdmas/content/`) |
| `RAZORPAY_KEY_ID` | No | Razorpay key for fee collection |
| `RAZORPAY_KEY_SECRET` | No | Razorpay secret |
| `DEBUG_MODE` | No | `True` enables Flask debug mode (never in production) |
| `LOG_LEVEL` | No | `DEBUG` / `INFO` / `WARNING` / `ERROR` (default `INFO`) |
| `DEFAULT_LANGUAGE` | No | `en` / `hi` / `es` (default `en`) |
| `LOG_HMAC_SECRET` | No | Override the HMAC secret for log signing (auto-derived if absent) |
| `SEED_ADMIN_USER` | No | Username for seeded admin account (default `Super Admin`) |
| `SEED_ADMIN_PASS` | No | Password for seeded admin account |
| `SEED_TEACHER_USER` | No | Username for seeded teacher (default `Mr. David Lee`) |
| `SEED_TEACHER_PASS` | No | Password for seeded teacher |
| `SEED_STUDENT_USER` | No | Username for seeded student (default `Alice Smith`) |
| `SEED_STUDENT_PASS` | No | Password for seeded student |
| `SEED_STUDENT_ROLL` | No | Roll number for seeded student (default `C10-001`) |
| `SEED_SUPERADMIN_USER` | No | Username for Super Admin (default `Super Admin Global`) |
| `SEED_SUPERADMIN_PASS` | No | Password for Super Admin — skips seed if empty |
| `SEED_PARENT_USER` | No | Username for demo parent (default `parent_demo`) |
| `SEED_PARENT_PASS` | No | Password for demo parent |

> **Security note:** `JWT_SECRET_KEY` and `SDMAS_FIELD_KEY` are validated at
> import time in `session_manager.py` and `zero_trust.py` respectively. A
> `RuntimeError` is raised immediately if either is absent or shorter than 32
> characters. This prevents production deployments with weak secrets.
