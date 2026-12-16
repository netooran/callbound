# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Gated write tools.

Each tool shows the exact call and leaves it pending until approve_proposal.
A repeated idempotency key does not apply the write twice. On a client with
no confirmation prompt, the caller can approve its own write.
"""

import hashlib
import sqlite3
from collections.abc import Mapping
from typing import Annotated, Any

from mcp.server import MCPServer
from mcp.server.elicitation import ElicitationResult
from mcp.server.mcpserver import Context, Resolve
from mcp.types import ToolAnnotations

from callbound.gate import (
    ConfirmForm,
    WriteResult,
    WriteSpec,
    decide_confirmation,
    finish_gated,
    register_spec,
)
from callbound.store.errors import LedgerError
from callbound.store.schema import get_category, get_transaction


def _required_text(value: object, label: str) -> str:
    if not isinstance(value, str) or value.strip() == "":
        raise LedgerError(f"{label} is required")
    return value


def _stable_id(prefix: str, idempotency_key: str) -> str:
    digest = hashlib.sha256(idempotency_key.encode("utf-8")).hexdigest()[:16]
    return f"{prefix}_{digest}"


def _matching_rows(conn: sqlite3.Connection, match: str) -> list[sqlite3.Row]:
    return list(
        conn.execute(
            """
            SELECT transactions.id, transactions.narration, transactions.amount_minor,
                   transactions.currency, transactions.booked_on, categories.category
            FROM transactions
            LEFT JOIN transaction_categories AS categories
              ON categories.transaction_id = transactions.id
            WHERE instr(transactions.narration, ?) > 0
            ORDER BY transactions.id
            """,
            (match,),
        ).fetchall()
    )


def describe_tag(
    conn: sqlite3.Connection, arguments: Mapping[str, Any]
) -> tuple[dict[str, Any], list[str]]:
    """Preview one category change, including the amount already on the row."""
    transaction_id = _required_text(arguments.get("transaction_id"), "transaction_id")
    category = _required_text(arguments.get("category"), "category")
    row = get_transaction(conn, transaction_id)
    if row is None:
        raise LedgerError(f"unknown transaction {transaction_id}")
    diff = {
        "transaction_id": transaction_id,
        "narration": row["narration"],
        "amount_minor": int(row["amount_minor"]),
        "currency": row["currency"],
        "category": {"before": get_category(conn, transaction_id), "after": category},
    }
    return diff, [transaction_id]


def apply_tag(conn: sqlite3.Connection, arguments: Mapping[str, Any]) -> dict[str, Any]:
    transaction_id = str(arguments["transaction_id"])
    category = str(arguments["category"])
    conn.execute(
        """
        INSERT INTO transaction_categories (transaction_id, category)
        VALUES (?, ?)
        ON CONFLICT(transaction_id) DO UPDATE SET category = excluded.category
        """,
        (transaction_id, category),
    )
    return {"transaction_id": transaction_id, "category": category}


def describe_rule(
    conn: sqlite3.Connection, arguments: Mapping[str, Any]
) -> tuple[dict[str, Any], list[str]]:
    """Preview the rule and the sample rows whose narration contains the match."""
    match = _required_text(arguments.get("match"), "match")
    category = _required_text(arguments.get("category"), "category")
    rows = _matching_rows(conn, match)
    transaction_ids = [str(row["id"]) for row in rows]
    matches = [
        {
            "transaction_id": str(row["id"]),
            "narration": str(row["narration"]),
            "amount_minor": int(row["amount_minor"]),
            "currency": str(row["currency"]),
            "before": None if row["category"] is None else str(row["category"]),
            "after": category,
        }
        for row in rows
    ]
    diff = {
        "match": match,
        "category": category,
        "transaction_ids": transaction_ids,
        "matches": matches,
    }
    return diff, transaction_ids


def apply_rule(conn: sqlite3.Connection, arguments: Mapping[str, Any]) -> dict[str, Any]:
    match = str(arguments["match"])
    category = str(arguments["category"])
    rule_id = _stable_id("rule", str(arguments["idempotency_key"]))
    conn.execute(
        "INSERT INTO category_rules (id, match_text, category) VALUES (?, ?, ?)",
        (rule_id, match, category),
    )
    transaction_ids = [str(row["id"]) for row in _matching_rows(conn, match)]
    for transaction_id in transaction_ids:
        conn.execute(
            """
            INSERT INTO transaction_categories (transaction_id, category)
            VALUES (?, ?)
            ON CONFLICT(transaction_id) DO UPDATE SET category = excluded.category
            """,
            (transaction_id, category),
        )
    return {
        "rule_id": rule_id,
        "match": match,
        "category": category,
        "transaction_ids": transaction_ids,
    }


def _transfer_lines(
    conn: sqlite3.Connection, raw: object
) -> tuple[list[str], list[dict[str, Any]]]:
    """Validate a transfer set and return its ids and preview lines."""
    if not isinstance(raw, list) or not all(isinstance(item, str) and item.strip() for item in raw):
        raise LedgerError("transaction_ids must be a list of transaction ids")
    if len(raw) < 2 or len(set(raw)) != len(raw):
        raise LedgerError("a transfer needs two distinct transactions")
    lines: list[dict[str, Any]] = []
    for transaction_id in raw:
        row = get_transaction(conn, transaction_id)
        if row is None:
            raise LedgerError(f"unknown transaction {transaction_id}")
        linked = conn.execute(
            "SELECT 1 FROM transfer_members WHERE transaction_id = ?",
            (transaction_id,),
        ).fetchone()
        if linked is not None:
            raise LedgerError(f"{transaction_id} is already in a transfer")
        lines.append(
            {
                "transaction_id": str(row["id"]),
                "booked_on": str(row["booked_on"]),
                "amount_minor": int(row["amount_minor"]),
                "currency": str(row["currency"]),
                "narration": str(row["narration"]),
            }
        )
    currencies = {str(line["currency"]) for line in lines}
    if len(currencies) != 1:
        raise LedgerError("a transfer must use one currency")
    amounts = [int(line["amount_minor"]) for line in lines]
    if all(amount < 0 for amount in amounts):
        raise LedgerError("a transfer cannot link only debits")
    if sum(amounts) != 0:
        raise LedgerError("a transfer must net to zero")
    return [str(item) for item in raw], lines


def describe_transfer(
    conn: sqlite3.Connection, arguments: Mapping[str, Any]
) -> tuple[dict[str, Any], list[str]]:
    """Preview the transactions that would be linked."""
    transaction_ids, lines = _transfer_lines(conn, arguments.get("transaction_ids"))
    currency = str(lines[0]["currency"])
    diff = {
        "transaction_ids": transaction_ids,
        "lines": lines,
        "currency": currency,
        "net_minor": 0,
    }
    return diff, transaction_ids


def apply_transfer(conn: sqlite3.Connection, arguments: Mapping[str, Any]) -> dict[str, Any]:
    transaction_ids, _lines = _transfer_lines(conn, arguments.get("transaction_ids"))
    transfer_id = _stable_id("xfer", str(arguments["idempotency_key"]))
    conn.execute("INSERT INTO transfer_groups (id) VALUES (?)", (transfer_id,))
    for transaction_id in transaction_ids:
        conn.execute(
            """
            INSERT INTO transfer_members (transfer_group_id, transaction_id)
            VALUES (?, ?)
            """,
            (transfer_id, transaction_id),
        )
    return {"transfer_id": transfer_id, "transaction_ids": transaction_ids}


def _tag_arguments(transaction_id: str, category: str, idempotency_key: str) -> dict[str, str]:
    return {
        "transaction_id": transaction_id,
        "category": category,
        "idempotency_key": idempotency_key,
    }


def _rule_arguments(match: str, category: str, idempotency_key: str) -> dict[str, str]:
    return {"match": match, "category": category, "idempotency_key": idempotency_key}


def _transfer_arguments(transaction_ids: list[str], idempotency_key: str) -> dict[str, Any]:
    return {"transaction_ids": transaction_ids, "idempotency_key": idempotency_key}


async def _decide_tag(
    ctx: Context[Any, Any],
    transaction_id: str,
    category: str,
    idempotency_key: str,
) -> Any:
    return decide_confirmation(
        ctx, "tag_transaction", _tag_arguments(transaction_id, category, idempotency_key)
    )


async def _decide_rule(
    ctx: Context[Any, Any], match: str, category: str, idempotency_key: str
) -> Any:
    return decide_confirmation(
        ctx, "add_category_rule", _rule_arguments(match, category, idempotency_key)
    )


async def _decide_transfer(
    ctx: Context[Any, Any], transaction_ids: list[str], idempotency_key: str
) -> Any:
    return decide_confirmation(
        ctx, "mark_transfer", _transfer_arguments(transaction_ids, idempotency_key)
    )


async def tag_transaction(
    transaction_id: str,
    category: str,
    idempotency_key: str,
    confirmation: Annotated[ElicitationResult[ConfirmForm], Resolve(_decide_tag)],
) -> WriteResult:
    """Set a category on one sample transaction.

    The preview quotes the transaction and the new category. Nothing is stored
    until this exact call is approved. idempotency_key is required, and the
    same key does not set the category twice.
    """
    return finish_gated(
        confirmation,
        tool="tag_transaction",
        arguments=_tag_arguments(transaction_id, category, idempotency_key),
    )


async def add_category_rule(
    match: str,
    category: str,
    idempotency_key: str,
    confirmation: Annotated[ElicitationResult[ConfirmForm], Resolve(_decide_rule)],
) -> WriteResult:
    """Add a rule that categorises sample transactions whose narration contains match.

    The preview quotes the match and the category. Nothing is stored until this
    exact call is approved. The same idempotency key does not insert the rule twice.
    """
    return finish_gated(
        confirmation,
        tool="add_category_rule",
        arguments=_rule_arguments(match, category, idempotency_key),
    )


async def mark_transfer(
    transaction_ids: list[str],
    idempotency_key: str,
    confirmation: Annotated[ElicitationResult[ConfirmForm], Resolve(_decide_transfer)],
) -> WriteResult:
    """Link sample transactions as one transfer.

    The preview quotes those transactions. Nothing is stored until this exact
    call is approved. The same idempotency key does not link them twice.
    """
    return finish_gated(
        confirmation,
        tool="mark_transfer",
        arguments=_transfer_arguments(transaction_ids, idempotency_key),
    )


def register_write_tools(server: MCPServer) -> None:
    """Register the three write tools and their preview/apply specs."""
    register_spec(WriteSpec("tag_transaction", describe_tag, apply_tag))
    register_spec(WriteSpec("add_category_rule", describe_rule, apply_rule))
    register_spec(WriteSpec("mark_transfer", describe_transfer, apply_transfer))
    annotations = ToolAnnotations(
        read_only_hint=False,
        destructive_hint=True,
        idempotent_hint=True,
        open_world_hint=False,
    )
    server.tool(title="Tag transaction", annotations=annotations)(tag_transaction)
    server.tool(title="Add category rule", annotations=annotations)(add_category_rule)
    server.tool(title="Mark transfer", annotations=annotations)(mark_transfer)
