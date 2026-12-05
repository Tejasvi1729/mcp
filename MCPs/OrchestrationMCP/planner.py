"""Deterministic, no-model delegation heuristic and work-plan store."""

from __future__ import annotations

import json
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import Settings


_WORKSTREAMS: tuple[tuple[str, tuple[str, ...], str], ...] = (
    (
        "External research",
        ("research", "current", "latest", "web", "sources", "competitors", "market"),
        "Investigate the external/current evidence needed for the request. Return concise findings with source links and uncertainties.",
    ),
    (
        "Project knowledge review",
        ("project documents", "internal docs", "our docs", "knowledge base", "rag", "repository", "codebase"),
        "Review relevant project knowledge or repository material. Return key evidence with file/source references.",
    ),
    (
        "Options and risks",
        ("compare", "alternatives", "options", "trade-offs", "tradeoffs", "risks", "pros and cons"),
        "Compare the relevant options, identify trade-offs and risks, and state the evidence behind each conclusion.",
    ),
    (
        "Implementation approach",
        ("implement", "implementation", "architecture", "design", "build", "technical plan"),
        "Develop the implementation or architecture findings relevant to the request. Identify dependencies and unresolved decisions.",
    ),
)


def _contains_signal(task: str, signals: tuple[str, ...]) -> bool:
    normalized = task.casefold()
    return any(re.search(rf"(?<!\w){re.escape(signal)}(?!\w)", normalized) for signal in signals)


def assess(task: str, settings: Settings) -> dict[str, Any]:
    normalized = task.strip()
    if not normalized:
        raise ValueError("task must not be empty.")
    if len(normalized) > settings.max_task_characters:
        raise ValueError(f"task must be {settings.max_task_characters} characters or fewer.")

    selected = [
        {"title": title, "objective": objective}
        for title, signals, objective in _WORKSTREAMS
        if _contains_signal(normalized, signals)
    ][: settings.max_workers]
    should_delegate = len(selected) >= settings.min_parallel_workstreams
    return {
        "should_delegate": should_delegate,
        "recommended_worker_count": len(selected) if should_delegate else 0,
        "max_workers": settings.max_workers,
        "reason": (
            "The task contains multiple detectable, potentially independent workstreams."
            if should_delegate
            else "The local heuristic found fewer than the configured minimum of independent workstreams; handle this in the current session or ask for a more specific plan."
        ),
        "workstreams": selected if should_delegate else [],
        "synthesis_owner": "master_session",
        "limitations": "This is a deterministic keyword heuristic, not model-based task understanding. Review the plan before delegating.",
    }


class PlanStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS plans (plan_id TEXT PRIMARY KEY, task TEXT NOT NULL, "
                "status TEXT NOT NULL, created_at TEXT NOT NULL, items_json TEXT NOT NULL)"
            )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=15)
        connection.row_factory = sqlite3.Row
        return connection

    def create(self, task: str, items: list[dict[str, str]]) -> dict[str, Any]:
        plan_id = uuid.uuid4().hex
        now = datetime.now(timezone.utc).isoformat()
        work_items = [
            {"item_id": uuid.uuid4().hex, **item, "status": "proposed", "summary": ""}
            for item in items
        ]
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO plans(plan_id, task, status, created_at, items_json) VALUES (?, ?, ?, ?, ?)",
                (plan_id, task, "open", now, json.dumps(work_items, ensure_ascii=False)),
            )
        return {"plan_id": plan_id, "task": task, "status": "open", "created_at": now, "work_items": work_items}

    def get(self, plan_id: str) -> dict[str, Any]:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM plans WHERE plan_id = ?", (plan_id,)).fetchone()
        if row is None:
            raise ValueError("Unknown plan_id.")
        return {
            "plan_id": row["plan_id"], "task": row["task"], "status": row["status"],
            "created_at": row["created_at"], "work_items": json.loads(row["items_json"]),
        }

    def update_item(self, plan_id: str, item_id: str, status: str, summary: str) -> dict[str, Any]:
        if status not in {"proposed", "running", "completed", "failed", "cancelled"}:
            raise ValueError("status must be proposed, running, completed, failed, or cancelled.")
        plan = self.get(plan_id)
        if plan["status"] != "open":
            raise ValueError("Cannot update work items in a closed plan.")
        items = plan["work_items"]
        for item in items:
            if item["item_id"] == item_id:
                item["status"] = status
                item["summary"] = summary.strip()[:4000]
                break
        else:
            raise ValueError("Unknown item_id for this plan.")
        with self._connect() as connection:
            connection.execute("UPDATE plans SET items_json = ? WHERE plan_id = ?", (json.dumps(items, ensure_ascii=False), plan_id))
        return self.get(plan_id)

    def close(self, plan_id: str) -> dict[str, Any]:
        plan = self.get(plan_id)
        with self._connect() as connection:
            connection.execute("UPDATE plans SET status = 'closed' WHERE plan_id = ?", (plan_id,))
        plan["status"] = "closed"
        return plan
