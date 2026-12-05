# RAG_CHAT

## Shared project alignment

This chat owns the `RAG` component in the `mcp` repository. Read [`PROJECT_CONTEXT.md`](PROJECT_CONTEXT.md) at the start of work and whenever shared architecture, data, specifications, or decisions may have changed. Treat it as the central source of truth shared with the master and all specialized chats. Follow [`AGENTS.md`](AGENTS.md) for repository-wide working and documentation practices.

Work independently on the task at hand. Keep component-specific design and implementation details in this document. Record decisions that affect shared architecture, data contracts, requirements, or other components in `PROJECT_CONTEXT.md` too. Component chat documents use the same opening **Shared project alignment** section, with only the component name changed.

## Component summary

- **Purpose:** Ingest project knowledge, retrieve relevant passages, and provide grounded context to a later generation or orchestration layer.
- **Status:** Initial ingestion and hybrid-retrieval code is in `RAG/`; RAG MCP wrapper is in `MCPs/RAGMCP/`; runtime validation and threshold tuning remain.
- **Owner chat:** `RAG_CHAT` component chat.
- **Related components:** Master chat, RAG MCP (wraps this pipeline), Web Research MCP (separate and not integrated with RAG yet), future orchestration layer.
- **Code locations:** `RAG/` contains the local Python pipeline and CLI; this document records its design and implementation choices.

## Responsibilities and boundaries

- **Owns:** Document ingestion and normalization, chunking, indexing, retrieval, result provenance, and an answer-generation adapter boundary.
- **Does not own:** Project-wide orchestration, MCP chat coordination, model-provider policy, or the final product workflow.
- **Upstream dependencies:** Source documents and project code; configured embedding and generation providers.
- **Downstream dependents:** RAG MCP and future orchestration components that request retrieval or grounded answers. Web Research MCP currently exposes external web evidence separately; direct ingestion into RAG is not implemented.

## Requirements

### Functional

- Ingest supported documents and code, split content into useful chunks, and retain source metadata.
- Support hybrid retrieval: keyword retrieval and dense-vector semantic retrieval are combined into one ranked result list.
- Return source paths and chunk identifiers with retrieval results so later answers can cite their evidence.
- Keep database, embedding, and generation calls behind small interfaces for later integration.

### Non-functional

- **Performance and capacity:** Initial target is local development and a small corpus; scale target is TBD.
- **Reliability and recovery:** Persist the Qdrant index and make document ingestion repeatable; detailed recovery policy is TBD.
- **Security and privacy:** Initial local processing is preferred. Access-control and multi-user filtering are TBD.
- **Accessibility/operability:** Provide a simple Python API first; service/API operations are TBD.

## Architecture

- **Component design:** Python RAG module using a Qdrant service, a local embedding model, and a pluggable generator interface. Qdrant and the direct `qdrant-client` access path are selected. No RAG framework will be used initially.
- **Key modules/services:** `loaders.py` handles text, Markdown, PDF, DOCX, HTML, and source/config files; `chunking.py` makes semantic-first variable-size chunks; `embeddings.py` runs BGE through FastEmbed; `store.py` manages Qdrant and RRF retrieval; `pipeline.py` exposes the Python API; `cli.py` provides setup, ingestion, search, and deletion commands. Answer generation remains an optional adapter for later.
- **Execution and lifecycle:** Ingestion runs separately from query-time retrieval. Qdrant persists its collection in a Docker volume. Python generates dense vectors locally through FastEmbed.
- **External services:** None required for retrieval once the container and model files are downloaded. A local generator runtime is optional and not selected.
- **Container lifecycle:** The Python CLI starts or creates Qdrant before init, ingest, search, and delete commands, and leaves the container running afterward. The CLI stop command stops Qdrant while preserving its Docker volume. Docker Desktop itself must already be running.
- **Failure modes and recovery:** Handle unsupported files, empty documents, embedding failures, unavailable Qdrant, and generator failures with explicit errors. Retry and recovery rules remain to be designed.

### Confirmed request and ingestion flow

```mermaid
flowchart TD
  subgraph Ingestion
    DOC[Documents and source code] --> LOAD[Load and normalize]
    LOAD --> CHUNK[Meaning-based semantic chunking]
    CHUNK --> EMBED[Local dense embedding model<br/>BGE small via FastEmbed]
    CHUNK --> PAYLOAD[Text and provenance metadata]
    EMBED --> Q[(Qdrant collection<br/>payload, dense vector, indexes)]
    PAYLOAD --> Q
  end

  subgraph Query
    USER[Question] --> QUERYEMB[Embed question locally]
    USER --> LEX[BM25 full-text query]
    QUERYEMB --> DENSE[Dense-vector search]
    Q --> LEX
    Q --> DENSE
    LEX --> FUSE[RRF fusion]
    DENSE --> FUSE
    FUSE --> RESULTS[Top chunks with source metadata]
    RESULTS --> GEN[Generator adapter<br/>local LLM TBD]
    GEN --> ANSWER[Grounded answer with citations]
  end
```

The diagram shows the confirmed retrieval direction and selected local Qdrant/embedding path. The generation model and corpus-specific semantic boundary threshold remain open.

## Data design

- **Inputs:** Project specifications, source code, PDF, DOCX, and HTML files. Repository/source connectors remain TBD.
- **Outputs:** Ranked chunks containing text, source path, chunk ID, rank/score details, and metadata; an optional generated answer with citations.
- **Schemas and entities:** Each indexed chunk has `chunk_id`, `document_id`, `text`, `source_path`, `section_or_symbol`, `chunk_index`, and `content_hash`, plus its dense vector in Qdrant.
- **Validation and transformation:** Decode text, preserve useful structure, normalize whitespace conservatively, compute semantic boundaries, and record a content hash for idempotent updates.
- **Storage, retention, and deletion:** Qdrant collection `project_knowledge` persisted to the named Docker volume `qdrant_data`. Retention and deletion requirements are TBD.
- **Sensitive data handling:** Avoid sending source material to hosted embedding or generation APIs in the local-first prototype. Access controls and secret handling are TBD.

### Chunking

- **Strategy:** Semantic chunking — confirmed by the user.
- **Input normalization:** Preserve Markdown headings, paragraphs, lists, code formatting, and source locations; normalize only where needed for indexing.
- **Semantic boundary method:** Divide prose into sentences and code into Python functions/classes or source blocks, embed each unit locally, compare adjacent-unit cosine similarity, and place boundaries at topic shifts using a document-relative threshold. The initial code uses `mean(similarity) - 0.5 * standard_deviation(similarity)`, bounded to `[0.25, 0.8]`; treat this as a tunable implementation heuristic, not an evaluated final threshold. Semantic coherence, not uniform chunk size, determines normal boundaries.
- **Chunk size/limits and overlap:** Use a hard ceiling of about 480 tokens only as a safety guard for the selected embedding model's 512-token input limit; it is not a target chunk size. Merge undersized neighboring units when their meaning remains coherent. No overlap by default; retain heading/source metadata and retrieve adjacent chunks when context spans a boundary. Calibrate semantic threshold on representative content.
- **Metadata:** Store source path, heading or symbol, document ID, chunk index, content hash, content type, and embedding/chunker version.
- **Structured content handling:** Preserve headings/lists and use Python functions/classes as code units. PDF text, DOCX paragraphs, and HTML headings/text are extracted; Word tables, images, and OCR are outside the initial scope.
- **Fallback behavior:** Use structure-aware splitting for syntax or embedding issues; if semantic embeddings cannot be loaded, ingestion returns an error rather than silently pretending to have semantic chunking. The input-length safety ceiling still applies.

## Retrieval design

- **Architecture:** Hybrid retrieval is confirmed: Qdrant BM25 keyword search plus dense-vector semantic search, combined by RRF.
- **Keyword leg:** Use Qdrant native BM25 scoring on a full-text index over the stored chunk `text` field. Qdrant 1.20.0+ supports BM25 scoring on full-text indexes; no separate sparse BM25 model is needed.
- **Dense leg:** Use `BAAI/bge-small-en-v1.5` via FastEmbed (384 dimensions; MIT model license) for semantic chunk boundary detection and query/document embeddings. It runs locally and downloads on first use.
- **Fusion:** Use Qdrant's RRF fusion; it combines ranked lists without adding raw scores from different scales.
- **Retrieval defaults:** Fetch up to 20 candidates from each leg and return 5 fused chunks. Use metadata filters where needed. Do not add reranking or query rewriting initially; revisit after relevance evaluation.

### Collection and runtime configuration

- **Collection:** One initial collection named `project_knowledge`.
- **Dense vector:** Named vector `dense`, 384 dimensions, cosine distance. Changing the model/dimension requires a new collection or full re-index.
- **BM25 field:** Store chunk text in payload field `text`; create a Qdrant full-text index with BM25 scoring enabled on that field.
- **Metadata indexes:** Index `source_path`, `document_id`, and `content_type` for filtering.
- **Hybrid query:** Fetch 20 BM25 and 20 dense candidates, fuse with Qdrant's RRF, return 5 chunks. Validate/tune with an evaluation set.
- **Embedding model:** `BAAI/bge-small-en-v1.5` via FastEmbed. It runs locally; model files download on first use.
- **Framework:** Direct `qdrant-client` Python SDK plus FastEmbed. Keep ingestion, chunking, retrieval, and generation as separate modules; no LangChain/LlamaIndex initially.

## CLI startup and shutdown behavior

Run these commands from the mcp repository root in PowerShell:

    .\.venv\Scripts\python.exe -m RAG.cli init
    .\.venv\Scripts\python.exe -m RAG.cli ingest 'C:\path\to\your\documents'
    .\.venv\Scripts\python.exe -m RAG.cli search 'your question'
    .\.venv\Scripts\python.exe -m RAG.cli stop

- init starts the Qdrant container if it is stopped, creates it with the configured local ports and persistent volume if it does not exist, waits for its readiness endpoint, then creates/checks the RAG collection and payload indexes.
- start starts or creates Qdrant and leaves it running without initializing the collection.
- ingest, search, and delete also ensure Qdrant is running before operating; the container remains running after each command.
- stop stops the Qdrant container and preserves qdrant_data. It does not stop a separate MCP process; use the RAG MCP `stop_qdrant` tool to stop only Qdrant while the MCP remains available. The next RAG MCP operation starts Qdrant and checks the collection/indexes again. Use Ctrl+C to interrupt an active CLI operation.
- The Python API methods do not manage Docker. Start Qdrant with the CLI before calling RAGPipeline methods directly. The RAG MCP wraps the API and ensures Qdrant is running plus the collection/indexes are checked before each tool operation. Docker Desktop itself must already be running for the Docker CLI to reach the engine.

## Interfaces and contracts

- **APIs/events:** Proposed Python interface: `ingest(source)`, `retrieve(query, filters, top_k)`, and optionally `answer(query, generator)`.
- **Shared contracts consumed:** Project identifiers, source references, and access-control fields are TBD.
- **Contracts exposed:** Ranked evidence chunks with provenance; answer-generation adapter is optional.
- **Errors, retries, and timeouts:** TBD.
- **Compatibility/versioning:** Persist the embedding model name/dimensions and chunker configuration with index metadata; changes to vector dimensions or chunking may require re-indexing.

## Technology decisions

| Area | Choice | Status | Rationale / implications |
| --- | --- | --- | --- |
| Language | Python 3.14.3 | Confirmed environment | User reports Python 3.14.3 is installed; verify dependency compatibility when implementation starts. |
| Framework | Direct Qdrant Python client; no LangChain/LlamaIndex initially | Confirmed | Keeps Qdrant operations explicit and leaves orchestration/MCP boundaries under project control. |
| Vector database | Self-hosted Qdrant in Docker Desktop using Docker VMM | Confirmed | User approved Qdrant and installed Docker with Docker VMM. Persist data in a named volume. |
| Embedding model/runtime | `BAAI/bge-small-en-v1.5` with FastEmbed | Confirmed | Local CPU inference, no per-call API fee; model files download on first use. |
| Keyword search | Qdrant BM25 full-text index on payload text | Confirmed | No separate BM25 model is needed with Qdrant's native BM25 full-text scoring. Requires Qdrant 1.20.0 or newer. |
| Fusion | Reciprocal Rank Fusion (RRF) | Confirmed | Combines lexical and dense ranked lists without adding scores on different scales. |
| Generation | Local LLM through an adapter, model/runtime TBD | Open | Embedding model is not a generator. Choose an Ollama model after checking available RAM/GPU. |
| Testing/observability | Small labeled retrieval set; compare lexical-only, dense-only, and hybrid retrieval | Confirmed approach | Use results to tune semantic boundary threshold and retrieval defaults; exact metric values are implementation work. |

### Qdrant operations

- **Container:** `qdrant`, using the pinned `qdrant/qdrant:v1.20.0` image for native BM25 scoring on full-text indexes.
- **Backend:** Docker Desktop on Windows x64 with Docker VMM; Docker VMM's VM is separate from WSL.
- **Ports:** Bind REST/API and dashboard to loopback at `127.0.0.1:6333`; bind gRPC at `127.0.0.1:6334`. Do not expose these ports to the LAN for the single-PC prototype.
- **Persistence:** Docker-managed named volume `qdrant_data`, mounted at `/qdrant/storage`. Stopping/removing the container does not remove this volume unless explicitly requested with volume deletion.
- **Lifecycle commands:** `docker stop qdrant`, `docker start qdrant`, and `docker ps` for status. Container restart policy is `unless-stopped`.
- **Maintenance:** Before changing the image version, create/verify a Qdrant snapshot or volume backup. Update by pulling the target image and recreating the container with the same volume and ports. Keep collection/model/chunk configuration recorded so the index can be rebuilt.

No LangChain, LlamaIndex, sentence-transformers, hosted embedding API, or hosted vector database is required by the selected initial retrieval stack. `qdrant-client[fastembed]` supplies the Qdrant client and FastEmbed extra; the embedding model downloads on first use. Plain text, Markdown, and source code need no extra parser. PDF, DOCX, and HTML parser packages are installed, and their initial format loaders are implemented in `RAG/loaders.py`.

## Setup plan

The following is a setup sequence, not a record that the steps have already been completed:

1. Confirm Docker Desktop is running with the Docker VMM backend.
2. In PowerShell, create and start a persistent local Qdrant container:

   ```powershell
   docker volume create qdrant_data
   docker run -d --name qdrant --restart unless-stopped -p 127.0.0.1:6333:6333 -p 127.0.0.1:6334:6334 -v qdrant_data:/qdrant/storage qdrant/qdrant:v1.20.0
   ```

3. Recommended: create one project-wide virtual environment at the `mcp` repository root so Python components can share dependencies. Add `.venv/` to the repository `.gitignore`.

   ```powershell
   Set-Location 'C:\Users\bajaj\OneDrive\Documents\ChatGPT\MCP\mcp'
   py -3.14 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install --upgrade pip
   .\.venv\Scripts\python.exe -m pip install "qdrant-client[fastembed]"
   .\.venv\Scripts\python.exe -m pip install pypdf python-docx beautifulsoup4
   ```

4. Run `python -m RAG.cli ingest <file-or-folder>` to load documents, form semantic chunks, create local dense embeddings, and write payloads/vectors to Qdrant.
5. On first use, allow FastEmbed to download the selected model files. No API key is needed for the local retrieval path.
6. Validate ingestion and search with representative project questions; record the evaluation set and retrieval results before tuning thresholds or fusion.
7. Add a local generation model/runtime only after checking the computer's RAM/GPU and selecting an appropriate model.

## Implementation plan and status

- Initial pipeline code is present. Runtime validation against the user's running Qdrant instance, retrieval evaluation, and threshold tuning remain.
- [x] Read `MASTER_CHAT.md`, `AGENTS.md`, `PROJECT_CONTEXT.md`, and the component template.
- [x] Record the confirmed hybrid-retrieval and semantic-chunking directions.
- [x] Confirm the hybrid retrieval stack, local embedding model, Qdrant storage, and semantic-first chunking defaults.
- [x] Define initial supported source formats: text, Markdown, PDF, DOCX, HTML, and common source/config files.
- [x] Implement ingestion, indexing, hybrid retrieval, and provenance in `RAG/`.
- [ ] Evaluate chunk boundaries and retrieval against representative questions and expected source chunks.
- [ ] Add a local generator adapter if required by the first workflow.

## Component decision log

| ID | Date | Decision | Rationale / impact | Status |
| --- | --- | --- | --- | --- |
| RAG-001 | 2026-12-01 | Use hybrid retrieval: Qdrant BM25 plus dense vector retrieval, fused by RRF. | Balances exact term matching and semantic similarity; the user approved the hybrid design and technical choices. | Confirmed |
| RAG-002 | 2026-12-01 | Use semantic-first chunk boundaries with variable chunk lengths and only a model-input safety ceiling. | Embedding similarity identifies topic shifts; a fixed chunk size is not the primary boundary rule. | Confirmed |
| RAG-003 | 2026-12-01 | Use Qdrant locally via Docker Desktop/Docker VMM for the vector database. | User approved Qdrant and installed Docker with Docker VMM. | Confirmed |
| RAG-004 | 2026-12-01 | Use `BAAI/bge-small-en-v1.5` through FastEmbed and direct `qdrant-client`. | Local, free-to-run embedding path with no hosted embedding API or RAG framework dependency. | Confirmed |

## Open questions, assumptions, and risks

- **Open questions:** Which local LLM model should generate answers given the computer's RAM/GPU? What are the MCP-facing methods and access-control requirements? Which semantic-boundary and retrieval settings perform best on representative documents and questions?
- **Assumptions:** First prototype is local-first, single-user, and small-corpus. These assumptions need validation.
- **Risks and mitigations:** Embedding similarity approximates semantic continuity; it does not guarantee a perfect human interpretation of meaning. Calibrate the document-relative threshold using representative queries. Enforce the model input ceiling as a safety guard. Re-index when embedding model or chunk configuration changes.

## Change notes

- 2026-12-02: Synchronized the shared project overview and repository README with the implemented RAG scope; evidence retrieval is implemented, while runtime validation and quality evaluation remain pending.
- 2026-12-02: Updated CLI lifecycle behavior: init starts Qdrant and initializes its collection; start ensures only the container is running; ingest/search/delete ensure Qdrant is running; stop stops Qdrant and preserves its volume. Docker Desktop itself must already be running.
- 2026-12-05: Added contextual document-loader errors and stderr CLI diagnostics, including optional traceback output with `--verbose`; source text is not included in progress logs.

- 2026-12-01: Created from `COMPONENT_CHAT_TEMPLATE.md` after reading `MASTER_CHAT.md` and repository guidance. Recorded the confirmed hybrid retrieval stack, local Qdrant/FastEmbed choices, semantic-first chunking rules, Mermaid diagram, and setup sequence. Generator model remains open.
- 2026-12-01: Added the first Python pipeline implementation: text/Markdown/PDF/DOCX/HTML/code loaders, tokenizer-bounded semantic chunking, local BGE embeddings, Qdrant BM25+dense RRF retrieval, provenance results, and CLI commands. Runtime validation and retrieval evaluation remain.
