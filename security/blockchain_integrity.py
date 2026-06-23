"""
blockchain_integrity.py
Tamper-proof grade records using a SHA-256 hash chain.
Each block = {index, timestamp, data_hash, prev_hash, block_hash}
Stored in DB table `integrity_chain`. Verification detects any DB tampering.
"""
import hashlib
import json
import datetime
import core.data_manager as dm


# ── DB setup ──────────────────────────────────────────────────────────────────
def ensure_chain_table():
    conn = dm.get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS integrity_chain (
            id          INT AUTO_INCREMENT PRIMARY KEY,
            block_index INT NOT NULL,
            timestamp   VARCHAR(32) NOT NULL,
            data_hash   VARCHAR(64) NOT NULL,
            prev_hash   VARCHAR(64) NOT NULL,
            block_hash  VARCHAR(64) NOT NULL,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    cur.close()
    conn.close()


# ── Hashing helpers ───────────────────────────────────────────────────────────
def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _hash_scores() -> str:
    """Compute a deterministic hash of the entire scores table."""
    try:
        conn = dm.get_db_connection()
        if not conn:
            return _sha256("empty")
        cur = conn.cursor()
        cur.execute("""
            SELECT student_id, exam_id, score, max_score
            FROM scores ORDER BY student_id, exam_id
        """)
        rows = cur.fetchall()
        cur.close()
        conn.close()
        payload = json.dumps(rows, default=str, sort_keys=True)
        return _sha256(payload)
    except Exception:
        return _sha256("error")


def _get_last_block():
    try:
        conn = dm.get_db_connection()
        if not conn:
            return None
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT * FROM integrity_chain
            ORDER BY block_index DESC LIMIT 1
        """)
        row = cur.fetchone()
        cur.close()
        conn.close()
        return row
    except Exception:
        return None


# ── Public API ────────────────────────────────────────────────────────────────
def seal_grades() -> dict:
    """
    Create a new block sealing the current state of the scores table.
    Returns the new block dict.
    """
    ensure_chain_table()
    last = _get_last_block()
    index = (last["block_index"] + 1) if last else 0
    prev_hash = last["block_hash"] if last else _sha256("genesis")
    timestamp = datetime.datetime.utcnow().isoformat()
    data_hash = _hash_scores()

    raw = f"{index}{timestamp}{data_hash}{prev_hash}"
    block_hash = _sha256(raw)

    try:
        conn = dm.get_db_connection()
        if not conn:
            return {}
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO integrity_chain
              (block_index, timestamp, data_hash, prev_hash, block_hash)
            VALUES (%s, %s, %s, %s, %s)
        """, (index, timestamp, data_hash, prev_hash, block_hash))
        conn.commit()
        cur.close()
        conn.close()
    except Exception:
        pass

    return {
        "index": index,
        "timestamp": timestamp,
        "data_hash": data_hash,
        "prev_hash": prev_hash,
        "block_hash": block_hash,
    }


def verify_chain() -> dict:
    """
    Verify the entire chain AND check current DB state against latest block.
    Returns {valid: bool, blocks: int, tampered: bool, message: str}
    """
    ensure_chain_table()
    try:
        conn = dm.get_db_connection()
        if not conn:
            return {"valid": False, "blocks": 0, "tampered": False,
                    "message": "DB connection failed"}
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM integrity_chain ORDER BY block_index ASC")
        chain = cur.fetchall()
        cur.close()
        conn.close()
    except Exception as e:
        return {"valid": False, "blocks": 0, "tampered": False, "message": str(e)}

    if not chain:
        return {"valid": True, "blocks": 0, "tampered": False,
                "message": "No blocks yet. Seal grades first."}

    # 1. Verify internal chain integrity
    genesis_prev = _sha256("genesis")
    for i, block in enumerate(chain):
        expected_prev = genesis_prev if i == 0 else chain[i - 1]["block_hash"]
        if block["prev_hash"] != expected_prev:
            return {"valid": False, "blocks": len(chain), "tampered": True,
                    "message": f"Chain broken at block #{block['block_index']}"}
        raw = (f"{block['block_index']}{block['timestamp']}"
               f"{block['data_hash']}{block['prev_hash']}")
        if _sha256(raw) != block["block_hash"]:
            return {"valid": False, "blocks": len(chain), "tampered": True,
                    "message": f"Block #{block['block_index']} hash mismatch — tampered!"}

    # 2. Compare current DB state to latest sealed hash
    current_hash = _hash_scores()
    latest_hash = chain[-1]["data_hash"]
    if current_hash != latest_hash:
        return {
            "valid": False, "blocks": len(chain), "tampered": True,
            "message": (
                "⚠️ GRADE DATA HAS BEEN MODIFIED since last seal!\n"
                f"Sealed hash:  {latest_hash[:16]}…\n"
                f"Current hash: {current_hash[:16]}…"
            )
        }

    return {
        "valid": True, "blocks": len(chain), "tampered": False,
        "message": (
            f"✅ All {len(chain)} block(s) verified.\n"
            f"Grade data matches sealed hash.\n"
            f"Latest block: #{chain[-1]['block_index']} "
            f"({chain[-1]['timestamp'][:16]})"
        )
    }


def get_chain_summary() -> list:
    """Return last 10 blocks for display."""
    ensure_chain_table()
    try:
        conn = dm.get_db_connection()
        if not conn:
            return []
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT block_index, timestamp, data_hash, block_hash
            FROM integrity_chain ORDER BY block_index DESC LIMIT 10
        """)
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return rows
    except Exception:
        return []
