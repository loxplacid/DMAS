"""
resource_vault.py — Backend for Resource Vault feature.
Tables: vault_resources, vault_access_log
New columns: is_starred, is_downloaded, local_path
"""
import os
import threading
import core.data_manager as dm

_VAULT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vault_downloads")


def ensure_vault_tables():
    conn = dm.get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS vault_resources (
            resource_id   INT AUTO_INCREMENT PRIMARY KEY,
            title         VARCHAR(200) NOT NULL,
            resource_type ENUM('pdf','lecture','summary','other') DEFAULT 'other',
            file_path     VARCHAR(500),
            s3_key        VARCHAR(512) DEFAULT NULL,
            class_id      INT DEFAULT NULL,
            subject_id    INT DEFAULT NULL,
            uploaded_by   INT DEFAULT NULL,
            created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS vault_access_log (
            log_id      INT AUTO_INCREMENT PRIMARY KEY,
            resource_id INT NOT NULL,
            student_id  INT NOT NULL,
            accessed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS vault_student_meta (
            id            INT AUTO_INCREMENT PRIMARY KEY,
            resource_id   INT NOT NULL,
            student_id    INT NOT NULL,
            is_starred    TINYINT(1) DEFAULT 0,
            is_downloaded TINYINT(1) DEFAULT 0,
            local_path    VARCHAR(500) DEFAULT NULL,
            access_count  INT DEFAULT 0,
            last_accessed TIMESTAMP NULL,
            UNIQUE KEY uq_res_stu (resource_id, student_id)
        )
    """)
    # Migrate: add s3_key column if missing
    try:
        cur.execute("ALTER TABLE vault_resources ADD COLUMN s3_key VARCHAR(512) DEFAULT NULL")
    except Exception:
        pass
    conn.commit()
    cur.close()
    conn.close()


# ── Resource CRUD ─────────────────────────────────────────────────────────────

def get_resources_for_student(student_id: int) -> list:
    try:
        conn = dm.get_db_connection()
        if not conn:
            return []
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT vr.resource_id, vr.title, vr.resource_type,
                   vr.file_path, vr.s3_key,
                   COALESCE(sub.subject_name,'General') AS subject,
                   COALESCE(vsm.is_starred, 0)    AS is_starred,
                   COALESCE(vsm.is_downloaded, 0) AS is_downloaded,
                   vsm.local_path,
                   COALESCE(vsm.access_count, 0)  AS access_count
            FROM vault_resources vr
            JOIN students s ON (vr.class_id IS NULL OR vr.class_id = s.class_id)
            LEFT JOIN subjects sub ON vr.subject_id = sub.subject_id
            LEFT JOIN vault_student_meta vsm
                   ON vsm.resource_id = vr.resource_id AND vsm.student_id = %s
            WHERE s.student_id = %s
            ORDER BY vr.created_at DESC
        """, (student_id, student_id))
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return rows
    except Exception:
        return []


def get_starred_resources(student_id: int) -> list:
    try:
        conn = dm.get_db_connection()
        if not conn:
            return []
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT vr.resource_id, vr.title, vr.resource_type,
                   vr.file_path, vr.s3_key,
                   COALESCE(sub.subject_name,'General') AS subject,
                   vsm.is_downloaded, vsm.local_path, vsm.access_count
            FROM vault_student_meta vsm
            JOIN vault_resources vr ON vr.resource_id = vsm.resource_id
            LEFT JOIN subjects sub ON vr.subject_id = sub.subject_id
            WHERE vsm.student_id = %s AND vsm.is_starred = 1
            ORDER BY vsm.access_count DESC
            LIMIT 6
        """, (student_id,))
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return rows
    except Exception:
        return []


def set_starred(resource_id: int, student_id: int, starred: bool):
    _upsert_meta(resource_id, student_id, is_starred=int(starred))


def set_downloaded(resource_id: int, student_id: int,
                   local_path: str, downloaded: bool = True):
    _upsert_meta(resource_id, student_id,
                 is_downloaded=int(downloaded), local_path=local_path)


def log_access(resource_id: int, student_id: int):
    try:
        conn = dm.get_db_connection()
        if not conn:
            return
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO vault_access_log (resource_id, student_id) VALUES (%s,%s)",
            (resource_id, student_id))
        cur.execute("""
            INSERT INTO vault_student_meta (resource_id, student_id, access_count, last_accessed)
            VALUES (%s, %s, 1, NOW())
            ON DUPLICATE KEY UPDATE
                access_count = access_count + 1,
                last_accessed = NOW()
        """, (resource_id, student_id))
        conn.commit()
        cur.close()
        conn.close()
    except Exception:
        pass


def _upsert_meta(resource_id, student_id, **fields):
    if not fields:
        return
    conn = dm.get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    try:
        cols   = ", ".join(fields.keys())
        vals   = list(fields.values())
        update = ", ".join(f"{k}=%s" for k in fields)
        cur.execute(f"""
            INSERT INTO vault_student_meta (resource_id, student_id, {cols})
            VALUES (%s, %s, {', '.join(['%s']*len(vals))})
            ON DUPLICATE KEY UPDATE {update}
        """, [resource_id, student_id] + vals + vals)
        conn.commit()
    except Exception:
        pass
    finally:
        cur.close()
        conn.close()


def get_usage_analytics() -> list:
    try:
        conn = dm.get_db_connection()
        if not conn:
            return []
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT vr.resource_id, vr.title, vr.resource_type,
                   COALESCE(sub.subject_name,'General') AS subject,
                   COUNT(val.log_id) AS access_count
            FROM vault_resources vr
            LEFT JOIN vault_access_log val ON vr.resource_id = val.resource_id
            LEFT JOIN subjects sub ON vr.subject_id = sub.subject_id
            GROUP BY vr.resource_id
            ORDER BY access_count DESC
        """)
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return rows
    except Exception:
        return []


def add_resource(title, rtype, file_path,
                 class_id=None, subject_id=None,
                 uploaded_by=None, s3_key=None) -> bool:
    try:
        ensure_vault_tables()
        conn = dm.get_db_connection()
        if not conn:
            return False
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO vault_resources
                (title, resource_type, file_path, s3_key, class_id, subject_id, uploaded_by)
            VALUES (%s,%s,%s,%s,%s,%s,%s)
        """, (title, rtype, file_path, s3_key, class_id, subject_id, uploaded_by))
        conn.commit()
        cur.close()
        conn.close()
        return True
    except Exception:
        return False


def delete_resource(resource_id: int) -> bool:
    try:
        conn = dm.get_db_connection()
        if not conn:
            return False
        cur = conn.cursor()
        cur.execute("DELETE FROM vault_resources WHERE resource_id=%s", (resource_id,))
        conn.commit()
        cur.close()
        conn.close()
        return True
    except Exception:
        return False


# ── Multi-threaded downloader ─────────────────────────────────────────────────

def download_resource(res: dict, student_id: int,
                      on_progress=None, on_done=None):
    """
    Download res to vault_downloads/ in a background thread.
    on_progress(fraction: float)  — called periodically 0.0 → 1.0
    on_done(ok: bool, path: str)  — called on completion
    """
    def _run():
        os.makedirs(_VAULT_DIR, exist_ok=True)
        safe_name = "".join(c if c.isalnum() or c in "._- " else "_"
                            for c in res.get("title", "file"))
        ext = _guess_ext(res)
        dest = os.path.join(_VAULT_DIR, f"{res['resource_id']}_{safe_name}{ext}")

        # Already downloaded?
        if res.get("is_downloaded") and res.get("local_path") and \
                os.path.exists(res["local_path"]):
            if on_progress:
                on_progress(1.0)
            if on_done:
                on_done(True, res["local_path"])
            return

        s3_key   = res.get("s3_key")
        file_path = res.get("file_path", "")
        ok = False

        if s3_key:
            # S3 download with progress
            try:
                import cloud_storage as cs
                import boto3
                s3 = cs._get_s3()
                if s3:
                    meta = s3.head_object(Bucket=cs._BUCKET, Key=s3_key)
                    total = meta["ContentLength"]
                    downloaded = [0]

                    def _cb(chunk):
                        downloaded[0] += chunk
                        if on_progress and total:
                            on_progress(downloaded[0] / total)

                    s3.download_file(cs._BUCKET, s3_key, dest,
                                     Callback=_cb)
                    ok = True
                else:
                    result = cs.download_file(s3_key, dest)
                    ok = result["ok"]
                    if on_progress:
                        on_progress(1.0)
            except Exception:
                ok = False

        elif file_path.startswith("http"):
            # HTTP download with progress
            try:
                import requests
                r = requests.get(file_path, stream=True, timeout=30)
                total = int(r.headers.get("content-length", 0))
                done  = 0
                with open(dest, "wb") as f:
                    for chunk in r.iter_content(chunk_size=65536):
                        if chunk:
                            f.write(chunk)
                            done += len(chunk)
                            if on_progress and total:
                                on_progress(done / total)
                ok = True
                if on_progress:
                    on_progress(1.0)
            except Exception:
                ok = False

        elif file_path and os.path.exists(file_path):
            import shutil
            shutil.copy2(file_path, dest)
            ok = True
            if on_progress:
                on_progress(1.0)

        if ok:
            set_downloaded(res["resource_id"], student_id, dest)

        if on_done:
            on_done(ok, dest if ok else "")

    threading.Thread(target=_run, daemon=True).start()


# ── Context-aware recommendations ──────────────────────────────────────────────────

def get_recommended_resources(student_id: int,
                               subject_name: str,
                               limit: int = 3) -> list:
    """
    Return up to `limit` vault resources for `subject_name` that the student
    has NOT yet downloaded, ordered by:
      1. Exact subject match first
      2. Partial subject match
      3. Fallback: any resource not yet accessed by this student
    Each row includes is_starred, is_downloaded, local_path, access_count.
    """
    try:
        conn = dm.get_db_connection()
        if not conn:
            return []
        cur = conn.cursor(dictionary=True)
        # Exact + partial subject match, exclude already-downloaded
        cur.execute("""
            SELECT vr.resource_id, vr.title, vr.resource_type,
                   vr.file_path, vr.s3_key,
                   COALESCE(sub.subject_name, 'General') AS subject,
                   COALESCE(vsm.is_starred,    0) AS is_starred,
                   COALESCE(vsm.is_downloaded, 0) AS is_downloaded,
                   vsm.local_path,
                   COALESCE(vsm.access_count,  0) AS access_count,
                   CASE WHEN sub.subject_name = %s THEN 0 ELSE 1 END AS match_rank
            FROM vault_resources vr
            LEFT JOIN subjects sub ON vr.subject_id = sub.subject_id
            LEFT JOIN vault_student_meta vsm
                   ON vsm.resource_id = vr.resource_id
                  AND vsm.student_id  = %s
            WHERE (sub.subject_name LIKE %s OR vr.subject_id IS NULL)
              AND COALESCE(vsm.is_downloaded, 0) = 0
            ORDER BY match_rank ASC,
                     COALESCE(vsm.access_count, 0) ASC,
                     vr.created_at DESC
            LIMIT %s
        """, (subject_name, student_id, f"%{subject_name}%", limit))
        rows = cur.fetchall()

        # Fallback: if fewer than limit, pad with any undownloaded resources
        if len(rows) < limit:
            existing_ids = [r["resource_id"] for r in rows]
            placeholders = ",".join(["%s"] * len(existing_ids)) if existing_ids else "0"
            cur.execute(f"""
                SELECT vr.resource_id, vr.title, vr.resource_type,
                       vr.file_path, vr.s3_key,
                       COALESCE(sub.subject_name, 'General') AS subject,
                       COALESCE(vsm.is_starred,    0) AS is_starred,
                       COALESCE(vsm.is_downloaded, 0) AS is_downloaded,
                       vsm.local_path,
                       COALESCE(vsm.access_count,  0) AS access_count,
                       1 AS match_rank
                FROM vault_resources vr
                LEFT JOIN subjects sub ON vr.subject_id = sub.subject_id
                LEFT JOIN vault_student_meta vsm
                       ON vsm.resource_id = vr.resource_id
                      AND vsm.student_id  = %s
                WHERE vr.resource_id NOT IN ({placeholders})
                  AND COALESCE(vsm.is_downloaded, 0) = 0
                ORDER BY vr.created_at DESC
                LIMIT %s
            """, [student_id] + existing_ids + [limit - len(rows)])
            rows += cur.fetchall()

        cur.close()
        conn.close()
        return rows
    except Exception:
        return []


def _guess_ext(res: dict) -> str:
    path = res.get("file_path", "") or res.get("s3_key", "")
    if "." in os.path.basename(path):
        return os.path.splitext(path)[1]
    return {"pdf": ".pdf", "lecture": ".mp4", "summary": ".txt"}.get(
        res.get("resource_type", ""), "")
