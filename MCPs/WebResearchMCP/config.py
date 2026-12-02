"""Environment-backed settings for the Web Research MCP server."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path


def _state_path() -> Path:
    configured = os.getenv("WEB_RESEARCH_STATE_PATH")
    if configured:
        return Path(configured).expanduser()
    if sys.platform == "win32":
        root = Path(os.getenv("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        root = Path(os.getenv("XDG_STATE_HOME", Path.home() / ".local" / "state"))
    return root / "MCPBusinessWorkflowKit" / "WebResearchMCP" / "state.sqlite3"


@dataclass(frozen=True, slots=True)
class Settings:
    exa_api_key: str
    exa_max_requests_per_run: int = 5
    exa_max_requests_per_window: int = 30
    exa_window_seconds: int = 86_400
    exa_max_results: int = 5
    exa_cache_ttl_seconds: int = 900
    wikipedia_cache_ttl_seconds: int = 21_600
    wikipedia_max_results: int = 10
    wikipedia_max_text_chars: int = 30_000
    request_timeout_seconds: float = 20.0
    max_retries: int = 2
    retry_after_max_seconds: int = 30
    wikipedia_contact_email: str = ""
    wikipedia_user_agent: str = ""
    state_path: Path = Path("state.sqlite3")

    @classmethod
    def from_environment(cls) -> "Settings":
        """Load settings without reading or printing local secret files."""
        settings = cls(
            exa_api_key=os.getenv("EXA_API_KEY", "").strip(),
            exa_max_requests_per_run=int(os.getenv("EXA_MAX_REQUESTS_PER_RUN", "5")),
            exa_max_requests_per_window=int(os.getenv("EXA_MAX_REQUESTS_PER_WINDOW", "30")),
            exa_window_seconds=int(os.getenv("EXA_WINDOW_SECONDS", "86400")),
            exa_max_results=int(os.getenv("EXA_MAX_RESULTS", "5")),
            exa_cache_ttl_seconds=int(os.getenv("EXA_CACHE_TTL_SECONDS", "900")),
            wikipedia_cache_ttl_seconds=int(os.getenv("WIKIPEDIA_CACHE_TTL_SECONDS", "21600")),
            wikipedia_max_results=int(os.getenv("WIKIPEDIA_MAX_RESULTS", "10")),
            wikipedia_max_text_chars=int(os.getenv("WIKIPEDIA_MAX_TEXT_CHARS", "30000")),
            request_timeout_seconds=float(os.getenv("WEB_RESEARCH_TIMEOUT_SECONDS", "20")),
            max_retries=int(os.getenv("WEB_RESEARCH_MAX_RETRIES", "2")),
            retry_after_max_seconds=int(os.getenv("WEB_RESEARCH_RETRY_AFTER_MAX_SECONDS", "30")),
            wikipedia_contact_email=os.getenv("WIKIPEDIA_CONTACT_EMAIL", "").strip(),
            wikipedia_user_agent=os.getenv("WIKIPEDIA_USER_AGENT", "").strip(),
            state_path=_state_path(),
        )
        positive = {
            "EXA_MAX_REQUESTS_PER_RUN": settings.exa_max_requests_per_run,
            "EXA_MAX_REQUESTS_PER_WINDOW": settings.exa_max_requests_per_window,
            "EXA_WINDOW_SECONDS": settings.exa_window_seconds,
            "EXA_MAX_RESULTS": settings.exa_max_results,
            "EXA_CACHE_TTL_SECONDS": settings.exa_cache_ttl_seconds,
            "WIKIPEDIA_CACHE_TTL_SECONDS": settings.wikipedia_cache_ttl_seconds,
            "WIKIPEDIA_MAX_RESULTS": settings.wikipedia_max_results,
            "WIKIPEDIA_MAX_TEXT_CHARS": settings.wikipedia_max_text_chars,
            "WEB_RESEARCH_TIMEOUT_SECONDS": settings.request_timeout_seconds,
        }
        if any(value <= 0 for value in positive.values()):
            raise ValueError("Web Research MCP limits and timeout settings must be positive.")
        if settings.max_retries < 0 or settings.retry_after_max_seconds < 0:
            raise ValueError("Retry settings cannot be negative.")
        return settings

    def require_wikipedia_user_agent(self) -> str:
        """Return the configured project identity or fail before a request."""
        if self.wikipedia_user_agent:
            lowered = self.wikipedia_user_agent.lower()
            if "web research mcp" not in lowered or "contact" not in lowered:
                raise ValueError(
                    "WIKIPEDIA_USER_AGENT must identify Web Research MCP and include contact information."
                )
            return self.wikipedia_user_agent
        if not self.wikipedia_contact_email:
            raise ValueError(
                "Configure WIKIPEDIA_CONTACT_EMAIL or WIKIPEDIA_USER_AGENT before using Wikipedia."
            )
        return (
            "MCP Business Workflow Kit Web Research MCP/0.1 "
            f"(contact: {self.wikipedia_contact_email})"
        )
