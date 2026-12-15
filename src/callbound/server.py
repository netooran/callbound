# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later
"""stdio MCP entry point.

ping and list_audit_log are ungated. The write tools stage a change until
approve_proposal. On a client with no confirmation prompt, the caller can
approve its own write.
"""

from mcp.server import MCPServer
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from callbound import __version__
from callbound.gate import register_decision_tools
from callbound.reads import register_read_tools
from callbound.writes import register_write_tools

INSTRUCTIONS = (
    "callbound is a pre-alpha local stdio MCP server. "
    "ping does not read or write a ledger. "
    "tag_transaction, add_category_rule, and mark_transfer stage a change and "
    "do not apply it in that call. "
    "Each write requires an idempotency_key. The same key does not apply twice. "
    "A client that cannot show a confirm checkbox receives a pending id. "
    "approve_proposal applies that stored snapshot only. "
    "These tools are destructive so a host can prompt. "
    "With no prompt, the agent can call approve_proposal itself. "
    "decline_proposal drops it and leaves the ledger unchanged. "
    "list_audit_log is an ungated read."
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
    Do not use it for transactions, categories, or writes. It does not open the ledger.
    """
    return PingResult(status="ok", name="callbound", version=__version__)


register_decision_tools(mcp)
register_write_tools(mcp)
register_read_tools(mcp)


def main() -> None:
    """Serve MCP on stdin and stdout. This is the only transport."""
    mcp.run(transport="stdio")
