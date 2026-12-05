"""Configuration for the local orchestration planner."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


CONFIG_PATH = Path(__file__).with_name("config.json")


def _default_state_path() -> Path:
    if sys.platform == "win32":
        root = Path(os.getenv("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        root = Path(os.getenv("XDG_STATE_HOME", Path.home() / ".local" / "state"))
    return root / "MCPBusinessWorkflowKit" / "OrchestrationMCP" / "plans.sqlite3"


@dataclass(frozen=True, slots=True)
class Settings:
    max_workers: int = 4
    min_parallel_workstreams: int = 2
    max_task_characters: int = 12_000
    state_path: Path = _default_state_path()

    @classmethod
    def load(cls) -> "Settings":
        try:
            data: dict[str, Any] = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except FileNotFoundError:
            data = {}
        except (OSError, json.JSONDecodeError) as error:
            raise ValueError(f"Could not read orchestration config at {CONFIG_PATH}: {error}") from error

        settings = cls(
            max_workers=int(data.get("max_workers", 4)),
            min_parallel_workstreams=int(data.get("min_parallel_workstreams", 2)),
            max_task_characters=int(data.get("max_task_characters", 12_000)),
            state_path=Path(os.getenv("ORCHESTRATION_STATE_PATH", "")).expanduser()
            if os.getenv("ORCHESTRATION_STATE_PATH")
            else Path(data.get("state_path") or _default_state_path()).expanduser(),
        )
        if not 2 <= settings.max_workers <= 12:
            raise ValueError("max_workers must be between 2 and 12.")
        if not 2 <= settings.min_parallel_workstreams <= settings.max_workers:
            raise ValueError("min_parallel_workstreams must be between 2 and max_workers.")
        if not 100 <= settings.max_task_characters <= 50_000:
            raise ValueError("max_task_characters must be between 100 and 50000.")
        return settings
