# WEB_RESEARCH_MCP_CHAT

## Shared project alignment

This chat owns the `WEB_RESEARCH_MCP` component in the `mcp` repository. Read [`PROJECT_CONTEXT.md`](PROJECT_CONTEXT.md) at the start of work and whenever shared architecture, data, specifications, or decisions may have changed. Treat it as the central source of truth shared with the master and all specialized chats. Follow [`AGENTS.md`](AGENTS.md) for repository-wide working and documentation practices.

Work independently on the task at hand. Keep component-specific design and implementation details in this document. Record decisions that affect shared architecture, data contracts, requirements, or other components in `PROJECT_CONTEXT.md` too. Component chat documents use the same opening **Shared project alignment** section, with only the component name changed.

## Component summary

- **Purpose:** Provide source-preserving, read-only web research tools for MCP clients and later RAG or answer-generation steps.
- **Status:** Initial working implementation is in `MCPs/WebResearchMCP/`; live provider/runtime validation remains pending.
- **Owner chat:** `WEB_RESEARCH_MCP_CHAT` component chat.
- **Related components:** RAG and future answer-generation/orchestration components.
- **Code locations:** `MCPs/WebResearchMCP/` contains settings, persistent state/cache, provider adapters, MCP tools, dependencies, and setup documentation.

## Responsibilities and boundaries

- **Owns:** Read-only search of general web sources via Exa, English Wikipedia search and article extracts via MediaWiki, normalization into structured source records, source provenance, local response caching, Exa usage control, and provider-specific request/retry behavior.
- **Does not own:** Final answer generation, broad HTML scraping, browser automation, writing/editing wiki content, RAG indexing, or cross-session orchestration.
- **Upstream dependencies:** MCP host configuration, `EXA_API_KEY`, configured Wikipedia User-Agent contact identity, and provider APIs.
- **Downstream dependents:** MCP clients, the local RAG pipeline, and later answer-generation/orchestration components.

## Requirements

### Functional

- `search_web(query, result_limit, optional filters)` calls Exa once per uncached query, requesting page text and highlights from Exa's Search endpoint.
- `search_wikipedia(query, result_limit)` searches the English Wikipedia Action API and returns search snippets and revision dates.
- `get_wikipedia_page(title)` retrieves a plain-text article extract, canonical page URL, page identifier, and latest revision ID/timestamp.
- Return source records with title, canonical URL, provider, useful text/snippet, and available publication/revision metadata. Do not produce final answers.
- Keep provider calls behind small `WebSearchProvider` and `WikipediaProvider` protocols so providers can be replaced without changing tool names or result records.

### Non-functional

- **Performance and capacity:** Small local workload. Per-provider timeouts and conservative result caps are configurable. Wikimedia requests are serialized by a provider lock.
- **Reliability and recovery:** Cache successful responses in SQLite. Use at most the configured number of transient retries. Do not retry Exa authentication, billing, or rate-limit failures. Honor Wikimedia Retry-After on 429/503; when a requested delay exceeds the configured wait ceiling, stop rather than retry early.
- **Security and privacy:** Read the Exa key only from `EXA_API_KEY`; never log credentials or provider response bodies. Do not read `.env`; repository `.gitignore` already ignores `.env`. Queries are sent to the selected provider. SQLite stores response text in a user-private local state directory; on POSIX the database file is set to mode 0600.
- **Accessibility/operability:** Run as a local stdio MCP subprocess. Configuration is environment-based and described in `MCPs/WebResearchMCP/README.md`.

## Architecture

- **Component design:** Thin MCP server over provider protocols, using the official Python MCP SDK. Provider adapters use direct HTTP requests through `httpx` so no provider-specific client library is required.
- **Key modules/services:** `config.py` reads environment settings; `state.py` holds SQLite caching and cross-process Exa request counters; `providers.py` implements Exa and Wikimedia adapters; `server.py` exposes the three MCP tools; package `README.md` documents setup and operation.
- **Execution and lifecycle:** MCP host launches `python -m MCPs.WebResearchMCP.server` using stdio. The SQLite database is created on startup under the platform application-state directory, unless `WEB_RESEARCH_STATE_PATH` is set. The HTTP client and provider objects are process-local.
- **External services:** Exa `POST https://api.exa.ai/search`; Wikimedia `GET https://en.wikipedia.org/w/api.php` using the Action API.
- **Failure modes and recovery:** Missing Exa key fails before a network call. Missing Wikipedia contact identity or User-Agent fails before a Wikimedia call. Errors omit provider response bodies and secrets. Invalid provider JSON, HTTP errors, budgets, and timeouts produce sanitized MCP errors. Quota/auth/billing failures do not retry.

## Data design

- **Inputs:** Query (maximum 512 characters), result limit, optional Exa include/exclude domain filters and ISO-8601 publication date filters; Wikipedia article title.
- **Outputs:** A search envelope (`query`, `provider`, `result_count`, `results`) or a single article record.
- **Schemas and entities:** Each source record contains `title`, `canonical_url`, `text`, `snippet`, and `provider`; optional `published_at`, `revised_at`, `revision_id`, `page_id`, `author`, and `source_id` are returned when available. Wikipedia search has a snippet and no full article text until `get_wikipedia_page` is called. Exa result text is returned from the same search response.
- **Validation and transformation:** Trim and require query/title; cap requested result counts; strip HTML tags and decode entities from MediaWiki search snippets; truncate returned Exa text to 12,000 characters and Wikipedia article text to its configured cap.
- **Storage, retention, and deletion:** SQLite `cache` entries expire by provider TTL. `exa_requests` records are pruned as the rolling window advances. Deleting the state file clears both cache and local counters. The SQLite state file is not encrypted.
- **Sensitive data handling:** The key is sent only as Exa's `x-api-key` header, not persisted. Provider errors exclude request/response details. Query text and returned page content are cached locally.

## Interfaces and contracts

- **APIs/events:** MCP tools over stdio: `search_web`, `search_wikipedia`, and `get_wikipedia_page`.
- **Shared contracts consumed:** MCP tool contract/schema generated from Python type hints by the official SDK.
- **Contracts exposed:** Stable source-record fields: `title`, `canonical_url`, `text`, `snippet`, `provider`, and optional provider-specific metadata. Web search returns an envelope with results.
- **Errors, retries, and timeouts:** `WEB_RESEARCH_TIMEOUT_SECONDS` sets provider timeout; `WEB_RESEARCH_MAX_RETRIES` sets retries after a transient failure; `WEB_RESEARCH_RETRY_AFTER_MAX_SECONDS` defines the longest server wait that will be followed. Exa retries timeout/transport and transient server failures only, counting each attempt against both budgets. Wikipedia retries transient transport/server failures and 429/503 with bounded delay, using Retry-After when present.
- **Compatibility/versioning:** Initial v0.1 tool names and source record shape. No version negotiation beyond MCP protocol/SDK defaults is configured.

## Technology decisions

| Area | Choice | Status | Rationale / implications |
| --- | --- | --- | --- |
| Language/framework | Python 3.14.3; official `mcp` SDK v2; stdio transport | Selected | Aligns with current local Python environment and official current SDK docs; stdio supports local MCP hosts. |
| Libraries/services | `httpx`; direct Exa and MediaWiki APIs | Selected | Reuses project environment's HTTP client and avoids provider SDK requirements; `httpx` is declared as a direct dependency. |
| Persistence | SQLite in configurable user-local state path | Selected | Shares cache and Exa rolling-window counters among same-machine processes using the same state file. Does not coordinate across machines. |
| Testing/observability | Timestamped stderr startup/result/failure logs; debug stack frames omit exception text | Implemented; SDK/provider runtime validation pending | Logs omit queries, API keys, and provider response bodies. |

## Implementation plan and status

- [x] Define component responsibilities and tool contracts.
- [x] Confirm Exa and MediaWiki API fields and align the source record with project provenance needs.
- [x] Implement the provider interfaces, MCP tools, local cache, and configurable Exa request limits.
- [x] Document setup, secret handling, limits, retries, cache, and known scope.
- [x] Place the implementation under the repository's `MCPs/` directory in its own `WebResearchMCP/` folder.
- [ ] Run live provider validation and verify behavior against representative search/page queries.
- [ ] Evaluate whether this source record should become a project-wide schema shared with future providers.

## Component decision log

| ID | Date | Decision | Rationale / impact | Status |
| --- | --- | --- | --- | --- |
| WRMCP-001 | 2026-12-02 | Use Exa `POST /search` with `contents.text` and `contents.highlights`; do not fetch each result separately. | Avoids query fan-out while providing useful evidence and provenance in one provider call. | Confirmed |
| WRMCP-002 | 2026-12-02 | Use Wikipedia Action API `list=search` for search and `prop=extracts|info|revisions` for article retrieval. | Provides snippets, plaintext, canonical URL, page ID, revision ID, and timestamp. | Confirmed |
| WRMCP-003 | 2026-12-02 | Share a structured evidence record across providers and keep retrieval separate from answer generation. | Enables downstream citation/RAG use and future provider adapters without changing the MCP tool contract. | Confirmed |
| WRMCP-004 | 2026-12-02 | Track Exa attempts and cache responses in a local SQLite state file; defaults are 5 requests per process, 30 requests per 24-hour local rolling window, and 5 results per search. | Conservative configurable controls that do not claim to match Exa quota or prices. State path must be shared to coordinate local processes. | Confirmed |
| WRMCP-005 | 2026-12-02 | Use Python MCP SDK v2 and direct HTTP via `httpx`. | SDK docs mark v2 current; direct requests keep provider-specific dependencies small. | Confirmed |

## Open questions, assumptions, and risks

- **Open questions:** Which MCP hosts will be configured first? Should the Exa budget defaults be tuned after observing actual use? Should Wikipedia language be configurable beyond English? Should result text/snippet field names become a formal cross-component contract?
- **Assumptions:** MCP clients launch one or more local server processes and can provide provider environment variables. Exa's documented `contents.text` option is used to request page text with each search.
- **Risks and mitigations:** Local budgets do not coordinate across machines; set a shared path only where a reliable shared filesystem exists, or keep account usage monitored externally. Provider responses are untrusted; consumers should preserve URLs and evaluate claims independently. Local cache can contain source content; use a private state directory and clear the SQLite file when needed.

## Change notes

- 2026-12-02: Created the component record with the first read-only Exa and English Wikipedia MCP implementation, configurable local usage controls, and provider runtime validation marked pending.
- 2026-12-05: Reconciled shared project status with the implemented server and skill. Provider API and MCP-host validation remain pending; the server remains separate from RAG ingestion.
- 2026-12-05: Expanded tool descriptions and added safe stderr diagnostics; linked the Claude Desktop guide while keeping provider runtime validation pending.
