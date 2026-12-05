"""MCP tools for source-preserving, read-only web research."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from mcp.server import MCPServer

from MCPs.logging_utils import configure_logger, logged_tool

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
logger = configure_logger("web_research")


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
@logged_tool(logger, "search_web")
def search_web(
    query: str,
    result_limit: int = 5,
    include_domains: list[str] | None = None,
    exclude_domains: list[str] | None = None,
    start_published_date: str | None = None,
    end_published_date: str | None = None,
) -> dict[str, Any]:
    """Search Exa once and return ranked source records with extracted text and provenance.

    Use this for current web information. A single Exa request may return up to the configured
    result cap; provider quotas, cache, and rolling-window limits are enforced by the server.
    Domain filters accept up to 10 domains each. Date filters must be ISO-8601 timestamps.
    """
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
    logger.info("search_web completed; result_count=%d", len(results))
    return {"query": normalized, "provider": "exa", "result_count": len(results), "results": results}


@mcp.tool()
@logged_tool(logger, "search_wikipedia")
def search_wikipedia(query: str, result_limit: int = 5) -> dict[str, Any]:
    """Search English Wikipedia and return snippets, canonical URLs, and revision timestamps.

    Search is read-only and rate-limited. Use get_wikipedia_page with a returned title to retrieve
    a bounded article extract; cite the canonical URL and revision metadata in downstream answers.
    """
    normalized = _validate_query(query)
    limit = _limit(result_limit, settings.wikipedia_max_results)
    try:
        results = wikimedia.search(normalized, limit)
    except ProviderError as error:
        raise ValueError(str(error)) from None
    logger.info("search_wikipedia completed; result_count=%d", len(results))
    return {
        "query": normalized,
        "provider": "wikimedia",
        "result_count": len(results),
        "results": results,
    }


@mcp.tool()
@logged_tool(logger, "get_wikipedia_page")
def get_wikipedia_page(title: str) -> dict[str, Any]:
    """Retrieve one English Wikipedia article extract with canonical URL and revision metadata.

    Supply an article title, preferably from search_wikipedia. The returned extract is bounded by
    WIKIPEDIA_MAX_TEXT_CHARS and is source material; preserve its URL and revision metadata.
    """
    normalized = _validate_query(title)
    try:
        result = wikimedia.get_page(normalized)
    except ProviderError as error:
        raise ValueError(str(error)) from None
    logger.info("get_wikipedia_page completed; page_found=true")
    return result


def main() -> None:
    """Run this local MCP server over stdio."""
    logger.info("Starting Web Research MCP over stdio.")
    mcp.run()


if __name__ == "__main__":
    main()
