# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The five write-gate cases, driven over stdio with a fixed clock."""

import sqlite3
import sys
from pathlib import Path

import pytest
from mcp import Client, MCPError
from mcp.client.stdio import StdioServerParameters
from mcp.types import ElicitResult

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXED_NOW = "2026-01-15T00:00:00Z"
TAG = {
    "transaction_id": "txn_sample_001",
    "category": "groceries",
    "idempotency_key": "gate-tag",
}


def _params(path: Path) -> StdioServerParameters:
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "callbound"],
        cwd=REPO_ROOT,
        env={
            "CALLBOUND_LEDGER": str(path),
            "CALLBOUND_NOW": FIXED_NOW,
        },
    )


def _category(path: Path) -> str | None:
    conn = sqlite3.connect(path)
    try:
        row = conn.execute(
            "SELECT category FROM transaction_categories WHERE transaction_id = ?",
            ("txn_sample_001",),
        ).fetchone()
    finally:
        conn.close()
    if row is None:
        return None
    return str(row[0])


def _rule_count(path: Path) -> int:
    conn = sqlite3.connect(path)
    try:
        row = conn.execute("SELECT COUNT(*) FROM category_rules").fetchone()
    finally:
        conn.close()
    assert row is not None
    return int(row[0])


async def _advertise(_context: object, _params: object) -> ElicitResult:
    raise AssertionError("this test answers the form on the retry")


@pytest.mark.anyio
async def test_ungated_read_works_without_approval(tmp_path: Path) -> None:
    path = tmp_path / "ledger.sqlite"
    async with Client(_params(path)) as client:
        listed = await client.list_tools()
        audit = next(tool for tool in listed.tools if tool.name == "list_audit_log")
        assert audit.annotations is not None
        assert audit.annotations.read_only_hint is True
        empty = await client.call_tool("list_audit_log", {})
        again = await client.call_tool("list_audit_log", {"action": "apply"})
        ping = await client.call_tool("ping", {})

    assert empty.is_error is False
    assert empty.structured_content == {"events": []}
    assert again.structured_content == {"events": []}
    assert ping.is_error is False
    assert _category(path) is None


@pytest.mark.anyio
async def test_unapproved_write_does_not_land(tmp_path: Path) -> None:
    path = tmp_path / "ledger.sqlite"
    async with Client(_params(path)) as client:
        pending = await client.call_tool("tag_transaction", TAG)
        listed = await client.call_tool("list_audit_log", {})

    assert pending.is_error is False
    assert pending.structured_content["status"] == "pending"
    assert _category(path) is None
    assert [event["action"] for event in listed.structured_content["events"]] == ["propose"]
    assert listed.structured_content["events"][0]["occurred_at"] == FIXED_NOW


@pytest.mark.anyio
async def test_approved_write_lands_and_the_log_can_be_filtered(tmp_path: Path) -> None:
    path = tmp_path / "ledger.sqlite"
    async with Client(_params(path)) as client:
        pending = await client.call_tool("tag_transaction", TAG)
        applied = await client.call_tool(
            "approve_proposal",
            {"pending_id": pending.structured_content["pending_id"]},
        )
        log = await client.call_tool("list_audit_log", {})
        by_action = await client.call_tool("list_audit_log", {"action": "apply"})
        by_txn = await client.call_tool("list_audit_log", {"transaction_id": "txn_sample_001"})
        other = await client.call_tool("list_audit_log", {"transaction_id": "txn_sample_002"})

    assert applied.is_error is False
    assert applied.structured_content["status"] == "applied"
    assert applied.structured_content["outcome"]["category"] == "groceries"
    assert _category(path) == "groceries"
    actions = [event["action"] for event in log.structured_content["events"]]
    assert actions == ["propose", "approve", "apply"]
    assert by_action.structured_content["events"][0]["action"] == "apply"
    assert len(by_txn.structured_content["events"]) == 3
    assert other.structured_content["events"] == []
    assert all(event["occurred_at"] == FIXED_NOW for event in log.structured_content["events"])


@pytest.mark.anyio
async def test_retry_does_not_apply_the_write_twice(tmp_path: Path) -> None:
    path = tmp_path / "ledger.sqlite"
    async with Client(_params(path)) as client:
        pending = await client.call_tool("tag_transaction", TAG)
        applied = await client.call_tool(
            "approve_proposal",
            {"pending_id": pending.structured_content["pending_id"]},
        )
        retried = await client.call_tool("tag_transaction", TAG)
        log = await client.call_tool("list_audit_log", {"action": "replay"})

    assert retried.is_error is False
    assert retried.structured_content == applied.structured_content
    assert _category(path) == "groceries"
    assert _rule_count(path) == 0
    assert [event["action"] for event in log.structured_content["events"]] == ["replay"]
    assert log.structured_content["events"][0]["occurred_at"] == FIXED_NOW


@pytest.mark.anyio
async def test_approval_cannot_be_reused_for_a_different_call(tmp_path: Path) -> None:
    path = tmp_path / "ledger.sqlite"
    groceries = TAG
    rent = {**TAG, "category": "rent", "idempotency_key": "gate-rent"}
    async with Client(
        _params(path), raise_exceptions=True, elicitation_callback=_advertise
    ) as client:
        first = await client.session.call_tool(
            "tag_transaction", groceries, allow_input_required=True
        )
        assert first.input_requests
        responses = {
            key: ElicitResult(action="accept", content={"confirm": True})
            for key in first.input_requests
        }
        with pytest.raises(MCPError, match="requestState"):
            await client.session.call_tool(
                "tag_transaction",
                rent,
                input_responses=responses,
                request_state=first.request_state,
                allow_input_required=True,
            )
        applied = await client.session.call_tool(
            "tag_transaction",
            groceries,
            input_responses=responses,
            request_state=first.request_state,
            allow_input_required=True,
        )

    assert applied.is_error is False
    assert applied.structured_content["outcome"]["category"] == "groceries"
    assert _category(path) == "groceries"


@pytest.mark.anyio
async def test_unknown_audit_action_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "ledger.sqlite"
    async with Client(_params(path)) as client:
        listed = await client.list_tools()
        audit = next(tool for tool in listed.tools if tool.name == "list_audit_log")
        action_schema = audit.input_schema["properties"]["action"]
        assert "propose" in str(action_schema)
        assert "replay" in str(action_schema)
        refused = await client.call_tool("list_audit_log", {"action": "aprove"})

    assert refused.is_error is True
    assert refused.structured_content != {"events": []}


@pytest.mark.anyio
async def test_destructive_hints_and_a_write_stays_pending_until_approve(tmp_path: Path) -> None:
    """Hosts can prompt on destructive tools. Without that prompt, approve is callable.

    The write itself stays pending until approve_proposal. That is the gate.
    A client that shows no confirmation can still call approve_proposal; the
    docs state that limit instead of claiming the agent is blocked.
    """
    path = tmp_path / "ledger.sqlite"
    async with Client(_params(path)) as client:
        listed = await client.list_tools()
        by_name = {tool.name: tool for tool in listed.tools}
        for name in (
            "tag_transaction",
            "add_category_rule",
            "mark_transfer",
            "approve_proposal",
            "decline_proposal",
        ):
            annotations = by_name[name].annotations
            assert annotations is not None
            assert annotations.read_only_hint is False
            assert annotations.destructive_hint is True
        pending = await client.call_tool("tag_transaction", TAG)

    assert pending.is_error is False
    assert pending.structured_content["status"] == "pending"
    assert _category(path) is None
