"""Launch one project MCP server from Claude Desktop without relying on its working directory."""

from __future__ import annotations

import importlib
import sys
import traceback
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SERVERS = {
    "web-research": ("MCPs.WebResearchMCP.server", "web_research"),
    "project-rag": ("MCPs.RAGMCP.server", "rag"),
    "project-orchestration": ("MCPs.OrchestrationMCP.server", "orchestration"),
}


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in SERVERS:
        choices = ", ".join(sorted(SERVERS))
        print(f"Usage: python claude_desktop_launcher.py <server>; choose one of: {choices}", file=sys.stderr)
        return 2

    sys.path.insert(0, str(REPOSITORY_ROOT))
    module_name, component = SERVERS[sys.argv[1]]

    from MCPs.logging_utils import configure_logger

    logger = configure_logger(component)
    try:
        server_module = importlib.import_module(module_name)
        logger.info("Launching %s from repository root %s", sys.argv[1], REPOSITORY_ROOT)
        server_module.main()
    except Exception as error:
        logger.error("Could not start %s (%s).", sys.argv[1], type(error).__name__)
        logger.debug("Startup stack frames:\n%s", "".join(traceback.format_tb(error.__traceback__)))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
