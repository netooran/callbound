# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Ungated read tools."""

from typing import Literal

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from callbound.store.audit import list_events
from callbound.store.db import get_connection

_MAX_LIMIT = 200
AuditAction = Literal["propose", "approve", "decline", "cancel", "apply", "replay"]


class AuditEvent(BaseModel):
    """One audit row, oldest-first within the requested window."""

    id: int
    occurred_at: str = Field(description="UTC timestamp, YYYY-MM-DDTHH:MM:SSZ.")
    action: str
    tool: str
    arguments: dict[str, object]
    call_digest: str
    idempotency_key: str | None = None
    pending_id: str | None = None
    subjects: list[str]


class AuditLog(BaseModel):
    """Audit events. Listing them does not change the ledger."""

    events: list[AuditEvent]


async def list_audit_log(
    action: AuditAction | None = None,
    transaction_id: str | None = None,
    limit: int = 50,
) -> AuditLog:
    """List audit events. Optionally filter by one of the six actions or a transaction id.

    This read is ungated. It does not ask for approval and it does not
    change the ledger. An unknown action is refused rather than looking empty.
    """
    if limit < 1 or limit > _MAX_LIMIT:
        raise ToolError(f"limit must be from 1 to {_MAX_LIMIT}")
    if action is not None and action not in (
        "propose",
        "approve",
        "decline",
        "cancel",
        "apply",
        "replay",
    ):
        raise ToolError("action must be propose, approve, decline, cancel, apply, or replay")
    if transaction_id == "":
        transaction_id = None
    rows = list_events(
        get_connection(),
        action=action,
        transaction_id=transaction_id,
        limit=limit,
    )
    return AuditLog(events=[AuditEvent.model_validate(row) for row in rows])


def register_read_tools(server: MCPServer) -> None:
    """Register list_audit_log."""
    server.tool(
        title="List audit log",
        annotations=ToolAnnotations(
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
    )(list_audit_log)
