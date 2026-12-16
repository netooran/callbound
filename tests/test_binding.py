# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later

import sqlite3

import pytest

from callbound.store.audit import list_events
from callbound.store.binding import apply_bound, approval_matches, bind_call, call_digest
from callbound.store.errors import ApprovalMismatch
from callbound.store.schema import get_category

_BASE = {
    "record": "txn_sample_001",
    "amount_minor": -125000,
    "category": "groceries",
}


def test_digest_ignores_object_key_order() -> None:
    left = call_digest("tag_transaction", {"b": 1, "a": 2})
    right = call_digest("tag_transaction", {"a": 2, "b": 1})
    assert left == right
    assert left != call_digest("mark_transfer", {"a": 2, "b": 1})


@pytest.mark.parametrize(
    ("tool", "arguments"),
    [
        ("tag_transaction", {**_BASE, "amount_minor": -1}),
        ("tag_transaction", {**_BASE, "record": "txn_sample_002"}),
        ("tag_transaction", {**_BASE, "category": "rent"}),
        ("mark_transfer", _BASE),
    ],
)
def test_approval_cannot_be_reused_for_a_different_call(
    ledger: sqlite3.Connection,
    tool: str,
    arguments: dict[str, object],
) -> None:
    bound = bind_call("tag_transaction", _BASE)
    assert approval_matches(bound, "tag_transaction", _BASE)
    assert not approval_matches(bound, tool, arguments)

    def effect(_conn: sqlite3.Connection) -> None:
        raise AssertionError("a mismatched approval must not run the write")

    with pytest.raises(ApprovalMismatch, match="does not apply"):
        apply_bound(
            ledger,
            bound=bound,
            tool=tool,
            arguments=arguments,
            effect=effect,
            idempotency_key="key-1",
            subjects=["txn_sample_001"],
        )

    assert get_category(ledger, "txn_sample_001") is None
    assert list_events(ledger) == []
