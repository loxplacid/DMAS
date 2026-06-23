import os
import sys

# Resolve project root for both script and frozen (PyInstaller exe) modes
if getattr(sys, 'frozen', False):
    _ROOT = os.path.dirname(sys.executable)
else:
    _HERE = os.path.dirname(os.path.abspath(__file__))
    _ROOT = os.path.dirname(_HERE)  # project root (parent of core/)

# Change cwd to project root so all relative paths work correctly
os.chdir(_ROOT)

# Load .env from project root
_ENV_PATH = os.path.join(_ROOT, '.env')
try:
    from dotenv import load_dotenv
    load_dotenv(_ENV_PATH, override=True)
except ImportError:
    # Manual .env parser (no external dependency needed)
    if os.path.exists(_ENV_PATH):
        with open(_ENV_PATH) as _f:
            for _line in _f:
                _line = _line.strip()
                if _line and not _line.startswith('#') and '=' in _line:
                    _k, _v = _line.split('=', 1)
                    os.environ[_k.strip()] = _v.strip()  # override, not setdefault

DB_CONFIG = {
    'host':             os.getenv('DB_HOST',     'localhost'),
    'user':             os.getenv('DB_USER',     'root'),
    'password':         os.getenv('DB_PASSWORD', ''),
    'database':         os.getenv('DB_NAME',     'project_db'),
    'ssl_disabled':     True,
    'use_pure':         True,
    'connection_timeout': 10,
    'autocommit':       False,
}

# ── Connection pool ───────────────────────────────────────────────────────────
import mysql.connector.pooling as _pooling

_pool = None

def get_pool():
    global _pool
    if _pool is None:
        try:
            # connection_timeout is NOT a valid MySQLConnectionPool kwarg — strip it
            cfg = {k: v for k, v in DB_CONFIG.items() if k != 'connection_timeout'}
            _pool = _pooling.MySQLConnectionPool(
                pool_name='sdmas_pool',
                pool_size=5,
                pool_reset_session=True,
                **cfg,
            )
        except Exception:
            _pool = None
    return _pool

def reset_pool():
    """Force the pool to be rebuilt on the next get_pool() call."""
    global _pool
    _pool = None
