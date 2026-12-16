# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later

import sqlite3

import pytest

from callbound.store.audit import list_events
from callbound.store.errors import IdempotencyConflict, LedgerError
from callbound.store.idempotency import commit_once, lookup
from callbound.store.schema import get_category

_ARGUMENTS = {
    "record": "txn_sample_001",
    "category": "groceries",
    "idempotency_key": "key-1",
}


def _tag(conn: sqlite3.Connection) -> dict[str, object]:
    conn.execute(
        "INSERT INTO transaction_categories (transaction_id, category) VALUES (?, ?)",
        ("txn_sample_001", "groceries"),
    )
    return {"transaction_id": "txn_sample_001", "category": "groceries"}


def test_write_requires_an_idempotency_key(ledger: sqlite3.Connection) -> None:
    def effect(_conn: sqlite3.Connection) -> dict[str, object]:
        raise AssertionError("missing key must not run the write")

    with pytest.raises(LedgerError, match="idempotency_key is required"):
        commit_once(
            ledger,
            tool="tag_transaction",
            arguments={"record": "txn_sample_001", "category": "groceries"},
            effect=effect,
        )
    with pytest.raises(LedgerError, match="idempotency_key is required"):
        commit_once(
            ledger,
            tool="tag_transaction",
            arguments={"idempotency_key": "   ", "record": "txn_sample_001"},
            effect=effect,
        )
    assert lookup(ledger, "key-1") is None
    assert list_events(ledger) == []


def test_idempotency_key_over_200_characters_has_its_own_error(
    ledger: sqlite3.Connection,
) -> None:
    def effect(_conn: sqlite3.Connection) -> dict[str, object]:
        raise AssertionError("an over-long key must not run the write")

    with pytest.raises(LedgerError, match="must be 1 to 200 characters"):
        commit_once(
            ledger,
            tool="tag_transaction",
            arguments={"idempotency_key": "k" * 201, "record": "txn_sample_001"},
            effect=effect,
        )
    assert lookup(ledger, "k" * 201) is None
    assert list_events(ledger) == []


def test_retry_returns_the_first_result_and_records_a_replay(ledger: sqlite3.Connection) -> None:
    calls = {"n": 0}

    def effect(conn: sqlite3.Connection) -> dict[str, object]:
        calls["n"] += 1
        tagged = _tag(conn)
        return {"n": calls["n"], **tagged}

    first = commit_once(
        ledger,
        tool="tag_transaction",
        arguments=_ARGUMENTS,
        effect=effect,
        subjects=["txn_sample_001"],
    )
    second = commit_once(
        ledger,
        tool="tag_transaction",
        arguments=dict(reversed(list(_ARGUMENTS.items()))),
        effect=effect,
        subjects=["txn_sample_001"],
    )

    assert (
        first
        == second
        == {
            "n": 1,
            "transaction_id": "txn_sample_001",
            "category": "groceries",
        }
    )
    assert calls["n"] == 1
    assert get_category(ledger, "txn_sample_001") == "groceries"
    events = list_events(ledger)
    assert [event["action"] for event in events] == ["apply", "replay"]
    assert events[1]["occurred_at"] == "2026-01-15T00:00:00Z"
    assert events[1]["idempotency_key"] == "key-1"
    stored = lookup(ledger, "key-1")
    assert stored is not None
    assert stored.result == first


def test_same_key_with_different_arguments_is_refused(ledger: sqlite3.Connection) -> None:
    commit_once(
        ledger,
        tool="tag_transaction",
        arguments=_ARGUMENTS,
        effect=_tag,
        subjects=["txn_sample_001"],
    )

    def effect(_conn: sqlite3.Connection) -> dict[str, object]:
        raise AssertionError("a conflicting key must not run the write")

    with pytest.raises(IdempotencyConflict, match="different call"):
        commit_once(
            ledger,
            tool="tag_transaction",
            arguments={**_ARGUMENTS, "category": "rent"},
            effect=effect,
            subjects=["txn_sample_001"],
        )

    assert get_category(ledger, "txn_sample_001") == "groceries"
    assert [event["action"] for event in list_events(ledger)] == ["apply"]


def test_failed_write_does_not_store_the_key(ledger: sqlite3.Connection) -> None:
    def effect(conn: sqlite3.Connection) -> dict[str, object]:
        _tag(conn)
        raise RuntimeError("write failed")

    with pytest.raises(RuntimeError, match="write failed"):
        commit_once(
            ledger,
            tool="tag_transaction",
            arguments=_ARGUMENTS,
            effect=effect,
            subjects=["txn_sample_001"],
        )

    assert get_category(ledger, "txn_sample_001") is None
    assert lookup(ledger, "key-1") is None
    assert list_events(ledger) == []

    result = commit_once(
        ledger,
        tool="tag_transaction",
        arguments=_ARGUMENTS,
        effect=_tag,
        subjects=["txn_sample_001"],
    )
    assert result["category"] == "groceries"
    assert lookup(ledger, "key-1") is not None
