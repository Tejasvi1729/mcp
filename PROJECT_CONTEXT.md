# Project Context

> Central, evolving source of truth for the project. Update this document as confirmed requirements and decisions emerge. Keep proposals and unresolved questions clearly marked.

## Project identity

- **Repository:** `mcp`
- **Master chat:** `MASTER_CHAT` (see [`MASTER_CHAT.md`](MASTER_CHAT.md))
- **Project status:** Product concept definition
- **Last updated:** 2026-12-01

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

- **Architecture overview:** The RAG component uses hybrid retrieval: Qdrant BM25 full-text search and dense semantic search fused with RRF. Chunk boundaries are semantic-first and variable length, with an embedding-model input ceiling only as a safety guard. RAG uses local Qdrant in Docker VMM and local FastEmbed embeddings. Component details are in [`RAG_CHAT.md`](RAG_CHAT.md).
- **Runtime/deployment model:** TBD
- **Components and responsibilities:** TBD
- **Trust boundaries and external services:** TBD

### Component index

| Component | Responsibility | Chat document | Status |
| --- | --- | --- | --- |
| RAG | Ingest, index, and retrieve project knowledge with hybrid RAG | [`RAG_CHAT.md`](RAG_CHAT.md) | Initial pipeline implemented; runtime validation pending |

## Data and information flow

- **Entities and schemas:** TBD
- **Data sources and destinations:** TBD
- **Ingestion and transformation flow:** TBD
- **Storage, retention, and deletion:** TBD
- **Privacy and sensitive data handling:** TBD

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
- **Evaluation criteria and test corpus:** TBD

## Shared interfaces and contracts

- **API/event contracts:** TBD
- **Shared schemas:** TBD
- **Error and retry conventions:** TBD
- **Versioning and compatibility:** TBD

## Technology and engineering standards

- **Languages and frameworks:** TBD
- **Infrastructure and deployment:** TBD
- **Observability:** TBD
- **Testing approach:** TBD
- **Security standards:** TBD
- **Repository conventions:** TBD

## Cross-component constraints

- TBD

## Decision log

Record decisions that affect multiple components or define shared technical direction. Component-local decisions belong in that component's chat document; promote them here when they affect shared boundaries or constraints.

| ID | Date | Decision | Rationale / impact | Status |
| --- | --- | --- | --- | --- |
| RAG-001 | 2026-12-01 | RAG uses hybrid retrieval: Qdrant BM25 plus dense semantic search, fused with RRF. | Combines exact keyword matches and semantic similarity within one retrieval result list. | Confirmed |
| RAG-002 | 2026-12-01 | RAG uses semantic-first variable-length chunking; a token cap is a model-input safety guard only. | Semantic similarity determines boundaries. Threshold tuning uses representative queries. | Confirmed |
| RAG-003 | 2026-12-01 | Use local Qdrant in Docker VMM, Qdrant's native BM25 full-text index, and local FastEmbed `BAAI/bge-small-en-v1.5` with direct `qdrant-client`. | Local, no per-call hosted embedding fees; Qdrant persists to a Docker volume. Detailed component setup is in `RAG_CHAT.md`. | Confirmed |
| TBD | TBD | TBD | TBD | Proposed / Confirmed / Superseded |

## Open questions and risks

- **Open questions:** Which team segment and workflow should be the first target? What does a usable package kit include from the customer's perspective? Which sources can the initial product access, and what outputs should it produce?
- **Risks and mitigations:** TBD
- **Assumptions to validate:** TBD

## Change notes

- 2026-11-30: Created the initial shared context scaffold. No technical design choices were asserted as decided.
- 2026-12-01: Added the product vision for packaged AI workflows for non-technical teams and the trip-planning example. MCP servers, RAG, skills, and linked sessions are recorded as envisioned elements, not finalized architecture.
- 2026-12-01: Added the development approach to build a thin reusable foundation alongside a concrete workflow and generalize based on what the example demonstrates.
- 2026-12-01: Recorded the confirmed RAG hybrid-retrieval and semantic-chunking directions; component implementation details remain in [`RAG_CHAT.md`](RAG_CHAT.md).
- 2026-12-01: Confirmed RAG technical choices: BM25+dense hybrid with RRF, semantic-first variable chunking, local Qdrant/Docker VMM, and local FastEmbed model. Details and remaining generator/file-format questions are in [`RAG_CHAT.md`](RAG_CHAT.md).
