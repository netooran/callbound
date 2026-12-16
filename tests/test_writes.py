# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later

import sqlite3
from typing import Any

import pytest
from mcp import Client
from mcp.types import ElicitResult

from callbound.server import mcp
from callbound.store.audit import canonical_json, list_events
from callbound.store.schema import get_category, get_transaction

TAG = {
    "transaction_id": "txn_sample_001",
    "category": "groceries",
    "idempotency_key": "tag-key",
}
RULE = {"match": "MARKET", "category": "groceries", "idempotency_key": "rule-key"}
TRANSFER = {
    "transaction_ids": ["txn_sample_002", "txn_sample_003"],
    "idempotency_key": "xfer-key",
}


def _view(conn: sqlite3.Connection) -> dict[str, list[tuple[object, ...]]]:
    categories = conn.execute(
        "SELECT transaction_id, category FROM transaction_categories ORDER BY transaction_id"
    ).fetchall()
    rules = conn.execute(
        "SELECT id, match_text, category FROM category_rules ORDER BY id"
    ).fetchall()
    members = conn.execute(
        """
        SELECT transfer_group_id, transaction_id
        FROM transfer_members
        ORDER BY transfer_group_id, transaction_id
        """
    ).fetchall()
    return {
        "categories": [tuple(row) for row in categories],
        "rules": [tuple(row) for row in rules],
        "transfers": [tuple(row) for row in members],
    }


async def _advertise(_context: object, _params: object) -> ElicitResult:
    raise AssertionError("this test answers the form on the retry")


async def _call(client: Client, tool: str, arguments: dict[str, Any], **extra: object) -> Any:
    return await client.session.call_tool(tool, arguments, allow_input_required=True, **extra)  # type: ignore[arg-type]


def _responses(first: Any, action: str, confirm: bool | None) -> dict[str, ElicitResult]:
    content = None if confirm is None else {"confirm": confirm}
    return {key: ElicitResult(action=action, content=content) for key in first.input_requests}


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("tool", "arguments"),
    [
        ("tag_transaction", TAG),
        ("add_category_rule", RULE),
        ("mark_transfer", TRANSFER),
    ],
)
async def test_preview_quotes_the_call_and_approval_applies_once(
    ledger: sqlite3.Connection, tool: str, arguments: dict[str, Any]
) -> None:
    before = _view(ledger)
    async with Client(mcp, elicitation_callback=_advertise) as client:
        first = await _call(client, tool, arguments)
        assert _view(ledger) == before
        message = next(iter(first.input_requests.values())).params.message
        assert f"Tool: {tool}" in message
        assert canonical_json(arguments) in message
        applied = await _call(
            client,
            tool,
            arguments,
            input_responses=_responses(first, "accept", True),
            request_state=first.request_state,
        )
        replayed = await _call(client, tool, arguments)

    assert applied.is_error is False
    assert applied.structured_content["status"] == "applied"
    assert replayed.structured_content == applied.structured_content
    assert _view(ledger) != before
    actions = [event["action"] for event in list_events(ledger)]
    assert actions == ["propose", "approve", "apply", "replay"]
    if tool == "tag_transaction":
        assert get_category(ledger, "txn_sample_001") == "groceries"
        row = get_transaction(ledger, "txn_sample_001")
        assert row is not None
        assert row["narration"] == "CARD SWIPE MARKET"
        assert row["amount_minor"] == -125000
    if tool == "add_category_rule":
        assert len(_view(ledger)["rules"]) == 1
        assert get_category(ledger, "txn_sample_001") == "groceries"
    if tool == "mark_transfer":
        assert len(_view(ledger)["transfers"]) == 2


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("tool", "arguments", "action", "confirm", "status"),
    [
        ("tag_transaction", TAG, "decline", None, "declined"),
        ("tag_transaction", TAG, "cancel", None, "cancelled"),
        ("add_category_rule", RULE, "decline", None, "declined"),
        ("add_category_rule", RULE, "cancel", None, "cancelled"),
        ("mark_transfer", TRANSFER, "decline", None, "declined"),
        ("mark_transfer", TRANSFER, "cancel", None, "cancelled"),
    ],
)
async def test_decline_or_cancel_leaves_each_write_unchanged(
    ledger: sqlite3.Connection,
    tool: str,
    arguments: dict[str, Any],
    action: str,
    confirm: bool | None,
    status: str,
) -> None:
    before = _view(ledger)
    async with Client(mcp, elicitation_callback=_advertise) as client:
        first = await _call(client, tool, arguments)
        result = await _call(
            client,
            tool,
            arguments,
            input_responses=_responses(first, action, confirm),
            request_state=first.request_state,
        )

    assert result.is_error is False
    assert result.structured_content["status"] == status
    assert _view(ledger) == before


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("tool", "arguments"),
    [
        ("tag_transaction", TAG),
        ("add_category_rule", RULE),
        ("mark_transfer", TRANSFER),
    ],
)
async def test_pending_approval_applies_once(
    ledger: sqlite3.Connection, tool: str, arguments: dict[str, Any]
) -> None:
    async with Client(mcp) as client:
        pending = await client.call_tool(tool, arguments)
        assert pending.is_error is False
        assert pending.structured_content["status"] == "pending"
        assert _view(ledger) == {"categories": [], "rules": [], "transfers": []}
        pending_id = pending.structured_content["pending_id"]
        applied = await client.call_tool("approve_proposal", {"pending_id": pending_id})
        again = await client.call_tool("approve_proposal", {"pending_id": pending_id})

    assert applied.structured_content["status"] == "applied"
    assert again.structured_content == applied.structured_content
    assert [event["action"] for event in list_events(ledger)][-1] == "replay"


@pytest.mark.anyio
async def test_tag_rejects_a_reused_key_and_an_unknown_transaction(
    ledger: sqlite3.Connection,
) -> None:
    async with Client(mcp) as client:
        await client.call_tool("tag_transaction", TAG)
        conflict = await client.call_tool(
            "tag_transaction",
            {**TAG, "category": "rent"},
        )
        missing = await client.call_tool(
            "tag_transaction",
            {**TAG, "transaction_id": "txn_missing", "idempotency_key": "other"},
        )
        blank = await client.call_tool("tag_transaction", {**TAG, "idempotency_key": ""})

    assert conflict.is_error is True
    assert "different call" in conflict.content[0].text
    assert missing.is_error is True
    assert "unknown transaction" in missing.content[0].text
    assert blank.is_error is True
    assert get_category(ledger, "txn_sample_001") is None


@pytest.mark.anyio
async def test_mark_transfer_rejects_a_short_or_unknown_set(ledger: sqlite3.Connection) -> None:
    async with Client(mcp) as client:
        short = await client.call_tool(
            "mark_transfer",
            {"transaction_ids": ["txn_sample_002"], "idempotency_key": "short"},
        )
        missing = await client.call_tool(
            "mark_transfer",
            {
                "transaction_ids": ["txn_sample_002", "txn_missing"],
                "idempotency_key": "missing",
            },
        )

    assert short.is_error is True
    assert "two distinct" in short.content[0].text
    assert missing.is_error is True
    assert "unknown transaction" in missing.content[0].text
    assert _view(ledger)["transfers"] == []


@pytest.mark.anyio
async def test_rule_preview_shows_a_hand_set_category_and_rechecks_it(
    ledger: sqlite3.Connection,
) -> None:
    ledger.execute(
        "INSERT INTO transaction_categories (transaction_id, category) VALUES (?, ?)",
        ("txn_sample_002", "rent"),
    )
    ledger.commit()
    async with Client(mcp) as client:
        pending = await client.call_tool(
            "add_category_rule",
            {"match": "TRANSFER", "category": "misc", "idempotency_key": "rule-hand"},
        )
    assert pending.is_error is False
    matches = {row["transaction_id"]: row for row in pending.structured_content["diff"]["matches"]}
    assert matches["txn_sample_002"]["before"] == "rent"
    assert matches["txn_sample_002"]["narration"] == "TRANSFER TO SAVINGS"
    assert matches["txn_sample_002"]["amount_minor"] == -125000
    assert matches["txn_sample_003"]["before"] is None
    assert matches["txn_sample_002"]["after"] == "misc"

    ledger.execute(
        "UPDATE transaction_categories SET category = 'food' WHERE transaction_id = ?",
        ("txn_sample_002",),
    )
    ledger.commit()
    async with Client(mcp) as client:
        refused = await client.call_tool(
            "approve_proposal",
            {"pending_id": pending.structured_content["pending_id"]},
        )

    assert refused.is_error is True
    assert "ledger changed" in refused.content[0].text
    assert get_category(ledger, "txn_sample_002") == "food"
    assert _view(ledger)["rules"] == []


@pytest.mark.anyio
async def test_transfer_rejects_two_debits_and_quotes_amount_and_date(
    ledger: sqlite3.Connection,
) -> None:
    async with Client(mcp) as client:
        debits = await client.call_tool(
            "mark_transfer",
            {
                "transaction_ids": ["txn_sample_001", "txn_sample_002"],
                "idempotency_key": "two-debits",
            },
        )
        pending = await client.call_tool("mark_transfer", TRANSFER)

    assert debits.is_error is True
    assert "only debits" in debits.content[0].text
    assert pending.is_error is False
    lines = {row["transaction_id"]: row for row in pending.structured_content["diff"]["lines"]}
    assert lines["txn_sample_002"]["booked_on"] == "2026-01-16"
    assert lines["txn_sample_002"]["amount_minor"] == -125000
    assert lines["txn_sample_002"]["currency"] == "INR"
    assert lines["txn_sample_003"]["amount_minor"] == 125000
    assert pending.structured_content["diff"]["net_minor"] == 0
    assert _view(ledger)["transfers"] == []


@pytest.mark.anyio
async def test_transfer_rejects_mixed_currencies(ledger: sqlite3.Connection) -> None:
    ledger.execute(
        """
        INSERT INTO transactions (id, booked_on, amount_minor, currency, narration)
        VALUES ('txn_sample_usd', '2026-01-16', 125000, 'USD', 'TRANSFER FROM CURRENT')
        """
    )
    ledger.commit()
    async with Client(mcp) as client:
        refused = await client.call_tool(
            "mark_transfer",
            {
                "transaction_ids": ["txn_sample_002", "txn_sample_usd"],
                "idempotency_key": "mixed-currency",
            },
        )

    assert refused.is_error is True
    assert "one currency" in refused.content[0].text
    assert _view(ledger)["transfers"] == []


@pytest.mark.anyio
async def test_transfer_rejects_a_nonzero_net(ledger: sqlite3.Connection) -> None:
    ledger.execute(
        "UPDATE transactions SET amount_minor = ? WHERE id = ?",
        (100000, "txn_sample_003"),
    )
    ledger.commit()
    async with Client(mcp) as client:
        refused = await client.call_tool(
            "mark_transfer",
            {
                "transaction_ids": ["txn_sample_002", "txn_sample_003"],
                "idempotency_key": "nonzero-net",
            },
        )

    assert refused.is_error is True
    assert "net to zero" in refused.content[0].text
    assert _view(ledger)["transfers"] == []
