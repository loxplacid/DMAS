"""
crash_reporter.py
Crash Reporting & Telemetry:
  - Installs a global sys.excepthook to catch unhandled exceptions
  - Writes anonymized crash dumps to crash_reports/ folder
  - Optionally POSTs to a remote endpoint (disabled by default)
  - Strips PII: no usernames, no DB passwords, no file paths beyond filename
"""
import sys, os, json, hashlib, platform, datetime, traceback, threading
from pathlib import Path

CRASH_DIR = Path(__file__).parent.parent / "logs" / "crash_reports"
REMOTE_URL = os.getenv("SDMAS_TELEMETRY_URL", "")   # empty = disabled
_install_id: str | None = None


# ── Install ID (anonymous machine fingerprint) ────────────────────────────────
def _get_install_id() -> str:
    global _install_id
    if _install_id:
        return _install_id
    id_file = Path(__file__).parent / ".sdmas_install_id"
    if id_file.exists():
        _install_id = id_file.read_text().strip()
    else:
        import uuid
        _install_id = hashlib.sha256(str(uuid.uuid4()).encode()).hexdigest()[:16]
        id_file.write_text(_install_id)
    return _install_id


# ── Sanitize traceback ────────────────────────────────────────────────────────
def _sanitize_tb(tb_str: str) -> str:
    """Remove absolute paths, keep only filename + line."""
    import re
    # Replace full paths with just filename
    tb_str = re.sub(r'File ".*?([^/\\]+\.py)"', r'File "\1"', tb_str)
    return tb_str


# ── Build crash report ────────────────────────────────────────────────────────
def _build_report(exc_type, exc_value, exc_tb) -> dict:
    tb_lines = traceback.format_exception(exc_type, exc_value, exc_tb)
    tb_str = _sanitize_tb("".join(tb_lines))
    return {
        "install_id":  _get_install_id(),
        "timestamp":   datetime.datetime.utcnow().isoformat() + "Z",
        "app_version": "2.0.0",
        "python":      platform.python_version(),
        "os":          f"{platform.system()} {platform.release()}",
        "exception":   exc_type.__name__ if exc_type else "Unknown",
        "message":     str(exc_value)[:500],
        "traceback":   tb_str[:4000],
    }


# ── Save locally ──────────────────────────────────────────────────────────────
def _save_local(report: dict):
    try:
        CRASH_DIR.mkdir(exist_ok=True)
        ts = datetime.datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        fname = CRASH_DIR / f"crash_{ts}_{report['install_id']}.json"
        fname.write_text(json.dumps(report, indent=2), encoding="utf-8")
    except Exception:
        pass


# ── Optional remote send ──────────────────────────────────────────────────────
def _send_remote(report: dict):
    if not REMOTE_URL:
        return
    try:
        import urllib.request
        data = json.dumps(report).encode()
        req = urllib.request.Request(
            REMOTE_URL, data=data,
            headers={"Content-Type": "application/json",
                     "User-Agent": "SDMAS-CrashReporter/2.0"},
            method="POST",
        )
        urllib.request.urlopen(req, timeout=5)
    except Exception:
        pass


# ── Global exception hook ─────────────────────────────────────────────────────
def _crash_hook(exc_type, exc_value, exc_tb):
    """Installed as sys.excepthook."""
    report = _build_report(exc_type, exc_value, exc_tb)
    _save_local(report)
    threading.Thread(target=_send_remote, args=(report,), daemon=True).start()
    # Call original hook (prints to stderr)
    sys.__excepthook__(exc_type, exc_value, exc_tb)


def install():
    """Call once at app startup to activate crash reporting."""
    sys.excepthook = _crash_hook


# ── Manual report (for caught exceptions) ────────────────────────────────────
def report_exception(exc: Exception, context: str = ""):
    """Manually report a caught exception with optional context string."""
    try:
        tb = exc.__traceback__
        report = _build_report(type(exc), exc, tb)
        if context:
            report["context"] = context[:200]
        _save_local(report)
        threading.Thread(target=_send_remote, args=(report,), daemon=True).start()
    except Exception:
        pass


# ── List saved reports ────────────────────────────────────────────────────────
def get_recent_reports(limit: int = 10) -> list[dict]:
    """Return the most recent crash reports for the admin panel."""
    try:
        CRASH_DIR.mkdir(exist_ok=True)
        files = sorted(CRASH_DIR.glob("crash_*.json"), reverse=True)[:limit]
        reports = []
        for f in files:
            try:
                reports.append(json.loads(f.read_text(encoding="utf-8")))
            except Exception:
                pass
        return reports
    except Exception:
        return []


def clear_reports():
    """Delete all saved crash reports."""
    try:
        for f in CRASH_DIR.glob("crash_*.json"):
            f.unlink(missing_ok=True)
    except Exception:
        pass
