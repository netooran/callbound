# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later

import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest

from callbound.store.db import get_connection, reset_connection


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def ledger(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[sqlite3.Connection]:
    """A fresh ledger on a fixed clock. Nothing here reads the wall clock."""
    monkeypatch.setenv("CALLBOUND_LEDGER", str(tmp_path / "ledger.sqlite"))
    monkeypatch.setenv("CALLBOUND_NOW", "2026-01-15T00:00:00Z")
    reset_connection()
    connection = get_connection()
    yield connection
    reset_connection()
