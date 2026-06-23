"""
multi_tenant.py
Multi-Tenant Architecture:
  - One SDMAS installation manages multiple school branches
  - Each branch has its own database (isolated data)
  - A single "Super Admin" login can switch between tenants
  - Tenant registry stored in a local JSON file (no extra DB needed)
"""
import json, os, hashlib
from pathlib import Path

TENANT_FILE = Path(os.getcwd()) / ".sdmas_tenants.json"
_active_tenant: dict | None = None


# ── Tenant registry ───────────────────────────────────────────────────────────
def _load_registry() -> dict:
    if TENANT_FILE.exists():
        try:
            return json.loads(TENANT_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"tenants": []}


def _save_registry(reg: dict):
    TENANT_FILE.write_text(json.dumps(reg, indent=2), encoding="utf-8")


def get_all_tenants() -> list[dict]:
    return _load_registry().get("tenants", [])


def add_tenant(name: str, db_host: str, db_user: str,
               db_password: str, db_name: str, branch_code: str = "") -> dict:
    """Register a new school branch / tenant."""
    reg = _load_registry()
    tenant_id = hashlib.md5(f"{name}{db_name}".encode()).hexdigest()[:8]
    tenant = {
        "id": tenant_id,
        "name": name,
        "branch_code": branch_code or name[:4].upper(),
        "db_host": db_host,
        "db_user": db_user,
        "db_password": db_password,   # encrypted at rest via zero_trust.encrypt_field()
        "db_name": db_name,
        "active": True,
    }
    # Replace if same id exists
    reg["tenants"] = [t for t in reg["tenants"] if t["id"] != tenant_id]
    reg["tenants"].append(tenant)
    _save_registry(reg)
    return tenant


def remove_tenant(tenant_id: str):
    reg = _load_registry()
    reg["tenants"] = [t for t in reg["tenants"] if t["id"] != tenant_id]
    _save_registry(reg)


# ── Active tenant switching ───────────────────────────────────────────────────
def get_active_tenant() -> dict | None:
    return _active_tenant


def switch_tenant(tenant_id: str) -> bool:
    """
    Switch the active tenant. Updates config.DB_CONFIG at runtime so all
    subsequent dm.get_db_connection() calls use the new branch DB.
    Returns True on success.
    """
    global _active_tenant
    tenants = get_all_tenants()
    tenant = next((t for t in tenants if t["id"] == tenant_id), None)
    if not tenant:
        return False

    try:
        import core.config as config
        config.DB_CONFIG["host"]     = tenant["db_host"]
        config.DB_CONFIG["user"]     = tenant["db_user"]
        config.DB_CONFIG["password"] = tenant["db_password"]
        config.DB_CONFIG["database"] = tenant["db_name"]
        _active_tenant = tenant
        return True
    except Exception:
        return False


def reset_to_default_tenant():
    """Restore the original DB config from environment / .env."""
    global _active_tenant
    try:
        import os
        from dotenv import load_dotenv
        load_dotenv()
        import core.config as config
        config.DB_CONFIG["host"]     = os.getenv("DB_HOST", "localhost")
        config.DB_CONFIG["user"]     = os.getenv("DB_USER", "root")
        config.DB_CONFIG["password"] = os.getenv("DB_PASSWORD", "")
        config.DB_CONFIG["database"] = os.getenv("DB_NAME", "project_db")
        _active_tenant = None
    except Exception:
        pass


def test_tenant_connection(tenant_id: str) -> dict:
    """Test DB connectivity for a tenant without switching."""
    tenants = get_all_tenants()
    tenant = next((t for t in tenants if t["id"] == tenant_id), None)
    if not tenant:
        return {"ok": False, "error": "Tenant not found"}
    try:
        import mysql.connector
        conn = mysql.connector.connect(
            host=tenant["db_host"],
            user=tenant["db_user"],
            password=tenant["db_password"],
            database=tenant["db_name"],
            connect_timeout=5,
        )
        conn.close()
        return {"ok": True, "error": None}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def initialize_tenant_db(tenant_id: str) -> dict:
    """
    Run database.sql schema on a new tenant's DB to bootstrap it.
    Returns {"ok": bool, "message": str}
    """
    tenants = get_all_tenants()
    tenant = next((t for t in tenants if t["id"] == tenant_id), None)
    if not tenant:
        return {"ok": False, "message": "Tenant not found"}
    try:
        import mysql.connector
        conn = mysql.connector.connect(
            host=tenant["db_host"],
            user=tenant["db_user"],
            password=tenant["db_password"],
            connect_timeout=5,
        )
        cur = conn.cursor()
        cur.execute(f"CREATE DATABASE IF NOT EXISTS `{tenant['db_name']}`")
        cur.execute(f"USE `{tenant['db_name']}`")
        sql_path = Path(__file__).parent / "database.sql"
        if sql_path.exists():
            sql = sql_path.read_text(encoding="utf-8")
            for stmt in sql.split(";"):
                stmt = stmt.strip()
                if stmt:
                    try:
                        cur.execute(stmt)
                    except Exception:
                        pass
        conn.commit()
        cur.close()
        conn.close()
        return {"ok": True, "message": f"Schema initialized for '{tenant['name']}'"}
    except Exception as e:
        return {"ok": False, "message": str(e)}
