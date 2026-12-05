"""Shared stderr logging and safe error reporting for stdio MCP servers."""

from __future__ import annotations

import logging
import os
import sys
import traceback
from collections.abc import Callable
from functools import wraps
from typing import ParamSpec, TypeVar

P = ParamSpec("P")
R = TypeVar("R")


def configure_logger(component: str) -> logging.Logger:
    """Return a component logger that writes diagnostics to stderr, never MCP stdout."""
    logger = logging.getLogger(f"mcp_business_kit.{component}")
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        logger.addHandler(handler)
    configured_level = os.getenv("MCP_LOG_LEVEL", "INFO").upper()
    logger.setLevel(getattr(logging, configured_level, logging.INFO))
    logger.propagate = False
    return logger


def logged_tool(logger: logging.Logger, tool_name: str) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Log tool failures without recording tool arguments, queries, or document text."""

    def decorate(function: Callable[P, R]) -> Callable[P, R]:
        @wraps(function)
        def wrapped(*args: P.args, **kwargs: P.kwargs) -> R:
            try:
                return function(*args, **kwargs)
            except ValueError as error:
                # Validation and expected provider errors are already written for end users.
                logger.warning("Tool %s could not complete: %s", tool_name, error)
                raise
            except Exception as error:
                # Log the exception type and stack frames, but not exception text or tool arguments.
                # HTTP client exception text can contain URLs or request-specific data.
                logger.error("Tool %s failed unexpectedly (%s).", tool_name, type(error).__name__)
                logger.debug(
                    "Tool %s stack frames:\n%s",
                    tool_name,
                    "".join(traceback.format_tb(error.__traceback__)),
                )
                raise RuntimeError(
                    f"{tool_name} failed unexpectedly. Check this MCP server's log for diagnostic details."
                ) from None

        return wrapped

    return decorate
