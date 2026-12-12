# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later
"""stdio MCP entry point.

This build exposes ping only. Statement ingest, reads, and gated writes are
not part of the skeleton.
"""

from mcp.server import MCPServer
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from callbound import __version__

INSTRUCTIONS = (
    "callbound is a pre-alpha local stdio MCP server. "
    "The only tool is ping. It does not read or write a ledger."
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


def main() -> None:
    """Serve MCP on stdin and stdout. This is the only transport."""
    mcp.run(transport="stdio")
