---
name: task-orchestration
description: Plan parallel work through Project Orchestration MCP and, when running in Claude Code, delegate independent work items to native subagents.
---

# Task orchestration

Use the Project Orchestration MCP when a request appears to contain independent workstreams that can proceed concurrently.

1. Call `assess_task(task)` for a quick delegation recommendation. The planner is a local keyword heuristic; inspect the result and use judgment rather than treating it as authoritative.
2. If multiple workstreams are genuinely independent and useful, call `create_work_plan(task)`. Review its titles/objectives and adjust the delegation decision if they do not fit the request.
3. In Claude Code, start native subagents for suitable proposed items. Give each only its own objective and the necessary context/tools. Keep final integration and synthesis in the master session.
4. Record worker progress and a concise result using `update_work_item(plan_id, item_id, status, summary)`. Use `get_work_plan` when resuming or checking progress.
5. When the overall work is complete, call `close_work_plan(plan_id)`.

Do not describe a plan record as an agent or chat session. The MCP does not start, inspect, or terminate Claude sessions or subagents. If the current host has no native subagent support, present the proposed plan as informational and do not ask the user to recreate the work as multiple manual chats.

Use one session for simple, sequential, or tightly coupled tasks. Do not create parallel work just because a task sounds broad. Respect the configured worker cap and the host's approval controls.
