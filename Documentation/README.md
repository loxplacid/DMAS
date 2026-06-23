# SDMAS — School Data Management and Analytics System
### Enhanced Enterprise Edition · v1.0.0

A production-ready, offline-first school management platform with multi-tenant
branch support, AI recommendations, a REST mobile API, tamper-evident grade
ledgers, and AES-256-GCM field encryption.

---

## System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| Python | **3.10** | 3.11 or 3.12 |
| MySQL | 5.7 | 8.0+ |
| RAM | 512 MB | 2 GB |
| OS | Windows 10 / Ubuntu 20.04 | Windows 11 / Ubuntu 22.04 |

> **Python 3.13 note** — Tkinter in CPython 3.13 ships with a regression that
> causes `_tkinter.TclError: out of stack space` on deeply nested grid layouts.
> The application patches this at startup by pre-allocating the Tcl stack depth
> via `tk.call('set', 'tcl_precision', 17)` before the first widget is drawn.
> If you encounter this error outside the patched path, downgrade to Python 3.11.

### Python Dependencies

All listed in `requirements.txt`. Key packages:

| Package | Purpose |
|---------|---------|
| `customtkinter==5.2.2` | Modern dark-themed UI widgets |
| `mysql-connector-python==9.4.0` | Primary database driver |
| `bcrypt==4.1.2` | Password hashing |
| `cryptography` | AES-256-GCM field encryption |
| `flask==3.0.0` + `flask-jwt-extended` | REST mobile API |
| `scikit-learn==1.3.2` | AI performance prediction |
| `matplotlib==3.10.6` | In-app charts |
| `reportlab==4.4.4` | PDF report generation |
| `boto3==1.34.0` | AWS S3 content storage |
| `python-dotenv==1.0.0` | Environment variable loading |

---

## 3-Minute Deployment Guide

### Step 1 — Clone

```bash
git clone <repository-url>
cd "project final re"
```

### Step 2 — Install dependencies

```bash
pip install -r requirements.txt
```

### Step 3 — Configure environment

```bash
# Copy the template
cp .env.example .env
```

Open `.env` and fill in at minimum:

```env
# MySQL connection
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=project_db

# Required — generate with: python -c "import secrets; print(secrets.token_hex(32))"
JWT_SECRET_KEY=<32-char-hex>

# Required for contact encryption
SDMAS_FIELD_KEY=<32-char-hex>

# Seed credentials (used only on first run when the DB is empty)
SEED_ADMIN_USER=Super Admin
SEED_ADMIN_PASS=password
SEED_TEACHER_USER=Mr. David Lee
SEED_TEACHER_PASS=pass_t001
SEED_TEACHER_EMAIL=david.lee@school.edu
SEED_STUDENT_USER=Alice Smith
SEED_STUDENT_PASS=C10-001
SEED_STUDENT_ROLL=C10-001
SEED_SUPERADMIN_USER=Super Admin Global
SEED_SUPERADMIN_PASS=<strong-password>
SEED_PARENT_USER=parent_demo
SEED_PARENT_PASS=password
```

### Step 4 — Initialize the database

```bash
# Create the database
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS project_db CHARACTER SET utf8mb4"

# Apply the full schema (37 tables)
mysql -u root -p project_db < database.sql
```

### Step 5 — Run migrations and seed demo data

```bash
python -c "
from dotenv import load_dotenv; load_dotenv()
from core.data_manager import seed_default_data, seed_super_admin
from core.sqlite_schema import run_pending_migrations
import sqlite3, os
db = os.path.join('backups', 'sdmas_local.db')
os.makedirs('backups', exist_ok=True)
conn = sqlite3.connect(db)
run_pending_migrations(conn)
conn.close()
seed_default_data()
seed_super_admin()
print('Done.')
"
```

### Step 6 — Launch the application

```bash
python bootstrap.py
```

### Step 7 — Start the mobile API (optional)

```bash
python services/mobile_api.py
# Binds to 0.0.0.0:5000 (auto-increments port if 5000 is busy)
# Output: [SDMAS] Mobile API • LAN: http://192.168.x.x:5000
```

---

## Default Demo Credentials

| Role | Username | Password |
|------|----------|----------|
| Admin | `Super Admin` | set via `SEED_ADMIN_PASS` |
| Teacher | `Mr. David Lee` | set via `SEED_TEACHER_PASS` |
| Student | `Alice Smith` | set via `SEED_STUDENT_PASS` |
| Parent | `parent_demo` | set via `SEED_PARENT_PASS` |
| Super Admin | `Super Admin Global` | set via `SEED_SUPERADMIN_PASS` |

> All seed credentials are read exclusively from `.env`. The application will
> never start if `JWT_SECRET_KEY` or `SDMAS_FIELD_KEY` are absent or fewer than
> 32 characters — this is an intentional hard guard, not an oversight.

---

## Cloud Database (Optional)

To use AWS RDS instead of a local MySQL server, set these in `.env`:

```env
DB_HOST=your-instance.region.rds.amazonaws.com
DB_USER=admin
DB_PASSWORD=your_rds_password
DB_NAME=project_db
```

The connection pool (`core/config.py`) automatically uses these values. If the
RDS instance is unreachable, the app falls back to the local SQLite database
and re-syncs when connectivity resumes.

---

## Building the Desktop Executable

```bash
# 1. Build with PyInstaller (onedir mode)
pyinstaller SDMAS.spec

# 2. Package into a delivery ZIP
python build_zip.py
# Output: SDMAS_Deployment.zip
```

To produce a Windows installer:
```bash
iscc installer\SDMAS_Setup.iss
# Output: installer\SDMAS_Setup.exe
```

---

## Project Structure

```
project final re/
├── bootstrap.py          Entry point (PyInstaller target)
├── main.py               App shell — instantiates the Tk root
├── database.sql          Production MySQL schema (37 tables)
├── SDMAS.spec            PyInstaller build spec
├── core/
│   ├── config.py         DB_CONFIG + connection pool
│   ├── data_manager.py   All DB read/write functions
│   ├── sqlite_schema.py  SQLite baseline schema + 8 migrations
│   ├── state_manager.py  Reactive pub-sub store
│   ├── session_manager.py JWT tokens + idle-lock
│   └── sync_engine.py    SQLite→MySQL reconciliation engine
├── security/
│   ├── zero_trust.py     AES-256-GCM field encryption + anomaly detection
│   ├── sentinel.py       Device fingerprinting + security event ledger
│   ├── blockchain_integrity.py  SHA-256 hash-chain grade ledger
│   ├── secure_logger.py  HMAC-chained tamper-evident log handler
│   └── multi_tenant.py   Branch/tenant switching
├── services/
│   ├── mobile_api.py     Flask REST API
│   └── ...               attendance, fee, library, exam, notifications
├── ui/                   All CustomTkinter views
├── utils/                AI engine, gamification, PDF, i18n
├── assets/               Icons, images
│   └── papers/           Uploaded question papers
├── backups/              SQLite fallback DB (auto-created)
├── logs/                 HMAC-chained daily log files
└── plots/                Matplotlib chart exports
```
