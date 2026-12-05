"""MCP tools for planning and tracking Claude Code subagent work."""

from __future__ import annotations

from typing import Any

from mcp.server import MCPServer

from MCPs.logging_utils import configure_logger, logged_tool

from .config import Settings
from .planner import PlanStore, assess


settings = Settings.load()
plans = PlanStore(settings.state_path)
mcp = MCPServer("Project Orchestration MCP")
logger = configure_logger("orchestration")


@mcp.tool()
@logged_tool(logger, "assess_task")
def assess_task(task: str) -> dict[str, Any]:
    """Assess a task for possible independent workstreams and suggest draft assignments.

    The local keyword heuristic is advisory, not an agent launcher or model-based analysis. Review
    dependencies and worker count before delegating through the host's own agent features.
    """
    result = assess(task, settings)
    logger.info("assess_task completed; should_delegate=%s workstreams=%d", result["should_delegate"], len(result["workstreams"]))
    return result


@mcp.tool()
@logged_tool(logger, "create_work_plan")
def create_work_plan(task: str) -> dict[str, Any]:
    """Assess a task and persist a draft work plan when parallel work is suggested.

    This tool only records work. It cannot start, inspect, or stop Claude chats or native
    subagents. Review proposed work items, launch independent work using the host if supported,
    then record progress with update_work_item.
    """
    assessment = assess(task, settings)
    if not assessment["should_delegate"]:
        logger.info("create_work_plan completed; no plan created because workstreams=%d", len(assessment["workstreams"]))
        return {"created": False, "assessment": assessment}
    items = [
        {"title": item["title"], "objective": item["objective"]}
        for item in assessment["workstreams"]
    ]
    plan = plans.create(task.strip(), items)
    logger.info("create_work_plan created a plan; work_items=%d", len(items))
    return {
        "created": True,
        **plan,
        "next_step": "Review the proposed work items, then have the host launch native subagents if appropriate. Report their progress with update_work_item.",
        "agent_control": "This MCP tracks plans only. It cannot launch, inspect, or terminate Claude chat sessions or Claude Code subagents.",
    }


@mcp.tool()
@logged_tool(logger, "update_work_item")
def update_work_item(plan_id: str, item_id: str, status: str, summary: str = "") -> dict[str, Any]:
    """Update one persisted work item's lifecycle status and concise result summary.

    Valid states are proposed, running, completed, failed, and cancelled. This records status only;
    it does not communicate with the worker or verify that work actually ran.
    """
    result = plans.update_item(plan_id, item_id, status, summary)
    logger.info("update_work_item completed; status=%s", status)
    return result


@mcp.tool()
@logged_tool(logger, "get_work_plan")
def get_work_plan(plan_id: str) -> dict[str, Any]:
    """Read a saved plan and its work-item statuses using its plan ID."""
    result = plans.get(plan_id)
    logger.info("get_work_plan completed; work_items=%d", len(result["work_items"]))
    return result


@mcp.tool()
@logged_tool(logger, "close_work_plan")
def close_work_plan(plan_id: str) -> dict[str, Any]:
    """Mark a saved plan closed after its work is complete or cancelled.

    Closing is a tracker operation only and does not terminate host-managed chats or subagents.
    """
    result = plans.close(plan_id)
    logger.info("close_work_plan completed")
    return result


def main() -> None:
    logger.info("Starting Project Orchestration MCP over stdio; state_path=%s", settings.state_path)
    mcp.run()


if __name__ == "__main__":
    main()
