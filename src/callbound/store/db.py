# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Process-wide SQLite connection.

The default ledger is a file under the data directory, so an approval
survives a restart. `CALLBOUND_LEDGER=:memory:` is the explicit opt-in
that keeps nothing on disk.
"""

import os
import sqlite3
from pathlib import Path

from callbound.store.schema import migrate

_LEDGER_ENV = "CALLBOUND_LEDGER"
_DATA_DIR_ENV = "CALLBOUND_DATA_DIR"
_MEMORY = ":memory:"
_connection: sqlite3.Connection | None = None
_opened_path: str | None = None


def ledger_path() -> str:
    """Path the next connection will open.

    `CALLBOUND_LEDGER` overrides the path. `:memory:` is the only in-memory
    opt-in. When the variable is unset, the file is
    `$CALLBOUND_DATA_DIR/callbound.sqlite`, or `.callbound/callbound.sqlite`.
    `.callbound` is relative to the process start folder. Set
    `CALLBOUND_DATA_DIR` to an absolute path so a host that launches from
    another folder does not open a different empty ledger.
    """
    raw = os.environ.get(_LEDGER_ENV, "").strip()
    if raw == _MEMORY:
        return _MEMORY
    if raw:
        return raw
    data_dir = os.environ.get(_DATA_DIR_ENV, "").strip() or ".callbound"
    return str(Path(data_dir) / "callbound.sqlite")


def connect(path: str) -> sqlite3.Connection:
    """Open a ledger, turn on foreign keys, and migrate."""
    if path != _MEMORY:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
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
