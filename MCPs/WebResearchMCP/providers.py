"""Small provider interfaces and read-only Exa/MediaWiki implementations."""

from __future__ import annotations

import html
import json
import re
import threading
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Protocol
from urllib.parse import quote

import httpx

from .config import Settings
from .state import BudgetExceeded, StateStore


class ProviderError(RuntimeError):
    """Safe provider failure that never contains response bodies or credentials."""


class WebSearchProvider(Protocol):
    def search(self, query: str, result_limit: int, filters: dict[str, Any]) -> list[dict[str, Any]]: ...


class WikipediaProvider(Protocol):
    def search(self, query: str, result_limit: int) -> list[dict[str, Any]]: ...
    def get_page(self, title: str) -> dict[str, Any]: ...


def _retry_after(value: str | None) -> float | None:
    if not value:
        return None
    try:
        return max(0.0, float(value))
    except ValueError:
        try:
            target = parsedate_to_datetime(value)
            if target.tzinfo is None:
                target = target.replace(tzinfo=timezone.utc)
            return max(0.0, (target - datetime.now(timezone.utc)).total_seconds())
        except (TypeError, ValueError, OverflowError):
            return None


def _safe_retry_delay(header: str | None, attempt: int, settings: Settings) -> float | None:
    requested = _retry_after(header)
    if requested is not None:
        if requested > settings.retry_after_max_seconds:
            return None
        return requested
    return min(0.5 * (2**attempt), 4.0)


class ExaProvider:
    ENDPOINT = "https://api.exa.ai/search"

    def __init__(self, settings: Settings, state: StateStore):
        self._settings = settings
        self._state = state
        self._client = httpx.Client(timeout=settings.request_timeout_seconds)
        self._lock = threading.Lock()

    def search(self, query: str, result_limit: int, filters: dict[str, Any]) -> list[dict[str, Any]]:
        if not self._settings.exa_api_key:
            raise ProviderError("EXA_API_KEY is not configured; Exa search is unavailable.")
        body: dict[str, Any] = {
            "query": query,
            "type": "auto",
            "numResults": result_limit,
            # Exa search can return extracted page text and highlights without extra page requests.
            "contents": {"text": True, "highlights": True},
        }
        body.update({key: value for key, value in filters.items() if value is not None})
        key = self._state.make_key("exa-search", body)
        with self._lock:
            cached = self._state.get(key)
            if cached is not None:
                return cached
            response_data = self._request(body)
            results = []
            for item in response_data.get("results", []):
                highlights = item.get("highlights") or []
                text = item.get("text") or ""
                snippet = "\n".join(str(part) for part in highlights if part) or text[:1200]
                results.append(
                    {
                        "title": item.get("title") or "Untitled",
                        "canonical_url": item.get("url"),
                        "text": text[:12_000],
                        "snippet": snippet[:4_000],
                        "provider": "exa",
                        "published_at": item.get("publishedDate"),
                        "author": item.get("author"),
                        "source_id": item.get("id"),
                    }
                )
            self._state.put(key, results, self._settings.exa_cache_ttl_seconds)
            return results

    def _request(self, body: dict[str, Any]) -> dict[str, Any]:
        last_error = "Exa request failed."
        for attempt in range(self._settings.max_retries + 1):
            try:
                self._state.reserve_exa_request()
                response = self._client.post(
                    self.ENDPOINT,
                    headers={"x-api-key": self._settings.exa_api_key, "content-type": "application/json"},
                    json=body,
                )
            except BudgetExceeded:
                raise
            except httpx.TimeoutException:
                last_error = "Exa request timed out."
                if attempt >= self._settings.max_retries:
                    break
                time.sleep(min(0.5 * (2**attempt), 4.0))
                continue
            except httpx.TransportError:
                last_error = "Exa could not be reached."
                if attempt >= self._settings.max_retries:
                    break
                time.sleep(min(0.5 * (2**attempt), 4.0))
                continue
            if response.status_code in (401, 402, 403, 429):
                raise ProviderError(f"Exa rejected the request (HTTP {response.status_code}); no retry was made.")
            if response.status_code in (500, 502, 503, 504):
                last_error = f"Exa returned a transient HTTP {response.status_code} response."
                if attempt >= self._settings.max_retries:
                    break
                delay = _safe_retry_delay(response.headers.get("Retry-After"), attempt, self._settings)
                if delay is None:
                    break
                time.sleep(delay)
                continue
            if response.is_error:
                raise ProviderError(f"Exa request failed with HTTP {response.status_code}.")
            try:
                data = response.json()
            except (json.JSONDecodeError, ValueError):
                raise ProviderError("Exa returned an invalid JSON response.") from None
            if not isinstance(data, dict):
                raise ProviderError("Exa returned an unexpected response shape.")
            return data
        raise ProviderError(last_error)


class WikimediaProvider:
    ENDPOINT = "https://en.wikipedia.org/w/api.php"

    def __init__(self, settings: Settings, state: StateStore):
        self._settings = settings
        self._state = state
        self._client = httpx.Client(timeout=settings.request_timeout_seconds)
        self._lock = threading.Lock()

    def search(self, query: str, result_limit: int) -> list[dict[str, Any]]:
        params = {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "srlimit": result_limit,
            "srprop": "snippet|timestamp",
            "format": "json",
            "formatversion": "2",
        }
        key = self._state.make_key("wikipedia-search", params)
        with self._lock:
            cached = self._state.get(key)
            if cached is not None:
                return cached
            data = self._request(params)
            results = []
            for item in data.get("query", {}).get("search", []):
                snippet = html.unescape(re.sub(r"<[^>]*>", "", item.get("snippet", "")))
                title = item.get("title") or "Untitled"
                results.append(
                    {
                        "title": title,
                        "canonical_url": "https://en.wikipedia.org/wiki/" + quote(title.replace(" ", "_"), safe="()/:"),
                        "text": "",
                        "snippet": snippet,
                        "provider": "wikimedia",
                        "revised_at": item.get("timestamp"),
                    }
                )
            self._state.put(key, results, self._settings.wikipedia_cache_ttl_seconds)
            return results

    def get_page(self, title: str) -> dict[str, Any]:
        params = {
            "action": "query",
            "prop": "extracts|info|revisions",
            "titles": title,
            "explaintext": "1",
            "inprop": "url",
            "rvprop": "ids|timestamp",
            "rvslots": "main",
            "format": "json",
            "formatversion": "2",
        }
        key = self._state.make_key("wikipedia-page", params)
        with self._lock:
            cached = self._state.get(key)
            if cached is not None:
                return cached
            data = self._request(params)
            pages = data.get("query", {}).get("pages", [])
            if not pages or pages[0].get("missing") is not None:
                raise ProviderError("Wikipedia page was not found.")
            page = pages[0]
            revision = (page.get("revisions") or [{}])[0]
            text = page.get("extract") or ""
            result = {
                "title": page.get("title") or title,
                "canonical_url": (page.get("fullurl") or "").replace(" ", "_"),
                "text": text[: self._settings.wikipedia_max_text_chars],
                "snippet": text[:1200],
                "provider": "wikimedia",
                "revised_at": revision.get("timestamp"),
                "revision_id": revision.get("revid"),
                "page_id": page.get("pageid"),
            }
            self._state.put(key, result, self._settings.wikipedia_cache_ttl_seconds)
            return result

    def _request(self, params: dict[str, Any]) -> dict[str, Any]:
        try:
            user_agent = self._settings.require_wikipedia_user_agent()
        except ValueError as error:
            raise ProviderError(str(error)) from None
        last_error = "Wikimedia request failed."
        for attempt in range(self._settings.max_retries + 1):
            try:
                response = self._client.get(self.ENDPOINT, params=params, headers={"User-Agent": user_agent})
            except httpx.TimeoutException:
                last_error = "Wikimedia request timed out."
                if attempt >= self._settings.max_retries:
                    break
                time.sleep(min(0.5 * (2**attempt), 4.0))
                continue
            except httpx.TransportError:
                last_error = "Wikimedia could not be reached."
                if attempt >= self._settings.max_retries:
                    break
                time.sleep(min(0.5 * (2**attempt), 4.0))
                continue
            if response.status_code in (429, 503):
                last_error = f"Wikimedia requested a pause (HTTP {response.status_code})."
                if attempt >= self._settings.max_retries:
                    break
                delay = _safe_retry_delay(response.headers.get("Retry-After"), attempt, self._settings)
                if delay is None:
                    last_error += " Retry-After exceeds the configured wait ceiling; no early retry was made."
                    break
                time.sleep(delay)
                continue
            if response.status_code in (500, 502, 504):
                last_error = f"Wikimedia returned a transient HTTP {response.status_code} response."
                if attempt >= self._settings.max_retries:
                    break
                time.sleep(min(0.5 * (2**attempt), 4.0))
                continue
            if response.is_error:
                raise ProviderError(f"Wikimedia request failed with HTTP {response.status_code}.")
            try:
                data = response.json()
            except (json.JSONDecodeError, ValueError):
                raise ProviderError("Wikimedia returned an invalid JSON response.") from None
            if not isinstance(data, dict) or "error" in data:
                raise ProviderError("Wikimedia returned an unexpected API response.")
            return data
        raise ProviderError(last_error)
