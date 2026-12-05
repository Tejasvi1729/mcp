# Web Research MCP

A small, local, read-only MCP server for web research. `search_web` uses Exa's single `POST /search` endpoint with page text and highlights; `search_wikipedia` and `get_wikipedia_page` use the English Wikipedia MediaWiki Action API. Tools return source records with provider, title, canonical URL, useful text or snippet, and available publication or revision metadata. The server retrieves evidence only and does not generate final answers.

## Setup

From the repository root in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r MCPs\WebResearchMCP\requirements.txt
$env:EXA_API_KEY = 'your-key-from-your-secret-manager'
$env:WIKIPEDIA_CONTACT_EMAIL = 'you@example.org'
.\.venv\Scripts\python.exe -m MCPs.WebResearchMCP.server
```

Supply `EXA_API_KEY` through the host's environment or the project's established secret manager. Never put the key in source, MCP tool arguments, logs, or a committed settings file. The repository ignores `.env`; if using one locally, confirm that it remains ignored before creating it. This server does not load `.env` automatically. Wikipedia requires a meaningful identifying User-Agent with contact information: configure `WIKIPEDIA_CONTACT_EMAIL`, or set `WIKIPEDIA_USER_AGENT` to a string that identifies Web Research MCP and includes contact information. No Exa key is needed for Wikipedia tools.

### Persist the Exa key for your Windows user

To save the key as a user-level Windows environment variable, run this once in PowerShell, replacing the placeholder with your key:

```powershell
[Environment]::SetEnvironmentVariable('EXA_API_KEY', 'your-actual-key', 'User')
```

Windows stores this under your user environment settings and supplies it to newly launched processes. Close and reopen PowerShell or restart the MCP host after setting it; processes that were already running will not receive the new value. Then launch the server as usual:

```powershell
.\.venv\Scripts\python.exe -m MCPs.WebResearchMCP.server
```

To check that a new PowerShell session can see the variable without displaying the key:

```powershell
if ($env:EXA_API_KEY) { 'EXA_API_KEY is available' } else { 'EXA_API_KEY is missing' }
```

For a temporary setting that lasts only for the current PowerShell window, use `$env:EXA_API_KEY = 'your-actual-key'` before launching the server.

The server uses stdio, which lets an MCP host launch it as a child process. Configure the host to run the command above and pass the two environment variables in that host's environment. The `mcp` dependency is the official MCP Python SDK; `httpx` is used for provider HTTP requests. No Exa-specific SDK is needed.

For Claude Desktop on Windows, use the repository's [Claude Desktop guide](../../CLAUDE_DESKTOP_GUIDE.md), which configures all three project MCPs through a working-directory-independent launcher.

## Limits, caching, and retries

The defaults are deliberately conservative and are controls, not assumptions about provider quotas or prices:

| Setting | Default | Purpose |
| --- | ---: | --- |
| `EXA_MAX_REQUESTS_PER_RUN` | `5` | Maximum Exa HTTP attempts for one server process, including retries |
| `EXA_MAX_REQUESTS_PER_WINDOW` | `30` | Maximum Exa HTTP attempts in the shared local rolling window |
| `EXA_WINDOW_SECONDS` | `86400` | Rolling-window length in seconds |
| `EXA_MAX_RESULTS` | `5` | Maximum results returned by one Exa tool call |
| `EXA_CACHE_TTL_SECONDS` | `900` | Exa response cache lifetime |
| `WIKIPEDIA_MAX_RESULTS` | `10` | Maximum Wikipedia search results |
| `WIKIPEDIA_MAX_TEXT_CHARS` | `30000` | Maximum article text returned |
| `WIKIPEDIA_CACHE_TTL_SECONDS` | `21600` | Wikipedia response cache lifetime |
| `WEB_RESEARCH_TIMEOUT_SECONDS` | `20` | Per-request HTTP timeout |
| `WEB_RESEARCH_MAX_RETRIES` | `2` | Maximum retries after the initial transient failure |
| `WEB_RESEARCH_RETRY_AFTER_MAX_SECONDS` | `30` | Retry-After values above this are surfaced without an early retry |

Override values in the MCP server's environment. Usage counters and cached provider responses are stored in a local SQLite file at the platform's application-state directory; set `WEB_RESEARCH_STATE_PATH` to choose a shared location. Processes on the same machine using the same state path share the rolling Exa budget and cache. Separate machines or different state paths do not share counters. Cached repeats do not make provider calls. Exa 401/402/403/429 failures are not retried; transient transport/server failures use bounded retry. Wikipedia requests are serialized, cached, identify this project in their User-Agent, and honor 429/503 Retry-After. The retry wait ceiling prevents a tool call from sleeping indefinitely; a longer requested wait is returned as an error without retrying early.

SQLite cache contents include returned article/search text and should be kept in a user-private local state directory. Exa keys are read from `EXA_API_KEY` and are not stored in SQLite.

## Tool contract

- `search_web(query, result_limit=5, include_domains?, exclude_domains?, start_published_date?, end_published_date?)`
- `search_wikipedia(query, result_limit=5)`
- `get_wikipedia_page(title)`

Result limits are capped by configuration. Web filters map to Exa's documented domain and publication-date filters. URLs and provider metadata are preserved for citation by later RAG or answer-generation components.

## Diagnostics

The server writes timestamped startup, result-count, and failure events to stderr. Validation and provider failures retain safe, actionable descriptions; unexpected errors are returned with a log-location hint. Logs do not include queries, API keys, or provider response bodies. Set `MCP_LOG_LEVEL=DEBUG` in the server environment to include stack frames without exception text.

## Status and limits

Implementation is present. Runtime connection to the MCP SDK or live Exa/Wikipedia APIs has not been validated here: install the documented requirements and configure credentials/contact through the host environment before runtime validation. Search is limited to English Wikipedia. Exa content is returned from the search response, not fetched independently; arbitrary browser-based page scraping, authentication-gated sources, and final answer generation are out of scope. The local shared budget does not coordinate across machines.
