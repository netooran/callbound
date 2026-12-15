# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later

import sqlite3
from collections.abc import Iterator
from typing import Annotated, Any

import pytest
from mcp import Client, MCPError
from mcp.server import MCPServer
from mcp.server.mcpserver import Context, ElicitationResult, Resolve
from mcp.types import ElicitResult

from callbound.gate import (
    ConfirmForm,
    WriteResult,
    WriteSpec,
    decide_confirmation,
    finish_gated,
    register_spec,
    unregister_spec,
)
from callbound.server import mcp
from callbound.store.audit import canonical_json, list_events
from callbound.store.errors import LedgerError
from callbound.store.schema import get_category

PROBE = "probe_write"
TXN = "txn_sample_001"


def _arguments(name: str, key: str) -> dict[str, str]:
    return {"idempotency_key": key, "name": name}


def _describe(
    conn: sqlite3.Connection, arguments: dict[str, Any]
) -> tuple[dict[str, Any], list[str]]:
    name = arguments.get("name")
    if not isinstance(name, str) or name.strip() == "":
        raise LedgerError("name is required")
    diff = {
        "transaction_id": TXN,
        "category": {"before": get_category(conn, TXN), "after": name},
    }
    return diff, [TXN]


def _apply(conn: sqlite3.Connection, arguments: dict[str, Any]) -> dict[str, str]:
    conn.execute(
        """
        INSERT INTO transaction_categories (transaction_id, category)
        VALUES (?, ?)
        ON CONFLICT(transaction_id) DO UPDATE SET category = excluded.category
        """,
        (TXN, arguments["name"]),
    )
    return {"transaction_id": TXN, "category": str(arguments["name"])}


@pytest.fixture
def probe(ledger: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    register_spec(WriteSpec(tool=PROBE, describe=_describe, apply=_apply))
    yield ledger
    unregister_spec(PROBE)


def _server() -> MCPServer:
    server = MCPServer("probe", version="0", log_level="WARNING")

    async def decide(ctx: Context[Any, Any], name: str, idempotency_key: str) -> Any:
        return decide_confirmation(
            ctx,
            PROBE,
            {"idempotency_key": idempotency_key, "name": name},
        )

    @server.tool(title="Probe write")
    async def probe_write(
        name: str,
        idempotency_key: str,
        confirmation: Annotated[ElicitationResult[ConfirmForm], Resolve(decide)],
    ) -> WriteResult:
        """Set a category on the first sample transaction once the call is approved."""
        return finish_gated(
            confirmation,
            tool=PROBE,
            arguments={"idempotency_key": idempotency_key, "name": name},
        )

    return server


async def _advertise(_context: object, _params: object) -> ElicitResult:
    raise AssertionError("this test answers the form on the retry")


async def _round(client: Client, arguments: dict[str, str], **extra: object) -> Any:
    return await client.session.call_tool(
        PROBE,
        arguments,
        allow_input_required=True,
        **extra,  # type: ignore[arg-type]
    )


@pytest.mark.anyio
async def test_form_shows_the_exact_call_and_a_checkbox(probe: sqlite3.Connection) -> None:
    arguments = _arguments("groceries", "key-form")
    async with Client(_server(), elicitation_callback=_advertise) as client:
        listed = await client.list_tools()
        schema = next(tool for tool in listed.tools if tool.name == PROBE).input_schema
        assert sorted(schema["properties"]) == ["idempotency_key", "name"]
        first = await _round(client, arguments)

    assert first.input_requests
    params = next(iter(first.input_requests.values())).params
    assert params.mode == "form"
    assert params.requested_schema["properties"]["confirm"]["type"] == "boolean"
    assert params.requested_schema["required"] == ["confirm"]
    assert "Tool: probe_write" in params.message
    assert canonical_json(arguments) in params.message
    assert get_category(probe, TXN) is None
    assert [event["action"] for event in list_events(probe)] == ["propose"]


@pytest.mark.anyio
async def test_confirming_the_checkbox_and_retrying_applies(probe: sqlite3.Connection) -> None:
    arguments = _arguments("groceries", "key-apply")
    async with Client(_server(), elicitation_callback=_advertise) as client:
        first = await _round(client, arguments)
        assert get_category(probe, TXN) is None
        responses = {
            key: ElicitResult(action="accept", content={"confirm": True})
            for key in first.input_requests
        }
        applied = await _round(
            client,
            arguments,
            input_responses=responses,
            request_state=first.request_state,
        )
        replayed = await _round(client, arguments)

    assert applied.is_error is False
    assert applied.structured_content["status"] == "applied"
    assert applied.structured_content["outcome"] == {
        "transaction_id": TXN,
        "category": "groceries",
    }
    assert replayed.is_error is False
    assert replayed.structured_content == applied.structured_content
    assert get_category(probe, TXN) == "groceries"
    assert [event["action"] for event in list_events(probe)] == [
        "propose",
        "approve",
        "apply",
        "replay",
    ]


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("action", "confirm", "status"),
    [
        ("decline", None, "declined"),
        ("cancel", None, "cancelled"),
        ("accept", False, "declined"),
    ],
)
async def test_decline_and_cancel_leave_the_ledger_unchanged(
    probe: sqlite3.Connection,
    action: str,
    confirm: bool | None,
    status: str,
) -> None:
    arguments = _arguments("groceries", f"key-{action}-{confirm}")
    content = None if confirm is None else {"confirm": confirm}
    async with Client(_server(), elicitation_callback=_advertise) as client:
        first = await _round(client, arguments)
        responses = {
            key: ElicitResult(action=action, content=content) for key in first.input_requests
        }
        result = await _round(
            client,
            arguments,
            input_responses=responses,
            request_state=first.request_state,
        )

    assert result.is_error is False
    assert result.structured_content["status"] == status
    assert get_category(probe, TXN) is None
    expected = "cancel" if status == "cancelled" else "decline"
    assert [event["action"] for event in list_events(probe)] == ["propose", expected]


@pytest.mark.anyio
async def test_approval_state_cannot_be_reused_for_a_different_call(
    probe: sqlite3.Connection,
) -> None:
    async with Client(_server(), raise_exceptions=True, elicitation_callback=_advertise) as client:
        first = await _round(client, _arguments("groceries", "key-reuse"))
        responses = {
            key: ElicitResult(action="accept", content={"confirm": True})
            for key in first.input_requests
        }
        with pytest.raises(MCPError, match="requestState"):
            await _round(
                client,
                _arguments("rent", "key-reuse-other"),
                input_responses=responses,
                request_state=first.request_state,
            )

    assert get_category(probe, TXN) is None


@pytest.mark.anyio
async def test_client_without_a_form_gets_a_pending_proposal(probe: sqlite3.Connection) -> None:
    arguments = _arguments("groceries", "key-pending")
    async with Client(_server()) as client:
        first = await client.call_tool(PROBE, arguments)
        second = await client.call_tool(PROBE, arguments)

    assert first.is_error is False
    body = first.structured_content
    assert body is not None
    assert body["status"] == "pending"
    assert body["pending_id"].startswith("pend_")
    assert body["diff"]["category"] == {"before": None, "after": "groceries"}
    assert "approve_proposal" in body["preview"]
    assert "decline_proposal" in body["preview"]
    assert canonical_json(arguments) in body["preview"]
    assert second.structured_content == body
    assert get_category(probe, TXN) is None
    assert [event["action"] for event in list_events(probe)] == ["propose"]


@pytest.mark.anyio
async def test_approve_applies_only_that_snapshot_and_a_second_approve_replays(
    probe: sqlite3.Connection,
) -> None:
    async with Client(_server()) as writer:
        groceries = await writer.call_tool(PROBE, _arguments("groceries", "key-a"))
        rent = await writer.call_tool(PROBE, _arguments("rent", "key-b"))
    groceries_id = groceries.structured_content["pending_id"]
    rent_id = rent.structured_content["pending_id"]

    async with Client(mcp) as client:
        applied = await client.call_tool("approve_proposal", {"pending_id": groceries_id})
        again = await client.call_tool("approve_proposal", {"pending_id": groceries_id})
        declined = await client.call_tool("decline_proposal", {"pending_id": rent_id})

    assert applied.is_error is False
    assert applied.structured_content["status"] == "applied"
    assert applied.structured_content["outcome"]["category"] == "groceries"
    assert again.structured_content == applied.structured_content
    assert declined.is_error is False
    assert declined.structured_content["status"] == "declined"
    assert get_category(probe, TXN) == "groceries"
    actions = [event["action"] for event in list_events(probe)]
    assert actions == ["propose", "propose", "approve", "apply", "replay", "decline"]


@pytest.mark.anyio
async def test_decline_pending_leaves_the_ledger_unchanged(probe: sqlite3.Connection) -> None:
    async with Client(_server()) as writer:
        pending = await writer.call_tool(PROBE, _arguments("groceries", "key-drop"))
    pending_id = pending.structured_content["pending_id"]

    async with Client(mcp) as client:
        declined = await client.call_tool("decline_proposal", {"pending_id": pending_id})
        again = await client.call_tool("decline_proposal", {"pending_id": pending_id})

    assert declined.is_error is False
    assert again.is_error is False
    assert again.structured_content["status"] == "declined"
    assert get_category(probe, TXN) is None
    assert [event["action"] for event in list_events(probe)] == ["propose", "decline"]


@pytest.mark.anyio
async def test_approve_refuses_a_snapshot_that_no_longer_matches(probe: sqlite3.Connection) -> None:
    async with Client(_server()) as writer:
        pending = await writer.call_tool(PROBE, _arguments("groceries", "key-drift"))
    probe.execute(
        "INSERT INTO transaction_categories (transaction_id, category) VALUES (?, ?)",
        (TXN, "rent"),
    )
    probe.commit()
    pending_id = pending.structured_content["pending_id"]

    async with Client(mcp) as client:
        refused = await client.call_tool("approve_proposal", {"pending_id": pending_id})

    assert refused.is_error is True
    assert "use a new idempotency_key" in refused.content[0].text
    assert "confirm the call again" not in refused.content[0].text
    assert get_category(probe, TXN) == "rent"
    assert [event["action"] for event in list_events(probe)] == ["propose"]

    async with Client(mcp) as client:
        again = await client.call_tool("approve_proposal", {"pending_id": pending_id})
    assert again.is_error is True
    assert "use a new idempotency_key" in again.content[0].text

    async with Client(_server()) as writer:
        fresh = await writer.call_tool(PROBE, _arguments("groceries", "key-drift-new"))
    assert fresh.is_error is False
    assert fresh.structured_content["status"] == "pending"
    assert fresh.structured_content["diff"]["category"]["before"] == "rent"
    assert get_category(probe, TXN) == "rent"


@pytest.mark.anyio
async def test_same_key_with_different_arguments_is_refused(probe: sqlite3.Connection) -> None:
    async with Client(_server()) as client:
        await client.call_tool(PROBE, _arguments("groceries", "key-conflict"))
        refused = await client.call_tool(PROBE, _arguments("rent", "key-conflict"))

    assert refused.is_error is True
    assert "different call" in refused.content[0].text
    assert get_category(probe, TXN) is None


@pytest.mark.anyio
async def test_blank_name_does_not_propose(probe: sqlite3.Connection) -> None:
    async with Client(_server()) as client:
        refused = await client.call_tool(PROBE, _arguments("  ", "key-blank"))

    assert refused.is_error is True
    assert "name is required" in refused.content[0].text
    assert list_events(probe) == []


@pytest.mark.anyio
async def test_unknown_pending_id_is_a_normal_tool_error(probe: sqlite3.Connection) -> None:
    async with Client(mcp) as client:
        result = await client.call_tool("approve_proposal", {"pending_id": "pend_missing"})

    assert result.is_error is True
    assert "unknown pending proposal" in result.content[0].text
    assert list_events(probe) == []


@pytest.mark.anyio
async def test_retry_after_decline_reports_declined(probe: sqlite3.Connection) -> None:
    arguments = _arguments("groceries", "key-declined-retry")
    async with Client(_server()) as writer:
        pending = await writer.call_tool(PROBE, arguments)
    pending_id = pending.structured_content["pending_id"]
    async with Client(mcp) as client:
        declined = await client.call_tool("decline_proposal", {"pending_id": pending_id})
    assert declined.structured_content["status"] == "declined"

    async with Client(_server()) as writer:
        again = await writer.call_tool(PROBE, arguments)

    assert again.is_error is False
    assert again.structured_content["status"] == "declined"
    assert again.structured_content["pending_id"] == pending_id
    assert get_category(probe, TXN) is None


@pytest.mark.anyio
async def test_checkbox_retry_refuses_a_changed_preview(probe: sqlite3.Connection) -> None:
    arguments = _arguments("groceries", "key-form-drift")
    async with Client(_server(), elicitation_callback=_advertise) as client:
        first = await _round(client, arguments)
        probe.execute(
            "INSERT INTO transaction_categories (transaction_id, category) VALUES (?, ?)",
            (TXN, "rent"),
        )
        probe.commit()
        refused = await _round(
            client,
            arguments,
            input_responses={
                key: ElicitResult(action="accept", content={"confirm": True})
                for key in first.input_requests
            },
            request_state=first.request_state,
        )

    assert refused.is_error is True
    assert "use a new idempotency_key" in refused.content[0].text
    assert "confirm the call again" not in refused.content[0].text
    assert get_category(probe, TXN) == "rent"

    async with Client(_server(), elicitation_callback=_advertise) as client:
        again = await _round(client, arguments)
    assert again.is_error is True
    assert "use a new idempotency_key" in again.content[0].text

    async with Client(_server(), elicitation_callback=_advertise) as client:
        fresh = await _round(client, _arguments("groceries", "key-form-drift-new"))
    assert fresh.input_requests
    assert get_category(probe, TXN) == "rent"
