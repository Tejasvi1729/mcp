"""MCP tools for planning and tracking Claude Code subagent work."""

from __future__ import annotations

from typing import Any

from mcp.server import MCPServer

from .config import Settings
from .planner import PlanStore, assess


settings = Settings.load()
plans = PlanStore(settings.state_path)
mcp = MCPServer("Project Orchestration MCP")


@mcp.tool()
def assess_task(task: str) -> dict[str, Any]:
    """Assess whether a request has parallel workstreams and suggest titled subagent tasks."""
    return assess(task, settings)


@mcp.tool()
def create_work_plan(task: str) -> dict[str, Any]:
    """Create a persistent work plan. In Claude Code, use its native subagents for the proposed items; this tool does not launch chat sessions or agents."""
    assessment = assess(task, settings)
    if not assessment["should_delegate"]:
        return {"created": False, "assessment": assessment}
    items = [
        {"title": item["title"], "objective": item["objective"]}
        for item in assessment["workstreams"]
    ]
    plan = plans.create(task.strip(), items)
    return {
        "created": True,
        **plan,
        "next_step": "Review the proposed work items, then have the host launch native subagents if appropriate. Report their progress with update_work_item.",
        "agent_control": "This MCP tracks plans only. It cannot launch, inspect, or terminate Claude chat sessions or Claude Code subagents.",
    }


@mcp.tool()
def update_work_item(plan_id: str, item_id: str, status: str, summary: str = "") -> dict[str, Any]:
    """Record a proposed, running, completed, failed, or cancelled work item and its result summary."""
    return plans.update_item(plan_id, item_id, status, summary)


@mcp.tool()
def get_work_plan(plan_id: str) -> dict[str, Any]:
    """Get a plan and the latest status of its work items."""
    return plans.get(plan_id)


@mcp.tool()
def close_work_plan(plan_id: str) -> dict[str, Any]:
    """Close a completed plan. This does not terminate any host-managed subagents."""
    return plans.close(plan_id)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
