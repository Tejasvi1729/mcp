# Project Context

> Central, evolving source of truth for the project. Update this document as confirmed requirements and decisions emerge. Keep proposals and unresolved questions clearly marked.

## Project identity

- **Repository:** `mcp`
- **Master chat:** `MASTER_CHAT` (see [`MASTER_CHAT.md`](MASTER_CHAT.md))
- **Project status:** Product concept defined; RAG pipeline and Web Research/RAG MCPs implemented; MCP host and live runtime validation pending
- **Last updated:** 2026-12-05

## Purpose and goals

- **Problem this project solves:** Small and growing teams in non-technical businesses often know how to use AI tools, but lack the technical expertise to assemble a reliable, domain-specific AI working environment. They need a ready-to-use package that connects relevant knowledge and tools into coordinated workflows.
- **Primary users:** Teams without dedicated technical staff, including content creators, event organizers, travel-planning groups, and teams addressing domain-specific business problems such as pharmacy operations. The first target segment is still to be selected.
- **Goals:** Make it practical for a non-technical team to use AI for recurring, domain-specific work through a packaged solution that can bring together relevant sources, tools, and coordinated AI work sessions.
- **Out of scope:** TBD
- **Success criteria:** TBD

### Initial product concept

The product is envisioned as a configurable "package kit" for a team or business problem. A kit could provide domain-relevant tools and knowledge, and coordinate multiple AI chat sessions that contribute to a shared task. The exact packaging, setup experience, and technical architecture are open.

One illustrative use case is a five-person trip-organizing team planning a December trip to Jibhi and Shoja. The team would want a kit that can gather and work through relevant material, including Instagram reels and articles, then help produce useful outputs such as trip plans or content. The idea is for the kit to handle source review and synthesis as part of a coordinated workflow, rather than requiring the team to manually configure each technical piece.

The concept mentions MCP servers, a RAG pipeline, a skills folder, and multiple linked chat sessions as possible parts of such a kit. These are elements of the current vision, not yet settled architecture or implementation decisions.

## Product development approach

Build a small reusable foundation alongside a concrete first workflow. Do not try to design a complete generalized platform before exercising it with a real example. Let the example reveal which capabilities should become configurable or shared across kits.

- **Foundation:** Keep the initial codebase and interfaces as simple as possible while allowing the first workflow to grow into reusable capabilities.
- **First workflow:** Choose one target team and one job to solve end to end. The Jibhi–Shoja trip-planning scenario is a candidate example, not a confirmed first market or committed MVP.
- **Learning loop:** Use the first implementation with representative users, capture what helps and what fails, then refine the workflow and extract general-purpose pieces based on evidence.
- **Scope control:** Treat MCP servers, RAG, skills, and coordinated chat sessions as hypotheses to validate against the workflow. Add them when they solve a demonstrated need.
- **Success criteria:** TBD; define observable user value for the first workflow before treating the foundation as successful.

## Requirements

### Confirmed

- Keep shared architecture, data, technical specifications, and cross-project decisions in this document so all chats can align by reading it.
- The product is intended to help non-technical teams package AI capabilities around their domain-specific workflows.
- Initial development should pair a thin reusable foundation with a concrete workflow, using that workflow to guide what is generalized.

### Open requirements

- Product/domain requirements: TBD
- Functional requirements: TBD
- Non-functional requirements (latency, scale, reliability, accessibility): TBD
- Supported inputs, outputs, and integrations: TBD

## System architecture

- **Architecture overview:** The local RAG pipeline loads, chunks, indexes, and retrieves project knowledge with provenance using FastEmbed and Qdrant hybrid retrieval. The RAG MCP exposes its existing Python API and manages Qdrant startup/initialization for each operation. The Web Research MCP provides read-only Exa and English Wikipedia evidence; the web-research skill guides its use. Automatic transfer from web research into RAG is not implemented. See [`RAG_CHAT.md`](RAG_CHAT.md), [`RAG/README.md`](RAG/README.md), [`RAG_MCP_CHAT.md`](RAG_MCP_CHAT.md), [`MCPs/RAGMCP/README.md`](MCPs/RAGMCP/README.md), [`WEB_RESEARCH_MCP_CHAT.md`](WEB_RESEARCH_MCP_CHAT.md), [`WEB_RESEARCH_SKILL_CHAT.md`](WEB_RESEARCH_SKILL_CHAT.md), and [`MCPs/WebResearchMCP/README.md`](MCPs/WebResearchMCP/README.md).
- **Runtime/deployment model:** Components target local Python execution. RAG MCP and Web Research MCP use stdio as child processes. RAG MCP starts Qdrant on demand; Web Research MCP calls Exa and Wikimedia over HTTPS. MCP-host and live RAG/provider validation remain pending.
- **Components and responsibilities:** RAG — loads, chunks, indexes, and retrieves knowledge with source provenance. RAG MCP — exposes the RAG API and handles Qdrant readiness/initialization. Web Research MCP — searches Exa and English Wikipedia and returns traceable source evidence. Final answer generation, orchestration, and kit packaging are not implemented.
- **Trust boundaries and external services:** Web Research MCP sends user queries and selected filters to Exa; Wikipedia queries/titles go to Wikimedia. Exa credentials come from `EXA_API_KEY`; response cache and request counters are stored locally in SQLite. Provider-returned page content is untrusted source material for downstream consumers.

### Component index

| Component | Responsibility | Chat document | Status |
| --- | --- | --- | --- |
| RAG | Ingest, index, and retrieve project knowledge with hybrid RAG | [`RAG_CHAT.md`](RAG_CHAT.md) | Initial pipeline implemented; runtime validation pending |
| RAG MCP | Expose the local RAG pipeline to chat/MCP clients | [`RAG_MCP_CHAT.md`](RAG_MCP_CHAT.md) | Initial server implemented; MCP host and Docker/Qdrant validation pending |
| Web Research MCP | Read-only web and Wikipedia research with source provenance | [`WEB_RESEARCH_MCP_CHAT.md`](WEB_RESEARCH_MCP_CHAT.md) | Initial server implemented; live provider validation pending |
| Web Research Skill | Domain-neutral research workflow using Web Research MCP tools | [`WEB_RESEARCH_SKILL_CHAT.md`](WEB_RESEARCH_SKILL_CHAT.md) | Initial skill implemented; host discovery validation pending |

## Data and information flow

- **Entities and schemas:** Web research source records contain `title`, `canonical_url`, `text`, `snippet`, `provider`, and available `published_at`, `revised_at`, `revision_id`, `page_id`, or author metadata. Provider-specific details are documented in `WEB_RESEARCH_MCP_CHAT.md`.
- **Data sources and destinations:** Local text, Markdown, PDF, DOCX, HTML, and supported source/config files feed RAG. Web research uses Exa and English Wikipedia; indexed chunks go to Qdrant and web research responses/counters go to a local SQLite cache/state file.
- **Ingestion and transformation flow:** RAG loads and normalizes supported files, chunks semantically, embeds locally, stores text/metadata/vectors, then fuses BM25 and dense candidates with RRF. Web Research MCP makes one Exa query or a serial Wikimedia API request, normalizes returned metadata, and preserves source links and snippets/content.
- **Storage, retention, and deletion:** Qdrant has a persistent Docker volume and per-source deletion. Web research cache entries expire by configurable TTL; request counter rows are pruned as the rolling window advances. State path can be configured. Retention policy for RAG remains TBD.
- **Privacy and sensitive data handling:** Do not embed or log Exa keys. Queries leave the local process for selected providers. The local SQLite cache stores returned source text and should remain in a user-private location.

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

- **API/event contracts:** Web Research MCP exposes web search/page tools. RAG MCP exposes initialize, ingestion, hybrid search, indexed-source deletion, and Qdrant stop tools over stdio MCP.
- **Shared schemas:** Web research tools return structured source records. RAG MCP returns serialized RAG ingestion/evidence records preserving source path, section, chunk ID, and score; details are in the respective component documents.
- **Error and retry conventions:** Providers are accessed behind small interfaces. Exa has bounded configurable per-run and rolling-window request limits, deduplication/cache, and no retries for authentication, billing, or rate-limit responses. Wikimedia is serialized, cached, and honors Retry-After for 429/503; details are in the component document.
- **Versioning and compatibility:** TBD

## Technology and engineering standards

- **Languages and frameworks:** Python 3.14.3 in the current local environment. RAG uses direct `qdrant-client` and FastEmbed. Both MCPs use the official Python `mcp` SDK; Web Research MCP also uses `httpx`.
- **Infrastructure and deployment:** Local Qdrant in Docker Desktop using Docker VMM, with a persistent named volume. MCPs run locally over stdio; production deployment is TBD.
- **Observability:** TBD
- **Testing approach:** RAG retrieval evaluation is planned with a small labeled set; runtime validation and evaluation have not yet been completed.
- **Security standards:** TBD
- **Repository conventions:** TBD

## Cross-component constraints

- Web research providers return evidence and provenance only; answer generation belongs to a later component.
- Provider implementations remain behind interfaces so additional search providers can be added without changing MCP tool contracts.
- Keep Exa account usage bounded and configurable. Local counters coordinate processes only when they share the same SQLite state path on the same machine.
- RAG MCP does not start Docker at server launch. Each RAG operation ensures Qdrant is running and initializes collection/indexes; stopping Qdrant preserves the data volume.
- Chat attachment ingestion requires the MCP host to provide a local file path accessible under `RAG_ALLOWED_ROOTS`.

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
