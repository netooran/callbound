# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later

import sqlite3

import pytest

from callbound.store.audit import list_events, record_event
from callbound.store.binding import apply_bound, bind_call
from callbound.store.schema import get_category, get_transaction

_ARGUMENTS = {
    "record": "txn_sample_001",
    "amount_minor": -125000,
    "category": "groceries",
}


def _fields(action: str) -> dict[str, object]:
    bound = bind_call("tag_transaction", _ARGUMENTS)
    return {
        "action": action,
        "tool": "tag_transaction",
        "arguments": _ARGUMENTS,
        "call_digest": bound.digest,
        "idempotency_key": "key-1",
        "subjects": ["txn_sample_001"],
    }


def test_each_audit_action_produces_a_row(ledger: sqlite3.Connection) -> None:
    for action in ("propose", "approve", "decline", "cancel", "replay"):
        record_event(ledger, **_fields(action))
    bound = bind_call("tag_transaction", _ARGUMENTS)

    def effect(conn: sqlite3.Connection) -> None:
        conn.execute(
            "INSERT INTO transaction_categories (transaction_id, category) VALUES (?, ?)",
            ("txn_sample_001", "groceries"),
        )

    apply_bound(
        ledger,
        bound=bound,
        tool="tag_transaction",
        arguments=_ARGUMENTS,
        effect=effect,
        idempotency_key="key-1",
        subjects=["txn_sample_001"],
    )

    events = list_events(ledger)
    assert [event["action"] for event in events] == [
        "propose",
        "approve",
        "decline",
        "cancel",
        "replay",
        "apply",
    ]
    assert events[-1]["occurred_at"] == "2026-01-15T00:00:00Z"
    assert events[-1]["subjects"] == ["txn_sample_001"]
    assert events[-1]["arguments"] == _ARGUMENTS


def test_unknown_action_is_rejected(ledger: sqlite3.Connection) -> None:
    with pytest.raises(ValueError, match="unknown audit action"):
        record_event(ledger, **_fields("nope"))
    assert list_events(ledger) == []


def test_list_events_filters_by_action_and_transaction(ledger: sqlite3.Connection) -> None:
    record_event(ledger, **_fields("propose"))
    other = bind_call("mark_transfer", {"record": "txn_sample_002"})
    record_event(
        ledger,
        action="propose",
        tool="mark_transfer",
        arguments={"record": "txn_sample_002"},
        call_digest=other.digest,
        idempotency_key="key-2",
        subjects=["txn_sample_002"],
    )

    by_action = list_events(ledger, action="propose")
    assert len(by_action) == 2
    by_txn = list_events(ledger, transaction_id="txn_sample_002")
    assert [event["tool"] for event in by_txn] == ["mark_transfer"]
    assert list_events(ledger, action="apply") == []
    assert list_events(ledger, transaction_id="txn_sample_999") == []


def test_list_events_returns_the_oldest_of_the_recent_window(ledger: sqlite3.Connection) -> None:
    for index in range(3):
        record_event(
            ledger,
            action="propose",
            tool="tag_transaction",
            arguments={"n": index},
            call_digest=f"digest-{index}",
            idempotency_key=f"key-{index}",
            subjects=["txn_sample_001"],
        )

    window = list_events(ledger, limit=2)
    assert [event["arguments"]["n"] for event in window] == [1, 2]


def test_applied_write_and_audit_row_commit_together(ledger: sqlite3.Connection) -> None:
    bound = bind_call("tag_transaction", _ARGUMENTS)

    def effect(conn: sqlite3.Connection) -> None:
        conn.execute(
            "INSERT INTO transaction_categories (transaction_id, category) VALUES (?, ?)",
            ("txn_sample_001", "groceries"),
        )

    apply_bound(
        ledger,
        bound=bound,
        tool="tag_transaction",
        arguments=_ARGUMENTS,
        effect=effect,
        idempotency_key="key-1",
        subjects=["txn_sample_001"],
    )

    assert get_category(ledger, "txn_sample_001") == "groceries"
    transaction = get_transaction(ledger, "txn_sample_001")
    assert transaction is not None
    assert transaction["narration"] == "CARD SWIPE MARKET"
    assert transaction["amount_minor"] == -125000
    events = list_events(ledger)
    assert len(events) == 1
    assert events[0]["action"] == "apply"
    assert events[0]["call_digest"] == bound.digest


def test_failed_effect_rolls_back_the_audit_row(ledger: sqlite3.Connection) -> None:
    bound = bind_call("tag_transaction", _ARGUMENTS)

    def effect(conn: sqlite3.Connection) -> None:
        conn.execute(
            "INSERT INTO transaction_categories (transaction_id, category) VALUES (?, ?)",
            ("txn_sample_001", "groceries"),
        )
        raise RuntimeError("write failed")

    with pytest.raises(RuntimeError, match="write failed"):
        apply_bound(
            ledger,
            bound=bound,
            tool="tag_transaction",
            arguments=_ARGUMENTS,
            effect=effect,
            idempotency_key="key-1",
            subjects=["txn_sample_001"],
        )

    assert get_category(ledger, "txn_sample_001") is None
    assert list_events(ledger) == []


def test_failed_audit_insert_rolls_back_the_write(
    ledger: sqlite3.Connection, monkeypatch: pytest.MonkeyPatch
) -> None:
    bound = bind_call("tag_transaction", _ARGUMENTS)

    def boom(*_args: object, **_kwargs: object) -> int:
        raise RuntimeError("audit failed")

    monkeypatch.setattr("callbound.store.audit.insert_event", boom)

    def effect(conn: sqlite3.Connection) -> None:
        conn.execute(
            "INSERT INTO transaction_categories (transaction_id, category) VALUES (?, ?)",
            ("txn_sample_001", "groceries"),
        )

    with pytest.raises(RuntimeError, match="audit failed"):
        apply_bound(
            ledger,
            bound=bound,
            tool="tag_transaction",
            arguments=_ARGUMENTS,
            effect=effect,
            idempotency_key="key-1",
            subjects=["txn_sample_001"],
        )

    assert get_category(ledger, "txn_sample_001") is None
    assert list_events(ledger) == []
