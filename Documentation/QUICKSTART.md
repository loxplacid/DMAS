# SDMAS — Quick Start Guide

**School Data Management and Analytics System**  
Version 1.0 · Enterprise Edition

---

## What's in this package

```
SDMAS_Deployment/
├── SDMAS.exe                   Main application (double-click to launch)
├── .env.example                Credentials template
└── Documentation/
    ├── QUICKSTART.md           ← you are here
    ├── ARCHITECTURE.md         Technical system reference
    └── API_REFERENCE.md        REST API endpoint reference
```

---

## Minimum Requirements

| Item | Requirement |
|------|-------------|
| OS | Windows 10 / 11 (64-bit) |
| RAM | 4 GB (8 GB recommended) |
| Disk | 500 MB free space |
| Display | 1280 × 720 minimum |
| MySQL | 5.7+ or 8.0+ *(optional — app works offline without it)* |

No Python installation required. The `.exe` is fully self-contained.

---

## First Launch (No MySQL — Offline Mode)

1. Double-click **`SDMAS.exe`**
2. The app creates `logs/`, `backups/`, and `plots/` folders automatically
3. A local SQLite database is initialised in `backups/sdmas_local.db`
4. An amber status bar appears at the bottom: **"⚠️ Running in Local Offline Mode"**
5. Log in with the default admin credentials below

All features work in offline mode. Data is saved locally.

---

## First Launch (With MySQL)

### Step 1 — Create the database
```sql
CREATE DATABASE project_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### Step 2 — Configure credentials
```bash
# Copy the template
copy .env.example .env

# Open .env in any text editor and set:
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=project_db
```

### Step 3 — Launch
Double-click **`SDMAS.exe`**. The app initialises the schema and seeds default data automatically on first run.

---

## Default Login Credentials

> ⚠️ **Change all passwords after your first login.**

| Role | Username | Password |
|------|----------|----------|
| Super Admin | `Super Admin` | `password` |
| Teacher | `Mr. David Lee` | `pass_t001` |
| Student | `Alice Smith` | `C10-001` |

Use the **Quick Login chips** on the login screen to auto-fill any of these.

---

## Role Overview

### Super Admin
- Manage all branches, admins, and system-wide data
- View global analytics dashboard (students, revenue, attendance)
- Access Sentinel security panel and encryption status
- Reset any user password

### Admin
- Manage students, teachers, classes, subjects
- Mark attendance, collect fees, manage library
- View AI insights and at-risk student reports
- Export and backup database

### Teacher
- View assigned classes and subject scores
- Enter and manage student scores
- Mark attendance for assigned classes
- Generate class performance reports

### Student
- View personal report card and score history
- Generate personalised timetable
- Access content library and assignments
- Track attendance and success score

---

## Starting the Mobile API (Optional)

The REST API is a separate process — it does not start with the main `.exe`.

```bash
# From the SDMAS folder
python services/mobile_api.py

# API will be available at:
http://localhost:5000/api
```

See `Documentation/API_REFERENCE.md` for all endpoints and authentication details.

---

## Configuring Cloud Credentials (Optional)

Open `.env` (copy from `.env.example`) and fill in the relevant section:

### AWS RDS (Cloud MySQL)
```env
AWS_RDS_HOST=your-instance.region.rds.amazonaws.com
AWS_RDS_USER=admin
AWS_RDS_PASSWORD=your_password
AWS_RDS_DATABASE=project_db
```

### Email Notifications (Gmail)
```env
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASS=your_16_char_app_password
```
> Gmail requires a 16-character **App Password** (not your account password).  
> Enable it at: myaccount.google.com → Security → 2-Step Verification → App passwords

### SMS Notifications (Twilio)
```env
TWILIO_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_TOKEN=your_auth_token
TWILIO_PHONE=+1234567890
```

---

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl + K` | Open command palette |
| `Ctrl + Space` | Open Omni-Bar search |
| `Ctrl + Z` | Undo last action |
| `Ctrl + Y` | Redo |

---

## Troubleshooting

### App shows amber "Offline Mode" bar
MySQL is not reachable. Either:
- Start your MySQL service: `net start MySQL` (Windows)
- Or work in offline mode — all data saves locally

Click **"Retry MySQL"** in the status bar at any time to reconnect.

### Login fails with correct credentials
The database may not have been seeded. Close the app, delete `backups/sdmas_local.db`, and relaunch. The schema and default accounts will be recreated.

### The app does not start at all
Check `logs/app_YYYYMMDD.log` for the error. The most common cause is a missing Visual C++ Redistributable — download from:  
https://aka.ms/vs/17/release/vc_redist.x64.exe

### PDF reports are blank
`reportlab` must be available. If running from source: `pip install reportlab`

---

## Backup & Restore

Backups are stored in the `backups/` folder as encrypted `.bak` files.

**Create a backup:** Admin dashboard → Sidebar → 💾 Backup DB  
**Restore:** Copy a `.bak` file over `backups/sdmas_local.db` and relaunch (SQLite mode only)

---

*Quick Start Guide · SDMAS v1.0*
