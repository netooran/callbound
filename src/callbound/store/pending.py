# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Pending proposals for clients that cannot show a confirm checkbox."""

import json
import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from callbound.clock import now_iso
from callbound.store.audit import canonical_json, insert_event
from callbound.store.errors import LedgerError


@dataclass(frozen=True)
class PendingProposal:
    """One stored snapshot waiting for approve or decline."""

    pending_id: str
    idempotency_key: str
    tool: str
    arguments: dict[str, Any]
    call_digest: str
    diff: dict[str, Any]
    preview: str
    subjects: list[str]
    status: str
    result: dict[str, Any]


def insert_pending(
    conn: sqlite3.Connection,
    *,
    pending_id: str,
    idempotency_key: str,
    tool: str,
    arguments: Mapping[str, Any],
    call_digest: str,
    diff: Mapping[str, Any],
    preview: str,
    subjects: Sequence[str],
    result: Mapping[str, Any],
) -> None:
    """Insert a pending row and its propose audit row. Does not commit."""
    conn.execute(
        """
        INSERT INTO pending_proposals (
            pending_id, idempotency_key, tool, arguments_json, call_digest,
            diff_json, preview, subjects_json, status, result_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)
        """,
        (
            pending_id,
            idempotency_key,
            tool,
            canonical_json(dict(arguments)),
            call_digest,
            canonical_json(dict(diff)),
            preview,
            canonical_json(list(subjects)),
            canonical_json(dict(result)),
            now_iso(),
        ),
    )
    insert_event(
        conn,
        action="propose",
        tool=tool,
        arguments=arguments,
        call_digest=call_digest,
        idempotency_key=idempotency_key,
        pending_id=pending_id,
        subjects=subjects,
    )


def get_pending(conn: sqlite3.Connection, pending_id: str) -> PendingProposal | None:
    row = conn.execute(
        "SELECT * FROM pending_proposals WHERE pending_id = ?",
        (pending_id,),
    ).fetchone()
    return None if row is None else _pending(row)


def get_pending_by_key(conn: sqlite3.Connection, idempotency_key: str) -> PendingProposal | None:
    row = conn.execute(
        "SELECT * FROM pending_proposals WHERE idempotency_key = ?",
        (idempotency_key,),
    ).fetchone()
    return None if row is None else _pending(row)


def set_pending_status(conn: sqlite3.Connection, pending_id: str, status: str) -> None:
    """Update status. Does not commit. status is `approved` or `declined`."""
    if status not in {"approved", "declined"}:
        raise LedgerError(f"unknown pending status {status!r}")
    cursor = conn.execute(
        """
        UPDATE pending_proposals
        SET status = ?
        WHERE pending_id = ? AND status = 'pending'
        """,
        (status, pending_id),
    )
    if cursor.rowcount != 1:
        raise LedgerError("pending proposal is not awaiting a decision")


def _pending(row: sqlite3.Row) -> PendingProposal:
    result = json.loads(row["result_json"])
    if not isinstance(result, dict):
        raise LedgerError("stored pending result is not an object")
    subjects = json.loads(row["subjects_json"])
    return PendingProposal(
        pending_id=str(row["pending_id"]),
        idempotency_key=str(row["idempotency_key"]),
        tool=str(row["tool"]),
        arguments=json.loads(row["arguments_json"]),
        call_digest=str(row["call_digest"]),
        diff=json.loads(row["diff_json"]),
        preview=str(row["preview"]),
        subjects=list(subjects),
        status=str(row["status"]),
        result=result,
    )
