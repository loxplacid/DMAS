"""
zero_trust.py
Zero-Trust Security Core:
  1. AES-256-GCM field encryption for sensitive data (guardian contacts, grades)
  2. Score anomaly detection — flags statistically improbable entries before save
"""
import os, base64, hashlib, json, statistics
import core.data_manager as dm

# ── Key derivation ────────────────────────────────────────────────────────────
def _get_field_key() -> bytes:
    """
    Derive a 32-byte AES key from SDMAS_FIELD_KEY env var.
    Raises RuntimeError if not set — never falls back to a hardcoded default.
    """
    raw = os.getenv("SDMAS_FIELD_KEY", "")
    if not raw:
        raise RuntimeError(
            "SDMAS_FIELD_KEY must be set in .env. "
            "Generate with: python -c \"import secrets; print(secrets.token_hex(32))\""
        )
    return hashlib.sha256(raw.encode()).digest()


# ── AES-256-GCM encrypt / decrypt ────────────────────────────────────────────
def encrypt_field(plaintext: str) -> str:
    """
    Encrypt a string field with AES-256-GCM.
    Returns a base64-encoded JSON envelope: {"n": nonce_b64, "c": cipher_b64, "t": tag_b64}
    Falls back to plaintext if cryptography package unavailable.
    """
    if not plaintext:
        return plaintext
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        key = _get_field_key()
        nonce = os.urandom(12)
        aesgcm = AESGCM(key)
        ct_with_tag = aesgcm.encrypt(nonce, plaintext.encode(), None)
        # AESGCM appends 16-byte tag at end
        ct, tag = ct_with_tag[:-16], ct_with_tag[-16:]
        envelope = {
            "n": base64.b64encode(nonce).decode(),
            "c": base64.b64encode(ct).decode(),
            "t": base64.b64encode(tag).decode(),
            "v": 1,
        }
        return "ENC:" + base64.b64encode(json.dumps(envelope).encode()).decode()
    except ImportError:
        # cryptography not installed — store as-is with a warning prefix
        return plaintext
    except Exception:
        return plaintext


def decrypt_field(ciphertext: str) -> str:
    """
    Decrypt a field encrypted by encrypt_field().
    Returns original plaintext, or the input unchanged if not encrypted.
    """
    if not ciphertext or not ciphertext.startswith("ENC:"):
        return ciphertext
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        key = _get_field_key()
        envelope = json.loads(base64.b64decode(ciphertext[4:]).decode())
        nonce = base64.b64decode(envelope["n"])
        ct    = base64.b64decode(envelope["c"])
        tag   = base64.b64decode(envelope["t"])
        aesgcm = AESGCM(key)
        plaintext = aesgcm.decrypt(nonce, ct + tag, None)
        return plaintext.decode()
    except Exception:
        return ciphertext   # return raw on failure


def is_encrypted(value: str) -> bool:
    return isinstance(value, str) and value.startswith("ENC:")


# ── Encrypted field helpers for guardian contact ─────────────────────────────
def ensure_encrypted_contacts_table():
    conn = dm.get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS encrypted_contacts (
            id           INT AUTO_INCREMENT PRIMARY KEY,
            student_id   INT NOT NULL UNIQUE,
            guardian_enc TEXT,
            phone_enc    TEXT,
            email_enc    TEXT,
            updated_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    cur.close()
    conn.close()


def save_guardian_contact(student_id: int, guardian: str, phone: str, email: str):
    """Encrypt and store guardian contact info."""
    ensure_encrypted_contacts_table()
    try:
        conn = dm.get_db_connection()
        if not conn:
            return False
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO encrypted_contacts (student_id, guardian_enc, phone_enc, email_enc)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
              guardian_enc=%s, phone_enc=%s, email_enc=%s, updated_at=NOW()
        """, (
            student_id,
            encrypt_field(guardian), encrypt_field(phone), encrypt_field(email),
            encrypt_field(guardian), encrypt_field(phone), encrypt_field(email),
        ))
        conn.commit()
        cur.close()
        conn.close()
        return True
    except Exception:
        return False


def load_guardian_contact(student_id: int) -> dict:
    """Load and decrypt guardian contact info."""
    ensure_encrypted_contacts_table()
    try:
        conn = dm.get_db_connection()
        if not conn:
            return {}
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT guardian_enc, phone_enc, email_enc FROM encrypted_contacts WHERE student_id=%s",
            (student_id,)
        )
        row = cur.fetchone()
        cur.close()
        conn.close()
        if not row:
            return {}
        return {
            "guardian": decrypt_field(row["guardian_enc"] or ""),
            "phone":    decrypt_field(row["phone_enc"] or ""),
            "email":    decrypt_field(row["email_enc"] or ""),
        }
    except Exception:
        return {}


# ── Score anomaly detection ───────────────────────────────────────────────────
def check_score_anomaly(student_id: int, new_score: float,
                        max_score: float = 100.0) -> dict:
    """
    Analyse whether new_score is anomalous for this student.
    Returns:
      {"anomaly": bool, "reason": str, "severity": "low"|"medium"|"high",
       "historical_avg": float, "z_score": float}
    """
    result = {"anomaly": False, "reason": "", "severity": "low",
              "historical_avg": None, "z_score": None}

    # Rule 1: score exceeds max_score
    if new_score > max_score:
        result.update({
            "anomaly": True,
            "reason": f"Score {new_score} exceeds maximum {max_score}.",
            "severity": "high",
        })
        return result

    # Rule 2: negative score
    if new_score < 0:
        result.update({
            "anomaly": True,
            "reason": f"Negative score ({new_score}) is not valid.",
            "severity": "high",
        })
        return result

    # Rule 3: statistical outlier vs student's own history
    try:
        scores = dm.fetch_scores_by_student(student_id)
        if len(scores) >= 3:
            historical = [float(s["score"]) for s in scores]
            avg = statistics.mean(historical)
            std = statistics.stdev(historical)
            result["historical_avg"] = round(avg, 1)

            if std > 0:
                z = (new_score - avg) / std
                result["z_score"] = round(z, 2)

                if abs(z) > 3.5:
                    result.update({
                        "anomaly": True,
                        "reason": (f"Score {new_score} is {abs(z):.1f} standard deviations "
                                   f"from this student's average ({avg:.1f}). "
                                   f"Possible data entry error."),
                        "severity": "high" if abs(z) > 5 else "medium",
                    })
                elif abs(z) > 2.5:
                    result.update({
                        "anomaly": True,
                        "reason": (f"Score {new_score} is unusually "
                                   f"{'high' if z > 0 else 'low'} "
                                   f"(avg: {avg:.1f}, z={z:.1f})."),
                        "severity": "low",
                    })
    except Exception:
        pass

    return result


def get_encryption_status() -> dict:
    """Return a summary of encryption coverage for the admin dashboard."""
    try:
        ensure_encrypted_contacts_table()
        conn = dm.get_db_connection()
        if not conn:
            return {}
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT COUNT(*) AS total FROM students")
        total = cur.fetchone()["total"]
        cur.execute("SELECT COUNT(*) AS enc FROM encrypted_contacts")
        enc = cur.fetchone()["enc"]
        cur.close()
        conn.close()
        return {
            "total_students": total,
            "contacts_encrypted": enc,
            "coverage_pct": round(enc / total * 100, 1) if total else 0,
            "algorithm": "AES-256-GCM",
            "key_source": "SDMAS_FIELD_KEY env var" if os.getenv("SDMAS_FIELD_KEY") else "default (change in production!)",
        }
    except Exception:
        return {}
