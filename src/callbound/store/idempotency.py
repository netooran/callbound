# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Client-supplied idempotency keys.

The key and the first result are stored in the same transaction as the
write. The same key with the same canonical arguments returns that result
and records a replay. The same key with different arguments is refused.
"""

import json
import sqlite3
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from callbound.clock import now_iso
from callbound.store.audit import canonical_json, record_event
from callbound.store.binding import apply_bound, bind_call, call_digest
from callbound.store.errors import IdempotencyConflict, LedgerError

_MAX_KEY_LENGTH = 200


@dataclass(frozen=True)
class StoredCall:
    """The first completed result for an idempotency key."""

    idempotency_key: str
    call_digest: str
    result: dict[str, Any]


def require_idempotency_key(arguments: Mapping[str, Any]) -> str:
    """Return the client key, or raise when it is missing, blank, or too long."""
    key = arguments.get("idempotency_key")
    if not isinstance(key, str) or key.strip() == "":
        raise LedgerError("idempotency_key is required")
    if len(key) > _MAX_KEY_LENGTH:
        raise LedgerError("idempotency_key must be 1 to 200 characters")
    return key


def lookup(conn: sqlite3.Connection, idempotency_key: str) -> StoredCall | None:
    row = conn.execute(
        """
        SELECT idempotency_key, call_digest, result_json
        FROM idempotency_keys
        WHERE idempotency_key = ?
        """,
        (idempotency_key,),
    ).fetchone()
    if row is None:
        return None
    result = json.loads(row["result_json"])
    if not isinstance(result, dict):
        raise LedgerError("stored idempotency result is not an object")
    return StoredCall(
        idempotency_key=str(row["idempotency_key"]),
        call_digest=str(row["call_digest"]),
        result=result,
    )


def commit_once(
    conn: sqlite3.Connection,
    *,
    tool: str,
    arguments: Mapping[str, Any],
    effect: Callable[[sqlite3.Connection], Mapping[str, Any]],
    subjects: Sequence[str] = (),
    pending_id: str | None = None,
) -> dict[str, Any]:
    """Apply effect once for this key, or return the stored result.

    effect runs inside the apply transaction and returns the result to store.
    It must not commit.
    """
    key = require_idempotency_key(arguments)
    copied = dict(arguments)
    digest = call_digest(tool, copied)
    existing = lookup(conn, key)
    if existing is not None:
        if existing.call_digest != digest:
            raise IdempotencyConflict("idempotency key was already used for a different call")
        record_event(
            conn,
            action="replay",
            tool=tool,
            arguments=copied,
            call_digest=digest,
            idempotency_key=key,
            pending_id=pending_id,
            subjects=subjects,
        )
        return existing.result

    bound = bind_call(tool, copied)
    stored: dict[str, Any] = {}

    def wrapped(connection: sqlite3.Connection) -> None:
        result = dict(effect(connection))
        stored["result"] = result
        connection.execute(
            """
            INSERT INTO idempotency_keys (
                idempotency_key, call_digest, result_json, created_at
            ) VALUES (?, ?, ?, ?)
            """,
            (key, digest, canonical_json(result), now_iso()),
        )

    apply_bound(
        conn,
        bound=bound,
        tool=tool,
        arguments=copied,
        effect=wrapped,
        idempotency_key=key,
        pending_id=pending_id,
        subjects=subjects,
    )
    return stored["result"]
