# ORCHESTRATION_MCP_CHAT

## Shared project alignment

This chat owns the `ORCHESTRATION_MCP` component in the `mcp` repository. Read [`PROJECT_CONTEXT.md`](PROJECT_CONTEXT.md) at the start of work and whenever shared architecture, data, specifications, or decisions may have changed. Treat it as the central source of truth shared with the master and all specialized chats. Follow [`AGENTS.md`](AGENTS.md) for repository-wide working and documentation practices.

Work independently on the task at hand. Keep component-specific design and implementation details in this document. Record decisions that affect shared architecture, data contracts, requirements, or other components in `PROJECT_CONTEXT.md` too. Component chat documents use the same opening **Shared project alignment** section, with only the component name changed.

## Component summary

- **Purpose:** Produce bounded delegation recommendations and persist work-plan status for an MCP host that can run subagents.
- **Status:** Initial Python MCP implementation and companion skill are present; MCP-host and Claude Code behavior remain unvalidated.
- **Owner chat:** `ORCHESTRATION_MCP` component chat.
- **Related components:** RAG MCP, Web Research MCP, task-orchestration skill, future package-kit host.
- **Code locations:** `MCPs/OrchestrationMCP/`; `skills/orchestration/SKILL.md`.

## Responsibilities and boundaries

- **Owns:** A deterministic no-model task heuristic, configured worker limits, persistent plan/work-item status, and MCP tools for assessing, creating, updating, retrieving, and closing plans.
- **Does not own:** Model inference, Claude UI/session creation, Claude Code subagent creation/termination, MCP tool execution by workers, or final synthesis.
- **Upstream dependencies:** MCP host, local project config, a task request, and optional Claude Code native subagent support.
- **Downstream dependents:** Master Claude Code session and planned worker sessions; existing RAG/Web Research MCPs remain separately configured tools.

## Requirements

### Functional

- Assess a task without an LLM/API call and recommend delegation only when enough configured workstream signals are found.
- Produce titled objectives, a worker count capped by config, and the master session as synthesis owner.
- Persist plan records and let the host update worker progress, read a plan, and close it.
- Tell consumers explicitly that these operations manage plans, not agent/session lifecycles.

### Non-functional

- Performance and capacity: Local heuristic and SQLite; configured worker cap is 2–12, with a default of 4. The current heuristic exposes at most four predefined workstream categories.
- Reliability and recovery: SQLite plans survive MCP restarts. Unknown plan/item IDs and unsupported status values return errors. Any supported status can currently replace an item's prior status while its plan is open; there is no transition graph.
- Security and privacy: Local task text and summaries are stored in a user-local SQLite database; no model API, network, or subprocess is used. Keep summaries concise and avoid secrets.
- Accessibility/operability: Official Python MCP SDK v2 over stdio; settings are in `config.json`, state location can be overridden with `ORCHESTRATION_STATE_PATH`.

## Architecture

- **Component design:** Thin MCP server around a deterministic keyword matcher and SQLite plan store. It matches task text against a fixed vocabulary and returns predefined objectives; it does not generate a task-specific decomposition. No LangChain or hosted model is used.
- **Key modules/services:** `config.py` loads settings; `planner.py` selects workstreams and manages plan records; `server.py` exposes tools; `skills/orchestration/SKILL.md` instructs Claude Code how to delegate using native subagents.
- **Execution and lifecycle:** Host launches `python -m MCPs.OrchestrationMCP.server`. Plan items start as `proposed`; the Claude Code skill asks the host to run suitable items as native subagents, and the master session records status. Closing a plan does not terminate workers. The implementation currently allows closing a plan even if items remain proposed or running; after closure, item updates are rejected.
- **Configuration use:** Edit `MCPs/OrchestrationMCP/config.json`, then restart the MCP process; settings load once at startup. `ORCHESTRATION_STATE_PATH` in the host environment overrides the JSON `state_path`.
- **External services:** None.
- **Failure modes and recovery:** Invalid config prevents startup; invalid task, plan ID, item ID, or status yields a tool error. SQLite state persists across restarts.

## Data design

- **Inputs:** Task text; plan ID; work item ID; work item status and summary.
- **Outputs:** Delegation assessment with workstream titles/objectives; plan ID, status and work items; updated state.
- **Schemas and entities:** Plan `{plan_id, task, status, created_at, work_items}`. Work item `{item_id, title, objective, status, summary}`.
- **Validation and transformation:** Trim task, enforce configured maximum length, use keyword signals to select predefined workstreams, cap number by max workers; summary truncated to 4,000 chars.
- **Storage, retention, and deletion:** SQLite file under platform user-local application state by default. No retention/cleanup policy yet; closing is a status change, not deletion.
- **Sensitive data handling:** Task and summary text may contain user-provided content and are stored locally without encryption. Avoid putting secrets in these fields.

## Interfaces and contracts

- **APIs/events:** MCP tools `assess_task(task)`, `create_work_plan(task)`, `update_work_item(plan_id, item_id, status, summary="")`, `get_work_plan(plan_id)`, `close_work_plan(plan_id)`.
- **Shared contracts consumed:** None beyond MCP SDK.
- **Contracts exposed:** JSON-compatible assessment and plan records. Work item statuses: `proposed`, `running`, `completed`, `failed`, `cancelled`; plan status: `open`, `closed`.
- **Errors, retries, and timeouts:** Local synchronous calls; no retry behavior required.
- **Compatibility/versioning:** Initial v0.1 contracts; no migration/versioning layer yet.

## Technology decisions

| Area | Choice | Status | Rationale / implications |
|---|---|---|---|
| Language/framework | Python and official `mcp` SDK v2 | Selected | Consistent with existing MCPs. |
| Libraries/services | Python standard library plus `mcp` | Selected | Avoids additional runtime dependencies and model/API use. |
| Persistence | SQLite in user-local application state | Selected | Keeps plans across MCP restarts without an external service. |
| Planning | Deterministic keyword heuristic | Selected for initial prototype | Provides a code-owned first split; misses semantic nuance and should be reviewed. |
| Worker runtime | Claude Code native subagents, directed by skill | Host-dependent | MCP cannot start/stop host-owned subagents or create Claude UI chats. |
| Testing/observability | Timestamped stderr startup/tool/failure logs; debug stack frames omit task text and exception text | Implemented; MCP host runtime remains pending | Plan contents stay in the local plan database by design, not in diagnostic logs. |

## Implementation plan and status

- [x] Read repository guidance and existing component architecture.
- [x] Implement bounded heuristic and plan lifecycle tools.
- [x] Add companion skill instructions for Claude Code.
- [x] Document project/component boundaries and setup.
- [ ] Validate server startup and tool behavior in an MCP host with Claude Code native subagents.
- [ ] Improve task decomposition using feedback from representative tasks.

## Component decision log

| ID | Date | Decision | Rationale / impact | Status |
|---|---|---|---|---|
| ORCH-001 | 2026-12-05 | Use a no-model deterministic planner to propose workstreams; leave actual worker creation to host-native subagents. | Avoids model API fees and does not pretend MCP can control Claude chat/session UI. | Confirmed |
| ORCH-002 | 2026-12-05 | Persist plan/work-item status in local SQLite and make close a plan status change only. | Supports resuming status across MCP restarts while respecting host ownership of subagent lifecycle. | Confirmed |

## Open questions, assumptions, and risks

- **Open questions:** Which Claude Code host/version will load the MCP and skill? Should a plan be prevented from closing while work items remain active? Should plan retention/deletion be configurable? Which real tasks should tune the initial workstream vocabulary?
- **Assumptions:** Host can load this stdio MCP and discover the skill; when running in Claude Code, native subagents are available.
- **Risks and mitigations:** Keyword heuristic may miss dependencies or split falsely; label it as advisory, return a review reminder, and keep master synthesis in one session. Plan closure cannot cancel running Claude Code subagents and currently does not prevent closing with active items, which makes their status un-updatable afterward.

## Change notes

- 2026-12-05: Added the initial orchestration MCP, local config/state, and Claude Code delegation skill. Host-level subagent lifecycle remains outside MCP control.
- 2026-12-05: Synchronized component notes with the implementation: worker cap is 2–12, proposed objectives are predefined templates, and item statuses have no transition graph.
- 2026-12-05: Expanded tool descriptions, added safe stderr diagnostics, and documented Claude Desktop use as manual plan tracking; only Claude Code's native subagents execute parallel work in the current design.
