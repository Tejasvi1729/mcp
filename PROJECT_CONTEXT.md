# Project Context

> Central, evolving source of truth for the project. Update this document as confirmed requirements and decisions emerge. Keep proposals and unresolved questions clearly marked.

## Project identity

- **Repository:** `mcp`
- **Master chat:** `MASTER_CHAT` (see [`MASTER_CHAT.md`](MASTER_CHAT.md))
- **Project status:** Product concept defined; RAG pipeline, Web Research MCP, RAG MCP, Orchestration MCP, and two companion skills implemented; runtime/host validation pending
- **Last updated:** 2026-12-05

## Purpose and goals

- **Problem this project solves:** Small and growing teams in non-technical businesses often know how to use AI tools, but lack the technical expertise to assemble a reliable, domain-specific AI working environment. They need a ready-to-use package that connects relevant knowledge and tools into coordinated workflows.
- **Primary users:** Teams without dedicated technical staff, including content creators, event organizers, travel-planning groups, and teams addressing domain-specific business problems such as pharmacy operations. The first target segment is still to be selected.
- **Goals:** Make it practical for a non-technical team to use AI for recurring, domain-specific work through a packaged solution that can bring together relevant sources, tools, and coordinated AI work sessions.
- **Out of scope:** TBD
- **Success criteria:** TBD

### Initial product concept

The product is envisioned as a configurable "package kit" for a team or business problem. A kit could provide domain-relevant tools and knowledge, and coordinate AI work through the host's subagent capability so users do not have to manually create and manage multiple chats. The exact packaging, supported hosts, setup experience, and technical architecture are open.

One illustrative use case is a five-person trip-organizing team planning a December trip to Jibhi and Shoja. The team would want a kit that can gather and work through relevant material, including Instagram reels and articles, then help produce useful outputs such as trip plans or content. The idea is for the kit to handle source review and synthesis as part of a coordinated workflow, rather than requiring the team to manually configure each technical piece.

The concept includes MCP servers, a RAG pipeline, a skills folder, and host-managed subagents as parts of the current direction. Specific host integrations and technical details remain to be validated.

## Product development approach

Build a small reusable foundation alongside a concrete first workflow. Do not try to design a complete generalized platform before exercising it with a real example. Let the example reveal which capabilities should become configurable or shared across kits.

- **Foundation:** Keep the initial codebase and interfaces as simple as possible while allowing the first workflow to grow into reusable capabilities.
- **Work coordination:** Use native subagents provided by the chosen AI host when supported, rather than requiring users to manually create multiple chat sessions. The current orchestration prototype targets Claude Code's native subagents through its skill; broader host support is not implemented yet.
- **First workflow:** Choose one target team and one job to solve end to end. The Jibhi–Shoja trip-planning scenario is a candidate example, not a confirmed first market or committed MVP.
- **Learning loop:** Use the first implementation with representative users, capture what helps and what fails, then refine the workflow and extract general-purpose pieces based on evidence.
- **Scope control:** Treat MCP servers, RAG, skills, and host-managed subagents as product capabilities to validate against the workflow. Add or generalize them when they solve a demonstrated need.
- **Success criteria:** TBD; define observable user value for the first workflow before treating the foundation as successful.

## Requirements

### Confirmed

- Keep shared architecture, data, technical specifications, and cross-project decisions in this document so all chats can align by reading it.
- The product is intended to help non-technical teams package AI capabilities around their domain-specific workflows.
- Initial development should pair a thin reusable foundation with a concrete workflow, using that workflow to guide what is generalized.
- The intended coordination model uses host-native subagents where available instead of asking users to manually create separate chats.

### Open requirements

- Product/domain requirements: TBD
- Functional requirements: TBD
- Non-functional requirements (latency, scale, reliability, accessibility): TBD
- Supported inputs, outputs, and integrations: TBD

## System architecture

- **Architecture overview:** The local RAG pipeline loads, chunks, indexes, and retrieves project knowledge with provenance using FastEmbed and Qdrant hybrid retrieval. The RAG MCP exposes its existing Python API and manages Qdrant startup/initialization for each operation. The Web Research MCP provides read-only Exa and English Wikipedia evidence; the web-research skill guides its use. The initial Orchestration MCP uses a local deterministic heuristic to recommend workstreams and SQLite to track plans; the orchestration skill tells Claude Code to run native subagents for reviewed work items, replacing the need for users to manually create multiple chats. The MCP itself does not launch, inspect, or terminate host-owned subagents. Broader host support and automatic transfer from web research into RAG are not implemented.
- **Runtime/deployment model:** Components target local Python execution. RAG, Web Research, and Orchestration MCPs use stdio as child processes. RAG MCP starts Qdrant on demand; Web Research MCP calls Exa and Wikimedia over HTTPS; Orchestration MCP is local-only. MCP-host and live runtime validation remain pending.
- **Components and responsibilities:** RAG — loads, chunks, indexes, and retrieves knowledge with source provenance. RAG MCP — exposes the RAG API and handles Qdrant readiness/initialization. Web Research MCP — searches Exa and English Wikipedia and returns traceable source evidence. Orchestration MCP — recommends workstream splits and tracks plans, while the Claude Code host runs reviewed work items in native subagents. Final synthesis stays with the master session; kit packaging is not implemented.
- **Trust boundaries and external services:** Web Research MCP sends user queries and selected filters to Exa; Wikipedia queries/titles go to Wikimedia. Exa credentials come from `EXA_API_KEY`; response cache and request counters are stored locally in SQLite. RAG MCP accepts local paths only under `RAG_ALLOWED_ROOTS` and controls the local Qdrant container. Orchestration MCP stores task text and summaries in local SQLite and does not invoke external services. Provider-returned page content is untrusted source material for downstream consumers.

### Component index

| Component | Responsibility | Chat document | Status |
| --- | --- | --- | --- |
| RAG | Ingest, index, and retrieve project knowledge with hybrid RAG | [`RAG_CHAT.md`](RAG_CHAT.md) | Initial pipeline implemented; runtime validation pending |
| RAG MCP | Expose the local RAG pipeline to chat/MCP clients | [`RAG_MCP_CHAT.md`](RAG_MCP_CHAT.md) | Initial server implemented; MCP host and Docker/Qdrant validation pending |
| Web Research MCP | Read-only web and Wikipedia research with source provenance | [`WEB_RESEARCH_MCP_CHAT.md`](WEB_RESEARCH_MCP_CHAT.md) | Initial server implemented; live provider validation pending |
| Web Research Skill | Domain-neutral research workflow using Web Research MCP tools | [`WEB_RESEARCH_SKILL_CHAT.md`](WEB_RESEARCH_SKILL_CHAT.md) | Initial skill implemented; host discovery validation pending |
| Orchestration MCP | Local task decomposition recommendation and plan tracking | [`ORCHESTRATION_MCP_CHAT.md`](ORCHESTRATION_MCP_CHAT.md) | Initial implementation; MCP host and Claude Code workflow validation pending |
| Orchestration Skill | Guides the host through plan review and native subagent delegation | [`ORCHESTRATION_MCP_CHAT.md`](ORCHESTRATION_MCP_CHAT.md) | Initial skill implemented; Claude Code workflow validation pending |

## Data and information flow

- **Entities and schemas:** Web research source records contain `title`, `canonical_url`, `text`, `snippet`, `provider`, and available `published_at`, `revised_at`, `revision_id`, `page_id`, or author metadata. Provider-specific details are documented in `WEB_RESEARCH_MCP_CHAT.md`.
- **Data sources and destinations:** Local text, Markdown, PDF, DOCX, HTML, and supported source/config files feed RAG. Web research uses Exa and English Wikipedia; indexed chunks go to Qdrant and web research responses/counters go to a local SQLite cache/state file.
- **Ingestion and transformation flow:** RAG loads and normalizes supported files, chunks semantically, embeds locally, stores text/metadata/vectors, then fuses BM25 and dense candidates with RRF. Web Research MCP makes one Exa query or a serial Wikimedia API request, normalizes returned metadata, and preserves source links and snippets/content.
- **Storage, retention, and deletion:** Qdrant has a persistent Docker volume and per-source deletion. Web research cache entries expire by configurable TTL; request counter rows are pruned as the rolling window advances. Web research and orchestration state paths are configurable. Orchestration plans persist task text and item summaries in local SQLite; there is no cleanup tool yet. Retention policy for plan data and RAG remains TBD.
- **Privacy and sensitive data handling:** Do not embed or log Exa keys. Queries leave the local process for selected providers. Local SQLite databases store returned source text or task/summary content without encryption and should remain in user-private locations.

### Chunking specification

Record the selected chunking strategy and its concrete specifications here. RAG uses semantic-first boundaries; semantic similarity determines ordinary cuts, while a model-input ceiling is only a safety guard.

- **Strategy:** Semantic-first chunking with variable-length chunks (confirmed)
- **Input types and normalization:** Preserve headings, paragraphs, lists, code formatting, and source locations; normalize whitespace conservatively.
- **Semantic boundary method:** Embed sentence or other meaning-bearing units locally, compare adjacent-unit cosine similarity, and cut at topic shifts using a document-relative threshold. Calibrate the threshold on representative queries.
- **Chunk size and limits:** No fixed target size. Enforce a safety ceiling below the selected embedding model's 512-token limit (initial implementation ceiling: about 480 tokens).
- **Overlap or context carryover:** No overlap by default; retain headings/source metadata and retrieve adjacent chunks when more context is needed.
- **Metadata attached to each chunk:** Source path, heading or code symbol, document ID, chunk index, content hash, content type, and embedding/chunker version.
- **Handling of tables, code, lists, and other structured content:** Preserve lists/headings; use meaning-bearing code units such as functions/classes with names, signatures, and comments. Table/image/OCR parsing is out of initial scope.
- **Fallback when semantic boundaries cannot be determined:** Structure-aware splitting with the same model-input safety ceiling.
- **Evaluation criteria and test corpus:** Representative documents and expected evidence chunks/questions have not yet been selected; retrieval quality evaluation is pending.

## Shared interfaces and contracts

- **API/event contracts:** Web Research MCP exposes web search/page tools. RAG MCP exposes initialize, ingestion, hybrid search, indexed-source deletion, and Qdrant stop tools over stdio MCP. Orchestration MCP exposes task assessment and local work-plan lifecycle tools.
- **Shared schemas:** Web research tools return structured source records. RAG MCP returns serialized RAG ingestion/evidence records preserving source path, section, chunk ID, and score. Orchestration MCP returns plans with titled work items and status; component records document details.
- **Error and retry conventions:** Providers are accessed behind small interfaces. Exa has bounded configurable per-run and rolling-window request limits, deduplication/cache, and no retries for authentication, billing, or rate-limit responses. Wikimedia is serialized, cached, and honors Retry-After for 429/503; details are in the component document. MCP tool errors should describe the operation and recovery step; server logs should add safe operation metadata without recording secrets, full queries, document contents, or provider response bodies.
- **Versioning and compatibility:** TBD

## Technology and engineering standards

- **Languages and frameworks:** Python 3.14.3 in the current local environment. RAG uses direct `qdrant-client` and FastEmbed. All MCP servers use the official Python `mcp` SDK; Web Research MCP also uses `httpx`.
- **Infrastructure and deployment:** Local Qdrant in Docker Desktop using Docker VMM, with a persistent named volume. MCPs run locally over stdio; production deployment is TBD.
- **Observability:** MCP servers use timestamped Python logging on stderr so stdout remains reserved for stdio protocol messages. Tool boundaries report validation/provider failures and unexpected exception types; stack frames are available at `MCP_LOG_LEVEL=DEBUG`, without logging tool arguments or exception text. RAG CLI diagnostics also go to stderr and can include tracebacks with `--verbose`. Claude Desktop MCP process logs are available under `%APPDATA%\Claude\logs`.
- **Testing approach:** Python syntax compilation is documented for new MCPs; live MCP-host/provider and Docker/Qdrant validation remain pending. RAG retrieval evaluation is planned with a small labeled set.
- **Security standards:** TBD
- **Repository conventions:** TBD

## Cross-component constraints

- Web research providers return evidence and provenance only; answer generation belongs to a later component.
- Provider implementations remain behind interfaces so additional search providers can be added without changing MCP tool contracts.
- Keep Exa account usage bounded and configurable. Local counters coordinate processes only when they share the same SQLite state path on the same machine.
- RAG MCP does not start Docker at server launch. Each RAG operation ensures Qdrant is running and initializes collection/indexes; stopping Qdrant preserves the data volume.
- Chat attachment ingestion requires the MCP host to provide a local file path accessible under `RAG_ALLOWED_ROOTS`.
- Orchestration MCP only proposes and tracks work items. Actual subagent creation and termination are owned by Claude Code; the plan tracker cannot manage those sessions.
- The orchestration planner uses fixed keyword categories and predefined objectives. Its proposal is advisory and must be reviewed; it does not establish that workstreams are truly independent. The companion skill is the layer that asks Claude Code to run native subagents; the MCP itself only stores and reports plans.

## Decision log

Record decisions that affect multiple components or define shared technical direction. Component-local decisions belong in that component's chat document; promote them here when they affect shared boundaries or constraints.

| ID | Date | Decision | Rationale / impact | Status |
| --- | --- | --- | --- | --- |
| RAG-001 | 2026-12-01 | RAG uses hybrid retrieval: Qdrant BM25 plus dense semantic search, fused with RRF. | Combines exact keyword matches and semantic similarity within one retrieval result list. | Confirmed |
| RAG-002 | 2026-12-01 | RAG uses semantic-first variable-length chunking; a token cap is a model-input safety guard only. | Semantic similarity determines boundaries. Threshold tuning uses representative queries. | Confirmed |
| RAG-003 | 2026-12-01 | Use local Qdrant in Docker VMM, Qdrant's native BM25 full-text index, and local FastEmbed `BAAI/bge-small-en-v1.5` with direct `qdrant-client`. | Local, no per-call hosted embedding fees; Qdrant persists to a Docker volume. Detailed component setup is in `RAG_CHAT.md`. | Confirmed |
| WRMCP-001 | 2026-12-02 | Build the first Web Research MCP as a read-only Python stdio server using Exa `/search` and the English Wikipedia MediaWiki Action API. | One Exa search request can return page text/highlights; Wikimedia supports search snippets and article extracts with page/revision metadata. | Confirmed |
| WRMCP-002 | 2026-12-02 | Return structured source records and keep provider integrations behind small interfaces; this MCP does not synthesize final answers. | Retains citation provenance and allows another provider to be added without changing the MCP tool contract. | Confirmed |
| WRMCP-003 | 2026-12-02 | Keep Exa request counters and cache in a configurable local SQLite state store, with conservative configurable limits, result caps, and bounded retries. | Controls shared local usage across processes that use the same state path without assuming provider quota or price. | Confirmed |
| WRS-001 | 2026-12-02 | Add a domain-neutral project skill that guides focused research through the implemented Web Research MCP tools. | Reuses the source-preserving MCP boundary while keeping provider configuration and usage controls in the server. | Confirmed |
| RAGMCP-001 | 2026-12-05 | Expose existing RAGPipeline methods through a dedicated MCP, start Qdrant on demand, and reinitialize indexes before each operation. | Gives chat clients access to RAG without duplicating its logic; Docker stays off until needed and the persistent volume survives stop. | Confirmed |
| ORCH-001 | 2026-12-05 | Use a deterministic local heuristic to suggest independent workstreams; use Claude Code native subagents for execution and keep lifecycle control with the host. | Avoids model API calls while respecting that MCP tools cannot create or terminate Claude UI sessions. | Confirmed |
| ORCH-002 | 2026-12-05 | Persist orchestration plans and work-item status in local SQLite; closing a plan does not kill workers. | Supports resumable tracking without claiming control over host-owned subagents. | Confirmed |
| LOG-001 | 2026-12-05 | Write MCP diagnostics to stderr and exclude tool arguments, full queries, document contents, credentials, and provider response bodies from logs. | Protects MCP stdout framing and avoids retaining sensitive request/content data in logs; structured tool descriptions and safe failure metadata support diagnosis. | Confirmed |
| TBD | TBD | TBD | TBD | Proposed / Confirmed / Superseded |

## Open questions and risks

- **Open questions:** Which team segment and workflow should be the first target? What does a usable package kit include from the customer's perspective? Which sources can the initial product access, and what outputs should it produce? What representative live provider queries should be used to validate Web Research MCP behavior and usage limits?
- **Risks and mitigations:** TBD
- **Assumptions to validate:** TBD

## Change notes

- 2026-11-30: Created the initial shared context scaffold. No technical design choices were asserted as decided.
- 2026-12-01: Added the product vision for packaged AI workflows for non-technical teams and the trip-planning example. MCP servers, RAG, skills, and linked sessions are recorded as envisioned elements, not finalized architecture.
- 2026-12-01: Added the development approach to build a thin reusable foundation alongside a concrete workflow and generalize based on what the example demonstrates.
- 2026-12-01: Recorded the confirmed RAG hybrid-retrieval and semantic-chunking directions; component implementation details remain in [`RAG_CHAT.md`](RAG_CHAT.md).
- 2026-12-01: Confirmed RAG technical choices: BM25+dense hybrid with RRF, semantic-first variable chunking, local Qdrant/Docker VMM, and local FastEmbed model. Details and remaining generator/file-format questions are in [`RAG_CHAT.md`](RAG_CHAT.md).
- 2026-12-02: Synchronized the shared project summary with the implemented RAG pipeline and clarified that live runtime validation, retrieval evaluation, answer generation, and MCP/orchestration integration remain open.
- 2026-12-02: Added the first Web Research MCP component for read-only Exa and Wikipedia evidence retrieval; live provider validation remains pending.
- 2026-12-02: Added the first reusable project skill for focused, source-grounded research through Web Research MCP.
- 2026-12-05: Synchronized the project overview with the implemented Web Research MCP and skill, recorded their separate relationship to RAG, and kept live provider/host validation marked pending.
- 2026-12-05: Added the initial Orchestration MCP, local plan tracking, and Claude Code delegation skill; actual host subagent lifecycle remains host-owned and validation is pending.
- 2026-12-05: Synchronized the shared project docs with the RAG MCP and orchestration component, including their host boundaries, current persistence behavior, and validation status.
- 2026-12-05: Updated the product direction to favor host-native subagents over manually created multiple chats; current orchestration skill support is specifically for Claude Code.
- 2026-12-05: Added shared MCP logging and error-reporting guidance and documented a Claude Desktop setup path; Desktop can call the tools but the orchestration MCP does not launch subagents.
