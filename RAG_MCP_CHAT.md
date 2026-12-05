# RAG_MCP_CHAT

## Shared project alignment

This chat owns the `RAG MCP` component in the `mcp` repository. Read [`PROJECT_CONTEXT.md`](PROJECT_CONTEXT.md) at the start of work and whenever shared architecture, data, specifications, or decisions may have changed. Treat it as the central source of truth shared with the master and all specialized chats. Follow [`AGENTS.md`](AGENTS.md) for repository-wide working and documentation practices.

Work independently on the task at hand. Keep component-specific design and implementation details in this document. Record decisions that affect shared architecture, data contracts, requirements, or other components in `PROJECT_CONTEXT.md` too. Component chat documents use the same opening **Shared project alignment** section, with only the component name changed.

## Component summary

- **Purpose:** Expose the existing local RAG pipeline to MCP clients, including chat clients that can provide an uploaded file's local path.
- **Status:** Initial server implemented in `MCPs/RAGMCP/`; runtime validation against MCP SDK and live Docker/Qdrant remains pending.
- **Owner chat:** `RAG_MCP_CHAT` component chat.
- **Related components:** RAG pipeline, Web Research MCP, future workflow orchestrator.
- **Code locations:** `MCPs/RAGMCP/server.py` wraps `RAG.RAGPipeline`; `RAG/` retains loading, chunking, embedding, indexing, retrieval, and Docker lifecycle implementation.

## Responsibilities and boundaries

- **Owns:** MCP tool contracts, input validation, allowed filesystem roots, per-operation Qdrant startup and collection initialization, and structured serialization of RAG results.
- **Does not own:** RAG algorithms or storage schema, final answer generation, automatic chat attachment transfer, or Docker volume deletion.
- **Upstream dependencies:** An MCP host, existing RAG dependencies, supported local documents, Docker Desktop, and the Qdrant Docker image.
- **Downstream dependents:** MCP clients and later answer-generation/orchestration components that consume source-grounded chunks.

## Requirements

### Functional

- Expose `initialize_rag`, `ingest_file`, `ingest_path`, `search_knowledge`, `delete_source`, and `stop_qdrant` MCP tools.
- Delegate to existing `RAGPipeline.initialize`, `ingest_file`, `ingest_path`, `retrieve`, `delete_file`, and `close` methods.
- Ensure Qdrant is running and the collection/indexes are initialized before every RAG operation. Starting the MCP server itself must not start Docker.
- Return source path, section/symbol, chunk ID, document ID, chunk index, content type, score, and metadata for retrieved evidence.
- `stop_qdrant` stops only the Docker container. It does not shut down the MCP process or delete `qdrant_data`; a future RAG tool call starts Qdrant and initializes the collection again.
- Let the assistant select the RAG MCP when project knowledge is relevant or the user requests it; the MCP does not synthesize answers.

### Non-functional

- **Performance and capacity:** Reuse one RAGPipeline/embedder instance per MCP process and serialize calls around the shared pipeline and local Qdrant lifecycle.
- **Reliability and recovery:** Re-run collection/index checks before each operation and rely on the existing persistent `qdrant_data` volume across Qdrant stops.
- **Security and privacy:** Restrict supplied paths to `RAG_ALLOWED_ROOTS` (defaults to repository root). Never delete source files; `delete_source` only removes indexed chunks. Uploaded file access depends on the host passing a path the MCP process can access.
- **Accessibility/operability:** Local stdio server; Docker helper output is suppressed in MCP mode so stdout remains for MCP protocol messages.

## Architecture

- **Component design:** Thin MCP adapter around the existing Python API; no duplicated loaders, chunker, embedding, Qdrant, or retrieval logic.
- **Key modules/services:** `server.py` exposes MCP tools; `RAG/pipeline.py` remains the RAG facade; `RAG/docker_control.py` starts/stops Qdrant and supports quiet operation for MCP stdio.
- **Execution and lifecycle:** MCP starts without Docker. Before each initialize/ingest/search/delete call it ensures Docker/Qdrant are ready and forces a collection/index check. The process reuses its pipeline/embedder and closes its Qdrant client at process exit. It does not stop Docker on exit. The explicit `stop_qdrant` tool stops only Docker; the next RAG operation restarts and initializes it.
- **External services:** Local Docker Desktop and Qdrant container only; FastEmbed model may download on first embedding use.
- **Failure modes and recovery:** Surface clear errors if Docker is unavailable, a path is outside allowed roots, a file type is unsupported, or RAG processing fails. No background retry or alternate retrieval path.

## Data design

- **Inputs:** Query, result limit, optional source/content-type filter, and local file/folder path. File types match `RAG.loaders.SUPPORTED_EXTENSIONS`.
- **Outputs:** Ingestion result records or ranked RAG evidence records serialized from existing dataclasses.
- **Schemas and entities:** `SearchResult` provenance fields are preserved: `chunk_id`, `text`, `source_path`, `document_id`, `section_or_symbol`, `chunk_index`, `content_type`, `score`, and `metadata`.
- **Validation and transformation:** Resolve paths and require them to fall beneath a configured allowed root. Restrict `top_k` to 1–20. Ingestion uses the existing loader/chunker/embedder pipeline.
- **Storage, retention, and deletion:** Qdrant's persistent Docker volume remains the source of index persistence. `delete_source` removes chunks for the path only; it leaves the source file and Docker volume intact.
- **Sensitive data handling:** Documents stay in local processing and local Qdrant/FastEmbed. MCP tool arguments pass paths, not document contents.

## Interfaces and contracts

- **APIs/events:** stdio MCP tools: `initialize_rag()`, `ingest_file(path)`, `ingest_path(path, recursive=true)`, `search_knowledge(query, top_k=5, source_path?, content_type?)`, `delete_source(path)`, and `stop_qdrant()`.
- **Shared contracts consumed:** Existing `RAGPipeline` and RAG dataclasses; existing `SUPPORTED_EXTENSIONS` set.
- **Contracts exposed:** Structured JSON dictionaries/lists. Search result fields map directly from `SearchResult`.
- **Errors, retries, and timeouts:** No hidden retry policy; Qdrant readiness polling and Docker errors follow `QdrantContainer`. Docker status output is silenced in MCP mode to protect stdio.
- **Compatibility/versioning:** Uses MCP Python SDK v2, consistent with Web Research MCP.

## Technology decisions

| Area | Choice | Status | Rationale / implications |
| --- | --- | --- | --- |
| Language/framework | Python and official `mcp` SDK v2 | Selected | Same environment and SDK line as Web Research MCP. |
| Libraries/services | Existing RAG dependencies, plus `mcp` SDK | Selected | Reuse current RAG code rather than duplicate it. |
| Persistence | Existing Qdrant named Docker volume `qdrant_data` | Selected | Index persists while container is stopped. |
| Testing/observability | Timestamped stderr lifecycle/tool logs with safe failure descriptions; optional `MCP_LOG_LEVEL=DEBUG` stack frames | Implemented; MCP/Docker runtime validation pending | Logs omit tool arguments and document contents; stdout remains reserved for MCP protocol. |

## Implementation plan and status

- [x] Read RAG CLI, Python API, loader, Docker lifecycle, and component documentation.
- [x] Implement MCP wrappers around the existing RAG API.
- [x] Ensure operations start Qdrant and re-check collection indexes; keep Docker off until first operation.
- [x] Make the stop tool stop only Qdrant and retain its volume.
- [x] Document attachment-path requirements and local filesystem boundaries.
- [ ] Configure a host that exposes uploaded files by local path, or add a host-specific upload bridge if it does not.
- [ ] Validate live startup, ingestion, retrieval, delete, stop, and restart behavior with Docker/Qdrant.

## Component decision log

| ID | Date | Decision | Rationale / impact | Status |
| --- | --- | --- | --- | --- |
| RAGMCP-001 | 2026-12-05 | Use MCP as a thin adapter over existing `RAGPipeline` methods. | Keeps retrieval/indexing behavior in one maintained implementation. | Confirmed |
| RAGMCP-002 | 2026-12-05 | Keep Docker off when MCP starts; ensure Qdrant and force collection/index initialization before each RAG operation. | Matches the off-by-default requirement and recovers after explicit Qdrant stops. | Confirmed |
| RAGMCP-003 | 2026-12-05 | `stop_qdrant` stops only the container; it does not stop MCP or delete its volume. | Clarifies existing CLI semantics; subsequent tools may restart Qdrant. | Confirmed |
| RAGMCP-004 | 2026-12-05 | Accept local file paths for chat-uploaded files, constrained to configured allowed roots. | Standard MCP tools do not inherently receive arbitrary host chat attachments; a host must provide an accessible path. | Confirmed |

## Open questions, assumptions, and risks

- **Open questions:** Does the selected MCP host expose chat-uploaded files as local paths to tool calls? If not, which host-specific upload handoff should be added? What path should be configured as the user's upload directory?
- **Assumptions:** The user can configure `RAG_ALLOWED_ROOTS` to include the host's upload directory. The MCP process and CLI use the same Python environment and Qdrant configuration.
- **Risks and mitigations:** File access is constrained by allowed roots. Recursive ingestion is limited to a passed path beneath those roots. MCP stdout is reserved for protocol data.

## Change notes

- 2026-12-05: Created the RAG MCP component record and documented chat-upload path and Qdrant lifecycle behavior.
- 2026-12-05: Expanded tool descriptions and added safe stderr lifecycle/error logs; documented Claude Desktop local-path and Qdrant operation in the shared host guide.
