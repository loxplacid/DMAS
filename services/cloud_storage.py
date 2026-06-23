"""
cloud_storage.py — AWS S3 file storage with automatic local fallback.

If AWS credentials are not configured, all operations fall back to a local
`uploads/` folder inside the project directory so the app works without AWS.
"""
import os
import shutil
import datetime

# ── Config from environment ───────────────────────────────────────────────────
_BUCKET   = os.getenv("AWS_S3_BUCKET", "")
_KEY_ID   = os.getenv("AWS_ACCESS_KEY_ID", "")
_SECRET   = os.getenv("AWS_SECRET_ACCESS_KEY", "")
_REGION   = os.getenv("AWS_REGION", "ap-south-1")
_PREFIX   = os.getenv("AWS_S3_PREFIX", "sdmas/content/")
_LOCAL    = os.path.join(os.getcwd(), "uploads")

# ── S3 client (lazy) ──────────────────────────────────────────────────────────
_s3 = None

def _get_s3():
    global _s3
    if _s3 is not None:
        return _s3
    if not (_BUCKET and _KEY_ID and _SECRET):
        return None
    try:
        import boto3
        _s3 = boto3.client(
            "s3",
            region_name=_REGION,
            aws_access_key_id=_KEY_ID,
            aws_secret_access_key=_SECRET,
        )
        return _s3
    except Exception:
        return None

def _use_s3():
    return _get_s3() is not None

def _local_path(key: str) -> str:
    safe = key.replace("/", os.sep)
    return os.path.join(_LOCAL, safe)

# ── Public API ────────────────────────────────────────────────────────────────

def upload_file(local_path: str, subject_id: int, filename: str) -> dict:
    """
    Upload a file to S3 (or local fallback).
    Returns {"ok": True, "key": s3_key, "url": url, "backend": "s3"|"local"}
    or      {"ok": False, "error": str}
    """
    ts   = datetime.datetime.utcnow().strftime("%Y%m%d%H%M%S")
    key  = f"{_PREFIX}subject_{subject_id}/{ts}_{filename}"

    s3 = _get_s3()
    if s3:
        try:
            s3.upload_file(local_path, _BUCKET, key)
            url = f"https://{_BUCKET}.s3.{_REGION}.amazonaws.com/{key}"
            return {"ok": True, "key": key, "url": url, "backend": "s3"}
        except Exception as e:
            return {"ok": False, "error": str(e)}
    else:
        dest = _local_path(key)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy2(local_path, dest)
        return {"ok": True, "key": key, "url": dest, "backend": "local"}


def download_file(key: str, dest_path: str) -> dict:
    """
    Download a file from S3 (or local fallback) to dest_path.
    Returns {"ok": True} or {"ok": False, "error": str}
    """
    s3 = _get_s3()
    if s3:
        try:
            os.makedirs(os.path.dirname(dest_path), exist_ok=True)
            s3.download_file(_BUCKET, key, dest_path)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}
    else:
        src = _local_path(key)
        if not os.path.exists(src):
            return {"ok": False, "error": "File not found locally"}
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        shutil.copy2(src, dest_path)
        return {"ok": True}


def delete_file(key: str) -> dict:
    """Delete a file from S3 or local fallback."""
    s3 = _get_s3()
    if s3:
        try:
            s3.delete_object(Bucket=_BUCKET, Key=key)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}
    else:
        path = _local_path(key)
        try:
            os.remove(path)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}


def presigned_url(key: str, expires: int = 3600) -> str | None:
    """
    Return a presigned S3 URL valid for `expires` seconds.
    Returns None if using local fallback (caller should use key as path).
    """
    s3 = _get_s3()
    if s3:
        try:
            return s3.generate_presigned_url(
                "get_object",
                Params={"Bucket": _BUCKET, "Key": key},
                ExpiresIn=expires,
            )
        except Exception:
            return None
    return None


def backend_label() -> str:
    return "AWS S3" if _use_s3() else "Local Storage"
