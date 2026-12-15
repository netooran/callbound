# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Process-wide SQLite connection.

CALLBOUND_LEDGER is a filesystem path. When it is unset, the ledger stays
in memory for this process and no file is created.
"""

import os
import sqlite3

from callbound.store.schema import migrate

_ENV = "CALLBOUND_LEDGER"
_connection: sqlite3.Connection | None = None
_opened_path: str | None = None


def ledger_path() -> str:
    """Path the next connection will open. `:memory:` when unset."""
    raw = os.environ.get(_ENV, "").strip()
    return raw or ":memory:"


def connect(path: str) -> sqlite3.Connection:
    """Open a ledger, turn on foreign keys, and migrate."""
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    migrate(conn)
    return conn


def get_connection() -> sqlite3.Connection:
    """Return the open ledger, opening it on first use."""
    global _connection, _opened_path
    path = ledger_path()
    if _connection is not None and _opened_path == path:
        return _connection
    if _connection is not None:
        _connection.close()
    _connection = connect(path)
    _opened_path = path
    return _connection


def reset_connection() -> None:
    """Close the cached connection. Tests call this between ledgers."""
    global _connection, _opened_path
    if _connection is not None:
        _connection.close()
    _connection = None
    _opened_path = None
