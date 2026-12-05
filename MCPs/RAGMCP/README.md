# RAG MCP

This MCP exposes the existing [`RAGPipeline`](../../RAG/pipeline.py) to a chat host. It does not duplicate document loading, semantic chunking, FastEmbed, Qdrant hybrid retrieval, or answer generation.

## Install

From the repository root in PowerShell, install the existing RAG dependencies and MCP SDK into the shared virtual environment:

```powershell
.\.venv\Scripts\python.exe -m pip install -r RAG\requirements.txt -r MCPs\RAGMCP\requirements.txt
```

Docker Desktop must be installed and running when a RAG tool is called. Starting the MCP server itself does not start Docker or Qdrant.

## Chat file uploads

`ingest_file(path)` accepts a local path to an existing supported file. A chat attachment can be indexed this way only if the MCP host can provide the uploaded file's local path to the tool and the server process can read that path. MCP does not provide a universal attachment-to-file-path bridge; host support varies.

For safety, paths must be inside `RAG_ALLOWED_ROOTS`. By default, only the repository root is allowed. On Windows, add the host's upload/temp directory using a semicolon-separated list before launching the server:

```powershell
$env:RAG_ALLOWED_ROOTS = 'C:\Users\your-name\Documents\MCPUploads;C:\Users\your-name\AppData\Local\Temp\ChatUploads'
```

Use the actual upload directory exposed by your chat host. If it cannot expose attachments by path, this MCP cannot ingest a chat attachment directly until a host-specific bridge is added. `ingest_path` also accepts a folder under an allowed root and can scan recursively.

## Run and connect

The MCP host should launch this command from the repository root:

```powershell
.\.venv\Scripts\python.exe -m MCPs.RAGMCP.server
```

For an MCP host with JSON server configuration, the entry is generally shaped like this (adapt the config location/schema to the host):

```json
{
  "mcpServers": {
    "project-rag": {
      "command": "C:\\Users\\your-name\\OneDrive\\Documents\\ChatGPT\\MCP\\mcp\\.venv\\Scripts\\python.exe",
      "args": ["-m", "MCPs.RAGMCP.server"],
      "cwd": "C:\\Users\\your-name\\OneDrive\\Documents\\ChatGPT\\MCP\\mcp",
      "env": {
        "RAG_ALLOWED_ROOTS": "C:\\Users\\your-name\\Documents\\MCPUploads"
      }
    }
  }
}
```

Use the same Python environment that has both RAG and MCP requirements installed. No Exa key or generator model is needed for this MCP.

## Tools and lifecycle

- `initialize_rag()` starts Qdrant if needed and creates/checks the configured collection and indexes.
- `ingest_file(path)` indexes one supported file; `ingest_path(path, recursive=true)` indexes a file or folder.
- `search_knowledge(query, top_k=5, source_path?, content_type?)` returns ranked evidence with text and provenance.
- `delete_source(path)` removes that file's indexed chunks; it does not delete the source file.
- `stop_qdrant()` stops only the Qdrant Docker container. It preserves `qdrant_data`, does not stop the MCP process, and does not delete the RAG pipeline or its data.

Every initialize, ingest, search, and delete operation checks/starts Qdrant and rechecks the collection/indexes before using the existing Python API. After `stop_qdrant()`, the next RAG operation starts Qdrant and initializes it again. The MCP does not automatically stop Docker when its server process exits.

Search returns evidence only. The chat model uses those results to write an answer; the server does not generate one.

## Diagnostics

The server writes timestamped tool and lifecycle events to stderr, including result or file counts and safe failure descriptions. Unexpected tool errors tell the host to check the MCP server log; debug level adds stack frames without logging tool arguments or document text. Stdout remains reserved for MCP protocol messages. Configure `MCP_LOG_LEVEL=DEBUG` in the host environment when investigating a failure.

## Status

The MCP wrapper and documentation are implemented. Python syntax compilation is the available verification; runtime MCP-host and live Docker/Qdrant validation remains pending because the MCP SDK is not installed in the current environment and a live RAG operation was not run.
