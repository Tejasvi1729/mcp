# MASTER_CHAT

## Shared project alignment

This chat is the master project chat for the `mcp` repository. Read [`PROJECT_CONTEXT.md`](PROJECT_CONTEXT.md) at the start of work and whenever shared architecture, data, specifications, or decisions may have changed. Treat it as the central source of truth shared with all specialized chats. Follow [`AGENTS.md`](AGENTS.md) for repository-wide working and documentation practices.

Work independently on the task at hand. Keep project-wide architecture, data contracts, requirements, and decisions current in `PROJECT_CONTEXT.md`. Give each separate component chat its own `<COMPONENT_NAME>_CHAT.md`, created from [`COMPONENT_CHAT_TEMPLATE.md`](COMPONENT_CHAT_TEMPLATE.md). Keep the template's opening **Shared project alignment** section consistent across component chat documents.

## Master chat responsibilities

- Maintain the shared project picture in `PROJECT_CONTEXT.md` as requirements and decisions become known.
- Coordinate cross-component architecture and resolve conflicting assumptions by documenting a clear decision.
- Keep the component index and cross-component constraints current.
- Do not fill unknowns with guesses; mark them as proposals, assumptions, or open questions.

## Project-wide notes

Add master-chat notes here when they are useful, then promote durable shared decisions and specifications into `PROJECT_CONTEXT.md`.

### Current focus

- Shape a thin reusable foundation alongside a concrete first workflow. The repository now has a local RAG pipeline, RAG MCP, Web Research MCP, Orchestration MCP, and companion research/orchestration skills.
- The intended multi-worker approach is host-native subagents, not manually creating multiple chat sessions. Current implementation is Claude Code-specific at the skill level.
- Consider the trip-planning scenario for Jibhi and Shoja as a candidate example, not yet a committed first customer segment or MVP.
- Assess whether the current skeleton supports a credible end-to-end demo and identify any core capability that blocks that demo.
- Validate MCP host/provider connections and evaluate RAG retrieval against representative questions before calling the system customer-ready.
- Keep the research MCP and RAG pipeline documented as separate components until a web-to-RAG ingestion workflow is implemented.

### Next decisions to make

- Choose the first target team segment and workflow.
- Define the user value and success criteria for the first workflow.
- Use the first workflow to identify which capabilities should become reusable kit features.
- Identify components and their boundaries.
- Record concrete technical design choices and specifications as they are decided (for example, a chunking strategy and its parameters, if applicable).
- Decide which representative documents and questions will form the RAG evaluation set.
- Decide whether the first end-to-end workflow needs web research results to be added to the RAG knowledge base.
- Decide which MCP host is the first supported runtime and which orchestration behaviors it owns versus the MCP server.

### Working notes

- TBD
