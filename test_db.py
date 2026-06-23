"""test_db.py — Quick connectivity check. Reads credentials from .env via core.config."""
import mysql.connector
from core.config import DB_CONFIG

_conn_args = {k: v for k, v in DB_CONFIG.items() if k != 'connection_timeout'}

try:
    c = mysql.connector.connect(**_conn_args)
    print("OK connection_id:", c.connection_id)
    c.close()
except Exception as e:
    print("FAIL:", e)

try:
    c = mysql.connector.connect(use_pure=True, **_conn_args)
    print("OK pure:", c.connection_id)
    c.close()
except Exception as e:
    print("FAIL pure:", e)
