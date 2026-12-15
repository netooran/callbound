# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Bind an approval to one tool and one argument set.

The digest is sha256 of the tool name plus the canonical JSON of the
arguments. A different tool, a different amount, a different record, or a
different category is a different digest and is refused.
"""

import hashlib
import sqlite3
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from callbound.store import audit
from callbound.store.audit import canonical_json
from callbound.store.errors import ApprovalMismatch


@dataclass(frozen=True)
class BoundCall:
    """An approval that applies to one digest only."""

    tool: str
    arguments: dict[str, Any]
    digest: str


def call_digest(tool: str, arguments: Mapping[str, Any]) -> str:
    """Digest of a tool name and its arguments. Key order does not matter."""
    payload = tool + "\n" + canonical_json(dict(arguments))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def bind_call(tool: str, arguments: Mapping[str, Any]) -> BoundCall:
    """Capture the exact call an approval is allowed to apply."""
    copied = dict(arguments)
    return BoundCall(tool=tool, arguments=copied, digest=call_digest(tool, copied))


def approval_matches(bound: BoundCall, tool: str, arguments: Mapping[str, Any]) -> bool:
    """True only when both the tool and the argument digest match."""
    return tool == bound.tool and call_digest(tool, arguments) == bound.digest


def apply_bound(
    conn: sqlite3.Connection,
    *,
    bound: BoundCall,
    tool: str,
    arguments: Mapping[str, Any],
    effect: Callable[[sqlite3.Connection], object],
    idempotency_key: str | None = None,
    pending_id: str | None = None,
    subjects: Sequence[str] = (),
) -> None:
    """Run effect and write the apply audit row in one transaction.

    A mismatch raises ApprovalMismatch before the transaction starts.
    If effect or the audit insert raises, both the write and the audit row
    roll back.
    """
    if not approval_matches(bound, tool, arguments):
        raise ApprovalMismatch(f"approval for {bound.tool} does not apply to this call")
    copied = dict(arguments)
    digest = call_digest(tool, copied)
    with conn:
        effect(conn)
        audit.insert_event(
            conn,
            action="apply",
            tool=tool,
            arguments=copied,
            call_digest=digest,
            idempotency_key=idempotency_key,
            pending_id=pending_id,
            subjects=subjects,
        )
