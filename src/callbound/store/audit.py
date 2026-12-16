# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Append-only audit log.

insert_event does not commit. Callers that need a single row use record_event.
Callers that mutate the ledger call insert_event inside the same transaction
as the write.
"""

import json
import sqlite3
from collections.abc import Mapping, Sequence
from typing import Any

from callbound.clock import now_iso
from callbound.store.schema import AUDIT_ACTIONS

_LIST_SQL = """
SELECT * FROM (
    SELECT *
    FROM audit_events
    WHERE (? IS NULL OR action = ?)
      AND (
        ? IS NULL
        OR EXISTS (
            SELECT 1
            FROM json_each(audit_events.subjects_json) AS subject
            WHERE subject.value = ?
        )
      )
    ORDER BY id DESC
    LIMIT ?
)
ORDER BY id ASC
"""


def canonical_json(value: Any) -> str:
    """Stable JSON: sorted object keys, no extra whitespace."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def insert_event(
    conn: sqlite3.Connection,
    *,
    action: str,
    tool: str,
    arguments: Mapping[str, Any],
    call_digest: str,
    idempotency_key: str | None = None,
    pending_id: str | None = None,
    subjects: Sequence[str] = (),
) -> int:
    """Insert one audit row. Does not commit."""
    if action not in AUDIT_ACTIONS:
        raise ValueError(f"unknown audit action {action!r}")
    occurred_at = now_iso()
    cursor = conn.execute(
        """
        INSERT INTO audit_events (
            occurred_at, action, tool, arguments_json, call_digest,
            idempotency_key, pending_id, subjects_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            occurred_at,
            action,
            tool,
            canonical_json(dict(arguments)),
            call_digest,
            idempotency_key,
            pending_id,
            canonical_json(list(subjects)),
        ),
    )
    row_id = cursor.lastrowid
    if row_id is None:
        raise RuntimeError("audit insert did not return a row id")
    return int(row_id)


def record_event(
    conn: sqlite3.Connection,
    *,
    action: str,
    tool: str,
    arguments: Mapping[str, Any],
    call_digest: str,
    idempotency_key: str | None = None,
    pending_id: str | None = None,
    subjects: Sequence[str] = (),
) -> int:
    """Insert one audit row and commit it."""
    with conn:
        return insert_event(
            conn,
            action=action,
            tool=tool,
            arguments=arguments,
            call_digest=call_digest,
            idempotency_key=idempotency_key,
            pending_id=pending_id,
            subjects=subjects,
        )


def list_events(
    conn: sqlite3.Connection,
    *,
    action: str | None = None,
    transaction_id: str | None = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    """Return recent events, oldest first within the limited window."""
    if limit < 1:
        raise ValueError("limit must be at least 1")
    rows = conn.execute(
        _LIST_SQL,
        (action, action, transaction_id, transaction_id, limit),
    ).fetchall()
    return [_event_dict(row) for row in rows]


def _event_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": int(row["id"]),
        "occurred_at": row["occurred_at"],
        "action": row["action"],
        "tool": row["tool"],
        "arguments": json.loads(row["arguments_json"]),
        "call_digest": row["call_digest"],
        "idempotency_key": row["idempotency_key"],
        "pending_id": row["pending_id"],
        "subjects": json.loads(row["subjects_json"]),
    }
