"""SQLite-backed execution history store — searchable, persistent, cheap."""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("AI.Runtime.Storage.History")


class HistoryStore:
    """Thread-safe SQLite store for pipeline execution history.

    Every pipeline tick is recorded here, enabling search, reporting, and
    resume-from-interruption logic.
    """

    def __init__(self, db_path: Optional[str] = None) -> None:
        self._db_path = db_path or str(
            Path(__file__).resolve().parent.parent / "history.db"
        )
        self._lock = threading.Lock()
        self._init_db()

    # ── Public API ──────────────────────────────────────────────────────────

    def record_execution(
        self,
        task_id: str,
        stage: str,
        state: str,
        duration_ms: int,
        prompt_hash: str,
        provider: str,
        model: str,
        token_usage: Dict[str, int],
        files: List[str],
        summary: str,
        cost: float = 0.0,
    ) -> int:
        """Insert a new execution record. Returns the row id."""
        with self._lock:
            self._cur.execute(
                """INSERT INTO execution_history
                   (task_id, stage, state, duration_ms, prompt_hash,
                    provider, model, token_usage, files, summary, timestamp, cost)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    task_id,
                    stage,
                    state,
                    duration_ms,
                    prompt_hash,
                    provider,
                    model,
                    json.dumps(token_usage),
                    json.dumps(files),
                    summary,
                    datetime.now(timezone.utc).isoformat(),
                    cost,
                ),
            )
            self._conn.commit()
            row_id = self._cur.lastrowid
            logger.debug("Recorded execution #%d: %s / %s", row_id, task_id, stage)
            return row_id

    def get_executions(
        self,
        task_id: Optional[str] = None,
        stage: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Query execution history with optional filters."""
        query = "SELECT * FROM execution_history WHERE 1=1"
        params: List[Any] = []

        if task_id:
            query += " AND task_id = ?"
            params.append(task_id)
        if stage:
            query += " AND stage = ?"
            params.append(stage)

        query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)

        with self._lock:
            rows = self._cur.execute(query, params).fetchall()

        return [self._row_to_dict(r) for r in rows]

    def search(self, query_text: str) -> List[Dict[str, Any]]:
        """Search execution summaries for *query_text*."""
        with self._lock:
            rows = self._cur.execute(
                "SELECT * FROM execution_history WHERE summary LIKE ?"
                " ORDER BY id DESC LIMIT 100",
                (f"%{query_text}%",),
            ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def get_stats(self) -> Dict[str, Any]:
        """Aggregate stats across all executions."""
        with self._lock:
            row = self._cur.execute(
                """SELECT COUNT(*)                       AS total_executions,
                           COALESCE(AVG(duration_ms), 0)  AS avg_duration_ms,
                           COALESCE(SUM(json_extract(token_usage, '$.total_tokens')), 0)
                                                           AS total_tokens,
                           COALESCE(SUM(cost), 0)         AS total_cost
                    FROM execution_history"""
            ).fetchone()
        return self._row_to_dict(row) if row else {}

    def get_last_execution(self, task_id: str, stage: str) -> Optional[Dict[str, Any]]:
        """Return the most recent execution for a given task+stage, or None."""
        with self._lock:
            row = self._cur.execute(
                "SELECT * FROM execution_history WHERE task_id=? AND stage=?"
                " ORDER BY id DESC LIMIT 1",
                (task_id, stage),
            ).fetchone()
        return self._row_to_dict(row) if row else None

    # ── Internal ────────────────────────────────────────────────────────────

    def _init_db(self) -> None:
        """Create the database and table if they don't exist."""
        self._conn = sqlite3.connect(self._db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._cur = self._conn.cursor()
        self._cur.execute(
            """CREATE TABLE IF NOT EXISTS execution_history (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id         TEXT,
                stage           TEXT,
                state           TEXT,
                duration_ms     INTEGER,
                prompt_hash     TEXT,
                provider        TEXT,
                model           TEXT,
                token_usage     TEXT,
                files           TEXT,
                summary         TEXT,
                timestamp       TEXT,
                cost            REAL
            )"""
        )
        self._conn.commit()
        logger.info("History store initialised at %s", self._db_path)

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
        """Convert a sqlite3.Row to a plain dict, parsing JSON fields."""
        d = dict(row)
        for json_field in ("token_usage", "files"):
            if isinstance(d.get(json_field), str):
                try:
                    d[json_field] = json.loads(d[json_field])
                except (json.JSONDecodeError, TypeError):
                    pass
        return d
