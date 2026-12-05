# Orchestration MCP

A local, no-model MCP that recommends independent workstreams and tracks their status. It is designed to pair with Claude Code's native subagents and the repository skill at `skills/orchestration/SKILL.md`.

## Important boundary

This MCP does **not** create separate Claude chats, launch or terminate Claude Code subagents, or inspect their runtime. MCP servers cannot control those host-owned lifecycles. The server creates a work-plan record; Claude Code is responsible for deciding whether and how to run native subagents. The tool response and skill state this explicitly.

The task split is a deterministic keyword heuristic. It makes no model/API calls and is advisory; review it before delegation. The master session should perform final synthesis.

## Install and run

From the repository root in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r MCPs\OrchestrationMCP\requirements.txt
.\.venv\Scripts\python.exe -m MCPs.OrchestrationMCP.server
```

Configure the server in the MCP host using the same command and repository working directory. Example JSON entry:

```json
{
  "mcpServers": {
    "project-orchestration": {
      "command": "C:\\path\\to\\mcp\\.venv\\Scripts\\python.exe",
      "args": ["-m", "MCPs.OrchestrationMCP.server"],
      "cwd": "C:\\path\\to\\mcp"
    }
  }
}
```

In Claude Code, make the skill available from `skills/orchestration/SKILL.md` and configure this MCP. The skill tells the master to assess, review, create a plan, run suitable native subagents, report their status, and close the plan.

## Configuration

Edit `MCPs/OrchestrationMCP/config.json`:

| Setting | Default | Meaning |
|---|---:|---|
| `max_workers` | `4` | Upper bound for recommended parallel workstreams (allowed range 2–12) |
| `min_parallel_workstreams` | `2` | Minimum signal-matched streams before recommending delegation |
| `max_task_characters` | `12000` | Maximum accepted task length |
| `state_path` | empty | Optional SQLite path; empty uses the OS user-local application-state directory |

`ORCHESTRATION_STATE_PATH` overrides the configured database location. Plans store task text and work-item summaries locally in SQLite without encryption; avoid including secrets.

The current planner defines four workstream categories, so setting `max_workers` above four does not create additional categories.

### How to change the config

1. Stop or restart the Orchestration MCP from the host before editing its settings.
2. Open `MCPs/OrchestrationMCP/config.json` in a text editor and change the JSON values. Keep double quotes around names and text values, and do not add comments or a trailing comma.
3. Save the file and start/restart the MCP process. Settings are read once when the server starts; a running process will not pick up edits automatically.
4. Call `assess_task` to see the active worker limit reflected in its response.

For example, to allow at most two proposed workstreams and require two detected streams before recommending delegation:

```json
{
  "max_workers": 2,
  "min_parallel_workstreams": 2,
  "max_task_characters": 12000,
  "state_path": ""
}
```

`state_path` controls where plan records are stored; changing it makes the server use a different database and therefore the plans in the previous database will not appear. Leave it empty to use the default local application-state path. `ORCHESTRATION_STATE_PATH`, when set in the MCP host environment, takes precedence over the JSON setting.

## Tools

- `assess_task(task)` returns whether delegation is recommended, workstream titles/objectives, and the configured cap. It does not persist a plan.
- `create_work_plan(task)` persists the assessment as proposed work items, or returns the assessment without a plan when it sees fewer than the configured minimum number of streams.
- `update_work_item(plan_id, item_id, status, summary="")` records `proposed`, `running`, `completed`, `failed`, or `cancelled` and a concise summary.
- `get_work_plan(plan_id)` retrieves the plan and current item states.
- `close_work_plan(plan_id)` marks the plan closed. It does not terminate workers.

## State and limitations

Plan records persist across server restarts. Closing a plan is not deletion; no cleanup/retention tool is provided yet. The current implementation permits closing a plan while items are still proposed or running; once closed, item updates are rejected. The heuristic recognizes only the fixed workstream vocabulary in `planner.py` and emits predefined objectives, so a weak/no delegation recommendation does not prove a task has no parallel structure. Host-level subagent creation, approval, visibility, and termination are outside the MCP contract.

## Diagnostics

The server logs startup, tool outcomes, and safe failure descriptions to stderr. Plan task text and work-item summaries are persisted by design, but are not copied into diagnostic logs. Unexpected errors include a host-facing hint to inspect the MCP server log; `MCP_LOG_LEVEL=DEBUG` adds stack frames without exception text.
