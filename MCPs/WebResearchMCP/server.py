"""MCP tools for source-preserving, read-only web research."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from mcp.server import MCPServer

from .config import Settings
from .providers import ExaProvider, ProviderError, WikimediaProvider
from .state import BudgetExceeded, StateStore


settings = Settings.from_environment()
state = StateStore(
    settings.state_path,
    window_seconds=settings.exa_window_seconds,
    max_per_run=settings.exa_max_requests_per_run,
    max_per_window=settings.exa_max_requests_per_window,
)
exa = ExaProvider(settings, state)
wikimedia = WikimediaProvider(settings, state)

mcp = MCPServer("Web Research MCP")


def _validate_query(query: str) -> str:
    normalized = query.strip()
    if not normalized:
        raise ValueError("query must not be empty.")
    if len(normalized) > 512:
        raise ValueError("query must be 512 characters or fewer.")
    return normalized


def _limit(result_limit: int, configured_max: int) -> int:
    if result_limit < 1:
        raise ValueError("result_limit must be at least 1.")
    return min(result_limit, configured_max)


@mcp.tool()
def search_web(
    query: str,
    result_limit: int = 5,
    include_domains: list[str] | None = None,
    exclude_domains: list[str] | None = None,
    start_published_date: str | None = None,
    end_published_date: str | None = None,
) -> dict[str, Any]:
    """Search the web once with Exa and return ranked sources with page text and provenance."""
    normalized = _validate_query(query)
    limit = _limit(result_limit, settings.exa_max_results)
    for date_value in (start_published_date, end_published_date):
        if date_value is not None:
            try:
                datetime.fromisoformat(date_value.replace("Z", "+00:00"))
            except ValueError:
                raise ValueError("Publication date filters must be ISO-8601 date-time strings.") from None
    for domains in (include_domains, exclude_domains):
        if domains is not None and len(domains) > 10:
            raise ValueError("Each domain filter accepts at most 10 entries.")
    filters: dict[str, Any] = {
        "includeDomains": include_domains,
        "excludeDomains": exclude_domains,
        "startPublishedDate": start_published_date,
        "endPublishedDate": end_published_date,
    }
    try:
        results = exa.search(normalized, limit, filters)
    except (ProviderError, BudgetExceeded) as error:
        raise ValueError(str(error)) from None
    return {"query": normalized, "provider": "exa", "result_count": len(results), "results": results}


@mcp.tool()
def search_wikipedia(query: str, result_limit: int = 5) -> dict[str, Any]:
    """Search English Wikipedia and return result snippets, canonical URLs, and revision dates."""
    normalized = _validate_query(query)
    limit = _limit(result_limit, settings.wikipedia_max_results)
    try:
        results = wikimedia.search(normalized, limit)
    except ProviderError as error:
        raise ValueError(str(error)) from None
    return {
        "query": normalized,
        "provider": "wikimedia",
        "result_count": len(results),
        "results": results,
    }


@mcp.tool()
def get_wikipedia_page(title: str) -> dict[str, Any]:
    """Retrieve an English Wikipedia article extract with its canonical URL and revision metadata."""
    normalized = _validate_query(title)
    try:
        return wikimedia.get_page(normalized)
    except ProviderError as error:
        raise ValueError(str(error)) from None


def main() -> None:
    """Run this local MCP server over stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
