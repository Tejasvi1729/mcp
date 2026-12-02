"""Persistent cache and shared Exa usage guard backed by SQLite."""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any


class BudgetExceeded(RuntimeError):
    """Raised before an Exa request would exceed a configured budget."""


class StateStore:
    def __init__(self, path: Path, *, window_seconds: int, max_per_run: int, max_per_window: int):
        self.path = path
        self.window_seconds = window_seconds
        self.max_per_run = max_per_run
        self.max_per_window = max_per_window
        self.run_id = uuid.uuid4().hex
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS cache (
                    cache_key TEXT PRIMARY KEY,
                    expires_at REAL NOT NULL,
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS exa_requests (
                    created_at REAL NOT NULL,
                    run_id TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS exa_requests_time_idx ON exa_requests(created_at);
                CREATE INDEX IF NOT EXISTS exa_requests_run_idx ON exa_requests(run_id, created_at);
                """
            )
        if os.name != "nt":
            # The database contains cached provider text; keep it private to this account.
            self.path.chmod(0o600)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        connection.row_factory = sqlite3.Row
        return connection

    @staticmethod
    def make_key(namespace: str, request: dict[str, Any]) -> str:
        encoded = json.dumps(request, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(f"{namespace}:{encoded}".encode("utf-8")).hexdigest()

    def get(self, key: str) -> Any | None:
        now = time.time()
        with self._connect() as connection:
            row = connection.execute(
                "SELECT payload FROM cache WHERE cache_key = ? AND expires_at > ?", (key, now)
            ).fetchone()
            if row is None:
                connection.execute("DELETE FROM cache WHERE cache_key = ? AND expires_at <= ?", (key, now))
                return None
            return json.loads(row["payload"])

    def put(self, key: str, payload: Any, ttl_seconds: int) -> None:
        now = time.time()
        encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO cache(cache_key, expires_at, payload) VALUES (?, ?, ?) "
                "ON CONFLICT(cache_key) DO UPDATE SET expires_at=excluded.expires_at, payload=excluded.payload",
                (key, now + ttl_seconds, encoded),
            )

    def reserve_exa_request(self) -> None:
        """Atomically count a billable Exa HTTP attempt across local processes."""
        now = time.time()
        cutoff = now - self.window_seconds
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            run_count = connection.execute(
                "SELECT COUNT(*) AS n FROM exa_requests WHERE run_id = ?", (self.run_id,)
            ).fetchone()["n"]
            window_count = connection.execute(
                "SELECT COUNT(*) AS n FROM exa_requests WHERE created_at >= ?", (cutoff,)
            ).fetchone()["n"]
            if run_count >= self.max_per_run:
                raise BudgetExceeded("This Web Research MCP run reached its configured Exa request limit.")
            if window_count >= self.max_per_window:
                raise BudgetExceeded("The shared local Exa time-window request limit has been reached.")
            connection.execute(
                "INSERT INTO exa_requests(created_at, run_id) VALUES (?, ?)", (now, self.run_id)
            )
            connection.execute("DELETE FROM exa_requests WHERE created_at < ?", (now - max(self.window_seconds * 2, 2_592_000),))
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
