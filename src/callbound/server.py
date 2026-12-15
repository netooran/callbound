# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later
"""stdio MCP entry point.

ping is the health check. approve_proposal and decline_proposal decide a
stored snapshot. Write tools that create a snapshot are registered separately.
"""

from mcp.server import MCPServer
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from callbound import __version__
from callbound.gate import register_decision_tools

INSTRUCTIONS = (
    "callbound is a pre-alpha local stdio MCP server. "
    "ping does not read or write a ledger. "
    "approve_proposal applies one stored pending snapshot and no other call. "
    "decline_proposal drops that snapshot and leaves the ledger unchanged. "
    "Both tools are destructive, so a host app can prompt before they run. "
    "On a client that shows no confirmation prompt, the caller can approve "
    "its own pending snapshot."
)

mcp = MCPServer(
    "callbound",
    version=__version__,
    instructions=INSTRUCTIONS,
    log_level="WARNING",
)


class PingResult(BaseModel):
    """Health payload. No ledger data."""

    status: str = Field(description="ok when the server handled the call.")
    name: str = Field(description="Server name.")
    version: str = Field(description="Installed package version.")


@mcp.tool(
    title="Ping",
    annotations=ToolAnnotations(
        read_only_hint=True,
        destructive_hint=False,
        idempotent_hint=True,
        open_world_hint=False,
    ),
)
def ping() -> PingResult:
    """Report that this callbound process is up, and which version it is.

    Use when checking that the stdio server started.
    Do not use it for transactions, categories, or writes. This build has no ledger.
    """
    return PingResult(status="ok", name="callbound", version=__version__)


register_decision_tools(mcp)


def main() -> None:
    """Serve MCP on stdin and stdout. This is the only transport."""
    mcp.run(transport="stdio")
