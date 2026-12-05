# MCP Business Workflow Kit

This repository is an early prototype of a reusable foundation for domain-specific AI workflows aimed at teams without dedicated technical staff. The intended approach is to build the foundation alongside one concrete workflow, then generalize capabilities based on what that example demonstrates.

## Project documents

- [`PROJECT_CONTEXT.md`](PROJECT_CONTEXT.md) — shared product vision, architecture, data, decisions, and open questions.
- [`MASTER_CHAT.md`](MASTER_CHAT.md) — notes and responsibilities for the master project chat.
- [`AGENTS.md`](AGENTS.md) — working and documentation guidance for agents.
- [`COMPONENT_CHAT_TEMPLATE.md`](COMPONENT_CHAT_TEMPLATE.md) — template for component-specific chat records.
- [`RAG_CHAT.md`](RAG_CHAT.md) — detailed RAG component design and implementation record.
- [`WEB_RESEARCH_MCP_CHAT.md`](WEB_RESEARCH_MCP_CHAT.md) — Web Research MCP design and implementation record.
- [`RAG_MCP_CHAT.md`](RAG_MCP_CHAT.md) — RAG MCP design and implementation record.
- [`WEB_RESEARCH_SKILL_CHAT.md`](WEB_RESEARCH_SKILL_CHAT.md) — reusable web-research skill design and implementation record.
- [`ORCHESTRATION_MCP_CHAT.md`](ORCHESTRATION_MCP_CHAT.md) — orchestration MCP design and implementation record.
- [`CLAUDE_DESKTOP_GUIDE.md`](CLAUDE_DESKTOP_GUIDE.md) — Windows setup and operating instructions for Claude Desktop.
- [`HOW_TO_USE.md`](HOW_TO_USE.md) — setup and practical usage guide for the whole project in Claude Desktop.

## Current prototype: RAG

The [`RAG/`](RAG/) package ingests local documents, creates semantic-first chunks and local embeddings, and retrieves evidence with hybrid Qdrant BM25 and dense-vector search fused by reciprocal rank fusion (RRF). It returns source-grounded evidence chunks; answer generation and MCP/orchestration integration are not implemented as part of this RAG pipeline.

For setup and CLI usage, see [`RAG/README.md`](RAG/README.md). Runtime validation against a live Qdrant instance and retrieval evaluation remain open; see [`RAG_CHAT.md`](RAG_CHAT.md).

## RAG MCP

The [`MCPs/RAGMCP/`](MCPs/RAGMCP/) package exposes the existing local RAG pipeline to MCP hosts. It starts and initializes Qdrant when a RAG tool is called, preserves the persistent volume when stopping Qdrant, and returns evidence without generating answers. See [`MCPs/RAGMCP/README.md`](MCPs/RAGMCP/README.md) for setup and chat-upload path requirements.

## Orchestration MCP

The [`MCPs/OrchestrationMCP/`](MCPs/OrchestrationMCP/) package uses a local deterministic heuristic to recommend parallel workstreams and persists plan status in SQLite. It does not call a model API or create/terminate subagents; the host manages their lifecycle. Edit `MCPs/OrchestrationMCP/config.json` and restart the MCP process to change its worker limits or state path; the [setup guide](MCPs/OrchestrationMCP/README.md) explains each setting. In Claude Code, [`skills/orchestration/SKILL.md`](skills/orchestration/SKILL.md) tells the master session how to use native subagents instead of requiring manually created chats.

The current planner matches task text to a fixed set of keywords and emits predefined workstream objectives. Treat it as a visible, reviewable planning scaffold; it does not infer dependencies or dynamically decompose arbitrary tasks.

## First MCP server: Web Research

The [`MCPs/WebResearchMCP/`](MCPs/WebResearchMCP/) package exposes read-only Exa web search and English Wikipedia search/page retrieval. It returns structured source evidence with provenance and does not generate answers. See [`MCPs/WebResearchMCP/README.md`](MCPs/WebResearchMCP/README.md) for setup and configurable usage limits; live provider validation remains open. It is not yet integrated with the local RAG ingestion pipeline.

## Project skills

- [`skills/web-research/SKILL.md`](skills/web-research/SKILL.md) — focused, source-grounded research through the Web Research MCP.
- [`skills/orchestration/SKILL.md`](skills/orchestration/SKILL.md) — use the planner and Claude Code native subagents for independent work instead of manually created chats.

## Operate from Claude Desktop

Follow [`CLAUDE_DESKTOP_GUIDE.md`](CLAUDE_DESKTOP_GUIDE.md) to configure the Web Research, RAG, and Orchestration MCPs as local stdio servers. Claude Desktop can use their tools; the current orchestration server records work plans but does not launch parallel subagents. Actual subagent execution is currently documented for Claude Code.

> **Where to find logs:** Claude Desktop stores MCP server logs in `%APPDATA%\Claude\logs`. Look for `mcp-server-web-research.log`, `mcp-server-project-rag.log`, and `mcp-server-project-orchestration.log` (filenames may vary by Desktop version). When running a server manually, its logs appear in the PowerShell window.
