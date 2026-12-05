# MCP Servers

Each MCP server has its own folder here with its implementation, dependencies, and setup instructions. Shared architecture and component decisions are recorded in the repository-level project context and component chat documents.

- [`WebResearchMCP/`](WebResearchMCP/) — read-only Exa and English Wikipedia research tools. See its [setup and usage guide](WebResearchMCP/README.md) and the repository's [component design record](../WEB_RESEARCH_MCP_CHAT.md).
- [`RAGMCP/`](RAGMCP/) — exposes the local RAG pipeline to an MCP host, including ingestion, search, and indexed-source deletion. See its [setup and usage guide](RAGMCP/README.md) and [component design record](../RAG_MCP_CHAT.md).
- [`OrchestrationMCP/`](OrchestrationMCP/) — local delegation planning and work-plan tracking. It does not manage host subagent lifecycle; pair it with the repository's orchestration skill in a host that supports native subagents. See its [setup guide](OrchestrationMCP/README.md) and [component design record](../ORCHESTRATION_MCP_CHAT.md).
