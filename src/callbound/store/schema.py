# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Ledger tables the process creates.

Statement, settlement, and reconciliation tables in the schema doc stay a
draft. This module creates the sample ledger the write gate mutates, and
the audit log that records those calls.
"""

import sqlite3

# Fictional rows so a write has something to overlay. Not a statement import.
SAMPLE_TRANSACTIONS: tuple[tuple[str, str, int, str, str], ...] = (
    ("txn_sample_001", "2026-01-15", -125000, "INR", "CARD SWIPE MARKET"),
    ("txn_sample_002", "2026-01-16", -125000, "INR", "TRANSFER TO SAVINGS"),
    ("txn_sample_003", "2026-01-16", 125000, "INR", "TRANSFER FROM CURRENT"),
)

AUDIT_ACTIONS: frozenset[str] = frozenset(
    {"propose", "approve", "decline", "cancel", "apply", "replay"}
)

_DDL = """
CREATE TABLE IF NOT EXISTS transactions (
    id TEXT PRIMARY KEY,
    booked_on TEXT NOT NULL,
    amount_minor INTEGER NOT NULL,
    currency TEXT NOT NULL,
    narration TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS transaction_categories (
    transaction_id TEXT PRIMARY KEY,
    category TEXT NOT NULL,
    FOREIGN KEY (transaction_id) REFERENCES transactions (id)
);

CREATE TABLE IF NOT EXISTS category_rules (
    id TEXT PRIMARY KEY,
    match_text TEXT NOT NULL,
    category TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS transfer_groups (
    id TEXT PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS transfer_members (
    transfer_group_id TEXT NOT NULL REFERENCES transfer_groups (id),
    transaction_id TEXT NOT NULL UNIQUE REFERENCES transactions (id),
    PRIMARY KEY (transfer_group_id, transaction_id)
);

CREATE TABLE IF NOT EXISTS pending_proposals (
    pending_id TEXT PRIMARY KEY,
    idempotency_key TEXT NOT NULL UNIQUE,
    tool TEXT NOT NULL,
    arguments_json TEXT NOT NULL,
    call_digest TEXT NOT NULL,
    diff_json TEXT NOT NULL,
    preview TEXT NOT NULL,
    subjects_json TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('pending', 'approved', 'declined')),
    result_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS call_previews (
    idempotency_key TEXT NOT NULL,
    call_digest TEXT NOT NULL,
    diff_json TEXT NOT NULL,
    PRIMARY KEY (idempotency_key, call_digest)
);

CREATE TABLE IF NOT EXISTS idempotency_keys (
    idempotency_key TEXT PRIMARY KEY,
    call_digest TEXT NOT NULL,
    result_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    occurred_at TEXT NOT NULL,
    action TEXT NOT NULL CHECK (
        action IN ('propose', 'approve', 'decline', 'cancel', 'apply', 'replay')
    ),
    tool TEXT NOT NULL,
    arguments_json TEXT NOT NULL,
    call_digest TEXT NOT NULL,
    idempotency_key TEXT,
    pending_id TEXT,
    subjects_json TEXT NOT NULL
);
"""


def migrate(conn: sqlite3.Connection) -> None:
    """Create tables and seed sample transactions once."""
    conn.executescript(_DDL)
    conn.executemany(
        """
        INSERT OR IGNORE INTO transactions (
            id, booked_on, amount_minor, currency, narration
        ) VALUES (?, ?, ?, ?, ?)
        """,
        SAMPLE_TRANSACTIONS,
    )
    conn.commit()


def get_transaction(conn: sqlite3.Connection, transaction_id: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT id, booked_on, amount_minor, currency, narration FROM transactions WHERE id = ?",
        (transaction_id,),
    ).fetchone()


def get_category(conn: sqlite3.Connection, transaction_id: str) -> str | None:
    row = conn.execute(
        "SELECT category FROM transaction_categories WHERE transaction_id = ?",
        (transaction_id,),
    ).fetchone()
    if row is None:
        return None
    return str(row["category"])
