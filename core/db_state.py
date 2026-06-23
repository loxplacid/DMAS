# core/db_state.py
# Tiny module-level singleton — no CTk dependency, safe to import anywhere.
# data_manager writes to it; DBStatusBar reads from it.

from typing import Callable

# "mysql" | "sqlite" | "none"
_mode: str = "mysql"
_listeners: list[Callable[[str], None]] = []
_prev_mode: str = "mysql"


def set_mode(mode: str) -> None:
    """Called by data_manager when a connection is established."""
    global _mode, _prev_mode
    if mode == _mode:
        return
    previous = _mode
    _prev_mode = previous
    _mode = mode

    # Auto-trigger sync when recovering from SQLite back to MySQL
    if previous == "sqlite" and mode == "mysql":
        _trigger_sync_if_needed()

    for fn in _listeners:
        try:
            fn(mode)
        except Exception:
            pass


def _trigger_sync_if_needed() -> None:
    """Fire the reconciliation engine in a background thread."""
    try:
        import os, sys
        sqlite_path = os.path.normpath(os.path.join(
            os.path.dirname(sys.executable) if getattr(sys, 'frozen', False)
            else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'),
            'backups', 'sdmas_local.db'
        ))
        if not os.path.exists(sqlite_path):
            return
        from core.sync_engine import trigger_sync, get_unsynced_count
        pending = get_unsynced_count(sqlite_path)
        if pending > 0:
            trigger_sync(sqlite_path)
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning(f"[db_state] sync trigger failed: {e}")


def get_mode() -> str:
    return _mode


def get_prev_mode() -> str:
    return _prev_mode


def subscribe(fn: Callable[[str], None]) -> None:
    """Register a callback that fires whenever the mode changes."""
    if fn not in _listeners:
        _listeners.append(fn)


def unsubscribe(fn: Callable[[str], None]) -> None:
    if fn in _listeners:
        _listeners.remove(fn)
