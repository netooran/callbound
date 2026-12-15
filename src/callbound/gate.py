# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Approval gate for write tools.

A client that supports form elicitation is shown the exact tool, arguments,
and diff, plus a confirm checkbox. The write runs only when that checkbox
is confirmed and the same call is retried. Decline and cancel store nothing.

A client that cannot show the form gets a pending proposal. approve_proposal
applies that stored snapshot only. decline_proposal drops it.
"""

import hashlib
import sqlite3
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from mcp.server import MCPServer
from mcp.server.elicitation import (
    CancelledElicitation,
    DeclinedElicitation,
    ElicitationResult,
)
from mcp.server.mcpserver import Context, Elicit
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from callbound.store.audit import canonical_json, insert_event, record_event
from callbound.store.binding import call_digest
from callbound.store.db import get_connection
from callbound.store.errors import IdempotencyConflict, LedgerError
from callbound.store.idempotency import commit_once, lookup, require_idempotency_key
from callbound.store.pending import (
    get_pending,
    get_pending_by_key,
    insert_pending,
    set_pending_status,
)

Describe = Callable[[sqlite3.Connection, Mapping[str, Any]], tuple[dict[str, Any], list[str]]]
Apply = Callable[[sqlite3.Connection, Mapping[str, Any]], dict[str, Any]]


class ConfirmForm(BaseModel):
    """Checkbox shown before a write is stored."""

    confirm: bool = Field(
        title="Confirm",
        description="Apply this exact call. Leave unchecked to store nothing.",
    )


class NoForm(BaseModel):
    """Sentinel: this client did not declare form elicitation."""

    reason: Literal["no_form"] = "no_form"


class StoredResult(BaseModel):
    """Sentinel: this idempotency key already has a result."""

    payload: dict[str, Any]


class WriteResult(BaseModel):
    """Normal result for a gated write, including decline and cancel."""

    status: Literal["applied", "declined", "cancelled", "pending"]
    tool: str
    idempotency_key: str
    pending_id: str | None = None
    preview: str
    diff: dict[str, Any]
    outcome: dict[str, Any] | None = None


@dataclass(frozen=True)
class WriteSpec:
    """How one write tool previews and applies a call."""

    tool: str
    describe: Describe
    apply: Apply


_SPECS: dict[str, WriteSpec] = {}
_LEDGER_CHANGED = "the ledger changed since this proposal; use a new idempotency_key"


def register_spec(spec: WriteSpec) -> None:
    """Register the preview and apply functions for a write tool."""
    _SPECS[spec.tool] = spec


def unregister_spec(tool: str) -> None:
    """Drop a spec. Tests use this so a probe tool does not leak."""
    _SPECS.pop(tool, None)


def supports_form(ctx: Context[Any, Any]) -> bool:
    """True when the client declared form elicitation.

    A bare `elicitation` capability with no mode counts as form support.
    URL-only elicitation does not.
    """
    capabilities = ctx.client_capabilities
    elicitation = None if capabilities is None else capabilities.elicitation
    if elicitation is None:
        return False
    return elicitation.form is not None or elicitation.url is None


def preview_message(tool: str, arguments: Mapping[str, Any], diff: Mapping[str, Any]) -> str:
    """Show the exact call. The checkbox is a separate form field."""
    return "\n".join(
        (
            "Confirm this exact call before anything is stored.",
            f"Tool: {tool}",
            f"Arguments: {canonical_json(dict(arguments))}",
            f"Diff: {canonical_json(dict(diff))}",
            "Check confirm to allow this call. Decline or cancel stores nothing.",
            "If no checkbox is shown, call approve_proposal with the pending id,",
            "or decline_proposal to drop this snapshot.",
        )
    )


def decide_confirmation(
    ctx: Context[Any, Any],
    tool: str,
    arguments: Mapping[str, Any],
) -> Elicit[ConfirmForm] | NoForm | StoredResult:
    """Choose a form, a pending fallback, or a stored result for this call."""
    try:
        return _decide(ctx, tool, arguments)
    except LedgerError as exc:
        raise ToolError(str(exc)) from exc


def finish_gated(
    decision: ElicitationResult[ConfirmForm],
    *,
    tool: str,
    arguments: Mapping[str, Any],
) -> WriteResult:
    """Apply, decline, cancel, or return a pending or stored result."""
    try:
        return _finish(decision, tool=tool, arguments=arguments)
    except LedgerError as exc:
        raise ToolError(str(exc)) from exc


async def approve_proposal(pending_id: str) -> WriteResult:
    """Apply one stored pending snapshot.

    The arguments are the ones stored with the pending id. A second approve
    of the same id returns the first result and does not write again.
    """
    try:
        return _approve(pending_id)
    except LedgerError as exc:
        raise ToolError(str(exc)) from exc


async def decline_proposal(pending_id: str) -> WriteResult:
    """Drop one pending snapshot. The ledger overlay is left as it was."""
    try:
        return _decline(pending_id)
    except LedgerError as exc:
        raise ToolError(str(exc)) from exc


def register_decision_tools(server: MCPServer) -> None:
    """Register approve_proposal and decline_proposal on an MCP server."""
    decision_annotations = ToolAnnotations(
        read_only_hint=False,
        destructive_hint=True,
        idempotent_hint=True,
        open_world_hint=False,
    )
    server.tool(title="Approve proposal", annotations=decision_annotations)(approve_proposal)
    server.tool(title="Decline proposal", annotations=decision_annotations)(decline_proposal)


def _spec(tool: str) -> WriteSpec:
    try:
        return _SPECS[tool]
    except KeyError as exc:
        raise ToolError(f"unknown write tool {tool}") from exc


def _decide(
    ctx: Context[Any, Any],
    tool: str,
    arguments: Mapping[str, Any],
) -> Elicit[ConfirmForm] | NoForm | StoredResult:
    conn = get_connection()
    key = require_idempotency_key(arguments)
    copied = dict(arguments)
    digest = call_digest(tool, copied)
    stored = _stored_result(conn, key, digest)
    if stored is not None:
        return stored
    if not supports_form(ctx):
        return NoForm()
    diff, subjects = _spec(tool).describe(conn, copied)
    _remember_preview(conn, key, digest, diff)
    _propose_once(
        conn,
        tool=tool,
        arguments=copied,
        call_digest=digest,
        idempotency_key=key,
        subjects=subjects,
    )
    return Elicit(preview_message(tool, copied, diff), ConfirmForm)


def _stored_result(conn: sqlite3.Connection, key: str, digest: str) -> StoredResult | None:
    completed = lookup(conn, key)
    if completed is not None:
        if completed.call_digest != digest:
            raise IdempotencyConflict("idempotency key was already used for a different call")
        return StoredResult(payload=completed.result)
    pending = get_pending_by_key(conn, key)
    if pending is None:
        return None
    if pending.call_digest != digest:
        raise IdempotencyConflict("idempotency key was already used for a different call")
    if pending.status == "declined":
        declined = WriteResult(
            status="declined",
            tool=pending.tool,
            idempotency_key=pending.idempotency_key,
            pending_id=pending.pending_id,
            preview=pending.preview,
            diff=pending.diff,
            outcome=None,
        )
        return StoredResult(payload=declined.model_dump(mode="json"))
    return StoredResult(payload=pending.result)


def _remember_preview(
    conn: sqlite3.Connection,
    idempotency_key: str,
    call_digest_value: str,
    diff: Mapping[str, Any],
) -> None:
    """Store the previewed diff, or refuse when a later diff does not match."""
    stored = canonical_json(dict(diff))
    row = conn.execute(
        """
        SELECT diff_json FROM call_previews
        WHERE idempotency_key = ? AND call_digest = ?
        """,
        (idempotency_key, call_digest_value),
    ).fetchone()
    if row is None:
        with conn:
            conn.execute(
                """
                INSERT INTO call_previews (idempotency_key, call_digest, diff_json)
                VALUES (?, ?, ?)
                """,
                (idempotency_key, call_digest_value, stored),
            )
        return
    if row["diff_json"] != stored:
        raise LedgerError(_LEDGER_CHANGED)


def _propose_once(
    conn: sqlite3.Connection,
    *,
    tool: str,
    arguments: Mapping[str, Any],
    call_digest: str,
    idempotency_key: str,
    subjects: Sequence[str],
) -> None:
    existing = conn.execute(
        """
        SELECT 1 FROM audit_events
        WHERE action = 'propose' AND idempotency_key = ? AND call_digest = ?
        """,
        (idempotency_key, call_digest),
    ).fetchone()
    if existing is not None:
        return
    record_event(
        conn,
        action="propose",
        tool=tool,
        arguments=arguments,
        call_digest=call_digest,
        idempotency_key=idempotency_key,
        subjects=subjects,
    )


def _finish(
    decision: ElicitationResult[ConfirmForm],
    *,
    tool: str,
    arguments: Mapping[str, Any],
) -> WriteResult:
    copied = dict(arguments)
    if isinstance(decision, DeclinedElicitation):
        return _record_stop(tool, copied, action="decline", status="declined")
    if isinstance(decision, CancelledElicitation):
        return _record_stop(tool, copied, action="cancel", status="cancelled")
    data = decision.data
    if isinstance(data, StoredResult):
        return _return_stored(tool, copied, data)
    if isinstance(data, NoForm):
        return _open_pending(tool, copied)
    if isinstance(data, ConfirmForm):
        if not data.confirm:
            return _record_stop(tool, copied, action="decline", status="declined")
        return _apply(tool, copied, pending_id=None)
    raise ToolError("unrecognized confirmation")


def _subjects_from_diff(diff: Mapping[str, Any]) -> list[str]:
    """Transaction ids already stored on the result, without reading the ledger."""
    transaction_id = diff.get("transaction_id")
    if isinstance(transaction_id, str):
        return [transaction_id]
    transaction_ids = diff.get("transaction_ids")
    if isinstance(transaction_ids, list) and all(isinstance(item, str) for item in transaction_ids):
        return list(transaction_ids)
    return []


def _return_stored(tool: str, arguments: Mapping[str, Any], stored: StoredResult) -> WriteResult:
    result = WriteResult.model_validate(stored.payload)
    if result.status != "applied":
        return result
    record_event(
        get_connection(),
        action="replay",
        tool=tool,
        arguments=arguments,
        call_digest=call_digest(tool, arguments),
        idempotency_key=result.idempotency_key,
        pending_id=result.pending_id,
        subjects=_subjects_from_diff(result.diff),
    )
    return result


def _record_stop(
    tool: str,
    arguments: Mapping[str, Any],
    *,
    action: Literal["decline", "cancel"],
    status: Literal["declined", "cancelled"],
) -> WriteResult:
    conn = get_connection()
    diff, subjects = _spec(tool).describe(conn, arguments)
    key = require_idempotency_key(arguments)
    digest = call_digest(tool, arguments)
    preview = preview_message(tool, arguments, diff)
    record_event(
        conn,
        action=action,
        tool=tool,
        arguments=arguments,
        call_digest=digest,
        idempotency_key=key,
        subjects=subjects,
    )
    return WriteResult(
        status=status,
        tool=tool,
        idempotency_key=key,
        preview=preview,
        diff=diff,
        outcome=None,
    )


def _open_pending(tool: str, arguments: Mapping[str, Any]) -> WriteResult:
    conn = get_connection()
    spec = _spec(tool)
    key = require_idempotency_key(arguments)
    digest = call_digest(tool, arguments)
    diff, subjects = spec.describe(conn, arguments)
    pending_id = "pend_" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:20]
    preview = preview_message(tool, arguments, diff)
    result = WriteResult(
        status="pending",
        tool=tool,
        idempotency_key=key,
        pending_id=pending_id,
        preview=preview,
        diff=diff,
        outcome=None,
    )
    with conn:
        insert_pending(
            conn,
            pending_id=pending_id,
            idempotency_key=key,
            tool=tool,
            arguments=arguments,
            call_digest=digest,
            diff=diff,
            preview=preview,
            subjects=subjects,
            result=result.model_dump(mode="json"),
        )
    return result


def _apply(
    tool: str,
    arguments: Mapping[str, Any],
    *,
    pending_id: str | None,
) -> WriteResult:
    conn = get_connection()
    spec = _spec(tool)
    diff, subjects = spec.describe(conn, arguments)
    key = require_idempotency_key(arguments)
    digest = call_digest(tool, arguments)
    if pending_id is not None:
        pending = get_pending(conn, pending_id)
        if pending is None:
            raise ToolError("unknown pending proposal")
        if canonical_json(diff) != canonical_json(pending.diff):
            raise ToolError(_LEDGER_CHANGED)
    else:
        _remember_preview(conn, key, digest, diff)
    preview = preview_message(tool, arguments, diff)

    def effect(connection: sqlite3.Connection) -> dict[str, Any]:
        insert_event(
            connection,
            action="approve",
            tool=tool,
            arguments=arguments,
            call_digest=digest,
            idempotency_key=key,
            pending_id=pending_id,
            subjects=subjects,
        )
        outcome = spec.apply(connection, arguments)
        if pending_id is not None:
            set_pending_status(connection, pending_id, "approved")
        applied = WriteResult(
            status="applied",
            tool=tool,
            idempotency_key=key,
            pending_id=pending_id,
            preview=preview,
            diff=diff,
            outcome=outcome,
        )
        return applied.model_dump(mode="json")

    stored = commit_once(
        conn,
        tool=tool,
        arguments=arguments,
        effect=effect,
        subjects=subjects,
        pending_id=pending_id,
    )
    return WriteResult.model_validate(stored)


def _approve(pending_id: str) -> WriteResult:
    conn = get_connection()
    pending = get_pending(conn, pending_id)
    if pending is None:
        raise ToolError("unknown pending proposal")
    if pending.status == "approved":
        completed = lookup(conn, pending.idempotency_key)
        if completed is None:
            raise ToolError("approved proposal has no stored result")
        record_event(
            conn,
            action="replay",
            tool=pending.tool,
            arguments=pending.arguments,
            call_digest=pending.call_digest,
            idempotency_key=pending.idempotency_key,
            pending_id=pending.pending_id,
            subjects=pending.subjects,
        )
        return WriteResult.model_validate(completed.result)
    if pending.status != "pending":
        raise ToolError("pending proposal was declined")
    _spec(pending.tool)
    return _apply(pending.tool, pending.arguments, pending_id=pending.pending_id)


def _decline(pending_id: str) -> WriteResult:
    conn = get_connection()
    pending = get_pending(conn, pending_id)
    if pending is None:
        raise ToolError("unknown pending proposal")
    if pending.status == "declined":
        return WriteResult(
            status="declined",
            tool=pending.tool,
            idempotency_key=pending.idempotency_key,
            pending_id=pending.pending_id,
            preview=pending.preview,
            diff=pending.diff,
            outcome=None,
        )
    if pending.status != "pending":
        raise ToolError("pending proposal was already approved")
    with conn:
        set_pending_status(conn, pending_id, "declined")
        insert_event(
            conn,
            action="decline",
            tool=pending.tool,
            arguments=pending.arguments,
            call_digest=pending.call_digest,
            idempotency_key=pending.idempotency_key,
            pending_id=pending.pending_id,
            subjects=pending.subjects,
        )
    return WriteResult(
        status="declined",
        tool=pending.tool,
        idempotency_key=pending.idempotency_key,
        pending_id=pending.pending_id,
        preview=pending.preview,
        diff=pending.diff,
        outcome=None,
    )
