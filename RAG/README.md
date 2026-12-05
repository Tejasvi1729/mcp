# Local RAG pipeline

This folder implements the local RAG pipeline from ingestion through hybrid retrieval. It uses local FastEmbed inference with `BAAI/bge-small-en-v1.5`, Qdrant full-text BM25, dense-vector search, and Qdrant RRF fusion. It does not call an LLM to write answers; `search` returns evidence chunks. The repository also has a separate Web Research MCP, but automatic ingestion of its results into this pipeline is not implemented.

The component's design decisions, detailed architecture, and current validation status are documented in [`../RAG_CHAT.md`](../RAG_CHAT.md). Shared product and architecture context is in [`../PROJECT_CONTEXT.md`](../PROJECT_CONTEXT.md).

## Setup

Run from the `mcp` repository root in PowerShell:

```powershell
Set-Location 'C:\Users\bajaj\OneDrive\Documents\ChatGPT\MCP\mcp'
.\.venv\Scripts\python.exe -m pip install -r RAG\requirements.txt
```

The init command starts the Qdrant container if needed, then creates the collection and indexes. Qdrant stays running until you stop it:

```powershell
.\.venv\Scripts\python.exe -m RAG.cli init
```

The first embedding operation downloads the BGE model files into FastEmbed's local cache. No embedding API key is needed.

## Use

Ingest an individual file or recursively ingest supported files in a folder. If Qdrant is stopped, the command starts it and leaves it running.

```powershell
.\.venv\Scripts\python.exe -m RAG.cli ingest 'C:\path\to\knowledge'
.\.venv\Scripts\python.exe -m RAG.cli ingest 'C:\path\to\notes.pdf'
```

Search with hybrid retrieval (20 BM25 and 20 dense candidates, fused with RRF, top 5 by default):

```powershell
.\.venv\Scripts\python.exe -m RAG.cli search 'How does the project handle user sessions?'
.\.venv\Scripts\python.exe -m RAG.cli search 'invoice retry policy' --top-k 8 --content-type md
```

CLI progress and error messages go to stderr, leaving search evidence on stdout. If a command fails and you need a Python traceback, place `--verbose` before the subcommand:

```powershell
.\.venv\Scripts\python.exe -m RAG.cli --verbose ingest 'C:\path\to\knowledge'
```

Delete the indexed chunks for one source file:

```powershell
.\.venv\Scripts\python.exe -m RAG.cli delete 'C:\path\to\notes.pdf'
```

Supported input formats are `.txt`, `.md`, `.markdown`, `.pdf`, `.docx`, `.html`, `.htm`, and common source/config formats listed in `loaders.py`. Scanned PDFs need OCR, which is not included. Word tables and image contents are not extracted yet.

Start Qdrant without initializing the collection, or stop it when you are done:

    .\.venv\Scripts\python.exe -m RAG.cli start
    .\.venv\Scripts\python.exe -m RAG.cli stop

These commands manage the Qdrant container, not Docker Desktop itself; Docker Desktop must already be open. Ingest/search CLI processes exit when their operation finishes. Press Ctrl+C to interrupt an operation; Qdrant remains running until you issue the stop command. Stopping Qdrant preserves the qdrant_data volume.

## Python API

The Python API does not start or stop Docker itself. Start Qdrant first with the CLI start command, then call RAGPipeline methods; use the CLI stop command when finished.

For chat/MCP access, see [`../MCPs/RAGMCP/README.md`](../MCPs/RAGMCP/README.md). The RAG MCP starts Qdrant and checks the collection before each tool operation; the Python API remains the shared pipeline implementation.

```python
from RAG import RAGPipeline

with RAGPipeline() as rag:
    rag.ingest_path(r'C:\path\to\knowledge')
    evidence = rag.retrieve('How does the project handle user sessions?', top_k=5)
    for item in evidence:
        print(item.source_path, item.section_or_symbol, item.text)
```

Configuration can be overridden with `QDRANT_URL`, `RAG_COLLECTION`, `RAG_EMBEDDING_MODEL`, `RAG_MAX_EMBEDDING_TOKENS`, `RAG_PREFETCH_LIMIT`, and `RAG_TOP_K` environment variables. If changing embedding model or dimensions, create a fresh collection/re-index rather than mixing vectors.
