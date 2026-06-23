"""
session_manager.py
JWT-style session tokens + 30-minute idle auto-lock for the desktop app.
"""
from __future__ import annotations
import hmac, hashlib, base64, json, os, time, threading
from typing import Callable

_SECRET_STR = os.getenv("JWT_SECRET_KEY", "")
if not _SECRET_STR or len(_SECRET_STR) < 32:
    raise RuntimeError(
        "JWT_SECRET_KEY must be set in .env and be at least 32 characters. "
        "Generate one with: python -c \"import secrets; print(secrets.token_hex(32))\""
    )
_SECRET: bytes = _SECRET_STR.encode()

IDLE_TIMEOUT = 30 * 60   # 30 minutes in seconds


# ── Token helpers ─────────────────────────────────────────────────────────────
def _sign(payload: dict) -> str:
    data = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()
    sig  = hmac.new(_SECRET, data.encode(), hashlib.sha256).hexdigest()
    return f"{data}.{sig}"


def _verify(token: str) -> dict | None:
    try:
        data, sig = token.rsplit(".", 1)
        expected = hmac.new(_SECRET, data.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        payload = json.loads(base64.urlsafe_b64decode(data).decode())
        if payload.get("exp", 0) < time.time():
            return None
        return payload
    except Exception:
        return None


# ── Permission matrix ────────────────────────────────────────────────────────
_PERMISSIONS: dict[str, list[str]] = {
    "manage_branches":  ["super_admin"],
    "manage_admins":    ["super_admin"],
    "view_all_branches":["super_admin"],
    "promote_teacher":  ["super_admin", "admin"],
    "manage_students":  ["super_admin", "admin"],
    "view_branch":      ["super_admin", "admin", "teacher"],
    "enter_scores":     ["admin", "teacher"],
    "view_own_data":    ["student", "parent"],
}


def has_permission(user: dict, action: str) -> bool:
    """Return True if user['role'] is allowed to perform action."""
    role = (user.get("role") or "").lower()
    return role in _PERMISSIONS.get(action, [])


def create_token(user_id: int, role: str, branch_id: int | None = None,
                 ttl: int = IDLE_TIMEOUT) -> str:
    payload = {"uid": user_id, "role": role,
               "branch_id": branch_id, "exp": time.time() + ttl}
    return _sign(payload)


def validate_token(token: str) -> dict | None:
    """Returns payload dict or None if invalid/expired."""
    return _verify(token)


# ── Idle-lock manager ─────────────────────────────────────────────────────────
class IdleLockManager:
    """
    Tracks user activity.  After IDLE_TIMEOUT seconds of inactivity,
    calls on_lock().  Call reset() on any user interaction.
    """
    def __init__(self, on_lock: Callable, timeout: int = IDLE_TIMEOUT):
        self._on_lock  = on_lock
        self._timeout  = timeout
        self._last_act = time.time()
        self._locked   = False
        self._running  = True
        self._thread   = threading.Thread(target=self._watch, daemon=True)
        self._thread.start()

    def reset(self):
        """Call this on any mouse/keyboard event."""
        self._last_act = time.time()
        self._locked   = False

    def stop(self):
        self._running = False

    def _watch(self):
        while self._running:
            time.sleep(10)
            if not self._locked and (time.time() - self._last_act) >= self._timeout:
                self._locked = True
                try:
                    self._on_lock()
                except Exception:
                    pass
