"""
secure_logger.py
Tamper-evident file logging via HMAC-SHA256 chain.

Every emitted line has the form:
    <formatted message> |HMAC:<hex>

where <hex> = HMAC-SHA256(key, prev_hmac + message).
The chain starts with a GENESIS sentinel stored in a companion
.hmac_seed file next to the log file.

On boot, verify_log_integrity(log_path) re-walks the chain and
returns a VerifyResult so bootstrap.py can warn the admin if any
line was altered or deleted.
"""
from __future__ import annotations

import hmac
import hashlib
import logging
import os
from dataclasses import dataclass
from pathlib import Path

# ── Secret key ────────────────────────────────────────────────────────────────
# Pulled from the environment; falls back to a machine-stable default so the
# chain remains consistent across restarts even without a .env entry.
_ENV_KEY = os.getenv("LOG_HMAC_SECRET", "")
_FALLBACK = hashlib.sha256(
    (os.getenv("DB_PASSWORD", "") + os.getenv("JWT_SECRET_KEY", "sdmas-default")).encode()
).hexdigest()
_SECRET: bytes = (_ENV_KEY or _FALLBACK).encode()

_SEPARATOR = " |HMAC:"
_GENESIS   = "GENESIS"


# ── Internal helpers ──────────────────────────────────────────────────────────

def _sign(prev_hmac: str, message: str) -> str:
    """HMAC-SHA256(secret, prev_hmac || message) → hex digest."""
    payload = (prev_hmac + message).encode()
    return hmac.new(_SECRET, payload, hashlib.sha256).hexdigest()


def _seed_path(log_path: Path) -> Path:
    return log_path.with_suffix(".hmac_seed")


def _load_seed(log_path: Path) -> str:
    """Return the genesis HMAC seed, creating it if absent."""
    sp = _seed_path(log_path)
    if sp.exists():
        return sp.read_text(encoding="utf-8").strip()
    seed = _sign(_GENESIS, str(log_path.name))
    sp.write_text(seed, encoding="utf-8")
    return seed


def _last_hmac(log_path: Path) -> str:
    """Scan to the last signed line and return its HMAC (or the seed)."""
    if not log_path.exists():
        return _load_seed(log_path)
    last = None
    with log_path.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if _SEPARATOR in line:
                last = line.split(_SEPARATOR, 1)[1]
    return last if last else _load_seed(log_path)


# ── Custom handler ────────────────────────────────────────────────────────────

class HMACHandler(logging.FileHandler):
    """
    Drop-in FileHandler that appends an HMAC signature to every log line.
    Usage:
        handler = HMACHandler("logs/app_20260101.log")
        logging.getLogger().addHandler(handler)
    """

    def __init__(self, filename: str, mode: str = "a",
                 encoding: str = "utf-8", delay: bool = False):
        super().__init__(filename, mode=mode, encoding=encoding, delay=delay)
        self._log_path = Path(filename)
        # Initialise seed file on first use
        _load_seed(self._log_path)

    def emit(self, record: logging.LogRecord) -> None:
        try:
            message = self.format(record)
            # Strip any pre-existing HMAC suffix (shouldn't happen, but be safe)
            if _SEPARATOR in message:
                message = message.split(_SEPARATOR, 1)[0]
            prev = _last_hmac(self._log_path)
            sig  = _sign(prev, message)
            signed = f"{message}{_SEPARATOR}{sig}\n"
            # Write directly — bypass StreamHandler.emit to avoid double newline
            self.stream.write(signed)
            self.flush()
        except Exception:
            self.handleError(record)


# ── Boot-time integrity verifier ──────────────────────────────────────────────

@dataclass
class VerifyResult:
    ok:            bool
    total_lines:   int
    broken_at:     int | None   # 1-based line number of first break
    broken_line:   str | None   # content of the offending line
    missing_seed:  bool


def verify_log_integrity(log_path: str | Path) -> VerifyResult:
    """
    Re-walk the HMAC chain for *log_path*.
    Returns VerifyResult(ok=True) when every line checks out.
    """
    log_path = Path(log_path)
    sp = _seed_path(log_path)

    if not sp.exists():
        return VerifyResult(ok=False, total_lines=0,
                            broken_at=None, broken_line=None,
                            missing_seed=True)

    if not log_path.exists():
        # No log yet — nothing to verify
        return VerifyResult(ok=True, total_lines=0,
                            broken_at=None, broken_line=None,
                            missing_seed=False)

    prev = sp.read_text(encoding="utf-8").strip()
    total = 0
    with log_path.open(encoding="utf-8", errors="replace") as fh:
        for lineno, raw in enumerate(fh, 1):
            line = raw.rstrip("\n")
            if not line or _SEPARATOR not in line:
                continue   # blank lines / unformatted lines are skipped
            total += 1
            message, stored_sig = line.rsplit(_SEPARATOR, 1)
            expected = _sign(prev, message)
            if not hmac.compare_digest(expected, stored_sig):
                return VerifyResult(ok=False, total_lines=total,
                                    broken_at=lineno,
                                    broken_line=line[:200],
                                    missing_seed=False)
            prev = stored_sig   # advance chain

    return VerifyResult(ok=True, total_lines=total,
                        broken_at=None, broken_line=None,
                        missing_seed=False)


# ── Convenience installer ─────────────────────────────────────────────────────

def install(log_dir: str | Path = "logs",
            level: int = logging.INFO) -> HMACHandler:
    """
    Configure the root logger with an HMACHandler for today's log file
    and a StreamHandler for the console.  Returns the file handler so
    callers can retrieve the resolved log path.
    """
    import datetime
    log_dir  = Path(log_dir)
    log_dir.mkdir(exist_ok=True)
    log_file = log_dir / f"app_{datetime.date.today().strftime('%Y%m%d')}.log"

    fmt = logging.Formatter(
        "%(asctime)s [%(levelname)-8s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = HMACHandler(str(log_file))
    file_handler.setFormatter(fmt)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(fmt)
    console_handler.setLevel(logging.WARNING)   # keep console quiet

    root = logging.getLogger()
    root.setLevel(level)
    # Avoid duplicate handlers if install() is called more than once
    root.handlers = [h for h in root.handlers
                     if not isinstance(h, (HMACHandler, logging.FileHandler))]
    root.addHandler(file_handler)
    root.addHandler(console_handler)

    return file_handler
