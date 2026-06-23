"""
bootstrap.py — Zero-dependency launcher for SDMAS.

This is the PyInstaller entry point.  It runs BEFORE any other module so that:
  1. All required runtime directories (logs/, backups/, plots/, assets/) exist.
  2. The SQLite fallback DB is pre-initialised with a clean schema if MySQL is absent.
  3. main.py is then imported normally — no subprocess, no shell tricks.
"""

import os
import sys

# ── 1. Resolve the true base directory (works for both .py and frozen .exe) ──
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

os.chdir(BASE_DIR)

# ── 2. Patch sys.path so all packages resolve correctly ──────────────────────
for _sub in ("core", "ui", "services", "security", "utils", ""):
    _p = os.path.join(BASE_DIR, _sub) if _sub else BASE_DIR
    if _p not in sys.path:
        sys.path.insert(0, _p)

# ── 3. Create every directory the app might write to ────────────────────────
_REQUIRED_DIRS = [
    "logs",
    "logs/crash_reports",
    "backups",
    "plots",
    "assets",
    "assets/papers",
]
for _d in _REQUIRED_DIRS:
    os.makedirs(os.path.join(BASE_DIR, _d), exist_ok=True)

# ── 4. SQLite fallback DB — init on first run, migrate on every boot ─────────
_SQLITE_PATH = os.path.join(BASE_DIR, "backups", "sdmas_local.db")
try:
    import sqlite3
    from core.sqlite_schema import init_sqlite_schema, run_pending_migrations

    _raw = sqlite3.connect(_SQLITE_PATH)
    _is_empty = _raw.execute(
        "SELECT COUNT(*) FROM sqlite_master WHERE type='table'"
    ).fetchone()[0] == 0

    if _is_empty:
        init_sqlite_schema(_raw)           # baseline schema + all migrations
        print("[Bootstrap] SQLite fallback DB initialised.")
    else:
        _applied = run_pending_migrations(_raw)   # incremental only
        if _applied:
            print(f"[Bootstrap] SQLite migrations applied: {_applied}")

    _raw.close()
except Exception as _e:
    print(f"[Bootstrap] SQLite init/migrate warning: {_e}")

# ── 5. Install tamper-evident logging & verify previous log ─────────────────
try:
    from security.secure_logger import install as _install_logger, verify_log_integrity
    _handler = _install_logger(log_dir=os.path.join(BASE_DIR, "logs"))
    import logging as _logging
    _logging.getLogger("sdmas.bootstrap").info("SDMAS starting — secure log chain active")

    # Verify yesterday's / today's log for tampering before the UI loads
    _log_path = _handler.baseFilename
    _result = verify_log_integrity(_log_path)
    if not _result.ok:
        if _result.missing_seed:
            print("[Security] WARNING: Log seed file missing — chain cannot be verified.")
        else:
            print(
                f"[Security] CRITICAL: Log tampering detected in {_log_path}\n"
                f"  First broken entry at line {_result.broken_at}: "
                f"{_result.broken_line[:80] if _result.broken_line else 'N/A'}"
            )
        # Write a security event so the admin dashboard can surface it
        try:
            from security.sentinel import log_security_event
            log_security_event(
                user_id=0,
                event_type="LOG_TAMPER_DETECTED",
                severity="critical",
                detail=(
                    f"Log chain broken at line {_result.broken_at} "
                    f"in {os.path.basename(_log_path)}"
                ),
            )
        except Exception:
            pass
except Exception as _e:
    print(f"[Bootstrap] Secure logger setup warning: {_e}")

# ── 6. Hand off to main application ─────────────────────────────────────────
import main  # noqa: F401  (executes the module-level App() instantiation)
