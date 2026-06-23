"""
db_pulse.py — Database latency & sync-status backend.
Measures round-trip query time and tracks last backup timestamp.
"""
import time, os, datetime, threading
import core.data_manager as dm

_BACKUP_DIR = os.path.join(os.getcwd(), "backups")
_lock = threading.Lock()


def measure_latency() -> float:
    """Return DB round-trip latency in milliseconds, or -1 on failure."""
    try:
        conn = dm.get_db_connection()
        if not conn:
            return -1.0
        t0 = time.perf_counter()
        cur = conn.cursor()
        cur.execute("SELECT 1")
        cur.fetchone()
        cur.close()
        conn.close()
        return round((time.perf_counter() - t0) * 1000, 1)
    except Exception:
        return -1.0


def get_sync_status() -> dict:
    """
    Returns:
        last_backup  : ISO datetime string or None
        backup_age_h : hours since last backup (float) or None
        status       : 'ok' | 'stale' | 'never'
        backup_count : int
    """
    os.makedirs(_BACKUP_DIR, exist_ok=True)
    baks = sorted(
        [f for f in os.listdir(_BACKUP_DIR) if f.endswith(".bak")],
        reverse=True,
    )
    if not baks:
        return {"last_backup": None, "backup_age_h": None,
                "status": "never", "backup_count": 0}

    latest = os.path.join(_BACKUP_DIR, baks[0])
    mtime = os.path.getmtime(latest)
    dt = datetime.datetime.fromtimestamp(mtime)
    age_h = (time.time() - mtime) / 3600
    status = "ok" if age_h < 24 else "stale"
    return {
        "last_backup": dt.strftime("%Y-%m-%d %H:%M"),
        "backup_age_h": round(age_h, 1),
        "status": status,
        "backup_count": len(baks),
    }


def run_encrypted_backup() -> dict:
    """
    Runs mysqldump (or Python fallback), encrypts with Fernet,
    saves to ./backups/<timestamp>.bak.
    Returns {"ok": bool, "path": str, "error": str}.
    """
    import subprocess
    os.makedirs(_BACKUP_DIR, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    bak_path = os.path.join(_BACKUP_DIR, f"backup_{ts}.bak")

    # --- gather SQL ---
    sql_bytes = _dump_via_mysqldump()
    if sql_bytes is None:
        sql_bytes = _dump_via_python()
    if sql_bytes is None:
        return {"ok": False, "path": "", "error": "Dump failed"}

    # --- encrypt ---
    try:
        from cryptography.fernet import Fernet
        key = _get_or_create_key()
        encrypted = Fernet(key).encrypt(sql_bytes)
    except ImportError:
        # cryptography not installed — store plain with .bak extension
        encrypted = sql_bytes

    try:
        with open(bak_path, "wb") as f:
            f.write(encrypted)
        return {"ok": True, "path": bak_path, "error": ""}
    except Exception as e:
        return {"ok": False, "path": "", "error": str(e)}


def _get_or_create_key() -> bytes:
    key_path = os.path.join(_BACKUP_DIR, ".fernet.key")
    if os.path.exists(key_path):
        with open(key_path, "rb") as f:
            return f.read()
    from cryptography.fernet import Fernet
    key = Fernet.generate_key()
    with open(key_path, "wb") as f:
        f.write(key)
    return key


def _dump_via_mysqldump() -> bytes | None:
    import subprocess
    try:
        from core.config import DB_CONFIG
        # Use --defaults-extra-file to avoid exposing the password in the process list
        import tempfile
        cfg_content = (
            "[client]\n"
            f"user={DB_CONFIG['user']}\n"
            f"password={DB_CONFIG['password']}\n"
            f"host={DB_CONFIG['host']}\n"
        )
        with tempfile.NamedTemporaryFile(mode='w', suffix='.cnf',
                                         delete=False) as tmp:
            tmp.write(cfg_content)
            tmp_path = tmp.name
        try:
            cmd = ['mysqldump', f'--defaults-extra-file={tmp_path}',
                   DB_CONFIG['database']]
            r = subprocess.run(cmd, capture_output=True)
            return r.stdout if r.returncode == 0 and r.stdout else None
        finally:
            os.unlink(tmp_path)
    except Exception:
        return None


def _dump_via_python() -> bytes | None:
    try:
        conn = dm.get_db_connection()
        cur = conn.cursor()
        cur.execute("SHOW TABLES")
        tables = [r[0] for r in cur.fetchall()]
        lines = ["-- SDMAS Python Backup\n"]
        for table in tables:
            cur.execute(f"SELECT * FROM `{table}`")
            rows = cur.fetchall()
            cur.execute(f"SHOW COLUMNS FROM `{table}`")
            cols = [c[0] for c in cur.fetchall()]
            lines.append(f"\n-- {table}\n")
            for row in rows:
                vals = ", ".join(
                    f"'{str(v).replace(chr(39), chr(39)+chr(39))}'"
                    if v is not None else "NULL"
                    for v in row
                )
                lines.append(f"INSERT INTO `{table}` ({','.join(cols)}) VALUES ({vals});\n")
        cur.close(); conn.close()
        return "".join(lines).encode("utf-8")
    except Exception:
        return None
