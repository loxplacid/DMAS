"""
sentinel.py
Sentinel AI Security Suite:
  - Login fingerprinting (device ID + IP logged per login)
  - New-device detection → admin dashboard alert
  - Behavioral audit: bulk CSV export triggers MFA freeze
"""
import hashlib, socket, uuid, datetime, json, platform
import core.data_manager as dm


# ── DB setup ──────────────────────────────────────────────────────────────────
def ensure_sentinel_tables():
    conn = dm.get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS login_fingerprints (
            id          INT AUTO_INCREMENT PRIMARY KEY,
            user_id     INT NOT NULL,
            device_hash VARCHAR(64) NOT NULL,
            ip_address  VARCHAR(45),
            hostname    VARCHAR(120),
            first_seen  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_seen   TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            login_count INT DEFAULT 1,
            UNIQUE KEY uq_user_device (user_id, device_hash)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS security_events (
            id          INT AUTO_INCREMENT PRIMARY KEY,
            user_id     INT,
            event_type  VARCHAR(60) NOT NULL,
            severity    ENUM('info','warning','critical') DEFAULT 'info',
            detail      TEXT,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            resolved    TINYINT(1) DEFAULT 0
        )
    """)
    conn.commit()
    cur.close()
    conn.close()


# ── Device fingerprint ────────────────────────────────────────────────────────
def _get_device_hash() -> str:
    """Stable per-machine hash using MAC address."""
    try:
        mac = uuid.getnode()
        hostname = socket.gethostname()
        raw = f"{mac}:{hostname}"
        return hashlib.sha256(raw.encode()).hexdigest()[:32]
    except Exception:
        return "unknown"


def _get_local_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


# ── Public API ────────────────────────────────────────────────────────────────
def record_login(user_id: int) -> dict:
    """
    Record a login fingerprint. Returns:
      {"new_device": bool, "device_hash": str, "ip": str,
       "current_device": str, "last_device": str|None, "warning": str|None}
    """
    ensure_sentinel_tables()
    device_hash = _get_device_hash()
    ip = _get_local_ip()
    hostname = platform.node() or socket.gethostname()
    new_device = False
    last_hostname = None

    try:
        conn = dm.get_db_connection()
        if not conn:
            return {"new_device": False, "device_hash": device_hash, "ip": ip}
        cur = conn.cursor(dictionary=True)

        # Fetch last known device for this user (any device)
        cur.execute("""
            SELECT hostname FROM login_fingerprints
            WHERE user_id=%s ORDER BY last_seen DESC LIMIT 1
        """, (user_id,))
        last_row = cur.fetchone()
        last_hostname = last_row["hostname"] if last_row else None

        cur.execute("""
            SELECT id, login_count FROM login_fingerprints
            WHERE user_id=%s AND device_hash=%s
        """, (user_id, device_hash))
        existing = cur.fetchone()

        if existing:
            cur.execute("""
                UPDATE login_fingerprints
                SET login_count=login_count+1, last_seen=NOW(), hostname=%s
                WHERE id=%s
            """, (hostname, existing["id"]))
        else:
            new_device = True
            cur.execute("""
                INSERT INTO login_fingerprints
                  (user_id, device_hash, ip_address, hostname)
                VALUES (%s, %s, %s, %s)
            """, (user_id, device_hash, ip, hostname))
            cur.execute("""
                INSERT INTO security_events (user_id, event_type, severity, detail)
                VALUES (%s, 'NEW_DEVICE_LOGIN', 'warning', %s)
            """, (user_id, json.dumps({
                "device": device_hash[:12],
                "ip": ip,
                "hostname": hostname,
                "time": datetime.datetime.now().isoformat()
            })))

        conn.commit()
        cur.close()
        conn.close()
    except Exception:
        pass

    warning = None
    if new_device and last_hostname and last_hostname != hostname:
        warning = (
            f"New device detected!\n"
            f"Last login: {last_hostname}\n"
            f"This device: {hostname}\n"
            f"If this was not you, change your password immediately."
        )

    return {
        "new_device": new_device,
        "device_hash": device_hash,
        "ip": ip,
        "current_device": hostname,
        "last_device": last_hostname,
        "warning": warning,
    }


def get_unresolved_events(limit=20) -> list:
    """Fetch unresolved security events for admin dashboard."""
    try:
        ensure_sentinel_tables()
        conn = dm.get_db_connection()
        if not conn:
            return []
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT se.*, u.username
            FROM security_events se
            LEFT JOIN users u ON se.user_id = u.id
            WHERE se.resolved = 0
            ORDER BY se.created_at DESC LIMIT %s
        """, (limit,))
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return rows
    except Exception:
        return []


def resolve_event(event_id: int):
    try:
        conn = dm.get_db_connection()
        if not conn:
            return
        cur = conn.cursor()
        cur.execute("UPDATE security_events SET resolved=1 WHERE id=%s", (event_id,))
        conn.commit()
        cur.close()
        conn.close()
    except Exception:
        pass


def log_security_event(user_id: int, event_type: str,
                       severity: str = "info", detail: str = ""):
    try:
        ensure_sentinel_tables()
        conn = dm.get_db_connection()
        if not conn:
            return
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO security_events (user_id, event_type, severity, detail)
            VALUES (%s, %s, %s, %s)
        """, (user_id, event_type, severity, detail))
        conn.commit()
        cur.close()
        conn.close()
    except Exception:
        pass


# ── Behavioral audit: bulk export guard ──────────────────────────────────────
def check_bulk_export_allowed(user_id: int, row_count: int,
                               threshold: int = 50) -> dict:
    """
    Returns {"allowed": bool, "reason": str, "requires_mfa": bool}
    If row_count > threshold, requires admin MFA override.
    """
    if row_count <= threshold:
        return {"allowed": True, "reason": "", "requires_mfa": False}

    log_security_event(
        user_id, "BULK_EXPORT_ATTEMPT", "warning",
        f"Attempted export of {row_count} rows (threshold={threshold})"
    )
    return {
        "allowed": False,
        "reason": (f"Exporting {row_count} records exceeds the security threshold "
                   f"of {threshold}. Admin MFA override required."),
        "requires_mfa": True,
    }


def get_login_history(user_id: int) -> list:
    """Return all known devices for a user."""
    try:
        ensure_sentinel_tables()
        conn = dm.get_db_connection()
        if not conn:
            return []
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT device_hash, ip_address, hostname,
                   first_seen, last_seen, login_count
            FROM login_fingerprints
            WHERE user_id=%s ORDER BY last_seen DESC
        """, (user_id,))
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return rows
    except Exception:
        return []
